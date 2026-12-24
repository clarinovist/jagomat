"""Alat ganti guru admin mengikuti pemegang order sekarang (audit 24 Des 2026, P5). HTTP nyata, data sintetis."""
from __future__ import annotations

import re

import admin_penempatan_http as aph
import admin_store
import auth
import guru_izin
import guru_murid_baca
import jadwal_store as js
import kelas_kit
import kelas_peserta
from admin_pesanan_kit import minta_admin
from cek_http_kit import AKUN_A, AKUN_B, tambah_anak
from kelas_http_kit import baca_admin, jam, kidup, kmati, server  # noqa: F401
from test_sisa_mockup_admin_http import (PENEMPATAN, _aktif_private, _kunci_admin, _token, admin,  # noqa: F401
                                         guru_a_luas, jam_tetap, siap)

POLA_GURU = re.compile(r'<span class="pen-petak-judul">Guru</span><strong>([^<]*)</strong>')
POLA_PILIHAN = re.compile(r'<label>Guru baru<select name="guru_id" required>(.*?)</select>')
CARI = PENEMPATAN + "?q=Anak"


def _guru(login: str) -> str:
    return auth.cari_akun(login)["id_akun"]


def _kartu(siap, admin) -> tuple:  # noqa: F811
    """(nama guru di kartu cari, daftar id calon pengganti atau None bila alat ganti tidak ditawarkan, isi halaman)."""
    kode, isi, _ = minta_admin(siap, CARI, admin)
    assert kode == 200
    pilihan = POLA_PILIHAN.search(isi)
    calon = None if pilihan is None else re.findall(r'value="([^"]+)"', pilihan.group(1))
    return POLA_GURU.search(isi).group(1), calon, isi


def _ganti(siap, admin, oid: str, guru_id: str) -> int:  # noqa: F811
    data = _token(admin, "penempatan_ganti_guru", {"target_id": oid})
    data["guru_id"] = guru_id
    return minta_admin(siap, PENEMPATAN + "?aksi=ganti_guru", admin, data)[0]


def _murid(login: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [m["order_id"] for m in guru_murid_baca.murid_saya(kon, _guru(login), kelas_kit.KINI)]


def _jumlah_ganti() -> int:
    return len(guru_izin.ganti_guru_sejak("2000-01-01T00:00:00"))


def _siapkan(siap, admin) -> str:  # noqa: F811
    """Order Private di guru-b (pilihan sistem); guru A juga kosong di semua pertemuan."""
    oid = _aktif_private(siswa=tambah_anak(siap, "Anak Sintetis Ganti", AKUN_A[0], 4))
    assert _kunci_admin(siap, admin, oid) == 303
    assert _kartu(siap, admin)[:2] == (AKUN_B[0], [_guru(AKUN_A[0])])
    return oid


def test_sesudah_ganti_nama_guru_pemegang_dan_guru_awal_bisa_dipilih(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    assert _ganti(siap, admin, oid, guru_a_luas) == 303
    nama, calon, isi = _kartu(siap, admin)
    assert nama == AKUN_A[0] and calon == [_guru(AKUN_B[0])]
    assert "Ditempatkan ke %s" % AKUN_B[0] in isi  # riwayat tetap menyebut guru awal
    assert (_murid(AKUN_A[0]), _murid(AKUN_B[0])) == ([oid], [])


def test_memilih_kembali_guru_awal_memindahkan_akses(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    assert _ganti(siap, admin, oid, guru_a_luas) == 303
    assert _ganti(siap, admin, oid, _guru(AKUN_B[0])) == 303
    with js.buka(admin_store.BAWAAN) as kon:
        assert guru_murid_baca.guru_ganti_per_order(kon) == {oid: _guru(AKUN_B[0])}
    assert (_murid(AKUN_A[0]), _murid(AKUN_B[0])) == ([], [oid])
    assert _kartu(siap, admin)[:2] == (AKUN_B[0], [guru_a_luas])


def test_post_guru_yang_sedang_memegang_ditolak_tanpa_tulis(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    assert _ganti(siap, admin, oid, _guru(AKUN_B[0])) == 409  # guru awal = pemegang sekarang
    assert _ganti(siap, admin, oid, guru_a_luas) == 303
    sebelum = _jumlah_ganti()
    assert _ganti(siap, admin, oid, guru_a_luas) == 409
    assert _jumlah_ganti() == sebelum


def test_kolom_peserta_menyebut_guru_pemegang(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    assert _ganti(siap, admin, oid, guru_a_luas) == 303
    with js.buka(admin_store.BAWAAN) as kon:
        peserta = kelas_peserta.daftar_peserta_aktif(kon, kelas_kit.SESUDAH_UPLOAD)
        pemegang = guru_murid_baca.guru_ganti_per_order(kon)
    nama = aph.jah.guru_map()
    assert aph._tempat_peserta(peserta, nama, pemegang) == {oid: AKUN_A[0]}
    assert aph._tempat_peserta(peserta, nama, None) == {oid: ""}


def test_riwayat_tak_terbaca_tanpa_alat_ganti_dan_post_ditolak(siap, admin, guru_a_luas, jam_tetap,  # noqa: F811
                                                              monkeypatch):
    oid = _siapkan(siap, admin)
    sebelum = baca_admin("SELECT order_id, guru_id FROM jadwal_penempatan")

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    nama, calon, _isi = _kartu(siap, admin)
    assert nama == "—" and calon is None
    assert _ganti(siap, admin, oid, guru_a_luas) >= 500
    assert _jumlah_ganti() == 0
    assert baca_admin("SELECT order_id, guru_id FROM jadwal_penempatan") == sebelum
