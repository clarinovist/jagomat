"""Isi email orang tua (invariant 4): tanpa nama anak, skor, nominal, atau tautan masuk bertoken."""
import pytest

import surel_ortu_teks as teks

# ── Isi email (invariant 4) ─────────────────────────────────────────────


SEMUA_KABAR = [
    ("tagihan", "kelas", {}, "Tagihan Jagomat belum dibayar", "Tagihan paket les belum dibayar."),
    ("bukti_setuju", "harian", {}, "Pembayaran Jagomat diterima", "Bukti transfer Latihan Harian sudah kami terima."),
    ("bukti_tolak", "peta", {}, "Bukti transfer perlu diunggah ulang",
     "Bukti transfer Peta Kemampuan belum bisa kami terima."),
    ("segera_habis", "kelas", {"tanggal": "2027-01-03"}, "Paket les berakhir 3 Januari 2027",
     "Masa paket les berakhir pada 3 Januari 2027."),
    ("habis", "harian", {"tanggal": "2026-12-31"}, "Masa Latihan Harian sudah berakhir",
     "Masa Latihan Harian berakhir pada 31 Desember 2026."),
    ("pengganti", "kelas", {"ke": 3}, "Guru pengganti untuk les", "Guru les pertemuan ke-3 berhalangan hadir."),
    ("guru_baru", "kelas", {}, "Guru baru untuk les", "Mulai pertemuan berikutnya"),
    ("kelompok", "kelas", {}, "Kelompok Mini Class baru", "kelompok Mini Class yang baru"),
    ("catatan", "kelas", {"ke": 5}, "Catatan les baru", "Catatan les pertemuan ke-5 dari guru sudah ada."),
]


@pytest.mark.parametrize("jenis, produk, data, subjek, kalimat", SEMUA_KABAR)
def test_isi_kabar(jenis, produk, data, subjek, kalimat):
    surel = teks.kabar(jenis, produk, data, "f" * 64)
    assert surel.subjek == subjek
    assert surel.teks.startswith("Halo Ayah/Bunda,\n\n") and kalimat in surel.teks
    assert "\nhttps://jagomat.id/orang-tua\n" in surel.teks
    assert surel.teks.endswith("Berhenti menerima kabar lewat email: https://jagomat.id/surel/berhenti/" + "f" * 64)
    assert "Email ini dikirim otomatis dan balasannya tidak terbaca." in surel.teks


def test_isi_konfirmasi_hanya_bertoken_konfirmasi():
    surel = teks.konfirmasi("c" * 64)
    assert surel.subjek == "Konfirmasi email Jagomat"
    assert "https://jagomat.id/surel/konfirmasi/" + "c" * 64 in surel.teks
    assert "berlaku 3 hari" in surel.teks and "/surel/berhenti/" not in surel.teks


def test_isi_tidak_memuat_data_momen_selain_tanggal_dan_ke():
    surel = teks.kabar("tagihan", "kelas", {"nama": "Raka Sintetis", "nominal": 123456, "skor": "7/10"}, "f" * 64)
    for bocor in ("Raka", "123456", "7/10"):
        assert bocor not in surel.teks + surel.subjek


@pytest.mark.parametrize("jenis, produk, data", [("lain", "kelas", {}), ("tagihan", "lain", {}),
                                                 ("habis", "kelas", {}), ("catatan", "kelas", {})])
def test_isi_tidak_lengkap_ditolak(jenis, produk, data):
    with pytest.raises(ValueError):
        teks.kabar(jenis, produk, data, "f" * 64)
