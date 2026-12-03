"""Unggah contoh Lomba (P7g-2), unit: parser multipart sempit, tulis tubuh terbatas, salin per berkas, semafor, FD."""
import hashlib
import io
import os
import socket
import tempfile

import pytest

import lomba_contoh_bentuk as B
import lomba_contoh_berkas as berkas
import lomba_contoh_unggah as unggah
from lomba_contoh_unggah import TubuhTerpotong, UnggahTidakSah

BATAS = b"BATASUJI"
PDF = b"%PDF-1.4\n" + b"x" * 200 + b"\n%%EOF\n"


def _skalar(nama, nilai):
    return ('Content-Disposition: form-data; name="%s"' % nama).encode(), nilai.encode()


def _berkas(nama_file, isi, tipe=b"application/octet-stream"):
    kepala = ('Content-Disposition: form-data; name="berkas"; filename="%s"' % nama_file).encode()
    return kepala + b"\r\nContent-Type: " + tipe, isi


def _multi(bagian, boundary=BATAS):
    isi = b""
    for kepala, badan in bagian:
        isi += b"--" + boundary + b"\r\n" + kepala + b"\r\n\r\n" + badan + b"\r\n"
    return isi + b"--" + boundary + b"--\r\n"


def _form_sah(berkas_isi=(("contoh.pdf", PDF),), **ubah):
    isian = {"token": "tok", "sumber": "OSN 2025", "kelas": "3-4", "bank": "lomba_level_1"}
    isian.update(ubah)
    bagian = [_skalar(k, v) for k, v in isian.items() if v is not None]
    bagian += [_berkas(nama, isi) for nama, isi in berkas_isi]
    return _multi(bagian)


def _jumlah_fd():
    return len(os.listdir("/dev/fd"))


def _soket_palsu(timeout=15.0):
    class Soket:
        def __init__(self):
            self.timeout = timeout
            self.riwayat = []

        def gettimeout(self):
            return self.timeout

        def settimeout(self, nilai):
            self.timeout = nilai
            self.riwayat.append(nilai)
    return Soket()


def test_urai_form_sah_mengembalikan_offset_berkas_tanpa_menyalin():
    # Arrange
    tubuh = _form_sah()

    # Act
    form = unggah.urai(tubuh, "BATASUJI")

    # Assert
    assert (form.token, form.sumber, form.kelas, form.bank) == ("tok", "OSN 2025", "3-4", "lomba_level_1")
    assert form.format_lomba is None
    assert len(form.berkas) == 1
    assert tubuh[form.berkas[0].awal:form.berkas[0].akhir] == PDF
    assert form.berkas[0].nama_tampil == b"contoh.pdf"


def test_urai_format_lomba_dibaca_sebagai_teks_dan_kosong_tetap_teks_kosong():
    # Arrange
    dengan_teks = _multi([_skalar("token", "t"), _skalar("sumber", "s"), _skalar("kelas", "5-6"),
                          _skalar("bank", "lomba_level_1"), _skalar("format_lomba", "25 soal · 90 menit · ada isian"),
                          _berkas("a.pdf", PDF)])

    # Act
    form = unggah.urai(dengan_teks, "BATASUJI")

    # Assert
    assert form.format_lomba == "25 soal · 90 menit · ada isian"
    assert unggah.urai(_form_sah(format_lomba=""), "BATASUJI").format_lomba == ""


def test_urai_enam_berkas_dengan_field_browser_menyebut_batas_berkas():
    # Arrange: browser selalu mengirim bank_baru dan format_lomba, meski kosong
    tubuh = _form_sah(berkas_isi=[("a.pdf", PDF)] * 10, bank_baru="", format_lomba="")

    # Act / Assert
    with pytest.raises(unggah.BerkasTerlaluBanyak):
        unggah.urai(tubuh, "BATASUJI")


def test_urai_menerima_lima_berkas_dan_menolak_enam():
    # Arrange
    lima = [("a.pdf", PDF)] * 5
    enam = [("a.pdf", PDF)] * 6

    # Act / Assert
    assert len(unggah.urai(_form_sah(berkas_isi=lima), "BATASUJI").berkas) == 5
    with pytest.raises(unggah.BerkasTerlaluBanyak):
        unggah.urai(_form_sah(berkas_isi=enam), "BATASUJI")


def test_bagian_melewati_batas_keamanan_ditolak_sebagai_bentuk_bukan_jumlah_berkas():
    # Arrange: 65 bagian berkas; batas keamanan jumlah bagian harus mendahului pengecekan jumlah berkas
    tubuh = _enam_puluh_lima_bagian()

    # Act / Assert
    with pytest.raises(UnggahTidakSah) as galat:
        unggah.urai(tubuh, "BATASUJI")
    assert type(galat.value) is UnggahTidakSah


def _tanpa_token_ganda():
    return _multi([_skalar("token", "a"), _skalar("token", "b"), _skalar("sumber", "s"),
                   _skalar("kelas", "3-4"), _skalar("bank", "b"), _berkas("a.pdf", PDF)])


def _header_terlalu_panjang():
    kepala = b'Content-Disposition: form-data; name="token"' + b"X" * 1100
    return _multi([(kepala, b"t"), _skalar("sumber", "s"), _skalar("kelas", "3-4"),
                   _skalar("bank", "b"), _berkas("a.pdf", PDF)])


def _berkas_tanpa_filename():
    return _multi([_skalar("token", "t"), _skalar("sumber", "s"), _skalar("kelas", "3-4"), _skalar("bank", "b"),
                   (b'Content-Disposition: form-data; name="berkas"', PDF)])


def _token_hilang():
    return _multi([_skalar("sumber", "s"), _skalar("kelas", "3-4"), _skalar("bank", "b"), _berkas("a.pdf", PDF)])


def _filename_pada_skalar():
    kepala = b'Content-Disposition: form-data; name="token"; filename="x"'
    return _multi([(kepala, b"t"), _skalar("sumber", "s"), _skalar("kelas", "3-4"), _skalar("bank", "b"),
                   _berkas("a.pdf", PDF)])


def _header_asing():
    kepala = b'Content-Disposition: form-data; name="token"\r\nX-Asing: 1'
    return _multi([(kepala, b"t"), _skalar("sumber", "s"), _skalar("kelas", "3-4"), _skalar("bank", "b"),
                   _berkas("a.pdf", PDF)])


def _nilai_bukan_utf8():
    return _multi([_skalar("token", "t"), _skalar("sumber", "s"), _skalar("kelas", "3-4"),
                   (b'Content-Disposition: form-data; name="bank"', b"\xff\xfe"), _berkas("a.pdf", PDF)])


def _enam_puluh_lima_bagian():
    return _multi([_berkas("a%d.pdf" % i, PDF) for i in range(65)])


KASUS_TOLAK = [
    ("token ganda", _tanpa_token_ganda),
    ("field asing", lambda: _form_sah(foto="x")),
    ("tanpa penutup", lambda: _form_sah()[:-len(b"--BATASUJI--\r\n")]),
    ("epilog", lambda: _form_sah() + b"sampah"),
    ("preamble", lambda: b"sampah" + _form_sah()),
    ("header lebih dari 1024 byte", _header_terlalu_panjang),
    ("berkas tanpa filename", _berkas_tanpa_filename),
    ("token hilang", _token_hilang),
    ("filename pada skalar", _filename_pada_skalar),
    ("format_beda lama diganti format_lomba", lambda: _form_sah(format_beda="1")),
    ("bagian lebih dari enam puluh empat", _enam_puluh_lima_bagian),
    ("header asing", _header_asing),
    ("nilai bukan UTF-8", _nilai_bukan_utf8),
]


@pytest.mark.parametrize("nama_kasus, bentuk", KASUS_TOLAK, ids=[k[0] for k in KASUS_TOLAK])
def test_urai_menolak_bentuk_di_luar_parser_sempit(nama_kasus, bentuk):
    # Arrange
    tubuh = bentuk()

    # Act / Assert
    with pytest.raises(UnggahTidakSah):
        unggah.urai(tubuh, "BATASUJI")


@pytest.mark.parametrize("tipe, hasil", [
    ("multipart/form-data; boundary=BATAS1", "BATAS1"),
    ('multipart/form-data; boundary="ab c"', None),
    ("application/x-www-form-urlencoded", None),
    ("", None),
])
def test_boundary_dari_content_type(tipe, hasil):
    # Arrange / Act / Assert
    assert unggah.boundary_dari(tipe) == hasil


def test_tulis_tubuh_menyalin_tepat_panjang_dan_fsync(tmp_path):
    # Arrange
    isi = b"abc" * 50000
    fd, lokasi = tempfile.mkstemp(dir=tmp_path)

    # Act
    try:
        tertulis = unggah.tulis_tubuh(io.BytesIO(isi), len(isi), fd)
    finally:
        os.close(fd)

    # Assert
    assert tertulis == len(isi)
    with open(lokasi, "rb") as f:
        assert f.read() == isi


def test_tulis_tubuh_kurang_dari_content_length_menjadi_terpotong(tmp_path):
    # Arrange
    fd, _lokasi = tempfile.mkstemp(dir=tmp_path)

    # Act / Assert
    try:
        with pytest.raises(TubuhTerpotong):
            unggah.tulis_tubuh(io.BytesIO(b"x" * 500), 1000, fd)
    finally:
        os.close(fd)


def test_tulis_tubuh_galat_soket_menjadi_terpotong(tmp_path):
    # Arrange
    class RfileRusak:
        def read1(self, _n):
            raise socket.timeout("habis")
    fd, _lokasi = tempfile.mkstemp(dir=tmp_path)

    # Act / Assert
    try:
        with pytest.raises(TubuhTerpotong):
            unggah.tulis_tubuh(RfileRusak(), 10, fd)
    finally:
        os.close(fd)


def test_tulis_tubuh_melewati_waktu_total_menjadi_terpotong_dan_timeout_dipulihkan(tmp_path, monkeypatch):
    # Arrange: waktu total nol, jadi habis sebelum potongan pertama
    soket = _soket_palsu()
    monkeypatch.setattr(unggah, "BATAS_TUNGGU_BODY_DETIK", 0)
    fd, _lokasi = tempfile.mkstemp(dir=tmp_path)

    # Act / Assert
    try:
        with pytest.raises(TubuhTerpotong):
            unggah.tulis_tubuh(io.BytesIO(b"x" * 10), 10, fd, soket=soket)
    finally:
        os.close(fd)
    assert soket.timeout == 15.0


def test_tulis_tubuh_membatasi_timeout_per_potongan_lalu_memulihkan(tmp_path):
    # Arrange
    soket = _soket_palsu()
    fd, _lokasi = tempfile.mkstemp(dir=tmp_path)

    # Act
    try:
        unggah.tulis_tubuh(io.BytesIO(b"x" * 10), 10, fd, soket=soket)
    finally:
        os.close(fd)

    # Assert
    assert soket.riwayat[0] <= unggah.BATAS_TIMEOUT_POTONGAN_DETIK
    assert soket.timeout == 15.0


@pytest.mark.parametrize("mentah, hasil", [
    (b"../../etc/OMK 2025.pdf", "OMK 2025.pdf"),
    (b"C:\\dir\\contoh.png", "contoh.png"),
    ("nama\x00\x07 bersih.pdf".encode(), "nama bersih.pdf"),
    (b"", "contoh"),
    (b"   ", "contoh"),
    (b"a" * 150, "a" * 100),
    (b"\xff\xfe.jpg", "\N{REPLACEMENT CHARACTER}\N{REPLACEMENT CHARACTER}.jpg"),
])
def test_bersihkan_nama_tampil(mentah, hasil):
    # Arrange / Act / Assert
    assert unggah.bersihkan_nama_tampil(mentah) == hasil


def test_salin_berkas_sah_menghitung_sha_dan_mime(tmp_path):
    # Arrange
    tubuh = _form_sah()
    b = unggah.urai(tubuh, "BATASUJI").berkas[0]
    folder = berkas.pastikan_folder(tmp_path / "f")

    # Act
    hasil = unggah.salin_berkas(tubuh, b.awal, b.akhir, folder)

    # Assert
    assert hasil.mime == "application/pdf"
    assert hasil.ukuran == len(PDF)
    assert hasil.sha256 == hashlib.sha256(PDF).hexdigest()
    assert hasil.sementara.read_bytes() == PDF


def test_salin_berkas_melebihi_batas_per_berkas_ditolak_tanpa_sisa(tmp_path, monkeypatch):
    # Arrange: satu berkas melewati batas, sedangkan total kiriman masih di bawah batas tubuh
    monkeypatch.setattr(B, "BATAS_BERKAS", 1000)
    besar = b"%PDF-" + b"x" * 1000 + b"\n%%EOF"
    tubuh = _form_sah(berkas_isi=[("besar.pdf", besar)])
    b = unggah.urai(tubuh, "BATASUJI").berkas[0]
    folder = berkas.pastikan_folder(tmp_path / "f")

    # Act / Assert
    with pytest.raises(berkas.BerkasTidakSah):
        unggah.salin_berkas(tubuh, b.awal, b.akhir, folder)
    assert os.listdir(folder) == []


@pytest.mark.parametrize("isi", [
    b"MZ" + b"\x00" * 100,
    b"%PDF-1.4\n" + b"x" * 100,
    b"\x89PNG\r\n\x1a\n" + b"\x00" * 40,
])
def test_salin_berkas_tidak_sah_tidak_meninggalkan_sementara(tmp_path, isi):
    # Arrange
    tubuh = _form_sah(berkas_isi=[("x.bin", isi)])
    b = unggah.urai(tubuh, "BATASUJI").berkas[0]
    folder = berkas.pastikan_folder(tmp_path / "f")

    # Act / Assert
    with pytest.raises(berkas.BerkasTidakSah):
        unggah.salin_berkas(tubuh, b.awal, b.akhir, folder)
    assert os.listdir(folder) == []


def test_urai_berkas_sementara_kosong_ditolak(tmp_path):
    # Arrange
    kosong = tmp_path / "kosong.tmp"
    kosong.write_bytes(b"")

    # Act / Assert
    with pytest.raises(UnggahTidakSah):
        unggah.urai_berkas_sementara(kosong, "BATASUJI")


def test_urai_gagal_tidak_membocorkan_fd(tmp_path):
    # Arrange: berkas sementara dengan bentuk rusak
    rusak = tmp_path / "rusak.tmp"
    rusak.write_bytes(b"bukan multipart sama sekali" * 20)
    sebelum = _jumlah_fd()

    # Act
    for _ in range(20):
        with pytest.raises(UnggahTidakSah):
            unggah.urai_berkas_sementara(rusak, "BATASUJI")

    # Assert
    assert _jumlah_fd() == sebelum


def test_semafor_unggahan_satu_per_satu():
    # Arrange
    pertama = unggah.kunci_tidak_blok()
    try:
        # Act
        kedua = unggah.kunci_tidak_blok()

        # Assert
        assert pertama is True and kedua is False
    finally:
        if pertama:
            unggah.lepas_kunci()
    assert unggah.kunci_tidak_blok() is True
    unggah.lepas_kunci()
