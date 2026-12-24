"""Mode Lomba di /akun?section=siswa: status per anak tanpa tombol ubah.

Data sintetis di tmp_path. Aksi POST `mode_lomba` sudah dihapus (test_lomba_guru_tanpa_akses_nyala).
"""
import base64
import calendar
import http.client
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_assignment_store as AS  # noqa: E402
import contest_gate  # noqa: E402
import database  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402

GURU = ("guru", SANDI_GURU)
# Event bawaan bertanggal 2026-12-12; jam gerbang dibekukan supaya hasilnya tidak bergantung hari tes dijalankan.
SEBELUM_HARI_H = calendar.timegm((2026, 12, 1, 3, 0, 0))
SESUDAH_HARI_H = calendar.timegm((2026, 12, 13, 3, 0, 0))


@pytest.fixture()
def s(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setattr(contest_gate, "_sekarang", lambda: SEBELUM_HARI_H)
    server = ServerUji(tmp_path, monkeypatch)
    with server.buka() as kon:
        server.anak = database.tambah_siswa(kon, "Anak <b>Sintetis</b>", pemilik="guru")
    yield server
    server.berhenti()


def _minta(s, jalur, data=None, kredensial=GURU):
    kepala = {"Authorization": "Basic " + base64.b64encode(":".join(kredensial).encode()).decode()}
    tubuh = None
    if data is not None:
        tubuh = urllib.parse.urlencode(data)
        kepala["Content-Type"] = "application/x-www-form-urlencoded"
        kepala["Origin"] = s.alamat
    k = http.client.HTTPConnection(s.alamat.split("//")[1], timeout=10)
    k.request("POST" if tubuh is not None else "GET", jalur, body=tubuh, headers=kepala)
    r = k.getresponse()
    isi = r.read().decode("utf-8", "replace")
    k.close()
    return r.status, isi


def _set_aktif(s, siswa_id, aktif):
    with s.buka() as kon:
        AS.atur(kon, siswa_id, aktif=aktif, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
                durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=1, oleh="admin-uji")


@pytest.mark.parametrize("aktif,status,tautan", [
    (True, "Mode Lomba: Aktif", "Atur target &amp; riwayat"), (False, "Mode Lomba: Belum aktif", "Riwayat"),
])
def test_kartu_anak_hanya_status_dan_tautan_tanpa_tombol(s, aktif, status, tautan):
    _set_aktif(s, s.anak, aktif)

    kode, isi = _minta(s, "/akun?section=siswa")

    assert kode == 200 and status in isi
    assert f'href="/anak/{s.anak}/lomba">{tautan}</a>' in isi and "Anak &lt;b&gt;Sintetis&lt;/b&gt;" in isi
    assert 'value="mode_lomba"' not in isi and ">Aktifkan</button>" not in isi and ">Matikan</button>" not in isi


def test_kartu_kosong_saat_sakelar_induk_mati(s, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "0")

    kode, isi = _minta(s, "/akun?section=siswa")

    badan = isi.rsplit("</style>", 1)[-1]      # komentar CSS bersama boleh menyebut "Mode Lomba"
    assert kode == 200 and "Mode Lomba" not in badan and 'value="mode_lomba"' not in isi


def test_kartu_sesudah_hari_h_tidak_lagi_aktif_walau_penugasan_menyala(s, monkeypatch):
    _set_aktif(s, s.anak, True)
    monkeypatch.setattr(contest_gate, "_sekarang", lambda: SESUDAH_HARI_H)

    kode, isi = _minta(s, "/akun?section=siswa")

    assert kode == 200 and "Mode Lomba: Belum aktif" in isi and "Mode Lomba: Aktif" not in isi
    assert f'href="/anak/{s.anak}/lomba">Riwayat</a>' in isi
