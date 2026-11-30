"""Ulangi soal salah Latihan Harian lewat HTTP nyata (Fase E, 30 Nov 2026; data sintetis, ServerUji).

Kasus Kritis: sakelar mati = 404 identik; hanya salah milik anak sendiri; kunci tidak terbaca sebelum dijawab; benar
mengurangi antrean; anak lain 404 identik tanpa efek; non-pelanggan tidak menulis apa pun; penghapusan akun.
"""
import re

import pytest

import akses_harian
import ulangi_http
import ulangi_salah
from test_harian_http import (DASAR, MURID_DUA, MURID_SATU, _db, _get, _hapus_html, _jawab, _kunci_huruf,  # noqa: F401
                              _mulai, _pembahasan, _post, _selesaikan, _tidak_ada, jam, server)

U = DASAR + "/ulangi"
TABEL_U = ("harian_ulangi_sesi", "harian_ulangi_soal", "harian_ulangi_jawaban")


@pytest.fixture
def hidup(server, monkeypatch):
    monkeypatch.setattr(ulangi_http, "aktif", lambda: True)
    return server


@pytest.fixture
def plus(hidup, monkeypatch):
    monkeypatch.setattr(akses_harian, "akses", lambda k, s, kini: akses_harian.Akses(True, "langganan", "2027-12-31"))
    return hidup


def _salah_semua(uji, pengguna=MURID_SATU):
    sesi = _mulai(uji, "t3", pengguna)
    _selesaikan(uji, sesi, pengguna, benar=False)
    return sesi


def _ada_tabel_u(uji):
    return bool(_db(uji, "SELECT 1 FROM sqlite_master WHERE name='harian_ulangi_sesi'"))


def _isi_u(uji):
    return {t: _db(uji, "SELECT * FROM %s ORDER BY 1, 2" % t) for t in TABEL_U} if _ada_tabel_u(uji) else {}


def _mulai_ulangi(uji, pengguna=MURID_SATU):
    hasil = _post(uji, U + "/mulai", {"mulai": "1"}, pengguna)
    cocok = re.fullmatch(r"/murid/latihan-harian/ulangi/sesi/(\d+)\?no=1", hasil.lokasi or "")
    assert hasil.kode == 303 and cocok, (hasil.kode, hasil.lokasi)
    return int(cocok.group(1))


def _sumber(uji, sesi_u, nomor):
    return _db(uji, "SELECT sumber_sesi, sumber_nomor FROM harian_ulangi_soal WHERE sesi_id=? AND nomor=?",
               (sesi_u, nomor))[0]


@pytest.mark.parametrize("jalur", [U, U + "/sesi/1?no=1", U + "/sesi/1/ringkasan"])
def test_sakelar_mati_get_identik_dengan_jalur_tak_dikenal(server, jalur):
    assert _get(server, jalur).sidik() == _tidak_ada(server).sidik()


def test_sakelar_mati_post_identik_dan_tanpa_tabel(server):
    _salah_semua(server)
    for jalur, data in ((U + "/mulai", {"mulai": "1"}), (U + "/sesi/1/jawab", {"no": "1", "pilihan": "A"})):
        assert _post(server, jalur, data).sidik() == _post(server, "/murid/tidak-ada", data).sidik()
    assert not _ada_tabel_u(server)


def test_anak_gratis_melihat_jumlah_dan_ajakan_tetapi_tidak_bisa_mulai(hidup):
    _salah_semua(hidup)
    teks = _hapus_html(_get(hidup, U).isi)
    assert "10 soal menunggu" in teks and "berlangganan" in teks
    hasil = _post(hidup, U + "/mulai", {"mulai": "1"})
    assert hasil.kode == 303 and hasil.lokasi == U
    assert not _ada_tabel_u(hidup)
    assert "Untuk Jagoan Plus" in _hapus_html(_get(hidup, "/murid").isi)


def test_hanya_salah_milik_anak_sendiri(plus):
    _salah_semua(plus)
    assert "Belum ada soal yang perlu diulang" in _hapus_html(_get(plus, U, MURID_DUA).isi)
    sesi_u = _mulai_ulangi(plus)
    sumber = {s for s, _n in (_sumber(plus, sesi_u, n) for n in range(1, 11))}
    pemilik = {r[0] for r in _db(plus, "SELECT siswa_id FROM harian_sesi WHERE id IN (%s)" % ",".join(map(str, sumber)))}
    assert pemilik == {plus.anak_satu}
    assert _db(plus, "SELECT siswa_id FROM harian_ulangi_sesi") == [(plus.anak_satu,)]


def test_kunci_tidak_terbaca_sebelum_dijawab_dan_benar_mengurangi_antrean(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    asal, nomor_asal = _sumber(plus, sesi_u, 1)
    belum = _get(plus, "%s/sesi/%d?no=1" % (U, sesi_u)).isi
    assert _pembahasan(plus, asal, nomor_asal)[:30] not in belum and "Cara mengerjakannya" not in belum
    assert "Jawaban benar" not in belum and "Periksa jawabanku" in belum
    assert _get(plus, "%s/sesi/%d?no=2" % (U, sesi_u)).kode == 404             # belum gilirannya
    assert _jawab_u(plus, sesi_u, 1, _kunci_huruf(plus, asal, nomor_asal)).kode == 303
    sesudah = _get(plus, "%s/sesi/%d?no=1" % (U, sesi_u)).isi
    assert "Cara mengerjakannya" in sesudah and "Betul!" in sesudah
    salah = next(h for h in "ABCD" if h != _kunci_huruf(plus, *_sumber(plus, sesi_u, 2)))
    _jawab_u(plus, sesi_u, 2, salah)
    assert "9 soal menunggu" in _hapus_html(_get(plus, U).isi)               # yang salah lagi tetap menunggu
    jawab_kedua = _jawab_u(plus, sesi_u, 1, salah)
    assert jawab_kedua.kode == 303 and _db(plus, "SELECT benar FROM harian_ulangi_jawaban WHERE nomor=1") == [(1,)]


def _jawab_u(uji, sesi_u, nomor, huruf, pengguna=MURID_SATU):
    return _post(uji, "%s/sesi/%d/jawab" % (U, sesi_u), {"no": str(nomor), "pilihan": huruf}, pengguna)


def test_anak_lain_404_identik_tanpa_efek(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    _jawab_u(plus, sesi_u, 1, "A")
    sebelum = _isi_u(plus)
    biasa = _tidak_ada(plus, MURID_DUA)
    asing = [_get(plus, "%s/sesi/%d?no=1" % (U, sesi_u), MURID_DUA), _get(plus, "%s/sesi/%d" % (U, sesi_u), MURID_DUA),
             _get(plus, "%s/sesi/%d/ringkasan" % (U, sesi_u), MURID_DUA), _jawab_u(plus, sesi_u, 2, "A", MURID_DUA),
             _get(plus, U + "/sesi/99999?no=1"), _get(plus, U + "/sesi/abc")]
    for hasil in asing:
        assert hasil.kode == 404 and hasil.isi == biasa.isi
    assert _isi_u(plus) == sebelum


def test_putaran_selesai_ringkasan_dan_sisa(plus):
    _salah_semua(plus)
    sesi_u = _mulai_ulangi(plus)
    for n in range(1, 11):
        _jawab_u(plus, sesi_u, n, _kunci_huruf(plus, *_sumber(plus, sesi_u, n)))
    teks = _hapus_html(_get(plus, "%s/sesi/%d/ringkasan" % (U, sesi_u)).isi)
    assert "Semua soal salah sudah kamu taklukkan" in teks
    assert "Belum ada soal yang perlu diulang" in _hapus_html(_get(plus, U).isi)
    assert ulangi_salah.MAKS_SOAL == 10


def test_penghapusan_akun_membuang_data_ulangi_anak_itu_saja(plus):
    _salah_semua(plus)
    _salah_semua(plus, MURID_DUA)
    _mulai_ulangi(plus)
    _mulai_ulangi(plus, MURID_DUA)
    with plus.buka() as kon:
        ulangi_salah.hapus_siswa(kon, [plus.anak_satu])
    assert _db(plus, "SELECT siswa_id FROM harian_ulangi_sesi") == [(plus.anak_dua,)]
    assert len(_db(plus, "SELECT * FROM harian_ulangi_soal")) == 10
