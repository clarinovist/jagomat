"""S4 jalur B: bentrok Private mengunci Setujui, lencana Pesan WA, jejak di atas judul, tabel Topik Cek Kemampuan.

Data sintetis lewat kit HTTP yang sudah dipakai tes admin lain; tanpa kontak, tanpa berkas produksi.
"""
from __future__ import annotations

import html
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

import admin_antrean_pages as antrean_ui
import admin_cek_topik_pages as topik_ui
import admin_http
import admin_pages
import admin_pola
import admin_security
import admin_store
import auth
import jadwal_admin_http as jah
import jadwal_private as jp
import jadwal_private_admin_pages as ui
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import pesanan
import schema_jadwal
import admin_verifikasi_pages as vp
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from pesanan_kit import AKUN_A as AKUN_ORANG_TUA

RUTE = ui.RUTE
SLOT = ui.RUTE_SLOT
SETUJUI = ui.RUTE_SETUJUI
TAK_ADA = "/admin/tidak-ada"
KUNCI = "target_id"
TANGGAL, PUKUL = "2026-11-25", "10:00"          # 03.00 UTC, >= 24 jam sesudah AWAL
MULAI = "2026-11-25T03:00:00"
PUKUL_BENTROK = "10:30"                         # sesi lain guru yang sama beririsan 10.00-11.00 WIB
SEKARANG = "2026-11-23T03:00:00"


@pytest.fixture()
def siap(kidup):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


def _token(cookie, aksi, isi):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi)}


def _guru_id() -> str:
    return auth.cari_akun("guru-b")["id_akun"]


def _guru_sah() -> frozenset:
    return frozenset(jah.guru_map())


def _baris_privat(sql, args=()) -> list:
    berkas = Path(os.environ["JADWAL_PRIVATE_DB"])
    if not berkas.exists():
        return []
    with closing(sqlite3.connect(str(berkas))) as kon:
        kon.row_factory = sqlite3.Row
        return [dict(b) for b in kon.execute(sql, args).fetchall()]


def _slot(srv, cookie, pukul=PUKUL) -> int:
    data = _token(cookie, "jadwal_private_slot_buat", {"section": "kelas_belajar"})
    data.update({"guru_id": _guru_id(), "tanggal": TANGGAL, "jam": pukul})
    assert minta_admin(srv, SLOT, cookie, data)[0] == 303
    return _baris_privat("SELECT id FROM private_slot ORDER BY id DESC LIMIT 1")[0]["id"]


def _aktif(siswa) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, "private", n=siswa).order_id


def _sesi_guru_lain(pukul=PUKUL_BENTROK) -> str:
    """Order Private lain milik guru yang sama pada 10.30 WIB: beririsan dengan slot 10.00 tanpa kunci yang sama."""
    order_id = _aktif(2)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        js.tempatkan(kon, kelas_kit.ADMIN, order_id, guru_id=_guru_id(), tanggal=TANGGAL, jam=pukul,
                     sekarang=SEKARANG)
    return order_id


def _ajukan(siswa, slot_id) -> int:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return jp.ajukan(kon, AKUN_ORANG_TUA, siswa, slot_id, SEKARANG, _guru_sah())


def _setujui(srv, cookie, pid):
    data = _token(cookie, "jadwal_private_setujui", {KUNCI: pid})
    data["id"] = str(pid)
    return minta_admin(srv, SETUJUI, cookie, data)


def _status(pid) -> str:
    return _baris_privat("SELECT status FROM private_pengajuan WHERE id=?", (pid,))[0]["status"]


def _penempatan(order_id) -> int:
    with closing(sqlite3.connect(admin_store.BAWAAN)) as kon:
        return kon.execute("SELECT COUNT(*) FROM jadwal_penempatan WHERE order_id=?", (order_id,)).fetchone()[0]


# --- 1. bentrok Private mengunci Setujui ---------------------------------------------------

def test_bentrok_slot_mendeteksi_sesi_lain_guru_yang_sama(siap):
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        _sesi_guru_lain()
        slot = dsr.BarisSlot(99, _guru_id(), MULAI, 60, False)
        assert bc.bentrok_slot(kon, slot)          # 10.30 beririsan dengan 10.00-11.00
        bersih = dsr.BarisSlot(98, _guru_id(), "2026-11-25T05:00:00", 60, False)
        assert bc.bentrok_slot(kon, bersih) == ()  # 12.00 WIB tidak beririsan


def test_bentrok_menghitung_sesi_kelompok_dan_mengabaikan_order_sendiri():
    guru = "akun_" + "9" * 32
    sesi = [{"guru": guru, "mulai": "2026-11-25T03:00:00", "menit": 60, "order_id": None,
             "nama": "Mini Kelas 4-5 Pagi"}]
    assert bc._bentrok_dari_sesi(sesi, guru, "2026-11-25T02:30:00", 60) == ("Mini Kelas 4-5 Pagi",)
    milik_sendiri = [{"guru": guru, "mulai": "2026-11-25T03:00:00", "menit": 60, "order_id": "kor_" + "a" * 32,
                      "nama": None}]
    assert bc._bentrok_dari_sesi(milik_sendiri, guru, MULAI, 60, "kor_" + "a" * 32) == ()


def test_render_bentrok_memberi_chip_dan_mengunci_tombol_setujui():
    guru = "akun_" + "9" * 32
    entri = bc.EntriAntrean(1, "kor_" + "a" * 32, 9, MULAI, guru, MULAI, False, None,
                            ("Mini Kelas 4-5 Pagi",))
    token = {"setujui": {1: {"csrf": "c", "tinjauan": "t"}},
             "tolak": {1: {"csrf": "c", "tinjauan": "t"}}}
    isi = ui._baris_antrean(entri, {}, token)
    assert "bentrok dengan Mini Kelas 4-5 Pagi" in isi
    assert "disabled" in isi
    bersih = bc.EntriAntrean(2, "kor_" + "b" * 32, 9, MULAI, guru, MULAI, False, None)
    tanpa = ui._baris_antrean(bersih, {}, {"setujui": {2: {"csrf": "c", "tinjauan": "t"}},
                                           "tolak": {2: {"csrf": "c", "tinjauan": "t"}}})
    assert "bentrok dengan" not in tanpa and "disabled" not in tanpa


def test_post_setujui_bentrok_ditolak_tanpa_perubahan(siap, admin):
    _aktif(1)
    pid = _ajukan(1, _slot(siap, admin))
    order_id = _baris_privat("SELECT order_id FROM private_pengajuan WHERE id=?", (pid,))[0]["order_id"]
    _sesi_guru_lain()
    kode, isi, tajuk = _setujui(siap, admin, pid)
    assert kode == 409 and "Location" not in tajuk
    assert "bentrok" in isi.lower()
    assert _status(pid) == "diajukan"
    assert _penempatan(order_id) == 0
    # Halaman antrean menandai chip dan mengunci tombol untuk pengajuan yang sama.
    halaman = minta_admin(siap, RUTE, admin)[1]
    assert "bentrok dengan" in halaman and "disabled" in halaman


def test_post_setujui_tanpa_bentrok_tetap_berjalan(siap, admin):
    _aktif(1)
    pid = _ajukan(1, _slot(siap, admin))
    order_id = _baris_privat("SELECT order_id FROM private_pengajuan WHERE id=?", (pid,))[0]["order_id"]
    kode, _isi, tajuk = _setujui(siap, admin, pid)
    assert kode == 303 and tajuk["Location"] == RUTE
    assert _status(pid) == "disetujui" and _penempatan(order_id) == 1


# --- 2. lencana Pesan WA -------------------------------------------------------------------

def test_lencana_pesan_wa_muncul_dengan_angka_dan_hilang_saat_nol():
    ada = admin_pages._badge_nav(antrean_ui.SinyalNav(wa_siap=3), "pesan_wa")
    assert ">3<" in ada and "pesan siap dikirim" in ada
    assert admin_pages._badge_nav(antrean_ui.SinyalNav(wa_siap=0), "pesan_wa") == ""
    assert admin_pages._badge_nav(antrean_ui.SinyalNav(wa_siap=2), "pesanan") == ""


def test_hitung_wa_siap_hanya_baris_bernama_dan_bertautan(monkeypatch):
    """Angka lencana = antrean yang benar-benar bisa dikirim (nomor + tautan orang tua ada)."""
    import contextlib
    import database
    import jadwal_store
    import wa_antrean
    import wa_antrean_aturan
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: True)
    monkeypatch.setattr(wa_antrean, "antrean", lambda *a, **k: [
        {"wa": "628111", "tautan_wa": "https://wa.me/628111"},
        {"wa": None, "tautan_wa": None},
        {"wa": "628222", "tautan_wa": None},
    ])
    monkeypatch.setattr(database, "buka", lambda: contextlib.nullcontext(None))
    monkeypatch.setattr(jadwal_store, "buka", lambda *a, **k: contextlib.nullcontext(None))
    assert admin_http._hitung_wa_siap() == 1
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: False)
    assert admin_http._hitung_wa_siap() == 0


# --- 3. jejak di atas judul halaman verifikasi ---------------------------------------------

def test_jejak_dirender_di_atas_h1_dan_nilainya_ter_escape():
    remah = vp.remah_bukti("<b>Ani</b> (#1)")
    halaman = admin_pages.halaman_admin("pesanan", "", pengguna="Admin-C", jejak=remah).decode()
    assert "&lt;b&gt;Ani&lt;/b&gt; (#1)" in halaman and "<b>Ani</b>" not in halaman
    assert halaman.index('class="admin-remah"') < halaman.index('id="judul-admin"')
    assert "Kotak masuk" in halaman and "Bukti · " in halaman


@pytest.mark.parametrize("nama", ["Aisyah (#48)", "Bima (#3)", "Citra (#7)"])
def test_jejak_tiga_jenis_verifikasi_memuat_anak(nama):
    """Peta, Latihan Harian, dan Paket Belajar memakai satu pembangun jejak yang sama."""
    remah = vp.remah_bukti(nama)
    halaman = admin_pages.halaman_admin("pesanan", "", pengguna="Admin-C", jejak=remah).decode()
    assert html.escape("Bukti · " + nama, quote=True) in halaman
    assert halaman.index('class="admin-remah"') < halaman.index('id="judul-admin"')


def test_halaman_lain_tanpa_jejak_tidak_berubah():
    halaman = admin_pages.halaman_admin("ringkasan", "", pengguna="Admin-C").decode()
    assert 'class="admin-remah"' not in halaman


def test_jejak_meng_escape_label_dan_alamat():
    remah = admin_pola.jejak((("A <b>", '/x"><script>'), ("B & C", None)))
    assert "A &lt;b&gt;" in remah and "&amp; C" in remah
    assert "<script>" not in remah and 'href="/x&quot;&gt;&lt;script&gt;' in remah


# --- 4. Topik Cek Kemampuan satu tabel -----------------------------------------------------

def test_topik_satu_tabel_kartu_tanpa_ringkasan():
    isi = topik_ui.halaman(True, boleh_ubah=False)
    assert "Topik per kelas" in isi and "<script" not in isi
    assert 'class="admin-tabel admin-tabel-kartu"' in isi
    for kolom in ("Kelas", "Topik", topik_ui.COPY_LABEL_BARIS, "Soal", "Aksi"):
        assert "<th scope=\"col\">%s</th>" % html.escape(kolom) in isi
    assert '<li class="admin-topik-ringkas">' not in isi
    assert "Ubah label" in isi


def test_topik_halaman_http_tetap_200_dan_tanpa_script(siap, admin):
    kode, isi, _t = minta_admin(siap, topik_ui.RUTE, admin)
    assert kode == 200 and "<script" not in isi
    assert "Topik per kelas" in isi and 'class="admin-tabel admin-tabel-kartu"' in isi
