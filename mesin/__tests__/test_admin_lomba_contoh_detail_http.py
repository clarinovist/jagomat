"""Detail pemetaan contoh soal Lomba (P7g-3b) lewat HTTP nyata: gerbang, token, alur, dan bank draf."""
import re
import sqlite3
import urllib.parse

import pytest

import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta
import lomba_contoh_unggah as unggah
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_MURID, server  # noqa: F401
from http_test_kit import _basic
from test_admin_lomba_contoh_http import (  # noqa: F401
    JPG, PDF, RUTE_UNGGAH, _cookie, _db, _folder, _formulir, _halaman_bank, _kepala_admin,
    _kirim, _token_form, _unggah, _unggah_sah, contoh)

RUTE = "/admin/lomba/contoh"
RUTE_BARU = "/admin/lomba/baru"
TIDAK_ADA = "/admin/tidak-ada-sama-sekali"
JENIS = peta.katalog_jenis()[0][0]
FORM_URLENCODED = ("Content-Type", "application/x-www-form-urlencoded")
BATAS = "BATASPARSER"


def _id_pertama():
    return dasar.daftar()[0]["id"]


def _teks(isi):
    return isi.decode("utf-8")


def _tab(server, cookie):
    return _teks(_halaman_bank(server, cookie))


def _hitung(tmp_path, tabel):
    lokasi = _db(tmp_path)
    if not lokasi.exists():
        return 0
    kon = sqlite3.connect(lokasi)
    try:
        return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]
    finally:
        kon.close()


def _acuan(server, cookie):
    return _teks(_kirim(server, "GET", TIDAK_ADA, b"", _kepala_admin(cookie))[1])


def _detail(server, cookie, berkas_id, query=""):
    kode, isi, h = _kirim(server, "GET", "%s/%s%s" % (RUTE, berkas_id, query), b"", _kepala_admin(cookie))
    return kode, _teks(isi), h


def _form(server, cookie, berkas_id, aksi):
    isi = _kirim(server, "GET", "%s/%s" % (RUTE, berkas_id), b"", _kepala_admin(cookie))[1]
    return _token_form(isi, "%s/%s/%s" % (RUTE, berkas_id, aksi))


def _post(server, kepala, jalur, fields, origin=None):
    tubuh = urllib.parse.urlencode(fields, doseq=True).encode()
    tambahan = [FORM_URLENCODED, ("Content-Length", str(len(tubuh)))]
    if origin is not None:
        tambahan.append(("Origin", origin))
    return _kirim(server, "POST", jalur, tubuh, list(kepala) + tambahan)


def _baris(*barisan):
    """Isian form pemetaan dari daftar baris (dict nomor/ringkas/topik/status/jenis); indeks mengikuti urutan."""
    isian = {}
    for indeks, satu in enumerate(barisan):
        isian.update({
            "nomor_%d" % indeks: str(satu.get("nomor", "")), "ringkas_%d" % indeks: satu.get("ringkas", ""),
            "topik_%d" % indeks: satu.get("topik", ""), "status_%d" % indeks: satu.get("status", ""),
            "jenis_%d" % indeks: satu.get("jenis", ""),
        })
    return isian


def _pemetaan(server, cookie, berkas_id, *barisan, token=None):
    token = token or _form(server, cookie, berkas_id, "pemetaan")
    return _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas_id),
                 {"token": token, **_baris(*barisan)})


def _kirim_ke_pemilik(server, cookie, berkas_id):
    token = _form(server, cookie, berkas_id, "kirim")
    return _post(server, _kepala_admin(cookie), "%s/%s/kirim" % (RUTE, berkas_id), {"token": token})


def _multipart(bagian):
    tubuh = b""
    for kepala, isi in bagian:
        tubuh += b"--" + BATAS.encode() + b"\r\n" + kepala.encode() + b"\r\n\r\n" + isi + b"\r\n"
    return tubuh + b"--" + BATAS.encode() + b"--\r\n"


def _bagian_teks(nama, nilai):
    return ('Content-Disposition: form-data; name="%s"' % nama, nilai.encode())


BERKAS_PDF_UJI = ('Content-Disposition: form-data; name="berkas"; filename="uji.pdf"\r\nContent-Type: application/pdf', PDF)


def test_detail_pengelola_menampilkan_info_form_dan_status_belum_dipetakan(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    kode, isi, _h = _detail(server, cookie, berkas)

    # Assert
    assert kode == 200
    assert "OSN 2025" in isi and "Belum dipetakan" in isi
    assert 'action="%s/%s/pemetaan"' % (RUTE, berkas) in isi
    assert 'action="%s/%s/kirim"' % (RUTE, berkas) not in isi


@pytest.mark.parametrize("pemohon", [None, AKUN_A, AKUN_MURID], ids=["anonim", "guru", "murid"])
def test_non_pengelola_dapat_404_identik_tanpa_efek(server, tmp_path, contoh, pemohon):
    # Arrange
    cookie_admin = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie_admin)
    berkas = _id_pertama()
    acuan = _acuan(server, cookie_admin)
    kepala = [] if pemohon is None else _kepala_admin(_cookie(server, pemohon))

    # Act
    kode, isi, _h = _kirim(server, "GET", "%s/%s" % (RUTE, berkas), b"", kepala)
    isi = _teks(isi)

    # Assert
    assert kode == 404 and isi == acuan
    assert _hitung(tmp_path, "pemetaan") == 0


def test_sakelar_mati_404_identik_dan_tanpa_menyentuh_db(server, tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv(B.ENV_FOLDER, str(_folder(tmp_path)))
    monkeypatch.setenv(B.ENV_DB, str(_db(tmp_path)))
    cookie = _cookie(server, AKUN_ADMIN)
    acuan = _acuan(server, cookie)

    # Act
    kode, isi, _h = _detail(server, cookie, "a" * 32)

    # Assert
    assert kode == 404 and isi == acuan
    assert not _db(tmp_path).exists()


@pytest.mark.parametrize("berkas_id", ["XYZ", "A" * 32, "a" * 31, "c" * 32], ids=["cacat", "huruf-besar", "pendek", "tak-ada"])
def test_id_cacat_atau_tak_ada_404_identik(server, tmp_path, contoh, berkas_id):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    acuan = _acuan(server, cookie)

    # Act
    kode, isi, _h = _detail(server, cookie, berkas_id)

    # Assert
    assert kode == 404 and isi == acuan


@pytest.mark.parametrize("query", ["?hasil=abc", "?x=1"], ids=["hasil-asing", "kunci-asing"])
def test_query_tak_dikenal_404_identik(server, tmp_path, contoh, query):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    acuan = _acuan(server, cookie)

    # Act
    kode, isi, _h = _detail(server, cookie, berkas, query)

    # Assert
    assert kode == 404 and isi == acuan


def test_hasil_pemetaan_menampilkan_umpan_balik(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    kode, isi, _h = _detail(server, cookie, berkas, "?hasil=pemetaan")

    # Assert
    assert kode == 200 and "Pemetaan tersimpan." in isi


def test_basic_baca_saja_dan_tulis_403_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    basic = [("Authorization", _basic(*AKUN_ADMIN))]
    token = _form(server, cookie, berkas, "pemetaan")

    # Act
    kode, isi, _h = _kirim(server, "GET", "%s/%s" % (RUTE, berkas), b"", basic)
    isi = _teks(isi)
    tulis = _post(server, basic, "%s/%s/pemetaan" % (RUTE, berkas), {"token": token, **_baris({"nomor": 1, "ringkas": "x", "status": "baru"})})

    # Assert
    assert kode == 200
    assert 'action="%s/%s/pemetaan"' % (RUTE, berkas) not in isi
    assert 'action="%s/%s/putusan"' % (RUTE, berkas) not in isi
    assert tulis[0] == 403
    assert _hitung(tmp_path, "pemetaan") == 0


def test_token_salah_dan_lintas_origin_403_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    token = _form(server, cookie, berkas, "pemetaan")
    barisan = _baris({"nomor": 1, "ringkas": "Soal uji", "status": "baru"})

    # Act
    token_salah = _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas), {"token": "salah", **barisan})
    lintas = _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas), {"token": token, **barisan},
                   origin="https://situs-luar.example")

    # Assert
    assert token_salah[0] == 403 and lintas[0] == 403
    assert _hitung(tmp_path, "pemetaan") == 0


def test_alur_penuh_pemetaan_kirim_putusan_sampai_sudah_diputus(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    simpan = _pemetaan(server, cookie, berkas,
                       {"nomor": 1, "ringkas": "Soal A", "topik": "bilangan", "status": "ada", "jenis": JENIS},
                       {"nomor": 2, "ringkas": "Soal B", "topik": "operasi", "status": "baru"},
                       {"nomor": 3, "ringkas": "Soal C", "topik": "bangun", "status": "varian", "jenis": JENIS})
    saat_perlu_kirim = _detail(server, cookie, berkas)[1]
    kirim = _kirim_ke_pemilik(server, cookie, berkas)
    saat_menunggu = _detail(server, cookie, berkas)[1]
    putusan = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                    {"token": _form(server, cookie, berkas, "putusan"), "putusan_2": "buat", "putusan_3": "tidak"})
    saat_diputus = _detail(server, cookie, berkas)[1]
    tab = _tab(server, cookie)

    # Assert
    assert simpan[0] == 303 and "hasil=pemetaan" in simpan[2]["location"]
    assert "Perlu dikirim" in saat_perlu_kirim
    assert kirim[0] == 303
    assert "Menunggu Pemilik" in saat_menunggu
    assert putusan[0] == 303
    assert "Sudah diputus" in saat_diputus
    assert "1 disetujui untuk dibuat" in tab


@pytest.mark.parametrize("barisan", [
    [{"nomor": 1, "ringkas": "x", "status": "ada", "jenis": "bukan_jenis_katalog"}],
    [{"nomor": 1, "ringkas": "x", "status": "asing"}],
    [{"nomor": 1, "ringkas": "x", "status": "baru", "jenis": JENIS}],
    [{"nomor": 1, "ringkas": "x", "status": "ada"}],
    [{"nomor": 1, "ringkas": "x", "status": "baru", "topik": "topik_asing"}],
    [{"nomor": 1}],
    [{"nomor": 1, "ringkas": "x", "status": "baru"}, {"nomor": 1, "ringkas": "y", "status": "baru"}],
    [{"nomor": 0, "ringkas": "x", "status": "baru"}],
    [{"nomor": 201, "ringkas": "x", "status": "baru"}],
    [{"nomor": "abc", "ringkas": "x", "status": "baru"}],
    [{"nomor": 1, "ringkas": "x" * (B.MAKS_RINGKAS_PETA + 1), "status": "baru"}],
    [{"nomor": 1, "ringkas": "   ", "status": "baru"}],
    [{}],
], ids=["jenis-luar-katalog", "status-asing", "baru-berjenis", "ada-tanpa-jenis", "topik-asing", "baris-sebagian",
        "nomor-ganda", "nomor-nol", "nomor-201", "nomor-huruf", "ringkas-kepanjangan", "ringkas-kosong", "semua-kosong"])
def test_pemetaan_isian_tidak_sah_400_tanpa_baris(server, tmp_path, contoh, barisan):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    kode, _isi, _h = _pemetaan(server, cookie, berkas, *barisan)

    # Assert
    assert kode == 400
    assert _hitung(tmp_path, "pemetaan") == 0


def test_pemetaan_field_asing_dan_indeks_di_luar_batas_400_tanpa_baris(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    token = _form(server, cookie, berkas, "pemetaan")

    # Act
    asing = _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas), {"token": token, "foo": "1"})
    luar = _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas),
                 {"token": token, "nomor_%d" % B.MAKS_BARIS_FORM: "1", "ringkas_%d" % B.MAKS_BARIS_FORM: "x",
                  "status_%d" % B.MAKS_BARIS_FORM: "baru"})

    # Assert
    assert asing[0] == 400 and luar[0] == 400
    assert _hitung(tmp_path, "pemetaan") == 0


def test_putusan_untuk_baris_belum_dikirim_atau_diubah_setelah_kirim_400_tanpa_tulis(server, tmp_path, contoh):
    # Arrange: nomor 1 dan 2 terkirim; nomor 2 lalu diubah (belum terkirim) dan nomor 3 baru ditambah
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan(server, cookie, berkas, {"nomor": 1, "ringkas": "Soal A", "status": "baru"},
              {"nomor": 2, "ringkas": "Soal B", "status": "baru"})
    _kirim_ke_pemilik(server, cookie, berkas)
    _pemetaan(server, cookie, berkas, {"nomor": 2, "ringkas": "Versi baru", "status": "baru"},
              {"nomor": 3, "ringkas": "Soal C", "status": "varian", "jenis": JENIS})
    token = _form(server, cookie, berkas, "putusan")

    # Act
    campuran = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                     {"token": token, "putusan_1": "buat", "putusan_2": "buat", "putusan_3": "tidak"})
    diubah_saja = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                        {"token": token, "putusan_2": "buat"})

    # Assert
    assert campuran[0] == 400 and diubah_saja[0] == 400
    assert _hitung(tmp_path, "putusan") == 0


def test_berkas_dihapus_404_identik_dan_pemetaan_tanpa_efek(server, tmp_path, contoh):
    # Arrange: token diambil saat berkas masih aktif, lalu berkas dihapus
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    token = _form(server, cookie, berkas, "pemetaan")
    acuan = _acuan(server, cookie)
    token_hapus = _token_form(_halaman_bank(server, cookie), "%s/%s/hapus" % (RUTE, berkas))
    hapus = _post(server, _kepala_admin(cookie), "%s/%s/hapus" % (RUTE, berkas), {"token": token_hapus})

    # Act
    detail = _detail(server, cookie, berkas)
    tulis = _post(server, _kepala_admin(cookie), "%s/%s/pemetaan" % (RUTE, berkas),
                  {"token": token, **_baris({"nomor": 1, "ringkas": "Soal uji", "status": "baru"})})

    # Assert
    assert hapus[0] == 303
    assert detail[0] == 404 and detail[1] == acuan
    assert tulis[0] == 404 and _teks(tulis[1]) == acuan
    assert _hitung(tmp_path, "pemetaan") == 0


def test_ringkas_berisi_skrip_di_escape(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    simpan = _pemetaan(server, cookie, berkas, {"nomor": 1, "ringkas": "<script>alert(1)</script>", "status": "baru"})
    isi = _detail(server, cookie, berkas)[1]

    # Assert
    assert simpan[0] == 303
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in isi
    assert "<script>alert(1)</script>" not in isi


def test_status_berkas_dan_tautan_petakan_tampil_di_tab(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()

    # Act
    tab = _tab(server, cookie)

    # Assert
    assert 'href="%s/%s"' % (RUTE, berkas) in tab
    assert "Petakan" in tab and "Belum dipetakan" in tab


def test_bank_baru_dari_unggah_tampil_di_tab_dan_tidak_di_form_event(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    token = _token_form(_halaman_bank(server, cookie), RUTE_UNGGAH)

    # Act
    kode, _isi, _h = _unggah(server, cookie, _formulir(token=token, bank="baru", bank_baru="Olimpiade Matematika Kota 2027"))
    tab = _tab(server, cookie)
    form_event = _teks(_kirim(server, "GET", RUTE_BARU, b"", _kepala_admin(cookie))[1])

    # Assert
    draf = dasar.daftar_draf()
    assert kode == 303
    assert len(draf) == 1 and draf[0]["nama"] == "Olimpiade Matematika Kota 2027"
    assert [b["bank_tujuan"] for b in dasar.daftar()] == [draf[0]["id"]]
    assert "Olimpiade Matematika Kota 2027" in tab
    assert "Disusun dari 1 unggahan contoh" in tab and "0 tercakup dari 0 contoh soal" in tab
    assert "Olimpiade Matematika Kota 2027" not in form_event


def test_bank_baru_tidak_sah_ditolak_tanpa_berkas_dan_draf(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie, bank="baru", bank_baru="Olimpiade Kota")

    # Act
    ganda = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank="baru", bank_baru="olimpiade kota")
    kosong = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank="baru", bank_baru="")
    nama_kode = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank="baru", bank_baru="Lomba Level 1")
    bukan_baru = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank="lomba_level_1", bank_baru="Nama")
    bank_asing = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank="bukan_bank")

    # Assert
    assert [ganda[0], kosong[0], nama_kode[0], bukan_baru[0], bank_asing[0]] == [400] * 5
    assert len(dasar.daftar()) == 1
    assert len(dasar.daftar_draf()) == 1


def test_bank_draf_dipakai_unggahan_berikutnya_dan_bank_baru_terisi_ditolak(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie, bank="baru", bank_baru="Olimpiade Kota")
    draf_id = dasar.daftar_draf()[0]["id"]

    # Act
    dengan_nama = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank=draf_id, bank_baru="Lain")
    pakai = _unggah_sah(server, cookie, berkas_list=(("uji.jpg", JPG, "image/jpeg"),), bank=draf_id)
    tab = _tab(server, cookie)

    # Assert
    assert dengan_nama[0] == 400
    assert pakai[0] == 303
    assert "Disusun dari 2 unggahan contoh" in tab


def test_parser_bank_baru_opsional_dan_ganda_atau_berfilename_ditolak():
    # Arrange
    dasar_bagian = [_bagian_teks("token", "t"), _bagian_teks("sumber", "OSN 2025"), _bagian_teks("kelas", "3-4"),
                    _bagian_teks("bank", "baru")]
    ganda = dasar_bagian + [_bagian_teks("bank_baru", "A"), _bagian_teks("bank_baru", "B"), BERKAS_PDF_UJI]
    berfile = ('Content-Disposition: form-data; name="bank_baru"; filename="x.txt"', b"A")

    # Act
    tanpa = unggah.urai(_multipart(dasar_bagian + [BERKAS_PDF_UJI]), BATAS)
    dengan = unggah.urai(_multipart(dasar_bagian + [_bagian_teks("bank_baru", "Olimpiade Kota"), BERKAS_PDF_UJI]), BATAS)

    # Assert
    assert tanpa.bank_baru is None
    assert dengan.bank_baru == "Olimpiade Kota"
    with pytest.raises(unggah.UnggahTidakSah):
        unggah.urai(_multipart(ganda), BATAS)
    with pytest.raises(unggah.UnggahTidakSah):
        unggah.urai(_multipart(dasar_bagian + [berfile, BERKAS_PDF_UJI]), BATAS)


def _pemetaan_berkas(server, cookie):
    """Satu berkas dengan empat baris: ada, baru, varian, dan luar (untuk uji tombol per baris)."""
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan(server, cookie, berkas,
              {"nomor": 1, "ringkas": "Soal A", "topik": "bilangan", "status": "ada", "jenis": JENIS},
              {"nomor": 2, "ringkas": "Soal B", "topik": "operasi", "status": "baru"},
              {"nomor": 3, "ringkas": "Soal C", "topik": "bangun", "status": "varian", "jenis": JENIS},
              {"nomor": 4, "ringkas": "Soal D", "topik": "pengukuran", "status": "luar"})
    return berkas


def _token_tombol(isi: str, berkas_id: str, nomor: int) -> str:
    """Token formulir tombol Buat satu nomor: formulir satu baris berisi token lalu putusan_N = buat."""
    pola = (r'action="%s/%s/putusan"><input type="hidden" name="token" value="([^"]+)">'
            r'<input type="hidden" name="putusan_%d" value="buat">' % (RUTE, berkas_id, nomor))
    cocok = re.search(pola, isi)
    assert cocok is not None, "tombol Buat nomor %d tidak ada" % nomor
    return cocok.group(1)


def test_tombol_buat_sesuai_status_dan_baris_luar_dilewati(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    berkas = _pemetaan_berkas(server, cookie)
    sebelum = _detail(server, cookie, berkas)[1]

    # Act
    _kirim_ke_pemilik(server, cookie, berkas)
    sesudah = _detail(server, cookie, berkas)[1]

    # Assert
    assert "Belum dikirim" in sebelum and "Buat jenis soal 2" not in sebelum
    assert "Buat jenis soal 2" in sesudah and "Buat varian soal 3" in sesudah
    assert "Buat jenis soal 4" not in sesudah and "Dilewati" in sesudah
    assert "Simpan keputusan" not in sesudah


def test_tombol_buat_menulis_putusan_hanya_untuk_baris_itu(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    berkas = _pemetaan_berkas(server, cookie)
    _kirim_ke_pemilik(server, cookie, berkas)
    token = _token_tombol(_detail(server, cookie, berkas)[1], berkas, 3)

    # Act
    putusan = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                    {"token": token, "putusan_3": "buat"})

    # Assert
    assert putusan[0] == 303 and "hasil=putusan" in putusan[2]["location"]
    saat = _detail(server, cookie, berkas)[1]
    assert "Buat varian soal 3" not in saat and "Buat jenis soal 2" in saat
    assert "1 disetujui untuk dibuat" in _tab(server, cookie)
    assert _hitung(tmp_path, "putusan") == 1


def test_tombol_buat_tanpa_token_403_tanpa_putusan(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    berkas = _pemetaan_berkas(server, cookie)
    _kirim_ke_pemilik(server, cookie, berkas)

    # Act
    kode, _isi, _h = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas), {"putusan_3": "buat"})

    # Assert
    assert kode == 403
    assert _hitung(tmp_path, "putusan") == 0


def test_tampilan_basic_tanpa_tombol_buat(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    berkas = _pemetaan_berkas(server, cookie)
    _kirim_ke_pemilik(server, cookie, berkas)

    # Act
    kode, isi, _h = _kirim(server, "GET", "%s/%s" % (RUTE, berkas), b"", [("Authorization", _basic(*AKUN_ADMIN))])

    # Assert
    teks = isi.decode("utf-8")
    assert kode == 200
    assert "Buat jenis soal 2" not in teks and "Belum diputus" in teks


def test_putusan_sakelar_mati_404_identik_tanpa_menyentuh_db(server, tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv(B.ENV_FOLDER, str(_folder(tmp_path)))
    monkeypatch.setenv(B.ENV_DB, str(_db(tmp_path)))
    cookie = _cookie(server, AKUN_ADMIN)
    acuan = _acuan(server, cookie)

    # Act
    kode, isi, _h = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, "a" * 32),
                          {"token": "x", "putusan_3": "buat"})

    # Assert
    assert kode == 404 and _teks(isi) == acuan
    assert not _db(tmp_path).exists()


@pytest.mark.parametrize("pemohon", [None, AKUN_A, AKUN_MURID], ids=["anonim", "guru", "murid"])
def test_putusan_non_pengelola_404_identik_tanpa_efek(server, tmp_path, contoh, pemohon):
    # Arrange: berkas sudah terkirim sehingga putusan valid bila pemohonnya pengelola
    cookie_admin = _cookie(server, AKUN_ADMIN)
    berkas = _pemetaan_berkas(server, cookie_admin)
    _kirim_ke_pemilik(server, cookie_admin, berkas)
    token = _token_tombol(_detail(server, cookie_admin, berkas)[1], berkas, 3)
    acuan = _acuan(server, cookie_admin)
    kepala = [] if pemohon is None else _kepala_admin(_cookie(server, pemohon))

    # Act
    kode, isi, _h = _post(server, kepala, "%s/%s/putusan" % (RUTE, berkas), {"token": token, "putusan_3": "buat"})

    # Assert
    assert kode == 404 and _teks(isi) == acuan
    assert _hitung(tmp_path, "putusan") == 0


# --- Tombol "Tidak dibuat" per baris (T4b-F) -------------------------------------------------------

def _token_tidak(isi, berkas_id, nomor):
    """Token formulir tombol Tidak dibuat satu nomor: formulir satu baris berisi token lalu putusan_N = tidak."""
    pola = (r'action="%s/%s/putusan"><input type="hidden" name="token" value="([^"]+)">'
            r'<input type="hidden" name="putusan_%d" value="tidak"><button [^>]*>Tidak dibuat</button>'
            % (RUTE, berkas_id, nomor))
    cocok = re.search(pola, isi)
    assert cocok is not None, "tombol Tidak dibuat nomor %d tidak ada" % nomor
    return cocok.group(1)


def _nilai_putusan(tmp_path):
    kon = sqlite3.connect(_db(tmp_path))
    try:
        return [baris[0] for baris in kon.execute("SELECT putusan FROM putusan ORDER BY id")]
    finally:
        kon.close()


def _pemetaan_campuran(server, cookie, berkas):
    """Nomor 1 baru, 2 varian, 4 luar, 5 ada; belum dikirim."""
    return _pemetaan(server, cookie, berkas,
                     {"nomor": 1, "ringkas": "Soal A", "topik": "bilangan", "status": "baru"},
                     {"nomor": 2, "ringkas": "Soal B", "topik": "operasi", "status": "varian", "jenis": JENIS},
                     {"nomor": 4, "ringkas": "Soal D", "topik": "bangun", "status": "luar"},
                     {"nomor": 5, "ringkas": "Soal E", "topik": "bilangan", "status": "ada", "jenis": JENIS})


def test_tombol_tidak_dibuat_hanya_untuk_baris_baru_dan_varian_yang_terkirim(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    sebelum = _detail(server, cookie, berkas)[1]

    # Act
    _kirim_ke_pemilik(server, cookie, berkas)
    sesudah = _detail(server, cookie, berkas)[1]

    # Assert
    assert "Tidak dibuat" not in sebelum
    assert sesudah.count("Tidak dibuat") == 2
    assert 'name="putusan_1" value="tidak"' in sesudah and 'name="putusan_2" value="tidak"' in sesudah
    assert 'name="putusan_4" value="tidak"' not in sesudah and 'name="putusan_5" value="tidak"' not in sesudah


def test_tombol_tidak_dibuat_menulis_putusan_tidak_untuk_baris_itu_saja(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    _kirim_ke_pemilik(server, cookie, berkas)
    token = _token_tidak(_detail(server, cookie, berkas)[1], berkas, 2)

    # Act
    putusan = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                    {"token": token, "putusan_2": "tidak"})

    # Assert
    saat = _detail(server, cookie, berkas)[1]
    assert putusan[0] == 303 and "hasil=putusan" in putusan[2]["location"]
    assert 'name="putusan_2" value="tidak"' not in saat and 'name="putusan_1" value="tidak"' in saat
    assert _nilai_putusan(tmp_path) == ["tidak"]


def test_tombol_tidak_dibuat_untuk_semua_baris_membuat_status_sudah_diputus(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    _kirim_ke_pemilik(server, cookie, berkas)
    token = _token_tidak(_detail(server, cookie, berkas)[1], berkas, 1)
    _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas), {"token": token, "putusan_1": "tidak"})
    token = _token_tidak(_detail(server, cookie, berkas)[1], berkas, 2)

    # Act
    _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas), {"token": token, "putusan_2": "tidak"})

    # Assert
    saat = _detail(server, cookie, berkas)[1]
    assert "Sudah diputus" in saat and "Tidak dibuat" not in saat
    assert _nilai_putusan(tmp_path) == ["tidak", "tidak"]


@pytest.mark.parametrize("nomor", [2, 4, 5, 9], ids=["belum-dikirim", "luar", "ada", "tak-ada"])
def test_putusan_tidak_untuk_baris_yang_tidak_bisa_diputus_400_tanpa_tulis(server, tmp_path, contoh, nomor):
    # Arrange: nomor 1, 4, 5 terkirim; nomor 2 ditambah sesudah kirim (belum terkirim); nomor 9 tidak ada
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    _kirim_ke_pemilik(server, cookie, berkas)
    _pemetaan(server, cookie, berkas,
              {"nomor": 2, "ringkas": "Soal B revisi", "topik": "operasi", "status": "varian", "jenis": JENIS})
    token = _form(server, cookie, berkas, "putusan")

    # Act
    kode, _isi, _h = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas),
                           {"token": token, "putusan_%d" % nomor: "tidak"})

    # Assert
    assert kode == 400
    assert _hitung(tmp_path, "putusan") == 0


def test_putusan_tidak_tanpa_token_403_tanpa_tulis(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    _kirim_ke_pemilik(server, cookie, berkas)

    # Act
    kode, _isi, _h = _post(server, _kepala_admin(cookie), "%s/%s/putusan" % (RUTE, berkas), {"putusan_1": "tidak"})

    # Assert
    assert kode == 403
    assert _hitung(tmp_path, "putusan") == 0


def test_tampilan_basic_tanpa_tombol_tidak_dibuat(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie)
    berkas = _id_pertama()
    _pemetaan_campuran(server, cookie, berkas)
    _kirim_ke_pemilik(server, cookie, berkas)

    # Act
    kode, isi, _h = _kirim(server, "GET", "%s/%s" % (RUTE, berkas), b"", [("Authorization", _basic(*AKUN_ADMIN))])

    # Assert
    teks = _teks(isi)
    assert kode == 200 and "Tidak dibuat" not in teks and "Belum diputus" in teks
