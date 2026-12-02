"""Tawaran jam lain F2 (3 Des 2026): dua sumber (pola P9-5, minta_admin jam penuh), kedaluwarsa, basi, antrean WA.

Data sintetis (anak, order, kontak, tautan). Tawaran tercatat di private_tawaran (DB Private); pesan dan nomor hanya
tampil di antrean Pesan WhatsApp admin.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

import admin_penempatan_http as apenh
import admin_store
import database
import guru_kelas
import guru_jadwal_tetap_aturan as tetap_aturan
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_tawaran as jt
import jadwal_private_tawaran_antrean as jta  # noqa: F401
import jadwal_private_tawaran_minta as jtm
import jadwal_private_tawar_pages as ui
import jadwal_store as js
import kapasitas_baca as kb
import pesanan_alur
import wa_tanda
from admin_pesanan_kit import minta_admin
from cek_http_kit import minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_jadwal_private_admin_http import (SEKARANG, _aktif, _anak_bernama, _baris_privat, _guru_id, _token,  # noqa: F401
                                            admin, siap)
from test_jadwal_private_tawar import (NAMA, RUTE, WA, _berkas_privat, _form, _kontak, _tawaran, pola,  # noqa: F401
                                       tautan_ada)

OLEH = "admin-uji"
ORDER_DUMMY = "kor_" + "1" * 32
KODE_TIDAK_ADA = "9-9-99:99"
RUTE_ANTREAN = "/admin/kelas/pesan-wa"
RUTE_TOLAK_POLA = "/admin/kelas/private/pola/tolak"
JAM_KEDALUWARSA = timedelta(hours=jt.JAM_KEDALUWARSA_TAWARAN)
IZIN_PEMAKAI_TAWARAN = {"jadwal_private_dasar", "jadwal_private_tawaran", "jadwal_private_tawaran_antrean",
                        "jadwal_private_tawaran_minta", "jadwal_private_admin_http", "wa_antrean"}


def _geser(kini: str, delta: timedelta) -> str:
    return (datetime.strptime(kini, jt.FORMAT) + delta).strftime(jt.FORMAT)


def _args_pola(ref_id: int, slot: str = "16:00", kini: str = SEKARANG) -> dict:
    return {"sumber": jt.SUMBER_POLA, "ref_id": ref_id, "order_id": ORDER_DUMMY, "slot": slot,
            "tanggal": "2026-11-26", "guru_id": _guru_id(), "oleh": OLEH, "kini": kini}


def _args_minta(ref_id: int, kode: str = "1-3-16:00", kini: str = SEKARANG) -> dict:
    return {"sumber": jt.SUMBER_MINTA, "ref_id": ref_id, "order_id": ORDER_DUMMY, "slot": kode,
            "tanggal": None, "guru_id": None, "oleh": OLEH, "kini": kini}


def _catat(args: dict) -> int:
    with dsr.dengan_tulis(None) as kon:
        return jt.catat(kon, **args)


def _terbaca(kini: str) -> list:
    return dsr.dengan_baca(None, lambda kon: jt.baca_terbuka(kon, kini, oto.JENIS_JAM_PENUH), [])


def _baris_tawaran() -> list:
    return [(b["sumber"], b["ref_id"], b["slot"], b["status"]) for b in _tawaran()]


def _user_version() -> int:
    with closing(sqlite3.connect(str(_berkas_privat()))) as kon:
        return kon.execute("PRAGMA user_version").fetchone()[0]


def _tanda_terkirim() -> list:
    with database.buka() as kon:
        return [r[0] for r in kon.execute("SELECT kunci FROM wa_terkirim").fetchall()] if wa_tanda.ada(kon) else []


def _guru_grid(monkeypatch) -> None:
    """Guru-b punya jadwal tetap Senin-Jumat 16.00-17.00 WIB; grid penempatan memakai kapasitas ini (pola uji dari
    test_jadwal_private_otomatis)."""
    blok = tetap_aturan.urai_blok("1@960-1020;2@960-1020;3@960-1020;4@960-1020;5@960-1020")
    monkeypatch.setattr(kb, "guru_aktif", lambda: {_guru_id(): "Guru B"})
    monkeypatch.setattr(kb, "linimasa_guru", lambda ids: {g: ((None, blok),) for g in ids if g == _guru_id()})


def _minta_jam_penuh(siap, monkeypatch, grid: bool = True) -> tuple:
    """Permintaan jam penuh terbuka untuk satu anak sintetis (guru tercatat untuk kelasnya): (minta_id, order_id)."""
    if grid:
        _guru_grid(monkeypatch)
    oid = _aktif(_anak_bernama(siap, "Dara Sintetis"))
    guru_kelas.simpan(_guru_id(), 1, 9, oleh=OLEH, kini=SEKARANG)
    oto.catat_minta_admin(oid, oto.JENIS_JAM_PENUH, "Senin 16.00", SEKARANG)
    return _baris_privat("SELECT id FROM private_minta_admin WHERE order_id=?", (oid,))[0]["id"], oid


def _kode_tidak_penuh(oid: str) -> tuple:
    with js.buka(admin_store.BAWAAN) as kon:
        return jtm.kode_tidak_penuh(kon, oid, SEKARANG)


def _post_minta(siap, admin, minta: int, kode: str):
    data = _token(admin, ui.AKSI_TAWAR_MINTA, {"target_id": minta})
    data.update({"id": str(minta), "kode": kode})
    return minta_admin(siap, ui.RUTE_MINTA, admin, data)


def _post_pola(siap, admin, pid: int, **ubah):
    return minta_admin(siap, RUTE, admin, _form(admin, pid, **ubah))


# --- domain: catat, indeks, transisi, kedaluwarsa ----------------------------------------------------

def test_dua_sumber_dicatat_terpisah(siap, pola):
    _catat(_args_pola(1))
    _catat(_args_minta(1))
    assert sorted(_baris_tawaran()) == [("minta_admin", 1, "1-3-16:00", "terbuka"), ("pola", 1, "16:00", "terbuka")]


def test_catat_dengan_isi_sama_idempoten_tanpa_baris_baru(siap, pola):
    pertama = _catat(_args_pola(1))
    kedua = _catat(_args_pola(1))
    assert pertama == kedua and len(_tawaran()) == 1


def test_jam_lain_membatalkan_tawaran_terbuka_yang_lama(siap, pola):
    _catat(_args_pola(1, slot="16:00"))
    _catat(_args_pola(1, slot="17:00"))
    assert [(b["slot"], b["status"]) for b in _tawaran()] == [("16:00", "dibatalkan"), ("17:00", "terbuka")]


def test_indeks_unik_menolak_dua_terbuka_untuk_sumber_dan_ref_sama(siap, pola):
    _catat(_args_pola(1))
    with dsr.dengan_tulis(None) as kon:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO private_tawaran (sumber, ref_id, order_id, slot, tanggal, guru_id, oleh, dibuat, status)"
                        " VALUES ('pola', 1, ?, '17:00', '2026-11-26', ?, ?, ?, 'terbuka')",
                        (ORDER_DUMMY, _guru_id(), OLEH, SEKARANG))


def test_status_hanya_berubah_dari_terbuka_ke_dibatalkan(siap, pola):
    pid = _catat(_args_pola(1))
    with dsr.dengan_tulis(None) as kon:
        kon.execute("UPDATE private_tawaran SET status='dibatalkan' WHERE id=?", (pid,))
        with pytest.raises(sqlite3.Error):
            kon.execute("UPDATE private_tawaran SET status='terbuka' WHERE id=?", (pid,))


def test_tawaran_tidak_bisa_dihapus(siap, pola):
    pid = _catat(_args_pola(1))
    with dsr.dengan_tulis(None) as kon:
        with pytest.raises(sqlite3.Error):
            kon.execute("DELETE FROM private_tawaran WHERE id=?", (pid,))
    assert len(_tawaran()) == 1


def test_tawaran_tepat_24_jam_masih_terbaca_lewat_24_jam_tidak(pola):
    _catat(_args_pola(pola, kini=SEKARANG))
    assert len(_terbaca(_geser(SEKARANG, JAM_KEDALUWARSA))) == 1
    assert _terbaca(_geser(SEKARANG, JAM_KEDALUWARSA + timedelta(seconds=1))) == []


def test_baca_terbuka_hanya_memuat_tawaran_yang_belum_dibatalkan(pola):
    _catat(_args_pola(pola, slot="16:00"))
    _catat(_args_pola(pola, slot="17:00"))
    assert [b["slot"] for b in _terbaca(SEKARANG)] == ["17:00"]


def test_isi_sama_setelah_kedaluwarsa_dibuat_ulang_dan_tetap_terbaca(pola):
    _catat(_args_pola(pola, slot="16:00", kini=SEKARANG))
    basi = _geser(SEKARANG, JAM_KEDALUWARSA + timedelta(seconds=1))
    baru = _catat(_args_pola(pola, slot="16:00", kini=basi))
    assert [b["id"] for b in _terbaca(basi)] == [baru]
    assert [b["status"] for b in _tawaran()] == ["dibatalkan", "terbuka"]


def test_tawaran_kedaluwarsa_boleh_ditimpa_dan_lama_dibatalkan(pola):
    basi = _geser(SEKARANG, JAM_KEDALUWARSA + timedelta(seconds=1))
    _catat(_args_pola(pola, slot="16:00", kini=SEKARANG))
    baru = _catat(_args_pola(pola, slot="17:00", kini=basi))
    assert [(b["slot"], b["status"]) for b in _tawaran()] == [("16:00", "dibatalkan"), ("17:00", "terbuka")]
    assert baru == _tawaran()[1]["id"]


# --- minta jam penuh: POST ---------------------------------------------------------------------------

def test_minta_jam_penuh_kode_tidak_penuh_dicatat_tanpa_guru_dan_tanggal(siap, admin, tautan_ada, monkeypatch):
    minta, oid = _minta_jam_penuh(siap, monkeypatch)
    kode_grid = _kode_tidak_penuh(oid)
    assert kode_grid, "grid tanpa kode tidak penuh: fixture perlu jadwal guru"
    kode_http, isi, tajuk = _post_minta(siap, admin, minta, kode_grid[0])
    assert kode_http == 303 and tajuk["Location"] == RUTE_ANTREAN and WA not in isi
    assert _baris_tawaran() == [("minta_admin", minta, kode_grid[0], "terbuka")]
    assert _tawaran()[0]["tanggal"] is None and _tawaran()[0]["guru_id"] is None


def test_minta_kode_di_luar_daftar_ditolak_400_tanpa_tulis(siap, admin, tautan_ada, monkeypatch):
    minta, _ = _minta_jam_penuh(siap, monkeypatch)
    kode_http, isi, _ = _post_minta(siap, admin, minta, KODE_TIDAK_ADA)
    assert kode_http == 400 and WA not in isi and _tawaran() == []


def test_minta_ditutup_409_tanpa_tulis(siap, admin, tautan_ada, monkeypatch):
    minta, oid = _minta_jam_penuh(siap, monkeypatch)
    kode = _kode_tidak_penuh(oid)[0]
    oto.tutup_minta_admin(minta, oleh=OLEH, kini=SEKARANG)
    assert _post_minta(siap, admin, minta, kode)[0] == 409 and _tawaran() == []


def test_minta_order_berjadwal_409_tanpa_tulis(siap, admin, tautan_ada, monkeypatch):
    minta, oid = _minta_jam_penuh(siap, monkeypatch)
    kode = _kode_tidak_penuh(oid)[0]
    monkeypatch.setattr(bc, "fakta_order", lambda *a, **k: SimpleNamespace(aktif=True, berjadwal=True))
    assert _post_minta(siap, admin, minta, kode)[0] == 409 and _tawaran() == []


def test_minta_token_aksi_lain_403_tanpa_tulis(siap, admin, tautan_ada, monkeypatch):
    minta, oid = _minta_jam_penuh(siap, monkeypatch)
    kode = _kode_tidak_penuh(oid)[0]
    data = _token(admin, "jadwal_private_pola_tolak", {"target_id": minta})
    data.update({"id": str(minta), "kode": kode})
    assert minta_admin(siap, ui.RUTE_MINTA, admin, data)[0] == 403 and _tawaran() == []


def test_minta_non_admin_404_identik(siap):
    data = {"id": "1", "kode": "1-3-16:00"}
    acuan = minta_mentah(siap, "/admin/tidak-ada", None, data)[:2]
    assert minta_mentah(siap, ui.RUTE_MINTA, None, data)[:2] == acuan


# --- penempatan: form hanya untuk kode tidak penuh -----------------------------------------------------

def test_form_tawar_minta_hanya_memuat_kode_yang_diberikan(siap):
    isi = ui.form_tawar_minta(7, [{"kode": "1-3-16:00", "label": "Senin 16.00", "hampir": True}],
                              {"csrf": "c", "tinjauan": "t"})
    assert 'action="%s"' % ui.RUTE_MINTA in isi and 'name="kode"' in isi and 'value="1-3-16:00"' in isi
    assert 'value="7"' in isi and "hampir habis" in isi and WA not in isi


def test_tawar_minta_tanpa_jam_kosong_tidak_menampilkan_form(siap):
    item = {"jenis": oto.JENIS_JAM_PENUH, "minta_id": 7}
    assert apenh._tawar_minta({}, item, [{"kode": "a", "penuh": True}], True) is None


def test_tawar_minta_hanya_menawarkan_kode_tidak_penuh(siap, monkeypatch):
    monkeypatch.setattr(apenh.jah, "bentuk_token", lambda *a, **k: {"csrf": "c", "tinjauan": "t"})
    item = {"jenis": oto.JENIS_JAM_PENUH, "minta_id": 7}
    pilihan = [{"kode": "a", "penuh": True}, {"kode": "b", "penuh": False}]
    hasil = apenh._tawar_minta({"penangan": None, "principal": None}, item, pilihan, False)
    assert hasil["id"] == 7 and [p["kode"] for p in hasil["pilihan"]] == ["b"]


# --- antrean WA admin ---------------------------------------------------------------------------------

def test_antrean_menampilkan_tawaran_pola_lalu_tandai_terkirim(siap, admin, pola):
    assert _post_pola(siap, admin, pola)[0] == 303
    kode, isi, _ = minta_admin(siap, RUTE_ANTREAN, admin)
    assert kode == 200 and "Tawaran jam" in isi and NAMA in isi and WA in isi
    kunci = "tawar_jam:%d" % _tawaran()[0]["id"]
    kode_tandai = minta_admin(siap, RUTE_ANTREAN, admin, _token(admin, "pesan_wa_tandai", {"target_id": kunci}))[0]
    assert kode_tandai == 303
    assert _tanda_terkirim() == [kunci]
    assert "Tawaran jam" not in minta_admin(siap, RUTE_ANTREAN, admin)[1]


def test_antrean_menyembunyikan_tawaran_setelah_24_jam(siap, admin, pola, monkeypatch):
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: SEKARANG)
    assert _post_pola(siap, admin, pola)[0] == 303
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: _geser(SEKARANG, JAM_KEDALUWARSA))
    assert "Tawaran jam" in minta_admin(siap, RUTE_ANTREAN, admin)[1]
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: _geser(SEKARANG, JAM_KEDALUWARSA + timedelta(seconds=1)))
    assert "Tawaran jam" not in minta_admin(siap, RUTE_ANTREAN, admin)[1]


def test_antrean_menyembunyikan_tawaran_pola_yang_sudah_diputuskan(siap, admin, pola):
    assert _post_pola(siap, admin, pola)[0] == 303
    data = _token(admin, "jadwal_private_pola_tolak", {"target_id": pola})
    data["id"] = str(pola)
    assert minta_admin(siap, RUTE_TOLAK_POLA, admin, data)[0] == 303
    assert _baris_tawaran() == [("pola", pola, "16:00", "terbuka")]
    assert "Tawaran jam" not in minta_admin(siap, RUTE_ANTREAN, admin)[1]


def test_antrean_menyembunyikan_tawaran_minta_yang_sudah_ditutup(siap, admin, tautan_ada, monkeypatch):
    minta, oid = _minta_jam_penuh(siap, monkeypatch)
    _kontak(siap)
    assert _post_minta(siap, admin, minta, _kode_tidak_penuh(oid)[0])[0] == 303
    assert "Tawaran jam" in minta_admin(siap, RUTE_ANTREAN, admin)[1]
    oto.tutup_minta_admin(minta, oleh=OLEH, kini=SEKARANG)
    assert "Tawaran jam" not in minta_admin(siap, RUTE_ANTREAN, admin)[1]


def test_antrean_menyembunyikan_tawaran_bila_order_sudah_berjadwal(siap, admin, pola, monkeypatch):
    assert _post_pola(siap, admin, pola)[0] == 303
    monkeypatch.setattr(bc, "fakta_order", lambda *a, **k: SimpleNamespace(aktif=True, berjadwal=True))
    assert "Tawaran jam" not in minta_admin(siap, RUTE_ANTREAN, admin)[1]


# --- penempatan murid: form tawaran jam penuh hanya bila ada kode tidak penuh ----------------------------

RUTE_PENEMPATAN = "/admin/kelas/penempatan-murid"


def test_penempatan_minta_jam_penuh_menampilkan_form_tawaran(siap, admin, tautan_ada, monkeypatch):
    _minta_jam_penuh(siap, monkeypatch)
    kode, isi, _ = minta_admin(siap, RUTE_PENEMPATAN, admin)
    assert kode == 200 and 'action="%s"' % ui.RUTE_MINTA in isi and ui.COPY_TOMBOL_MINTA in isi


def test_penempatan_minta_jam_penuh_tanpa_kode_tidak_punya_form_dan_tautan_lama_tetap(siap, admin, tautan_ada, monkeypatch):
    _minta_jam_penuh(siap, monkeypatch, grid=False)
    _kontak(siap)
    kode, isi, _ = minta_admin(siap, RUTE_PENEMPATAN, admin)
    assert kode == 200 and 'action="%s"' % ui.RUTE_MINTA not in isi and "wa.me/" in isi


# --- migrasi dan batas pembaca ------------------------------------------------------------------------

def test_tabel_hilang_dibuat_ulang_saat_tulis_dan_versi_skema_tetap(siap, admin, pola):
    assert _post_pola(siap, admin, pola)[0] == 303
    with closing(sqlite3.connect(str(_berkas_privat()))) as kon:
        kon.execute("DROP TABLE private_tawaran")
        kon.commit()
    assert _post_pola(siap, admin, pola)[0] == 303
    assert len(_tawaran()) == 1 and _user_version() == 1


def test_tawaran_hanya_dibaca_modul_admin_dan_antrean():
    mesin = Path(__file__).resolve().parents[1]
    pemakai = {p.stem for p in mesin.glob("*.py")
               if re.search(r"jadwal_private_tawaran|private_tawaran", p.read_text(encoding="utf-8"))}
    assert pemakai <= IZIN_PEMAKAI_TAWARAN
