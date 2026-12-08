"""F6 (papan P6/P7): Penempatan & peserta dapat tabel peserta aktif, Kelompok Mini jadi daftar dulu.

Yang diuji di sini hanya perubahan tata letak/penempatan blok dan parameter GET fase ini:
- daftar kelompok lebih dulu + chip filter GET (Semua / Ada kursi / Penuh / Ada daftar tunggu) +
  tautan "+ Buat kelompok" ke layar buat (GET ?buat=1) dan jejak "Kelompok Mini › Buat kelompok";
- tombol bertumpuk lama ke butir menu lain (Penempatan, Jadwal Private, Ketersediaan, Pesan WA, Aturan les)
  tidak lagi dirender di halaman ini;
- detail kelompok: judul = nama kelompok, tiga tab GET (Pertemuan / Anggota (n) / Daftar tunggu (n)), form ubah
  dan batal pertemuan identik (action/field/CSRF/tinjauan/konfirmasi) dengan sebelumnya, batal di zona bahaya;
- peserta paket aktif pindah dari /admin/kelas ke /admin/kelas/penempatan-murid;
- section: verifikasi/detail tagihan menyorot "Kotak masuk", halaman kelompok menyorot "Kelompok Mini".

Data sintetis; tanpa kontak, tanpa berkas nyata.
"""
from __future__ import annotations

import base64
import hashlib
from datetime import date, timedelta

import pytest

import admin_http
import admin_pola
import admin_pages
import jadwal_admin_pages as ui
import teacher_style
import jadwal_store as js
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import SANDI_ADMIN  # noqa: F401
from kelas_http_kit import (AWAL, ADMIN, baca_admin, buat_murid, jam, kidup, kmati, minta_mentah,  # noqa: F401
                            server)

DAFTAR = "/admin/kelas"
PENEMPATAN = "/admin/kelas/penempatan-murid"
KELOMPOK = "/admin/kelas/kelompok"
DETAIL = "/admin/kelas/verifikasi"
TAK_ADA = "/admin/tidak-ada"
GURU = "akun_" + "9" * 32
TOKEN = {"csrf": "c", "tinjauan": "t"}
TOKENS = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
# Tujuh tombol bertumpuk lama: tujuannya kini punya butir menu sendiri (Ruang kelas ikut detail Guru, F5).
RUTE_BERTUMPUK = ("/admin/kelas/penempatan-murid", "/admin/kelas/private", "/admin/jadwal/kapasitas",
                  "/admin/jadwal/tetap", "/admin/kelas/pesan-wa", "/admin/kelas/pengaturan-les",
                  "/admin/kelas/ruang-guru")
JUDUL_PAKET_AKTIF = "Peserta paket aktif"


@pytest.fixture()
def siap(kidup):  # noqa: F811
    schema_jadwal.migrasikan(admin_http._path_admin())
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


@pytest.fixture()
def kelompok(siap):
    """Satu kelompok Mini sintetis (8 pertemuan), dibuat langsung di DB admin; mengembalikan id."""
    mulai = date.today() + timedelta(days=7)
    with js.buka(admin_http._path_admin(), tulis_data=True) as kon:
        return js.buat_kelompok(kon, ADMIN, nama="Mini Uji", lokasi="https://meet.google.com/abc-defg-hij",
                                guru_id=GURU, kuota=5, tanggal=mulai.isoformat(), jam="16:00", sekarang=AWAL)


def _utama(isi: str) -> str:
    """Isi <main> saja; menu samping juga memuat tautan butir menu yang sama."""
    return isi.split('id="konten-admin"', 1)[1]


# --- render: daftar kelompok dulu, chip filter, form di balik tombol ----------------------------

def _kelompok_render(nama="Mini A", terisi=1, kuota=5, **tambahan) -> dict:
    dasar = {"id": "klp_" + "a" * 32, "nama": nama, "lokasi": "https://zoom.us/j/1", "guru_id": GURU,
             "kuota": kuota, "terisi": terisi, "berikut": "2026-11-28T02:00:00"}
    return {**dasar, **tambahan}


def test_daftar_kelompok_memuat_nama_guru_pertemuan_kursi_dan_aksi_buka():
    isi = ui.blok_daftar([_kelompok_render()], {GURU: "guru-satu"}, TOKEN)
    assert "Mini A" in isi and "guru-satu" in isi and "1/5" in isi
    assert 'href="%s?id=%s"' % (KELOMPOK, "klp_" + "a" * 32) in isi
    assert "28 November 2026 pukul 09.00 WIB" in isi and "Buka" in isi
    # tabel beraksi wajib bisa jadi kartu di HP.
    assert "admin-tabel-kartu" in isi and 'data-l="Aksi"' in isi


def test_chip_filter_menghitung_dan_menyaring_kelompok():
    daftar = [_kelompok_render(nama="Grup Longgar", terisi=1), _kelompok_render(nama="Grup Padat", terisi=5)]
    tunggu = {"klp_" + "a" * 32: 2}
    semua = ui.blok_daftar(daftar, {GURU: "guru-satu"}, TOKEN, tunggu=tunggu)
    assert "Grup Longgar" in semua and "Grup Padat" in semua
    for label in ("Semua", "Ada kursi", "Penuh", "Ada daftar tunggu"):
        assert label in semua
    assert 'href="%s?mini=kursi"' % DAFTAR in semua
    # kedua baris memakai id sintetis yang sama, jadi keduanya membaca peta tunggu yang sama
    assert "2 menunggu" in semua

    kursi = ui.blok_daftar(daftar, {GURU: "guru-satu"}, TOKEN, filter="kursi", tunggu=tunggu)
    assert "Grup Longgar" in kursi and "Grup Padat" not in kursi
    penuh = ui.blok_daftar(daftar, {GURU: "guru-satu"}, TOKEN, filter="penuh", tunggu=tunggu)
    assert "Grup Padat" in penuh and "Grup Longgar" not in penuh
    ada_tunggu = ui.blok_daftar(daftar, {GURU: "guru-satu"}, TOKEN, filter="tunggu", tunggu=tunggu)
    assert "Grup Longgar" in ada_tunggu and "Grup Padat" in ada_tunggu
    tanpa_tunggu = ui.blok_daftar(daftar, {GURU: "guru-satu"}, TOKEN, filter="tunggu")
    assert "Tidak ada kelompok di filter ini" in tanpa_tunggu


def test_chip_filter_aktif_ditandai_dan_filter_asing_jatuh_ke_semua():
    aktif = ui.blok_daftar([_kelompok_render()], {GURU: "guru-satu"}, TOKEN, filter="penuh")
    assert 'aria-current="true" href="%s?mini=penuh"' % DAFTAR in aktif
    asing = ui.blok_daftar([_kelompok_render()], {GURU: "guru-satu"}, TOKEN, filter="asing")
    assert 'aria-current="true" href="%s"' % DAFTAR in asing


def test_form_buat_kelompok_ada_di_kepala_halaman_dengan_jejak():
    """Mockup 7 Des: "+ Buat kelompok" di kepala = tautan ke layar buat (?buat=1); form dan jejak pindah ke sana."""
    isi = ui.aksi_kepala({GURU: "guru-satu"})
    assert "+ Buat kelompok" in isi and 'href="%s"' % ui.RUTE_BUAT in isi
    assert "<details" not in isi and "<form" not in isi
    buat = ui.halaman_buat(TOKEN, {GURU: "guru-satu"})
    # form buat kelompok yang sudah ada: field dan tombolnya tidak berubah
    for field in ('name="nama"', 'name="lokasi"', 'name="guru_id"', 'name="kuota"', 'name="tanggal"',
                  'name="jam"'):
        assert field in buat
    assert "Buat kelompok + 8 pertemuan" in buat and 'name="reauth"' not in buat
    assert 'href="%s"' % ui.RUTE_DAFTAR in buat
    # mockup L.mini: kosong daftar menawarkan "+ Buat kelompok" di dalam kartu kosong
    daftar = ui.blok_daftar([], {GURU: "guru-satu"}, TOKEN)
    assert "Belum ada kelompok Mini" in daftar and "+ Buat kelompok" in daftar


def test_tombol_bertumpuk_lama_tidak_dirender_lagi():
    isi = ui.blok_daftar([_kelompok_render()], {GURU: "guru-satu"}, TOKEN)
    for jalur in RUTE_BERTUMPUK:
        assert 'href="%s"' % jalur not in isi, jalur


def test_kosong_tanpa_guru_tidak_menawarkan_buat_dan_jujur():
    isi = ui.blok_daftar([], {}, TOKEN)
    assert ui.COPY_TANPA_GURU in isi and "+ Buat kelompok" not in isi
    assert 'action="%s"' % KELOMPOK not in isi


# --- render: detail kelompok bertab ------------------------------------------------------------

def _sesi(ke: int, mulai: str, dibatalkan: int = 0) -> dict:
    return {"id": ke, "ke": ke, "mulai": mulai, "menit": 60, "dibatalkan": dibatalkan}


def _detail(sesi=None, anggota=None) -> dict:
    return {"kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Mini Sore", "lokasi": "Ruang 1",
                         "guru_id": GURU, "kuota": 5},
            "anggota": anggota or [], "sesi": sesi if sesi is not None else
            [_sesi(i, "2026-12-%02dT09:30:00" % i) for i in range(1, 9)], "terisi": 2}


def _entri_tunggu(urutan: int, oid: str):
    from jadwal_tunggu_mini import EntriAdmin
    return EntriAdmin(urutan, oid, "2026-11-29T02:00:00", urutan, False)


def test_detail_kelompok_judul_nama_dan_tiga_tab_get():
    isi = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS)
    assert isi.index("Mini Sore") < isi.index(ui.COPY_TAB_PERTEMUAN)
    assert "Kelompok Mini</a> &rsaquo; Mini Sore" in isi
    assert "Pertemuan</a>" in isi and "Anggota (2)" in isi and "Daftar tunggu (0)" in isi
    assert 'href="%s?id=%s&amp;tab=anggota"' % (KELOMPOK, "klp_" + "a" * 32) in isi
    assert 'href="%s?id=%s"' % (KELOMPOK, "klp_" + "a" * 32) in isi


def test_tab_pertemuan_punya_ubah_per_baris_dalam_details():
    isi = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS)
    assert isi.count('action="/admin/kelas/pertemuan"') == 8
    assert isi.count('action="/admin/kelas/pertemuan/batal"') == 8
    assert isi.count("<details") >= 8 and ">Ubah</summary>" in isi
    assert "Delapan pertemuan" in isi and "admin-tabel-kartu" in isi
    assert 'data-l="Ke"' in isi and 'data-l="Aksi"' in isi


def test_form_ubah_dan_batal_pertemuan_identik_dengan_sebelumnya():
    isi = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS)
    assert isi.count('name="pertemuan_id"') == 16          # 8 form ubah + 8 form batal
    assert isi.count('name="tanggal"') == 8 and isi.count('name="jam"') == 8
    assert isi.count('name="batal"') == 8 and 'value="1"' in isi
    # 16 form pertemuan; "Ubah kelompok" pindah ke kepala halaman (aksi_ubah_kelompok) dan punya token sendiri
    assert isi.count('name="csrf" value="c"') == 16 and isi.count('name="tinjauan" value="t"') == 16
    kepala = ui.aksi_ubah_kelompok(TOKENS["ubah"], _detail()["kelompok"], {GURU: "guru-satu"})
    assert kepala.count('name="csrf" value="c"') == 1 and 'name="nama"' in kepala
    # 09.30 UTC = 16.30 WIB: nilai awal form ubah pertemuan tetap jam WIB
    assert 'value="2026-12-01"' in isi and 'value="16:30"' in isi
    assert 'name="reauth"' not in isi


def test_batalkan_pertemuan_di_zona_bahaya_dengan_konfirmasi_yang_sama():
    isi = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS)
    assert isi.count("admin-zona-bahaya") == 8
    assert 'data-konfirmasi="%s"' % ui.COPY_BATAL in isi
    assert 'class="admin-tombol admin-bahaya" type="submit">Batalkan</button>' in isi
    assert admin_pola.zona_bahaya(ui.COPY_BATAL_DETAIL, "")[:40] in isi


def test_pertemuan_dibatalkan_tombolnya_aktifkan_dan_konfirmasi_aktifkan():
    isi = ui.halaman_kelompok(_detail([_sesi(1, "2026-12-01T09:30:00", dibatalkan=1)]), {GURU: "guru-satu"},
                              TOKENS)
    assert 'data-konfirmasi="%s"' % ui.COPY_AKTIFKAN in isi
    assert 'class="admin-tombol" type="submit">Aktifkan</button>' in isi
    assert 'value="0"' in isi


def test_tab_anggota_menampilkan_tabel_kartu_dan_tautan_detail_tagihan():
    anggota = [{"order_id": "kor_" + "b" * 32, "siswa_id": 12, "paket": "mini",
                "berakhir": "2026-12-20T10:00:00"}]
    isi = ui.halaman_kelompok(_detail(anggota=anggota), {GURU: "guru-satu"}, TOKENS, tab="anggota")
    assert "kor_" + "b" * 32 in isi and "Anak #12" in isi
    assert "admin-antrean-item" in isi and "Belum ada pertemuan." not in isi
    pertemuan = ui.halaman_kelompok(_detail(anggota=anggota), {GURU: "guru-satu"}, TOKENS)
    assert "kor_" + "b" * 32 not in pertemuan


def test_tab_daftar_tunggu_menampilkan_entri_dan_hapus_dengan_konfirmasi():
    oid = "kor_" + "c" * 32
    isi = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, {**TOKENS, "hapus_tunggu": {1: TOKEN}},
                              tunggu=(_entri_tunggu(1, oid),), tab="tunggu")
    assert "Daftar tunggu (1)" in isi and oid[:12] in isi
    assert 'action="/admin/kelas/kelompok/tunggu/hapus"' in isi
    assert 'data-konfirmasi="%s"' % ui.COPY_HAPUS_TUNGGU in isi
    gagal = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS, tunggu=None, tab="tunggu")
    assert ui.COPY_TUNGGU_GAGAL in gagal and "Daftar tunggu</a>" in gagal


def test_tab_asing_jatuh_ke_pertemuan():
    asing = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS, tab="asing")
    biasa = ui.halaman_kelompok(_detail(), {GURU: "guru-satu"}, TOKENS)
    assert asing == biasa


# --- HTTP: filter GET, tab GET, section, dan tombol lama ---------------------------------------

def test_halaman_kelompok_tab_get_200_dan_tab_asing_404(siap, admin, kelompok):
    for tab in ui.TAB_KELOMPOK:
        kode, isi, _ = minta_admin(siap, "%s?id=%s&tab=%s" % (KELOMPOK, kelompok, tab), admin)
        assert kode == 200, tab
        assert "Mini Uji" in isi
    assert minta_admin(siap, "%s?id=%s&tab=asing" % (KELOMPOK, kelompok), admin)[0] == 404


def test_halaman_kelompok_judul_adalah_nama_kelompok(siap, admin, kelompok):
    kode, isi, _ = minta_admin(siap, "%s?id=%s" % (KELOMPOK, kelompok), admin)
    assert kode == 200
    assert "<title>Mini Uji ·" in isi and '<h1 id="judul-admin">Mini Uji</h1>' in isi


def test_menu_menyorot_kelompok_mini_untuk_halaman_kelompok(siap, admin, kelompok):
    _, isi, _ = minta_admin(siap, "%s?id=%s" % (KELOMPOK, kelompok), admin)
    assert 'href="%s" aria-current="page"' % DAFTAR in isi
    assert 'href="/admin/pesanan" aria-current="page"' not in isi


def test_verifikasi_bukti_menyorot_kotak_masuk_bukan_kelompok_mini(siap, admin):
    import admin_store
    import kelas_kit
    import pesanan
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oid = kelas_kit.lunas(kon, siswa=1, n=1).order_id
    kode, isi, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, oid), admin)
    assert kode == 200
    assert 'href="/admin/pesanan" aria-current="page"' in isi
    assert 'href="%s" aria-current="page"' % DAFTAR not in isi


def test_filter_mini_get_asing_404_dan_yang_sah_200(siap, admin):
    for nilai in ("semua", "kursi", "penuh", "tunggu"):
        assert minta_admin(siap, "%s?mini=%s" % (DAFTAR, nilai), admin)[0] == 200
    assert minta_admin(siap, "%s?mini=asing" % DAFTAR, admin)[0] == 404


def test_tombol_bertumpuk_lama_tidak_ada_di_isi_admin_kelas(siap, admin):
    _, isi, _ = minta_admin(siap, DAFTAR, admin)
    utama = _utama(isi)
    for jalur in RUTE_BERTUMPUK:
        assert 'href="%s"' % jalur not in utama, jalur
    # S2: aksi kepala (kanan atas) sehingga berada sebelum <main>, bukan di dalamnya.
    assert "+ Buat kelompok" in isi and "Kelompok Mini Class: maksimal 5 anak" in isi


def test_peserta_paket_aktif_tampil_di_penempatan_bukan_di_kelompok_mini(siap, admin):
    import kelas_kit
    import pesanan
    import admin_store
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_kit.lunas(kon, siswa=1, n=1)
    kode, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    assert kode == 200 and JUDUL_PAKET_AKTIF in isi and "Mini Class" in isi
    assert JUDUL_PAKET_AKTIF not in _utama(minta_admin(siap, DAFTAR, admin)[1])


def test_penempatan_memuat_langkah_murid_lama_tanpa_blok_kenapa(siap, admin):
    # S1: blok "Kenapa?"/banner dibuang sesuai mockup; langkah + aksi "Masukkan murid lama" tetap ada.
    _, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    assert "Kenapa?" not in isi and 'class="pen-banner"' not in isi
    assert "Masukkan murid lama" in isi and "Aturan kode murid" in isi and "pen-langkah" in isi


def test_non_admin_404_identik_untuk_halaman_f6(siap):
    acuan = minta_mentah(siap, TAK_ADA, None)[:2]
    for jalur in (DAFTAR, PENEMPATAN, "%s?id=%s" % (KELOMPOK, "klp_" + "a" * 32)):
        for akun in (None, ("guru", "sandi-guru-panjang-123")):
            assert minta_mentah(siap, jalur, akun)[:2] == acuan, (jalur, akun)


def test_daftar_kelompok_tanpa_antrean_bukti_dan_banner_hasil_tetap(siap, admin):
    """S2: antrean bukti Paket Belajar tampil di Kotak masuk; rute ini tetap tujuan PRG Setujui/Tolak."""
    murid = buat_murid(siap, "murid-f6", "Anak F6")
    from kelas_http_kit import buat_dan_unggah
    from bukti_kit import JPEG
    oid = buat_dan_unggah(siap, murid, "mini", JPEG)
    _, isi, _ = minta_admin(siap, DAFTAR, admin)
    assert "Menunggu verifikasi" not in _utama(isi)
    _, kotak, _ = minta_admin(siap, "/admin/pesanan", admin)
    assert "Menunggu verifikasi" in kotak and oid in kotak
    _, hasil, _ = minta_admin(siap, "%s?hasil=kelas_setuju" % DAFTAR, admin)
    assert "Bukti disetujui. Paket langsung aktif." in hasil
    assert len(baca_admin("SELECT id FROM kelas_order WHERE id=?", (oid,))) == 1


def test_checker_isian_jadwal_terpasang_dengan_csp_yang_cocok(siap, admin, kelompok):
    """Checker hanya membantu mengisi; aturan dan CSP tetap berasal dari server."""
    gabung = teacher_style.SKRIP_MATA_SANDI + admin_pages.SKRIP_KONFIRMASI_LOGIN + ui.SKRIP_CEK_JADWAL
    sidik = "sha256-" + base64.b64encode(hashlib.sha256(gabung.encode()).digest()).decode()
    for jalur in (DAFTAR + "?buat=1", "%s?id=%s" % (KELOMPOK, kelompok)):
        kode, isi, tajuk = minta_admin(siap, jalur, admin)
        assert kode == 200
        assert 'data-cek-jadwal="1"' in isi
        assert 'data-sekarang="' in isi
        assert ui.SKRIP_CEK_JADWAL in isi
        assert sidik in tajuk["Content-Security-Policy"]
    assert "data-ringkas-jadwal" in minta_admin(siap, DAFTAR + "?buat=1", admin)[1]
    assert "Periksa isian:" in ui.SKRIP_CEK_JADWAL
    assert "zoom" in ui.SKRIP_CEK_JADWAL and "meet.google.com" in ui.SKRIP_CEK_JADWAL
