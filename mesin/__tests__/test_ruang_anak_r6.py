"""Tes R6 Ruang Anak: gambar kecil lampiran tugas (`/murid/tugas/<sesi>/lampiran/<id>`) dan ringkasan materi
pertemuan terlewat (`/murid/les/pertemuan/<ke>`).

Memverifikasi palang murid, kepemilikan sesi dan lampiran, header respons biner, 404 byte-identik, serta tidak
bocornya catatan guru, kunci, malrule, atau diagnosis. Data dan gambar sintetis, `ServerUji`.
"""
from __future__ import annotations

import base64
import http.client
import re
import struct
import urllib.parse
import zlib

import pytest

import auth
import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import les_materi_anak
import paket_belajar_gate
import perjalanan_les_kartu as pk
import pesanan_alur
import student_http
import tugas_lampiran as tl
from http_test_kit import SANDI_MURID, ServerUji

GURU = "akun_" + "a" * 32
AKUN = "akun_" + "b" * 32
ORDER = "kor_" + "c" * 32
KINI = "2026-12-10T10:00:00"
CATATAN_RAHASIA_GURU = "CATATAN-GURU-SINTETIS-JANGAN-BOCOR"


def _chunk(jenis: bytes, isi: bytes) -> bytes:
    return struct.pack(">I", len(isi)) + jenis + isi + struct.pack(">I", zlib.crc32(jenis + isi) & 0xFFFFFFFF)


def _png_sintetis() -> bytes:
    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00\x00\x00"))
            + _chunk(b"IEND", b""))


def _jpeg_sintetis() -> bytes:
    def _seg(penanda: int, isi: bytes) -> bytes:
        return bytes([0xFF, penanda]) + struct.pack(">H", len(isi) + 2) + isi

    return (b"\xff\xd8"
            + _seg(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
            + _seg(0xDB, b"\x00" + b"\x01" * 64)
            + _seg(0xDA, b"\x01\x01\x00\x00\x3f\x00")
            + b"\x12\x34\x56\xff\xd9")


@pytest.fixture()
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setenv("OSN_DIREKTORI_LAMPIRAN", str(tmp_path / "lampiran"))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: KINI)
    monkeypatch.setattr(student_http, "_id_akun", lambda _pengguna: AKUN)


def _buat_murid(kon, nama: str) -> int:
    if not auth.cari_akun(nama):
        auth.tambah_akun(nama, SANDI_MURID, "murid", path=auth.BERKAS_SANDI)
    return database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")


def _siapkan_tugas_dan_lampiran(server: ServerUji) -> dict:
    with server.buka() as kon:
        s_feby = _buat_murid(kon, "feby")
        s_budi = _buat_murid(kon, "budi")

        sesi_feby = database.buat_sesi(kon, s_feby, seed=11, level="P4", jumlah_soal=3)
        dasar.catat(sesi_id=sesi_feby, siswa_id=s_feby, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-12", dibuat="2026-12-01T09:00:00")

        sesi_bukan_tugas = database.buat_sesi(kon, s_feby, seed=12, level="P4", jumlah_soal=3)
        sesi_budi = database.buat_sesi(kon, s_budi, seed=13, level="P4", jumlah_soal=3)
        dasar.catat(sesi_id=sesi_budi, siswa_id=s_budi, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-12", dibuat="2026-12-01T09:00:00")

        data_url = tl.AWALAN_DATA_URL + base64.b64encode(_png_sintetis()).decode("ascii")
        id_coretan = tl.simpan_coretan(kon, sesi_feby, 2, data_url)
        id_foto = tl.simpan_foto(kon, sesi_feby, _jpeg_sintetis())
        id_foto_bukan_tugas = tl.simpan_foto(kon, sesi_bukan_tugas, _png_sintetis())
        id_foto_budi = tl.simpan_foto(kon, sesi_budi, _png_sintetis())
        kon.commit()

    return {
        "feby": s_feby, "budi": s_budi,
        "sesi_feby": sesi_feby, "sesi_bukan_tugas": sesi_bukan_tugas, "sesi_budi": sesi_budi,
        "id_coretan": id_coretan, "id_foto": id_foto,
        "id_foto_bukan_tugas": id_foto_bukan_tugas, "id_foto_budi": id_foto_budi,
    }


def _minta_tanpa_redirect(server: ServerUji, jalur: str) -> tuple:
    parsed = urllib.parse.urlparse(server.alamat)
    kon = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=10)
    try:
        kon.request("GET", jalur)
        resp = kon.getresponse()
        return resp.status, resp.getheader("Location") or "", resp.read()
    finally:
        kon.close()


def _periksa_404_identik(server: ServerUji, auth_tuple, jalur: str, acuan_404: bytes) -> None:
    st, badan, _ = server.minta(jalur, auth=auth_tuple, biner=True)
    assert st == 404, f"diharapkan 404 untuk {jalur}, dapat {st}"
    assert badan == acuan_404, f"body 404 tidak identik untuk {jalur}"


# --- Butir 8: gambar kecil lampiran -------------------------------------------------------------

def test_lampiran_anak_200_dan_header_persis_untuk_pemilik(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan_tugas_dan_lampiran(server)
        st, badan, hdr = server.minta(
            f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_coretan']}", auth=("feby", SANDI_MURID), biner=True)
        assert st == 200
        assert hdr["Content-Type"] == "image/png"
        assert hdr["X-Content-Type-Options"] == "nosniff"
        assert hdr["Cache-Control"] == "private, no-store"
        assert hdr["Content-Disposition"] == "inline"
        assert hdr["Content-Length"] == str(len(badan))
        assert badan.startswith(b"\x89PNG\r\n\x1a\n")

        st2, badan2, hdr2 = server.minta(
            f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_foto']}", auth=("feby", SANDI_MURID), biner=True)
        assert st2 == 200
        assert hdr2["Content-Type"] == "image/jpeg"
        assert hdr2["X-Content-Type-Options"] == "nosniff"
        assert hdr2["Cache-Control"] == "private, no-store"
        assert hdr2["Content-Disposition"] == "inline"
        assert hdr2["Content-Length"] == str(len(badan2))
        assert badan2.startswith(b"\xff\xd8")
    finally:
        server.berhenti()


def test_lampiran_anak_404_identik_dan_tanpa_login_303(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan_tugas_dan_lampiran(server)
        _, acuan_404, _ = server.minta("/murid/tidak-ada", auth=("feby", SANDI_MURID), biner=True)

        # Anak lain mengakses milik Feby
        _periksa_404_identik(server, ("budi", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_coretan']}", acuan_404)
        # Sesi bukan tugas guru
        _periksa_404_identik(server, ("feby", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_bukan_tugas']}/lampiran/{d['id_foto_bukan_tugas']}", acuan_404)
        # Lampiran milik sesi lain (silang sesi tugas)
        _periksa_404_identik(server, ("feby", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_foto_budi']}", acuan_404)
        # Id tidak ada / angka tidak sah
        _periksa_404_identik(server, ("feby", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_feby']}/lampiran/999999", acuan_404)
        _periksa_404_identik(server, ("feby", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_feby']}/lampiran/0", acuan_404)

        # Tanpa login: 303 ke /masuk (sama dengan rute murid lain)
        st_anon, loc_anon, _ = _minta_tanpa_redirect(
            server, f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_coretan']}")
        st_beranda, loc_beranda, _ = _minta_tanpa_redirect(server, "/murid")
        assert st_anon == st_beranda == 303
        assert loc_anon == loc_beranda == "/masuk"

        # Gerbang mati
        monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
        _periksa_404_identik(server, ("feby", SANDI_MURID),
                             f"/murid/tugas/{d['sesi_feby']}/lampiran/{d['id_coretan']}", acuan_404)
    finally:
        server.berhenti()


def test_cara_mengerjakan_menampilkan_ubin_gambar_kecil(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan_tugas_dan_lampiran(server)
        st, isi, _ = server.minta(f"/murid/tugas/{d['sesi_feby']}/kirim", auth=("feby", SANDI_MURID))
        assert st == 200
        assert f'src="/murid/tugas/{d["sesi_feby"]}/lampiran/{d["id_coretan"]}"' in isi
        assert f'src="/murid/tugas/{d["sesi_feby"]}/lampiran/{d["id_foto"]}"' in isi
        assert 'alt="Coretan soal 2"' in isi
        assert 'alt="Foto kertas 1"' in isi
        assert 'width="72" height="60" loading="lazy"' in isi
        assert "Soal 2 · papan coret" in isi
        assert "Foto kertas" in isi
    finally:
        server.berhenti()


# --- Butir 7: ringkasan materi pertemuan terlewat -----------------------------------------------

def _titik_sintetis() -> list:
    return [
        {"ke": 1, "mulai": "2026-12-01T09:00:00", "menit": 60, "sudah_mulai": True,
         "hadir": "hadir", "topik": "Bilangan cacah", "topik_id": "t1"},
        {"ke": 2, "mulai": "2026-12-03T09:00:00", "menit": 60, "sudah_mulai": True,
         "hadir": "tidak_hadir", "topik": "Membandingkan bilangan", "topik_id": "t2"},
        {"ke": 3, "mulai": "2026-12-05T09:00:00", "menit": 60, "sudah_mulai": True,
         "hadir": "hadir", "topik": None, "topik_id": None},
        {"ke": 4, "mulai": "2026-12-12T09:00:00", "menit": 60, "sudah_mulai": False,
         "hadir": None, "topik": None, "topik_id": None},
    ]


def test_ringkasan_materi_200_dan_tanpa_kata_terlarang(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        with server.buka() as kon:
            s_feby = _buat_murid(kon, "feby")
            kon.commit()
        catatan.catat(catatan.bentuk_baris(
            pertemuan_ref=f"{ORDER}:2", mulai="2026-12-03T09:00:00", pertemuan_ke=2, guru_akun=GURU,
            materi=["bilangan"], catatan_anak_ortu={s_feby: CATATAN_RAHASIA_GURU},
            catatan_kelompok=CATATAN_RAHASIA_GURU, status="terkirim", dibuat="2026-12-03T10:30:00",
        ))

        monkeypatch.setattr(pk, "paket_anak", lambda _a, _s, _k: {
            "order_id": ORDER, "id_awal": ORDER, "titik": _titik_sintetis(),
        })
        monkeypatch.setattr(les_materi_anak, "_sapaan_guru_paket", lambda _a, _s, _k: "Kak Mutia")

        st, isi, _ = server.minta("/murid/les/pertemuan/2", auth=("feby", SANDI_MURID))
        assert st == 200
        assert "Pertemuan 2" in isi
        assert "Kamis, 3 Des" in isi
        assert "Materi pertemuan 2" in isi
        assert "Membandingkan bilangan" in isi
        assert "Kamu tidak ikut pertemuan ini. Tanyakan bagian yang belum jelas ke Kak Mutia di les berikutnya, ya." in isi
        assert 'href="/murid">Kembali ke beranda</a>' in isi
        isi_tanpa_gaya = re.sub(r"<style>.*?</style>", "", isi, flags=re.S)
        for terlarang in ("kunci", "malrule", "diagnosis", CATATAN_RAHASIA_GURU, "orang_tua", "order_id"):
            assert terlarang.lower() not in isi_tanpa_gaya.lower()
    finally:
        server.berhenti()


def test_ringkasan_materi_tanpa_guru_pakai_gurumu(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        with server.buka() as kon:
            _buat_murid(kon, "feby")
            kon.commit()
        monkeypatch.setattr(pk, "paket_anak", lambda _a, _s, _k: {
            "order_id": ORDER, "id_awal": ORDER, "titik": _titik_sintetis(),
        })
        st, isi, _ = server.minta("/murid/les/pertemuan/2", auth=("feby", SANDI_MURID))
        assert st == 200
        assert "Tanyakan bagian yang belum jelas ke gurumu di les berikutnya, ya." in isi
    finally:
        server.berhenti()


def test_ringkasan_materi_404_identik_untuk_kasus_ditolak(tmp_path, monkeypatch, lingkungan):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        with server.buka() as kon:
            _buat_murid(kon, "feby")
            kon.commit()
        _, acuan_404, _ = server.minta("/murid/tidak-ada", auth=("feby", SANDI_MURID), biner=True)

        monkeypatch.setattr(pk, "paket_anak", lambda _a, _s, _k: {
            "order_id": ORDER, "id_awal": ORDER, "titik": _titik_sintetis(),
        })

        # Tanpa login -> 303 ke /masuk
        st_anon, loc_anon, _ = _minta_tanpa_redirect(server, "/murid/les/pertemuan/2")
        assert st_anon == 303 and loc_anon == "/masuk"

        # ke=0, 9, huruf
        for ke_buruk in ("0", "9", "abc", "12"):
            _periksa_404_identik(server, ("feby", SANDI_MURID), f"/murid/les/pertemuan/{ke_buruk}", acuan_404)
        # Pertemuan belum mulai (ke=4)
        _periksa_404_identik(server, ("feby", SANDI_MURID), "/murid/les/pertemuan/4", acuan_404)
        # Pertemuan yang dihadiri (ke=1, ada topik) -> bukan pertemuan terlewat
        _periksa_404_identik(server, ("feby", SANDI_MURID), "/murid/les/pertemuan/1", acuan_404)
        # Tanpa topik (ke=3)
        _periksa_404_identik(server, ("feby", SANDI_MURID), "/murid/les/pertemuan/3", acuan_404)

        # Tanpa paket
        monkeypatch.setattr(pk, "paket_anak", lambda _a, _s, _k: None)
        _periksa_404_identik(server, ("feby", SANDI_MURID), "/murid/les/pertemuan/2", acuan_404)

        # Gerbang mati
        monkeypatch.setattr(pk, "paket_anak", lambda _a, _s, _k: {
            "order_id": ORDER, "id_awal": ORDER, "titik": _titik_sintetis(),
        })
        monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
        _periksa_404_identik(server, ("feby", SANDI_MURID), "/murid/les/pertemuan/2", acuan_404)
    finally:
        server.berhenti()


def test_kartu_absen_hanya_menautkan_bila_topik_ada():
    titik_dengan = {"ke": 2, "mulai": "2026-12-03T09:00:00", "sudah_mulai": True,
                    "hadir": "tidak_hadir", "topik": "Membandingkan bilangan"}
    titik_tanpa = {"ke": 3, "mulai": "2026-12-05T09:00:00", "sudah_mulai": True,
                   "hadir": "tidak_hadir", "topik": None}
    html_dengan = pk._kalimat_terlewat(titik_dengan)
    html_tanpa = pk._kalimat_terlewat(titik_tanpa)
    assert '<a href="/murid/les/pertemuan/2">Lihat ringkasan materinya, yuk</a>' in html_dengan
    assert "Lihat ringkasan materinya, yuk" not in html_tanpa
    assert "<a " not in html_tanpa
