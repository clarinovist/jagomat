"""Menu admin baru (redesign Fase B): grup, rute lama, tab Guru & pemakaian, dan Pengaturan layanan satu halaman.

Data SINTETIS. DB sakelar diarahkan ke tmp_path. Rute lama tidak boleh 404 untuk admin, dan tetap 404 identik
untuk non-admin; halaman Pengaturan layanan menampilkan tiap kendali tepat sekali.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pages  # noqa: E402
import admin_store  # noqa: E402
import feature_switch as fs  # noqa: E402
import sakelar_registry  # noqa: E402
import support_settings as dukungan  # noqa: E402
from admin_transfer_kit import TAK_ADA, login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_ADMIN  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID  # noqa: E402
from pesanan_transfer_http_kit import NOMOR, minta_mentah, server, tertutup, transfer, keluarga, jam  # noqa: E402,F401

PENGATURAN = "/admin/sakelar"
REKENING = "/admin/pesanan/rekening"
POLA_NAV = re.compile(r'<nav class="admin-nav admin-menu"[^>]*>(.*?)</nav>', re.S)
BATAS_BUTIR_INTI = 19  # 1 Hari ini + 2 Pembayaran + 5 Kelas & jadwal + 3 Orang + 5 Konten (Lomba, P9-0) + 3 Sistem

# Rute admin yang lama dan baru: (jalur, status langsung). 303 diikuti sekali dan harus berakhir 200.
RUTE_ADMIN = (
    ("/admin", 200),
    ("/admin?section=perhatian", 303),
    ("/admin?section=keluarga", 303),  # daftar Keluarga dialihkan ke Anak & orang tua › Akun lama (P11)
    ("/admin?section=guru", 200),
    ("/admin?section=siswa", 200),
    ("/admin?section=pendaftaran", 303),
    ("/admin?section=langganan", 200),
    ("/admin?section=kpi", 200),
    ("/admin?section=riwayat", 200),
    ("/admin?section=operasional", 303),
    ("/admin?section=operasional&dukungan=tersimpan", 303),
    (PENGATURAN, 200),
    ("/admin/pemakaian", 200),
    ("/admin/profil-guru", 200),
    (REKENING, 200),
    ("/admin/pesanan", 200),
    ("/admin/cek-topik", 200),
    ("/admin/lembaga", 200),
    ("/admin/ai", 200),
)


@pytest.fixture(autouse=True)
def _db_sakelar_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture()
def admin(transfer):
    return login_admin(transfer)


def _menu(isi: str) -> str:
    return POLA_NAV.search(isi).group(1)


def _utama(isi: str) -> str:
    return isi.split('<main id="konten-admin"', 1)[1].split("</main>", 1)[0]


# --- rute lama tetap sah ---------------------------------------------------------------

@pytest.mark.parametrize("jalur,status", RUTE_ADMIN)
def test_rute_admin_lama_dan_baru_tidak_404_dan_redirect_berakhir_200(transfer, admin, jalur, status):
    kode, _isi, tajuk = minta_admin(transfer, jalur, admin)
    assert kode == status, jalur
    if kode == 303:
        assert minta_admin(transfer, tajuk["Location"].split("#")[0], admin)[0] == 200  # peramban tak mengirim fragmen


@pytest.mark.parametrize("jalur,_status", RUTE_ADMIN)
@pytest.mark.parametrize("akun", [None, ("guru", SANDI_GURU), ("feby", SANDI_MURID)], ids=["anonim", "guru", "murid"])
def test_rute_admin_tetap_404_identik_untuk_non_admin_tanpa_redirect(transfer, jalur, _status, akun):
    acuan = minta_mentah(transfer, TAK_ADA, akun)
    kode, isi, tajuk = minta_mentah(transfer, jalur, akun)
    assert (kode, isi) == (acuan[0], acuan[1]) and kode == 404
    assert "Location" not in tajuk


def test_operasional_lama_dialihkan_303_ke_pengaturan_tanpa_fragmen_dan_dukungan_dibawa(transfer, admin):
    kode, _isi, tajuk = minta_admin(transfer, "/admin?section=operasional", admin)
    assert kode == 303 and tajuk["Location"] == PENGATURAN and "#" not in tajuk["Location"]
    _kode, _isi, tajuk = minta_admin(transfer, "/admin?section=operasional&dukungan=tersimpan", admin)
    assert tajuk["Location"] == PENGATURAN + "?dukungan=tersimpan"
    # Nilai asing tidak dibawa (sama seperti dulu: diabaikan), kunci asing tetap 404 seperti rute /admin lain.
    assert minta_admin(transfer, "/admin?section=operasional&dukungan=aneh", admin)[2]["Location"] == PENGATURAN
    assert minta_admin(transfer, "/admin?section=operasional&x=1", admin)[0] == 404


def test_post_ke_rute_operasional_lama_tidak_dialihkan(transfer, admin):
    """Hanya GET yang dialihkan: POST ke /admin tidak pernah mendapat 303 ke Pengaturan layanan."""
    _kode, _isi, tajuk = minta_admin(transfer, "/admin?section=operasional", admin, {"x": "1"})
    assert tajuk.get("Location") != PENGATURAN


# --- menu ------------------------------------------------------------------------------

def test_menu_inti_sesuai_mockup_di_luar_lainnya():
    inti = [sid for grup, daftar in admin_pages.GRUP_SECTION if grup != admin_pages.GRUP_LAINNYA for sid in daftar]
    assert len(inti) <= BATAS_BUTIR_INTI
    html = admin_pages.halaman_admin("ringkasan", "", pengguna="Pengelola").decode()
    menu = _menu(html)
    di_luar_lainnya = menu.split('<li class="admin-nav-grup admin-nav-lainnya">', 1)[0]
    assert di_luar_lainnya.count("<a href=") == len(inti)


def test_grup_lainnya_berisi_langganan_dan_laporan_tanpa_kpi_dan_ai():
    # Mockup 8 Des: grup Lainnya (2) = Langganan lama + Laporan; KPI dan AI tidak ada di menu.
    assert dict(admin_pages.GRUP_SECTION)[admin_pages.GRUP_LAINNYA] == ("langganan", "laporan")
    html = admin_pages.halaman_admin("ringkasan", "", pengguna="Pengelola").decode()
    lainnya = _menu(html).split('<li class="admin-nav-grup admin-nav-lainnya">', 1)[1]
    assert lainnya.count('<span class="admin-nav-tanda">akan dimatikan</span>') == 0
    assert "<summary" in lainnya and "Lainnya (2)" in lainnya
    assert 'href="/admin/laporan"' in lainnya and "Laporan" in lainnya
    assert "KPI" not in lainnya and ">AI<" not in lainnya


@pytest.mark.parametrize("section,terbuka", [
    ("ringkasan", False), ("keluarga", False), ("operasional", False), ("pemakaian", False),
    ("pendaftaran", False), ("langganan", True), ("laporan", True), ("kpi", False), ("ai", False),
])
def test_lainnya_terlipat_dan_terbuka_otomatis_bila_section_aktif_di_dalamnya(section, terbuka):
    html = admin_pages.halaman_admin(section, "", pengguna="Pengelola").decode()
    for nav in re.findall(r'<nav\b[^>]*>(.*?)</nav>', html, re.S):
        assert ("<details open>" in nav) is terbuka
        assert nav.count("<details>") == (0 if terbuka else 1)


def test_titik_perhatian_menempel_di_sakelar_fitur_bukan_butir_lain():
    from admin_antrean_pages import SinyalNav
    html = admin_pages.halaman_admin("ringkasan", "", pengguna="Pengelola",
                                     sinyal=SinyalNav(total=1, operasional_perhatian=True)).decode()
    menu = _menu(html)
    butir = re.search(r'<li><a href="/admin/sakelar">.*?</a></li>', menu, re.S).group(0)
    assert "Sakelar fitur" in butir and 'aria-label="Perlu perhatian"' in butir
    assert menu.count('aria-label="Perlu perhatian"') == 1


def test_badge_transfer_menunggu_menempel_di_kotak_masuk():
    from admin_antrean_pages import SinyalNav
    html = admin_pages.halaman_admin("ringkasan", "", pengguna="Pengelola",
                                     sinyal=SinyalNav(total=2, transfer_menunggu=2)).decode()
    butir = re.search(r'<li><a href="/admin/pesanan">.*?</a></li>', _menu(html), re.S).group(0)
    assert "Kotak masuk" in butir and "2<span" in butir


def test_butir_jadwal_private_di_penjualan_dengan_penanda_jumlah():
    from admin_antrean_pages import SinyalNav
    html = admin_pages.halaman_admin("ringkasan", "", pengguna="Pengelola",
                                     sinyal=SinyalNav(total=2, private_menunggu=2)).decode()
    menu = _menu(html)
    assert "Jadwal Private" in menu and "jadwal_private" not in menu
    butir = re.search(r'<li><a href="/admin/kelas/private">.*?</a></li>', menu, re.S).group(0)
    assert 'class="admin-nav-badge">2<' in butir and "pengajuan jadwal Private menunggu" in butir
    assert menu.index('href="/admin/kelas"') < menu.index('href="/admin/kelas/private"')


def test_id_lama_rekening_menyorot_butir_harga_dan_rekening(transfer, admin):
    butir = admin_pages.halaman_admin("ringkasan", "", pengguna="P").decode()
    assert 'href="/admin/harga"' in _menu(butir)
    halaman = minta_admin(transfer, REKENING, admin)[1]
    assert '<a href="/admin/harga" aria-current="page">' in _menu(halaman)


# --- tab Guru & pemakaian ---------------------------------------------------------------

@pytest.mark.parametrize("jalur,tab_aktif,tab_lain,menu_aktif", [
    ("/admin/pemakaian", "/admin/pemakaian", "/admin?section=guru", "/admin?section=guru"),
    ("/admin?section=guru", "/admin?section=guru", "/admin/pemakaian", "/admin?section=guru"),
])
def test_tab_guru_dan_pemakaian_di_kedua_halaman_dengan_butir_menu_aktif(transfer, admin, jalur, tab_aktif, tab_lain, menu_aktif):
    isi = minta_admin(transfer, jalur, admin)[1]
    utama = _utama(isi)
    assert utama.count('class="admin-tab-baris"') == 1
    assert utama.count('aria-current="page"') == 1
    assert re.search(r'<a class="admin-tab" href="%s" aria-current="page">' % re.escape(tab_aktif), utama)
    assert re.search(r'<a class="admin-tab" href="%s">' % re.escape(tab_lain), utama)
    menu = _menu(isi)
    assert '<a href="%s" aria-current="page">' % menu_aktif in menu and "Guru" in menu
    assert menu.count('aria-current="page"') == 1


def test_profil_guru_publik_pindah_ke_konten_tanpa_tab_guru(transfer, admin):
    """F10: Profil guru publik bagian Konten; tidak lagi tab "Guru & pemakaian"."""
    isi = minta_admin(transfer, "/admin/profil-guru", admin)[1]
    utama = _utama(isi)
    assert utama.count('class="admin-tab-baris"') == 0
    assert "Profil guru peninjau" not in isi
    menu = _menu(isi)
    assert '<a href="/admin/profil-guru" aria-current="page">' in menu and menu.count('aria-current="page"') == 1
    assert menu.count('href="/admin?section=guru"') == 1  # Guru tetap butir tersendiri di grup Orang


# --- Pengaturan layanan: satu halaman, tiap kendali sekali --------------------------------

def test_pengaturan_layanan_urutan_bagian_dan_menu_aktif(transfer, admin):
    kode, isi, _t = minta_admin(transfer, PENGATURAN, admin)
    assert kode == 200
    utama = _utama(isi)
    # F12/S2: panel Sakelar lalu panel layanan (kesiapan, pembayaran, pendaftaran, dukungan); ringkasan & checklist dibuang.
    urutan = [utama.index(t) for t in ('id="sakelar"', 'id="kesiapan"', 'id="pembayaran"',
                                       'id="pendaftaran"', 'id="dukungan"')]
    assert urutan == sorted(urutan)
    assert '<h1 id="judul-admin">Sakelar fitur</h1>' in isi
    assert '<a href="/admin/sakelar" aria-current="page">' in _menu(isi)
    for sid in ("sakelar", "pembayaran", "pendaftaran", "kesiapan", "dukungan"):
        assert utama.count('id="%s"' % sid) == 1, sid
    assert 'id="ringkasan"' not in utama and 'id="buka-transfer"' not in utama
    assert 'id="ai"' not in utama and 'href="#ai"' not in utama


def test_kendali_pembayaran_dan_sakelar_masing_masing_sekali_dan_tidak_ada_form_rekening(transfer, admin):
    dukungan.migrasikan(admin_store.BAWAAN, sekarang=2)  # tanpa skema dukungan kartunya "belum siap" tanpa form
    utama = _utama(minta_admin(transfer, PENGATURAN, admin)[1])
    # Dua kendali pembayaran berbeda (transfer rekening = sakelar fitur; tahap Midtrans = rute layanan): sekali masing-masing.
    assert utama.count('action="/admin/layanan/pembayaran"') == 1
    assert utama.count('action="/admin/layanan/dukungan"') == 1
    # Sakelar transfer tampil satu kali sebagai baris tabel; catatan hanya menautkannya.
    nama_transfer = sakelar_registry.info("PESANAN_TRANSFER_AKTIF").label
    assert utama.count("<strong>%s</strong>" % nama_transfer) == 1
    # Nama transfer hanya muncul di barisnya sendiri (label, tombol i, data-label/data-akibat); tidak dobel di luar baris.
    baris = re.search(r'<li class="admin-sakelar-baris[^"]*" id="s-pesanan_transfer_aktif".*?</div></li>', utama, re.S)
    assert baris is not None
    assert utama.count(nama_transfer) == baris.group(0).count(nama_transfer)
    for nama in fs.NAMA_SAKELAR:  # tiap sakelar tepat satu baris (bukan dobel di ringkasan/checklist)
        assert utama.count('id="s-%s"' % nama.lower()) == 1, nama
    assert 'action="/admin/pesanan/rekening"' not in utama  # form berkata sandi tetap hanya di rutenya
    assert "Ubah rekening" not in utama and 'id="rekening"' not in utama  # kartu lama dibuang; ubah lewat Harga & rekening


def test_baris_rekening_kesiapan_menampilkan_nomor_ter_mask_tanpa_nomor_lengkap(transfer, admin):
    isi = minta_admin(transfer, PENGATURAN, admin)[1]
    kesiapan = _utama(isi).split('id="kesiapan"', 1)[1].split("</section>", 1)[0]
    assert NOMOR[-4:] in kesiapan and "*" * (len(NOMOR) - 4) in kesiapan
    assert NOMOR not in isi and "Rekening transfer" in kesiapan


def test_baris_ai_tidak_ada_lagi_di_pengaturan_layanan(transfer, admin):
    utama = _utama(minta_admin(transfer, PENGATURAN, admin)[1])
    assert "AI: tidak dipakai" not in utama and "admin-ai-tile" not in utama
    assert 'href="/admin/ai"' not in utama and 'id="ai"' not in utama


def test_tautan_antrean_ke_kesiapan_mendarat_di_bagian_kesiapan(transfer, admin):
    import admin_antrean
    jalur, _, fragmen = admin_antrean.JALUR_KESIAPAN.partition("#")
    assert jalur == PENGATURAN and fragmen == "kesiapan"
    kode, isi, _t = minta_admin(transfer, jalur, admin)
    assert kode == 200 and 'id="%s"' % fragmen in isi


def test_pengaturan_basic_auth_baca_saja_tanpa_form_bagian_lain_tampil(transfer):
    kode, isi, _t = minta_mentah(transfer, PENGATURAN, AKUN_ADMIN)
    assert kode == 200
    utama = _utama(isi)
    assert 'name="reauth"' not in utama and 'name="tinjauan"' not in utama
    for sid in ("sakelar", "pendaftaran", "kesiapan", "dukungan"):
        assert 'id="%s"' % sid in utama
    assert 'id="ringkasan"' not in utama and 'id="buka-transfer"' not in utama
    assert "<form" not in utama and not re.findall(r'<button(?![^>]*type="button")', utama)  # filter dan tab type=button


def test_rekening_belum_dipasang_jadi_baris_penting_kesiapan_tanpa_membuang_bagian_lain(tertutup):
    admin = login_admin(tertutup)  # skema rekening belum dimigrasikan di fixture ini
    kode, isi, _t = minta_admin(tertutup, PENGATURAN, admin)
    assert kode == 200
    utama = _utama(isi)
    kesiapan = utama.split('id="kesiapan"', 1)[1].split("</section>", 1)[0]
    assert 'id="rekening"' not in utama and 'id="sakelar"' in utama
    assert "Rekening transfer" in kesiapan and "Sedang tidak bisa dibaca. Coba muat ulang halaman." in kesiapan


def test_tanpa_tautan_rekening_ke_sakelar_dan_kartu_rekening_ada_di_harga(transfer, admin):
    isi = minta_admin(transfer, PENGATURAN, admin)[1]
    assert 'href="/admin/sakelar#rekening"' not in isi
    kode, harga, _t = minta_admin(transfer, "/admin/harga", admin)
    assert kode == 200 and 'id="rekening"' in harga
