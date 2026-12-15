"""Papan coret sesi buatan guru non-tugas (latihan dan diagnostik) milik anak, dan tampilannya di Tinjau v2 guru.

Data sintetis saja. Invariant yang dijaga: sesi cek gratis dan cek ulang tidak pernah menyimpan coretan;
coretan hanya diterima untuk sesi milik anak yang sedang masuk; coretan tampil di Tinjau v2 guru pemilik,
tidak dihitung sebagai foto kertas, dan berkas coretan hanya terbaca oleh guru pemilik.
"""
from __future__ import annotations

import base64
import sqlite3
import urllib.error

import pytest

import attachments
import cek_ulang
import coretan_sesi
import database
import guru_murid_http
import guru_panel_http
import student_submissions
import tugas_lampiran as tl
from cek_gratis_kit import ID_A, mulai_cek, tambah_anak
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, AKUN_MURID, id_akun, minta_mentah, server  # noqa: F401
from test_tugas_lampiran import png_besar, png_sintetis

NAMA_ANAK = "feby"
NAMA_LAIN = "Anak Sintetis Beta"
ID_TIDAK_ADA = 999_999
PANJANG_IDAT_PADAT = 300_000  # 4 x ~400 KB > 1 MB, tiap coretan di bawah BATAS_CORETAN
SEKARANG_ULANG = "2026-12-01T09:00:00"
PAPAN_DI_SESI = "Coretan di papan ikut terkirim ke Guru saat kamu menyimpan."


@pytest.fixture(autouse=True)
def lampiran_sementara(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_DIREKTORI_LAMPIRAN", str(tmp_path / "lampiran"))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


@pytest.fixture()
def v2_hidup(monkeypatch):
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


class _KonRusak:
    def execute(self, *_args, **_kwargs):
        raise sqlite3.OperationalError("database is locked")


def _url_png(isi: bytes | None = None) -> str:
    return tl.AWALAN_DATA_URL + base64.b64encode(isi if isi is not None else png_sintetis()).decode()


def _sesi_anak(kon, siswa: int, seed: int, jumlah: int = 4, format_jawaban: str = "isian") -> tuple:
    sesi = database.buat_sesi(kon, siswa, seed=seed, level="P4", jumlah_soal=jumlah, format_jawaban=format_jawaban)
    ss = [b[0] for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (sesi,))]
    return sesi, ss


def _tambah_cek_ulang(kon, siswa: int, sesi: int) -> None:
    kon.execute(cek_ulang.DDL)
    kon.execute("INSERT INTO cek_ulang(siswa_id, order_id, sesi_id, dibuat, jumlah_soal, ringkas_paket) "
                "VALUES (?,?,?,?,?,?)", (siswa, "kor_" + "b" * 32, sesi, SEKARANG_ULANG, 4, "{}"))


def _latihan(server, seed: int = 21) -> dict:
    with server.buka() as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        sesi, ss = _sesi_anak(kon, siswa, seed)
    return {"siswa": siswa, "sesi": sesi, "ss": ss}


def _cek_dan_latihan(server) -> dict:
    with server.buka() as kon:
        siswa = tambah_anak(kon, NAMA_ANAK, "guru", 4)
        cek = mulai_cek(kon, id_akun(AKUN_A), siswa, "guru")
        ss_cek = [b[0] for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (cek,))]
        latihan, ss_latihan = _sesi_anak(kon, siswa, seed=22)
    return {"cek": cek, "ss_cek": ss_cek, "latihan": latihan, "ss_latihan": ss_latihan}


def _kirim(server, sesi: int, data: dict):
    with server.buka() as kon:
        revisi = student_submissions.revisi(kon, sesi)
    return minta_mentah(server, f"/murid/kerjakan/{sesi}", akun=AKUN_MURID,
                        data={"revisi_pekerjaan": str(revisi), **data})


def _kode_kirim(server, sesi: int, data: dict) -> int:
    try:
        return _kirim(server, sesi, data)[0]
    except (urllib.error.URLError, ConnectionError):  # server menutup sebelum membaca isian yang ditolak 413
        return 413


def _lampiran(server, sesi: int) -> list:
    with server.buka() as kon:
        return [b[0] for b in kon.execute("SELECT nama_berkas FROM lampiran WHERE sesi_id=? ORDER BY id", (sesi,))]


def _jawaban(server, ssid: int) -> str:
    with server.buka() as kon:
        return kon.execute("SELECT jawaban FROM jawaban WHERE sesi_soal_id=?", (ssid,)).fetchone()[0]


# --- boleh_papan (unit) ------------------------------------------------------------------------------


def test_boleh_papan_untuk_sesi_latihan_biasa(db):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        sesi, _ = _sesi_anak(kon, siswa, seed=3)
        assert coretan_sesi.boleh_papan(kon, sesi) is True


def test_boleh_papan_tidak_untuk_sesi_cek_gratis(db):
    with database.buka(db) as kon:
        siswa = tambah_anak(kon, NAMA_ANAK, "guru", 4)
        cek = mulai_cek(kon, ID_A, siswa, "guru")
        assert coretan_sesi.boleh_papan(kon, cek) is False


def test_boleh_papan_tidak_untuk_sesi_cek_ulang(db):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        sesi, _ = _sesi_anak(kon, siswa, seed=4)
        _tambah_cek_ulang(kon, siswa, sesi)
        assert coretan_sesi.boleh_papan(kon, sesi) is False


def test_boleh_papan_benar_bila_tabel_cek_belum_ada():
    kon = sqlite3.connect(":memory:")
    try:
        assert coretan_sesi.boleh_papan(kon, 1) is True
    finally:
        kon.close()


def test_boleh_papan_salah_saat_galat_sqlite_lain():
    assert coretan_sesi.boleh_papan(_KonRusak(), 1) is False


# --- kerjakan sesi latihan milik anak (murid) -------------------------------------------------------


def test_kerjakan_latihan_biasa_punya_papan_tanpa_tanda_ragu(server):
    d = _latihan(server)
    kode, isi, _ = minta_mentah(server, f"/murid/kerjakan/{d['sesi']}", akun=AKUN_MURID)
    assert kode == 200
    assert f'name="coretan_{d["ss"][0]}"' in isi and "tugas-coret-buka" in isi and "toDataURL" in isi
    assert 'name="ragu_' not in isi and "hadir_ragu_" not in isi
    assert PAPAN_DI_SESI in isi
    assert isi[isi.index("<form"):].startswith(f'<form method="post" action="/murid/kerjakan/{d["sesi"]}">')

def test_form_jawaban_tetap_pertama_dan_foto_di_luar_form(server):
    d = _latihan(server)  # isian: blok foto selalu tampil
    _, isi, _ = minta_mentah(server, f"/murid/kerjakan/{d['sesi']}", akun=AKUN_MURID)
    assert 'id="foto-cara-anak"' in isi
    assert isi.index('id="foto-cara-anak"') > isi.index("</form>")
    assert isi[isi.index("<form"):].startswith(f'<form method="post" action="/murid/kerjakan/{d["sesi"]}">')


def test_form_jawaban_tetap_pertama_di_latihan_pg_dengan_foto(server):
    with server.buka() as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        sesi, _ = _sesi_anak(kon, siswa, seed=23, format_jawaban="pilihan_ganda")
        database.simpan_lampiran(kon, sesi, "foto-kertas-sintetis.jpg", mime="image/jpeg", hasil_json="")
    _, isi, _ = minta_mentah(server, f"/murid/kerjakan/{sesi}", akun=AKUN_MURID)
    assert 'id="foto-cara-anak"' in isi and "Sudah terkirim: 1 foto." in isi
    assert isi.index('id="foto-cara-anak"') > isi.index("</form>")
    assert isi[isi.index("<form"):].startswith(f'<form method="post" action="/murid/kerjakan/{sesi}">')


def test_simpan_latihan_biasa_menyimpan_coretan_dan_jawaban(server):
    d = _latihan(server)
    ss = d["ss"]
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"jwb_{ss[0]}": "7", f"coretan_{ss[1]}": _url_png()})
    assert kode == 303
    assert _jawaban(server, ss[0]) == "7"
    nama = _lampiran(server, d["sesi"])
    assert len(nama) == 1 and nama[0].startswith("tugas-coretan-2-")


def test_latihan_yang_sudah_selesai_tanpa_papan(server):
    d = _latihan(server)
    with server.buka() as kon:
        database.tandai_selesai(kon, d["sesi"])
    kode, isi, _ = minta_mentah(server, f"/murid/kerjakan/{d['sesi']}", akun=AKUN_MURID)
    assert kode == 200 and "<canvas" not in isi


def test_kerjakan_sesi_anak_lain_404_tanpa_papan(server):
    with server.buka() as kon:
        database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        lain = database.tambah_siswa(kon, NAMA_LAIN, tingkat="P4", pemilik="guru")
        sesi_lain, _ss = _sesi_anak(kon, lain, seed=32)
        tl.simpan_coretan(kon, sesi_lain, 1, _url_png())
    kode, isi, _ = minta_mentah(server, f"/murid/kerjakan/{sesi_lain}", akun=AKUN_MURID)
    assert kode == 404 and "<canvas" not in isi and "Sudah terkirim" not in isi


def test_coretan_butir_asing_400_tanpa_tulis_untuk_latihan(server):
    d = _latihan(server)
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"coretan_{ID_TIDAK_ADA}": _url_png()})
    assert kode == 400 and _lampiran(server, d["sesi"]) == []


def test_coretan_terlalu_besar_dilewati_jawaban_tetap_tersimpan(server, monkeypatch):
    monkeypatch.setattr(tl, "BATAS_CORETAN", 10)
    d = _latihan(server)
    ss = d["ss"]
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"jwb_{ss[0]}": "9", f"coretan_{ss[0]}": _url_png()})
    assert kode == 303 and _jawaban(server, ss[0]) == "9" and _lampiran(server, d["sesi"]) == []


def test_coretan_tidak_dihitung_sebagai_foto_di_halaman_kerja(server):
    d = _latihan(server)
    _kirim(server, d["sesi"], {"aksi": "simpan", f"coretan_{d['ss'][0]}": _url_png()})
    kode, isi, _ = minta_mentah(server, f"/murid/kerjakan/{d['sesi']}", akun=AKUN_MURID)
    assert kode == 200 and "Sudah terkirim:" not in isi
    with server.buka() as kon:
        database.simpan_lampiran(kon, d["sesi"], "foto-kertas-sintetis.jpg", mime="image/jpeg", hasil_json="")
    _, isi_foto, _ = minta_mentah(server, f"/murid/kerjakan/{d['sesi']}", akun=AKUN_MURID)
    assert "Sudah terkirim: 1 foto." in isi_foto


def test_body_besar_diterima_untuk_latihan_milik_anak(server):
    d = _latihan(server)
    besar = _url_png(png_besar(PANJANG_IDAT_PADAT))
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", **{f"coretan_{x}": besar for x in d["ss"]}})
    assert kode == 303 and len(_lampiran(server, d["sesi"])) == 4


# --- sesi cek gratis dan cek ulang: tanpa papan, coretan tidak tersimpan ------------------------------


def test_sesi_cek_gratis_tanpa_papan_dan_coretan_tidak_tersimpan(server):
    d = _cek_dan_latihan(server)
    url = _url_png()
    kode_halaman, isi, _ = minta_mentah(server, f"/murid/kerjakan/{d['cek']}", akun=AKUN_MURID)
    assert kode_halaman == 200 and "<canvas" not in isi and "tugas-coret" not in isi
    kode, _, _ = _kirim(server, d["cek"], {"aksi": "simpan", f"coretan_{d['ss_cek'][0]}": url})
    assert kode == 303
    assert _lampiran(server, d["cek"]) == []
    kontrol = _kirim(server, d["latihan"], {"aksi": "simpan", f"coretan_{d['ss_latihan'][0]}": url})
    assert kontrol[0] == 303 and len(_lampiran(server, d["latihan"])) == 1


def test_sesi_cek_ulang_tanpa_papan_dan_coretan_tidak_tersimpan(server):
    with server.buka() as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        ulang, ss_ulang = _sesi_anak(kon, siswa, seed=24)
        _tambah_cek_ulang(kon, siswa, ulang)
        latihan, ss_latihan = _sesi_anak(kon, siswa, seed=25)
    url = _url_png()
    kode_halaman, isi, _ = minta_mentah(server, f"/murid/kerjakan/{ulang}", akun=AKUN_MURID)
    assert kode_halaman == 200 and "<canvas" not in isi and "tugas-coret" not in isi
    kode, _, _ = _kirim(server, ulang, {"aksi": "simpan", f"coretan_{ss_ulang[0]}": url})
    assert kode == 303
    assert _lampiran(server, ulang) == []
    kontrol = _kirim(server, latihan, {"aksi": "simpan", f"coretan_{ss_latihan[0]}": url})
    assert kontrol[0] == 303 and len(_lampiran(server, latihan)) == 1


def test_coretan_panjang_pada_sesi_cek_ditolak_perilaku_generik_tanpa_tulis(server):
    d = _cek_dan_latihan(server)
    panjang = "data:image/png;base64," + "A" * 9000  # melewati batas isian generik 8000 karakter
    kode = _kirim(server, d["cek"], {"aksi": "simpan", f"coretan_{d['ss_cek'][0]}": panjang})[0]
    assert kode == 400 and _lampiran(server, d["cek"]) == []


def test_body_besar_413_untuk_sesi_cek_gratis(server):
    d = _cek_dan_latihan(server)
    besar = _url_png(png_besar(PANJANG_IDAT_PADAT)) * 4
    kode = _kode_kirim(server, d["cek"], {"aksi": "simpan", f"coretan_{d['ss_cek'][0]}": besar})
    assert kode == 413 and _lampiran(server, d["cek"]) == []


def test_body_besar_413_untuk_sesi_anak_lain(server):
    with server.buka() as kon:
        database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        lain = database.tambah_siswa(kon, NAMA_LAIN, tingkat="P4", pemilik="guru")
        sesi_lain, ss_lain = _sesi_anak(kon, lain, seed=31)
    besar = _url_png(png_besar(PANJANG_IDAT_PADAT)) * 4
    kode = _kode_kirim(server, sesi_lain, {"aksi": "simpan", f"coretan_{ss_lain[0]}": besar})
    assert kode == 413 and _lampiran(server, sesi_lain) == []


# --- Tinjau v2 guru dan berkas coretan ----------------------------------------------------------------


def _coretan_di_sesi_guru(server) -> tuple:
    with server.buka() as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
        sesi, _ = _sesi_anak(kon, siswa, seed=41)
        lid1 = tl.simpan_coretan(kon, sesi, 1, _url_png())
        lid2 = tl.simpan_coretan(kon, sesi, 2, _url_png())
        database.simpan_lampiran(kon, sesi, "foto-kertas-sintetis.jpg", mime="image/jpeg", hasil_json="")
        database.tandai_selesai(kon, sesi)
    return sesi, lid1, lid2


def test_tinjau_v2_memuat_papan_anak_per_soal_dan_tidak_menghitungnya_sebagai_foto(server, v2_hidup):
    sesi, lid1, lid2 = _coretan_di_sesi_guru(server)
    kode, isi, _ = minta_mentah(server, f"/sesi/{sesi}", akun=AKUN_A)
    assert kode == 200
    assert f'<img src="/lampiran/berkas/{lid1}" alt="Papan coret soal 1"' in isi
    assert f'<img src="/lampiran/berkas/{lid2}" alt="Papan coret soal 2"' in isi
    assert "1 foto dari lembar cetak." in isi
    assert "Lihat papan coret soal" not in isi  # v2 memakai gambar, bukan tautan kartu lama


def test_berkas_coretan_guru_lain_404_identik_dengan_id_tidak_ada(server):
    sesi, lid1, _ = _coretan_di_sesi_guru(server)
    kode_lain, isi_lain, _ = minta_mentah(server, f"/lampiran/berkas/{lid1}", akun=AKUN_B)
    kode_kosong, isi_kosong, _ = minta_mentah(server, f"/lampiran/berkas/{ID_TIDAK_ADA}", akun=AKUN_B)
    assert kode_lain == 404 and kode_kosong == 404 and isi_lain == isi_kosong


def test_berkas_coretan_ditulis_di_direktori_lampiran_sementara(server, tmp_path):
    sesi, _lid1, _ = _coretan_di_sesi_guru(server)
    direktori = attachments.direktori_lampiran()
    assert str(direktori).startswith(str(tmp_path))
    assert any(direktori.rglob("tugas-coretan-1-*.png"))


def test_berkas_coretan_terbaca_pemilik_dan_tidak_untuk_murid(server):
    sesi, lid1, _ = _coretan_di_sesi_guru(server)
    kode_pemilik, _, _ = minta_mentah(server, f"/lampiran/berkas/{lid1}", akun=AKUN_A)
    kode_murid, _, _ = minta_mentah(server, f"/lampiran/berkas/{lid1}", akun=AKUN_MURID)
    assert kode_pemilik == 200 and kode_murid != 200


def test_skrip_papan_mengisi_field_setiap_goresan_selesai():
    """Kirim otomatis timer sesi memakai form.submit() tanpa event submit: isian harus sudah terisi sebelum itu."""
    import tugas_coret_browser as tcb
    skrip = tcb.SKRIP_PAPAN_TUGAS
    assert "if (turun) { turun = false; isi(); }" in skrip
    assert "dicoret = false; isi();" in skrip and "papanSemua.push(isi);" in skrip


def test_tinjau_admin_menautkan_papan_coret(server):
    """Pengelola membuka layar sesi tanpa bungkus Panel Guru; tautan papan coretnya harus tetap ada."""
    sesi, lid1, lid2 = _coretan_di_sesi_guru(server)
    kode, isi, _ = minta_mentah(server, f"/sesi/{sesi}", akun=AKUN_ADMIN)
    assert kode == 200
    assert f'<a href="/lampiran/berkas/{lid1}">Lihat papan coret soal 1</a>' in isi
    assert f'<a href="/lampiran/berkas/{lid2}">Lihat papan coret soal 2</a>' in isi
    assert "Lihat papan coret soal 3" not in isi


def _png_dimensi(lebar: int, tinggi: int) -> bytes:
    import struct
    import zlib

    def chunk(jenis: bytes, isi: bytes) -> bytes:
        return struct.pack(">I", len(isi)) + jenis + isi + struct.pack(">I", zlib.crc32(jenis + isi) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", lebar, tinggi, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00" * 64)) + chunk(b"IEND", b""))


def test_coretan_berdimensi_raksasa_ditolak_jawaban_tetap_tersimpan(server):
    d = _latihan(server)
    ss = d["ss"]
    raksasa = tl.AWALAN_DATA_URL + base64.b64encode(_png_dimensi(30_000, 30_000)).decode()
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"jwb_{ss[0]}": "7", f"coretan_{ss[1]}": raksasa})
    assert kode == 303 and _jawaban(server, ss[0]) == "7"
    assert _lampiran(server, d["sesi"]) == []


def test_coretan_seukuran_kanvas_diterima(server):
    d = _latihan(server)
    sah = tl.AWALAN_DATA_URL + base64.b64encode(_png_dimensi(600, 300)).decode()
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"coretan_{d['ss'][0]}": sah})
    assert kode == 303 and len(_lampiran(server, d["sesi"])) == 1


def test_berkas_coretan_tanpa_cache_dan_bersandbox(server):
    _sesi, lid1, _ = _coretan_di_sesi_guru(server)
    kode, _, header = minta_mentah(server, f"/lampiran/berkas/{lid1}", akun=AKUN_A)
    assert kode == 200
    assert header.get("Cache-Control") == "private, no-store"
    assert header.get("Content-Security-Policy") == "default-src 'none'; sandbox"


def test_isian_kerjakan_terlalu_banyak_field_400_tanpa_tulis(server):
    import student_http
    d = _latihan(server)
    data = {"aksi": "simpan", f"jwb_{d['ss'][0]}": "7"}
    data.update({f"x{i}": "" for i in range(student_http.BATAS_FIELD_KERJA + 1)})
    kode, _, _ = _kirim(server, d["sesi"], data)
    assert kode == 400
    with server.buka() as kon:
        baris = kon.execute("SELECT jawaban FROM jawaban WHERE sesi_soal_id=?", (d["ss"][0],)).fetchone()
    assert baris is None or baris[0] != "7"


# --- Jalur tautan HP (/mulai/<token>) ------------------------------------------------------------


def _token(server, sesi: int) -> str:
    import share_links
    with server.buka() as kon:
        return share_links.buat(kon, sesi)


def test_tautan_hp_menampilkan_papan_dan_menyimpan_coretan(server):
    d = _latihan(server)
    token = _token(server, d["sesi"])
    kode, isi, _ = minta_mentah(server, f"/mulai/{token}")
    assert kode == 200 and 'name="coretan_' in isi and "<canvas" in isi and 'name="ragu_' not in isi
    ss = d["ss"]
    kode, _, _ = minta_mentah(server, f"/mulai/{token}",
                              data={"aksi": "simpan", f"jwb_{ss[0]}": "7", f"coretan_{ss[1]}": _url_png()})
    assert kode in (200, 303)
    assert _jawaban(server, ss[0]) == "7"
    nama = _lampiran(server, d["sesi"])
    assert len(nama) == 1 and nama[0].startswith("tugas-coretan-2-")


def test_tautan_hp_body_besar_hanya_untuk_token_berpapan(server):
    d = _latihan(server)
    token = _token(server, d["sesi"])
    besar = tl.AWALAN_DATA_URL + base64.b64encode(png_besar(300_000)).decode()
    isian = {"aksi": "simpan", **{f"coretan_{x}": besar for x in d["ss"]}}
    kode_sah, _, _ = minta_mentah(server, f"/mulai/{token}", data=isian)
    assert kode_sah != 413
    # Token palsu: hanya header 2 MB tanpa body; server wajib 413 sebelum membaca (tanpa menggantung).
    import http.client
    from urllib.parse import urlparse
    alamat = urlparse(server.alamat)
    conn = http.client.HTTPConnection(alamat.hostname, alamat.port, timeout=10)
    conn.putrequest("POST", "/mulai/" + "a" * len(token))
    conn.putheader("Content-Type", "application/x-www-form-urlencoded")
    conn.putheader("Content-Length", "2000000")
    conn.endheaders()
    resp = conn.getresponse()
    kode_palsu = resp.status
    resp.read()
    conn.close()
    assert kode_palsu == 413


def test_coretan_tidak_ditulis_bila_jawaban_ditolak(server):
    d = _latihan(server)
    ss = d["ss"]
    kode, _, _ = _kirim(server, d["sesi"], {"aksi": "simpan", f"jwb_{ss[0]}": "9" * 9000, f"coretan_{ss[1]}": _url_png()})
    assert kode == 400
    assert _lampiran(server, d["sesi"]) == []
    direktori = attachments.direktori_lampiran() / str(d["sesi"])
    assert not direktori.exists() or not any(direktori.iterdir())


def test_timer_soal_tidak_mematikan_field_coretan():
    import inspect
    import student_pages
    assert 'inp.name.indexOf("coretan_") === 0) return;' in inspect.getsource(student_pages)


# Keputusan Pemilik 7 Des 2026 (1A): papan hanya untuk sesi buatan guru/pengelola. Semua pembuat baris `sesi` di bawah
# adalah alat guru/admin, kecuali cek gratis dan cek ulang yang ditolak coretan_sesi.boleh_papan. Pembuat baru = merah:
# tinjau dulu apakah sesinya boleh berpapan, lalu perbarui daftar ini.
PEMBUAT_SESI_TERDAFTAR = {
    "assistant_actions.py", "cek_gratis.py", "cek_sesi_blueprint.py", "cek_ulang.py", "database.py",
    "generate_worksheet.py", "guru_sesi_v2_http.py", "guru_tugas_buat.py", "learning_cycle_service.py",
    "learning_sessions.py", "session_http.py", "session_store.py", "setup_db.py", "skill_pilot_service.py",
    "skill_pilot_sessions.py", "teacher_pages.py",
}


def test_pembuat_sesi_terdaftar():
    import re
    from pathlib import Path
    pola = re.compile(r"\b(buat_sesi|_buat_sesi|buat_sesi_dari_urutan|buat_sesi_dari_rencana|buat_sesi_seed_baru"
                      r"|konfirmasi_dan_buat_sesi)\(|INSERT INTO sesi[ (]")
    mesin = Path(coretan_sesi.__file__).resolve().parent
    pembuat = {p.name for p in mesin.glob("*.py") if pola.search(p.read_text(encoding="utf-8"))}
    assert pembuat == PEMBUAT_SESI_TERDAFTAR
    assert not {n for n in pembuat if n.startswith(("student_", "murid", "harian", "share_", "tugas_anak"))}
