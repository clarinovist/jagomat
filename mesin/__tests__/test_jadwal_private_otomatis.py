"""Penempatan Private otomatis (Fase 4, K-A): pilihan jam dari kapasitas, kunci dalam satu transaksi, rebutan slot terakhir."""
from __future__ import annotations

import pytest

import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_store as js
import kapasitas_baca as kb
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan

G1 = "akun_" + "1" * 32
G2 = "akun_" + "2" * 32
KINI = "2026-11-21T00:00:00"        # Sabtu 21 Nov 07.00 WIB
KODE = "0-2-16:00"                   # Senin & Rabu 16.00 WIB


@pytest.fixture()
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    blok = {G1: ((1, 900, 1080), (3, 900, 1080))}
    monkeypatch.setattr(kb, "guru_aktif", lambda: {g: g[-4:] for g in blok})
    monkeypatch.setattr(kb, "linimasa_guru", lambda ids: {g: ((None, b),) for g, b in blok.items() if g in ids})
    with js.buka(path, tulis_data=True) as kon:
        a = kelas_kit.lunas(kon, 1, "private", n=1).order_id
        b = kelas_kit.lunas(kon, 2, "private", n=2).order_id
    return path, a, b, blok


def _jumlah_sesi(path, order_id):
    with js.buka(path) as kon:
        return kon.execute("SELECT COUNT(*) FROM jadwal_pertemuan WHERE order_id=?", (order_id,)).fetchone()[0]


def test_rebutan_slot_terakhir_yang_kedua_penuh_tanpa_tulis(lingkungan):
    path, a, b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        assert oto.kunci_order(kon, a, KODE, KINI) == G1
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalPenuh):
            oto.kunci_order(kon, b, KODE, KINI)
    assert _jumlah_sesi(path, a) == 8
    assert _jumlah_sesi(path, b) == 0


def test_jam_lain_masih_bisa_dan_pertemuan_ikut_pola(lingkungan):
    path, a, b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        oto.kunci_order(kon, a, KODE, KINI)
        assert oto.kunci_order(kon, b, "0-2-17:00", KINI) == G1
        mulai = [r[0] for r in kon.execute("SELECT mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (b,))]
    hari = [jd.tanggal_wib(m).weekday() for m in mulai]
    assert set(hari) == {0, 2} and len(mulai) == 8


def test_pilihan_menandai_penuh_hampir_dan_ada(lingkungan, monkeypatch):
    path, a, b, blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        oto.kunci_order(kon, a, KODE, KINI)
    with js.buka(path) as kon:
        _oid, pilihan = oto.pilihan_untuk(kon, kelas_kit.AKUN_A, 2, KINI)
    status = {p.kode: p.status for p in pilihan}
    assert status[KODE] == oto.STATUS_PENUH
    assert status["0-2-17:00"] == oto.STATUS_HAMPIR
    assert status["1-3-16:00"] == oto.STATUS_PENUH      # Selasa/Kamis: guru tidak berjadwal


def test_guru_paling_padat_dipilih(lingkungan, monkeypatch):
    path, a, _b, blok = lingkungan
    luas = {G1: ((1, 900, 1080), (3, 900, 1080), (5, 600, 1200)), G2: ((1, 900, 1080), (3, 900, 1080))}
    monkeypatch.setattr(kb, "guru_aktif", lambda: {g: g[-4:] for g in luas})
    monkeypatch.setattr(kb, "linimasa_guru", lambda ids: {g: ((None, x),) for g, x in luas.items() if g in ids})
    with js.buka(path, tulis_data=True) as kon:
        assert oto.kunci_order(kon, a, KODE, KINI) == G2


def test_jalur_orang_tua_order_harus_milik_akun(lingkungan):
    path, a, _b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(Exception):
            oto.kunci_order(kon, a, KODE, KINI, akun_id="akun_" + "f" * 32, siswa_id=1)
    assert _jumlah_sesi(path, a) == 0


def test_minta_admin_idempoten_dan_tutup(lingkungan):
    path, a, _b, _blok = lingkungan
    assert oto.catat_minta_admin(a, oto.JENIS_JAM_PENUH, "Senin & Rabu 16.00", KINI) is True
    assert oto.catat_minta_admin(a, oto.JENIS_JAM_PENUH, "lagi", KINI) is False
    terbuka = oto.minta_admin_terbuka()
    assert [m["order_id"] for m in terbuka] == [a]
    oto.tutup_minta_order(a, oleh="sistem", kini=KINI)
    assert oto.minta_admin_terbuka() == []


@pytest.mark.parametrize("kode", ["0-0-16:00", "0-6-16:00", "0-2-16:30", "a-b-c", "", None, "0-2-16:00-1"])
def test_kode_pilihan_tidak_sah(kode):
    with pytest.raises(jd.JadwalTidakSah):
        oto.urai_kode(kode)


# --- guru pilihan admin (`guru_id`): dicek ulang di dalam `kunci_order`, tanpa tulis bila tidak sah -----------

def _jumlah_penempatan(path, order_id):
    with js.buka(path) as kon:
        return kon.execute("SELECT COUNT(*) FROM jadwal_penempatan WHERE order_id=?", (order_id,)).fetchone()[0]


def _guru_penempatan(path, order_id):
    with js.buka(path) as kon:
        baris = kon.execute("SELECT guru_id FROM jadwal_penempatan WHERE order_id=? AND kelompok_id IS NULL",
                            (order_id,)).fetchone()
    return None if baris is None else baris[0]


@pytest.fixture()
def dua_guru(lingkungan, monkeypatch):
    """G1 punya jam kosong lebih banyak daripada G2, jadi sistem memilih G2 dan admin boleh memilih G1."""
    path, a, b, _blok = lingkungan
    luas = {G1: ((1, 900, 1080), (3, 900, 1080), (5, 600, 1200)), G2: ((1, 900, 1080), (3, 900, 1080))}
    monkeypatch.setattr(kb, "guru_aktif", lambda: {g: g[-4:] for g in luas})
    monkeypatch.setattr(kb, "linimasa_guru", lambda ids: {g: ((None, x),) for g, x in luas.items() if g in ids})
    return path, a, b


def test_guru_pilihan_admin_dipakai_walau_sistem_akan_memilih_lain(dua_guru):
    path, a, _b = dua_guru
    with js.buka(path, tulis_data=True) as kon:
        assert oto.kunci_order(kon, a, KODE, KINI, guru_id=G1) == G1
    assert _guru_penempatan(path, a) == G1
    assert _jumlah_sesi(path, a) == 8


def test_tanpa_guru_pilihan_sistem_tetap_memilih_jam_kosong_tersedikit(dua_guru):
    path, a, _b = dua_guru
    with js.buka(path, tulis_data=True) as kon:
        assert oto.kunci_order(kon, a, KODE, KINI, guru_id=None) == G2
    assert _guru_penempatan(path, a) == G2


def test_guru_pilihan_yang_tidak_kosong_ditolak_tanpa_tulis(lingkungan):
    path, a, b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        oto.kunci_order(kon, a, KODE, KINI)
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalKonflik):
            oto.kunci_order(kon, b, KODE, KINI, guru_id=G1)
    assert _jumlah_penempatan(path, b) == 0
    assert _jumlah_sesi(path, b) == 0


def test_guru_tidak_dikenal_ditolak_tanpa_tulis(lingkungan):
    path, a, _b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalKonflik):
            oto.kunci_order(kon, a, KODE, KINI, guru_id="akun_" + "9" * 32)
    assert _jumlah_penempatan(path, a) == 0
    assert _jumlah_sesi(path, a) == 0


def test_guru_nonaktif_ditolak_tanpa_tulis(lingkungan, monkeypatch):
    path, a, _b, _blok = lingkungan
    dengan_jadwal = {G1: ((1, 900, 1080), (3, 900, 1080)), G2: ((1, 900, 1080), (3, 900, 1080))}
    monkeypatch.setattr(kb, "guru_aktif", lambda: {G1: "1111"})   # G2 tidak lagi aktif
    monkeypatch.setattr(kb, "linimasa_guru",
                        lambda ids: {g: ((None, x),) for g, x in dengan_jadwal.items() if g in ids})
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalKonflik):
            oto.kunci_order(kon, a, KODE, KINI, guru_id=G2)
    assert _jumlah_penempatan(path, a) == 0


def test_jalur_orang_tua_tidak_boleh_memilih_guru(lingkungan):
    path, a, _b, _blok = lingkungan
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalTidakSah):
            oto.kunci_order(kon, a, KODE, KINI, akun_id=kelas_kit.AKUN_A, siswa_id=1, guru_id=G1)
    assert _jumlah_penempatan(path, a) == 0


def test_calon_manual_urut_jam_kosong_tersedikit_dulu(dua_guru):
    path, a, _b = dua_guru
    with js.buka(path) as kon:
        calon = oto.calon_manual(kon, a, KINI)
    assert [g for g, _menit in calon] == [G2, G1]
    assert calon[0][1] < calon[1][1]


def test_guru_tidak_kosong_hanya_di_pertemuan_kedelapan_ditolak_tanpa_tulis(lingkungan, monkeypatch):
    """Sesi G1 hanya bentrok di pertemuan ke-8: guru pilihan admin tetap ditolak (kosong harus di SEMUA pertemuan)."""
    path, a, b, _blok = lingkungan
    kedelapan = oto.rencana(0, 2, "16:00", KINI)[7]
    sesi_asli = kb.sesi_dari_kon
    monkeypatch.setattr(kb, "sesi_dari_kon", lambda kon, awal, akhir: sesi_asli(kon, awal, akhir) + [
        {"guru": G1, "mulai": kedelapan, "menit": dsr.MENIT_SESI}])
    with js.buka(path, tulis_data=True) as kon:
        with pytest.raises(jd.JadwalKonflik):
            oto.kunci_order(kon, b, KODE, KINI, guru_id=G1)
    assert _jumlah_penempatan(path, b) == 0
    assert _jumlah_sesi(path, b) == 0
