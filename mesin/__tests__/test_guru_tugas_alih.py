"""Tugas guru lama berpindah ke guru baru sesudah ganti guru permanen (keputusan Pemilik 24 Des 2026). Data sintetis."""
from __future__ import annotations

import re

import pytest

import admin_store
import database
import guru_izin
import guru_periksa_baca as pb
import guru_periksa_dasar as periksa_dasar
import guru_tugas_buat
import guru_tugas_dasar as tugas_dasar
import guru_tugas_pertemuan as gtp
import jadwal_store as js
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_akses import (AKUN_C, AKUN_D, KINI_AKTIF, KINI_GANTI_KEDUA, LOGIN_C, LOGIN_D, _ganti_guru_permanen, _id_akun,
                             berkas_ekstra, dunia)  # noqa: F401
from test_guru_tugas_ganti_guru import berkas_tugas  # noqa: F401

GURU_LAMA = AKUN_B[0]
KELOMPOK = "klp_" + "a" * 32
TENGGAT = "2026-11-27"
JALUR = "/guru/periksa/{}"


@pytest.fixture(autouse=True)
def anak_ada(monkeypatch):
    """Order sintetis `kelas_kit` tidak punya akun login; invarian "anak masih ada" diuji di test_guru_tugas_http."""
    monkeypatch.setattr(guru_tugas_buat, "anak_aktif", lambda _akun, _siswa: True)


def _tugas(server, siswa_id: int, pembuat: str, ref=None, seed: int = 11) -> int:  # noqa: F811
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, siswa_id, seed=seed)
        kon.execute("UPDATE sesi SET selesai='2026-11-24' WHERE id=?", (sesi,))
        kon.commit()
    tugas_dasar.catat(sesi, siswa_id, _id_akun(pembuat), "pola-bilangan", TENGGAT, KINI_AKTIF)
    if ref:
        gtp.tautkan(sesi_id=sesi, pertemuan_ref=ref + ":1", mulai="2026-11-25T09:30:00", pertemuan_ke=1,
                    siswa_id=siswa_id, tenggat="2026-11-27T09:30:00", dibuat=KINI_AKTIF)
    return sesi


def _dilihat(login: str) -> set:
    return {t["sesi_id"] for t in pb._tugas_guru_tertaut(_id_akun(login), KINI_AKTIF)}


def test_tugas_order_dan_tugas_tanpa_pertemuan_berpindah(server, dunia):  # noqa: F811
    bertaut = _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    lepas = _tugas(server, dunia.ganti, GURU_LAMA, seed=12)
    assert _dilihat(GURU_LAMA) == {bertaut, lepas} and _dilihat(LOGIN_C) == set()  # kontrol
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _dilihat(LOGIN_C) == {bertaut, lepas}
    assert _dilihat(GURU_LAMA) == set() and _dilihat(AKUN_A[0]) == set()
    assert [b["sesi_id"] for b in pb.antrean(_id_akun(LOGIN_C), KINI_AKTIF)] == [bertaut]


def test_tugas_kelompok_dan_tugas_guru_lain_tidak_ikut(server, dunia):  # noqa: F811
    _tugas(server, dunia.ganti, GURU_LAMA, KELOMPOK)
    _tugas(server, dunia.ganti, LOGIN_D, seed=12)  # bukan pemegang order ini
    _tugas(server, dunia.privat, GURU_LAMA, seed=13)  # anak lain
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _dilihat(LOGIN_C) == set()


def test_pembuat_yang_masih_mengajar_anak_memegang_tugas_lepasnya(server, dunia, monkeypatch):  # noqa: F811
    lepas = _tugas(server, dunia.ganti, GURU_LAMA)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    asli = guru_tugas_buat.siswa_tertaut
    lama = _id_akun(GURU_LAMA)
    monkeypatch.setattr(guru_tugas_buat, "siswa_tertaut",
                        lambda guru, kini: {dunia.ganti} if guru == lama else asli(guru, kini))
    assert _dilihat(LOGIN_C) == set() and _dilihat(GURU_LAMA) == {lepas}


def test_ganti_dua_kali_hanya_guru_terakhir(server, dunia):  # noqa: F811
    pertama = _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    kedua = _tugas(server, dunia.ganti, LOGIN_C, seed=12)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_D, kini=KINI_GANTI_KEDUA)
    assert _dilihat(LOGIN_D) == {pertama, kedua} and _dilihat(LOGIN_C) == set()


def test_riwayat_tak_terbaca_tidak_memindahkan_apa_pun(server, dunia, monkeypatch):  # noqa: F811
    _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_sejak", _gagal)
    assert _dilihat(LOGIN_C) == set()


def test_order_anak_yang_tak_lagi_tertaut_tidak_memberi_tugas(server, dunia, monkeypatch):  # noqa: F811
    _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    monkeypatch.setattr(guru_tugas_buat, "siswa_tertaut", lambda _guru, _kini: set())
    assert _dilihat(LOGIN_C) == set()


def test_http_guru_baru_memeriksa_dan_guru_lama_404(server, dunia):  # noqa: F811
    sesi = _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    jalur = JALUR.format(sesi)
    assert server.minta(jalur, auth=AKUN_C)[0] == 404  # belum diganti: tugas orang lain
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    kode, isi, _ = server.minta(jalur, auth=AKUN_C)
    assert kode == 200
    isian = {"token": re.search(r'name="token" value="([^"]+)"', isi).group(1), "aksi": "selesai"}
    isian.update({nama: "" for nama in re.findall(r'name="(komentar_\d+)"', isi)})
    for lain in (AKUN_B, AKUN_D):
        assert server.minta(jalur, auth=lain, data=isian)[0] == 404
    assert not periksa_dasar.sudah_selesai(sesi)
    assert server.minta(jalur, auth=AKUN_C, data=isian)[0] in (200, 303)
    assert periksa_dasar.sudah_selesai(sesi)
    assert periksa_dasar.terkini(sesi) is not None
    assert pb.antrean(_id_akun(LOGIN_C), KINI_AKTIF) == []
    with js.buka(admin_store.BAWAAN) as kon:
        assert kon.execute("SELECT COUNT(*) FROM jadwal_penempatan WHERE order_id=?", (dunia.order_ganti,)).fetchone()[0] == 1


def test_guru_lain_yang_mengajar_anak_yang_sama_tidak_ikut_mendapat(server, dunia, monkeypatch):  # noqa: F811
    bertaut = _tugas(server, dunia.ganti, GURU_LAMA, dunia.order_ganti)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    monkeypatch.setattr(guru_tugas_buat, "siswa_tertaut", lambda _guru, _kini: {dunia.ganti})
    assert _dilihat(LOGIN_D) == set() and _dilihat(LOGIN_C) == {bertaut}
