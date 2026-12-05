"""Buat akun guru dengan field opsional WA/lembaga/kelas (butir E) lewat HTTP nyata.

Galat validasi terjadi SEBELUM akun dibuat; tulisan lanjutan yang gagal tidak
menghapus akun dan dilaporkan di halaman hasil dengan tautan ke detail guru.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import guru_buat_tambahan as T  # noqa: E402
import guru_kelas  # noqa: E402
import kontak_akun  # noqa: E402
import lembaga_store as L  # noqa: E402
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: E402,F401

ALIAS = "guru-tambahan-uji"
SANDI_BARU = "sandi-guru-tambahan-123"


@pytest.fixture()
def siap(server, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(Path(server.db).parent / "jadwal-private.db"))
    auth.tambah_akun("koor-tambahan", "sandi-koor-tambahan-123", "guru")
    with server.buka() as kon:
        lid = L.buat_lembaga(kon, nama="Les Tambahan Uji", pemilik="koor-tambahan")
    server.lembaga_id = lid
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    return server


def _form_dasar(siap):
    kode, isi, _ = _minta(siap, "/admin/tinjau?aksi=account_teacher_create&dari=guru", cookie=siap.token)
    assert kode == 200
    for nama in ("wa", "lembaga_id", "kelas_dari", "kelas_sampai"):
        assert 'name="%s"' % nama in isi, nama
    assert '<option value="%d">Les Tambahan Uji</option>' % siap.lembaga_id in isi
    return {
        "aksi": "account_teacher_create", "csrf": _hidden(isi, "csrf"),
        "tinjauan": _hidden(isi, "tinjauan"), "alias": ALIAS,
        "sandi_baru": SANDI_BARU, "reauth": SANDI_ADMIN,
    }


def _post(siap, data):
    return _minta(siap, "/admin/akun", cookie=siap.token, data=data,
                  headers={"Origin": siap.alamat, "Sec-Fetch-Site": "same-origin"})


POLA_SANDI_AWAL = re.compile(r'value="([^"]+)" aria-label="Sandi awal"')


def _sandi_awal(isi):
    cocok = POLA_SANDI_AWAL.search(isi)
    assert cocok is not None
    return cocok.group(1)


def _tambahan(**kw):
    dasar = {"wa": "", "lembaga_id": "", "kelas_dari": "", "kelas_sampai": ""}
    dasar.update(kw)
    return dasar


@pytest.mark.parametrize("tambahan, potongan", [
    ({"wa": "bukan-nomor"}, "WhatsApp"),
    ({"lembaga_id": "999999"}, "Lembaga"),
    ({"kelas_dari": "2", "kelas_sampai": "1"}, "kelas"),
    ({"kelas_dari": "1", "kelas_sampai": ""}, "Kelas"),
    ({"kelas_dari": "1", "kelas_sampai": "10"}, "kelas"),
])
def test_validasi_gagal_tidak_membuat_akun(siap, tambahan, potongan):
    kode, isi, _ = _post(siap, {**_form_dasar(siap), **_tambahan(**tambahan)})
    assert kode in (400, 409), isi[:300]
    assert potongan.lower() in isi.lower()
    assert auth.cari_akun(ALIAS) is None


def test_form_lama_tanpa_field_baru_tetap_diterima(siap):
    data = _form_dasar(siap)
    kode, isi, _ = _post(siap, data)
    assert kode == 200 and "Sandi awal, catat sekarang" in isi
    assert auth.periksa_peran(ALIAS, _sandi_awal(isi), "guru")
    assert not auth.periksa_peran(ALIAS, SANDI_BARU, "guru")
    with siap.buka() as kon:
        assert L.lembaga_milik(kon, ALIAS) is None and L.lembaga_dari_anggota(kon, ALIAS) is None
        assert kontak_akun.ambil(kon, auth.cari_akun(ALIAS)["id_akun"]) is None
    assert auth.cari_akun(ALIAS)["id_akun"] not in guru_kelas.rentang_semua()


def test_sukses_penuh_menulis_wa_kelas_dan_lembaga(siap):
    data = {**_form_dasar(siap), **_tambahan(wa="0812-3456-7890", lembaga_id=str(siap.lembaga_id),
                                            kelas_dari="2", kelas_sampai="5")}
    kode, isi, _ = _post(siap, data)
    assert kode == 200 and "Sandi awal, catat sekarang" in isi
    akun = auth.cari_akun(ALIAS)
    assert akun is not None
    with siap.buka() as kon:
        kontak = kontak_akun.ambil(kon, akun["id_akun"])
        assert kontak is not None and kontak["wa"] == "6281234567890"
        baris = L.lembaga_dari_anggota(kon, ALIAS)
        assert baris is not None and int(baris["id"]) == siap.lembaga_id
    assert guru_kelas.rentang_semua()[akun["id_akun"]] == (2, 5)


@pytest.mark.parametrize("modul,nama,label", [
    (kontak_akun, "simpan", T.BAGIAN_WA),
    (guru_kelas, "simpan", T.BAGIAN_KELAS),
    (L, "tambah_anggota", T.BAGIAN_LEMBAGA),
])
def test_tulisan_lanjutan_gagal_akun_tetap_ada(siap, monkeypatch, caplog, modul, nama, label):
    caplog.set_level("WARNING", logger="guru_buat_tambahan")
    def gagal(*args, **kwargs):
        raise RuntimeError("tulisan lanjutan gagal")

    monkeypatch.setattr(modul, nama, gagal)
    data = {**_form_dasar(siap), **_tambahan(wa="08123456789", lembaga_id=str(siap.lembaga_id),
                                            kelas_dari="3", kelas_sampai="4")}
    kode, isi, _ = _post(siap, data)
    assert kode == 200 and "Sandi awal, catat sekarang" in isi
    akun = auth.cari_akun(ALIAS)
    assert akun is not None and auth.periksa_peran(ALIAS, _sandi_awal(isi), "guru")
    assert "bagian yang belum tersimpan" in isi.lower() and label.lower() in isi.lower()
    assert 'href="/admin?section=guru&amp;id=%s">Buka detail guru' % akun["id_akun"] in isi
    with siap.buka() as kon:
        assert kontak_akun.ambil(kon, akun["id_akun"]) is not None if label != T.BAGIAN_WA else True
        terikat = L.lembaga_dari_anggota(kon, ALIAS) is not None
        assert terikat if label != T.BAGIAN_LEMBAGA else not terikat
    ada_kelas = akun["id_akun"] in guru_kelas.rentang_semua()
    assert ada_kelas if label != T.BAGIAN_KELAS else not ada_kelas
    log = "\n".join(r.getMessage() for r in caplog.records if r.name == "guru_buat_tambahan")
    assert label in log and "RuntimeError" in log and akun["id_akun"] in log  # jejak operator
    assert "8123456789" not in log  # nomor WA tidak masuk log


def test_field_asing_ditolak_tanpa_akun(siap):
    kode, _, _ = _post(siap, {**_form_dasar(siap), "field_asing": "1"})
    assert kode in (400, 409)
    assert auth.cari_akun(ALIAS) is None
