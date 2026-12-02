"""Tawarkan jam lain (Private, admin, P9-5): chip jam kosong guru dan pesan WhatsApp, tanpa tulis DB apa pun.

Data sintetis (akun, anak, kontak, tautan). Bukti mutation (validasi chip, bentrok, guru, ikat tinjauan, nomor di URL)
dijalankan di salinan terisolasi.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
import urllib.parse
from contextlib import closing
from pathlib import Path

import pytest

import guru_jadwal_tetap_aturan as tetap_aturan
import jadwal_dasar as jd
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_pola_aturan as aturan
import jadwal_private_tawar as jtw
import jadwal_private_tawar_pages as ui
import jadwal_store as js
import kontak_akun
import wa_antrean
from admin_pesanan_kit import minta_admin
from cek_http_kit import minta_mentah
from kelas_http_kit import baca_admin, jam, kidup, kmati, server  # noqa: F401
from pesanan_kit import AKUN_A as AKUN_ORANG_TUA
from test_jadwal_private_admin_http import (SEKARANG, _aktif, _ajukan_pola, _anak_bernama, _baris_privat,  # noqa: F401
                                            _guru_id, _token, admin, siap)

RUTE = ui.RUTE
WA = "6281234567890"
TOKEN_ORTU = "tokensintetis"
NAMA = "Aisyah Sintetis"
POLA_TEKS = "Kamis & Jumat pukul 15.00 WIB"      # pola _ajukan_pola: Kamis dan Jumat 15.00


def _kontak(srv, nomor=WA):
    with srv.buka() as kon:
        kontak_akun.simpan(kon, AKUN_ORANG_TUA, nomor, SEKARANG)


@pytest.fixture()
def tautan_ada(monkeypatch):
    monkeypatch.setattr(wa_antrean.tautan, "tautan_aktif", lambda s, **k: TOKEN_ORTU)


@pytest.fixture()
def pola(siap, admin, tautan_ada):
    """Satu pola 'diajukan' (Kamis & Jumat 15.00) untuk anak bernama, dengan nomor WA dan tautan orang tua."""
    anak = _anak_bernama(siap, NAMA)
    _aktif(anak)
    pid = _ajukan_pola(anak)
    _kontak(siap)
    return pid


def _form(admin, pid, guru=None, jam_="16:00", **ubah):
    data = _token(admin, "jadwal_private_tawar", {"target_id": pid})
    data.update({"id": str(pid), "guru_id": guru or _guru_id(), "jam": jam_})
    data.update(ubah)
    return data


def _get(siap, admin, pid, guru=None):
    alamat = "%s?id=%s" % (RUTE, pid) + ("&guru=%s" % urllib.parse.quote(guru) if guru else "")
    return minta_admin(siap, alamat, admin)


def _chip_jam(isi: str) -> list:
    return re.findall(r'name="jam" value="([0-9:]+)"', isi)


def _mini_bentrok(jam_="16:00"):
    """Kelompok Mini guru-b Kamis 26 Nov pada jam itu: bentrok dengan pertemuan pertama pola pada jam yang sama."""
    with js.buka(__import__("admin_store").BAWAAN, tulis_data=True) as kon:
        js.buat_kelompok(kon, "admin_sintetis", nama="Mini Bentrok", lokasi="https://zoom.us/j/123456789",
                         guru_id=_guru_id(), kuota=5, tanggal="2026-11-26", jam=jam_, sekarang=SEKARANG)


# --- akses ------------------------------------------------------------------------------------

def test_non_admin_404_identik_untuk_get_dan_post(siap):
    for data in (None, {}):
        acuan = minta_mentah(siap, "/admin/tidak-ada", None, data)[:2]
        assert minta_mentah(siap, RUTE + "?id=1", None, data)[:2] == acuan


def test_get_tanpa_id_atau_parameter_asing_404(siap, admin):
    assert minta_admin(siap, RUTE, admin)[0] == 404
    assert minta_admin(siap, RUTE + "?id=1&x=2", admin)[0] == 404
    assert minta_admin(siap, RUTE + "?id=abc", admin)[0] == 404


# --- chip -------------------------------------------------------------------------------------

def test_tombol_tawarkan_ada_di_baris_pola(siap, admin, pola):
    _, isi, _ = minta_admin(siap, "/admin/kelas/private", admin)
    assert 'href="%s?id=%d"' % (RUTE, pola) in isi and ui.COPY_TOMBOL in isi


def test_get_tanpa_guru_hanya_pilih_guru_tanpa_nomor(siap, admin, pola):
    kode, isi, _ = _get(siap, admin, pola)
    assert kode == 200 and html.escape(POLA_TEKS) in isi and 'name="guru"' in isi and NAMA in isi
    assert _chip_jam(isi) == [] and WA not in isi


def test_get_dengan_guru_menampilkan_jam_kosong_selain_jam_pola(siap, admin, pola):
    kode, isi, _ = _get(siap, admin, pola, _guru_id())
    assert kode == 200 and _chip_jam(isi) == ["16:00", "17:00", "19:00"]
    assert WA not in isi and "wa.me" not in isi


def test_jam_bentrok_dengan_sesi_guru_tidak_jadi_chip(siap, admin, pola):
    _mini_bentrok("16:00")
    _, isi, _ = _get(siap, admin, pola, _guru_id())
    assert _chip_jam(isi) == ["17:00", "19:00"]


def test_guru_tak_dikenal_404_di_get(siap, admin, pola):
    assert _get(siap, admin, pola, "akun_" + "0" * 32)[0] == 404


def test_pola_tak_ada_atau_sudah_diputuskan(siap, admin, pola):
    assert _get(siap, admin, pola + 99, _guru_id())[0] == 404
    data = _token(admin, "jadwal_private_pola_tolak", {"target_id": pola})
    data["id"] = str(pola)
    assert minta_admin(siap, "/admin/kelas/private/pola/tolak", admin, data)[0] == 303
    assert _get(siap, admin, pola, _guru_id())[0] == 409


# --- POST: pesan ------------------------------------------------------------------------------

def test_post_menyiapkan_pesan_dengan_tautan_wa_dan_header_privat(siap, admin, pola):
    kode, isi, tajuk = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 200 and "Location" not in tajuk
    tautan = re.search(r'href="(https://wa\.me/%s\?text=[^"]+)"' % WA, isi)
    assert tautan is not None
    teks = urllib.parse.unquote(tautan.group(1).split("?text=", 1)[1])
    assert NAMA in teks and POLA_TEKS in teks and "Kamis & Jumat pukul 16.00 WIB" in teks
    assert "26 November 2026" in teks and "/ortu/" + TOKEN_ORTU in teks
    assert 'target="_blank"' in isi and 'rel="noopener noreferrer"' in isi
    _, _, tajuk_antrean = minta_admin(siap, "/admin/kelas/pesan-wa", admin)
    assert "no-store" in tajuk["Cache-Control"]
    for nama in ("Cache-Control", "Pragma", "Vary"):
        assert tajuk.get(nama) == tajuk_antrean.get(nama)


def test_post_tidak_menulis_apa_pun(siap, admin, pola):
    privat = _baris_privat("SELECT * FROM private_pola_pengajuan ORDER BY id")
    skema = _baris_privat("SELECT name FROM sqlite_master ORDER BY name")
    admin_db = [baca_admin("SELECT COUNT(*) AS n FROM %s" % t)[0]["n"]
                for t in ("jadwal_penempatan", "jadwal_pertemuan", "jadwal_kelompok", "kelas_order")]
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 200
    assert _baris_privat("SELECT * FROM private_pola_pengajuan ORDER BY id") == privat
    assert _baris_privat("SELECT name FROM sqlite_master ORDER BY name") == skema
    assert [baca_admin("SELECT COUNT(*) AS n FROM %s" % t)[0]["n"]
            for t in ("jadwal_penempatan", "jadwal_pertemuan", "jadwal_kelompok", "kelas_order")] == admin_db
    with siap.buka() as kon:
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='wa_terkirim'").fetchone() is None


def _snapshot_semua_db(srv) -> dict:
    """Isi penuh setiap tabel di setiap berkas SQLite milik server uji (dibuka read-only)."""
    hasil = {}
    for berkas in sorted(srv.db.parent.glob("*.db")):
        with closing(sqlite3.connect("file:%s?mode=ro" % berkas, uri=True)) as kon:
            tabel = [b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            for nama in tabel:
                hasil["%s:%s" % (berkas.name, nama)] = kon.execute('SELECT * FROM "%s"' % nama).fetchall()
    return hasil


def test_get_dan_post_tidak_menulis_ke_basis_data_mana_pun(siap, admin, pola):
    berkas_private = Path(__import__("os").environ["JADWAL_PRIVATE_DB"])
    sebelum = _snapshot_semua_db(siap)
    assert len(sebelum) > 10 and any(k.startswith("uji.db:") for k in sebelum)
    isi_private = berkas_private.read_bytes()
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 200
    assert _get(siap, admin, pola, _guru_id())[0] == 200
    assert _get(siap, admin, pola)[0] == 200
    assert minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="15:00"))[0] == 400
    assert _snapshot_semua_db(siap) == sebelum
    assert berkas_private.read_bytes() == isi_private


def test_nomor_tidak_masuk_log_atau_halaman_get(siap, admin, pola, caplog):
    caplog.set_level(logging.DEBUG)
    kode, isi, tajuk = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 200
    _, get_tanpa, _ = _get(siap, admin, pola)
    _, get_dengan, _ = _get(siap, admin, pola, _guru_id())
    assert WA not in get_tanpa + get_dengan
    assert WA not in caplog.text and WA not in str(tajuk.get("Location", ""))


@pytest.mark.parametrize("ubah", [
    {"jam": "15:00"}, {"jam": "99:99"}, {"jam": ""}, {"jam": "16:00 "}, {"jam": "17.00"}, {"jam": "18:00"},
    {"guru_id": ""}, {"guru_id": "akun_" + "0" * 32}, {"guru_id": AKUN_ORANG_TUA},
    {"order_id": "kor_" + "0" * 32},
])
def test_isian_tidak_sah_ditolak_tanpa_pesan(siap, admin, pola, ubah):
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, **ubah))
    assert kode == 400 and "wa.me" not in isi and WA not in isi


def test_jam_bentrok_ditolak_walau_ada_di_daftar_jam_boleh(siap, admin, pola):
    _mini_bentrok("16:00")
    assert "16:00" in dsr.JAM_BOLEH
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="16:00"))
    assert kode == 400 and "wa.me" not in isi
    assert minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="17:00"))[0] == 200


def test_tinjauan_untuk_pola_a_tidak_bisa_dipakai_pada_pola_b_yang_nyata(siap, admin, pola):
    anak_b = _anak_bernama(siap, "Bilal Sintetis")
    _aktif(anak_b)
    pola_b = _ajukan_pola(anak_b)
    assert pola_b != pola
    data = _form(admin, pola)               # tinjauan ditandatangani untuk pola A
    data["id"] = str(pola_b)                # tetapi field id menunjuk pola B (masih 'diajukan')
    kode, isi, _ = minta_admin(siap, RUTE, admin, data)
    assert kode == 400 and "wa.me" not in isi and "Bilal" not in isi


def test_csrf_salah_ditolak(siap, admin, pola):
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, csrf="salah"))
    assert kode == 403 and "wa.me" not in isi


def test_pola_sudah_diputuskan_409_tanpa_pesan(siap, admin, pola):
    data = _token(admin, "jadwal_private_pola_tolak", {"target_id": pola})
    data["id"] = str(pola)
    assert minta_admin(siap, "/admin/kelas/private/pola/tolak", admin, data)[0] == 303
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 409 and "wa.me" not in isi


def test_pola_tak_ada_404_di_post(siap, admin, pola):
    assert minta_admin(siap, RUTE, admin, _form(admin, pola + 99))[0] == 404


def test_tanpa_tautan_ortu_tidak_ada_tombol_wa(siap, admin, pola, monkeypatch):
    monkeypatch.setattr(wa_antrean.tautan, "tautan_aktif", lambda s, **k: None)
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 200 and "wa.me" not in isi and ui.COPY_TANPA_URL in isi and "/ortu/" not in isi


def test_tanpa_nomor_tidak_ada_tombol_wa(siap, admin, tautan_ada):
    anak = _anak_bernama(siap, NAMA)
    _aktif(anak)
    pid = _ajukan_pola(anak)
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pid))
    assert kode == 200 and "wa.me" not in isi and ui.COPY_TANPA_WA in isi


def test_nama_anak_html_di_escape(siap, admin, tautan_ada):
    anak = _anak_bernama(siap, "<script>alert(1)</script>")
    _aktif(anak)
    pid = _ajukan_pola(anak)
    _kontak(siap)
    _, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pid))
    assert "<script>alert(1)</script>" not in isi and "&lt;script&gt;alert(1)&lt;/script&gt;" in isi
    tautan = re.search(r'href="(https://wa\.me/[^"]+)"', isi).group(1)
    assert "<" not in tautan and ">" not in tautan


# --- unit domain ------------------------------------------------------------------------------

def _pola_unit(order_id="kor_" + "1" * 32):
    return aturan.Pola(1, order_id, 3, 4, "15:00", "diajukan", "2026-11-23T03:00:00")


def _fakta(monkeypatch, **ubah):
    dasar = dict(aktif=True, batas="2027-02-01T00:00:00", berjadwal=False, terhalang=False)
    dasar.update(ubah)
    monkeypatch.setattr(bc, "fakta_order", lambda kon, oid, kini: dsr.FaktaOrder(**dasar))


def test_kandidat_kosong_bila_order_tak_bisa_disetujui(siap, monkeypatch):
    with js.buka(__import__("admin_store").BAWAAN) as kon:
        for ubah in ({"aktif": False}, {"berjadwal": True}, {"terhalang": True}, {"batas": None},
                     {"batas": "2026-11-23T00:00:00"}):
            _fakta(monkeypatch, **ubah)
            assert jtw.kandidat(kon, _pola_unit(), _guru_id(), SEKARANG, None) == ()


def test_kandidat_tidak_melewati_masa_akses(siap, monkeypatch):
    with js.buka(__import__("admin_store").BAWAAN) as kon:
        _fakta(monkeypatch, batas="2026-12-20T00:00:00")
        semua = jtw.kandidat(kon, _pola_unit(), _guru_id(), SEKARANG, None)
        assert [c.jam for c in semua] == ["16:00", "17:00", "19:00"]
        assert all(c.pertemuan[-1] <= "2026-12-20T00:00:00" for c in semua)
        _fakta(monkeypatch, batas="2026-12-10T00:00:00")
        assert jtw.kandidat(kon, _pola_unit(), _guru_id(), SEKARANG, None) == ()


def test_kandidat_hanya_di_dalam_jam_tetap_guru(siap, monkeypatch):
    with js.buka(__import__("admin_store").BAWAAN) as kon:
        _fakta(monkeypatch)
        blok = tetap_aturan.urai_blok("4@960-1020;5@960-1020")     # Kamis dan Jumat 16.00-17.00 WIB
        assert [c.jam for c in jtw.kandidat(kon, _pola_unit(), _guru_id(), SEKARANG, blok)] == ["16:00"]


def test_pilih_chip_menolak_jam_bukan_chip_dan_bukan_teks(siap, monkeypatch):
    with js.buka(__import__("admin_store").BAWAAN) as kon:
        _fakta(monkeypatch)
        assert jtw.pilih_chip(kon, _pola_unit(), _guru_id(), "17:00", SEKARANG, None).jam == "17:00"
        for jam_ in ("15:00", "18:00", None, 17, ""):
            with pytest.raises(jd.JadwalTidakSah):
                jtw.pilih_chip(kon, _pola_unit(), _guru_id(), jam_, SEKARANG, None)


def test_susun_pesan_nilai_tidak_ditafsirkan_ulang():
    chip = jtw.Chip("16:00", "2026-11-26", ())
    teks = jtw.susun_pesan(_pola_unit(), chip, jtw.Penerima("{url} {nama}", WA, None))
    assert "{url} {nama}" in teks and "ya." in teks
