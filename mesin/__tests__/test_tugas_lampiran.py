"""Ruang Anak les 1c: tanda ragu, coretan papan coret, foto kertas tanpa AI (data dan gambar sintetis)."""
from __future__ import annotations

import base64
import os
import re
import stat
import struct
import urllib.error
import urllib.request
import zlib

import pytest

import attachments
import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import students
import tugas_lampiran as tl
import tugas_ragu
from http_test_kit import SANDI_MURID, ServerUji, _basic

GURU = "akun_" + "a" * 32
BATAS = "----batas-uji-tugas-1c"


def _chunk(jenis: bytes, isi: bytes) -> bytes:
    return struct.pack(">I", len(isi)) + jenis + isi + struct.pack(">I", zlib.crc32(jenis + isi) & 0xFFFFFFFF)


def png_sintetis(teks: bool = False) -> bytes:
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    badan = _chunk(b"IHDR", ihdr)
    if teks:
        badan += _chunk(b"tEXt", b"Comment\x00rahasia-lokasi") + _chunk(b"eXIf", b"MM\x00*GPS")
    badan += _chunk(b"IDAT", zlib.compress(b"\x00\x00")) + _chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + badan


def png_besar(n: int) -> bytes:
    """PNG berstruktur sah dengan IDAT acak sebesar n byte (meniru coretan padat yang sulit dikompres)."""
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", 600, 300, 8, 6, 0, 0, 0))
            + _chunk(b"IDAT", os.urandom(n)) + _chunk(b"IEND", b""))


def _seg(penanda: int, isi: bytes) -> bytes:
    return bytes([0xFF, penanda]) + struct.pack(">H", len(isi) + 2) + isi


def jpeg_sintetis(exif: bool = True) -> bytes:
    isi = b"\xff\xd8" + _seg(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
    if exif:
        isi += _seg(0xE1, b"Exif\x00\x00GPSLatitude-sintetis") + _seg(0xFE, b"komentar-kamera")
        isi += _seg(0xED, b"Photoshop 3.0\x00IPTC-sintetis")
    isi += _seg(0xDB, b"\x00" + b"\x01" * 64)
    isi += _seg(0xDA, b"\x01\x01\x00\x00\x3f\x00") + b"\x12\x34\x56" + b"\xff\xd9"
    return isi


@pytest.fixture(autouse=True)
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setenv("OSN_DIREKTORI_LAMPIRAN", str(tmp_path / "lampiran"))


@pytest.fixture()
def gerbang(monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)


# --- buang metadata ----------------------------------------------------------------------------

def test_jpeg_exif_iptc_komentar_dibuang_jfif_dan_gambar_tetap():
    bersih, mime = tl.bersihkan(jpeg_sintetis())
    assert mime == tl.MIME_JPEG
    assert b"Exif" not in bersih and b"GPS" not in bersih and b"komentar" not in bersih and b"IPTC" not in bersih
    assert b"JFIF" in bersih and bersih.endswith(b"\x12\x34\x56\xff\xd9")
    assert tl.bersihkan(bersih)[0] == bersih


def test_jpeg_data_setelah_eoi_mpf_dan_sampah_dibuang_icc_disimpan():
    utama = jpeg_sintetis(exif=False)
    icc = _seg(0xE2, b"ICC_PROFILE\x00\x01\x01profil")
    mpf = _seg(0xE2, b"MPF\x00II*\x00gambar-kedua")
    dengan = utama[:2] + icc + mpf + utama[2:]
    kedua = jpeg_sintetis(exif=True)                       # gambar MPF/Motion Photo dengan EXIF GPS sendiri
    bersih, _ = tl.bersihkan(dengan + kedua + b"sampah-ekor" + b"ftypmp42")
    assert b"ICC_PROFILE" in bersih and b"MPF" not in bersih
    assert b"Exif" not in bersih and b"GPS" not in bersih and b"sampah" not in bersih and b"mp42" not in bersih
    assert bersih.endswith(b"\xff\xd9") and bersih.count(b"\xff\xd8") == 1


def test_jpeg_progresif_dan_data_entropi_dengan_ff00_rst_utuh():
    scan = b"\xab\xff\x00\xcd\xff\xd0\xef"
    isi = (b"\xff\xd8" + _seg(0xE0, b"JFIF\x00") + _seg(0xDA, b"\x01\x01\x00\x00\x3f\x00") + scan
           + _seg(0xC4, b"\x00" * 17) + _seg(0xE1, b"Exif\x00\x00GPS-di-tengah")
           + _seg(0xDA, b"\x01\x01\x00\x00\x3f\x00") + scan + b"\xff\xd9")
    bersih, _ = tl.bersihkan(isi)
    assert bersih.count(scan) == 2 and b"GPS" not in bersih and bersih.endswith(b"\xff\xd9")


def test_jpeg_tanpa_eoi_ditolak():
    with pytest.raises(tl.LampiranDitolak):
        tl.bersihkan(jpeg_sintetis()[:-2])


def test_png_teks_dan_exif_dibuang():
    bersih, mime = tl.bersihkan(png_sintetis(teks=True))
    assert mime == tl.MIME_PNG and b"rahasia" not in bersih and b"eXIf" not in bersih
    assert bersih == png_sintetis(teks=False)


def test_png_chunk_privat_atau_tak_dikenal_dibuang():
    asli = png_sintetis(teks=False)
    sisip = asli[:33] + _chunk(b"prVt", b"lokasi-rahasia") + _chunk(b"caNv", b"data-lain") + asli[33:]
    bersih, _mime = tl.bersihkan(sisip)
    assert bersih == asli and b"lokasi-rahasia" not in bersih and b"data-lain" not in bersih


@pytest.mark.parametrize("isi", [b"bukan gambar", b"GIF89a....", b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 8,
                                 b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\x00" * 24,
                                 b"RIFF\x00\x00\x00\x00WEBPVP8 "])
def test_bukan_jpeg_png_atau_rusak_ditolak(isi):
    with pytest.raises(tl.LampiranDitolak):
        tl.bersihkan(isi)


# --- penyimpanan ---------------------------------------------------------------------------

@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _siswa_sesi(kon, nama="Anak Alfa", seed=11):
    s = database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")
    return s, database.buat_sesi(kon, s, seed=seed, level="P4", jumlah_soal=4)


def test_foto_tersimpan_tanpa_exif_berkas_privat_dan_batas_jumlah(db, tmp_path):
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        for _ in range(tl.MAKS_FOTO_PER_SESI):
            tl.simpan_foto(kon, sesi, jpeg_sintetis())
        with pytest.raises(tl.LampiranDitolak) as galat:
            tl.simpan_foto(kon, sesi, jpeg_sintetis())
        assert galat.value.kode == "batas"
        daftar = tl.daftar(kon, sesi)
        nama = [b[0] for b in kon.execute("SELECT nama_berkas FROM lampiran WHERE sesi_id=?", (sesi,))]
    assert len(daftar["foto"]) == tl.MAKS_FOTO_PER_SESI and daftar["coretan"] == {}
    direktori = tmp_path / "lampiran" / str(sesi)
    assert stat.S_IMODE(direktori.stat().st_mode) == 0o700
    for n in nama:
        assert re.fullmatch(r"tugas-foto-[0-9a-f]{16}\.jpg", n)
        berkas = direktori / n
        assert stat.S_IMODE(berkas.stat().st_mode) == 0o600 and b"Exif" not in berkas.read_bytes()


def test_foto_terlalu_besar_dan_kosong_ditolak_tanpa_tulis(db, monkeypatch, tmp_path):
    monkeypatch.setattr(tl, "BATAS_FOTO", 10)
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        for isi, kode in ((jpeg_sintetis(), "besar"), (b"", "kosong")):
            with pytest.raises(tl.LampiranDitolak) as galat:
                tl.simpan_foto(kon, sesi, isi)
            assert galat.value.kode == kode
        assert kon.execute("SELECT COUNT(*) FROM lampiran").fetchone()[0] == 0
    assert not (tmp_path / "lampiran" / str(sesi)).exists()


def test_coretan_data_url_png_saja_dan_terbaru_per_soal(db):
    url = tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis(teks=True)).decode()
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        assert tl.simpan_coretan(kon, sesi, 2, "") is None
        tl.simpan_coretan(kon, sesi, 2, url)
        kedua = tl.simpan_coretan(kon, sesi, 2, url)
        for buruk in ("data:image/jpeg;base64,AAAA", tl.AWALAN_DATA_URL + "!!!",
                      tl.AWALAN_DATA_URL + base64.b64encode(jpeg_sintetis()).decode()):
            with pytest.raises(tl.LampiranDitolak):
                tl.simpan_coretan(kon, sesi, 3, buruk)
        daftar = tl.daftar(kon, sesi)
        isi, mime = tl.ambil(kon, sesi, kedua)
    assert daftar["coretan"] == {2: kedua} and mime == tl.MIME_PNG and b"rahasia" not in isi
    with database.buka(db) as kon:
        nama = [b[0] for b in kon.execute("SELECT nama_berkas FROM lampiran WHERE sesi_id=?", (sesi,))]
    assert len(nama) == 1  # coretan baru menggantikan yang lama (baris + berkas), tidak menumpuk
    import os
    assert sorted(os.listdir(attachments.direktori_lampiran() / str(sesi))) == nama


def test_ambil_menolak_lampiran_sesi_lain_dan_bukan_tugas(db):
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        _s2, sesi2 = _siswa_sesi(kon, "Anak Beta", seed=12)
        lid = tl.simpan_foto(kon, sesi, jpeg_sintetis())
        tl._tulis(sesi, "lembar-1-2-3.jpg", jpeg_sintetis(exif=False))
        lama = database.simpan_lampiran(kon, sesi, "lembar-1-2-3.jpg", mime="image/jpeg")
        assert tl.ambil(kon, sesi2, lid) is None
        assert tl.ambil(kon, sesi, lama) is None


def test_baca_ulang_ai_ditolak_untuk_lampiran_tugas(db, monkeypatch):
    import llm
    monkeypatch.setattr(llm, "ekstrak_lembar", lambda *a, **k: (_ for _ in ()).throw(AssertionError("AI dipanggil")))
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        lid = tl.simpan_foto(kon, sesi, jpeg_sintetis())
        pesan = attachments.baca_ulang(kon, lid)
    assert "tidak dibaca AI" in pesan


def test_baca_ulang_terjaga_ai_ditolak_untuk_lampiran_tugas(db, monkeypatch):
    import llm
    monkeypatch.setattr(llm, "ekstrak_lembar_tercatat",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("AI dipanggil")))
    monkeypatch.setattr(attachments, "penegakan_foto", lambda: True)
    monkeypatch.setattr(attachments, "operasi_foto_sah", lambda nilai: nilai)
    monkeypatch.setattr(attachments, "_snapshot_foto", lambda *a, **k: None)
    monkeypatch.setattr(attachments, "_foto_transaksi", lambda path: database.buka(path))
    with database.buka(db) as kon:
        _s, sesi = _siswa_sesi(kon)
        lid = tl.simpan_foto(kon, sesi, jpeg_sintetis())
    hasil = attachments.proses_foto_terjaga(db, sesi, principal=None, periksa_principal=None, target_id=lid,
                                            operasi_id="op-uji")
    assert hasil == (None, attachments.PESAN_FOTO_TERTAHAN)


def test_ragu_simpan_baca_dan_hapus_siswa(db):
    with database.buka(db) as kon:
        s, sesi = _siswa_sesi(kon)
        ss = [b[0] for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (sesi,))]
        tugas_ragu.simpan_dari_form(kon, sesi, {f"hadir_ragu_{ss[0]}": "1", f"ragu_{ss[0]}": "on",
                                                 f"hadir_ragu_{ss[1]}": "1"})
        assert tugas_ragu.nomor_ragu(kon, s, sesi) == [1]
        tugas_ragu.simpan_dari_form(kon, sesi, {f"hadir_ragu_{ss[0]}": "1"})
        assert tugas_ragu.nomor_ragu(kon, s, sesi) == []
        tugas_ragu.simpan_dari_form(kon, sesi, {f"hadir_ragu_{ss[2]}": "1", f"ragu_{ss[2]}": "on"})
        with pytest.raises(ValueError):
            tugas_ragu.simpan_dari_form(kon, sesi, {"hadir_ragu_999999": "1"})
        tugas_ragu.hapus_siswa(kon, [s])
        assert kon.execute("SELECT COUNT(*) FROM tugas_ragu").fetchone()[0] == 0


def test_penghapusan_keluarga_membuang_tanda_ragu(db, monkeypatch):
    import family_deletion
    # Sesi berbukti tidak dihapus (cascade tidak berlaku): tanda ragunya harus dibuang eksplisit.
    monkeypatch.setattr(family_deletion, "_arsip_belajar",
                        lambda kon, siswa_ids: {int(r[0]) for r in kon.execute("SELECT id FROM sesi")})
    with database.buka(db) as kon:
        s, sesi = _siswa_sesi(kon)
        ss = kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (sesi,)).fetchone()[0]
        tugas_ragu.simpan_dari_form(kon, sesi, {f"hadir_ragu_{ss}": "1", f"ragu_{ss}": "on"})
    family_deletion._ubah_belajar(db, "guru", "akun_" + "d" * 32, "pseudonim-uji")
    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM tugas_ragu").fetchone()[0] == 0


# --- HTTP murid -------------------------------------------------------------------------------

def _siapkan(server, *, lain=False):
    with server.buka() as kon:
        s = database.tambah_siswa(kon, "feby", tingkat="P4", pemilik="guru")
        sesi = database.buat_sesi(kon, s, seed=11, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=sesi, siswa_id=s, guru_akun=GURU, topik="pola-bilangan", tenggat=None,
                    dibuat="2026-12-01T09:00:00")
        ss = [b[0] for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (sesi,))]
        hasil = {"siswa": s, "sesi": sesi, "ss": ss}
        if lain:
            b = database.tambah_siswa(kon, "Anak Beta", tingkat="P4", pemilik="guru")
            sb = database.buat_sesi(kon, b, seed=12, level="P4", jumlah_soal=4)
            dasar.catat(sesi_id=sb, siswa_id=b, guru_akun=GURU, topik="pola-bilangan", tenggat=None,
                        dibuat="2026-12-01T09:00:00")
            hasil["sesi_lain"] = sb
    return hasil


def _minta(server, jalur, data=None):
    return server.minta(jalur, auth=("feby", SANDI_MURID), data=data)


def _unggah(server, sesi_id, isi):
    tubuh = (f"--{BATAS}\r\nContent-Disposition: form-data; name=\"foto\"; filename=\"a.jpg\"\r\n"
             f"Content-Type: image/jpeg\r\n\r\n").encode() + isi + f"\r\n--{BATAS}--\r\n".encode()
    req = urllib.request.Request(server.alamat + f"/murid/tugas/{sesi_id}/foto", data=tubuh, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={BATAS}")
    req.add_header("Authorization", _basic("feby", SANDI_MURID))

    class _TanpaIkut(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            return e.code, dict(e.headers)
        finally:
            e.close()


def _lampiran(server, sesi):
    with server.buka() as kon:
        return [b[0] for b in kon.execute("SELECT nama_berkas FROM lampiran WHERE sesi_id=?", (sesi,))]


def test_halaman_kerja_tugas_punya_ragu_dan_papan(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        isi = _minta(server, f"/murid/kerjakan/{d['sesi']}")[1]
    finally:
        server.berhenti()
    assert f'name="ragu_{d["ss"][0]}"' in isi and f'name="hadir_ragu_{d["ss"][0]}"' in isi
    assert f'name="coretan_{d["ss"][0]}"' in isi and "tugas-coret-buka" in isi and "toDataURL" in isi
    assert "fetch(" not in isi.split("tugas-coret")[-1] and "localStorage" not in isi


def test_tinjau_menyimpan_ragu_dan_coretan_lalu_tampil_di_kirim(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    url = tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis()).decode()
    try:
        d = _siapkan(server)
        ss = d["ss"]
        kirim = _minta(server, f"/murid/kerjakan/{d['sesi']}", {
            "aksi": "tinjau", f"jwb_{ss[0]}": "7", f"hadir_ragu_{ss[0]}": "1", f"ragu_{ss[0]}": "on",
            f"coretan_{ss[1]}": url, f"coretan_{ss[2]}": ""})
        nama = _lampiran(server, d["sesi"])
    finally:
        server.berhenti()
    assert kirim[0] == 200 and "Soal nomor 1 kamu tandai <b>ragu</b>" in kirim[1]
    assert "Soal 2 · papan coret" in kirim[1] and "Soal 3 · papan coret" not in kirim[1]
    assert len(nama) == 1 and nama[0].startswith("tugas-coretan-2-")


def test_coretan_butir_asing_400_tanpa_tulis(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    url = tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis()).decode()
    try:
        d = _siapkan(server, lain=True)
        kode, _isi, _ = _minta(server, f"/murid/kerjakan/{d['sesi']}", {"aksi": "tinjau", "coretan_999999": url})
        nama = _lampiran(server, d["sesi"])
    finally:
        server.berhenti()
    assert kode == 400 and nama == []


def test_coretan_terlalu_besar_dilewati_jawaban_tetap_tersimpan(tmp_path, monkeypatch, gerbang):
    monkeypatch.setattr(tl, "BATAS_CORETAN", 10)
    server = ServerUji(tmp_path, monkeypatch)
    url = tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis()).decode()
    try:
        d = _siapkan(server)
        ss = d["ss"]
        kode, _isi, _ = _minta(server, f"/murid/kerjakan/{d['sesi']}",
                               {"aksi": "simpan", f"jwb_{ss[0]}": "9", f"coretan_{ss[0]}": url})
        with server.buka() as kon:
            jawaban = kon.execute("SELECT jawaban FROM jawaban WHERE sesi_soal_id=?", (ss[0],)).fetchone()[0]
        nama = _lampiran(server, d["sesi"])
    finally:
        server.berhenti()
    assert kode == 200 and jawaban == "9" and nama == []


def test_body_besar_hanya_diterima_untuk_sesi_tugas(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    url = tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis()).decode()
    try:
        d = _siapkan(server, lain=True)
        biasa = d["sesi_lain"]  # sesi anak lain: bukan sesi tugas anak ini dan bukan papan milik anak ini, batas 1 MB
        besar = tl.AWALAN_DATA_URL + base64.b64encode(png_besar(300_000)).decode()
        tugas = _minta(server, f"/murid/kerjakan/{d['sesi']}",
                       {"aksi": "simpan", **{f"coretan_{x}": besar for x in d["ss"]}})
        try:  # server menolak (413) sebelum membaca body; klien bisa melihat 413 atau pipa putus
            lain = _minta(server, f"/murid/kerjakan/{biasa}", {"aksi": "simpan", "coretan_1": besar * 4})[0]
        except urllib.error.URLError:
            lain = 413
        nama = _lampiran(server, d["sesi"])
        with server.buka() as kon:
            nama_biasa = [b[0] for b in kon.execute("SELECT nama_berkas FROM lampiran WHERE sesi_id=?", (biasa,))]
    finally:
        server.berhenti()
    assert tugas[0] == 200 and lain == 413 and len(nama) == 4 and nama_biasa == []


def test_foto_tugas_tersimpan_tanpa_exif_dan_tampil_di_kirim(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        kode, tajuk = _unggah(server, d["sesi"], jpeg_sintetis())
        halaman = _minta(server, f"/murid/tugas/{d['sesi']}/kirim?foto=ok")[1]
        nama = _lampiran(server, d["sesi"])
    finally:
        server.berhenti()
    assert kode == 303 and tajuk["Location"].endswith("/kirim?foto=ok#cara-mengerjakan")
    assert "Foto tersimpan." in halaman and "Foto kertas 1" in halaman
    assert 'class="la-baik-foto"' in halaman and 'class="la-galat-foto"' not in halaman
    berkas = tmp_path / "lampiran" / str(d["sesi"]) / nama[0]
    assert b"Exif" not in berkas.read_bytes()


def test_foto_bukan_gambar_kembali_dengan_kode_tanpa_tulis(tmp_path, monkeypatch, gerbang):
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        kode, tajuk = _unggah(server, d["sesi"], b"ini teks biasa")
        nama = _lampiran(server, d["sesi"])
    finally:
        server.berhenti()
    assert kode == 303 and "foto=jenis" in tajuk["Location"] and nama == []


def test_foto_sesi_lain_selesai_atau_gerbang_mati_404_tanpa_tulis(tmp_path, monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
    server = ServerUji(tmp_path, monkeypatch)
    try:
        d = _siapkan(server, lain=True)
        mati = _unggah(server, d["sesi"], jpeg_sintetis())[0]
        monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
        lain = _unggah(server, d["sesi_lain"], jpeg_sintetis())[0]
        with server.buka() as kon:
            database.tandai_selesai(kon, d["sesi"])
        selesai = _unggah(server, d["sesi"], jpeg_sintetis())[0]
        total = [_lampiran(server, d["sesi"]), _lampiran(server, d["sesi_lain"])]
    finally:
        server.berhenti()
    assert (mati, lain, selesai) == (404, 404, 404) and total == [[], []]
