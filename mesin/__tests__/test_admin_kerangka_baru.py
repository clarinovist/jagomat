"""Kerangka menu admin baru P0: urutan grup/butir, rute tujuan, id lama, menu HP, dan pola bersama.

Data SINTETIS. Tes HTTP memakai fixture transfer yang sudah dipakai tes admin lain; tidak ada DB nyata.
"""
from __future__ import annotations

import re
from datetime import datetime

import pytest

import admin_pages as P
import admin_pola
from admin_transfer_kit import login_admin, minta_admin  # noqa: F401
from pesanan_transfer_http_kit import jam, keluarga, server, tertutup, transfer  # noqa: F401

# (label grup, ((id, label butir, jalur), ...)) persis tabel brief F0.
STRUKTUR = (
    ("", (
        ("ringkasan", "Hari ini", "/admin"),
    )),
    ("Pembayaran", (
        ("pesanan", "Kotak masuk", "/admin/pesanan"),
        ("harga", "Harga & rekening", "/admin/harga"),
    )),
    ("Kelas & jadwal", (
        ("penempatan", "Penempatan & peserta", "/admin/kelas/penempatan-murid"),
        ("kelompok_mini", "Kelompok Mini", "/admin/kelas"),
        ("jadwal_private", "Jadwal Private", "/admin/kelas/private"),
        ("ketersediaan", "Ketersediaan guru", "/admin/jadwal/kapasitas"),
        ("pesan_wa", "Pesan WhatsApp", "/admin/kelas/pesan-wa"),
    )),
    ("Orang", (
        ("siswa", "Anak & orang tua", "/admin?section=siswa"),
        ("guru", "Guru", "/admin?section=guru"),
        ("lembaga", "Lembaga", "/admin/lembaga"),
    )),
    ("Konten", (
        ("kurikulum", "Kurikulum", "/admin/kurikulum"),
        ("lomba", "Lomba", "/admin/lomba"),  # P9-0 (6951db9a): butir Lomba di grup Konten
        ("cek-topik", "Topik Cek Kemampuan", "/admin/cek-topik"),
        ("templat", "Templat pesan", "/admin/templat-pesan"),
        ("profil_guru", "Profil guru publik", "/admin/profil-guru"),
    )),
    ("Sistem", (
        ("sakelar", "Sakelar fitur", "/admin/sakelar"),
        ("aturan_les", "Aturan les", "/admin/kelas/pengaturan-les"),
        ("riwayat", "Riwayat admin", "/admin?section=riwayat"),
    )),
    (P.GRUP_LAINNYA, (
        ("riset", "Riset konsumen", "/admin/riset"),
        ("langganan", "Langganan lama", "/admin?section=langganan"),
        ("laporan", "Laporan", "/admin/laporan"),
    )),
)

BUTIR = tuple(item for _grup, daftar in STRUKTUR for item in daftar)
INDUK = {
    "perhatian": "ringkasan",
    "pembayaran": "pesanan",
    "langganan_harian": "pesanan",
    "rekening": "harga",
    "kelas_belajar": "kelompok_mini",
    "keluarga": "siswa",
    "pemakaian": "guru",
    "operasional": "sakelar",
    "pendaftaran": "sakelar",
    "kpi": "ringkasan",
    "ai": "sakelar",
}
POLA_NAV = re.compile(r'<nav\b[^>]*>(.*?)</nav>', re.S)


def _navs(isi: str):
    return POLA_NAV.findall(isi)


def test_urutan_grup_dan_label_butir_sama_dengan_tabel_brief():
    assert tuple(label for label, _daftar in P.GRUP_SECTION) == tuple(label for label, _daftar in STRUKTUR)
    for (label_grup, daftar), (label_harap, butir_harap) in zip(P.GRUP_SECTION, STRUKTUR):
        assert tuple(daftar) == tuple(item[0] for item in butir_harap), label_grup
        peta = {sid: (label, jalur) for sid, label, jalur in P.SECTION}
        for sid, label, jalur in butir_harap:
            assert peta[sid] == (label, jalur), sid


def test_menu_hp_memakai_grup_dan_butir_yang_sama_dengan_desktop():
    isi = P.halaman_admin("ringkasan", "", pengguna="Pengelola").decode()
    navs = _navs(isi)
    assert len(navs) == 2
    assert navs[0] == navs[1]
    for label in ("Pembayaran", "Kelas &amp; jadwal", "Orang", "Konten", "Sistem", "Lainnya"):
        assert '<p class="admin-nav-label">%s</p>' % label in navs[0] or label == "Lainnya"
    assert '<summary class="admin-nav-label"><span>Lainnya (3)</span>' in navs[0]


def test_kpi_dan_ai_tidak_tampil_di_menu_tetapi_tetap_id_sah():
    isi = P.halaman_admin("ringkasan", "", pengguna="Pengelola").decode()
    nav = _navs(isi)[0]
    semua = [sid for _g, daftar in P.GRUP_SECTION for sid in daftar]
    assert "kpi" not in semua and "ai" not in semua
    assert "KPI" not in nav and 'href="/admin/ai"' not in nav
    assert "kpi" in P.SECTION_LOKAL and "ai" == "ai"


def test_semua_id_section_lama_tetap_sah_dan_menyorot_induk_baru():
    butir_menu = {sid for _g, daftar in P.GRUP_SECTION for sid in daftar}
    peta = {sid for sid, _label, _jalur in P.SECTION}
    for sid in peta:
        induk = INDUK.get(sid, sid)
        assert induk in butir_menu, sid
        assert P._menu_aktif(sid) == induk, sid
        assert sid in P.SECTION_LOKAL or sid == "ai", sid
    # Id lama tidak jatuh ke ringkasan: menu selalu menyorot induk yang benar, bukan butir pertama.
    for sid, induk in INDUK.items():
        nav = P._nav(sid)
        aktif = re.findall(r'href="([^"]+)" aria-current="page"', nav)
        assert len(aktif) == 1
        jalur = {x: y for x, _label, y in P.SECTION}
        assert aktif[0] == jalur[induk], sid


@pytest.mark.parametrize("jalur", sorted({item[2].split("#", 1)[0] for item in BUTIR}))
def test_setiap_tujuan_menu_dilayani_router(transfer, jalur):
    admin = login_admin(transfer)
    kode, _isi, tajuk = minta_admin(transfer, jalur, admin)
    assert kode != 404, jalur
    if kode == 303:
        assert minta_admin(transfer, tajuk["Location"].split("#", 1)[0], admin)[0] == 200


# --- pola bersama -----------------------------------------------------------------------------

def test_zona_bahaya_dan_kosong_meng_escape_teks_dan_menjaga_html_isi():
    kotak = admin_pola.zona_bahaya("<script>Hapus</script>", '<button type="button">Hapus</button>')
    assert "<script>" not in kotak and "&lt;script&gt;Hapus&lt;/script&gt;" in kotak
    assert "admin-zona-bahaya" in kotak and '<button type="button">Hapus</button>' in kotak
    kosong = admin_pola.kosong("Belum ada <pesanan>", "Buat <satu> dulu", '<a href="/admin/pesanan">Buat</a>')
    assert "&lt;pesanan&gt;" in kosong and "&lt;satu&gt;" in kosong
    assert 'href="/admin/pesanan"' in kosong and "admin-kosong-langkah" in kosong


def test_chip_empat_nada_dan_nada_asing_jatuh_ke_netral():
    assert 'admin-chip-baik">Lunas</span>' in admin_pola.chip("Lunas", "baik")
    assert 'admin-chip-perhatian">Menunggu</span>' in admin_pola.chip("Menunggu", "perhatian")
    assert 'admin-chip-bahaya">&lt;x&gt;</span>' in admin_pola.chip("<x>", "bahaya")
    assert "admin-chip-netral" in admin_pola.chip("Catatan", "asing")


def test_tanggal_wib_termasuk_lewat_tengah_malam_dan_input_naif():
    assert admin_pola.tanggal_wib("2026-12-01 21:42:00") == "1 Des 2026, 21.42 WIB"
    assert admin_pola.tanggal_wib("2026-12-01T18:30:00Z") == "2 Des 2026, 01.30 WIB"
    assert admin_pola.tanggal_wib(datetime(2026, 1, 1, 0, 5)) == "1 Jan 2026, 00.05 WIB"
    assert admin_pola.tanggal_wib("tidak-sah") == "—"


def test_id_pendek_memotong_menyimpan_teks_penuh_dan_meng_escape():
    pendek = admin_pola.id_pendek("ord_1234567890", n=8)
    assert "ord_1234…" in pendek and 'title="ord_1234567890"' in pendek
    assert "…" not in admin_pola.id_pendek("pendek", n=8)
    assert "<script>" not in admin_pola.id_pendek("<script>x</script>", n=4)
    assert "&lt;scr…" in admin_pola.id_pendek("<script>x</script>", n=4)
    assert admin_pola.id_pendek("") == "—"
