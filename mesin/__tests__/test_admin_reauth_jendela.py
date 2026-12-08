"""FK sandi admin 15 menit + JS kunci Setujui: negatif, ujung-ke-ujung, dan CSP (2 Des 2026).

Server loopback, akun/order/berkas SINTETIS. Jendela hanya hidup di memori proses; tiap tes
mengosongkannya supaya tidak ada kebocoran antar-tes. Tidak ada jaringan nyata, tidak ada
penulisan ke data produksi.
"""
from __future__ import annotations

import base64
import hashlib
import html
import re
import sys
import time
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_http  # noqa: E402
import admin_reauth_jendela as jendela  # noqa: E402
import admin_verifikasi_browser as browser  # noqa: E402
import auth  # noqa: E402
import admin_security  # noqa: E402
import admin_store  # noqa: E402
import pesanan_rekening  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin  # noqa: E402
from admin_transfer_kit import (  # noqa: E402
    AKSI_SETUJUI, REKENING, SETUJUI, VERIFIKASI, form_detail, id_bukti_terakhir,
    isian_rekening, kirim_putusan, kirim_rekening, order_menunggu, token_putusan, token_rekening,
)
from bukti_kit import JPEG  # noqa: E402
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, keluarga, minta_mentah  # noqa: E402
from harian_kit import buat as buat_harian, buat_murid as buat_murid_harian  # noqa: E402
from harian_kit import hidup, jam, mati, unggah as unggah_harian  # noqa: E402
from kelas_http_kit import buat_dan_unggah, buat_murid as buat_murid_kelas  # noqa: E402
from kelas_http_kit import kmati, kidup  # noqa: E402
from pesanan_http_kit import tertutup  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402
    AKUN_B, kirim_bukti, ledger, server, siap_tagihan, transfer,
)
from sessions import Principal  # noqa: E402


@pytest.fixture(autouse=True)
def jendela_bersih():
    """Jendela bersih sebelum dan sesudah tiap tes (state global proses)."""
    with jendela._KUNCI:
        jendela._JENDELA.clear()
    yield
    with jendela._KUNCI:
        jendela._JENDELA.clear()


def _principal(revisi=7, peran="admin", id_akun="akun_admin", metode="cookie"):
    return Principal("pengelola", peran, id_akun, revisi, metode)


def _jam_palsu(monkeypatch, awal=1000.0):
    """Jam monotonic hanya untuk modul jendela; jam sistem dan server tidak diubah."""
    keadaan = {"nilai": awal}
    monkeypatch.setattr(jendela, "time", types.SimpleNamespace(monotonic=lambda: keadaan["nilai"]))
    return keadaan


def _skrip_dan_csp(isi, tajuk):
    skrip = re.findall(r"<script>(.*?)</script>", isi, re.S)
    assert len(skrip) == 1
    hash_skrip = base64.b64encode(hashlib.sha256(skrip[0].encode("utf-8")).digest()).decode("ascii")
    assert "'sha256-%s'" % hash_skrip in tajuk["Content-Security-Policy"]
    return skrip[0]


def _order_baru(transfer):
    """Order kedua milik akun lain: akun pertama sudah punya bukti, jadi tidak bentrok dengan aturan unggah."""
    with ledger() as kon:
        sebelum = {r[0] for r in kon.execute("SELECT order_id FROM pesanan_order")}
    siap_tagihan(transfer, akun=AKUN_B)
    assert kirim_bukti(transfer, JPEG, AKUN_B)[0] == 303
    with ledger() as kon:
        sesudah = {r[0] for r in kon.execute("SELECT order_id FROM pesanan_order")}
    return (sesudah - sebelum).pop()


def _buka_lewat_http(transfer, admin):
    """Buka jendela seperti admin sungguhan: POST Setujui dengan sandi yang benar."""
    order = order_menunggu(transfer)
    data = token_putusan(admin, AKSI_SETUJUI, order, id_bukti_terakhir(order))
    kode, _isi, tajuk = minta_mentah(transfer, SETUJUI, None, data, {"Cookie": "osn_sesi=" + admin})
    assert (kode, tajuk["Location"].startswith("/admin/pesanan")) == (303, True)
    return _order_baru(transfer)


# --- unit: jendela --------------------------------------------------------------------------

def test_buka_sah_dan_habis_setelah_15_menit(monkeypatch):
    jam = _jam_palsu(monkeypatch)
    p = _principal()
    assert jendela.buka("tokoh-sesi", p)
    assert jendela.sah("tokoh-sesi", p)
    assert jendela.sisa_detik("tokoh-sesi", p) == jendela.DURASI_DETIK == 900
    jam["nilai"] += 899
    assert jendela.sah("tokoh-sesi", p) and jendela.sisa_detik("tokoh-sesi", p) == 1
    jam["nilai"] += 1
    assert not jendela.sah("tokoh-sesi", p) and jendela.sisa_detik("tokoh-sesi", p) == 0
    assert not jendela._JENDELA  # entri kedaluwarsa dibersihkan saat akses


def test_habis_menandai_jendela_lewat_sampai_dibuka_lagi_atau_ditutup(monkeypatch):
    jam = _jam_palsu(monkeypatch)
    p = _principal()
    assert jendela.buka("tokoh-sesi", p) and not jendela.habis("tokoh-sesi", p)
    jam["nilai"] += jendela.DURASI_DETIK
    assert not jendela.sah("tokoh-sesi", p) and jendela.habis("tokoh-sesi", p)
    assert jendela.buka("tokoh-sesi", p) and not jendela.habis("tokoh-sesi", p)
    jam["nilai"] += jendela.DURASI_DETIK
    assert jendela.habis("tokoh-sesi", p)
    jendela.tutup("tokoh-sesi")
    assert not jendela.habis("tokoh-sesi", p)


def test_durasi_tidak_sliding_walau_dibaca_berkali_kali(monkeypatch):
    jam = _jam_palsu(monkeypatch)
    p = _principal()
    jendela.buka("token-sesi", p)
    for _ in range(3):
        jam["nilai"] += 240
        assert jendela.sah("token-sesi", p)
    assert jendela.sisa_detik("token-sesi", p) < jendela.DURASI_DETIK
    jam["nilai"] += 181
    assert not jendela.sah("token-sesi", p)


def test_revisi_auth_berubah_membatalkan_jendela(monkeypatch):
    _jam_palsu(monkeypatch)
    jendela.buka("token-sesi", _principal(revisi=7))
    assert not jendela.sah("token-sesi", _principal(revisi=8))
    assert jendela.sisa_detik("token-sesi", _principal(revisi=8)) == 0


def test_token_lain_dan_kunci_tanpa_token_mentah(monkeypatch):
    _jam_palsu(monkeypatch)
    p = _principal()
    jendela.buka("rahasia-token-sesi", p)
    assert not jendela.sah("token-lain", p)
    assert not jendela.sah("", p)
    assert "rahasia-token-sesi" not in repr(jendela._JENDELA)
    assert list(jendela._JENDELA) == [hashlib.sha256(b"rahasia-token-sesi").hexdigest()]


def test_peran_bukan_admin_tidak_sah(monkeypatch):
    _jam_palsu(monkeypatch)
    guru = _principal(peran="guru")
    assert not jendela.buka("token-sesi", guru)
    jendela.buka("token-sesi", _principal())
    assert not jendela.sah("token-sesi", guru)


def test_tutup_token_dan_tutup_akun(monkeypatch):
    _jam_palsu(monkeypatch)
    p = _principal()
    jendela.buka("satu", p)
    jendela.buka("dua", p)
    jendela.buka("lain", _principal(id_akun="akun_lain"))
    jendela.tutup("satu")
    assert not jendela.sah("satu", p) and jendela.sah("dua", p)
    jendela.tutup_akun("akun_admin")
    assert not jendela.sah("dua", p) and jendela.sah("lain", _principal(id_akun="akun_lain"))


def test_daftar_putih_hanya_aksi_rutin():
    rutin = {
        "setujui_transfer", "tolak_transfer", "setujui_langganan", "tolak_langganan",
        "setujui_kelas", "tolak_kelas", "jadwal_private_setujui", "jadwal_private_tolak",
        "jadwal_kelompok_buat", "jadwal_kelompok_ubah", "jadwal_tempatkan", "jadwal_lepas",
        "jadwal_pertemuan_ubah",
    }
    berat = {
        "ubah_harga", "ubah_rekening", "account_password_reset", "account_session_revoke",
        "account_delete", "hapus_profil_guru", "tutup_tagihan", "honor_aturan", "lembaga_bubarkan",
        "pengaturan_les_simpan",
    }
    assert rutin <= jendela.AKSI_DIINGATKAN
    assert not (berat & jendela.AKSI_DIINGATKAN)


# --- HTTP: bukti ----------------------------------------------------------------------------

def test_bukti_sandi_benar_membuka_jendela_lalu_form_tanpa_sandi(transfer, admin):
    order = _buka_lewat_http(transfer, admin)
    kode, isi, tajuk = minta_admin(transfer, "%s?order=%s" % (VERIFIKASI, order), admin)
    assert (kode, tajuk["Content-Type"].split(";")[0]) == (200, "text/html")
    tanpa_gaya = re.sub(r"<style>.*?</style>", "", isi, flags=re.S)  # CSS menyebut selector reauth
    assert 'name="reauth"' not in tanpa_gaya and 'type="password"' not in tanpa_gaya
    assert "Sandi berlaku sampai" in tanpa_gaya and " WIB" in tanpa_gaya
    assert "· sisa 15 menit" in tanpa_gaya  # jendela baru dibuka: 900 detik dibulatkan ke atas
    forms = form_detail(isi)
    assert set(forms) == {SETUJUI, "/admin/pesanan/tolak"}
    for isian in forms.values():
        assert set(isian) == {"csrf", "tinjauan"}


def test_bukti_dalam_jendela_tanpa_sandi_diputuskan_tanpa_efek_samping(transfer, admin):
    order = _buka_lewat_http(transfer, admin)
    data = token_putusan(admin, AKSI_SETUJUI, order, id_bukti_terakhir(order))
    data.pop("reauth")
    kode, _isi, tajuk = minta_mentah(transfer, SETUJUI, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 303 and tajuk["Location"].startswith("/admin/pesanan")
    with ledger() as kon:
        assert kon.execute("SELECT COUNT(*) FROM transfer_verifikasi WHERE order_id=?", (order,)).fetchone()[0] == 1


def test_csrf_dan_tinjauan_salah_di_dalam_jendela_tetap_ditolak(transfer, admin):
    order = _buka_lewat_http(transfer, admin)
    data = token_putusan(admin, AKSI_SETUJUI, order, id_bukti_terakhir(order))
    data.pop("reauth")
    for ganti in ({"csrf": "palsu"}, {"tinjauan": "palsu"}, {"csrf": None}):
        salinan = dict(data)
        for kunci, nilai in ganti.items():
            if nilai is None:
                salinan.pop(kunci, None)
            else:
                salinan[kunci] = nilai
        kode, _isi, _tajuk = minta_mentah(transfer, SETUJUI, None, salinan,
                                          {"Cookie": "osn_sesi=" + admin})
        assert kode == 403
    with ledger() as kon:
        assert kon.execute("SELECT COUNT(*) FROM transfer_verifikasi WHERE order_id=?", (order,)).fetchone()[0] == 0


def test_aksi_berat_tetap_minta_sandi_walau_jendela_sah(transfer, admin):
    order = _buka_lewat_http(transfer, admin)
    assert jendela.sah(admin, auth.autentikasi(AKUN_ADMIN[0], SANDI_ADMIN))
    cfg = pesanan_rekening.baca(admin_store.BAWAAN)
    revisi = 0 if cfg is None else cfg.revisi
    sidik = pesanan_rekening.SIDIK_KOSONG if cfg is None else pesanan_rekening.sidik_konfigurasi(cfg)
    data = {**token_rekening(admin, revisi, sidik), **isian_rekening()}
    data.pop("reauth")
    kode, isi, _tajuk = minta_mentah(transfer, REKENING, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 403
    sesudah = pesanan_rekening.baca(admin_store.BAWAAN)
    assert (sesudah.nomor_rekening if sesudah else None) != isian_rekening()["nomor_rekening"]
    # Form rutin yang sedang terbuka bukan bukti bahwa aksi berat ikut terbuka.
    assert 'name="reauth"' in minta_admin(transfer, REKENING, admin)[1]
    assert jendela.sah(admin, auth.autentikasi(AKUN_ADMIN[0], SANDI_ADMIN))


def test_jendela_habis_saat_kirim_menolak_tanpa_efek(transfer, admin, monkeypatch):
    awal = time.monotonic()
    jam = _jam_palsu(monkeypatch, awal)
    order = _buka_lewat_http(transfer, admin)
    jam["nilai"] = awal + jendela.DURASI_DETIK + 1
    data = token_putusan(admin, AKSI_SETUJUI, order, id_bukti_terakhir(order))
    data.pop("reauth")
    kode, isi, _tajuk = minta_mentah(transfer, SETUJUI, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 403 and "Sandi perlu diketik lagi" in isi
    with ledger() as kon:
        assert kon.execute("SELECT COUNT(*) FROM transfer_verifikasi WHERE order_id=?", (order,)).fetchone()[0] == 0


def test_jendela_habis_menampilkan_spanduk_dan_kolom_sandi_biasa(transfer, admin, monkeypatch):
    awal = time.monotonic()
    jam = _jam_palsu(monkeypatch, awal)
    order = _buka_lewat_http(transfer, admin)
    jam["nilai"] = awal + jendela.DURASI_DETIK + 1
    kode, isi, _tajuk = minta_admin(transfer, "%s?order=%s" % (VERIFIKASI, order), admin)
    tanpa_gaya = re.sub(r"<style>.*?</style>", "", isi, flags=re.S)
    assert kode == 200
    assert "Masa berlaku sandi 15 menit sudah habis" in tanpa_gaya
    assert 'name="reauth"' in tanpa_gaya and "Sandi berlaku sampai" not in tanpa_gaya


def test_logout_menutup_jendela_sesi_itu(transfer, admin):
    _buka_lewat_http(transfer, admin)
    principal = auth.autentikasi(AKUN_ADMIN[0], SANDI_ADMIN)
    assert jendela.sah(admin, principal)
    kode, _isi, tajuk = minta_mentah(transfer, "/keluar", None, {}, {"Cookie": "osn_sesi=" + admin})
    assert (kode, tajuk["Location"]) == (303, "/masuk?keluar=1")
    assert not jendela.sah(admin, principal)


def test_reauth_gagal_tidak_membuka_jendela(transfer, admin):
    order = order_menunggu(transfer)
    data = token_putusan(admin, AKSI_SETUJUI, order, id_bukti_terakhir(order), csrf_cookie=admin)
    data["reauth"] = "sandi-salah"
    kode, _isi, _tajuk = minta_mentah(transfer, SETUJUI, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 403
    assert not jendela.sah(admin, auth.autentikasi(AKUN_ADMIN[0], SANDI_ADMIN))


# --- HTTP: jadwal ---------------------------------------------------------------------------

def test_aksi_jadwal_berjalan_saat_jendela_sah(kidup, jam):  # noqa: F811
    """Jadwal Private tidak punya kolom sandi hari ini; tetap berjalan dan palang tinjauan tidak dilonggarkan."""
    admin = login_admin(kidup)
    principal = auth.autentikasi(AKUN_ADMIN[0], SANDI_ADMIN)
    assert jendela.buka(admin, principal)
    akun = auth.cari_akun(AKUN_ADMIN[0])
    guru = auth.cari_akun("guru-b")["id_akun"]
    tinjauan = admin_security.buat_tinjauan(
        akun, admin, "jadwal_private_slot_buat", {"section": "kelas_belajar"})
    data = {"csrf": admin_http._csrf(akun, admin), "tinjauan": tinjauan,
            "guru_id": guru, "tanggal": "2026-11-25", "jam": "10:00"}
    kode, _isi, tajuk = minta_mentah(kidup, "/admin/kelas/private/slot", None, data,
                                     {"Cookie": "osn_sesi=" + admin})
    assert kode == 303 and tajuk["Location"] == "/admin/kelas/private"
    data["tinjauan"] = "palsu"
    assert minta_mentah(kidup, "/admin/kelas/private/slot", None, data,
                        {"Cookie": "osn_sesi=" + admin})[0] == 403


# --- JS kunci Setujui: tiga halaman ---------------------------------------------------------

def test_skrip_kunci_setujui_peta_ada_dan_hash_csp_cocok(transfer, admin):
    order = order_menunggu(transfer)
    kode, isi, tajuk = minta_admin(transfer, "%s?order=%s" % (VERIFIKASI, order), admin)
    assert kode == 200
    skrip = _skrip_dan_csp(isi, tajuk)
    assert browser.SKRIP_KUNCI_SETUJU in skrip
    for terlarang in ("fetch", "XMLHttpRequest", "localStorage", "innerHTML", "eval("):
        assert terlarang not in browser.SKRIP_KUNCI_SETUJU
    assert "checkbox" in skrip and "disabled" in skrip


def test_skrip_kunci_setujui_harian_ada_dan_hash_csp_cocok(hidup, menunggu_harian, admin_harian):  # noqa: F811
    _order = menunggu_harian[1]
    kode, isi, tajuk = minta_admin(hidup, "/admin/langganan/verifikasi?order=" + _order, admin_harian)
    assert kode == 200
    skrip = _skrip_dan_csp(isi, tajuk)
    assert browser.SKRIP_KUNCI_SETUJU in skrip
    assert "Nominal di mutasi rekening sama persis" in html.unescape(isi)


def test_skrip_kunci_setujui_kelas_ada_dan_hash_csp_cocok(kidup, menunggu_kelas, admin_kelas):  # noqa: F811
    _order = menunggu_kelas[1]
    kode, isi, tajuk = minta_admin(kidup, "/admin/kelas/verifikasi?order=" + _order, admin_kelas)
    assert kode == 200
    skrip = _skrip_dan_csp(isi, tajuk)
    assert browser.SKRIP_KUNCI_SETUJU in skrip
    assert "Nominal di mutasi rekening sama persis" in html.unescape(isi)


@pytest.fixture()
def admin(transfer):  # noqa: F811
    return login_admin(transfer)


@pytest.fixture()
def menunggu_harian(hidup):
    hidup.murid = buat_murid_harian(hidup, "murid-a", "Anak Alfa")
    assert buat_harian(hidup, hidup.murid)[0] == 303
    assert unggah_harian(hidup, hidup.murid, JPEG)[0] == 303
    with hidup.buka() as kon:
        return hidup.murid, kon.execute("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC").fetchone()[0]


@pytest.fixture()
def admin_harian(hidup):  # noqa: F811
    return login_admin(hidup)


@pytest.fixture()
def menunggu_kelas(kidup):
    murid = buat_murid_kelas(kidup, "murid-a", "Anak Alfa")
    return murid, buat_dan_unggah(kidup, murid, "mini", JPEG)


@pytest.fixture()
def admin_kelas(kidup):  # noqa: F811
    return login_admin(kidup)


def test_daftar_putih_tanpa_nama_aksi_generik():
    """Review keamanan 2 Des: nama generik bisa tanpa sengaja cocok dengan aksi berat baru."""
    import admin_reauth_jendela as J
    assert not ({"kunci", "tutup", "ganti_guru"} & J.AKSI_DIINGATKAN)
    assert all("_" in a for a in J.AKSI_DIINGATKAN)
