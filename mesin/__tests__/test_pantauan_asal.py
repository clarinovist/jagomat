"""Asal pendaftaran orang tua (tujuan dan `?dari=`): normalisasi, simpan, penerusan tautan, dan lewat HTTP nyata.

Data sintetis di tmp_path; `PANTAUAN_DB` sementara dipasang conftest.
"""
import logging
import os
import re
import sqlite3
import threading
from pathlib import Path

import pytest

import akun_ortu_layanan as layanan
import funnel_http
import pantauan_asal
import pantauan_dasar
import pantauan_pages
import sessions
from harian_mutasi_kit import uji_mutasi
from test_registration_ortu_http import (  # noqa: F401
    NAMA_ANAK, WA_LAIN, _akun_ortu, _form, _hitung, _jejak, _post, _tanpa_efek, mode_ortu, server,
)

ID = "akun_" + "a" * 32
WAKTU = "2026-12-28T03:00:00"


def _asal():
    with pantauan_dasar.buka_baca() as kon:
        if kon is None:
            return []
        return [tuple(b) for b in kon.execute("SELECT id_akun, tujuan, sumber FROM asal_daftar")]


def _rusakkan(monkeypatch, tmp_path):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))


# --- normalisasi ---------------------------------------------------------------

@pytest.mark.parametrize("nilai,harap", [
    (None, "langsung"), ("", "langsung"), ("   ", "langsung"), ("ig", "ig"), (" IG ", "ig"), ("guru", "guru"),
    ("iklan", "iklan"), ("langsung", "langsung"), ("facebook", "lain"), ('"><script>', "lain"), ("x" * 500, "lain"),
    (7, "langsung"),
])
def test_sumber_dinormalisasi(nilai, harap):
    assert pantauan_asal.normalisasi_sumber(nilai) == harap


@pytest.mark.parametrize("jalur,harap", [
    ("/daftar", "langsung"), ("/daftar?dari=", "langsung"), ("/daftar?jalur=cek&dari=tiktok", "tiktok"),
    ("/?dari=yt&fbclid=abc", "yt"), ("/daftar?dari=apa%20saja", "lain"),
])
def test_sumber_dari_jalur(jalur, harap):
    assert pantauan_asal.sumber_dari_jalur(jalur) == harap


def test_form_dinormalisasi_menjadi_allowlist():
    assert pantauan_asal.dari_form({}) == pantauan_asal.Asal(None, "langsung")
    assert pantauan_asal.dari_form({"tujuan": "lomba", "dari": "wa"}) == pantauan_asal.Asal("lomba", "wa")
    assert pantauan_asal.dari_form({"tujuan": "asing", "dari": "<b>"}) == pantauan_asal.Asal(None, "lain")


# --- simpan --------------------------------------------------------------------

def test_simpan_sekali_saja_dan_tujuan_boleh_kosong():
    assert pantauan_asal.simpan(ID, None, "ig", WAKTU) is True
    assert pantauan_asal.simpan(ID, "nilai", "yt", WAKTU) is False
    assert _asal() == [(ID, None, "ig")]


@pytest.mark.parametrize("ubah", [
    dict(id_akun="akun_pendek"), dict(tujuan="asing"), dict(sumber="facebook"), dict(waktu_utc="kemarin"),
])
def test_nilai_tidak_sah_tidak_tersimpan_dan_tercatat_di_log(caplog, ubah):
    isian = {"id_akun": ID, "tujuan": "nilai", "sumber": "ig", "waktu_utc": WAKTU, **ubah}
    assert pantauan_asal.simpan(**isian) is False
    assert _asal() == []
    assert "tidak tersimpan" in caplog.text and isian["id_akun"] not in caplog.text


def test_db_rusak_ditelan_dan_log_tanpa_id_akun(monkeypatch, tmp_path, caplog):
    _rusakkan(monkeypatch, tmp_path)
    assert pantauan_asal.simpan(ID, "nilai", "ig", WAKTU) is False
    assert "tidak tersimpan: GalatPantauan" in caplog.text and ID not in caplog.text


# --- penerusan tautan ----------------------------------------------------------

@pytest.mark.parametrize("asli,harap", [
    ('href="/daftar"', 'href="/daftar?dari=ig"'),
    ('href="/daftar?jalur=cek"', 'href="/daftar?jalur=cek&amp;dari=ig"'),
    ('href="/cek-kemampuan#harga"', 'href="/cek-kemampuan?dari=ig#harga"'),
    ('href="/paket-coba?a=1#b"', 'href="/paket-coba?a=1&amp;dari=ig#b"'),
    ('href="/contoh-peta-kemampuan"', 'href="/contoh-peta-kemampuan?dari=ig"'),
    ('href="/daftar?dari=yt"', 'href="/daftar?dari=yt"'),
    ('href="/daftar?jalur=cek&amp;dari=yt"', 'href="/daftar?jalur=cek&amp;dari=yt"'),
    ('href="/contoh-peta-kemampuan/lembar"', 'href="/contoh-peta-kemampuan/lembar"'),
    ('href="/daftar-lain"', 'href="/daftar-lain"'),
    ('href="/masuk"', 'href="/masuk"'),
    ('href="#tanya"', 'href="#tanya"'),
])
def test_tautan_diteruskan_hanya_ke_jalur_yang_dikenal(asli, harap):
    assert pantauan_asal.teruskan_sumber(asli.encode(), "ig") == harap.encode()


def test_tanpa_sumber_isi_tidak_berubah():
    isi = b'<a href="/daftar">Daftar</a>'
    assert pantauan_asal.teruskan_sumber(isi, "langsung") == isi


# --- HTTP: halaman daftar ------------------------------------------------------

def test_form_memuat_tiga_tujuan_wajib_tanpa_field_dari(mode_ortu):
    kode, isi, _ = mode_ortu.minta("/daftar")
    assert kode == 200 and "Apa yang paling ingin dibantu?" in isi
    for kode_tujuan, label in (("nilai", "Nilai sekolah"), ("lomba", "Persiapan lomba"),
                               ("kebiasaan", "Kebiasaan latihan")):
        assert re.search(r'name="tujuan" value="%s" required>' % kode_tujuan, isi), kode_tujuan
        assert label in isi
    assert isi.index('name="kelas_sekolah"') < isi.index('name="tujuan"') < isi.index('name="setuju"')
    assert 'name="dari"' not in isi


@pytest.mark.parametrize("query,harap", [
    ("?dari=ig", "ig"), ("?dari=iklan", "iklan"), ("?dari=%22%3E%3Cscript%3E", "lain")])
def test_field_tersembunyi_dari_hanya_kode_ternormalisasi(mode_ortu, query, harap):
    kode, isi, _ = mode_ortu.minta("/daftar" + query)
    assert kode == 200 and '<input type="hidden" name="dari" value="%s">' % harap in isi
    assert '"><script>' not in isi


def test_sukses_menyimpan_tujuan_dan_sumber(mode_ortu):
    kode, _, header = _post(mode_ortu, _form(mode_ortu, tujuan="lomba", dari="tiktok"))
    assert kode == 303
    principal = sessions.ambil_principal(header["Set-Cookie"].split(";")[0].split("=", 1)[1])
    assert _asal() == [(principal.id_akun, "lomba", "tiktok")]


def test_form_lama_tanpa_tujuan_tetap_sukses(mode_ortu):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    assert [b[1:] for b in _asal()] == [(None, "langsung")]


@pytest.mark.parametrize("asing", ["asing", "", "NILAI"])
def test_tujuan_asing_400_tanpa_tulis(mode_ortu, asing):
    data = _form(mode_ortu, tujuan=asing, dari="ig")
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 400 and "Set-Cookie" not in header
    assert '<input type="hidden" name="dari" value="ig">' in isi
    _tanpa_efek(mode_ortu, sebelum)
    assert _asal() == []


def test_dari_asing_tidak_menolak_dan_tidak_dipantulkan(mode_ortu):
    kode, _, _ = _post(mode_ortu, _form(mode_ortu, tujuan="nilai", dari='"><script>alert(1)</script>'))
    assert kode == 303 and [b[2] for b in _asal()] == ["lain"]
    _, isi, _ = _post(mode_ortu, _form(mode_ortu, setuju="0", dari='"><script>alert(1)</script>'))
    assert "<script>alert(1)" not in isi and '<input type="hidden" name="dari" value="lain">' in isi


def test_db_pantauan_rusak_pendaftaran_tetap_303(mode_ortu, monkeypatch, tmp_path):
    _rusakkan(monkeypatch, tmp_path)
    kode, _, header = _post(mode_ortu, _form(mode_ortu, tujuan="nilai", dari="ig"))
    assert kode == 303 and "osn_sesi=" in header["Set-Cookie"]
    assert _hitung(mode_ortu)["ortu_login"] == 1


def test_kirim_ulang_token_sama_tidak_menggandakan_baris(mode_ortu):
    data = _form(mode_ortu, tujuan="nilai", dari="ig")
    assert _post(mode_ortu, data)[0] == 303
    assert _post(mode_ortu, {**data, "tujuan": "lomba"})[0] == 303
    assert [b[1:] for b in _asal()] == [("nilai", "ig")]


# --- HTTP: pilihan bertahan di render ulang --------------------------------------

def _bertahan(isi):
    assert re.search(r'name="tujuan" value="lomba" required checked>', isi)
    assert '<input type="hidden" name="dari" value="wa">' in isi


def test_pilihan_bertahan_saat_isian_salah(mode_ortu):
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, sandi="pendek", tujuan="lomba", dari="wa"))
    assert kode == 200
    _bertahan(isi)


def test_pilihan_bertahan_saat_nomor_terdaftar_dan_diblokir(mode_ortu):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    for _ in range(5):
        kode, isi, _ = _post(mode_ortu, _form(mode_ortu, tujuan="lomba", dari="wa"))
        assert kode == 200
        _bertahan(isi)
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, wa=WA_LAIN, tujuan="lomba", dari="wa"))
    assert kode == 429
    _bertahan(isi)
    assert len(_asal()) == 1 and len(_akun_ortu()) == 1


def test_pilihan_bertahan_saat_layanan_gagal(mode_ortu, monkeypatch):
    data = _form(mode_ortu, tujuan="lomba", dari="wa")

    def _gagal(*_a, **_k):
        raise sqlite3.OperationalError("sintetis")

    monkeypatch.setattr(layanan, "daftar", _gagal)
    kode, isi, _ = _post(mode_ortu, data)
    assert kode == 503 and _asal() == []
    _bertahan(isi)


def test_pilihan_bertahan_saat_sesi_tidak_terbit(mode_ortu, monkeypatch):
    data = _form(mode_ortu, tujuan="lomba", dari="wa")
    monkeypatch.setattr(sessions, "buat_dari_principal", lambda *_a, **_k: None)
    kode, isi, _ = _post(mode_ortu, data)
    assert kode == 409 and [b[1:] for b in _asal()] == [("lomba", "wa")]
    _bertahan(isi)


# --- HTTP: funnel ------------------------------------------------------------

@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_funnel_meneruskan_dari_ke_tautan(server, monkeypatch, jalur):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    kode, isi, header = server.minta(jalur + "?dari=ig")
    assert kode == 200 and 'href="/daftar?jalur=cek&amp;dari=ig"' in isi
    assert 'href="/daftar?jalur=cek"' not in isi
    assert int(header["Content-Length"]) == len(isi.encode("utf-8"))


def test_funnel_tanpa_dari_byte_identik(server, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    polos = server.minta("/cek-kemampuan", biner=True)[1]
    assert polos == funnel_http._halaman("/cek-kemampuan", funnel_http._dukungan())
    assert server.minta("/?fbclid=abc", biner=True)[1] == polos
    assert b"dari=" not in polos


# --- sumber "iklan" dan perluasan CHECK di DB lama ------------------------------

ID_LAMA = "akun_" + "b" * 32
TABEL_BERSUMBER = ("asal_daftar", "kunjungan")


def test_setiap_sumber_punya_label_dan_iklan_bernama_iklan_meta():
    assert set(pantauan_dasar.SUMBER_SAH) <= set(pantauan_pages.LABEL_SUMBER)
    assert pantauan_pages.LABEL_SUMBER["iklan"] == "Iklan Meta"


def _db_lama() -> Path:
    """DB versi 1 sebelum ada sumber 'iklan', berisi data sintetis."""
    path = Path(os.environ["PANTAUAN_DB"])
    kon = sqlite3.connect(str(path))
    for ddl in pantauan_dasar.DDL_SKEMA:
        kon.execute(ddl.replace(",'iklan'", ""))
    kon.execute("INSERT INTO asal_daftar VALUES (?, 'nilai', 'ig', ?)", (ID_LAMA, WAKTU))
    kon.execute("INSERT INTO kunjungan VALUES ('2026-12-28', 'landing', 'ig', 7)")
    kon.execute("INSERT INTO kunjungan VALUES ('2026-12-28', 'daftar', 'wa', 2)")
    kon.execute("INSERT INTO mulai_cek VALUES (?, '2026-12-28')", (ID_LAMA,))
    kon.execute("PRAGMA user_version = 1")
    kon.commit()
    kon.close()
    return path


def _potret(path) -> tuple:
    """(versi, SQL skema per tabel, isi per tabel)."""
    kon = sqlite3.connect(str(path))
    try:
        skema = dict(kon.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall())
        isi = {nama: sorted(kon.execute("SELECT * FROM " + nama).fetchall(), key=repr) for nama in skema}
        return kon.execute("PRAGMA user_version").fetchone()[0], skema, isi
    finally:
        kon.close()


def test_db_lama_diperluas_saat_tulis_tanpa_kehilangan_data():
    path = _db_lama()
    versi, skema_lama, isi_lama = _potret(path)
    assert versi == 1 and "'iklan'" not in skema_lama["asal_daftar"] + skema_lama["kunjungan"]
    assert pantauan_asal.simpan(ID, None, "iklan", WAKTU) is True
    versi, skema, isi = _potret(path)
    assert versi == 1 and set(skema) == set(skema_lama)
    assert all("'iklan'" in skema[nama] for nama in TABEL_BERSUMBER)
    assert isi["kunjungan"] == isi_lama["kunjungan"] and isi["mulai_cek"] == isi_lama["mulai_cek"]
    assert isi["asal_daftar"] == sorted(isi_lama["asal_daftar"] + [(ID, None, "iklan", WAKTU)], key=repr)
    with pantauan_dasar.buka_tulis() as kon:
        kon.execute("INSERT INTO kunjungan VALUES ('2026-12-30', 'landing', 'iklan', 1)")


def test_skema_hasil_perluasan_sama_dengan_db_baru_dan_idempoten(tmp_path):
    path = _db_lama()
    with pantauan_dasar.buka_tulis(path):
        pass
    sesudah = _potret(path)
    baru = tmp_path / "baru.db"
    with pantauan_dasar.buka_tulis(baru):
        pass
    assert sesudah[1] == _potret(baru)[1]
    byte_sesudah = path.read_bytes()
    with pantauan_dasar.buka_tulis(path):
        pass
    assert path.read_bytes() == byte_sesudah and _potret(path) == sesudah


def test_db_lama_bisa_dibaca_tanpa_migrasi():
    path = _db_lama()
    sebelum = path.read_bytes()
    assert [b[0] for b in _asal()] == [ID_LAMA]
    assert path.read_bytes() == sebelum


def test_gagal_di_tabel_kedua_membatalkan_semuanya(monkeypatch):
    path = _db_lama()
    sebelum = _potret(path)
    asli = pantauan_dasar._bangun_ulang

    def _gagal(kon, nama):
        if nama == TABEL_BERSUMBER[1]:
            raise sqlite3.OperationalError("sintetis")
        asli(kon, nama)

    monkeypatch.setattr(pantauan_dasar, "_bangun_ulang", _gagal)
    assert pantauan_asal.simpan(ID, None, "iklan", WAKTU) is False
    assert _potret(path) == sebelum


def test_jumlah_baris_tidak_sama_membatalkan(monkeypatch):
    path = _db_lama()
    sebelum = _potret(path)
    hitungan = iter(range(100))
    monkeypatch.setattr(pantauan_dasar, "_jumlah_baris", lambda _kon, _nama: next(hitungan))
    with pytest.raises(pantauan_dasar.GalatPantauan):
        with pantauan_dasar.buka_tulis(path):
            pass
    assert _potret(path) == sebelum


def test_pemeriksaan_ulang_di_dalam_transaksi(monkeypatch):
    """Proses lain sudah memperluas sesudah pemeriksaan pertama: tidak dibangun ulang lagi."""
    path = _db_lama()
    with pantauan_dasar.buka_tulis(path):
        pass
    asli = pantauan_dasar._tabel_usang
    jawaban = [TABEL_BERSUMBER]
    monkeypatch.setattr(pantauan_dasar, "_tabel_usang", lambda kon: jawaban.pop() if jawaban else asli(kon))
    monkeypatch.setattr(pantauan_dasar, "_bangun_ulang", lambda *_a: pytest.fail("dibangun ulang lagi"))
    with pantauan_dasar.buka_tulis(path):
        pass
    assert jawaban == []


def test_penulis_serentak_di_db_lama_sama_sama_berhasil():
    path = _db_lama()
    hasil = []
    ulir = [threading.Thread(target=lambda n=n: hasil.append(
        pantauan_asal.simpan("akun_" + str(n) * 32, None, "iklan", WAKTU))) for n in range(1, 5)]
    for satu in ulir:
        satu.start()
    for satu in ulir:
        satu.join()
    assert hasil == [True] * 4 and len(_potret(path)[2]["asal_daftar"]) == 5


def test_db_lama_pendaftaran_dari_iklan_tercatat(mode_ortu):
    _db_lama()
    assert _post(mode_ortu, _form(mode_ortu, tujuan="nilai", dari="iklan"))[0] == 303
    assert sorted(b[2] for b in _asal()) == ["ig", "iklan"]


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_registration_ortu_http.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("registration_ortu_http.py",
     [('if "tujuan" in data and pantauan_asal.tujuan_sah(data["tujuan"]) is None:', "if False:")],
     "test_tujuan_asing"),
    ("pantauan_asal.py",
     [("except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as galat:",
       "except ZeroDivisionError as galat:")],
     "test_db_pantauan_rusak"),
    ("pantauan_asal.py",
     [("return kode if kode in pantauan_dasar.SUMBER_SAH else SUMBER_LAIN", "return kode")],
     "test_field_tersembunyi_dari or test_dari_asing"),
    ("pantauan_dasar.py",
     [("if _jumlah_baris(kon, nama) != _jumlah_baris(kon, lama):", "if False:")], "test_jumlah_baris_tidak_sama"),
    ("pantauan_dasar.py",
     [("    with transaksi(kon):\n        for nama in _tabel_usang(kon):",
       "    if True:\n        for nama in _tabel_usang(kon):")], "test_gagal_di_tabel_kedua"),
], ids=["tujuan_asing", "telan_galat", "allowlist_sumber", "hitung_baris", "satu_transaksi"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
