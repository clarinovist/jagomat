"""Kolom Sesi "N/T" dan chip "habis ≤7 hari" di tabel Peserta paket aktif (Penempatan & peserta).

Data sintetis saja: `PesertaAktif` buatan tangan dan SQLite memori dengan tabel `jadwal_pertemuan` minimal.
"""
import re
import sqlite3

import admin_penempatan_http as penhttp
import kelas_admin_pages as kap
import kelas_peserta
import paket_belajar_katalog as katalog

KINI = "2026-12-04T10:00:00"
ORDER_PRIVATE = "kor_private"
ORDER_MINI = "kor_mini"
KELOMPOK = "kel_mini_1"
KEPALA_TABEL = re.compile(r'<th scope="col">([^<]*)</th>')


def _peserta(order_id, berakhir="2026-12-25T16:59:59", kelompok_id=None, guru_id=None, nama_kelompok=None):
    return kelas_peserta.PesertaAktif(order_id, 48, katalog.KODE_PRIVATE, "Private", berakhir, True,
                                      guru_id, nama_kelompok, kelompok_id)


def _kon_jadwal(baris):
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE jadwal_pertemuan (kelompok_id TEXT, order_id TEXT, ke INTEGER, mulai TEXT, dibatalkan INTEGER)")
    kon.executemany("INSERT INTO jadwal_pertemuan VALUES (?,?,?,?,?)", baris)
    return kon


def _pertemuan(kunci_kolom, kunci, daftar_mulai, batal=()):
    """Baris jadwal_pertemuan berurutan ke=1..n; `batal` berisi nomor ke yang dibatalkan."""
    return [(kunci if kunci_kolom == "kelompok_id" else None, kunci if kunci_kolom == "order_id" else None,
             ke, mulai, 1 if ke in batal else 0) for ke, mulai in enumerate(daftar_mulai, start=1)]


PERTEMUAN_PRIVATE = ["2026-11-28T10:00:00", "2026-12-01T10:00:00", KINI,
                     "2026-12-02T10:00:00", "2026-12-09T10:00:00", "2026-12-16T10:00:00",
                     "2026-12-23T10:00:00", "2026-12-30T10:00:00"]


def test_sesi_hitung_pertemuan_yang_sudah_lewat_dari_yang_tidak_batal():
    # Arrange: 8 pertemuan, ke-4 dibatalkan (tidak ikut T); ke-3 tepat pada saat `kini` sudah dihitung lewat.
    kon = _kon_jadwal(_pertemuan("order_id", ORDER_PRIVATE, PERTEMUAN_PRIVATE, batal=(4,)))

    # Act
    hasil = penhttp._sesi_peserta(kon, [_peserta(ORDER_PRIVATE)], KINI)

    # Assert
    assert hasil == {ORDER_PRIVATE: "3/7"}


def test_sesi_kelompok_mini_memakai_pertemuan_kelompok_bukan_pertemuan_order():
    # Arrange: pertemuan kelompok 2 sudah lewat; pertemuan order yang kebetulan ada tidak boleh ikut dihitung.
    kelompok = _pertemuan("kelompok_id", KELOMPOK, ["2026-11-28T10:00:00", "2026-12-01T10:00:00",
                                                    "2026-12-10T10:00:00", "2026-12-11T10:00:00"])
    order = _pertemuan("order_id", ORDER_MINI, ["2026-11-20T10:00:00"])
    kon = _kon_jadwal(kelompok + order)
    peserta = [_peserta(ORDER_MINI, kelompok_id=KELOMPOK, nama_kelompok="Mini Kelas 3 Sore")]

    # Act
    hasil = penhttp._sesi_peserta(kon, peserta, KINI)

    # Assert
    assert hasil == {ORDER_MINI: "2/4"}


def test_sesi_tanpa_pertemuan_tampil_strip():
    kon = _kon_jadwal([])

    hasil = penhttp._sesi_peserta(kon, [_peserta(ORDER_PRIVATE)], KINI)

    assert hasil == {ORDER_PRIVATE: "—"}


def test_galat_baca_menghasilkan_kosong_dan_tabel_tetap_tampil_strip():
    # Arrange: tabel jadwal_pertemuan belum ada (image lama) -> sqlite3.OperationalError di dalam pembaca.
    kon = sqlite3.connect(":memory:")
    peserta = [_peserta(ORDER_PRIVATE)]

    # Act
    hasil = penhttp._sesi_peserta(kon, peserta, KINI)
    isi = kap.blok_peserta(peserta, tempat={}, sesi=hasil)

    # Assert
    assert hasil == {}
    assert '<td data-l="Sesi">—</td>' in isi and "Sampai" in KEPALA_TABEL.findall(isi)


def test_kolom_sesi_di_antara_guru_dan_sampai():
    isi = kap.blok_peserta([_peserta(ORDER_PRIVATE)], tempat={ORDER_PRIVATE: "Guru Contoh Budi"},
                           sesi={ORDER_PRIVATE: "3/7"})

    assert KEPALA_TABEL.findall(isi) == ["Anak", "Paket", "Guru / kelompok", "Sesi", "Sampai"]
    assert '<td data-l="Sesi">3/7</td>' in isi


def test_tanpa_argumen_sesi_kolom_sesi_tetap_dengan_strip():
    isi = kap.blok_peserta([_peserta(ORDER_PRIVATE)])

    assert "Sesi" in KEPALA_TABEL.findall(isi) and '<td data-l="Sesi">—</td>' in isi


def test_nama_anak_jadi_tautan_detail_tanpa_id_dan_belum_ditempatkan_jadi_chip():
    isi = kap.blok_peserta([_peserta(ORDER_PRIVATE)], nama_anak={48: "Anak Contoh"}, tempat={})

    assert '<a class="admin-tautan" href="/admin?section=siswa&amp;id=48">Anak Contoh</a>' in isi
    assert "(#48)" not in isi
    assert '<span class="admin-chip admin-chip-perhatian">Belum ditempatkan</span>' in isi


def test_ringkasan_kepala_menghitung_anak_habis_dan_belum_ditempatkan():
    dekat, jauh = _peserta("kor_dekat"), _peserta("kor_jauh")

    isi = kap.blok_peserta([dekat, jauh], tempat={"kor_jauh": "Guru Contoh Budi"}, habis=frozenset({"kor_dekat"}))

    assert "2 anak · 1 habis ≤ 7 hari · 1 belum ditempatkan" in isi


def test_habis_7_hari_batas_tepat_tujuh_hari_ikut_dan_delapan_tidak():
    peserta = [
        _peserta("kor_tujuh_hari", berakhir="2026-12-11T10:00:00"),
        _peserta("kor_tujuh_hari_1_detik", berakhir="2026-12-11T10:00:01"),
        _peserta("kor_sisa_1_detik", berakhir="2026-12-04T10:00:01"),
        _peserta("kor_sudah_lewat", berakhir="2026-12-04T09:59:59"),
    ]

    habis = penhttp._habis_7_hari(peserta, KINI)

    assert habis == frozenset({"kor_tujuh_hari", "kor_sisa_1_detik"})


def test_chip_habis_hanya_di_sel_paket_yang_berakhir_dalam_7_hari():
    dekat, jauh = _peserta("kor_dekat"), _peserta("kor_jauh")

    isi = kap.blok_peserta([dekat, jauh], sesi={"kor_dekat": "7/8", "kor_jauh": "2/8"},
                           habis=frozenset({"kor_dekat"}))

    assert isi.count("habis ≤7 hari") == 1
    assert '<span class="admin-chip admin-chip-perhatian">habis ≤7 hari</span>' in isi
    assert '<td data-l="Sesi">7/8</td>' in isi and '<td data-l="Sesi">2/8</td>' in isi
