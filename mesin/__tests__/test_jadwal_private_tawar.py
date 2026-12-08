"""Tawarkan jam lain (Private, admin, P9-5): chip jam kosong guru; POST mencatat tawaran (private_tawaran) lalu pindah ke
antrean Pesan WhatsApp. Respons POST tidak memuat nomor.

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
    assert 'action="%s"' % RUTE in isi and 'name="jam"' in isi and ui.COPY_TOMBOL in isi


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


# --- POST: mencatat tawaran, lalu pindah ke antrean WA (respons tanpa nomor) ------------------

RUTE_ANTREAN = "/admin/kelas/pesan-wa"


def _berkas_privat():
    return Path(__import__("os").environ["JADWAL_PRIVATE_DB"])


def _tawaran(sql="SELECT * FROM private_tawaran ORDER BY id"):
    """Baris private_tawaran (baca-saja). Tabel belum ada = kosong."""
    with closing(sqlite3.connect("file:%s?mode=ro" % _berkas_privat(), uri=True)) as kon:
        kon.row_factory = sqlite3.Row
        if kon.execute("SELECT 1 FROM sqlite_master WHERE name='private_tawaran'").fetchone() is None:
            return []
        return [dict(b) for b in kon.execute(sql).fetchall()]


def _hitung_admin():
    return [baca_admin("SELECT COUNT(*) AS n FROM %s" % t)[0]["n"]
            for t in ("jadwal_penempatan", "jadwal_pertemuan", "jadwal_kelompok", "kelas_order")]


def test_post_mencatat_tawaran_lalu_pindah_ke_antrean_wa(siap, admin, pola):
    kode, isi, tajuk = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 303 and tajuk["Location"] == RUTE_ANTREAN
    assert WA not in isi and WA not in tajuk["Location"] and "wa.me" not in isi
    baris = _tawaran()
    assert [(b["sumber"], b["ref_id"], b["slot"], b["status"]) for b in baris] == [("pola", pola, "16:00", "terbuka")]
    assert baris[0]["guru_id"] == _guru_id() and baris[0]["tanggal"] == "2026-11-26"


def test_post_tidak_mengubah_pengajuan_pola_dan_tabel_admin(siap, admin, pola):
    privat = _baris_privat("SELECT * FROM private_pola_pengajuan ORDER BY id")
    admin_db = _hitung_admin()
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 303
    assert _baris_privat("SELECT * FROM private_pola_pengajuan ORDER BY id") == privat
    assert _hitung_admin() == admin_db
    with siap.buka() as kon:
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='wa_terkirim'").fetchone() is None


def _snapshot_semua_db(srv) -> dict:
    """Isi penuh setiap tabel di setiap berkas SQLite milik server uji (dibuka read-only)."""
    hasil = {}
    for berkas in sorted({*srv.db.parent.glob("*.db"), _berkas_privat()}):
        with closing(sqlite3.connect("file:%s?mode=ro" % berkas, uri=True)) as kon:
            tabel = [b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            for nama in tabel:
                hasil["%s:%s" % (berkas.name, nama)] = kon.execute('SELECT * FROM "%s"' % nama).fetchall()
    return hasil


def test_get_tidak_menulis_dan_post_hanya_menulis_tawaran(siap, admin, pola):
    berkas = _berkas_privat()
    sebelum = _snapshot_semua_db(siap)
    assert len(sebelum) > 10 and any(k.startswith("uji.db:") for k in sebelum)
    isi_private = berkas.read_bytes()
    assert _get(siap, admin, pola)[0] == 200
    assert _get(siap, admin, pola, _guru_id())[0] == 200
    assert _snapshot_semua_db(siap) == sebelum
    assert berkas.read_bytes() == isi_private
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 303
    sesudah = _snapshot_semua_db(siap)
    berubah = {k for k in set(sebelum) | set(sesudah) if sebelum.get(k) != sesudah.get(k)}
    assert berubah and berubah <= {"%s:private_tawaran" % berkas.name, "%s:sqlite_sequence" % berkas.name}
    assert len(_tawaran()) == 1


def test_nomor_tidak_masuk_log_atau_halaman_get(siap, admin, pola, caplog):
    caplog.set_level(logging.DEBUG)
    kode, isi, tajuk = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 303
    _, get_tanpa, _ = _get(siap, admin, pola)
    _, get_dengan, _ = _get(siap, admin, pola, _guru_id())
    assert WA not in get_tanpa + get_dengan
    assert WA not in caplog.text and WA not in str(tajuk.get("Location", "")) and WA not in isi


@pytest.mark.parametrize("ubah", [
    {"jam": "15:00"}, {"jam": "99:99"}, {"jam": ""}, {"jam": "16:00 "}, {"jam": "17.00"}, {"jam": "18:00"},
    {"guru_id": ""}, {"guru_id": "akun_" + "0" * 32}, {"guru_id": AKUN_ORANG_TUA},
    {"order_id": "kor_" + "0" * 32},
])
def test_isian_tidak_sah_ditolak_tanpa_tulis(siap, admin, pola, ubah):
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, **ubah))
    assert kode == 400 and "wa.me" not in isi and WA not in isi
    assert _tawaran() == []


def test_jam_bentrok_ditolak_walau_ada_di_daftar_jam_boleh(siap, admin, pola):
    _mini_bentrok("16:00")
    assert "16:00" in dsr.JAM_BOLEH
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="16:00"))
    assert kode == 400 and "wa.me" not in isi and _tawaran() == []
    assert minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="17:00"))[0] == 303
    assert len(_tawaran()) == 1


def test_tinjauan_untuk_pola_a_tidak_bisa_dipakai_pada_pola_b_yang_nyata(siap, admin, pola):
    anak_b = _anak_bernama(siap, "Bilal Sintetis")
    _aktif(anak_b)
    pola_b = _ajukan_pola(anak_b)
    assert pola_b != pola
    data = _form(admin, pola)               # tinjauan ditandatangani untuk pola A
    data["id"] = str(pola_b)                # tetapi field id menunjuk pola B (masih 'diajukan')
    kode, isi, _ = minta_admin(siap, RUTE, admin, data)
    assert kode == 400 and "wa.me" not in isi and "Bilal" not in isi and _tawaran() == []


def test_csrf_salah_ditolak_tanpa_tulis(siap, admin, pola):
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola, csrf="salah"))
    assert kode == 403 and "wa.me" not in isi and _tawaran() == []


def test_pola_sudah_diputuskan_409_tanpa_tulis(siap, admin, pola):
    data = _token(admin, "jadwal_private_pola_tolak", {"target_id": pola})
    data["id"] = str(pola)
    assert minta_admin(siap, "/admin/kelas/private/pola/tolak", admin, data)[0] == 303
    kode, isi, _ = minta_admin(siap, RUTE, admin, _form(admin, pola))
    assert kode == 409 and "wa.me" not in isi and _tawaran() == []


def test_pola_tak_ada_404_di_post(siap, admin, pola):
    assert minta_admin(siap, RUTE, admin, _form(admin, pola + 99))[0] == 404


def test_post_ulang_dengan_jam_sama_tidak_menggandakan(siap, admin, pola):
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 303
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 303
    baris = _tawaran()
    assert len(baris) == 1 and baris[0]["status"] == "terbuka"


def test_jam_lain_membatalkan_tawaran_terbuka_sebelumnya(siap, admin, pola):
    assert minta_admin(siap, RUTE, admin, _form(admin, pola))[0] == 303
    assert minta_admin(siap, RUTE, admin, _form(admin, pola, jam_="17:00"))[0] == 303
    assert [(b["slot"], b["status"]) for b in _tawaran()] == [("16:00", "dibatalkan"), ("17:00", "terbuka")]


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


def _form_tawar_daftar(isi: str) -> dict:
    """Isian form tawaran inline di daftar pola: token, id pola, guru, dan jam pertama yang dipilih."""
    blok = re.search(r'<form method="post" action="%s" class="admin-form-pendek">(.*?)</form>' % re.escape(RUTE),
                     isi, re.S)
    assert blok is not None
    isian = blok.group(1)
    tersembunyi = {nama: html.unescape(nilai)
                   for nama, nilai in re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', isian)}
    jam = re.search(r'name="jam" value="([^"]+)"', isian).group(1)
    return {**tersembunyi, "jam": html.unescape(jam)}


def test_form_tawar_inline_di_daftar_private_mengirim_jam_pilihan(siap, admin, pola):
    """Form tawaran per guru di daftar pola memakai id, guru, dan token dari halaman itu (tanpa pindah halaman)."""
    _, isi, _ = minta_admin(siap, "/admin/kelas/private", admin)
    data = _form_tawar_daftar(isi)
    assert set(data) == {"csrf", "tinjauan", "id", "guru_id", "jam"} and data["id"] == str(pola)
    kode, _, tajuk = minta_admin(siap, RUTE, admin, data)
    assert kode == 303 and tajuk["Location"] == RUTE_ANTREAN
    assert [(b["ref_id"], b["slot"], b["guru_id"]) for b in _tawaran()] == [(pola, data["jam"], data["guru_id"])]
