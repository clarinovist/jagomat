"""Kartu Lomba di jalur tautan WA orang tua (`/ortu/<token>`, tahap G T4b): tanpa login, di balik PIN tirai,
baca murni (tanpa pernyataan tulis), tanpa form atau tautan, tanpa "Tidak ikut", dan tanpa data anak lain.

Data sintetis di tmp_path: akun murid sungguhan dari fixture `dunia` (test_orang_tua_http), sakelar OSN_LOMBA lewat env dan
waktu Lomba dipalsukan lewat fixture `ortu`. Tautan dibentuk dengan penangan dan helper dari test_tautan_ortu_pin_http.
"""
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_pages  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_store as K  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
import pengaturan_les  # noqa: E402
import pin_orang_tua_store as pin_store  # noqa: E402
import tautan_ortu_dasar as dasar  # noqa: E402
import tautan_ortu_token as tok  # noqa: E402
from test_orang_tua_http import NAMA_B, dunia  # noqa: E402,F401
from test_orang_tua_kartu_lomba import (  # noqa: E402,F401
    ID_KARTU, SEKARANG, _bagian_kartu, _jawaban, _tugaskan_dan_isi, ortu,
)
from test_orang_tua_hasil_lomba import ID_HASIL, _bagian_hasil, _catat  # noqa: E402
from test_tautan_ortu_pin_http import (  # noqa: E402,F401
    KINI, KUNCI_HEX, OLEH, PIN_BENAR, _cookie_tirai, _get, _reset_semua, jejak_sql,
)

CATATAN_A = "Catatan khusus anak A"
CATATAN_B = "Catatan khusus anak B"
CATATAN_TIDAK_IKUT = "Catatan tidak ikut"
POLA_TERLARANG = ("<form", "<button", "<input", "<select", "<textarea", "<a ", "href=", "method=", "/murid", "/guru",
                  "/anak/")
AWALAN_TULIS = ("INSERT", "UPDATE", "DELETE", "REPLACE", "CREATE", "ALTER", "DROP", "BEGIN IMMEDIATE")
PIN_TANGGAL = 1_800_000_000


@pytest.fixture
def tautan(ortu, tmp_path, monkeypatch):
    """Token tautan untuk anak A (ada penugasan Lomba) dan anak B; kunci dan basis data tautan sementara."""
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    _reset_semua()
    token = types.SimpleNamespace(a=dasar.pastikan_tautan(ortu.a, OLEH, kini=KINI),
                                  b=dasar.pastikan_tautan(ortu.b, OLEH, kini=KINI))
    yield token
    _reset_semua()


def _tautan_get(token, cookie=None):
    penangan = _get(token, cookie=cookie)
    assert penangan.kode == 200, penangan.kode
    return penangan.teks()


def _pasang_pin_tautan(ortu, siswa_id):
    with ortu.server.buka() as kon:
        pin_store.simpan(kon, siswa_id, PIN_BENAR, PIN_TANGGAL)


def _sesi_lewat_batas_belum_ditutup(kon, siswa_id):
    """Sesi Latihan yang batasnya sudah lewat, semua soalnya terjawab, dan statusnya masih 'berjalan' di DB."""
    sesi = K.mulai_atau_lanjut(kon, siswa_id, SEKARANG - 10800, seed=1234, mode=PK.MODE_LATIHAN)
    soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                       (sesi.id,)).fetchall()
    for baris in soal:
        K.simpan_jawaban(kon, siswa_id, sesi.id, baris["nomor"], _jawaban(baris, True), SEKARANG - 10700)
    return sesi.id


def _status_sesi(kon, sesi_id):
    return kon.execute("SELECT status FROM lomba_sesi WHERE id = ?", (sesi_id,)).fetchone()["status"]


def test_kartu_persiapan_dan_hasil_tampil_di_tautan_tanpa_pin(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)

    teks = _tautan_get(tautan.a)

    assert ID_KARTU in teks and ID_HASIL in teks
    assert "24 hari lagi" in teks and "3/6 latihan minggu ini" in teks
    # Tautan WA bisa diteruskan: catatan Guru tidak ikut tampil.
    assert CATATAN_A not in teks


def test_kartu_dan_hasil_tidak_dibentuk_saat_pin_belum_dibuka(ortu, tautan, monkeypatch):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)
    _pasang_pin_tautan(ortu, ortu.a)
    panggilan = []
    monkeypatch.setattr(kartu_lomba, "kartu", lambda *a, **kw: panggilan.append("kartu") or "")
    monkeypatch.setattr(kartu_lomba, "kartu_hasil", lambda *a, **kw: panggilan.append("hasil") or "")

    teks = _tautan_get(tautan.a)

    assert f'action="/ortu/{tautan.a}"' in teks
    assert ID_KARTU not in teks and ID_HASIL not in teks and CATATAN_A not in teks
    assert panggilan == []


def test_kartu_dan_hasil_tampil_setelah_pin_benar_lewat_cookie_tirai(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)
    _pasang_pin_tautan(ortu, ortu.a)
    cookie = _cookie_tirai(tautan.a, ortu.a)

    teks = _tautan_get(tautan.a, cookie=cookie)

    assert ID_KARTU in teks and ID_HASIL in teks and CATATAN_A not in teks


def test_kartu_dan_hasil_tidak_tampil_saat_sakelar_lomba_mati(ortu, tautan, monkeypatch):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)
    monkeypatch.setenv("OSN_LOMBA", "0")

    teks = _tautan_get(tautan.a)

    assert ID_KARTU not in teks and ID_HASIL not in teks and CATATAN_A not in teks


def test_tidak_ikut_tidak_tampil_di_tautan(ortu, tautan):
    _catat(ortu, ortu.a, hasil="tidak_ikut", catatan=CATATAN_TIDAK_IKUT)

    teks = _tautan_get(tautan.a)

    assert ID_HASIL not in teks and CATATAN_TIDAK_IKUT not in teks


def test_bagian_lomba_di_tautan_tanpa_form_tombol_atau_tautan_tulis(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)

    teks = _tautan_get(tautan.a)

    for bagian in (_bagian_kartu(teks), _bagian_hasil(teks)):
        assert [pola for pola in POLA_TERLARANG if pola in bagian] == []


def test_anak_lain_tidak_bocor_di_tautan(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _catat(ortu, ortu.a, catatan=CATATAN_A)
    _catat(ortu, ortu.b, catatan=CATATAN_B)

    teks_a = _tautan_get(tautan.a)
    teks_b = _tautan_get(tautan.b)

    assert ID_HASIL in teks_a and ID_HASIL in teks_b
    assert CATATAN_B not in teks_a and NAMA_B not in teks_a and CATATAN_A not in teks_b
    assert ID_KARTU in teks_a and ID_KARTU not in teks_b


def test_jalur_tautan_tidak_menulis_dan_kartu_sama_dengan_pembacaan_tulis(ortu, tautan, jejak_sql):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        sesi_id = _sesi_lewat_batas_belum_ditutup(kon, ortu.a)
    db_sebelum = ortu.server.db.read_bytes()
    jejak_sql.clear()

    teks_tautan = _tautan_get(tautan.a)

    tulis = [pernyataan for pernyataan in jejak_sql if pernyataan.lstrip().upper().startswith(AWALAN_TULIS)]
    assert jejak_sql and tulis == []
    assert ortu.server.db.read_bytes() == db_sebelum
    with ortu.server.buka() as kon:
        assert _status_sesi(kon, sesi_id) == "berjalan"
        # Pembacaan biasa (akun murid) menutup sesi yang batasnya lewat; hasilnya harus sama dengan kartu tautan.
        # Dipanggil langsung, bukan lewat HTTP: respons keluar sebelum transaksi server di-commit.
        kartu_tulis = kartu_lomba.kartu(kon, ortu.a, SEKARANG)
        assert _status_sesi(kon, sesi_id) == "waktu_habis"
    assert kartu_tulis and kartu_tulis in teks_tautan


def test_tautan_tidak_memuat_tombol_latihan_fokus_walau_fokus_tersedia(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        pengaturan_les.simpan(kon, {"lomba_fokus_aktif": "1"}, "uji", "2026-12-07 10:00:00")

    teks = _tautan_get(tautan.a)

    assert "Sering salah" in _bagian_kartu(teks)
    assert f'href="{contest_pages.ALAMAT_FOKUS}"' not in teks
    assert kartu_lomba.COPY_MULAI_FOKUS not in _bagian_kartu(teks)
