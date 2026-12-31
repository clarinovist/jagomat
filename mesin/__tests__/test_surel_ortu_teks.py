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


# ── Email "akun sudah jadi" (pendaftaran) ───────────────────────────────


def test_konfirmasi_lama_tidak_berubah():
    assert teks.konfirmasi("c" * 64) == teks.konfirmasi("c" * 64, baru=False, tka=True)
    assert teks.konfirmasi("c" * 64).teks == "\n\n".join((
        teks.PEMBUKA, teks.ISI_KONFIRMASI.format(url="https://jagomat.id/surel/konfirmasi/" + "c" * 64),
        teks.CATATAN_KONFIRMASI))


def test_konfirmasi_akun_baru():
    surel = teks.konfirmasi("c" * 64, baru=True)
    assert surel.subjek == "Akun Jagomat sudah jadi, konfirmasi email ini"
    assert surel.teks.split("\n\n") == [
        "Halo Ayah/Bunda,",
        "Akun orang tua di Jagomat sudah jadi. Masuk dengan nomor WhatsApp dan sandi yang tadi didaftarkan:\n"
        "https://jagomat.id/masuk",
        "Tekan tautan ini untuk mengonfirmasi email, berlaku 3 hari. Setelah itu kabar tagihan, masa paket, dan "
        "jadwal les dikirim ke sini, dan sandi yang lupa bisa diganti lewat email ini:\n"
        "https://jagomat.id/surel/konfirmasi/" + "c" * 64,
        teks.CATATAN_KONFIRMASI,
    ]


def test_konfirmasi_akun_baru_tka():
    paragraf = teks.konfirmasi("c" * 64, baru=True, tka=True).teks.split("\n\n")
    assert len(paragraf) == 5 and paragraf[-1] == teks.CATATAN_KONFIRMASI
    assert paragraf[3] == ("Tryout dan ringkasan materi TKA kelas 6 ada di sini:\n"
                           "https://jagomat.id/tka/bahan")


# ── Email ganti sandi ───────────────────────────────────────────────────


def test_email_ganti_sandi():
    surel = teks.sandi("d" * 64)
    assert surel.subjek == "Ganti sandi akun Jagomat"
    assert surel.teks.split("\n\n") == [
        "Halo Ayah/Bunda,",
        "Ada permintaan membuat sandi baru untuk akun orang tua Jagomat. Tekan tautan ini, berlaku 1 jam:\n"
        "https://jagomat.id/surel/sandi/" + "d" * 64,
        "Bukan Anda yang meminta? Abaikan saja. Sandi lama tetap berlaku.",
    ]
    assert "d" * 64 not in repr(surel)


@pytest.mark.parametrize("token", [None, "", "abc", "D" * 64])
def test_email_ganti_sandi_tanpa_token_sah_ditolak(token):
    with pytest.raises(ValueError):
        teks.sandi(token)
