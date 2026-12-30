"""Klaim publik soal email/telepon tetap jujur setelah nomor telepon boleh ditulis di chat Pendamping."""

from __future__ import annotations

import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import landing  # noqa: E402
import subscription_produksi_pages as halaman_langganan  # noqa: E402


def _teks(isi) -> str:
    mentah = isi.decode("utf-8") if isinstance(isi, bytes) else isi
    return re.sub(r"\s+", " ", mentah)


def _kebijakan() -> str:
    return _teks(landing.halaman_kebijakan())


def test_kebijakan_tidak_lagi_klaim_tanpa_nomor_telepon():
    teks = _kebijakan()
    assert "Tidak ada email, nomor telepon, atau alamat" not in teks


def test_kebijakan_data_tidak_dikumpulkan_jujur_soal_telepon_di_chat():
    teks = _kebijakan()
    assert "Aplikasi tidak meminta alamat rumah." in teks
    assert "Aplikasi tidak meminta email" not in teks
    assert ("Nomor WhatsApp orang tua disimpan untuk penagihan dan dukungan, tidak tampil "
            "ke anak, dan tidak dipakai untuk iklan.") in teks
    assert ("Nomor telepon lain hanya tersimpan bila Anda menuliskannya sendiri "
            "di chat Pendamping.") in teks
    assert "Nomor telepon hanya tersimpan bila Anda menuliskannya sendiri" not in teks


def test_kebijakan_menjelaskan_email_orang_tua_di_dua_keadaan_akun():
    for akun_ortu in (False, True):
        teks = _teks(landing.halaman_kebijakan(akun_ortu=akun_ortu))
        for kalimat in ("Alamat email orang tua, diisi saat mendaftar atau di halaman orang tua",
                        "Kabar baru dikirim setelah alamatnya dikonfirmasi",
                        "bisa dihentikan kapan saja lewat tautan di setiap kabar atau di halaman orang tua",
                        "Alamat ini tidak tampil di akun anak dan tidak dipakai untuk iklan.",
                        "lewat layanan Resend, yang memproses alamat dan isi email di luar Indonesia",
                        "Alamat dihapus bersama akun orang tua, atau setelah 365 hari tanpa aktivitas."):
            assert kalimat in teks, kalimat


def test_kebijakan_tetap_menolak_email_dan_mengungkap_deepseek():
    teks = _kebijakan()
    assert "Jangan menulis email, sandi, token" in teks
    assert "mengirim isi chat ke DeepSeek" in teks


def test_bantuan_langganan_tidak_klaim_tanpa_nomor_telepon():
    teks = _teks(halaman_langganan._bantuan())
    assert "tidak menyimpan email atau nomor telepon" not in teks
    assert "tidak menyimpan email" not in teks
    assert ("Nomor WhatsApp dan email orang tua disimpan untuk penagihan, kabar layanan, dan dukungan. "
            "Nomor lain hanya tersimpan bila kamu menuliskannya sendiri "
            "di chat Pendamping.") in teks
    assert "Nomor telepon hanya tersimpan bila kamu menuliskannya sendiri" not in teks


def test_faq_data_tidak_lagi_klaim_tanpa_nomor_telepon():
    teks = _teks(landing.halaman_landing())
    assert "pendaftaran tidak meminta email atau nomor telepon" not in teks
    assert "pendaftaran tidak meminta email" not in teks
    assert "pendaftaran meminta nomor WhatsApp dan email orang tua, dan keduanya tidak tampil ke anak." in teks


def test_klaim_pendaftaran_tanpa_kontak_tetap_benar():
    """Registrasi memang tidak meminta kontak; klaim ini tidak boleh ikut berubah."""
    assert "Tidak perlu email atau nomor telepon." in _teks(landing.halaman_daftar())
