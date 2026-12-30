"""F7 (papan P8/P10): daftar dulu di Jadwal Private dan antrean kirim Pesan WhatsApp.

Data sintetis lewat kit HTTP yang sudah dipakai tes admin lain; tanpa kontak nyata, tanpa berkas produksi.
Yang diuji: urutan blok (pengajuan slot, pengajuan pola, daftar slot, form "+ Buat slot" terlipat), field/action
form aksi yang tidak berubah, sebab + tautan perbaikan, dan tanpa form Tandai terkirim untuk baris WA yang
belum bisa dikirim, halaman Templat pesan baru (form identik, pratinjau, menu menyorot), serta 404 non-admin.
"""
from __future__ import annotations

import html
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

import admin_http
import admin_security
import admin_store
import auth
import jadwal_private as jp
import jadwal_private_admin_pages as pv
import jadwal_private_pola as jpp
import jadwal_store as js
import kelas_kit
import pesanan
import schema_jadwal
import wa_antrean
import wa_antrean_admin_http as wa_http
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A as AKUN_GURU_BASIC
from cek_http_kit import AKUN_ADMIN, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from pesanan_kit import AKUN_A as AKUN_ORANG_TUA

RUTE_PRIVATE = pv.RUTE
RUTE_WA = wa_http.RUTE
RUTE_TEMPLAT = wa_http.RUTE_TEMPLAT_HALAMAN
ACTION_TEMPLAT = wa_http.RUTE_TEMPLAT
KUNCI = "target_id"
TANGGAL, PUKUL = "2026-11-25", "10:00"
SEKARANG = "2026-11-23T03:00:00"
WA = "6281234567890"
TAK_ADA = "/admin/tidak-ada"
KOLOM = {
    "buat_slot": {"csrf", "tinjauan", "guru_id", "tanggal", "jam"},
    "setujui": {"csrf", "tinjauan", "id"},
    "tolak": {"csrf", "tinjauan", "id"},
    "pola_setujui": {"csrf", "tinjauan", "id", "guru_id", "tanggal"},
}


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


def _form_target(cookie, aksi, target):
    data = _token(cookie, aksi, {KUNCI: target})
    data["id"] = str(target)
    return data


def _guru_id() -> str:
    import jadwal_admin_http as jah
    return auth.cari_akun("guru-b")["id_akun"]


def _guru_sah() -> frozenset:
    import jadwal_admin_http as jah
    return frozenset(jah.guru_map())


def _baris_privat(sql, args=()) -> list:
    berkas = Path(os.environ["JADWAL_PRIVATE_DB"])
    if not berkas.exists():
        return []
    with closing(sqlite3.connect(str(berkas))) as kon:
        kon.row_factory = sqlite3.Row
        return [dict(b) for b in kon.execute(sql, args).fetchall()]


def _buat_slot(srv, cookie, pukul=PUKUL) -> int:
    data = _token(cookie, "jadwal_private_slot_buat", {"section": "kelas_belajar"})
    data.update({"guru_id": _guru_id(), "tanggal": TANGGAL, "jam": pukul})
    kode, _isi, _tajuk = minta_admin(srv, pv.RUTE_SLOT, cookie, data)
    assert kode == 303, kode
    return _baris_privat("SELECT id FROM private_slot ORDER BY id DESC LIMIT 1")[0]["id"]


def _aktif(siswa=1) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, "private", n=siswa).order_id


def _ajukan(siswa, slot_id) -> int:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return jp.ajukan(kon, AKUN_ORANG_TUA, siswa, slot_id, SEKARANG, _guru_sah())


def _ajukan_pola(siswa=1) -> int:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return jpp.ajukan(kon, AKUN_ORANG_TUA, siswa, {"hari_3": "1", "hari_4": "1", "jam": "15:00"}, SEKARANG)


def _form(isi: str, action: str) -> str:
    """Potongan HTML satu form dari action-nya sampai </form> pertama (untuk memeriksa field yang dikirim)."""
    posisi = isi.index('action="%s"' % action)
    awal = isi.rindex("<form", 0, posisi)
    return isi[awal:isi.index("</form>", awal)]


def _nama_field(form: str) -> set:
    return set(re.findall(r'name="([^"]+)"', form))


def _href(jalur: str) -> str:
    """Atribut href seperti yang dirender (``&`` menjadi ``&amp;``)."""
    return 'href="%s"' % html.escape(jalur, quote=True)


# --- Jadwal Private: daftar dulu, form di balik details -----------------------------------------

def test_urutan_daftar_dulu_dan_form_aksi_tetap_identik(siap, admin):
    sid = _buat_slot(siap, admin)
    _aktif(1)
    _ajukan(1, sid)
    _aktif(2)
    _ajukan_pola(2)

    isi = minta_admin(siap, RUTE_PRIVATE, admin)[1]
    urutan = [isi.index(teks) for teks in (pv.JUDUL_ANTREAN, pv.JUDUL_DAFTAR)]
    assert urutan == sorted(urutan)
    assert isi.index("+ Buat slot") < isi.index(pv.JUDUL_ANTREAN)

    buat = _form(isi, pv.RUTE_SLOT)
    assert _nama_field(buat) == KOLOM["buat_slot"]
    assert 'type="date" name="tanggal" required' in buat
    assert 'type="time" name="jam" required' in buat

    setujui = _form(isi, pv.RUTE_SETUJUI)
    assert _nama_field(setujui) == KOLOM["setujui"]
    assert 'type="submit">Setujui</button>' in setujui

    tolak = _form(isi, pv.RUTE_TOLAK)
    assert _nama_field(tolak) == KOLOM["tolak"]
    assert 'data-konfirmasi="%s"' % pv.COPY_TOLAK in tolak

    pola_setujui = _form(isi, pv.RUTE_POLA_SETUJUI)
    assert _nama_field(pola_setujui) == KOLOM["pola_setujui"]
    pola_tolak = _form(isi, pv.RUTE_POLA_TOLAK)
    assert _nama_field(pola_tolak) == KOLOM["tolak"]
    assert 'data-konfirmasi="%s"' % pv.COPY_TOLAK_POLA in pola_tolak


def test_tanggal_private_memakai_tanggal_wib_manusiawi(siap, admin):
    _buat_slot(siap, admin)
    isi = minta_admin(siap, RUTE_PRIVATE, admin)[1]
    assert "25 Nov 2026, 10.00 WIB" in isi
    assert "2026-11-25T03:00:00" not in isi


# --- Pesan WhatsApp: antrean kirim saja, sebab + tombol nonaktif --------------------------------

def _item(kunci, momen, nama, *, wa=WA, tautan="https://wa.me/%s?text=halo" % WA, teks="Halo"):
    return {"kunci": kunci, "momen": momen, "siswa_id": 1, "akun": None, "waktu": "2026-12-18T01:00:00",
            "nama": nama, "wa": wa, "url": "https://jagomat.id/ortu/tok", "teks": teks,
            "tautan_wa": tautan}


def _baris_tabel(isi: str, nama: str) -> str:
    """Satu baris antrean (`div.antre`) yang memuat nama anak: dari pembukanya sampai akhir kartu."""
    for baris in isi.split('<div class="antre">')[1:]:
        if nama in baris:
            return baris.split("</section>")[0]
    raise AssertionError("baris %s tidak ditemukan" % nama)


def _siapkan_antrean(monkeypatch, daftar):
    import guru_notifikasi_dasar as nd
    monkeypatch.setattr(nd, "aktif", lambda: False)
    monkeypatch.setattr(wa_http, "_antrean", lambda kini: daftar)


def test_baris_wa_tanpa_tautan_atau_nomor_sebab_dan_tombol_nonaktif(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [
        _item("daftar:1", "daftar", "Anak Siap"),
        _item("catatan:2", "catatan", "Anak Tanpa Tautan", tautan=None, teks=None),
        _item("tagihan:3", "tagihan", "Anak Tanpa Nomor", wa=None, tautan=None, teks=None),
    ])
    kode, isi, _ = minta_admin(siap, RUTE_WA, admin)
    assert kode == 200

    siap = _baris_tabel(isi, "Anak Siap")
    assert "Buka WhatsApp" in siap and " disabled" not in siap

    tanpa_tautan = _baris_tabel(isi, "Anak Tanpa Tautan")
    assert wa_http.COPY_TANPA_TAUTAN in tanpa_tautan
    assert _href(wa_http.alamat_perbaikan({"siswa_id": 1})) in tanpa_tautan
    # S1: butir tertahan tidak menampilkan form "Tandai terkirim" sama sekali (bukan sekadar nonaktif).
    assert "Tandai terkirim</button>" not in tanpa_tautan
    assert "Buka WhatsApp" not in tanpa_tautan

    tanpa_nomor = _baris_tabel(isi, "Anak Tanpa Nomor")
    assert wa_http.COPY_TANPA_WA in tanpa_nomor
    assert _href(wa_http.alamat_perbaikan({"siswa_id": 1})) in tanpa_nomor
    assert "Tandai terkirim</button>" not in tanpa_nomor

    assert "18 Des 2026, 08.00 WIB" in isi
    assert "2026-12-18T01:00:00" not in isi


def test_tautan_perbaikan_menuju_detail_anak_tab_orang_tua_atau_daftar(siap, admin, monkeypatch):
    """F13: baris tanpa tautan orang tua menaut ke detail anak tab Orang tua; tanpa siswa_id ke daftar anak."""
    _siapkan_antrean(monkeypatch, [
        _item("catatan:2", "catatan", "Anak Berid", tautan=None, teks=None),
        {"kunci": "catatan:3", "momen": "catatan", "siswa_id": None, "akun": None,
         "waktu": "2026-12-18T01:00:00", "nama": "Anak Tanpa Id", "wa": WA, "url": None, "teks": None,
         "tautan_wa": None},
    ])
    kode, isi, _ = minta_admin(siap, RUTE_WA, admin)
    assert kode == 200
    berid = _baris_tabel(isi, "Anak Berid")
    assert 'href="/admin?section=siswa&amp;id=1&amp;tab=orang_tua"' in berid
    tanpa_id = _baris_tabel(isi, "Anak Tanpa Id")
    assert _href(wa_http.RUTE_DAFTAR_ANAK) in tanpa_id


def test_pesan_wa_tidak_lagi_memuat_form_templat_dan_menautkan_halaman_baru(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [])
    isi = minta_admin(siap, RUTE_WA, admin)[1]
    assert 'id="templat-pesan"' in isi
    assert 'href="%s"' % RUTE_TEMPLAT in isi
    assert 'action="%s"' % ACTION_TEMPLAT not in isi


# --- Templat pesan: halaman baru, form lama, pratinjau, menu menyorot ---------------------------

def test_templat_pesan_pindah_ke_rute_baru_dengan_form_dan_pratinjau(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [])
    kode, isi, _ = minta_admin(siap, RUTE_TEMPLAT, admin)
    assert kode == 200
    assert 'action="%s"' % ACTION_TEMPLAT in isi and 'name="teks"' in isi and ".admin-ubah-baris:not(:target)" in isi
    assert 'name="templat-pesan"' not in isi and 'id="ubah-templat-daftar"' in isi
    assert wa_http.CONTOH_NAMA in isi and wa_http.CONTOH_URL in isi
    assert wa_http.COPY_BERLAKU_TEMPLAT in isi and wa_http.SUBJUDUL_TEMPLAT in isi
    assert 'href="%s" aria-current="page"' % RUTE_TEMPLAT in isi
    assert 'href="/admin/kelas/pesan-wa#templat-pesan" aria-current="page"' not in isi


def test_rute_templat_baru_404_untuk_anonim_dan_guru(siap):
    acuan = minta_mentah(siap, TAK_ADA, None, None)[:2]
    for akun in (None, AKUN_GURU_BASIC):
        assert minta_mentah(siap, RUTE_TEMPLAT, akun, None)[:2] == acuan


# --- P9-2: "Lihat pesan" (details, teks ter-escape) dan status Tertahan + "Buat tautan" -------------

def _item_tanpa_url(kunci, momen, nama, *, wa=WA, tautan=None, teks=None):
    return {**_item(kunci, momen, nama, wa=wa, tautan=tautan, teks=teks), "url": None}


def test_lihat_pesan_menyembunyikan_teks_di_details_dan_meng_escape(siap, admin, monkeypatch):
    # Arrange: teks memuat markup yang harus tampil sebagai teks, bukan HTML.
    _siapkan_antrean(monkeypatch, [_item("daftar:1", "daftar", "Anak Siap", teks='Halo <b>"Ayah"</b>')])
    # Act
    isi = minta_admin(siap, RUTE_WA, admin)[1]
    # Assert
    baris = _baris_tabel(isi, "Anak Siap")
    assert '<details class="antre-pesan"><summary class="admin-tombol admin-tombol-sekunder admin-tombol-kecil"><span class="admin-label-tertutup">Lihat pesan</span>' in baris
    assert "Halo &lt;b&gt;&quot;Ayah&quot;&lt;/b&gt;" in baris
    assert "Halo <b>" not in baris
    assert "Buka WhatsApp" in baris and "Tertahan" not in baris


def test_baris_tanpa_tautan_berstatus_tertahan_dengan_tombol_buat_tautan(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [_item_tanpa_url("catatan:2", "catatan", "Anak Tanpa Tautan")])
    isi = minta_admin(siap, RUTE_WA, admin)[1]
    baris = _baris_tabel(isi, "Anak Tanpa Tautan")
    assert 'class="admin-antre-tertahan">Tertahan: ' in baris
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" %s>Buat tautan</a>' % _href(
        wa_http.alamat_perbaikan({"siswa_id": 1})) in baris
    assert "Lihat pesan" not in baris and "Buka WhatsApp" not in baris
    assert "Tandai terkirim</button>" not in baris


def test_baris_tanpa_nomor_dengan_url_tetap_perbaikan_tanpa_buat_tautan(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [_item("tagihan:3", "tagihan", "Anak Tanpa Nomor", wa=None, tautan=None, teks=None)])
    isi = minta_admin(siap, RUTE_WA, admin)[1]
    baris = _baris_tabel(isi, "Anak Tanpa Nomor")
    assert 'class="admin-antre-tertahan">Tertahan: ' in baris and wa_http.COPY_TANPA_WA in baris
    assert "Buat tautan" not in baris
    assert "Perbaiki nomor" in baris and "tab=orang_tua" in baris


def test_templat_pesan_urut_mockup_kursi_di_akhir_dan_pil_email(siap, admin, monkeypatch):
    _siapkan_antrean(monkeypatch, [])
    isi = minta_admin(siap, RUTE_TEMPLAT, admin)[1]
    urut = wa_http._urut_momen()
    posisi = [isi.index(wa_antrean.LABEL[m]) for m in urut]
    assert posisi == sorted(posisi)
    assert urut[:3] == [wa_antrean.DAFTAR, wa_antrean.CATATAN, wa_antrean.TAGIHAN] and urut[-1] == wa_antrean.KURSI
    assert '<span class="admin-chip admin-chip-baik">ada</span>' in isi
    assert '<span class="admin-chip admin-chip-netral">tidak</span>' in isi
    assert ">nanti</span>" not in isi
