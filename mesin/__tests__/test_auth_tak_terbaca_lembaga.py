"""Akun tak terbaca (T4c-4 #4): gagal tertutup, bukan "tidak ada guru aktif".

Data sintetis. sandi.json dirusak TEPAT sebelum baca akun, setelah login dan palang pemilik/admin lolos, supaya
palang sandi tetap bekerja dan yang diuji adalah jalur `muat_akun_ketat` sungguhan. Yang dibuktikan: 503 generik,
tanpa tulis apa pun (pindah di-rollback), dan log hanya memuat nama tipe galat.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_serah_terima_http as sat  # noqa: E402
import auth  # noqa: E402
import guru_notifikasi_dasar as nd  # noqa: E402
import lembaga_store as L  # noqa: E402
from cek_http_kit import AKUN_A, AKUN_ADMIN, server  # noqa: E402,F401
from harian_kit import jam  # noqa: E402,F401
from test_admin_http_c import _login, _minta  # noqa: E402
from test_guru_notifikasi_serah_terima import (  # noqa: E402,F401
    _hidden_form, berkas_ekstra, jadwal, notif_hidup,
)
from test_lembaga_http import (  # noqa: E402,F401
    GURU_A, GURU_B, PEMILIK, SANDI, _post, _pemilik, _sebagai, _snapshot, server as server_lembaga,
)

SANDI_RUSAK = "{ bukan json"
JALUR_SERAH = "/admin/kelas/serah-terima"
JAM_UJI = "2026-11-24T01:55:00"
ASAL_SAMA = {"Sec-Fetch-Site": "same-origin"}


def _rusak_sebelum(monkeypatch, tmp_path, modul, nama: str) -> None:
    """Rusakkan sandi.json tepat sebelum `modul.nama` dipanggil. Hanya berkas uji di bawah tmp_path yang boleh ditulis."""
    berkas = auth.BERKAS_SANDI
    assert str(berkas.resolve()).startswith(str(tmp_path.resolve())), "berkas sandi uji harus di tmp_path"
    asli = getattr(modul, nama)

    def dengan_sandi_rusak(*args, **kwargs):
        berkas.write_text(SANDI_RUSAK, encoding="utf-8")
        return asli(*args, **kwargs)

    monkeypatch.setattr(modul, nama, dengan_sandi_rusak)


# --- muat_akun_ketat (unit) ----------------------------------------------------------

def test_muat_akun_ketat_mengembalikan_daftar_saat_sandi_sah(tmp_path):
    berkas = tmp_path / "sandi.json"
    auth.simpan_sandi(SANDI, "guru-a", path=berkas)
    akun = auth.muat_akun_ketat(berkas)
    assert [a["pengguna"] for a in akun] == ["guru-a"]


def test_muat_akun_ketat_melempar_bila_sandi_rusak_dan_muat_akun_tetap_kosong(tmp_path):
    berkas = tmp_path / "sandi.json"
    berkas.write_text(SANDI_RUSAK, encoding="utf-8")
    with pytest.raises(auth.AkunTakTerbaca):
        auth.muat_akun_ketat(berkas)
    assert auth.muat_akun(berkas) == []           # `muat_akun` tidak berubah: tetap lunak


def test_muat_akun_ketat_melempar_bila_sandi_tidak_ada(tmp_path):
    with pytest.raises(auth.AkunTakTerbaca):
        auth.muat_akun_ketat(tmp_path / "tidak-ada.json")


# --- /lembaga (pemilik les) -----------------------------------------------------------

def test_get_lembaga_sandi_tak_terbaca_503_tanpa_isi_dan_log_tanpa_identitas(
        server_lembaga, monkeypatch, tmp_path, caplog):
    _rusak_sebelum(monkeypatch, tmp_path, L, "ringkasan")
    with caplog.at_level(logging.ERROR):
        kode, isi, _ = server_lembaga.minta("/lembaga", auth=_sebagai(PEMILIK))
    assert kode == 503
    assert "Anak Alfa" not in isi and "Les Sintetis Cerdas" not in isi
    assert "Akun guru tak terbaca: AkunTakTerbaca" in caplog.text
    assert PEMILIK not in caplog.text and GURU_A not in caplog.text


def test_pindah_sandi_tak_terbaca_503_tanpa_tulis(server_lembaga, monkeypatch, tmp_path):
    anak = server_lembaga.anak
    sebelum = _snapshot(server_lembaga)
    _rusak_sebelum(monkeypatch, tmp_path, L, "pindahkan")
    kode, _, _ = _post(server_lembaga, "/lembaga/pindah", PEMILIK, {"siswa_id": str(anak["a"]), "ke": GURU_B})
    assert kode == 503
    assert _snapshot(server_lembaga) == sebelum
    assert _pemilik(server_lembaga, anak["a"]) == GURU_A


def test_pindah_banyak_sandi_tak_terbaca_503_tanpa_tulis(server_lembaga, monkeypatch, tmp_path):
    anak = server_lembaga.anak
    sebelum = _snapshot(server_lembaga)
    _rusak_sebelum(monkeypatch, tmp_path, L, "pindahkan_banyak")
    kode, _, _ = _post(server_lembaga, "/lembaga/pindah-banyak", PEMILIK,
                       [("siswa_id", str(anak["a"])), ("siswa_id", str(anak["o"])), ("ke", GURU_B)])
    assert kode == 503
    assert _snapshot(server_lembaga) == sebelum


def test_pindah_anak_luar_dan_anak_tak_ada_404_identik_walau_sandi_tak_terbaca(
        server_lembaga, monkeypatch, tmp_path):
    """Kepemilikan dulu: anak di luar lembaga = anak tak ada (404 identik) meski sandi tak terbaca; tanpa tulis."""
    sebelum = _snapshot(server_lembaga)
    sandi_sah = auth.BERKAS_SANDI.read_bytes()
    _rusak_sebelum(monkeypatch, tmp_path, L, "pindahkan")
    luar = _post(server_lembaga, "/lembaga/pindah", PEMILIK, {"siswa_id": str(server_lembaga.anak["luar"]), "ke": GURU_B})
    auth.BERKAS_SANDI.write_bytes(sandi_sah)  # login berikutnya harus bisa masuk; hook tetap merusak saat pindahkan
    tak_ada = _post(server_lembaga, "/lembaga/pindah", PEMILIK, {"siswa_id": "999999", "ke": GURU_B})
    assert luar[0] == tak_ada[0] == 404
    assert luar[1] == tak_ada[1]
    assert _snapshot(server_lembaga) == sebelum


# --- serah terima admin (guru tujuan) ---------------------------------------------------

@pytest.fixture()
def cookie_admin(server, jadwal, jam, notif_hidup):  # noqa: F811
    jam.nilai = JAM_UJI
    return _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])


def test_serah_terima_get_sandi_tak_terbaca_503(server, jadwal, cookie_admin, monkeypatch, tmp_path):  # noqa: F811
    _rusak_sebelum(monkeypatch, tmp_path, sat, "_guru_aktif")
    kode, isi, _ = _minta(server, f"{JALUR_SERAH}?order_id={jadwal['ord_beta']}", cookie=cookie_admin)
    assert kode == 503
    assert "Anak Sintetis Beta" not in isi


def test_serah_terima_post_sandi_tak_terbaca_503_tanpa_simpan(  # noqa: F811
        server, jadwal, cookie_admin, monkeypatch, tmp_path):
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    _kode, isi_get, _ = _minta(server, f"{JALUR_SERAH}?order_id={ord_beta}", cookie=cookie_admin)
    disimpan = []
    monkeypatch.setattr(nd, "simpan_serah_terima", lambda *args, **kwargs: disimpan.append(args))
    _rusak_sebelum(monkeypatch, tmp_path, sat, "_guru_aktif")
    kode, _, _ = _minta(server, JALUR_SERAH, cookie=cookie_admin, data={
        "csrf": _hidden_form(isi_get, JALUR_SERAH, "csrf"),
        "tinjauan": _hidden_form(isi_get, JALUR_SERAH, "tinjauan"),
        "guru_tujuan": guru_a,
        "kuasai": "Ringkasan sintetis untuk uji akun tak terbaca.", "latih": "", "sulit": "", "cara": "", "lanjut": "",
        "terbit": "1",
        "reauth": AKUN_ADMIN[1],
    }, headers={"Origin": server.alamat, **ASAL_SAMA})
    assert kode == 503
    assert disimpan == []
    assert nd.ambil_serah_terima_order(ord_beta) is None
