"""Status pemetaan contoh soal Lomba (P7g-3b): fungsi murni, tanpa DB."""
import lomba_contoh_status as S


def _baris(id_baris, nomor, status, jenis=None):
    return {"id": id_baris, "nomor": nomor, "ringkas": "soal", "topik": "bilangan", "status": status,
            "jenis_id": jenis}


def _peta(berlaku=(), maks=None, putusan=None):
    return {"berlaku": tuple(berlaku), "maks": maks, "putusan": dict(putusan or {})}


def test_berkas_tanpa_pemetaan_berstatus_belum_dipetakan():
    # Arrange
    peta = _peta()

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_BELUM


def test_berkas_hanya_ada_dan_luar_berstatus_tanpa_jenis_baru():
    # Arrange
    peta = _peta([_baris(1, 1, "ada", "lomba_a"), _baris(2, 2, "luar")])

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_TANPA_BARU


def test_baru_belum_dikirim_berstatus_perlu_dikirim():
    # Arrange
    peta = _peta([_baris(1, 1, "baru"), _baris(2, 2, "ada", "lomba_a")], maks=None)

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_PERLU_KIRIM


def test_baru_terkirim_tanpa_putusan_berstatus_menunggu_pemilik():
    # Arrange
    peta = _peta([_baris(1, 1, "baru"), _baris(2, 2, "varian", "lomba_a")], maks=2)

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_MENUNGGU


def test_semua_baru_dan_varian_terkirim_berputusan_berstatus_sudah_diputus():
    # Arrange
    peta = _peta([_baris(1, 1, "baru"), _baris(2, 2, "varian", "lomba_a")], maks=2, putusan={1: "buat", 2: "tidak"})

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_DIPUTUS


def test_pemetaan_diubah_setelah_kiriman_perlu_dikirim_lagi_dan_putusan_lama_tidak_berlaku():
    # Arrange: baris 3 adalah versi baru nomor 1 (id > maks); putusan lama menunjuk id 1 yang sudah tidak berlaku
    peta = _peta([_baris(3, 1, "baru")], maks=2, putusan={1: "buat"})

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_PERLU_KIRIM


def test_putusan_baris_lama_tidak_dihitung_untuk_baris_berlaku_baru():
    # Arrange: baris berlaku id 4 terkirim tetapi putusannya menunjuk id 2 (bukan berlaku)
    peta = _peta([_baris(4, 1, "varian", "lomba_a")], maks=4, putusan={2: "buat"})

    # Act
    hasil = S.status_berkas(peta)

    # Assert
    assert hasil == S.STATUS_MENUNGGU


def test_hitung_status_menghitung_empat_status_berlaku():
    # Arrange
    peta = _peta([_baris(1, 1, "ada", "a"), _baris(2, 2, "ada", "a"), _baris(3, 3, "varian", "b"),
                  _baris(4, 4, "baru"), _baris(5, 5, "luar")])

    # Act
    hasil = S.hitung_status(peta)

    # Assert
    assert hasil == {"ada": 2, "varian": 1, "baru": 1, "luar": 1}


def test_ringkas_bank_menghitung_tercakup_menunggu_dan_disetujui():
    # Arrange
    berkas_a = _peta([_baris(1, 1, "ada", "a"), _baris(2, 2, "baru"), _baris(3, 3, "varian", "b")],
                     maks=3, putusan={2: "buat"})
    berkas_b = _peta([_baris(4, 1, "ada", "a")], maks=None)

    # Act
    hasil = S.ringkas_bank([berkas_a, berkas_b])

    # Assert
    assert hasil == {"unggahan": 2, "tercakup": 2, "total": 4, "menunggu": 1, "disetujui": 1}
