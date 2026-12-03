"""Rute admin Unggah contoh soal Lomba (P7g-2) lewat HTTP nyata: gerbang, batas body, semafor, simpan, unduh, hapus."""
import hashlib
import http.client
import os
import re
import socket
import stat
import time
import urllib.parse

import pytest

import admin_security
import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
import lomba_contoh_unggah as unggah
import pengaturan_les
from admin_pesanan_kit import login_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_MURID, minta_mentah, server  # noqa: F401
from http_test_kit import _basic

KINI = "2026-12-20T03:00:00"
BATAS = "BATASUJI"
MULTIPART = "multipart/form-data; boundary=" + BATAS
RUTE_UNGGAH = "/admin/lomba/contoh/unggah"
RUTE_BANK = "/admin/lomba?tab=bank"
PDF = b"%PDF-1.4\n" + b"x" * 200 + b"\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + b"\x00" * 40
JPG = b"\xff\xd8\xff\xe0" + b"x" * 100 + b"\xff\xd9"
POLA_ID = re.compile(r"[0-9a-f]{32}")


def _folder(tmp_path):
    return tmp_path / "contoh-lomba"


def _db(tmp_path):
    return tmp_path / "lomba-contoh.db"


@pytest.fixture()
def contoh(server, tmp_path, monkeypatch):
    monkeypatch.setenv(B.ENV_FOLDER, str(_folder(tmp_path)))
    monkeypatch.setenv(B.ENV_DB, str(_db(tmp_path)))
    with server.buka() as kon:
        pengaturan_les.simpan(kon, {"lomba_unggah_aktif": "1"}, "uji", KINI)
    return tmp_path


def _kirim(server, metode, jalur, tubuh=b"", headers=()):
    """Satu permintaan mentah (tanpa pengalihan diikuti): kode, isi bytes, header berhuruf kecil."""
    hostport = urllib.parse.urlsplit(server.alamat)
    conn = http.client.HTTPConnection(hostport.hostname, hostport.port, timeout=10)
    try:
        conn.putrequest(metode, jalur, skip_accept_encoding=True)
        for nama, nilai in headers:
            conn.putheader(nama, nilai)
        conn.endheaders()
        if tubuh:
            conn.send(tubuh)
        balasan = conn.getresponse()
        return balasan.status, balasan.read(), {k.lower(): v for k, v in balasan.getheaders()}
    finally:
        conn.close()


def _cookie(server, akun):
    kode, _isi, tajuk = minta_mentah(server, "/masuk", None, {"nama": akun[0], "sandi": akun[1]})
    assert kode == 303
    return _sesi(tajuk)


def _sesi(tajuk):
    import http.cookies
    return http.cookies.SimpleCookie(tajuk["Set-Cookie"])["osn_sesi"].value


def _kepala_admin(cookie, *tambahan):
    return [("Cookie", "osn_sesi=" + cookie), *tambahan]


def _formulir(berkas_list=(("contoh.pdf", PDF, "application/pdf"),), token=None, **ubah):
    isian = {"token": token or "", "sumber": "OSN 2025", "kelas": "3-4", "bank": "lomba_level_1"}
    isian.update(ubah)
    bagian = []
    for nama, nilai in isian.items():
        if nilai is None:
            continue
        bagian.append((f'Content-Disposition: form-data; name="{nama}"', nilai.encode()))
    for nama_file, isi, tipe in berkas_list:
        kepala = f'Content-Disposition: form-data; name="berkas"; filename="{nama_file}"\r\nContent-Type: {tipe}'
        bagian.append((kepala, isi))
    tubuh = b""
    for kepala, isi in bagian:
        tubuh += b"--" + BATAS.encode() + b"\r\n" + kepala.encode() + b"\r\n\r\n" + isi + b"\r\n"
    return tubuh + b"--" + BATAS.encode() + b"--\r\n"


def _unggah(server, cookie, tubuh, extra=()):
    kepala = _kepala_admin(cookie, ("Content-Type", MULTIPART), ("Content-Length", str(len(tubuh))), *extra)
    return _kirim(server, "POST", RUTE_UNGGAH, tubuh, kepala)


def _token_form(isi: bytes, aksi: str) -> str:
    cocok = re.search(rb'action="' + re.escape(aksi.encode()) + rb'"[^>]*>.*?name="token" value="([^"]+)"', isi, re.S)
    assert cocok, f"form {aksi} tidak ada"
    return cocok.group(1).decode()


def _halaman_bank(server, cookie):
    kode, isi, _h = _kirim(server, "GET", RUTE_BANK, b"", _kepala_admin(cookie))
    assert kode == 200
    return isi


def _unggah_sah(server, cookie, berkas_list=(("contoh.pdf", PDF, "application/pdf"),), **ubah):
    token = _token_form(_halaman_bank(server, cookie), RUTE_UNGGAH)
    tubuh = _formulir(berkas_list, token=token, **ubah)
    return _unggah(server, cookie, tubuh)


def _isi_folder(tmp_path):
    folder = _folder(tmp_path)
    return sorted(os.listdir(folder)) if folder.exists() else []


def _baris(tmp_path):
    if not _db(tmp_path).exists():
        return []
    return _baris_db(tmp_path)


def _baris_db(tmp_path):
    import sqlite3
    kon = sqlite3.connect(_db(tmp_path))
    try:
        return kon.execute("SELECT id, mime, sha256, format_beda FROM contoh_berkas").fetchall()
    finally:
        kon.close()


def _tidak_ada_sementara(tmp_path):
    return not any(n.startswith(".tmp-") for n in _isi_folder(tmp_path))


def _sepi(tmp_path):
    return _isi_folder(tmp_path) == [] and _baris(tmp_path) == []


def _jumlah_fd():
    return len(os.listdir("/dev/fd"))


def test_sakelar_mati_tab_bank_tanpa_kartu_dan_tanpa_folder(server, tmp_path, monkeypatch):
    # Arrange: sakelar dibiarkan mati (bawaan)
    monkeypatch.setenv(B.ENV_FOLDER, str(_folder(tmp_path)))
    monkeypatch.setenv(B.ENV_DB, str(_db(tmp_path)))
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    isi = _halaman_bank(server, cookie)

    # Assert
    assert b"Unggah contoh soal" not in isi
    assert not _folder(tmp_path).exists() and not _db(tmp_path).exists()


def test_sakelar_mati_rute_baru_404_identik_tanpa_efek(server, tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv(B.ENV_FOLDER, str(_folder(tmp_path)))
    monkeypatch.setenv(B.ENV_DB, str(_db(tmp_path)))
    cookie = _cookie(server, AKUN_ADMIN)
    _kode, acuan, _h = _kirim(server, "GET", "/admin/tidak-ada-sama-sekali", b"", _kepala_admin(cookie))

    # Act
    unggah_ = _unggah(server, cookie, _formulir())
    unduh = _kirim(server, "GET", "/admin/lomba/contoh/" + "a" * 32 + "/unduh", b"", _kepala_admin(cookie))
    hapus = _kirim(server, "POST", "/admin/lomba/contoh/" + "a" * 32 + "/hapus", b"token=x",
                   _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"),
                                  ("Content-Length", "7")))

    # Assert
    for kode, isi, _h in (unggah_, unduh, hapus):
        assert kode == 404 and isi == acuan
    assert _sepi(tmp_path)


@pytest.mark.parametrize("akun", [None, AKUN_A, AKUN_MURID], ids=["anonim", "guru", "murid"])
def test_non_pengelola_dapat_404_identik_tanpa_efek(server, tmp_path, contoh, akun):
    # Arrange
    cookie = _cookie(server, akun) if akun else ""
    _kode, acuan, _h = _kirim(server, "GET", "/admin/tidak-ada-sama-sekali", b"", _kepala_admin(cookie))

    # Act
    kode, isi, _h = _unggah(server, cookie, _formulir())

    # Assert
    assert kode == 404 and isi == acuan
    assert _sepi(tmp_path)


def test_basic_pada_tulis_403_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    tubuh = _formulir()
    kepala = [("Authorization", _basic(*AKUN_ADMIN)), ("Content-Type", MULTIPART), ("Content-Length", str(len(tubuh)))]

    # Act
    kode, _isi, _h = _kirim(server, "POST", RUTE_UNGGAH, tubuh, kepala)

    # Assert
    assert kode == 403
    assert _sepi(tmp_path)


def test_body_tidak_dibaca_sebelum_gerbang(server, tmp_path, contoh):
    # Arrange: anonim menyatakan body 20 MB tanpa mengirim satu byte pun
    kepala = [("Content-Type", MULTIPART), ("Content-Length", str(20000000))]

    # Act
    mulai = time.monotonic()
    kode, _isi, _h = _kirim(server, "POST", RUTE_UNGGAH, b"", kepala)
    lama = time.monotonic() - mulai

    # Assert
    assert kode == 404 and lama < 3
    assert _sepi(tmp_path)


def test_content_length_di_atas_batas_413_tanpa_membaca_body(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    besar = unggah.batas_tubuh() + 1

    # Act
    kode, _isi, _h = _kirim(server, "POST", RUTE_UNGGAH, b"", _kepala_admin(
        cookie, ("Content-Type", MULTIPART), ("Content-Length", str(besar))))

    # Assert
    assert kode == 413 and _sepi(tmp_path)


@pytest.mark.parametrize("extra, kode_harap", [
    ([("Content-Length", "5")], 413),
    ([("Transfer-Encoding", "chunked")], 400),
])
def test_content_length_ganda_atau_transfer_encoding_ditolak_tanpa_efek(server, tmp_path, contoh, extra, kode_harap):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    tubuh = _formulir()
    kepala = _kepala_admin(cookie, ("Content-Type", MULTIPART), ("Content-Length", str(len(tubuh))), *extra)

    # Act
    kode, _isi, _h = _kirim(server, "POST", RUTE_UNGGAH, b"", kepala)

    # Assert
    assert kode == kode_harap and _sepi(tmp_path)


def test_body_terpotong_tanpa_sisa_dan_tanpa_baris(server, tmp_path, contoh):
    # Arrange: Content-Length 1000, hanya 500 byte terkirim lalu sisi tulis ditutup
    cookie = _cookie(server, AKUN_ADMIN)
    hostport = urllib.parse.urlsplit(server.alamat)
    conn = http.client.HTTPConnection(hostport.hostname, hostport.port, timeout=10)

    # Act
    conn.putrequest("POST", RUTE_UNGGAH, skip_accept_encoding=True)
    for nama, nilai in _kepala_admin(cookie, ("Content-Type", MULTIPART), ("Content-Length", "1000")):
        conn.putheader(nama, nilai)
    conn.endheaders()
    conn.send(b"x" * 500)
    conn.sock.shutdown(socket.SHUT_WR)
    balasan = conn.getresponse()
    kode = balasan.status
    balasan.read()
    conn.close()

    # Assert
    assert kode == 400 and _sepi(tmp_path)


def test_token_salah_dan_lintas_origin_ditolak_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    token_salah = _unggah(server, cookie, _formulir(token="1.deadbeef"))
    lintas = _unggah(server, cookie, _formulir(token="1.deadbeef"), extra=[("Origin", "http://evil.example")])

    # Assert
    assert token_salah[0] == 403 and lintas[0] == 403
    assert _sepi(tmp_path)


@pytest.mark.parametrize("ubah, label", [
    ({"kelas": "1-2"}, "kelas"),
    ({"bank": "bank_asing"}, "bank"),
    ({"sumber": "   "}, "sumber kosong"),
    ({"sumber": "x" * 81}, "sumber panjang"),
    ({"format_lomba": "x" * 81}, "format_lomba panjang"),
    ({"format_lomba": "25\nsoal"}, "format_lomba dua baris"),
    ({"format_beda": "1"}, "format_beda lama"),
])
def test_isian_salah_400_tanpa_efek(server, tmp_path, contoh, ubah, label):
    # Arrange / Act
    cookie = _cookie(server, AKUN_ADMIN)
    kode, _isi, _h = _unggah_sah(server, cookie, **ubah)

    # Assert
    assert kode == 400, label
    assert _sepi(tmp_path)


def test_unggah_satu_pdf_simpan_privat_0600_nama_acak(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    palsu = [("OMK.exe", PDF, "image/png")]

    # Act
    kode, _isi, header = _unggah_sah(server, cookie, palsu)

    # Assert
    assert kode == 303
    assert header["location"] == "/admin/lomba?tab=bank&hasil=unggah"
    nama = _isi_folder(tmp_path)
    assert len(nama) == 1 and POLA_ID.fullmatch(nama[0])
    assert stat.S_IMODE(os.stat(_folder(tmp_path) / nama[0]).st_mode) == 0o600
    assert (_folder(tmp_path) / nama[0]).read_bytes() == PDF
    [(id_db, mime, sha, beda)] = _baris_db(tmp_path)
    assert id_db == nama[0] and mime == "application/pdf"
    assert sha == hashlib.sha256(PDF).hexdigest() and beda == 0
    assert _tidak_ada_sementara(tmp_path)


def test_unggah_tiga_berkas_pdf_png_jpg_sekaligus(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    tiga = [("a.pdf", PDF, "application/pdf"), ("b.png", PNG, "image/png"), ("c.jpg", JPG, "image/jpeg")]

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, tiga, format_lomba="25 soal · 90 menit")

    # Assert
    assert kode == 303
    assert sorted(m for _i, m, _s, _b in _baris_db(tmp_path)) == ["application/pdf", "image/jpeg", "image/png"]
    assert all(b == 1 for _i, _m, _s, b in _baris_db(tmp_path))
    assert len(_isi_folder(tmp_path)) == 3 and _tidak_ada_sementara(tmp_path)


def test_satu_berkas_tidak_sah_menggagalkan_seluruh_kiriman(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    campur = [("baik.pdf", PDF, "application/pdf"), ("jahat.exe", b"MZ" + b"\x00" * 60, "application/x-msdownload")]

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, campur)

    # Assert
    assert kode == 400
    assert _sepi(tmp_path)


def test_sha_ganda_di_db_dan_di_kiriman_ditolak_409_tanpa_tulis(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    assert _unggah_sah(server, cookie)[0] == 303
    sebelum = _baris_db(tmp_path)

    # Act
    ganda_db = _unggah_sah(server, cookie)
    ganda_kiriman = _unggah_sah(server, cookie, [("x.png", PNG, "image/png"), ("y.png", PNG, "image/png")])

    # Assert
    assert ganda_db[0] == 409 and ganda_kiriman[0] == 409
    assert _baris_db(tmp_path) == sebelum
    assert len(_isi_folder(tmp_path)) == 1


def test_semafor_sibuk_503_tanpa_sementara(server, tmp_path, contoh, monkeypatch):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    monkeypatch.setattr(unggah, "kunci_tidak_blok", lambda: False)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie)

    # Assert
    assert kode == 503
    assert _sepi(tmp_path)


def test_unduh_header_persis_dan_isi_identik(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie, [("OMK 2025 (asli).pdf", PDF, "application/pdf")])
    nama = _isi_folder(tmp_path)[0]

    # Act
    kode, isi, header = _kirim(server, "GET", f"/admin/lomba/contoh/{nama}/unduh", b"", _kepala_admin(cookie))

    # Assert
    assert kode == 200 and isi == PDF
    assert header["content-type"] == "application/pdf"
    assert header["content-disposition"] == f'attachment; filename="contoh-{nama[:8]}.pdf"'
    assert header["x-content-type-options"] == "nosniff"
    assert header["cache-control"] == "no-store, private"
    assert header["content-security-policy"] == "default-src 'none'; sandbox"
    assert header["cross-origin-resource-policy"] == "same-origin"
    assert header["referrer-policy"] == "no-referrer"
    assert header["content-length"] == str(len(PDF))


@pytest.mark.parametrize("jalur_id", ["Z" * 32, "a" * 31, "../../etc/passwd"])
def test_unduh_id_tak_sah_atau_tak_ada_404_identik(server, tmp_path, contoh, jalur_id):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _kode, acuan, _h = _kirim(server, "GET", "/admin/tidak-ada-sama-sekali", b"", _kepala_admin(cookie))

    # Act
    kode, isi, _h = _kirim(server, "GET", f"/admin/lomba/contoh/{jalur_id}/unduh", b"", _kepala_admin(cookie))

    # Assert
    assert kode == 404 and isi == acuan


def test_hapus_menghilangkan_berkas_dan_daftar_lalu_404(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie, [("<script>alert(1)</script>.pdf", PDF, "application/pdf")])
    nama = _isi_folder(tmp_path)[0]
    token = _token_form(_halaman_bank(server, cookie), f"/admin/lomba/contoh/{nama}/hapus")

    # Act
    kode, _isi, header = _kirim(server, "POST", f"/admin/lomba/contoh/{nama}/hapus",
                                urllib.parse.urlencode({"token": token}).encode(),
                                _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"),
                                              ("Content-Length", str(len(urllib.parse.urlencode({"token": token}))))))
    ulang = _kirim(server, "GET", f"/admin/lomba/contoh/{nama}/unduh", b"", _kepala_admin(cookie))[0]

    # Assert
    assert kode == 303 and header["location"] == "/admin/lomba?tab=bank&hasil=hapus"
    assert _isi_folder(tmp_path) == []
    assert _baris_db(tmp_path) and dasar.daftar() == []
    assert ulang == 404
    halaman = _halaman_bank(server, cookie)
    assert b"&lt;script&gt;" not in halaman and b"<script>alert" not in halaman


def test_hapus_tanpa_token_403_dan_id_tak_hex_404_identik(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    nama = _isi_folder(tmp_path)[0]
    tubuh = b"lain=1"
    kepala = _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"), ("Content-Length", str(len(tubuh))))

    # Act
    tanpa_token = _kirim(server, "POST", f"/admin/lomba/contoh/{nama}/hapus", tubuh, kepala)
    tak_hex = _kirim(server, "POST", "/admin/lomba/contoh/" + "Z" * 32 + "/hapus", tubuh, kepala)
    _kode, acuan, _h = _kirim(server, "GET", "/admin/tidak-ada-sama-sekali", b"", _kepala_admin(cookie))

    # Assert
    assert tanpa_token[0] == 403
    assert tak_hex[0] == 404 and tak_hex[1] == acuan
    assert len(_isi_folder(tmp_path)) == 1


def test_basic_melihat_tabel_tanpa_form_unggah_dan_hapus(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)

    # Act
    kode, isi, _h = _kirim(server, "GET", RUTE_BANK, b"", [("Authorization", _basic(*AKUN_ADMIN))])

    # Assert
    assert kode == 200 and b"action=\"/admin/lomba/contoh/unggah\"" not in isi
    assert b"/hapus\"" not in isi and b"contoh.pdf" in isi


def test_event_berid_contoh_ditolak_dan_body_baru_di_atas_batas_tetap_400(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    halaman = _kirim(server, "GET", "/admin/lomba/baru", b"", _kepala_admin(cookie))[1]
    token = _token_form(halaman, "/admin/lomba/baru")
    isian = ("token=" + token + "&id=contoh&nama=Uji&nama_pendek=Uji&tanggal=2026-12-20&kelas_min=1&kelas_maks=3"
             "&target_harian=3&durasi_latihan_menit=20&durasi_simulasi_menit=45&jumlah_isian=2&isian_simulasi=5").encode()

    # Act
    kode_id, _isi, _h = _kirim(server, "POST", "/admin/lomba/baru", isian,
                               _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"),
                                             ("Content-Length", str(len(isian)))))
    besar = b"a" * (admin_security.BATAS_FORM + 1)
    kode_besar, _isi, _h = _kirim(server, "POST", "/admin/lomba/baru", besar,
                                  _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"),
                                                ("Content-Length", str(len(besar)))))

    # Assert
    assert kode_id == 400 and kode_besar == 400


@pytest.mark.parametrize("gagal", ["terpotong", "token_salah", "berkas_tidak_sah", "sha_ganda", "galat_tulis"])
def test_semafor_dilepas_setelah_setiap_kegagalan_unggah_berikutnya_sah(server, tmp_path, contoh, monkeypatch, gagal):
    # Arrange: satu PDF sudah tersimpan agar kasus sha ganda punya pembanding
    cookie = _cookie(server, AKUN_ADMIN)
    assert _unggah_sah(server, cookie)[0] == 303

    # Act: satu kegagalan
    if gagal == "terpotong":
        hostport = urllib.parse.urlsplit(server.alamat)
        conn = http.client.HTTPConnection(hostport.hostname, hostport.port, timeout=10)
        conn.putrequest("POST", RUTE_UNGGAH, skip_accept_encoding=True)
        for nama, nilai in _kepala_admin(cookie, ("Content-Type", MULTIPART), ("Content-Length", "900")):
            conn.putheader(nama, nilai)
        conn.endheaders()
        conn.send(b"x" * 100)
        conn.sock.shutdown(socket.SHUT_WR)
        kode = conn.getresponse().status
        conn.close()
    elif gagal == "token_salah":
        kode = _unggah(server, cookie, _formulir(token="1.deadbeef"))[0]
    elif gagal == "berkas_tidak_sah":
        kode = _unggah_sah(server, cookie, [("x.pdf", b"MZ" + b"\x00" * 50, "application/pdf")])[0]
    elif gagal == "sha_ganda":
        kode = _unggah_sah(server, cookie)[0]
    else:
        with monkeypatch.context() as mp:
            mp.setattr(dasar, "simpan_banyak", _galat_tulis)
            kode = _unggah_sah(server, cookie, [("baru.png", PNG, "image/png")])[0]
    assert kode in (400, 403, 409, 503)

    # Assert: unggahan sah berikutnya langsung berhasil (bukan 503 karena semafor tertahan)
    lanjut = _unggah_sah(server, cookie, [("lanjut.jpg", JPG, "image/jpeg")])
    assert lanjut[0] == 303
    assert _tidak_ada_sementara(tmp_path)


def _galat_tulis(*_args, **_kwargs):
    import sqlite3
    raise sqlite3.OperationalError("database is locked")


def test_galat_tulis_db_menghapus_berkas_yang_sudah_diresmikan(server, tmp_path, contoh, monkeypatch):
    # Arrange: dua berkas, lalu INSERT gagal setelah keduanya sudah menjadi berkas akhir
    cookie = _cookie(server, AKUN_ADMIN)
    monkeypatch.setattr(dasar, "simpan_banyak", _galat_tulis)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, [("a.pdf", PDF, "application/pdf"), ("b.png", PNG, "image/png")])

    # Assert
    assert kode == 503
    assert _isi_folder(tmp_path) == [] and _tidak_ada_sementara(tmp_path)


def test_tenggat_total_baca_habis_400_lalu_pulih(server, tmp_path, contoh, monkeypatch):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    monkeypatch.setattr(unggah, "BATAS_TUNGGU_BODY_DETIK", 0)

    # Act
    habis = _unggah_sah(server, cookie)[0]
    monkeypatch.setattr(unggah, "BATAS_TUNGGU_BODY_DETIK", 120)
    pulih = _unggah_sah(server, cookie)[0]

    # Assert
    assert habis == 400 and pulih == 303


def test_satu_bagian_melebihi_batas_per_berkas_400_tanpa_efek(server, tmp_path, contoh, monkeypatch):
    # Arrange: batas per berkas 1000 byte; total kiriman tetap di bawah batas tubuh
    cookie = _cookie(server, AKUN_ADMIN)
    monkeypatch.setattr(B, "BATAS_BERKAS", 1000)
    besar = b"%PDF-" + b"x" * 1000 + b"\n%%EOF"

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, [("kecil.pdf", PDF, "application/pdf"),
                                                 ("besar.pdf", besar, "application/pdf")])

    # Assert
    assert kode == 400
    assert _sepi(tmp_path)


def test_fd_dan_sementara_tidak_bocor_setelah_kegagalan(server, tmp_path, contoh):
    # Arrange: satu unggahan sah dulu, lalu ukur FD proses setelah server menutup koneksi sebelumnya
    cookie = _cookie(server, AKUN_ADMIN)
    assert _unggah_sah(server, cookie)[0] == 303
    time.sleep(0.3)
    awal = _jumlah_fd()

    # Act
    for _ in range(5):
        _unggah_sah(server, cookie)                       # sha ganda -> 409
        _unggah(server, cookie, _formulir(token="1.dead"))  # token salah -> 403
    time.sleep(0.5)

    # Assert
    assert _jumlah_fd() <= awal
    assert _tidak_ada_sementara(tmp_path)


def test_lintas_origin_dengan_token_sah_tetap_403_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    token = _token_form(_halaman_bank(server, cookie), RUTE_UNGGAH)
    tubuh = _formulir(token=token)

    # Act
    kode, _isi, _h = _unggah(server, cookie, tubuh, extra=[("Origin", "http://evil.example")])

    # Assert
    assert kode == 403
    assert _sepi(tmp_path)


def test_hapus_ulang_berkas_yang_sudah_dihapus_404_identik_tanpa_catatan_baru(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    nama = _isi_folder(tmp_path)[0]
    jalur = f"/admin/lomba/contoh/{nama}/hapus"
    tubuh = urllib.parse.urlencode({"token": _token_form(_halaman_bank(server, cookie), jalur)}).encode()
    kepala = _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"), ("Content-Length", str(len(tubuh))))
    assert _kirim(server, "POST", jalur, tubuh, kepala)[0] == 303

    # Act
    kode, isi, _h = _kirim(server, "POST", jalur, tubuh, kepala)
    _k, acuan, _h2 = _kirim(server, "GET", "/admin/tidak-ada-sama-sekali", b"", _kepala_admin(cookie))

    # Assert
    assert kode == 404 and isi == acuan
    import sqlite3
    kon = sqlite3.connect(_db(tmp_path))
    try:
        assert kon.execute("SELECT COUNT(*) FROM contoh_hapus").fetchone()[0] == 1
    finally:
        kon.close()


@pytest.mark.parametrize("ukuran, harap", [(1, "1 KB"), (1024, "1 KB"), (1025, "2 KB"), (1024 * 1024, "1.0 MB"),
                                           (20 * 1024 * 1024, "20.0 MB")])
def test_ukuran_teks_kb_di_bawah_satu_mb(ukuran, harap):
    import admin_lomba_contoh_pages as halaman_contoh
    assert halaman_contoh.ukuran_teks(ukuran) == harap


def _hapus_berkas(server, cookie, nama):
    jalur = f"/admin/lomba/contoh/{nama}/hapus"
    tubuh = urllib.parse.urlencode({"token": _token_form(_halaman_bank(server, cookie), jalur)}).encode()
    kepala = _kepala_admin(cookie, ("Content-Type", "application/x-www-form-urlencoded"), ("Content-Length", str(len(tubuh))))
    return _kirim(server, "POST", jalur, tubuh, kepala)[0]


def test_unggah_ulang_berkas_yang_sudah_dihapus_diterima(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    assert _unggah_sah(server, cookie)[0] == 303
    assert _hapus_berkas(server, cookie, _isi_folder(tmp_path)[0]) == 303

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie)

    # Assert
    assert kode == 303
    assert len(_baris_db(tmp_path)) == 2 and len(dasar.daftar()) == 1
    assert len(_isi_folder(tmp_path)) == 1
    assert _unggah_sah(server, cookie)[0] == 409


@pytest.mark.parametrize("isi_db", [b"", b"bukan sqlite sama sekali" * 10], ids=["kosong", "rusak"])
def test_tab_bank_tetap_200_dengan_form_saat_db_belum_siap(server, tmp_path, contoh, isi_db):
    # Arrange
    _db(tmp_path).write_bytes(isi_db)
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    isi = _halaman_bank(server, cookie)

    # Assert
    assert b'id="bank"' in isi
    assert b'action="' + RUTE_UNGGAH.encode() + b'"' in isi
    if isi_db:
        assert b'id="contoh-berkas"' not in isi


def test_tab_bank_tanpa_berkas_db_tetap_menampilkan_form_unggah(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    isi = _halaman_bank(server, cookie)

    # Assert
    assert b'action="' + RUTE_UNGGAH.encode() + b'"' in isi
    assert not _db(tmp_path).exists()


def test_db_versi_1_unggah_503_tanpa_berkas_tersisa(server, tmp_path, contoh):
    # Arrange
    import sqlite3
    kon = sqlite3.connect(_db(tmp_path))
    kon.execute("CREATE TABLE contoh_berkas(id TEXT PRIMARY KEY, mime TEXT, sha256 TEXT UNIQUE, format_beda INTEGER)")
    kon.execute("PRAGMA user_version = 1")
    kon.commit()
    kon.close()
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie)

    # Assert
    assert kode == 503
    assert _isi_folder(tmp_path) == [] and _baris_db(tmp_path) == []


class _PenanganPutus:
    """Penangan tiruan: header dicatat, tulis body gagal seperti klien yang putus."""

    def __init__(self):
        self.status = []
        self.header = []
        self.wfile = self

    def send_response(self, kode):
        self.status.append(kode)

    def send_header(self, nama, nilai):
        self.header.append((nama, nilai))

    def end_headers(self):
        self.header.append(("--", "--"))

    def write(self, _data):
        raise BrokenPipeError("klien putus")


def test_unduh_klien_putus_setelah_header_tidak_menulis_halaman_galat(tmp_path):
    # Arrange
    import io
    import admin_lomba_contoh_http as rute
    penangan = _PenanganPutus()
    baris = {"id": "a" * 32, "mime": "application/pdf", "ukuran": len(PDF)}

    # Act
    rute._jalankan(penangan, None, lambda: rute._kirim_berkas(penangan, baris, io.BytesIO(PDF)))

    # Assert
    assert penangan.status == [200]
    assert penangan.header.count(("--", "--")) == 1


def test_db_kosong_tanpa_skema_pulih_sendiri_saat_unggah(server, tmp_path, contoh):
    # Arrange: proses mati setelah berkas DB dibuat, sebelum skema terpasang
    _db(tmp_path).write_bytes(b"")
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie)

    # Assert
    assert kode == 303
    assert len(_baris_db(tmp_path)) == 1 and len(dasar.daftar()) == 1
