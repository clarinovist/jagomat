"""Pemetaan, kiriman, putusan, dan bank draf contoh soal Lomba (P7g-3b): DB tmp, data sintetis."""
import hashlib
import sqlite3

import pytest

import contest_bank as BANK
import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta
import lomba_contoh_status as status

KINI = 1_800_000_000
BERKAS_A = "a" * 32
BERKAS_B = "b" * 32


@pytest.fixture()
def db_uji(tmp_path, monkeypatch):
    lokasi = tmp_path / "lomba-contoh.db"
    monkeypatch.setenv(B.ENV_DB, str(lokasi))
    return lokasi


def _berkas(berkas_id, bank="lomba_level_1"):
    return {
        "id": berkas_id, "nama_tampil": "OMK 2025.pdf", "mime": "application/pdf", "ukuran": 1234,
        "sha256": hashlib.sha256(berkas_id.encode()).hexdigest(), "sumber": "OSN 2025", "kelas_sasaran": "3-4",
        "bank_tujuan": bank, "format_beda": 0, "format_lomba": None, "diunggah": "2026-12-03T01:00:00+00:00", "oleh": "admin",
    }


def _usul(nomor, status_baris="baru", jenis=None, ringkas="Soal cerita pecahan", topik="bilangan"):
    return {"nomor": nomor, "ringkas": ringkas, "topik": topik, "status": status_baris, "jenis_id": jenis}


def _jenis():
    return peta.katalog_jenis()[0][0]


def _siapkan(berkas_id=BERKAS_A):
    dasar.simpan_banyak([_berkas(berkas_id)])
    return berkas_id


def _hitung(tabel):
    kon = sqlite3.connect(dasar.berkas_db())
    try:
        return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]
    finally:
        kon.close()


def test_simpan_pemetaan_hanya_menulis_baris_yang_berubah(db_uji):
    # Arrange
    berkas = _siapkan()
    awal = [_usul(1), _usul(2, "ada", _jenis())]

    # Act
    ditulis_awal = peta.simpan_pemetaan(berkas, awal, "admin", KINI)
    ditulis_ulang = peta.simpan_pemetaan(berkas, awal, "admin", KINI)
    ditulis_ubah = peta.simpan_pemetaan(berkas, [_usul(1, ringkas="Soal lain")], "admin", KINI)

    # Assert
    assert (ditulis_awal, ditulis_ulang, ditulis_ubah) == (2, 0, 1)
    assert _hitung("pemetaan") == 3
    assert peta.peta_berkas(berkas)["berlaku"][0]["ringkas"] == "Soal lain"


def test_simpan_pemetaan_ditolak_tanpa_tulis_bila_berkas_sudah_dihapus(db_uji):
    # Arrange
    berkas = _siapkan()
    dasar.tandai_hapus(berkas, "admin", "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.BerkasTidakAda):
        peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    assert _hitung("pemetaan") == 0


@pytest.mark.parametrize("usul", [
    _usul(0),
    _usul(201),
    _usul(1, "baru", ringkas="   "),
    _usul(1, "baru", ringkas="baris\nkedua"),
    _usul(1, "baru", ringkas="x" * (B.MAKS_RINGKAS_PETA + 1)),
    _usul(1, "ada", jenis=None),
    _usul(1, "ada", jenis="bukan_jenis_katalog"),
    _usul(1, "baru", jenis=None, topik="topik_asing"),
    _usul(1, "baru", jenis="ada_jenis"),
    _usul(1, "asing"),
])
def test_simpan_pemetaan_menolak_isian_tidak_sah_tanpa_baris(db_uji, usul):
    # Arrange
    berkas = _siapkan()

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_pemetaan(berkas, [usul], "admin", KINI)
    assert _hitung("pemetaan") == 0


def test_jenis_di_luar_katalog_ditolak_dan_jenis_katalog_diterima(db_uji):
    # Arrange
    berkas = _siapkan()

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_pemetaan(berkas, [_usul(1, "ada", "bukan_jenis")], "admin", KINI)
    assert peta.simpan_pemetaan(berkas, [_usul(1, "ada", _jenis())], "admin", KINI) == 1


def test_nomor_ganda_dalam_satu_simpanan_ditolak(db_uji):
    # Arrange
    berkas = _siapkan()

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_pemetaan(berkas, [_usul(1), _usul(1, ringkas="lain")], "admin", KINI)
    assert _hitung("pemetaan") == 0


def test_simpan_pemetaan_kosong_ditolak(db_uji):
    # Arrange
    berkas = _siapkan()

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_pemetaan(berkas, [], "admin", KINI)


def test_kirim_tanpa_baris_baru_atau_varian_ditolak_tanpa_tulis(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1, "ada", _jenis())], "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.kirim(berkas, "admin", KINI)
    assert _hitung("kiriman") == 0


def test_kirim_mencatat_pemetaan_maks_dan_menunggu_pemilik(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1), _usul(2, "ada", _jenis())], "admin", KINI)

    # Act
    peta.kirim(berkas, "admin", KINI)

    # Assert
    kiriman = peta.peta_berkas(berkas)
    assert kiriman["maks"] == 2
    assert status.status_berkas(kiriman) == status.STATUS_MENUNGGU


def test_putusan_untuk_baris_belum_terkirim_ditolak_tanpa_tulis(db_uji):
    # Arrange: baru belum pernah dikirim
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    assert _hitung("putusan") == 0


def test_putusan_setelah_baris_diubah_sesudah_kiriman_ditolak(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    peta.kirim(berkas, "admin", KINI)
    peta.simpan_pemetaan(berkas, [_usul(1, ringkas="Versi baru")], "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    assert _hitung("putusan") == 0


def test_putusan_untuk_baris_ada_atau_nomor_tak_berlaku_ditolak(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1, "ada", _jenis())], "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {9: "buat"}, "admin", KINI)
    assert _hitung("putusan") == 0


def test_putusan_kosong_atau_nilai_asing_ditolak(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    peta.kirim(berkas, "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {1: ""}, "admin", KINI)
    with pytest.raises(peta.PetaTolak):
        peta.simpan_putusan(berkas, {1: "mungkin"}, "admin", KINI)
    assert _hitung("putusan") == 0


def test_putusan_sama_dengan_berlaku_tidak_ditulis_dan_berubah_ditulis(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    peta.kirim(berkas, "admin", KINI)
    peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)

    # Act
    ulang = peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    ubah = peta.simpan_putusan(berkas, {1: "tidak"}, "admin", KINI)

    # Assert
    assert (ulang, ubah) == (0, 1)
    assert peta.muatan(berkas)[berkas]["putusan"] == {peta.peta_berkas(berkas)["berlaku"][0]["id"]: "tidak"}


def test_append_only_menolak_update_dan_hapus_di_empat_tabel(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    peta.kirim(berkas, "admin", KINI)
    peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    dasar.simpan_banyak([], draf_baru=peta.draf_dict(peta.id_draf_baru(), "Draf uji", "admin", KINI))
    kon = sqlite3.connect(dasar.berkas_db())
    perintah = [
        "UPDATE pemetaan SET ringkas = 'x'", "DELETE FROM pemetaan",
        "UPDATE kiriman SET oleh = 'x'", "DELETE FROM kiriman",
        "UPDATE putusan SET oleh = 'x'", "DELETE FROM putusan",
        "UPDATE bank_draf SET nama = 'x'", "DELETE FROM bank_draf",
    ]

    # Act / Assert
    try:
        for sql in perintah:
            with pytest.raises(sqlite3.DatabaseError):
                kon.execute(sql)
    finally:
        kon.close()


def test_check_db_menolak_jenis_tidak_sesuai_status(db_uji):
    # Arrange
    berkas = _siapkan()
    kon = sqlite3.connect(dasar.berkas_db())
    kon.execute("PRAGMA foreign_keys = ON")

    # Act / Assert
    try:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO pemetaan(berkas_id, nomor, ringkas, topik, status, jenis_id, dibuat, oleh) "
                        "VALUES (?, 1, 'x', NULL, 'baru', 'ada_jenis', 'i', 'admin')", (berkas,))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO pemetaan(berkas_id, nomor, ringkas, topik, status, jenis_id, dibuat, oleh) "
                        "VALUES (?, 1, 'x', NULL, 'ada', NULL, 'i', 'admin')", (berkas,))
    finally:
        kon.close()


def test_bank_draf_nama_ganda_tanpa_huruf_besar_kecil_ditolak_tanpa_tulis(db_uji):
    # Arrange
    dasar.simpan_banyak([_berkas(BERKAS_A)], draf_baru=peta.draf_dict(peta.id_draf_baru(), "Olimpiade Kota", "admin", KINI))

    # Act / Assert
    with pytest.raises(dasar.NamaDrafDipakai):
        dasar.simpan_banyak([_berkas(BERKAS_B)], draf_baru=peta.draf_dict(peta.id_draf_baru(), " OLIMPIADE KOTA ", "admin", KINI))
    assert _hitung("contoh_berkas") == 1
    assert _hitung("bank_draf") == 1


def test_nama_draf_menolak_nama_bank_kode_dan_kosong():
    # Arrange
    nama_kode = next(iter(BANK.BANK_LOMBA.values()))

    # Act / Assert
    with pytest.raises(peta.PetaTolak):
        peta.bersihkan_nama_draf(nama_kode.lower())
    with pytest.raises(peta.PetaTolak):
        peta.bersihkan_nama_draf("   ")
    assert peta.bersihkan_nama_draf("  Olimpiade Kota 2027 ") == "Olimpiade Kota 2027"


def test_topik_peta_sama_dengan_kunci_label_topik_bank():
    # Arrange / Act
    kunci = set(BANK.LABEL_TOPIK_BANK)

    # Assert
    assert set(B.TOPIK_PETA) == kunci


def test_ringkasan_bank_dari_muatan_hanya_berkas_aktif(db_uji):
    # Arrange
    dua = _siapkan(BERKAS_A)
    dasar.simpan_banyak([_berkas(BERKAS_B)])
    peta.simpan_pemetaan(dua, [_usul(1, "ada", _jenis())], "admin", KINI)
    peta.simpan_pemetaan(BERKAS_B, [_usul(1)], "admin", KINI)
    dasar.tandai_hapus(BERKAS_B, "admin", "admin", KINI)

    # Act
    muatan = peta.muatan()

    # Assert
    assert set(muatan) == {BERKAS_A, BERKAS_B}
    assert status.ringkas_bank([muatan[BERKAS_A]]) == {"unggahan": 1, "tercakup": 1, "total": 1, "menunggu": 0, "disetujui": 0}


SQL_SIMPAN_V2 = (  # bentuk INSERT rilis main 7043b215: belum ada kolom format_lomba
    "INSERT INTO contoh_berkas(id, nama_tampil, mime, ukuran, sha256, sumber, kelas_sasaran, bank_tujuan, "
    "format_beda, diunggah, oleh) VALUES (:id, :nama_tampil, :mime, :ukuran, :sha256, :sumber, :kelas_sasaran, "
    ":bank_tujuan, :format_beda, :diunggah, :oleh)"
)


def _db_bentuk_v2(lokasi):
    """DB berbentuk rilis main 7043b215 (P7g-3a): hanya contoh_berkas/contoh_hapus, user_version 2, satu berkas aktif."""
    kon = sqlite3.connect(lokasi)
    try:
        for pernyataan in dasar._SKEMA_CONTOH:
            kon.execute(pernyataan)
        baris = _berkas(BERKAS_A)
        kon.execute(SQL_SIMPAN_V2, baris)
        kon.execute("PRAGMA user_version = 2")
        kon.commit()
    finally:
        kon.close()


def test_db_v2_dari_main_tetap_terbaca_dan_dinaikkan_aditif_saat_tulis(db_uji):
    # Arrange
    _db_bentuk_v2(db_uji)

    # Act
    sebelum = ([b["id"] for b in dasar.daftar()], peta.muatan(), dasar.daftar_draf(), dasar.ambil_draf("draf_" + "0" * 12))
    ditulis = peta.simpan_pemetaan(BERKAS_A, [_usul(1)], "admin", KINI)

    # Assert
    assert sebelum == ([BERKAS_A], {}, [], None)
    assert ditulis == 1
    assert [b["nomor"] for b in peta.peta_berkas(BERKAS_A)["berlaku"]] == [1]
    kon = sqlite3.connect(db_uji)
    try:
        assert kon.execute("PRAGMA user_version").fetchone()[0] == B.VERSI_SKEMA == 3
    finally:
        kon.close()


def test_kirim_dan_putusan_ditolak_tanpa_tulis_bila_berkas_sudah_dihapus(db_uji):
    # Arrange
    berkas = _siapkan()
    peta.simpan_pemetaan(berkas, [_usul(1)], "admin", KINI)
    dasar.tandai_hapus(berkas, "admin", "admin", KINI)

    # Act / Assert
    with pytest.raises(peta.BerkasTidakAda):
        peta.kirim(berkas, "admin", KINI)
    with pytest.raises(peta.BerkasTidakAda):
        peta.simpan_putusan(berkas, {1: "buat"}, "admin", KINI)
    assert _hitung("kiriman") == 0 and _hitung("putusan") == 0
