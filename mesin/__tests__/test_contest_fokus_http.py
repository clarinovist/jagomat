"""Latihan Fokus lewat HTTP sungguhan (ServerUji): gerbang sakelar, jenis cukup, tanpa tulis saat tertutup, alur sesi.

Waktu literal (T0 = 1_800_000_000). Data sepenuhnya sintetis di tmp_path.
"""
import datetime
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import contest_assignment_store  # noqa: E402
import contest_core as C  # noqa: E402
import contest_event as CE  # noqa: E402
import contest_fokus as CF  # noqa: E402
import contest_http  # noqa: E402
import contest_results as R  # noqa: E402
import contest_store as T  # noqa: E402
import database  # noqa: E402
import pengaturan_les  # noqa: E402
from http_test_kit import SANDI_MURID, ServerUji, _basic  # noqa: E402

T0 = 1_800_000_000
MURID = ("feby", SANDI_MURID)
PG = C.JENIS_PG


class _Jam:
    def __init__(self, awal):
        self.t = awal

    def __call__(self):
        return self.t


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Hasil:
    def __init__(self, kode, isi, header):
        self.kode, self.isi = kode, isi
        self.header = {k.lower(): v for k, v in header.items()}

    @property
    def lokasi(self):
        return self.header.get("location")

    @property
    def teks(self):
        return self.isi.decode("utf-8", "replace")


def _minta(uji, jalur, *, auth_=MURID, data=None):
    isi = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(uji.alamat + jalur, data=isi, method="POST" if isi is not None else "GET")
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if auth_:
        req.add_header("Authorization", _basic(*auth_))
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return Hasil(r.status, r.read(), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Hasil(e.code, e.read(), dict(e.headers))


@pytest.fixture
def jam(monkeypatch):
    jam_uji = _Jam(T0)
    monkeypatch.setattr(contest_http, "_sekarang", jam_uji)
    return jam_uji


@pytest.fixture
def server(tmp_path, monkeypatch, jam):
    monkeypatch.setenv("OSN_LOMBA", "1")
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        with uji.buka() as kon:
            uji.anak = database.tambah_siswa(kon, "feby", pemilik="guru")
            contest_assignment_store.atur(kon, uji.anak, aktif=True, target_harian=None,
                                          tampil_hitung_mundur=None, durasi_latihan_detik=None,
                                          durasi_simulasi_detik=None,
                                          tanggal_lomba=datetime.date(2026, 12, 12), nama_lomba=None,
                                          sekarang=T0, oleh="guru-uji")
        yield uji
    finally:
        uji.berhenti()


def _nyalakan_fokus(uji):
    with uji.buka() as kon:
        pengaturan_les.simpan(kon, {"lomba_fokus_aktif": "1"}, "uji", "2026-12-07 10:00:00")


def _salah_semua(kon, anak, urut):
    """Satu sesi sah (lebih dari 5 menit) dengan semua soal salah; ada 10 jenis berbeda per sesi."""
    mulai = T0 - 50_000 + urut * 1000
    sesi = T.mulai_atau_lanjut(kon, anak, mulai, seed=100 + urut, paket_id=CE.id_bawaan(kon))
    for baris in kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                             (sesi.id,)).fetchall():
        if baris["jenis"] == "isian":
            jawaban = str(int(baris["kunci"]) + 1)
        else:
            benar = C.HURUF[json.loads(baris["pilihan_json"]).index(baris["kunci"])]
            jawaban = next(h for h in C.HURUF if h != benar)
        T.simpan_jawaban(kon, anak, sesi.id, baris["nomor"], jawaban, mulai + 300)
    T.kumpulkan(kon, anak, sesi.id, mulai + 300)
    return sesi.id


def _riwayat_salah(uji, banyak=1):
    with uji.buka() as kon:
        for urut in range(banyak):
            _salah_semua(kon, uji.anak, urut)


def _tabel_ada(uji, nama):
    with uji.buka() as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


def _hitung(uji, nama):
    with uji.buka() as kon:
        return kon.execute(f"SELECT COUNT(*) FROM {nama}").fetchone()[0]


def _bentuk_404(hasil):
    return hasil.kode, hasil.isi


# POST rujukan: sesi tak ada di rute lomba -> 404 identik lewat _respons_tidak_ada (bukan 401 palang pengelola).
RUJUKAN_POST = "/murid/lomba/sesi/999999/jawab"
ISIAN_RUJUKAN = {"no": "1", "jawaban": "A"}


def test_pengantar_dan_mulai_fokus_404_identik_saat_sakelar_mati_dan_tanpa_tulis(server):
    _riwayat_salah(server)
    rujukan_get = _bentuk_404(_minta(server, "/murid/tidak-ada"))
    rujukan_post = _bentuk_404(_minta(server, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    get_fokus = _minta(server, "/murid/lomba/fokus")
    post_fokus = _minta(server, "/murid/lomba/mulai", data={"mode": "fokus"})
    assert _bentuk_404(get_fokus) == rujukan_get
    assert _bentuk_404(post_fokus) == rujukan_post
    assert _hitung(server, "lomba_sesi") == 1                 # hanya sesi riwayat yang disiapkan tes
    assert not _tabel_ada(server, CF.TABEL)


def test_mulai_fokus_404_saat_jenis_kurang_dari_tiga_tanpa_tulis(server, monkeypatch):
    _nyalakan_fokus(server)
    _riwayat_salah(server)
    monkeypatch.setattr(CF, "MIN_JENIS_FOKUS", 99)   # riwayat punya 10 jenis; hanya batas minimum yang menolak
    sebelum = _hitung(server, "lomba_sesi")
    rujukan_post = _bentuk_404(_minta(server, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    rujukan_get = _bentuk_404(_minta(server, "/murid/tidak-ada"))
    assert _bentuk_404(_minta(server, "/murid/lomba/mulai", data={"mode": "fokus"})) == rujukan_post
    assert _bentuk_404(_minta(server, "/murid/lomba/fokus")) == rujukan_get
    assert _hitung(server, "lomba_sesi") == sebelum and not _tabel_ada(server, CF.TABEL)


def test_pengantar_fokus_memuat_judul_butir_dan_tombol_mulai(server):
    _nyalakan_fokus(server)
    _riwayat_salah(server)
    hasil = _minta(server, "/murid/lomba/fokus")
    assert hasil.kode == 200
    for teks in ("Soal yang perlu diulang", "10 soal", "Soalnya dari jenis yang sebelumnya belum tepat",
                 "Angkanya baru setiap kali", "Tidak mengubah nilai terbaikmu", 'name="mode" value="fokus"'):
        assert teks in hasil.teks, teks


def test_mulai_fokus_membuat_sesi_bertanda_dengan_jenis_terpilih_saja(server):
    _nyalakan_fokus(server)
    _riwayat_salah(server)
    with server.buka() as kon:
        jenis = set(R.jenis_untuk_fokus(kon, server.anak, T0, paket_id=CE.id_bawaan(kon), baca_saja=True))
    hasil = _minta(server, "/murid/lomba/mulai", data={"mode": "fokus"})
    assert hasil.kode == 303
    sesi_id = int(re.fullmatch(r"/murid/lomba/sesi/(\d+)\?no=1", hasil.lokasi).group(1))
    with server.buka() as kon:
        assert CF.sesi_fokus(kon, [sesi_id]) == frozenset({sesi_id})
        templat = {b[0] for b in kon.execute("SELECT template_id FROM lomba_soal WHERE sesi_id = ?", (sesi_id,))}
        mode = kon.execute("SELECT mode FROM lomba_sesi WHERE id = ?", (sesi_id,)).fetchone()[0]
    assert templat <= jenis and mode == "latihan"
    soal = _minta(server, f"/murid/lomba/sesi/{sesi_id}?no=1")
    assert soal.kode == 200 and "Latihan Fokus" in soal.teks


def test_mulai_fokus_di_event_sama_melanjutkan_sesi_berjalan(server):
    _nyalakan_fokus(server)
    _riwayat_salah(server)
    pertama = _minta(server, "/murid/lomba/mulai", data={"mode": "fokus"}).lokasi
    kedua = _minta(server, "/murid/lomba/mulai", data={"mode": "fokus"}).lokasi
    assert pertama == kedua


def test_awal_menampilkan_tombol_fokus_hanya_bila_tersedia(server):
    _riwayat_salah(server)
    assert "/murid/lomba/fokus" not in _minta(server, "/murid/lomba").teks      # sakelar mati
    _nyalakan_fokus(server)
    awal = _minta(server, "/murid/lomba").teks
    assert "/murid/lomba/fokus" in awal and "soal yang perlu diulang" in awal


def test_hasil_fokus_tanpa_nilai_terbaik_dan_dengan_kalimat_serta_tombol_fokus_lagi(server):
    _nyalakan_fokus(server)
    _riwayat_salah(server)
    sesi_id = int(re.fullmatch(r"/murid/lomba/sesi/(\d+)\?no=1",
                               _minta(server, "/murid/lomba/mulai", data={"mode": "fokus"}).lokasi).group(1))
    _minta(server, f"/murid/lomba/sesi/{sesi_id}/kumpul", data={})
    hasil = _minta(server, f"/murid/lomba/hasil/{sesi_id}")
    assert hasil.kode == 200
    assert "Soal yang sudah sering benar akan makin jarang muncul di Latihan Fokus." in hasil.teks
    assert 'href="/murid/lomba/fokus"' in hasil.teks and "Fokus lagi" in hasil.teks
    assert "nilai terbaikmu" not in hasil.teks.lower()
