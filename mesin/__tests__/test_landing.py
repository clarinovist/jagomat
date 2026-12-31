"""Navigasi landing: satu pintu Masuk, brand = link beranda.

Kontrak:
1. /daftar: brand = anchor link ke /; nav hanya "Masuk"; tidak ada
   duplikat "Sudah punya akun? Masuk" di bawah form.
2. Homepage: nav hanya "Masuk" — sebagai tombol outline (tombol-putih),
   tetap kalah menonjol dari CTA coral; hero single CTA; footer tanpa /masuk.
3. Kedua halaman: tepat 1 href="/masuk".
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import account_pages  # noqa: E402
import design_tokens as T  # noqa: E402
import support_settings  # noqa: E402
import web  # noqa: E402
from landing import (  # noqa: E402
    halaman_daftar,
    halaman_kebijakan,
    halaman_landing,
    halaman_lupa_sandi,
)


def _html(func, *a, **kw) -> str:
    if func in (halaman_landing, halaman_kebijakan, halaman_lupa_sandi) and 'dukungan' not in kw:
        kw['dukungan'] = support_settings.proyeksi_publik(support_settings.KonfigurasiDukungan(
            '082137111988', 'weekday_0900_1700_wib', 1, 3, 1, 1, 'sistem_uji'))
    return func(*a, **kw).decode()


# ──────────────────── halaman_daftar ────────────────────

def test_daftar_brand_adalah_link_beranda():
    h = _html(halaman_daftar)
    assert '<a class="brand" href="/">' in h


def test_daftar_tidak_ada_beranda_di_nav():
    h = _html(halaman_daftar)
    assert ">Beranda</a>" not in h


def test_daftar_href_masuk_tepat_satu():
    h = _html(halaman_daftar)
    assert h.count('href="/masuk"') == 1


def test_daftar_tidak_ada_duplikat_bawah_form():
    h = _html(halaman_daftar)
    assert "Sudah punya akun?" not in h


# ──────────────────── halaman_landing ───────────────────

def test_landing_href_masuk_tepat_satu():
    h = _html(halaman_landing)
    assert h.count('href="/masuk"') == 1


def test_landing_masuk_tombol_outline_di_nav():
    """Dulu Masuk sengaja teks polos (single-CTA), tapi tampilannya
    seperti lupa didesain. Sekarang tombol outline — tetap kalah
    menonjol dari CTA coral."""
    h = _html(halaman_landing)
    assert '<a class="tombol-putih" href="/masuk">Masuk</a>' in h


def test_landing_footer_tanpa_masuk():
    h = _html(halaman_landing)
    footer_start = h.index("<footer")
    footer = h[footer_start:]
    assert 'href="/masuk"' not in footer


def test_landing_brand_adalah_link_beranda():
    h = _html(halaman_landing)
    assert '<a class="brand" href="/">' in h


def test_landing_hero_single_cta():
    h = _html(halaman_landing)
    assert "Buat akun pendamping." in h
    # satu-satunya tombol-putih di halaman adalah "Masuk" di nav —
    # hero tetap punya CTA tunggal coral
    assert h.count('class="tombol-putih"') == 1


# ─────────────────── halaman_kebijakan ───────────────────

def test_kebijakan_tautan_sumber_aktif():
    """Tiga sumber menaut /kebijakan-privasi: footer landing, consent
    /daftar, dan consent anak-baru (account_pages.py). Halaman tujuannya
    wajib ada."""
    assert 'href="/kebijakan-privasi"' in _html(halaman_landing)
    assert 'href="/kebijakan-privasi"' in _html(halaman_daftar)
    privasi = _html(halaman_kebijakan)
    assert "30 hari setelah cek selesai" in privasi
    assert "laporan Peta Kemampuan" in privasi and "keluarga dihapus" in privasi
    sumber = Path(account_pages.__file__).read_text(encoding="utf-8")
    assert 'href="/kebijakan-privasi"' in sumber


def test_kebijakan_halaman_statis_lengkap():
    h = _html(halaman_kebijakan)
    assert "<h1>Kebijakan Privasi</h1>" in h
    assert '<a class="brand" href="/">' in h  # brand = link beranda
    assert h.count('href="/masuk"') == 1
    for bagian in ("Data yang dikumpulkan", "Data anak", "Siapa yang bisa melihat",
                   "Data yang tidak dikumpulkan", "penghapusan data"):
        assert bagian in h, f"bagian {bagian} hilang"


def test_kebijakan_sebut_laporan_pihak_ketiga():
    """Keterbukaan jujur: variasi cerita mengirim teks soal ke layanan AI."""
    h = _html(halaman_kebijakan)
    assert "layanan AI" in h
    assert "Diperbarui 31 Desember 2026" in h
    assert "<b>Bantu jelaskan dengan AI</b> di halaman orang tua hanya menyalin" in h
    assert "tidak mengirim apa pun ke layanan AI" in h
    assert "nama dan jawaban anak tidak ikut" in h
    assert "jagomat-2026-10-18-v2" in h
    assert "<h2>Video cara mengerjakan</h2>" in h and "Tonton caranya" in h
    assert "sebelum itu halaman tidak menghubungi YouTube" in h and "alamat IP" in h
    assert "sengaja mengunggah foto" in h
    assert "Pastikan izin orang tua/wali sudah ada" in h
    assert "belum memiliki gerbang persetujuan khusus" in h
    assert "Hasil AI hanya berupa usulan" in h
    assert "penyedia font tampilan" in h
    assert "Selain akses pengelola untuk dukungan operasional" in h
    assert "tidak terlihat oleh akun keluarga lain" in h
    assert "mengelola data murid semua" in h
    assert "termasuk profil, sesi, jawaban, koreksi" in h
    assert "lampiran, dan akun login murid" in h
    assert "tidak dapat mengubah akun atau" in h
    assert "sandi sesama pengelola" in h
    assert "tidak bisa mengubah data anak" not in h
    assert "Tidak ada pihak lain" not in h


def test_kebijakan_video_menyebut_dua_penyedia_dan_tanggal_baru_di_kedua_keadaan_akun():
    for halaman in (halaman_kebijakan().decode(), halaman_kebijakan(akun_ortu=True).decode()):
        bagian = " ".join(halaman.split("<h2>Video cara mengerjakan</h2>")[1].split("<h2>")[0].split())
        assert "dimuat dari YouTube atau penyimpanan video Jagomat di Cloudflare setelah tombol itu ditekan" in bagian
        assert "penyedia yang dipakai" in bagian and "alamat IP" in bagian
        assert "tidak mengirim nama, jawaban, atau data belajar anak" in bagian
        assert "Diperbarui 31 Desember 2026" in halaman


def test_kebijakan_penghapusan_menunjuk_kontak():
    """Hapus seluruh keluarga hanya memulai proses manusia terverifikasi."""
    h = _html(halaman_kebijakan)
    assert "0821 3711 1988" in h
    assert "Penghapusan memerlukan verifikasi independen" in h


# ─────────────────── halaman_lupa_sandi ─────────────────

def test_lupa_sandi_renders_sebagai_html():
    h = _html(halaman_lupa_sandi)
    assert h.startswith("<!DOCTYPE html")


def test_lupa_sandi_memuat_jalur_anak_guru_admin():
    """Mode akun anak: Ayah/Bunda chat admin dari nomor tercatat; tidak ada lagi
    rujukan tombol "Setel sandi baru" atau orang tua yang daftar sendiri."""
    h = _html(halaman_lupa_sandi)
    assert "Lupa sandi?" in h
    for judul in ("Untuk akun anak", "Untuk guru", "Untuk admin"):
        assert judul in h
    assert "nomor WhatsApp yang diisi waktu mendaftar" in h
    assert "Sesama admin tidak bisa mengubah sandi admin lain" in h
    assert "Setel sandi baru" not in h
    assert "daftar sendiri" not in h


def test_lupa_sandi_panduan_orang_tua():
    h = _html(halaman_lupa_sandi)
    assert "dukungan" in h
    assert "0821 3711 1988" in h
    assert "verifikasi independen" in h


def test_lupa_sandi_jelaskan_tanpa_email():
    """Sandi tidak pernah lewat email — halaman ini harus menjelaskan itu
    apa adanya, bukan mengarang janji reset mandiri yang tidak ada."""
    h = _html(halaman_lupa_sandi)
    assert "Sandi tidak pernah dikirim lewat email." in h and "tidak lewat email" in h
    assert "tidak menyimpan email" not in h


def test_lupa_sandi_murni_panduan_tanpa_form():
    """Tidak ada form apa pun di sini — reset mandiri memang tidak ada,
    halaman ini hanya menunjukkan jalurnya."""
    h = _html(halaman_lupa_sandi)
    assert "<form" not in h


# ─────────────── lupa sandi lewat email (akun Ayah/Bunda) ───────────────

FORM_LUPA = 'method="post" action="/surel/lupa-sandi"'
KALIMAT_LUPA_EMAIL = ("Sandi tidak pernah dikirim lewat email; yang dikirim hanya tautan untuk membuat sandi baru.")


def test_lupa_sandi_akun_orang_tua_punya_form_email():
    h = _html(halaman_lupa_sandi, akun_ortu=True, reset_email=True)
    assert h.count("<form") == 1 and FORM_LUPA in h
    assert 'type="tel"' in h and 'name="wa"' in h and "Kirim tautan ke email</button>" in h
    assert "Khusus email yang sudah dikonfirmasi. Kalau belum, chat admin." in h
    assert KALIMAT_LUPA_EMAIL in h and "tidak lewat email" not in h
    # Form dulu, lalu langkah admin yang lama; jalur anak, guru, dan admin tetap lewat manusia.
    assert h.index(FORM_LUPA) < h.index("Admin membuat sandi baru")
    for judul in ("Untuk akun Ayah/Bunda", "Untuk akun anak", "Untuk guru", "Untuk admin"):
        assert judul in h
    assert h.count('href="/masuk"') == 1


@pytest.mark.parametrize("akun_ortu, reset_email", [(False, False), (False, True), (True, False)])
def test_lupa_sandi_tanpa_form_bila_akun_atau_kunci_tidak_ada(akun_ortu, reset_email):
    h = _html(halaman_lupa_sandi, akun_ortu=akun_ortu, reset_email=reset_email)
    assert "<form" not in h and "{form}" not in h
    assert "Sandi tidak pernah dikirim lewat email." in h and "Kirim tautan ke email" not in h


def test_faq_lupa_sandi_tidak_lagi_mengaku_tanpa_reset_email():
    h = _html(halaman_landing)
    assert "Tidak ada reset via email" not in h
    assert KALIMAT_LUPA_EMAIL.rstrip(".") in " ".join(h.split())
    assert "khusus akun Ayah/Bunda yang emailnya sudah dikonfirmasi" in " ".join(h.split())


@pytest.mark.parametrize("akun_ortu", [False, True])
def test_kebijakan_menyebut_tautan_ganti_sandi(akun_ortu):
    h = " ".join(_html(halaman_kebijakan, akun_ortu=akun_ortu).split())
    assert "serta tautan ganti sandi" in h and "Tautan ganti sandi hanya dikirim bila diminta." in h
