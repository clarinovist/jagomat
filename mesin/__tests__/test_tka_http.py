"""Rute `/tka*` lewat HTTP nyata: sakelar tertutup, akses per peran, kunci, Pixel, hitungan, PIN kelas 6, pantauan.

Data sintetis di tmp_path; modul data tryout disuntikkan lewat `sys.modules`. Tanpa jaringan keluar.
"""
import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

import admin_pembayaran_semua as bayar
import admin_store
import akun_ortu_kit
import akun_ortu_pages
import meta_pixel
import pantauan_asal
import pantauan_corong
import pantauan_dasar
import pantauan_kunjungan
import pantauan_pages
import sessions
import tka_bahan
import tka_soal
from akun_ortu_kit import PIN, daftarkan, pasang_pin
from harian_mutasi_kit import uji_mutasi
from pixel_kit import PIXEL, pasang_pixel
from test_akun_ortu_http import (  # noqa: F401
    RUTE_MULAI, WA_LAIN, _identitas, daftarkan_kedua, keadaan, keluarga, kuki_baru, minta, server, token_ortu)
from test_pantauan_kunjungan import PERAMBAN, _kunjungan, _tunggu
from test_tka_soal import PDF, buka_tka, pasang_pdf, tutup_tka

PERAN = ("anonim", "ortu", "murid", "mode_anak", "guru", "admin")
MASUK_PERAN = PERAN[1:]
JEJAK_META = ("facebook", "fbq(", "fbevents")
BERKAS = "/tka/berkas/pecahan-persen.pdf"
JALUR = ("/tka", "/tka/tryout/1", "/tka/tryout/2", "/tka/tryout/3", "/tka/kunci/1", "/tka/kunci/2", "/tka/kunci/3",
         "/tka/bahan", BERKAS)
ASING = ("/tka/tryout", "/tka/tryout/0", "/tka/tryout/4", "/tka/tryout/1/x", "/tka/kunci/4", "/tka/apa",
         "/tka/berkas/rahasia.pdf", "/tka/berkas/pecahan-persen", "/tka/berkas")
KE_DAFTAR = "/daftar?untuk=tka"
# Kode untuk anonim; peran yang sudah masuk selalu 200, kecuali tryout di sesi orang tua (ORTU).
ANONIM = {"/tka": (200, None), "/tka/tryout/1": (200, None), "/tka/tryout/2": (303, KE_DAFTAR),
          "/tka/tryout/3": (303, KE_DAFTAR), "/tka/kunci/1": (200, None), "/tka/kunci/2": (303, KE_DAFTAR),
          "/tka/kunci/3": (303, KE_DAFTAR), "/tka/bahan": (303, "/masuk"), BERKAS: (303, "/masuk")}
ORTU = {"/tka/tryout/%d" % n: (303, "/tka/bahan") for n in (1, 2, 3)}


@pytest.fixture(autouse=True)
def lingkungan(monkeypatch):
    for nama in ("FUNNEL_AKTIF", tka_soal.ENV_PRATINJAU):
        monkeypatch.delenv(nama, raising=False)


@pytest.fixture
def terbuka(monkeypatch, tmp_path):
    buka_tka(monkeypatch, tmp_path)


@pytest.fixture
def tertutup(monkeypatch, tmp_path):
    tutup_tka(monkeypatch, tmp_path)


def _ambil(server, jalur, identitas=None, data=None):
    """(kode, isi, header tanpa Date) tanpa mengikuti pengalihan."""
    kode, isi, header = minta(server, jalur, data=data, header={"User-Agent": PERAMBAN}, **(identitas or {}))
    return kode, isi, {k: v for k, v in header.items() if k != "Date"}


def _dengan_sidik(jalur, bank=tka_soal):
    """Alamat kunci seperti yang dipasang halaman tryout; jalur lain apa adanya."""
    return "%s?s=%s" % (jalur, bank.sidik(int(jalur[-1]))) if "/kunci/" in jalur else jalur


# --- tertutup dan jalur asing --------------------------------------------------

@pytest.mark.parametrize("peran", PERAN)
def test_tertutup_semua_jalur_sama_dengan_rute_tak_dikenal(server, keluarga, tertutup, peran):
    pasang_pixel()
    identitas = _identitas(keluarga, peran)
    acuan = _ambil(server, "/rute-tidak-ada", identitas)
    for jalur in JALUR + ASING + ("/tka/", "/tka?dari=iklan"):
        assert _ambil(server, jalur, identitas) == acuan, jalur
    time.sleep(0.2)
    assert _kunjungan() == {}


@pytest.mark.parametrize("peran", ("anonim", "guru", "ortu"))
def test_jalur_asing_saat_terbuka_sama_dengan_rute_tak_dikenal(server, keluarga, terbuka, peran):
    identitas = _identitas(keluarga, peran)
    acuan = _ambil(server, "/rute-tidak-ada", identitas)
    for jalur in ASING:
        assert _ambil(server, jalur, identitas) == acuan, jalur


@pytest.mark.parametrize("jalur", ("/tka", "/tka/kunci/1", "/tka/tryout/1"))
def test_tidak_ada_rute_post(server, keluarga, terbuka, jalur):
    identitas = _identitas(keluarga, "guru")
    assert _ambil(server, jalur, identitas, data={"a": "1"}) == _ambil(
        server, "/rute-tidak-ada", identitas, data={"a": "1"})


# --- akses per peran -----------------------------------------------------------

@pytest.mark.parametrize("peran", PERAN)
@pytest.mark.parametrize("jalur", JALUR)
def test_matriks_akses(server, keluarga, terbuka, jalur, peran):
    kode, _isi, header = _ambil(server, _dengan_sidik(jalur), _identitas(keluarga, peran))
    harap = {"anonim": ANONIM, "ortu": ORTU}.get(peran, {}).get(jalur, (200, None))
    assert (kode, header.get("Location")) == harap


@pytest.mark.parametrize("query,tujuan", [
    ("", KE_DAFTAR), ("?dari=iklan", KE_DAFTAR + "&dari=iklan"),
    ("?dari=%22%3E%3Cscript%3E", KE_DAFTAR + "&dari=lain")])
@pytest.mark.parametrize("jalur", ("/tka/tryout/2", "/tka/kunci/3"))
def test_pengalihan_daftar_membawa_sumber(server, terbuka, jalur, query, tujuan):
    kode, _isi, header = _ambil(server, jalur + query)
    assert (kode, header["Location"], header["Cache-Control"]) == (303, tujuan, "no-store")


@pytest.mark.parametrize("nomor", (1, 2, 3))
def test_kunci_json_tanpa_cache(server, keluarga, terbuka, nomor):
    kode, isi, header = _ambil(server, _dengan_sidik("/tka/kunci/%d" % nomor), {"token": token_ortu(keluarga)})
    assert kode == 200 and header["Cache-Control"] == "no-store"
    assert header["Content-Type"] == "application/json; charset=utf-8"
    assert json.loads(isi) == tka_soal.kunci(nomor)


@pytest.mark.parametrize("nomor", (1, 2, 3))
def test_html_tryout_tanpa_kunci_dan_pembahasan(server, keluarga, terbuka, nomor):
    kode, isi, header = _ambil(server, "/tka/tryout/%d" % nomor, _identitas(keluarga, "mode_anak"))
    assert kode == 200 and "Tanya-SINTETIS%d-1" % nomor in isi
    assert "Bahas-SINTETIS" not in isi and '"kunci":' not in isi and '"bahas":' not in isi
    assert 'data-kunci="%s"' % _dengan_sidik("/tka/kunci/%d" % nomor) in isi


@pytest.mark.parametrize("query", ("", "?s=", "?s=versilama000", "?s=versilama000&ulang=1"))
def test_kunci_ditolak_bila_soal_di_layar_versi_lama(server, terbuka, query):
    """Halaman yang dibuka sebelum rilis tidak boleh dinilai dengan kunci soal baru, dan tidak dihitung selesai."""
    kode, isi, header = _ambil(server, "/tka/kunci/1" + query)
    assert kode == 409 and json.loads(isi) == {"galat": "soal-berubah"} and header["Cache-Control"] == "no-store"
    time.sleep(0.2)
    assert _kunjungan() == {}


def _tryout_lain(server, identitas) -> list:
    isi = _ambil(server, "/tka/tryout/2", identitas)[1]
    return json.loads(isi.split('id="tka-data">', 1)[1].split("</script>", 1)[0])["lain"]


def test_nilai_tryout_lain_tidak_digabung_bila_ada_saudara(server, keluarga, terbuka):
    anak = _identitas(keluarga, "mode_anak")
    assert len(_tryout_lain(server, anak)) == 2
    daftarkan_kedua(server, keluarga)
    assert _tryout_lain(server, anak) == []


def test_url_kunci_membawa_sumber(server, terbuka):
    assert 'data-kunci="%s&amp;dari=iklan"' % _dengan_sidik("/tka/kunci/1") in _ambil(server, "/tka/tryout/1?dari=iklan")[1]


def test_pratinjau_memakai_soal_contoh(server, tertutup, monkeypatch):
    monkeypatch.setenv(tka_soal.ENV_PRATINJAU, "1")
    kode, isi, _ = _ambil(server, "/tka/tryout/1")
    assert kode == 200 and "Contoh: " in isi
    assert _ambil(server, "/tka")[0] == 200


# --- berkas --------------------------------------------------------------------

def test_berkas_pdf_privat_tampil_di_peramban(server, keluarga, terbuka):
    for kode_berkas in tka_bahan.BERKAS:
        kode, isi, header = _ambil(server, "/tka/berkas/%s.pdf" % kode_berkas, {"token": token_ortu(keluarga)})
        assert kode == 200 and isi.encode("utf-8") == PDF
        assert header["Content-Type"] == "application/pdf" and header["Cache-Control"] == "private, no-store"
        assert header["Content-Disposition"] == 'inline; filename="%s.pdf"' % kode_berkas
        assert header["X-Content-Type-Options"] == "nosniff"


def test_berkas_hanya_allowlist_dan_yang_belum_ada_404(server, keluarga, tertutup, monkeypatch, tmp_path):
    monkeypatch.setenv(tka_soal.ENV_PRATINJAU, "1")
    pasang_pdf(monkeypatch, tmp_path / "sebagian", kode=("membaca-data",))
    (tka_bahan.FOLDER / "rahasia.pdf").write_bytes(PDF)
    identitas = {"token": token_ortu(keluarga)}
    acuan = _ambil(server, "/rute-tidak-ada", {"token": _identitas(keluarga, "guru")["token"]})
    for jalur in ("/tka/berkas/rahasia.pdf", BERKAS, "/tka/berkas/..%2Frahasia.pdf"):
        kode, isi, _ = _ambil(server, jalur, _identitas(keluarga, "guru"))
        assert (kode, isi) == acuan[:2], jalur
    assert _ambil(server, "/tka/berkas/membaca-data.pdf", identitas)[0] == 200
    assert "Belum ada berkas (pratinjau)" in _ambil(server, "/tka/bahan", identitas)[1]


# --- Meta Pixel ----------------------------------------------------------------

def _memuat_meta(isi, header) -> bool:
    return any(j in isi or j in header.get("Content-Security-Policy", "") for j in JEJAK_META)


def test_pixel_hanya_di_landing_untuk_anonim_dari_iklan(server, keluarga, terbuka):
    pasang_pixel()
    kode, isi, header = _ambil(server, "/tka?dari=iklan")
    assert kode == 200 and meta_pixel.URL_PEMUAT in isi
    assert meta_pixel.HOST_PEMUAT in header["Content-Security-Policy"]
    for jalur in ("/tka", "/tka?dari=ig"):
        assert not _memuat_meta(*_ambil(server, jalur)[1:]), jalur
    for jalur in JALUR:
        for peran in ("anonim", "ortu"):
            if (jalur, peran) == ("/tka", "anonim"):
                continue
            hasil = _ambil(server, jalur + "?dari=iklan", _identitas(keluarga, peran))
            assert not _memuat_meta(*hasil[1:]), (jalur, peran)


@pytest.mark.parametrize("peran", MASUK_PERAN)
def test_pixel_tidak_untuk_yang_sudah_masuk(server, keluarga, terbuka, peran):
    pasang_pixel()
    kode, isi, header = _ambil(server, "/tka?dari=iklan", _identitas(keluarga, peran))
    assert kode == 200 and not _memuat_meta(isi, header)


# --- hitungan kunjungan --------------------------------------------------------

def test_tiga_hitungan_dan_muat_ulang_tidak_dihitung(server, keluarga, terbuka):
    anak = _identitas(keluarga, "mode_anak")
    kunci = _dengan_sidik("/tka/kunci/1")
    for jalur in ("/tka?dari=iklan", "/tka/tryout/1?dari=iklan", kunci + "&dari=iklan",
                  kunci + "&dari=iklan&ulang=1", kunci + "&ulang=1"):
        assert _ambil(server, jalur)[0] == 200
    for jalur in ("/tka/tryout/2", "/tka/tryout/3", _dengan_sidik("/tka/kunci/2"), "/tka/bahan", BERKAS):
        assert _ambil(server, jalur, anak)[0] == 200
    assert _ambil(server, "/tka/tryout/2")[0] == 303
    harap = {("tka", "iklan"): 1, ("tka_tryout", "iklan"): 1, ("tka_selesai", "iklan"): 1}
    assert _tunggu(harap) == harap
    time.sleep(0.3)
    assert _kunjungan() == harap


# --- akun orang tua ------------------------------------------------------------

ISIAN_MULAI = {"pin": PIN, "pin_ulang": PIN, "aksi": "mulai"}


def _buat_pin_lalu_mulai(server, hasil):
    token = token_ortu(hasil)
    kode, _isi, header = minta(server, "/orang-tua/pin", token=token, data=ISIAN_MULAI)
    return token, (kode, header.get("Location")), header


def test_pin_pertama_kelas_6_ke_bahan_tanpa_mode_anak(server, terbuka):
    token, hasil, header = _buat_pin_lalu_mulai(server, daftarkan(server.lembaga, kelas_sekolah=6))
    assert hasil == (303, "/tka/bahan") and "Set-Cookie" not in header
    assert sessions.asal_mode_anak(token) is None
    assert minta(server, "/orang-tua", token=token)[0] == 200
    assert minta(server, "/tka/bahan", token=token)[0] == 200


@pytest.mark.parametrize("kelas,buka,label", [
    (6, True, "Simpan, buka bahan TKA"), (6, False, "Simpan, mulai cek "), (5, True, "Simpan, mulai cek ")])
def test_label_tombol_pin_sesuai_tujuannya(server, monkeypatch, tmp_path, kelas, buka, label):
    (buka_tka if buka else tutup_tka)(monkeypatch, tmp_path)
    hasil = daftarkan(server.lembaga, kelas_sekolah=kelas)
    isi = _ambil(server, akun_ortu_pages.RUTE_PIN, {"token": token_ortu(hasil)})[1]
    assert isi.count('name="aksi" value="mulai"') == 1
    tombol = isi.split('name="aksi" value="mulai"')[1].split("</button>")[0]
    assert tombol.split(">", 1)[1].startswith(label)


@pytest.mark.parametrize("kelas", (1, 4, 5))
def test_pin_pertama_kelas_lain_tetap_mode_anak(server, terbuka, kelas):
    _token, hasil, header = _buat_pin_lalu_mulai(server, daftarkan(server.lembaga, kelas_sekolah=kelas))
    assert hasil == (303, "/murid") and "Set-Cookie" in header


def test_pin_pertama_kelas_6_saat_tertutup_tetap_mode_anak(server, tertutup):
    _token, hasil, header = _buat_pin_lalu_mulai(server, daftarkan(server.lembaga, kelas_sekolah=6))
    assert hasil == (303, "/murid") and "Set-Cookie" in header


@pytest.mark.parametrize("buka,tujuan", [(True, "/tka/bahan"), (False, "/orang-tua")])
def test_pin_pertama_dua_anak_salah_satu_kelas_6(server, monkeypatch, tmp_path, buka, tujuan):
    (buka_tka if buka else tutup_tka)(monkeypatch, tmp_path)
    hasil = daftarkan(server.lembaga, kelas_sekolah=6)
    daftarkan_kedua(server, hasil)
    assert _buat_pin_lalu_mulai(server, hasil)[1] == (303, tujuan)


# --- serah terima tryout ke mode anak ------------------------------------------

@pytest.mark.parametrize("nomor", (1, 2, 3))
def test_tryout_dari_orang_tua_masuk_mode_anak(server, keluarga, terbuka, nomor):
    token = token_ortu(keluarga)
    kode, _isi, header = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data={"ke": "tka-%d" % nomor})
    assert (kode, header["Location"]) == (303, "/tka/tryout/%d" % nomor)
    anak = kuki_baru(header)
    assert sessions.asal_mode_anak(anak) == keluarga.principal.id_akun
    assert sessions.ambil_principal(token) is None  # sesi orang tua sudah tidak ada di HP itu
    assert minta(server, "/tka/tryout/%d" % nomor, token=anak)[0] == 200
    kode, _isi, header = minta(server, "/orang-tua", token=anak)
    assert (kode, header["Location"]) == (303, "/orang-tua/kunci")


def test_tujuan_tryout_saat_tertutup_ditolak_tanpa_efek(server, keluarga, tertutup):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, _isi, header = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data={"ke": "tka-1"})
    assert kode == 400 and "Set-Cookie" not in header and keadaan(server) == awal


def test_tujuan_tryout_menjaga_kepemilikan_dan_pin(server, keluarga, terbuka):
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis")
    kode, _isi, header = minta(server, RUTE_MULAI.format(lain.siswa_id), token=token_ortu(keluarga), data={"ke": "tka-1"})
    assert kode == 404 and "Set-Cookie" not in header
    kode, _isi, header = minta(server, RUTE_MULAI.format(lain.siswa_id), token=token_ortu(lain), data={"ke": "tka-1"})
    assert (kode, header["Location"]) == (303, "/orang-tua/pin") and "Set-Cookie" not in header


def test_bahan_orang_tua_hanya_memuat_anak_kelas_6_miliknya(server, terbuka):
    hasil = daftarkan(server.lembaga, kelas_sekolah=6)
    kedua = daftarkan_kedua(server, hasil)
    lain = daftarkan(server.lembaga, 3, wa="6281200000003", nama_anak="Tari Sintetis", kelas_sekolah=6)
    isi = _ambil(server, "/tka/bahan", {"token": token_ortu(hasil)})[1]
    assert isi.count('action="%s"' % RUTE_MULAI.format(hasil.siswa_id)) == 6  # 3 Matematika + 3 Bahasa Indonesia
    assert RUTE_MULAI.format(kedua) not in isi
    assert RUTE_MULAI.format(lain.siswa_id) not in isi and "Nadia" not in isi and "Tari" not in isi
    assert 'href="/tka/tryout/' not in isi


def test_bahan_mode_anak_tanpa_panduan_dan_bisa_memanggil(server, keluarga, terbuka):
    isi = _ambil(server, "/tka/bahan", _identitas(keluarga, "mode_anak"))[1]
    assert 'href="/tka/tryout/2"' in isi and 'href="/orang-tua/kunci"' in isi
    assert "panduan-orang-tua" not in isi and "/mulai" not in isi


def _beranda(server, hasil) -> str:
    kode, isi, _ = minta(server, "/orang-tua", token=token_ortu(hasil))
    assert kode == 200
    return isi


def _tanpa_id(isi: str, hasil) -> str:
    return isi.replace("/anak/%d" % hasil.siswa_id, "/anak/N")


def test_beranda_kartu_bahan_hanya_kelas_6_dan_saat_terbuka(server, monkeypatch, tmp_path):
    hasil = daftarkan(server.lembaga, kelas_sekolah=6)
    pasang_pin(hasil)
    tutup_tka(monkeypatch, tmp_path)
    tertutup_isi = _beranda(server, hasil)
    assert "/tka" not in tertutup_isi and "TKA" not in tertutup_isi
    buka_tka(monkeypatch, tmp_path)
    terbuka_isi = _beranda(server, hasil)
    assert 'href="/tka/bahan">Bahan TKA kelas 6</a>' in terbuka_isi
    assert terbuka_isi.replace(akun_ortu_pages._kartu_tka(), "") == tertutup_isi


def test_beranda_kelas_lain_tanpa_kartu(server, keluarga, terbuka):
    assert "TKA" not in _beranda(server, keluarga)


def test_halaman_beranda_tanpa_tka_byte_identik():
    polos = akun_ortu_pages.halaman_beranda(())
    assert akun_ortu_pages.halaman_beranda((), tka=False) == polos
    assert akun_ortu_pages.halaman_beranda((), tka=True) != polos


# --- kebijakan dan penerusan sumber --------------------------------------------

def test_kebijakan_menjelaskan_tryout_pixel_dan_hitungan(server):
    isi = " ".join(server.minta("/kebijakan-privasi")[1].split())
    for teks in ("<h2>Tryout TKA</h2>", "tidak dikirim ke Jagomat", "Ulangi dari awal",
                 "Halaman Tryout TKA (alamat /tka) juga dapat memuat Meta Pixel",
                 "berapa kali tryout 1 dibuka, dan berapa kali tryout 1 diselesaikan", "Termasuk Tryout TKA."):
        assert teks in isi, teks


@pytest.mark.parametrize("asli,harap", [
    ('href="/tka"', 'href="/tka?dari=ig"'),
    ('href="/tka/tryout/1"', 'href="/tka/tryout/1?dari=ig"'),
    ('href="/tka#paket"', 'href="/tka?dari=ig#paket"'),
    ('href="/tka/tryout/2"', 'href="/tka/tryout/2"'),
    ('href="/tka/bahan"', 'href="/tka/bahan"'),
    ('href="/tka-lain"', 'href="/tka-lain"'),
])
def test_sumber_diteruskan_ke_tautan_tka(asli, harap):
    assert pantauan_asal.teruskan_sumber(asli.encode(), "ig") == harap.encode()


# --- pantauan ------------------------------------------------------------------

HALAMAN_BARU = ",'tka','tka_tryout','tka_selesai'"


def _db_lama_tanpa_halaman_tka() -> Path:
    """DB versi 1 yang sumbernya sudah lengkap tetapi CHECK halamannya belum memuat TKA."""
    path = Path(os.environ["PANTAUAN_DB"])
    kon = sqlite3.connect(str(path))
    for ddl in pantauan_dasar.DDL_SKEMA:
        kon.execute(ddl.replace(HALAMAN_BARU, ""))
    kon.execute("INSERT INTO kunjungan VALUES ('2026-12-28', 'landing', 'ig', 7)")
    kon.execute("INSERT INTO kunjungan VALUES ('2026-12-28', 'daftar', 'iklan', 2)")
    kon.execute("INSERT INTO asal_daftar VALUES (?, 'nilai', 'ig', '2026-12-28T03:00:00')", ("akun_" + "a" * 32,))
    kon.execute("PRAGMA user_version = 1")
    kon.commit()
    kon.close()
    return path


def _potret(path) -> tuple:
    kon = sqlite3.connect(str(path))
    try:
        skema = dict(kon.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall())
        isi = {nama: sorted(kon.execute("SELECT * FROM " + nama).fetchall(), key=repr) for nama in skema}
        return kon.execute("PRAGMA user_version").fetchone()[0], skema, isi
    finally:
        kon.close()


def test_migrasi_check_halaman_dari_db_lama_tanpa_kehilangan_baris(tmp_path):
    path = _db_lama_tanpa_halaman_tka()
    _versi, skema_lama, isi_lama = _potret(path)
    assert "'tka'" not in skema_lama["kunjungan"] and set(pantauan_dasar.HALAMAN_SAH) >= {"tka", "tka_selesai"}
    with pantauan_dasar.buka_tulis() as kon:
        for halaman in ("tka", "tka_tryout", "tka_selesai"):
            kon.execute("INSERT INTO kunjungan VALUES ('2026-12-30', ?, 'iklan', 1)", (halaman,))
    versi, skema, isi = _potret(path)
    baru = tmp_path / "baru.db"
    with pantauan_dasar.buka_tulis(baru):
        pass
    assert versi == pantauan_dasar.VERSI_SKEMA and skema == _potret(baru)[1]
    assert set(isi_lama["kunjungan"]) <= set(isi["kunjungan"]) and len(isi["kunjungan"]) == 5
    assert isi["asal_daftar"] == isi_lama["asal_daftar"]


def test_corong_menampilkan_sumber_yang_hanya_punya_kunjungan_tka(monkeypatch, tmp_path):
    akun_ortu_kit.siapkan(tmp_path, monkeypatch)
    monkeypatch.setattr(bayar, "baca", lambda *_a, **_k: ((), ()))
    with pantauan_dasar.buka_tulis() as kon:
        hari = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 7 * 3600))
        for halaman, jumlah in (("tka", 9), ("tka_tryout", 5), ("tka_selesai", 2)):
            kon.execute("INSERT INTO kunjungan VALUES (?, ?, 'iklan', ?)", (hari, halaman, jumlah))
    corong = pantauan_corong.baca_corong(admin_store.BAWAAN, time.time())
    assert corong.kosong is False and [b.kunci for b in corong.per_sumber] == ["iklan"]
    baris = corong.per_sumber[0]
    assert (baris.landing, baris.tka, baris.tryout_mulai, baris.tryout_selesai) == (0, 9, 5, 2)
    isi = pantauan_pages.kartu_perjalanan(pantauan_corong.Kartu(isi=corong))
    for teks in ("Halaman TKA", "Mulai tryout", "Selesai tryout", "Iklan Meta"):
        assert teks in isi


def test_hitungan_tka_lewat_catat_sah_di_db_lama():
    _db_lama_tanpa_halaman_tka()
    penangan = type("P", (), {"command": "GET", "headers": {"User-Agent": PERAMBAN}, "path": "/tka?dari=wa"})()
    pantauan_kunjungan.catat(penangan, "tka")
    assert _kunjungan()[("tka", "wa")] == 1 and _kunjungan()[("landing", "ig")] == 7


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = ("conftest.py", "akun_ortu_kit.py", "harian_mutasi_kit.py", "http_test_kit.py", "pixel_kit.py", "test_akun_ortu_http.py",
         "test_pantauan_kunjungan.py", "test_registration_ortu_http.py", "test_tka_soal.py", TES)
_GUARD_DAFTAR = "    if nomor != TRYOUT_PUBLIK and _anonim(penangan):\n        return _ke_daftar(penangan)\n"


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("tka_http.py", [("    if not tka_soal.terbuka():\n        return False\n", "")], "test_tertutup_semua_jalur"),
    ("tka_http.py", [(_GUARD_DAFTAR + "    if _orang_tua", "    if _orang_tua")],
     "test_matriks_akses"),
    ("tka_http.py", [(_GUARD_DAFTAR + "    header = ((", "    header = ((")], "test_matriks_akses"),
    ("tka_http.py", [('    if identitas is None:\n        return _alihkan(penangan, "/masuk")\n',
                      '    identitas = identitas or ("", "")\n')], "test_matriks_akses"),
    ("tka_http.py", [('        return _alihkan(penangan, "/masuk")\n    isi = tka_bahan.baca(kode)',
                      "        pass\n    isi = tka_bahan.baca(kode)")], "test_matriks_akses"),
    ("tka_http.py", [("    funnel_http._kirim_funnel(penangan, isi)\n",
                      "    funnel_http._kirim_funnel(penangan, isi, halaman_depan=True)\n")], "test_pixel_hanya"),
    ("tka_http.py", [(" and not _muat_ulang(penangan.path)", "")], "test_tiga_hitungan"),
    ("tka_http.py", [("    if _orang_tua(penangan):", "    if False:")], "test_matriks_akses"),
    ("akun_ortu_http.py", [("[data[\"ke\"]] if tka_soal.terbuka() else None", "[data[\"ke\"]]")],
     "test_tujuan_tryout_saat_tertutup"),
    ("pantauan_dasar.py", [('"kunjungan": SUMBER_SAH + HALAMAN_SAH}', '"kunjungan": SUMBER_SAH}')],
     "test_migrasi_check_halaman"),
    ("tka_http.py", [("    if not _sidik_cocok(penangan.path, mapel.bank.sidik(nomor)):", "    if False:")],
     "test_kunci_ditolak_bila_soal"),
    ("tka_http.py", [("() if akun_ortu_http.punya_saudara(penangan) else ", "")], "test_nilai_tryout_lain_tidak_digabung"),
], ids=["tertutup", "tryout_butuh_masuk", "kunci_butuh_masuk", "bahan_butuh_masuk", "berkas_butuh_masuk",
        "pixel", "muat_ulang", "tryout_di_sesi_orang_tua", "tujuan_saat_tertutup", "migrasi_halaman",
        "sidik_kunci", "saudara"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
