"""Panel Guru v2: format jadwal Mini Class, detail kelompok, dan tanggal honor (data sintetis, murni render)."""
import guru_v2_pages as pg

SESI = [
    {"ke": 1, "mulai": "2026-11-21T02:00:00", "dibatalkan": False, "tercatat": True},  # Sab 09.00 WIB
    {"ke": 2, "mulai": "2026-11-24T02:00:00", "dibatalkan": False, "tercatat": False},  # Sel 09.00 WIB
    {"ke": 3, "mulai": "2026-11-26T12:00:00", "dibatalkan": True, "tercatat": False},  # Kam, dibatalkan
]


def test_pola_mingguan_dari_pertemuan_tidak_dibatalkan():
    assert pg._pola_mingguan(SESI) == "Sel & Sab 09.00"
    assert pg._pola_mingguan([]) == ""


def test_tanggal_mulai_pertemuan_pertama():
    assert pg._tanggal_mulai(list(reversed(SESI))) == "21 Nov"
    assert pg._tanggal_mulai([]) == "–"


def test_kartu_mini_tanpa_kata_mulai_ganda():
    isi = pg.mini_kelas({"kelas": [{"id": "klp_x", "nama": "Mini Sintetis", "terisi": 2, "kuota": 5, "sesi": SESI,
                                    "berikut": "2026-11-24T02:00:00", "berjalan": 1, "total_sesi": 8}],
                         "menu": [], "nama_guru": "Guru Sintetis"}, None).decode()
    assert "<dt>Jadwal</dt><dd>Sel &amp; Sab 09.00</dd>" in isi
    assert "<dt>Mulai</dt><dd>21 Nov</dd>" in isi
    assert "Mulai Mulai" not in isi and "<dd>Mulai " not in isi


def test_info_kelompok_menghitung_pertemuan_dan_tanggal_mulai():
    isi = pg._info_kel({"terisi": 2, "kuota": 5, "total_sesi": 3, "berjalan": 1, "topik": "Pecahan", "sesi": SESI})
    assert "<span>Anak</span><b>2 dari 5</b>" in isi
    assert "<span>Pertemuan</span><b>1 dari 3</b>" in isi
    assert "<span>Mulai</span><b>21 Nov</b>" in isi


def test_waktu_honor_ringkas_dan_aman_untuk_teks_lain():
    assert pg._waktu_honor("2026-11-21 09:00 WIB") == "Sab 21 Nov · 09.00"
    assert pg._waktu_honor("kemarin") == "kemarin"


def test_detail_kelompok_tanpa_id_mentah_dan_tabel_lebar_penuh():
    data = {"nama": "Mini Sintetis", "kelompok_id": "klp_rahasia123", "terisi": 2, "kuota": 5, "total_sesi": 3,
            "topik": "Pecahan", "sesi": SESI, "baris": [], "menu": [], "nama_guru": "Guru Sintetis"}
    isi = pg.kelompok_detail(data, None).decode()
    assert "klp_rahasia123" not in isi
    assert "Mini Class · Sel &amp; Sab 09.00 · 2 anak" in isi
    assert "<h3>Target kelompok</h3>" in isi and "Target kelompok:" not in isi
    assert isi.index("Anak di kelompok ini") < isi.index("Laporan sesi kelompok")


def test_kisi_meringkas_jam_kosong_berurutan_sesuai_rentang():
    from datetime import date, datetime
    senin = date(2026, 11, 23)
    sesi = [{"wib": datetime(2026, 11, 24, 9, 0)}, {"wib": datetime(2026, 11, 25, 16, 0)}]
    pg_blok = pg._blok
    try:
        pg._blok = lambda s, data: "<i>sesi</i>"
        isi = pg._kisi({"senin": senin, "sesi": sesi, "hari_ini": senin})
    finally:
        pg._blok = pg_blok
    assert "10.00–16.00 tidak ada jadwal" in isi
    assert ">13.00</div>" not in isi and ">09.00</div>" in isi and ">16.00</div>" in isi
    assert "17.00–21.00 tidak ada jadwal" in isi
