"""Target harian + bonus XP (keputusan Pemilik 2 Des 2026): gratis 1 / tanpa batas 3, +50 XP sekali per hari WIB.

Data sepenuhnya sintetis di tmp_path. Invariant: hanya anak pemilik sesi, satu bonus per tanggal, sakelar mati tanpa
tulis, XP tidak turun saat status berubah, penghapusan akun membersihkan baris anak itu, kartu tanpa kunci/harga.
"""
import pytest

import akses_harian
import database
import family_deletion
import harian_http
import harian_waktu
import ulangi_salah
import xp_bonus
import xp_level
from test_harian_latihan_store import (T0, _anak, _mulai, _selesaikan,  # noqa: F401
                                       jalur, kon, lingkungan)
from test_harian_http import (DASAR, MURID_DUA, _db, _get, _hapus_html,  # noqa: F401
                              _mulai as _mulai_http, _post,
                              _selesaikan as _selesaikan_http, jam, server)


@pytest.fixture
def xp_hidup(monkeypatch):
    monkeypatch.setattr(xp_level, "aktif", lambda: True)


def _catat(kon, siswa, sekarang=T0):
    kon.execute("BEGIN IMMEDIATE")
    try:
        return xp_bonus.catat_bila_tercapai(kon, siswa, sekarang)
    finally:
        kon.commit()


def _akses(monkeypatch, tanpa_batas: bool):
    sumber = "langganan" if tanpa_batas else "gratis"
    monkeypatch.setattr(akses_harian, "akses",
                        lambda k, s, kini: akses_harian.Akses(tanpa_batas, sumber))


# --- kontrak modul ------------------------------------------------------------------------------

def test_modul_bukan_berkas_kontrak_rilis():
    """Stem schema/migrat/database/store masuk sidik kontrak; target/bonus tidak boleh menggesernya."""
    assert not any(k in xp_bonus.__name__ for k in ("schema", "migrat", "database", "store"))


def test_target_mengikuti_status_akses_anak(kon, monkeypatch):
    siswa = _anak(kon)
    _akses(monkeypatch, False)
    assert xp_bonus.target(kon, siswa, T0) == xp_bonus.TARGET_GRATIS == 1
    _akses(monkeypatch, True)
    assert xp_bonus.target(kon, siswa, T0) == xp_bonus.TARGET_TANPA_BATAS == 3


def test_selesai_hari_ini_hanya_sesi_anak_dan_hari_wib(kon):
    siswa = _anak(kon)
    lain = _anak(kon, "Anak Lain", "guru-lain")
    awal = harian_waktu.awal_hari_wib(T0)

    def _sesi(pemilik, epoch, status):
        kon.execute("INSERT INTO harian_sesi(siswa_id,tingkat,seed,jumlah_soal,mulai_epoch,status,selesai_epoch) "
                    "VALUES (?,'t1',1,10,?,?,?)", (pemilik, epoch, status, epoch if status == "selesai" else None))

    _sesi(siswa, awal + 10, "selesai")
    _sesi(siswa, awal + 100, "selesai")
    _sesi(siswa, awal - 10, "selesai")       # kemarin WIB
    _sesi(siswa, awal + 200, "berjalan")     # belum selesai
    _sesi(lain, awal + 300, "selesai")       # anak lain

    assert xp_bonus.selesai_hari_ini(kon, siswa, T0) == 2
    assert xp_bonus.selesai_hari_ini(kon, lain, T0) == 1


def test_sesi_ulangi_tidak_menambah_target(kon, xp_hidup, monkeypatch):
    siswa = _anak(kon)
    for ddl in ulangi_salah.DDL:
        kon.execute(ddl)
    kon.execute("INSERT INTO harian_ulangi_sesi(siswa_id,jumlah_soal,mulai_epoch,selesai_epoch,status) "
                "VALUES (?,10,?,?,'selesai')", (siswa, T0, T0))
    kon.commit()
    _akses(monkeypatch, False)

    assert xp_bonus.selesai_hari_ini(kon, siswa, T0) == 0
    assert _catat(kon, siswa) is False
    assert not xp_bonus.ada(kon)


# --- pencatatan bonus ---------------------------------------------------------------------------

def test_bonus_dicatat_sekali_per_hari_append_only(kon, xp_hidup, monkeypatch):
    siswa = _anak(kon)
    _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)
    _akses(monkeypatch, False)
    assert not xp_bonus.ada(kon)

    assert _catat(kon, siswa) is True
    baris = [tuple(b) for b in kon.execute(
        "SELECT siswa_id, tanggal, target, xp, dicatat_epoch FROM harian_bonus_target")]
    assert baris == [(siswa, harian_waktu.tanggal_wib(T0), 1, 50, T0)]
    assert xp_bonus.jumlah_xp(kon, siswa) == 50
    assert xp_level.hitung(kon, siswa).total == 150

    assert _catat(kon, siswa) is False                       # jawaban/POST ulang
    _akses(monkeypatch, True)                                # status berubah setelah tercatat
    assert _catat(kon, siswa) is False
    assert [tuple(b) for b in kon.execute(
        "SELECT siswa_id, tanggal, target, xp FROM harian_bonus_target")] == [(siswa, harian_waktu.tanggal_wib(T0), 1, 50)]


def test_xp_tidak_turun_saat_status_akses_berubah(kon, xp_hidup, monkeypatch):
    siswa = _anak(kon)
    _akses(monkeypatch, True)
    for _ in range(3):
        _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)
    assert _catat(kon, siswa) is True
    dengan_bonus = xp_level.hitung(kon, siswa).total
    assert dengan_bonus == 3 * 10 * 10 + 50

    _akses(monkeypatch, False)                               # akses turun jadi gratis
    assert xp_level.hitung(kon, siswa).total == dengan_bonus
    assert xp_bonus.jumlah_xp(kon, siswa) == 50
    assert "Target hari ini 3/1" in xp_bonus.kartu_beranda(kon, siswa, T0)


def test_sakelar_mati_tanpa_tulis_dan_tanpa_kartu(kon, monkeypatch):
    monkeypatch.setattr(xp_level, "aktif", lambda: False)
    siswa = _anak(kon)
    _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)

    assert _catat(kon, siswa) is False
    assert not xp_bonus.ada(kon)
    assert xp_bonus.jumlah_xp(kon, siswa) == 0
    assert xp_bonus.kartu_beranda(kon, siswa, T0) == ""
    assert xp_level.hitung(kon, siswa).total == 100


def test_tulis_bonus_wajib_di_dalam_transaksi(kon, xp_hidup, monkeypatch):
    siswa = _anak(kon)
    _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)
    _akses(monkeypatch, False)
    with pytest.raises(RuntimeError):
        xp_bonus.catat_bila_tercapai(kon, siswa, T0)


# --- kartu beranda ------------------------------------------------------------------------------

@pytest.mark.parametrize("selesai, target, potongan", [
    (0, 1, "Satu sesi lagi, dapat 50 XP bonus!"),
    (1, 3, "2 sesi lagi, dapat 50 XP bonus!"),
    (1, 1, "Target hari ini tercapai! +50 XP bonus."),
])
def test_kartu_tiga_keadaan(kon, xp_hidup, monkeypatch, selesai, target, potongan):
    siswa = _anak(kon)
    _akses(monkeypatch, target == 3)
    for _ in range(selesai):
        _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)

    kartu = xp_bonus.kartu_beranda(kon, siswa, T0)
    assert "Target Latihan Harian hari ini" in kartu
    assert "Target hari ini %d/%d" % (selesai, target) in kartu
    assert potongan in kartu
    assert "Rp" not in kartu and "kunci" not in kartu.lower()


# --- penghapusan ---------------------------------------------------------------------------------

def test_hapus_bonus_hanya_anak_target(kon, xp_hidup, monkeypatch):
    anak = _anak(kon)
    lain = _anak(kon, "Anak Lain", "guru-lain")
    _akses(monkeypatch, False)
    for siswa in (anak, lain):
        _selesaikan(kon, siswa, _mulai(kon, siswa)[0].id)
        assert _catat(kon, siswa) is True

    xp_bonus.hapus_siswa(kon, (anak,))

    assert xp_bonus.jumlah_xp(kon, anak) == 0
    assert xp_bonus.jumlah_xp(kon, lain) == 50


def test_penghapusan_keluarga_membuang_bonus(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa = database.tambah_siswa(kon, "Anak Uji", tingkat="P3", pemilik="guru")
        xp_bonus._pasang(kon)
        kon.execute("INSERT INTO harian_bonus_target(siswa_id,tanggal,target,xp,dicatat_epoch) "
                    "VALUES (?,?,1,50,?)", (siswa, harian_waktu.tanggal_wib(T0), T0))
        kon.commit()

    family_deletion._ubah_belajar(jalur, "guru", "akun_" + "d" * 32, "pseudonim-uji")

    with database.buka(jalur) as kon:
        assert kon.execute("SELECT COUNT(*) FROM harian_bonus_target").fetchone()[0] == 0


# --- integrasi HTTP -----------------------------------------------------------------------------

@pytest.fixture
def xp_http(server, monkeypatch):
    monkeypatch.setattr(xp_level, "aktif", lambda: True)
    return server


def test_http_selesai_mencatat_bonus_dan_kartu(xp_http):
    sesi = _mulai_http(xp_http)
    _selesaikan_http(xp_http, sesi)

    with xp_http.buka() as kon:
        assert [tuple(b) for b in kon.execute("SELECT tanggal, target, xp FROM harian_bonus_target")] == [
            (harian_waktu.tanggal_wib(T0), 1, 50)]
        assert xp_level.hitung(kon, xp_http.anak_satu).total == 150
        assert "Target" not in harian_http.kartu_ringkas_les(kon, xp_http.anak_satu)

    isi = _hapus_html(_get(xp_http, "/murid").isi)
    assert "Level 1 · 150 / 500 XP" in isi
    assert "Target hari ini 1/1" in isi
    assert "Target hari ini tercapai! +50 XP bonus." in isi


def test_http_jawab_ulang_tidak_menambah_bonus(xp_http):
    sesi = _mulai_http(xp_http)
    _selesaikan_http(xp_http, sesi)
    assert _post(xp_http, DASAR + "/sesi/%d/jawab" % sesi, {"no": "10", "pilihan": "A"}).kode == 303

    with xp_http.buka() as kon:
        assert xp_bonus.jumlah_xp(kon, xp_http.anak_satu) == 50
    assert len(_db(xp_http, "SELECT * FROM harian_bonus_target")) == 1


def test_http_sakelar_mati_tanpa_tabel_bonus(server, monkeypatch):
    monkeypatch.setattr(xp_level, "aktif", lambda: False)
    sesi = _mulai_http(server)
    _selesaikan_http(server, sesi)

    assert _db(server, "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='harian_bonus_target'")[0][0] == 0
    isi = _hapus_html(_get(server, "/murid").isi)
    assert "XP" not in isi and "Target Latihan Harian" not in isi


def test_http_bonus_hanya_anak_pemilik_sesi(xp_http):
    sesi = _mulai_http(xp_http)
    _selesaikan_http(xp_http, sesi)

    with xp_http.buka() as kon:
        assert xp_bonus.jumlah_xp(kon, xp_http.anak_dua) == 0
    isi_dua = _hapus_html(_get(xp_http, "/murid", MURID_DUA).isi)
    assert "Target hari ini 1/1" not in isi_dua
    assert "Target hari ini 0/1" in isi_dua
