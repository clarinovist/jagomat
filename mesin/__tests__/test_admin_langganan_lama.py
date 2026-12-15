"""Halaman Langganan lama: akun paket baru terbuka tanpa galat, akun terhapus tidak memenuhi daftar, menu hilang saat kosong.

Semua akun dan tagihan di sini SINTETIS.
"""
import sqlite3
from types import SimpleNamespace

import admin_antrean_pages
import admin_launch_pages as ui
import admin_launch_service as guard
import admin_pages
import admin_sinyal_cache
import admin_store
import admin_subscription
import auth
import subscription_package_store as paket
import subscription_store as store
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401
from test_subscription_store import ON

T1 = 1_700_000_000
SANDI_CONTOH = "sandi-contoh-panjang"
MENU = '<span class="admin-nav-label-menu">Langganan lama</span>'
HALAMAN = "/admin?section=langganan"
RUTE_TINDAKAN = ("/admin/layanan/periksa", "/admin/layanan/tutup", "/admin/layanan/transisi")


def _dump(path):
    with sqlite3.connect(path) as kon:
        return tuple(kon.iterdump())


def _adopsi(akun_id, urut, kini):
    admin_store.siapkan(admin_store.BAWAAN, paket_v2=True)
    paket.adopsi(admin_store.BAWAAN, akun_id, operasi_id="adopsi_lama_%03d" % urut, sekarang=kini, sakelar=ON)


def _enroll(akun_id, urut):
    store.enroll(admin_store.BAWAAN, akun_id, sumber_id="transisi_lama_%03d" % urut, asal="transisi",
                 mulai=T1 + urut, peran="guru", promo_lama=False, sakelar=ON)


def _akun_lama(nama, urut):
    """Akun contoh seperti di produksi: tercatat di langganan lama dan sudah memakai paket baru."""
    auth.tambah_akun(nama, SANDI_CONTOH, "guru")
    akun_id = auth.cari_akun(nama)["id_akun"]
    _enroll(akun_id, urut)
    _adopsi(akun_id, urut, T1 + urut + 1)
    admin_sinyal_cache.kosongkan()
    return akun_id


def _tagihan_ditutup(server, akun_id):
    """Satu tagihan lama yang ditutup tanpa pembayaran, lalu akunnya pindah ke paket baru."""
    path = admin_store.BAWAAN
    _enroll(akun_id, 1)
    store.atur_cakupan(path, akun_id, (server.siswa_c,), operasi_id="cakupan_lama_001", revisi=0, sekarang=T1 + 1,
                       pemilik_profil=lambda _: akun_id, sakelar=ON)
    tagihan = store.buat_invoice(path, akun_id, invoice_id="inv_" + "a" * 32, idempotency_key="idem_" + "a" * 32,
                                 provider="midtrans", channel="qris", merchant="M_SINTETIS", sekarang=T1 + 1,
                                 kedaluwarsa=T1 + 100, sakelar=ON)
    admin_store.siapkan(path, paket_v2=True)
    admin_store.migrasikan_penutupan_tagihan(path)
    penutup = auth.tambah_akun_dan_principal("Admin-Penutup", SANDI_CONTOH, "admin")
    guard.tutup_tagihan(path, auth.BERKAS_SANDI, penutup, operasi="op_" + "8" * 32, akun_id=akun_id,
                        invoice_id=tagihan["invoice_id"], target_revisi=auth.revisi_auth(auth.cari_akun("Ortu-C")),
                        sekarang=T1 + 1000, sakelar=ON)
    _adopsi(akun_id, 1, T1 + 1001)


# --- detail akun --------------------------------------------------------------------------------

def test_detail_akun_paket_baru_terbuka_baca_saja_dan_tanpa_tulis(server):
    # Arrange
    akun_id = _akun_lama("Lama-Satu", 1)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    awal = _dump(admin_store.BAWAAN)

    # Act
    kode, isi, _ = _minta(server, HALAMAN + "&id=" + akun_id, cookie=token)

    # Assert: dulu halaman ini galat karena akunnya sudah memakai paket baru.
    assert kode == 200
    assert "Lama-Satu" in isi and "Sudah pindah ke paket baru" in isi and "Tidak ada tagihan lama." in isi
    assert "Status akses" not in isi and "Masa coba" not in isi
    for rute in RUTE_TINDAKAN:
        assert rute not in isi, rute
    assert _dump(admin_store.BAWAAN) == awal


def test_detail_akun_paket_baru_menampilkan_tagihan_lama_tanpa_tindakan(server):
    akun_id = auth.cari_akun("Ortu-C")["id_akun"]
    _tagihan_ditutup(server, akun_id)
    token = _login(server, "Admin-C", SANDI_ADMIN)

    kode, isi, _ = _minta(server, HALAMAN + "&id=" + akun_id, cookie=token)

    assert kode == 200 and "Ditutup tanpa pembayaran" in isi
    for rute in RUTE_TINDAKAN:
        assert rute not in isi, rute


def test_detail_akun_tanpa_catatan_tetap_404(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)

    assert _minta(server, HALAMAN + "&id=" + auth.cari_akun("Ortu-C")["id_akun"], cookie=token)[0] == 404
    assert _minta(server, HALAMAN + "&id=akun_" + "f" * 32, cookie=token)[0] == 404


def test_tagihan_akun_paket_baru_tidak_ditawarkan_untuk_diperiksa_atau_ditutup(server, monkeypatch):
    # Arrange: catatan penutupannya dibuat tidak terbaca, jadi tagihannya tampak kedaluwarsa dan belum ditutup.
    # Pada model lama keadaan ini memunculkan tombol Tutup tagihan; di sini hanya penjaga paket baru yang menahannya.
    akun_id = auth.cari_akun("Ortu-C")["id_akun"]
    _tagihan_ditutup(server, akun_id)
    principal = auth.tambah_akun_dan_principal("Admin-Baca", SANDI_CONTOH, "admin")
    skema_asli = admin_subscription.skema
    monkeypatch.setattr(admin_subscription, "skema", SimpleNamespace(
        **{**vars(skema_asli), "tersedia_penutupan": lambda _kon: False}))

    def tindakan():
        hasil = admin_subscription.detail(admin_store.BAWAAN, auth.BERKAS_SANDI, principal, akun_id, sekarang=T1 + 5000)
        return hasil, [(i["ditutup"], i["dapat_periksa"], i["dapat_ditutup"]) for i in hasil["invoices"]]

    # Act
    hasil, baris = tindakan()
    monkeypatch.setattr(admin_subscription, "_sudah_paket_baru", lambda _kon, _akun: False)
    _model_lama, baris_model_lama = tindakan()

    # Assert: tanpa penjaga, tagihan yang sama memang bisa ditutup.
    assert hasil["paket_baru"] is True and hasil["akses"] is None
    assert baris == [(None, False, False)]
    assert baris_model_lama == [(None, False, True)]


# --- daftar -------------------------------------------------------------------------------------

def test_daftar_hanya_akun_yang_masih_ada_dan_menyebut_yang_dihapus(server):
    # Arrange
    tetap = _akun_lama("Lama-Tetap", 1)
    hilang = _akun_lama("Lama-Hilang", 2)
    assert auth.hapus_akun_guru("Lama-Hilang")
    token = _login(server, "Admin-C", SANDI_ADMIN)

    # Act
    kode, isi, _ = _minta(server, HALAMAN, cookie=token)

    # Assert
    assert kode == 200 and tetap in isi and hilang not in isi
    assert "1 tercatat" in isi and "Akun tidak tersedia" not in isi
    assert "1 akun lain sudah dihapus. Catatannya tetap disimpan." in isi


def test_detail_akun_terhapus_tetap_terbaca_dan_menyebut_dihapus(server):
    akun_id = _akun_lama("Lama-Hilang", 1)
    assert auth.hapus_akun_guru("Lama-Hilang")
    token = _login(server, "Admin-C", SANDI_ADMIN)

    kode, isi, _ = _minta(server, HALAMAN + "&id=" + akun_id, cookie=token)

    assert kode == 200 and "Akun sudah dihapus" in isi and "Lama-Hilang" not in isi


def test_pencarian_tanpa_hasil_berbeda_dari_daftar_kosong(server):
    _akun_lama("Lama-Satu", 1)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    csrf = _hidden(_minta(server, HALAMAN, cookie=token)[1], "csrf")

    kode, isi, _ = _minta(server, "/admin/layanan/cari", cookie=token, data=dict(csrf=csrf, cari="tidak-ada-begini"))

    assert kode == 200 and "Tidak ada akun yang cocok" in isi and "Tidak ada langganan lama" not in isi


def test_daftar_kosong_tanpa_kode_internal():
    isi = ui.daftar_langganan([], 0, halaman=1, cari="", csrf="c", terhapus=2)

    assert "Tidak ada langganan lama" in isi and "2 akun lain sudah dihapus" in isi
    for jargon in ("K9", "paywall", "enrollment", "Panel ini"):
        assert jargon not in isi, jargon


def test_kolom_tagihan_membedakan_lunas_belum_dibayar_dan_ditutup():
    assert ui._teks_tagihan({"tagihan": 0}) == "—"
    assert ui._teks_tagihan({"tagihan": 2, "tagihan_terbuka": 1, "hak_akses": 1}) == "2 · belum dibayar"
    assert ui._teks_tagihan({"tagihan": 2, "tagihan_terbuka": 0, "hak_akses": 2}) == "2 · lunas"
    assert ui._teks_tagihan({"tagihan": 1, "tagihan_terbuka": 0, "hak_akses": 0}) == "1 · ditutup tanpa dibayar"
    assert ui._teks_tagihan({"tagihan": 3, "tagihan_terbuka": 0, "hak_akses": 2}) == "3 · 2 lunas"


def test_hitung_tagihan_yang_ditutup_bukan_tagihan_terbuka(server):
    akun_id = auth.cari_akun("Ortu-C")["id_akun"]
    _tagihan_ditutup(server, akun_id)

    with admin_store.buka_baca(admin_store.BAWAAN) as kon:
        hasil = admin_subscription._hitung_tagihan(kon, [akun_id])

    assert hasil[akun_id] == {"tagihan": 1, "tagihan_terbuka": 0, "hak_akses": 0}


# --- menu ---------------------------------------------------------------------------------------

def _menu(sinyal, section="laporan"):
    return admin_pages.halaman_admin(section, "", pengguna="contoh", sinyal=sinyal).decode()


def test_menu_langganan_lama_hilang_hanya_bila_terbukti_kosong():
    tampil = admin_antrean_pages.SinyalNav(langganan_lama=True)
    kosong = admin_antrean_pages.SinyalNav(langganan_lama=False)

    assert MENU in _menu(tampil) and "Lainnya (2)" in _menu(tampil)
    assert MENU not in _menu(kosong) and "Lainnya (1)" in _menu(kosong)
    # Belum terbaca (None) atau antrean galat (SinyalNav bawaan): menu tetap tampil, bukan ditebak kosong.
    assert MENU in _menu(None) and MENU in _menu(admin_antrean_pages.SinyalNav())
    # Halamannya sedang dibuka lewat tautan langsung: butirnya tetap tampil supaya jelas sedang di mana.
    assert MENU in _menu(kosong, "langganan")


def test_menu_mengikuti_akun_yang_masih_ada_di_halaman_nyata(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    admin_sinyal_cache.kosongkan()
    assert MENU not in _minta(server, "/admin?section=riwayat", cookie=token)[1]

    _akun_lama("Lama-Satu", 1)
    assert MENU in _minta(server, "/admin?section=riwayat", cookie=token)[1]
    assert MENU in _minta(server, "/admin?section=ringkasan", cookie=token)[1]

    assert auth.hapus_akun_guru("Lama-Satu")
    admin_sinyal_cache.kosongkan()
    assert MENU not in _minta(server, "/admin?section=riwayat", cookie=token)[1]
    assert MENU not in _minta(server, "/admin?section=ringkasan", cookie=token)[1]


def test_catatan_tidak_terbaca_menu_tetap_tampil(server, monkeypatch):
    def gagal(*_a, **_k):
        raise sqlite3.OperationalError("gagal sintetis")

    monkeypatch.setattr(admin_subscription, "hitung_akun", gagal)
    admin_sinyal_cache.kosongkan()
    token = _login(server, "Admin-C", SANDI_ADMIN)

    kode, isi, _ = _minta(server, "/admin?section=riwayat", cookie=token)

    assert kode == 200 and MENU in isi
