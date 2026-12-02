"""Penyimpanan berkas contoh Lomba (P7g-2): magic, struktur, nama sebelum OS, folder, dan tulis atomik."""
import os
import stat

import pytest

import lomba_contoh_berkas as berkas
from lomba_contoh_berkas import BerkasContohError, NamaBerkasTidakSah

PDF = b"%PDF-1.4\n" + b"x" * 100 + b"\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0d" + b"IHDR" + b"\x00" * 21 + b"\x00" * 20
JPG = b"\xff\xd8\xff\xe0" + b"x" * 100 + b"\xff\xd9"
NAMA_SAH = "0123456789abcdef0123456789abcdef"


@pytest.fixture()
def folder_uji(tmp_path, monkeypatch):
    lokasi = tmp_path / "contoh-lomba"
    monkeypatch.setenv("OSN_DIREKTORI_CONTOH_LOMBA", str(lokasi))
    return lokasi


def _tulis(lokasi, nama, isi):
    lokasi.mkdir(parents=True, exist_ok=True)
    (lokasi / nama).write_bytes(isi)
    return lokasi / nama


def _tanpa_os(mp):
    def gagal(*_args, **_kwargs):
        raise AssertionError("OS disentuh sebelum nama divalidasi")
    for nama in ("open", "unlink", "remove", "link", "replace", "rename", "stat", "lstat", "fdopen"):
        mp.setattr(os, nama, gagal)


@pytest.mark.parametrize("isi, mime", [(PDF, "application/pdf"), (PNG, "image/png"), (JPG, "image/jpeg")])
def test_mime_dari_awal_menerima_pdf_png_dan_jpg(isi, mime):
    # Arrange: magic bytes sah di awal berkas
    awal = isi[:16]

    # Act
    hasil = berkas.mime_dari_awal(awal)

    # Assert
    assert hasil == mime


@pytest.mark.parametrize("isi", [
    b"MZ\x90\x00" + b"\x00" * 40,
    b"<!doctype html><script>x</script>",
    b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
    b"PK\x03\x04" + b"\x00" * 20,
    b"GIF89a" + b"\x00" * 20,
    b"",
])
def test_mime_dari_awal_menolak_exe_html_svg_zip_gif_dan_kosong(isi):
    # Arrange / Act
    hasil = berkas.mime_dari_awal(isi)

    # Assert
    assert hasil is None


def test_struktur_sah_png_ditolak_tanpa_chunk_ihdr(tmp_path):
    # Arrange
    tanpa_ihdr = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
    berkas_png = _tulis(tmp_path, "a.png", tanpa_ihdr)

    # Act / Assert
    assert berkas.struktur_sah(berkas_png, "image/png") is False
    assert berkas.struktur_sah(_tulis(tmp_path, "b.png", PNG), "image/png") is True


def test_struktur_sah_pdf_ditolak_tanpa_eof_di_ekor(tmp_path):
    # Arrange: PDF terpotong tanpa %%EOF
    terpotong = _tulis(tmp_path, "a.pdf", b"%PDF-1.4\n" + b"x" * 5000)

    # Act / Assert
    assert berkas.struktur_sah(terpotong, "application/pdf") is False
    assert berkas.struktur_sah(_tulis(tmp_path, "b.pdf", PDF), "application/pdf") is True


def test_struktur_sah_jpeg_ditolak_tanpa_penanda_akhir(tmp_path):
    # Arrange
    tanpa_akhir = _tulis(tmp_path, "a.jpg", b"\xff\xd8\xff\xe0" + b"x" * 100)

    # Act / Assert
    assert berkas.struktur_sah(tanpa_akhir, "image/jpeg") is False
    assert berkas.struktur_sah(_tulis(tmp_path, "b.jpg", JPG), "image/jpeg") is True


@pytest.mark.parametrize("nama", [
    "../x", "/etc/passwd", "g" * 32, "A" * 32, "f" * 31, "f" * 33, "0123456789abcdef0123456789abcde\x00",
    "../" + "0" * 29, "0123456789abcdef0123456789abcdeg",
])
def test_nama_tidak_sah_ditolak_sebelum_os_disentuh(tmp_path, monkeypatch, nama):
    # Arrange: setiap pemanggilan OS gagal dengan assert; patch dibatasi blok ini agar teardown tmp_path aman
    with monkeypatch.context() as mp:
        _tanpa_os(mp)

        # Act / Assert
        with pytest.raises(NamaBerkasTidakSah):
            berkas.jalur(nama, tmp_path)
        with pytest.raises(NamaBerkasTidakSah):
            berkas.buka_baca(nama, tmp_path)
        with pytest.raises(NamaBerkasTidakSah):
            berkas.hapus(nama, tmp_path)


def test_symlink_bernama_sah_di_folder_tidak_diikuti(tmp_path, folder_uji):
    # Arrange: symlink bernama 32 hex menunjuk ke berkas di luar folder
    folder_uji.mkdir(mode=0o700)
    rahasia = _tulis(tmp_path, "rahasia.txt", b"rahasia")
    os.symlink(rahasia, folder_uji / NAMA_SAH)

    # Act / Assert
    with pytest.raises(OSError):
        berkas.buka_baca(NAMA_SAH, folder_uji)


def test_pastikan_folder_0700_dan_perketat_izin_longgar(folder_uji):
    # Arrange
    folder_uji.mkdir(mode=0o755)

    # Act
    hasil = berkas.pastikan_folder(folder_uji)

    # Assert
    assert hasil == folder_uji
    assert stat.S_IMODE(os.stat(folder_uji).st_mode) == 0o700


def test_pastikan_folder_menolak_symlink(tmp_path):
    # Arrange
    asli = tmp_path / "asli"
    asli.mkdir()
    tautan = tmp_path / "tautan"
    os.symlink(asli, tautan)

    # Act / Assert
    with pytest.raises(BerkasContohError):
        berkas.pastikan_folder(tautan)


def test_buat_sementara_berkas_0600_dan_tidak_menimpa(tmp_path):
    # Arrange
    folder = berkas.pastikan_folder(tmp_path / "f")

    # Act
    fd, sementara = berkas.buat_sementara(folder)
    os.close(fd)

    # Assert
    assert sementara.name.startswith(".tmp-") and len(sementara.name) == len(".tmp-") + 32
    assert stat.S_IMODE(os.stat(sementara).st_mode) == 0o600


def test_resmikan_memberi_nama_32_hex_dan_menghapus_sementara(tmp_path):
    # Arrange
    folder = berkas.pastikan_folder(tmp_path / "f")
    fd, sementara = berkas.buat_sementara(folder)
    os.write(fd, PDF)
    os.close(fd)

    # Act
    nama = berkas.resmikan(sementara, folder)

    # Assert
    assert berkas.POLA_NAMA.fullmatch(nama)
    assert not sementara.exists()
    assert (folder / nama).read_bytes() == PDF
    assert stat.S_IMODE(os.stat(folder / nama).st_mode) == 0o600


def test_resmikan_mencoba_lagi_saat_nama_bentrok(tmp_path, monkeypatch):
    # Arrange: dua nama pertama sudah dipakai
    folder = berkas.pastikan_folder(tmp_path / "f")
    fd, sementara = berkas.buat_sementara(folder)
    os.close(fd)
    deret = iter(["1" * 32, "2" * 32, "3" * 32])
    _tulis(folder, "1" * 32, b"lama")
    _tulis(folder, "2" * 32, b"lama")
    monkeypatch.setattr(berkas.secrets, "token_hex", lambda _n: next(deret))

    # Act
    nama = berkas.resmikan(sementara, folder)

    # Assert
    assert nama == "3" * 32
    assert (folder / ("1" * 32)).read_bytes() == b"lama"


def test_resmikan_gagal_setelah_tiga_bentrok(tmp_path, monkeypatch):
    # Arrange: ketiga nama yang diberikan sudah dipakai
    folder = berkas.pastikan_folder(tmp_path / "f")
    fd, sementara = berkas.buat_sementara(folder)
    os.close(fd)
    nama_bentrok = ["1" * 32, "2" * 32, "3" * 32]
    for nama in nama_bentrok:
        _tulis(folder, nama, b"lama")
    antrean = iter(nama_bentrok)
    monkeypatch.setattr(berkas.secrets, "token_hex", lambda _n: next(antrean))

    # Act / Assert
    with pytest.raises(BerkasContohError):
        berkas.resmikan(sementara, folder)


def test_hapus_idempoten(tmp_path):
    # Arrange
    folder = berkas.pastikan_folder(tmp_path / "f")
    _tulis(folder, NAMA_SAH, PDF)

    # Act / Assert
    assert berkas.hapus(NAMA_SAH, folder) is True
    assert berkas.hapus(NAMA_SAH, folder) is False


def test_sapu_sementara_hanya_menghapus_tmp_lama(tmp_path):
    # Arrange
    folder = berkas.pastikan_folder(tmp_path / "f")
    tmp_lama = _tulis(folder, ".tmp-" + "a" * 32, b"x")
    tmp_baru = _tulis(folder, ".tmp-" + "b" * 32, b"x")
    lain_lama = _tulis(folder, "catatan.txt", b"x")
    os.utime(tmp_lama, (1, 1))
    os.utime(lain_lama, (1, 1))

    # Act
    dihapus = berkas.sapu_sementara(folder, umur_detik=3600)

    # Assert
    assert dihapus == 1
    assert not tmp_lama.exists()
    assert tmp_baru.exists() and lain_lama.exists()


def test_galat_berkas_tidak_memuat_path(tmp_path):
    # Arrange / Act
    with pytest.raises(NamaBerkasTidakSah) as galat:
        berkas.jalur("../rahasia", tmp_path)

    # Assert
    assert str(tmp_path) not in str(galat.value)
