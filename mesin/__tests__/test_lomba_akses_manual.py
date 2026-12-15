"""Akses Lomba gratis dari admin, gerbang hari H, penutupan penugasan gratis lama, dan label paket di Panel Guru. Data sintetis."""
from __future__ import annotations

import datetime
import inspect
import sqlite3

import pytest

import contest_assignment_store as AS
import contest_gate as G
import database
import lomba_akses_manual as manual
import lomba_paket_akses as akses
import lomba_paket_kit as K
import lomba_paket_les as les
import lomba_paket_putusan as putusan
import lomba_paket_ringkas as ringkas
import pesanan_alur
import pesanan_dasar as d
import schema_lomba_paket as sk
import serve
from schema_pesanan import CATATAN_REFUND

LEWAT = "2026-12-21T03:00:00"
ADMIN_B = "admin_kedua"


@pytest.fixture()
def kon(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "belajar.db")
    database.siapkan(database.BAWAAN)  # eksplisit: argumen bawaan terikat ke DB lokal saat impor
    with database.buka() as k:
        K.siapkan_event(k)
        yield k


def _beri(kon, siswa, event=K.EVENT, alasan="Saudara kandung", kini=K.KINI):
    return manual.beri(kon, siswa, event, alasan, K.ADMIN, kini)


def _gratis_lama(kon, siswa, event=K.EVENT, aktif=True):
    AS.atur(kon, siswa, aktif=aktif, target_harian=4, tampil_hitung_mundur=None, durasi_latihan_detik=1200,
            durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, paket_id=event, sekarang=1, oleh="guru-lama")
    kon.commit()


# --- beri dan cabut ---------------------------------------------------------------------------------------

def test_beri_menyalakan_dan_mencatat_siapa_kapan_alasan(kon):
    siswa, lain = K.anak(kon), K.anak(kon, "Anak Lain")
    _beri(kon, siswa, alasan="  Saudara   kandung ")
    assert K.aktif(kon, siswa) and G.aktif_untuk(kon, siswa) and not K.aktif(kon, lain)
    catatan, = manual.riwayat(kon, siswa)
    assert (catatan["alasan"], catatan["oleh"], catatan["dibuat"], catatan["dicabut"]) == (
        "Saudara kandung", K.ADMIN, K.KINI, None)
    assert kon.execute("SELECT COUNT(*) FROM lombapaket_order").fetchone()[0] == 0


@pytest.mark.parametrize("alasan", ["", "  ", "ab", "x" * 201, None, 5, "baris\x00nol"])
def test_alasan_wajib_dan_dibatasi_tanpa_tulis(kon, alasan):
    siswa = K.anak(kon)
    sebelum = K.isi_tabel(kon)
    with pytest.raises(d.PesananDataTidakSah):
        _beri(kon, siswa, alasan=alasan)
    assert K.isi_tabel(kon) == sebelum


@pytest.mark.parametrize("ubah,kini", [({"status": "arsip"}, K.KINI), ({"status": "draf"}, K.KINI), ({}, LEWAT)])
def test_event_tertutup_atau_lewat_ditolak(kon, ubah, kini):
    siswa = K.anak(kon)
    K.siapkan_event(kon, **ubah)
    sebelum = K.isi_tabel(kon)
    with pytest.raises(manual.AksesKonflik):
        _beri(kon, siswa, kini=kini)
    assert K.isi_tabel(kon) == sebelum


def test_event_atau_anak_tak_dikenal_ditolak(kon):
    siswa = K.anak(kon)
    sebelum = K.isi_tabel(kon)
    with pytest.raises(manual.AksesKonflik):
        _beri(kon, siswa, event="tidak_ada")
    with pytest.raises(d.PesananTidakDitemukan):
        _beri(kon, 987654)
    assert K.isi_tabel(kon) == sebelum


def test_ditolak_bila_lomba_masih_berjalan_dari_paket_atau_akses(kon):
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba B")
    pembeli, gratis = K.anak(kon), K.anak(kon, "Anak Gratis")
    K.lunas(kon, pembeli, K.paket(kon))
    _beri(kon, gratis)
    sebelum = K.isi_tabel(kon)
    for siswa in (pembeli, gratis):
        for event in (K.EVENT, K.EVENT_B):
            with pytest.raises(manual.AksesKonflik):
                _beri(kon, siswa, event=event)
    assert K.isi_tabel(kon) == sebelum


def test_cabut_menghentikan_dan_hanya_sekali_dan_hanya_milik_anak_itu(kon):
    siswa, lain = K.anak(kon), K.anak(kon, "Anak Lain")
    akses_id, akses_lain = _beri(kon, siswa), _beri(kon, lain)
    sebelum = K.isi_tabel(kon)
    with pytest.raises(manual.AksesKonflik):
        manual.cabut(kon, siswa, akses_lain, ADMIN_B, K.BESOK)
    assert K.isi_tabel(kon) == sebelum
    manual.cabut(kon, siswa, akses_id, ADMIN_B, K.BESOK)
    assert not K.aktif(kon, siswa) and not G.aktif_untuk(kon, siswa) and K.aktif(kon, lain)
    catatan, = manual.riwayat(kon, siswa)
    assert (catatan["dicabut"], catatan["dicabut_oleh"], catatan["oleh"]) == (K.BESOK, ADMIN_B, K.ADMIN)
    with pytest.raises(manual.AksesKonflik):
        manual.cabut(kon, siswa, akses_id, ADMIN_B, K.BESOK)
    _beri(kon, siswa, kini=K.BESOK)
    assert K.aktif(kon, siswa) and len(manual.riwayat(kon, siswa)) == 2


def test_event_batal_anak_bisa_dipindah_ke_event_lain(kon):
    """P-f: event diarsip -> Mode Lomba berhenti; admin memberi akses ke event lain tanpa menyentuh pembelian."""
    siswa = K.anak(kon)
    K.lunas(kon, siswa, K.paket(kon))
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba Pengganti")
    K.siapkan_event(kon, status="arsip")
    assert not G.aktif_untuk(kon, siswa)
    order = [tuple(b) for b in kon.execute("SELECT * FROM lombapaket_order")]
    _beri(kon, siswa, event=K.EVENT_B, alasan="Event lama batal")
    assert G.aktif_untuk(kon, siswa) and K.aktif(kon, siswa, K.EVENT_B) and not K.aktif(kon, siswa)
    assert [tuple(b) for b in kon.execute("SELECT * FROM lombapaket_order")] == order


def test_refund_paket_menghentikan_walau_pernah_ada_akses_gratis_yang_dicabut(kon):
    siswa = K.anak(kon)
    _gratis = _beri(kon, siswa)
    manual.cabut(kon, siswa, _gratis, K.ADMIN, K.KINI)
    order = K.lunas(kon, siswa, K.paket(kon))
    putusan.catat_refund(kon, order, "refund_sintetis_1", K.ADMIN, sorted(set(CATATAN_REFUND) - {"lainnya"})[0], K.BESOK)
    assert not K.aktif(kon, siswa)  # akses yang sudah dicabut tidak hidup lagi
    _beri(kon, siswa, kini=K.BESOK)
    assert K.aktif(kon, siswa)  # setelah refund admin tetap bisa memberi akses gratis


@pytest.mark.parametrize("sql", [
    "UPDATE lomba_akses_manual SET alasan='lain sekali'",
    "UPDATE lomba_akses_manual SET siswa_id=2",
    "UPDATE lomba_akses_manual SET oleh='admin_lain'",
    "UPDATE lomba_akses_manual SET dicabut='2026-12-02T03:00:00'",
])
def test_catatan_akses_tidak_bisa_diubah(kon, sql):
    siswa, _lain = K.anak(kon), K.anak(kon, "Anak Lain")
    _beri(kon, siswa)
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute(sql)
    kon.rollback()


def test_gagal_menyelaraskan_membatalkan_catatan(kon, monkeypatch):
    siswa = K.anak(kon)
    sebelum = K.isi_tabel(kon)
    monkeypatch.setattr(akses, "selaraskan", lambda *_a: (_ for _ in ()).throw(RuntimeError("uji")))
    with pytest.raises(RuntimeError):
        _beri(kon, siswa)
    assert K.isi_tabel(kon) == sebelum


def test_pencabutan_tidak_bisa_dibatalkan_atau_diubah(kon):
    siswa = K.anak(kon)
    manual.cabut(kon, siswa, _beri(kon, siswa), K.ADMIN, K.KINI)
    for sql in ("UPDATE lomba_akses_manual SET dicabut=NULL,dicabut_oleh=NULL",
                "UPDATE lomba_akses_manual SET dicabut_oleh='admin_lain'"):
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(sql)
        kon.rollback()


def test_akses_gratis_di_event_yang_diarsip_tidak_menghalangi_event_lain(kon):
    siswa = K.anak(kon)
    _beri(kon, siswa)
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba Pengganti")
    K.siapkan_event(kon, status="arsip")
    assert not akses.hak(kon, siswa, K.KINI)
    _beri(kon, siswa, event=K.EVENT_B)
    assert [h.event_id for h in akses.hak(kon, siswa, K.KINI)] == [K.EVENT_B] and not K.aktif(kon, siswa)


# --- gerbang hari H ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("wib,hidup", [((2026, 12, 20, 23, 59), True), ((2026, 12, 21, 0, 0), False)])
def test_gerbang_tertutup_sesudah_hari_h_wib(kon, monkeypatch, wib, hidup):
    siswa = K.anak(kon)
    K.lunas(kon, siswa, K.paket(kon))
    saat = datetime.datetime(*wib, tzinfo=datetime.timezone(datetime.timedelta(hours=7)))
    monkeypatch.setattr(G, "_sekarang", lambda: int(saat.timestamp()))
    assert G.aktif_untuk(kon, siswa) is hidup
    assert K.aktif(kon, siswa)  # baris tetap: guru masih mencatat hasil resmi


def test_gerbang_event_tanpa_tanggal_tetap_terbuka(kon, monkeypatch):
    siswa = K.anak(kon)
    K.siapkan_event(kon, tanggal=None)
    _beri(kon, siswa)
    monkeypatch.setattr(G, "_sekarang", lambda: 2_000_000_000)
    assert G.aktif_untuk(kon, siswa)


# --- penutupan penugasan gratis lama ----------------------------------------------------------------------

def test_penutupan_hanya_mematikan_yang_tanpa_dasar(kon):
    pid = K.paket(kon)
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba B")
    gratis_lama, mati, pembeli, diberi, beda_event = (K.anak(kon, "Anak %d" % i) for i in range(5))
    _gratis_lama(kon, gratis_lama)
    _gratis_lama(kon, mati, aktif=False)
    K.lunas(kon, pembeli, pid)
    _beri(kon, diberi)
    K.lunas(kon, beda_event, pid, n=2)
    _gratis_lama(kon, beda_event, K.EVENT_B)
    assert akses.tutup_tanpa_dasar(kon, K.BESOK) == 2
    assert [K.aktif(kon, s) for s in (gratis_lama, mati, pembeli, diberi, beda_event)] == [False, False, True, True, True]
    assert not K.aktif(kon, beda_event, K.EVENT_B)
    baris = AS.ambil_event(kon, gratis_lama, K.EVENT)
    assert (baris.target_harian, baris.durasi_latihan_detik) == (4, 1200)  # setelan lama tetap
    sesudah = K.isi_tabel(kon)
    assert akses.tutup_tanpa_dasar(kon, K.BESOK) == 0 and K.isi_tabel(kon) == sesudah


def test_penutupan_tidak_mematikan_pembeli_yang_eventnya_sudah_lewat_atau_arsip(kon):
    siswa = K.anak(kon)
    K.lunas(kon, siswa, K.paket(kon))
    K.siapkan_event(kon, status="arsip")
    assert akses.tutup_tanpa_dasar(kon, LEWAT) == 0 and K.aktif(kon, siswa)


def test_penutupan_akses_dicabut_dan_tagihan_belum_lunas_bukan_dasar(kon):
    dicabut, menunggu = K.anak(kon), K.anak(kon, "Anak Menunggu")
    manual.cabut(kon, dicabut, _beri(kon, dicabut), K.ADMIN, K.KINI)
    K.tagih(kon, menunggu, K.paket(kon))
    for siswa in (dicabut, menunggu):
        _gratis_lama(kon, siswa)
    assert akses.tutup_tanpa_dasar(kon, K.BESOK) == 2


def test_startup_menutup_dan_gagalnya_tidak_menjatuhkan_server(kon, monkeypatch, caplog):
    siswa = K.anak(kon)
    _gratis_lama(kon, siswa)
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: K.BESOK)
    asli = akses._setel
    monkeypatch.setattr(akses, "_setel", lambda *_a: (_ for _ in ()).throw(RuntimeError("rahasia anak")))
    akses.siapkan_saat_start()
    assert K.aktif(kon, siswa) and "RuntimeError" in caplog.text and "rahasia" not in caplog.text
    monkeypatch.setattr(akses, "_setel", asli)
    akses.siapkan_saat_start()
    assert not K.aktif(kon, siswa) and "1 penugasan" in caplog.text
    sumber = inspect.getsource(serve.main)
    assert sumber.index("admin_students.siapkan(") < sumber.index("lomba_paket_akses.siapkan_saat_start()")


# --- label Panel Guru -------------------------------------------------------------------------------------

def test_label_paket_penuh_upgrade_gratis_dan_bukan_milik(kon, monkeypatch):
    pid = K.paket(kon)
    penuh, naik, gratis, polos, asing = (K.anak(kon, "Anak %d" % i) for i in range(5))
    K.lunas(kon, penuh, pid)
    K.lunas(kon, naik, pid, K.UPGRADE, n=2)
    _beri(kon, gratis)
    K.lunas(kon, asing, pid, n=3)
    monkeypatch.setattr(les, "baca", lambda *_a, **_k: K.UPGRADE)
    hasil = ringkas.label(kon, [penuh, naik, gratis, polos], K.EVENT, K.KINI)
    assert hasil == {penuh: "8×", naik: "8× · sisa 5", gratis: "Akses gratis"}


def test_label_les_lain_galat_baca_dan_db_tanpa_tabel(kon, monkeypatch):
    siswa = K.anak(kon)
    K.lunas(kon, siswa, K.paket(kon), K.UPGRADE)
    monkeypatch.setattr(les, "baca", lambda *_a, **_k: K.PENUH)
    assert ringkas.label(kon, [siswa], K.EVENT, K.KINI) == {siswa: "8×"}
    monkeypatch.setattr(les, "baca", lambda *_a, **_k: (_ for _ in ()).throw(les.GALAT_BACA[0]("uji")))
    assert ringkas.label(kon, [siswa], K.EVENT, K.KINI) == {siswa: "8×"}
    kosong = sqlite3.connect(":memory:")
    assert ringkas.label(kosong, [siswa], K.EVENT, K.KINI) == {}


def test_alasan_tetap_di_batas_skema():
    assert (sk.ALASAN_MIN, sk.ALASAN_MAKS) == (3, 200) and "lomba_akses_manual" not in sk.TABEL
