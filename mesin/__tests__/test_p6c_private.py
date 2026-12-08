"""Layar Jadwal Private (mockup L.private): pengajuan pola dan slot dalam satu kartu, Setujui dikunci bila jam penuh,
tawaran jam per guru sebaris, status slot "Terisi · nama", dan judul pekan ini. Data sintetis; tanpa DB nyata."""
import html
import sqlite3
from types import SimpleNamespace

import pytest

import admin_pola
import jadwal_private_admin_baca as jpb
import jadwal_private_admin_pages as pv
import jadwal_private_dasar as dsr
import jadwal_private_pola_aturan as aturan
import jadwal_private_tawar as jtw

GURU_SATU = "akun_" + "9" * 32
GURU_DUA = "akun_" + "8" * 32
GURU = {GURU_SATU: "guru-satu", GURU_DUA: "guru-dua"}
TOKEN = {"csrf": "c", "tinjauan": "t"}
OID_POLA = "kor_" + "d" * 32
OID_SLOT = "kor_" + "c" * 32
KINI = "2026-12-08T10:00:00"
COPY_SETUJUI_DIKUNCI = ' disabled title="%s"' % html.escape(pv.COPY_JAM_PENUH_SETUJUI, quote=True)


def _token(pid=7, sid=1):
    return {"csrf": "c", "tinjauan": "t", "buat": TOKEN, "batal": {}, "setujui": {sid: TOKEN}, "tolak": {sid: TOKEN},
            "pola_setujui": {pid: TOKEN}, "pola_tolak": {pid: TOKEN}, "tawar": {pid: TOKEN}}


def _pola(pid=7):
    return SimpleNamespace(id=pid, order_id=OID_POLA, hari_a=3, hari_b=4, jam="15:00", dibuat="2026-12-01T10:00:00")


def _entri_pola(pid=7):
    return SimpleNamespace(pola=_pola(pid), tanggal_usulan="2026-12-10")


def _entri_slot(sid=1):
    return SimpleNamespace(pengajuan_id=sid, order_id=OID_SLOT, guru_id=GURU_SATU, mulai="2026-12-08T09:00:00",
                           dibuat="2026-12-01T10:00:00", bentrok=[], basi=None, alasan_basi=None)


def _chip(jam):
    return SimpleNamespace(jam=jam, tanggal_mulai="2026-12-10")


# --- pengajuan pola: Setujui dan tawaran -------------------------------------------------------

def test_setujui_pola_dikunci_dengan_alasan_bila_tidak_ada_guru_kosong():
    # Arrange
    pilihan = {"bisa": (), "chips": {}}
    # Act
    isi = pv._tombol_setujui_pola(_pola(), "2026-12-10", GURU, _token(), pilihan)
    # Assert
    assert COPY_SETUJUI_DIKUNCI in isi


def test_setujui_pola_memilih_guru_pertama_yang_jam_pilihannya_kosong():
    pilihan = {"bisa": (GURU_DUA,), "chips": {GURU_DUA: (_chip("16:00"),)}}
    isi = pv._tombol_setujui_pola(_pola(), "2026-12-10", GURU, _token(), pilihan)
    assert '<option value="%s" selected>guru-dua</option>' % GURU_DUA in isi
    assert "disabled" not in isi


def test_setujui_pola_tanpa_data_pilihan_tidak_dikunci():
    isi = pv._tombol_setujui_pola(_pola(), "2026-12-10", GURU, _token(), None)
    assert "disabled" not in isi and 'value="2026-12-10"' in isi


def test_tawaran_jam_per_guru_memakai_form_post_ke_rute_tawar():
    pilihan = {"bisa": (GURU_SATU,), "chips": {GURU_SATU: (_chip("16:00"), _chip("17:00"))}}
    isi = pv._bagian_tawar(_pola(), GURU, _token(), pilihan)
    assert 'action="%s"' % pv.RUTE_TAWAR in isi
    assert 'name="jam" value="16:00" checked' in isi and 'name="jam" value="17:00"' in isi
    assert 'name="guru_id" value="%s"' % GURU_SATU in isi and 'name="id" value="7"' in isi


def test_tawaran_tanpa_jam_kosong_menampilkan_copy_kosong():
    isi = pv._bagian_tawar(_pola(), GURU, _token(), {"bisa": (), "chips": {GURU_SATU: ()}})
    assert pv.COPY_TAWAR_KOSONG in isi and 'action="%s"' % pv.RUTE_TAWAR not in isi


def test_tawaran_tanpa_data_pilihan_memakai_tautan_halaman_tawar():
    isi = pv._bagian_tawar(_pola(), GURU, _token(), None)
    assert 'href="%s?id=7"' % pv.RUTE_TAWAR in isi and 'action="%s"' % pv.RUTE_TAWAR not in isi


def test_pengajuan_pola_tanpa_jam_kosong_memberi_chip_jam_tidak_tersedia():
    pilihan = {7: {"bisa": (), "chips": {}}}
    isi = pv._kartu_pengajuan([], [_entri_pola()], GURU, _token(), None, pilihan)
    assert admin_pola.chip(pv.COPY_JAM_TIDAK_TERSEDIA, "perhatian") in isi and COPY_SETUJUI_DIKUNCI in isi


# --- kartu pengajuan tunggal -------------------------------------------------------------------

def test_pengajuan_pola_dan_slot_tampil_dalam_satu_kartu_dengan_jumlah_menunggu():
    pilihan = {7: {"bisa": (GURU_SATU,), "chips": {GURU_SATU: (_chip("16:00"),)}}}
    isi = pv._kartu_pengajuan([_entri_slot()], [_entri_pola()], GURU, _token(), None, pilihan)
    assert isi.count("<h2>%s</h2>" % pv.JUDUL_ANTREAN) == 1
    assert isi.count('class="admin-antrean-item"') == 2
    assert admin_pola.chip(pv.COPY_POLA_MENUNGGU % 2, "perhatian") in isi
    assert isi.index(OID_POLA) < isi.index(OID_SLOT)


# --- daftar slot ---------------------------------------------------------------------------------

def test_status_slot_terisi_menampilkan_nama_anak_yang_disetujui():
    slot = SimpleNamespace(slot_id=5, status="terisi", guru_id=GURU_SATU, mulai="2026-12-08T09:00:00")
    isi = pv._status_slot(slot, {5: (7, "Aisyah")}, False)
    assert html.escape(pv.COPY_TERISI % pv._nama_anak((7, "Aisyah")), quote=True) in isi


def test_status_slot_terisi_tanpa_data_anak_memakai_label_status():
    slot = SimpleNamespace(slot_id=5, status="terisi")
    isi = pv._status_slot(slot, None, False)
    assert admin_pola.chip(pv.LABEL_STATUS["terisi"], "baik") in isi


def test_judul_slot_pekan_ini_menyebut_rentang_hanya_saat_difilter():
    assert pv._judul_slot(("10 Des - 16 Des 2026", True)) == pv.JUDUL_SLOT_PEKAN % "10 Des - 16 Des 2026"
    assert pv._judul_slot(("10 Des - 16 Des 2026", False)) == pv.JUDUL_DAFTAR
    assert pv._judul_slot(None) == pv.JUDUL_DAFTAR


def test_halaman_pekan_ini_memberi_judul_rentang_dan_chip_aktif():
    isi = pv.halaman([], [], GURU, _token(), pekan=("10 Des - 16 Des 2026", True))
    assert pv.JUDUL_SLOT_PEKAN % "10 Des - 16 Des 2026" in isi and 'aria-current="true"' in isi


# --- pembacaan baca saja (jadwal_private_admin_baca) ----------------------------------------------

@pytest.fixture()
def kon_pengajuan():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE private_pengajuan (slot_id INTEGER, order_id TEXT, status TEXT)")
    kon.executemany("INSERT INTO private_pengajuan VALUES (?, ?, ?)",
                    [(1, "kor_a", "disetujui"), (2, "kor_b", "diajukan"), (3, "kor_c", "disetujui")])
    yield kon
    kon.close()


def test_order_per_slot_hanya_mengambil_pengajuan_disetujui(monkeypatch, kon_pengajuan):
    monkeypatch.setattr(dsr, "dengan_baca", lambda path, fungsi, kosong: fungsi(kon_pengajuan))
    assert jpb.order_per_slot([1, 2, 3]) == {1: "kor_a", 3: "kor_c"}


def test_order_per_slot_tanpa_slot_tidak_membaca_db(monkeypatch):
    def tidak_boleh(*args):
        raise AssertionError("tidak boleh membaca DB")
    monkeypatch.setattr(dsr, "dengan_baca", tidak_boleh)
    assert jpb.order_per_slot([]) == {}


def test_pilihan_pola_memisahkan_guru_yang_jam_pilihannya_kosong(monkeypatch):
    chip = _chip("16:00")
    monkeypatch.setattr(jpb, "_jam_pola_kosong", lambda kon, pola, guru, kini, linimasa: guru == GURU_DUA)
    monkeypatch.setattr(jtw, "kandidat",
                        lambda kon, pola, guru, kini, linimasa: (chip,) if guru == GURU_DUA else ())
    hasil = jpb.pilihan_pola(None, [_pola(7)], (GURU_SATU, GURU_DUA), KINI, {})
    assert hasil == {7: {"bisa": (GURU_DUA,), "chips": {GURU_SATU: (), GURU_DUA: (chip,)}}}
