"""5e (P5, Kritis: soal/kunci): Ulangi soal salah memakai ANGKA BARU dari templat yang sama (keputusan Pemilik 2 Des 2026, KP-1).

Mengganti keputusan 30 Nov 2026 (snapshot soal lama). Yang dikunci di sini: soal berbeda dari asal tetapi templat/topik/level sama,
kunci dan pembahasan milik soal BARU, determinisme per seed, fallback snapshot bila perakitan gagal, jawaban benar
mengeluarkan butir asal dari antrean, kunci/pembahasan tidak terbaca sebelum dijawab, dan penghapusan akun ikut membuang soal baru.
"""
import json

import pytest

import harian_pg
import harian_tingkat
import ulangi_salah
from test_harian_http import DASAR, MURID_SATU, _db, _get, _hapus_html, _kunci_huruf, _mulai, _post, _selesaikan, jam, server  # noqa: F401
from test_ulangi_salah_http import (U, _jawab_u, _kunci_u, _mulai_ulangi, _salah_semua, _sumber, hidup, plus)  # noqa: F401


def _asal(uji, sesi_u, nomor):
    sumber, sumber_nomor = _sumber(uji, sesi_u, nomor)
    return _db(uji, "SELECT topik_id, template_id, level, tanda_tangan, penyajian_json, kunci_indeks, pembahasan "
                    "FROM harian_soal WHERE sesi_id=? AND nomor=?", (sumber, sumber_nomor))[0]


def _baru(uji, sesi_u, nomor):
    baris = _db(uji, "SELECT topik_id, template_id, level, seed, tanda_tangan, penyajian_json, opsi_json, kunci_indeks, "
                     "pembahasan FROM harian_ulangi_baru WHERE sesi_id=? AND nomor=?", (sesi_u, nomor))
    return baris[0] if baris else None


# --- isi soal --------------------------------------------------------------------------------------

def test_soal_ulangi_berangka_baru_dari_templat_yang_sama(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)

    for nomor in range(1, 11):
        asal, baru = _asal(plus, sesi_u, nomor), _baru(plus, sesi_u, nomor)
        assert baru is not None, nomor
        assert baru[:3] == asal[:3]                      # topik, templat, level sama
        assert baru[4] != asal[3]                        # tanda tangan (angka) berbeda
        assert baru[5] != asal[4]                        # penyajian berbeda


def test_semua_soal_dalam_satu_sesi_ulangi_bertanda_tangan_berbeda(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)

    tanda = [_baru(plus, sesi_u, n)[4] for n in range(1, 11)]

    assert len(set(tanda)) == 10


def test_soal_baru_dapat_dibuat_ulang_persis_dari_seed_tersimpan_dan_kunci_milik_soal_baru(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)

    for nomor in range(1, 11):
        topik, templat, level, seed, tanda, penyajian, opsi, kunci, pembahasan = _baru(plus, sesi_u, nomor)
        ulang = harian_pg.buat_soal_pg(topik, templat, level, seed)
        assert (ulang.tanda_tangan, ulang.penyajian_json, list(ulang.opsi), ulang.kunci_indeks, ulang.pembahasan) == \
            (tanda, penyajian, json.loads(opsi), kunci, pembahasan)
        assert 0 <= kunci <= 3 and len(json.loads(opsi)) == 4 and pembahasan.strip()


def test_menjawab_dengan_kunci_soal_baru_benar_dan_butir_asal_keluar_dari_antrean(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    asal = _sumber(plus, sesi_u, 1)

    assert _jawab_u(plus, sesi_u, 1, _kunci_u(plus, sesi_u, 1)).kode == 303

    assert _db(plus, "SELECT benar FROM harian_ulangi_jawaban WHERE nomor=1") == [(1,)]
    with plus.buka() as kon:
        assert asal not in ulangi_salah.menunggu(kon, plus.anak_satu)
        assert len(ulangi_salah.menunggu(kon, plus.anak_satu)) == 9


def test_kunci_lama_tidak_dipakai_menilai_soal_baru(plus):
    """Jawaban = huruf kunci SOAL LAMA yang berbeda dari kunci soal baru harus dinilai salah."""
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    nomor = next(n for n in range(1, 11) if _kunci_huruf(plus, *_sumber(plus, sesi_u, n)) != _kunci_u(plus, sesi_u, n))

    for n in range(1, nomor):
        _jawab_u(plus, sesi_u, n, _kunci_u(plus, sesi_u, n))
    _jawab_u(plus, sesi_u, nomor, _kunci_huruf(plus, *_sumber(plus, sesi_u, nomor)))

    assert _db(plus, "SELECT benar FROM harian_ulangi_jawaban WHERE nomor=?", (nomor,)) == [(0,)]


def test_pembahasan_dan_kunci_baru_hanya_setelah_dijawab(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    pembahasan = _baru(plus, sesi_u, 1)[8]
    url = "%s/sesi/%d?no=1" % (U, sesi_u)

    belum = _get(plus, url).isi
    assert pembahasan[:30] not in belum and "Jawaban benar" not in belum and "Cara mengerjakannya" not in belum

    _jawab_u(plus, sesi_u, 1, _kunci_u(plus, sesi_u, 1))
    sudah = _get(plus, url).isi
    assert "Cara mengerjakannya" in sudah and "Benar!" in sudah


def test_putaran_berikut_memakai_seed_lain_dan_tetap_berbeda_dari_soal_asal(plus):
    """Seed bergantung pada id sesi ulangi. Soal putaran 2 bisa kebetulan sama dengan putaran 1 pada templat berdomain kecil,
    tetapi tidak pernah sama dengan soal ASAL."""
    _salah_semua(plus)
    sesi_1 = _mulai_ulangi(plus)
    seed_1 = [_baru(plus, sesi_1, n)[3] for n in range(1, 11)]
    for n in range(1, 11):          # semua dijawab salah -> butir tetap menunggu
        _jawab_u(plus, sesi_1, n, next(h for h in "ABCD" if h != _kunci_u(plus, sesi_1, n)))

    sesi_2 = _mulai_ulangi(plus)
    seed_2 = [_baru(plus, sesi_2, n)[3] for n in range(1, 11)]

    assert sesi_2 != sesi_1 and all(a != b for a, b in zip(seed_1, seed_2))
    assert all(_baru(plus, sesi_2, n)[4] != _asal(plus, sesi_2, n)[3] for n in range(1, 11))


# --- determinisme dan lintas templat ---------------------------------------------------------------

def test_rakit_angka_baru_deterministik_dan_bergantung_pada_sesi_ulangi():
    refs = harian_tingkat.sumber_layak("t3")[0].refs[0]
    asal = (refs[0], refs[1], refs[2], "tanda-asal")

    a = ulangi_salah._rakit_angka_baru(5, 11, 2, 3, asal, set())
    b = ulangi_salah._rakit_angka_baru(5, 11, 2, 3, asal, set())
    lain = ulangi_salah._rakit_angka_baru(5, 12, 2, 3, asal, set())

    assert a is not None and a[0] == b[0] and a[1] == b[1]
    assert lain is not None and lain[0] != a[0]


def test_rakit_angka_baru_menolak_tanda_tangan_asal_dan_yang_sudah_terpakai_di_sesi():
    refs = harian_tingkat.sumber_layak("t3")[0].refs[0]
    pertama = ulangi_salah._rakit_angka_baru(5, 11, 2, 3, (refs[0], refs[1], refs[2], "x"), set())

    tanpa_asal = ulangi_salah._rakit_angka_baru(5, 11, 2, 3, (refs[0], refs[1], refs[2], pertama[1].tanda_tangan), set())
    tanpa_terpakai = ulangi_salah._rakit_angka_baru(5, 11, 2, 3, (refs[0], refs[1], refs[2], "x"), {pertama[1].tanda_tangan})

    for hasil in (tanpa_asal, tanpa_terpakai):
        assert hasil is not None and hasil[1].tanda_tangan != pertama[1].tanda_tangan


@pytest.mark.parametrize("kode", harian_tingkat.KODE_SAH)
def test_semua_templat_layak_menghasilkan_soal_baru_valid_lintas_seed_dan_level(kode):
    """Tiap (topik, templat, level) layak Latihan Harian: 3 butir sumber berbeda -> soal baru sah, berbeda dari asal, dan stabil."""
    for sumber in harian_tingkat.sumber_layak(kode):
        for topik, templat, level in sumber.refs:
            for sumber_nomor in (1, 2, 3):
                asal = (topik, templat, level, "tanda-asal-tak-mungkin")
                hasil = ulangi_salah._rakit_angka_baru(7, 100 + sumber_nomor, sumber_nomor, sumber_nomor, asal, set())
                assert hasil is not None, (kode, topik, templat, level)
                seed, soal = hasil
                assert (soal.topik_id, soal.template_id, soal.level) == (topik, templat, level)
                assert len(soal.opsi) == 4 and len(set(soal.opsi)) == 4 and 0 <= soal.kunci_indeks <= 3
                assert soal.pembahasan.strip()
                assert harian_pg.buat_soal_pg(topik, templat, level, seed) == soal


# --- fallback --------------------------------------------------------------------------------------

def test_fallback_snapshot_bila_perakitan_gagal_ditandai_dan_tetap_benar(plus, monkeypatch):
    _salah_semua(plus)

    def gagal(*_a, **_k):
        raise harian_pg.SoalTidakLayak(harian_pg.ALASAN_GAGAL_BUAT)

    monkeypatch.setattr(harian_pg, "buat_soal_pg", gagal)
    sesi_u = _mulai_ulangi(plus)

    assert _db(plus, "SELECT COUNT(*) FROM harian_ulangi_baru")[0][0] == 0
    with plus.buka() as kon:
        assert not ulangi_salah.angka_baru(kon, plus.anak_satu, sesi_u, 1)
    assert _kunci_u(plus, sesi_u, 1) == _kunci_huruf(plus, *_sumber(plus, sesi_u, 1))
    assert _jawab_u(plus, sesi_u, 1, _kunci_u(plus, sesi_u, 1)).kode == 303
    assert _db(plus, "SELECT benar FROM harian_ulangi_jawaban WHERE nomor=1") == [(1,)]


def test_angka_baru_ditandai_dan_milik_anak_saja(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    with plus.buka() as kon:
        assert ulangi_salah.angka_baru(kon, plus.anak_satu, sesi_u, 1)
        with pytest.raises(Exception):
            ulangi_salah.angka_baru(kon, plus.anak_dua, sesi_u, 1)


# --- penghapusan akun ------------------------------------------------------------------------------

def test_penghapusan_akun_membuang_soal_baru_anak_itu_saja(plus):
    from http_test_kit import SANDI_MURID  # noqa: F401
    from test_harian_http import MURID_DUA
    _salah_semua(plus)
    _salah_semua(plus, MURID_DUA)
    _mulai_ulangi(plus)
    _mulai_ulangi(plus, MURID_DUA)
    with plus.buka() as kon:
        ulangi_salah.hapus_siswa(kon, [plus.anak_satu])
    assert len(_db(plus, "SELECT * FROM harian_ulangi_baru")) == 10
    assert _db(plus, "SELECT DISTINCT sesi_id FROM harian_ulangi_baru") == \
        _db(plus, "SELECT id FROM harian_ulangi_sesi WHERE siswa_id=?", (plus.anak_dua,))
