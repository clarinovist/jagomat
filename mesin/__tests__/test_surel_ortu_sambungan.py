"""Penyambungan email orang tua lewat HTTP nyata (plan 31 Des 2026, Tahap B). Data sintetis, tanpa jaringan.

`RESEND_API_KEY` dihapus conftest, jadi tidak ada satu pun email yang benar-benar dikirim.
"""
from __future__ import annotations

import json
import logging
import re

import pytest

import admin_bulk
import admin_maintenance
import admin_store
import akun_ortu_gate
import akun_ortu_store as ortu
import auth
import auth_http
import database
import guru_catatan_dasar as catatan
import guru_izin
import guru_izin_aturan
import laju_masuk
import pengaturan_les
import pesanan_alur
import sessions
import surel_ortu_alamat as alamat
import surel_ortu_dasar as dasar
import surel_ortu_kirim
import surel_ortu_momen
import tautan_ortu_dasar
import tka_soal
import test_admin_guru_serah as serah
from admin_ortu_kit import SANDI_ADMIN, aksi, masuk, minta, token_dari
from akun_ortu_kit import KINI, KOORDINATOR, SANDI, WA, daftarkan, mulai, pasang_pin, siapkan_lembaga
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from kelas_kit import AKUN_A
from surel_ortu_kit import baca_semua, keadaan_db, kiriman
from test_admin_guru_serah import admin, siap  # noqa: F401
from test_jadwal_admin_http import _aktif, _buat_kelompok, _tempat_mini

SUREL = "bunda.sintetis@contoh.test"
SUREL_LAIN = "ayah.sintetis@contoh.test"
RUTE = "/orang-tua/email"
NAMA_ANAK = "Raka Sintetis"
LINTAS_SITUS = ({"Sec-Fetch-Site": "cross-site"}, {"Origin": "https://jahat.contoh.test"})


@pytest.fixture
def uji(tmp_path, monkeypatch):
    """Server nyata dengan pendaftaran akun orang tua menyala."""
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.delenv("FUNNEL_AKTIF", raising=False)
    s = ServerUji(tmp_path, monkeypatch)
    lembaga_id = siapkan_lembaga()
    s.lembaga = lembaga_id
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    monkeypatch.setenv("OSN_LEMBAGA_ANTREAN", str(lembaga_id))
    with s.buka() as kon:
        pengaturan_les.simpan(kon, {akun_ortu_gate.KUNCI: "1"}, "admin-sintetis", "2026-12-24T00:00:00")
    try:
        yield s
    finally:
        s.berhenti()


@pytest.fixture
def keluarga(uji):
    """Akun orang tua dengan satu anak, PIN terpasang, belum punya alamat email."""
    hasil = daftarkan(uji.lembaga)
    pasang_pin(hasil)
    return hasil


def _form(uji, **ubah) -> dict:
    kode, isi, _ = minta(uji, "/daftar")
    assert kode == 200
    token = re.search(r'name="token_form" value="([^"]+)"', isi).group(1)
    data = dict(wa=WA, email=SUREL, sandi=SANDI, nama_lengkap=NAMA_ANAK, kelas_sekolah="4", setuju="1",
                token_form=token)
    return {**data, **ubah}


def _daftar(uji, data):
    return minta(uji, "/daftar", data=data)


def _akun_ortu() -> list:
    return [a["id_akun"] for a in auth.muat_akun() if a.get("peran") == auth.PERAN_ORANG_TUA]


def _alamat_tersimpan() -> list:
    return baca_semua("SELECT id_akun, alamat, status FROM alamat")


def _token_konfirmasi() -> str:
    return baca_semua("SELECT token_konfirmasi FROM alamat")[0][0]


def _simpan_aktif(id_akun: str, surel: str = SUREL) -> None:
    alamat.simpan(id_akun, surel, "2026-12-20T03:00:00")
    assert alamat.konfirmasi(alamat.ambil(id_akun).token_konfirmasi, "2026-12-20T03:01:00")


def mulai_token(hasil) -> str:
    """Sesi orang tua baru untuk akun buatan `daftarkan`."""
    return sessions.buat_dari_principal(hasil.principal)


def _rusak(tmp_path, monkeypatch) -> None:
    """DB email menunjuk ke direktori: setiap baca dan tulis gagal."""
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path))


# ── Pendaftaran ─────────────────────────────────────────────────────────


def test_daftar_menyimpan_alamat_menunggu_dan_satu_konfirmasi(uji):
    kode, _, tajuk = _daftar(uji, _form(uji))
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin")
    (id_akun,) = _akun_ortu()
    assert _alamat_tersimpan() == [(id_akun, SUREL, dasar.STATUS_MENUNGGU)]
    assert kiriman("jenis", "id_akun") == [(dasar.JENIS_KONFIRMASI, id_akun)]


@pytest.mark.parametrize("surel", ["", "   ", "bukan-alamat", "a@b", '"><b>x@contoh.test', None])
def test_email_kosong_atau_tidak_sah_ditolak_tanpa_efek(uji, surel):
    data = _form(uji)
    data = {k: v for k, v in data.items() if k != "email"} if surel is None else {**data, "email": surel}
    sebelum = auth.BERKAS_SANDI.read_bytes()
    kode, isi, _ = _daftar(uji, data)
    assert kode != 303 and "Alamat email belum sah. Periksa lagi penulisannya." in isi
    assert "<b>x" not in isi
    assert auth.BERKAS_SANDI.read_bytes() == sebelum and _akun_ortu() == []
    with uji.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM kontak_akun").fetchone()[0] == 0
    assert keadaan_db() == ([], [])


def test_galat_db_email_tidak_menggagalkan_pendaftaran(uji, tmp_path, monkeypatch, caplog):
    _rusak(tmp_path, monkeypatch)
    caplog.set_level(logging.WARNING)
    kode, _, tajuk = _daftar(uji, _form(uji))
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin") and len(_akun_ortu()) == 1
    assert "email orang tua" in caplog.text.lower() and SUREL not in caplog.text


def test_kirim_ulang_token_sama_tidak_menggandakan_atau_menimpa(uji):
    data = _form(uji)
    assert _daftar(uji, data)[0] == 303
    assert _daftar(uji, data)[0] == 303
    assert len(kiriman("kunci")) == 1
    (id_akun,) = _akun_ortu()
    _simpan_aktif(id_akun, SUREL_LAIN)                 # diganti dan dikonfirmasi sesudah daftar
    sebelum = keadaan_db()
    assert _daftar(uji, data)[0] == 303
    assert keadaan_db() == sebelum
    assert _alamat_tersimpan() == [(id_akun, SUREL_LAIN, dasar.STATUS_AKTIF)]


def test_nomor_sudah_terdaftar_tidak_menyimpan_alamat(uji):
    assert _daftar(uji, _form(uji))[0] == 303
    sebelum = keadaan_db()
    kode, _, _ = _daftar(uji, _form(uji, email=SUREL_LAIN, sandi="sandi-lain-sintetis"))
    assert kode != 303
    assert keadaan_db() == sebelum


# ── Email "akun sudah jadi" ─────────────────────────────────────────────


def _data_konfirmasi() -> list:
    return [json.loads(b[0]) for b in kiriman("data")]


@pytest.mark.parametrize("terbuka, ubah, harap", [
    (True, {}, {"baru": 1}),
    (True, {"kelas_sekolah": "6"}, {"baru": 1, "tka": 1}),
    (True, {"untuk": "tka"}, {"baru": 1, "tka": 1}),
    (False, {"kelas_sekolah": "6"}, {"baru": 1}),
    (False, {"untuk": "tka"}, {"baru": 1}),
], ids=["biasa", "kelas-6", "dari-tryout", "kelas-6-tka-tertutup", "tryout-tka-tertutup"])
def test_daftar_menandai_konfirmasi_akun_baru(uji, monkeypatch, terbuka, ubah, harap):
    monkeypatch.setattr(tka_soal, "terbuka", lambda: terbuka)
    assert _daftar(uji, _form(uji, **ubah))[0] == 303
    assert _data_konfirmasi() == [harap]


def test_galat_menghitung_tka_tidak_menggagalkan_daftar_atau_email(uji, monkeypatch, caplog):
    def rusak():
        raise RuntimeError("rahasia-sintetis")

    monkeypatch.setattr(tka_soal, "terbuka", rusak)
    caplog.set_level(logging.WARNING)
    kode, _, tajuk = _daftar(uji, _form(uji, kelas_sekolah="6"))
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin")
    assert _data_konfirmasi() == [{"baru": 1}]
    assert "RuntimeError" in caplog.text and "rahasia" not in caplog.text


# ── Tautan publik ───────────────────────────────────────────────────────


def _kepala_tautan(tajuk) -> None:
    assert tajuk["Cache-Control"] == "no-store"
    assert tajuk["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in tajuk["Content-Security-Policy"]


def test_konfirmasi_get_tanpa_efek_lalu_post_mengaktifkan(uji):
    _daftar(uji, _form(uji))
    jalur = "/surel/konfirmasi/" + _token_konfirmasi()
    sebelum = keadaan_db()
    kode, isi, tajuk = minta(uji, jalur)
    assert kode == 200 and SUREL not in isi and keadaan_db() == sebelum
    _kepala_tautan(tajuk)
    kode, isi, tajuk = minta(uji, jalur, data={})
    assert kode == 200 and SUREL not in isi
    _kepala_tautan(tajuk)
    assert _alamat_tersimpan()[0][2] == dasar.STATUS_AKTIF


def test_berhenti_get_tanpa_efek_lalu_post_menghentikan(uji, keluarga):
    _simpan_aktif(keluarga.principal.id_akun)
    jalur = "/surel/berhenti/" + baca_semua("SELECT token_berhenti FROM alamat")[0][0]
    sebelum = keadaan_db()
    assert minta(uji, jalur)[0] == 200 and keadaan_db() == sebelum
    assert minta(uji, jalur, data={})[0] == 200
    assert _alamat_tersimpan()[0][2] == dasar.STATUS_BERHENTI


@pytest.mark.parametrize("kepala", LINTAS_SITUS)
def test_post_lintas_situs_ke_rute_berkuki_ditolak_tanpa_efek(uji, keluarga, kepala):
    alamat.simpan(keluarga.principal.id_akun, SUREL, "2026-12-20T03:00:00")
    token = mulai_token(keluarga)
    sebelum = keadaan_db()
    assert minta(uji, RUTE, token=token, data={"email": SUREL_LAIN, "sandi": SANDI}, header=kepala)[0] == 403
    assert keadaan_db() == sebelum


def test_tautan_email_berjalan_di_peramban_lama_dengan_origin_null(uji):
    """Token 256-bit di path adalah wewenangnya; peramban lama mengirim `Origin: null` tanpa Fetch Metadata."""
    _daftar(uji, _form(uji))
    kepala = {"Origin": "null"}
    sebelum = keadaan_db()
    assert minta(uji, "/surel/konfirmasi/" + "0" * 64, data={}, header=kepala)[0] == 404
    assert keadaan_db() == sebelum
    assert minta(uji, "/surel/konfirmasi/" + _token_konfirmasi(), data={}, header=kepala)[0] == 200
    assert _alamat_tersimpan()[0][2] == dasar.STATUS_AKTIF


# ── Batas konfirmasi dari form daftar, per IP ───────────────────────────


def test_daftar_melewati_batas_ip_tetap_303_tanpa_konfirmasi(uji):
    for n in range(laju_masuk.BATAS_GAGAL + 1):
        data = _form(uji, wa="62812000001%02d" % n, email="ortu%d@contoh.test" % n)
        kode, _, tajuk = _daftar(uji, data)
        assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin"), n
    assert len(_alamat_tersimpan()) == laju_masuk.BATAS_GAGAL + 1
    assert {b[2] for b in _alamat_tersimpan()} == {dasar.STATUS_MENUNGGU}
    assert len(kiriman("kunci")) == laju_masuk.BATAS_GAGAL
    assert laju_masuk.sedang_diblokir("surel:daftar", "127.0.0.1")
    assert not laju_masuk.sedang_diblokir("daftar:ortu", "127.0.0.1")
    assert masuk(uji, "6281200000100", SANDI)[0] == 303  # batas email tidak menahan login


# ── /orang-tua/email menurut peran ──────────────────────────────────────


def test_orang_tua_menyimpan_alamat_sendiri_dan_halaman_menyamarkannya(uji, keluarga):
    token = mulai_token(keluarga)
    kode, isi, tajuk = minta(uji, RUTE, token=token)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    kode, _, tajuk = minta(uji, RUTE, token=token, data={"email": SUREL, "sandi": SANDI})
    assert (kode, tajuk["Location"]) == (303, RUTE)
    assert _alamat_tersimpan() == [(keluarga.principal.id_akun, SUREL, dasar.STATUS_MENUNGGU)]
    assert SUREL not in minta(uji, RUTE, token=token)[1]


def _token_peran(peran: str, keluarga):
    if peran == "anonim":
        return None
    if peran == "mode_anak":
        return mulai(keluarga)[1]
    nama, sandi = {"murid": ("feby", SANDI_MURID), "guru": ("guru", SANDI_GURU),
                   "admin": ("admin-sintetis", SANDI_ADMIN)}[peran]
    return token_dari(nama, sandi)


@pytest.mark.parametrize("peran", ["anonim", "mode_anak", "murid", "guru", "admin"])
def test_peran_lain_tidak_bisa_membaca_atau_mengubah_alamat(uji, keluarga, peran):
    _simpan_aktif(keluarga.principal.id_akun)
    token = _token_peran(peran, keluarga)
    sebelum = keadaan_db()
    kode_get, isi, _ = minta(uji, RUTE, token=token)
    assert kode_get in (303, 401, 404) and "contoh.test" not in isi
    for data in ({"email": SUREL_LAIN, "sandi": SANDI}, {"aksi": "berhenti"}, {"aksi": "ulang"}):
        kode, isi, _ = minta(uji, RUTE, token=token, data=data)
        assert kode in (303, 401, 404) and "contoh.test" not in isi
    assert keadaan_db() == sebelum


# ── Alamat tidak bocor ──────────────────────────────────────────────────


def _bebas_alamat(uji, jalur: str, token=None) -> int:
    """Kode halaman akhir (satu pengalihan diikuti) sesudah memastikan alamat tidak ada di isi atau kepala."""
    kode, isi, tajuk = minta(uji, jalur, token=token)
    for bagian in (SUREL, SUREL.split("@")[0], "@contoh.test"):
        assert bagian not in isi and bagian not in str(tajuk), jalur
    if kode == 303 and not tajuk["Location"].startswith("/masuk"):
        return _bebas_alamat(uji, tajuk["Location"], token)
    return kode


def test_alamat_tidak_tampil_di_sisi_anak_tautan_dan_guru(uji, keluarga, tmp_path, monkeypatch):
    import daftar_anak_gate
    import tautan_ortu_token
    _simpan_aktif(keluarga.principal.id_akun)
    monkeypatch.setenv(tautan_ortu_token.ENV_KUNCI, "ab" * 32)
    monkeypatch.setenv(tautan_ortu_dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    tautan = tautan_ortu_dasar.pastikan_tautan(keluarga.siswa_id, AKUN_A)
    beranda = _bebas_alamat(uji, "/orang-tua", token=mulai_token(keluarga))
    anak = mulai(keluarga)[1]
    assert beranda == 200
    assert _bebas_alamat(uji, "/murid", token=anak) == 200
    _bebas_alamat(uji, "/murid/orang-tua", token=anak)
    assert _bebas_alamat(uji, "/ortu/" + tautan) == 200
    guru = token_dari(KOORDINATOR, "sandi-koordinator-sintetis")
    assert _bebas_alamat(uji, auth_http.beranda_peran("guru"), token=guru) == 200
    assert _bebas_alamat(uji, "/anak/%d" % keluarga.siswa_id, token=guru) == 200


# ── Beranda orang tua ───────────────────────────────────────────────────


def test_kartu_ajakan_mengikuti_status_alamat(uji, keluarga):
    token, id_akun = mulai_token(keluarga), keluarga.principal.id_akun
    isi = minta(uji, "/orang-tua", token=token)[1]
    assert "Terima kabar lewat email" in isi and "Isi email" in isi
    alamat.simpan(id_akun, SUREL, "2026-12-20T03:00:00")
    isi = minta(uji, "/orang-tua", token=token)[1]
    assert "Cek konfirmasi" in isi and "Isi email" not in isi
    assert alamat.konfirmasi(_token_konfirmasi(), "2026-12-20T03:01:00")
    isi = minta(uji, "/orang-tua", token=token)[1]
    assert "Terima kabar lewat email" not in isi and RUTE in isi


def test_beranda_tetap_terbuka_tanpa_kartu_saat_db_email_rusak(uji, keluarga, tmp_path, monkeypatch):
    _rusak(tmp_path, monkeypatch)
    kode, isi, _ = minta(uji, "/orang-tua", token=mulai_token(keluarga))
    assert kode == 200 and "Terima kabar lewat email" not in isi


# ── Login, hapus akun, pemeliharaan ─────────────────────────────────────


def test_login_mencatat_aktivitas_alamat(uji, keluarga):
    _simpan_aktif(keluarga.principal.id_akun)
    with dasar.buka_tulis() as kon:
        kon.execute("UPDATE alamat SET aktivitas_terakhir = '2026-01-01T00:00:00'")
    assert masuk(uji, WA, SANDI) == (303, "/orang-tua")
    assert baca_semua("SELECT aktivitas_terakhir FROM alamat")[0][0] > "2026-01-01T00:00:00"


def test_login_tetap_berhasil_saat_db_email_rusak(uji, keluarga, tmp_path, monkeypatch):
    _rusak(tmp_path, monkeypatch)
    assert masuk(uji, WA, SANDI) == (303, "/orang-tua")


@pytest.mark.parametrize("gagal", [False, True])
def test_hapus_akun_lewat_admin_membuang_alamat_dan_antrean(uji, keluarga, monkeypatch, gagal):
    id_akun = keluarga.principal.id_akun
    alamat.simpan(id_akun, SUREL, "2026-12-20T03:00:00")
    if gagal:
        def rusak(*_a, **_k):
            raise dasar.GalatSurelOrtu("rahasia-sintetis")
        monkeypatch.setattr(alamat, "hapus", rusak)
    kode, _, _ = aksi(uji, token_dari("admin-sintetis", SANDI_ADMIN), keluarga.siswa_id, "hapus")
    assert kode == 303 and id_akun not in _akun_ortu()
    assert (keadaan_db() == ([], [])) is (not gagal)


def test_pemeliharaan_memicu_kiriman_dan_galatnya_tidak_menggagalkan(tmp_path, monkeypatch, capsys):
    jalur_admin, transient = tmp_path / "admin.db", tmp_path / "transient.db"
    belajar, sandi = tmp_path / "belajar.db", tmp_path / "sandi.json"
    admin_store.siapkan(jalur_admin, sekarang=1)
    admin_bulk.siapkan_transient(transient)
    database.siapkan(belajar)
    panggilan = []
    monkeypatch.setattr(surel_ortu_kirim, "jalankan_latar", lambda: panggilan.append(1))
    admin_maintenance.jalankan(jalur_admin, transient, sekarang=KINI)
    assert panggilan == []                             # tanpa path server: tidak ada kiriman
    admin_maintenance.jalankan(jalur_admin, transient, sekarang=KINI, path_kontak_db=belajar, path_auth_kontak=sandi)
    assert panggilan == [1]

    def rusak():
        raise RuntimeError("rahasia-sintetis")

    monkeypatch.setattr(surel_ortu_kirim, "jalankan_latar", rusak)
    hasil = admin_maintenance.jalankan(jalur_admin, transient, sekarang=KINI, path_kontak_db=belajar,
                                       path_auth_kontak=sandi)
    err = capsys.readouterr().err
    assert hasil.audit_dihapus == 0 and "Email orang tua tertunda" in err and "rahasia" not in err


# ── Momen jadwal dan catatan dari data asli ─────────────────────────────


def _sambungkan_wali(siswa_ids) -> None:
    with database.buka() as kon:
        ortu.daftarkan_login(kon, AKUN_A, "6281200000001", KINI)
        for siswa_id in siswa_ids:
            ortu.sambungkan(kon, AKUN_A, siswa_id, serah._id(serah.AKUN_ADMIN[0]), "uji sintetis", KINI)


def _anak_sampai_dua() -> None:
    with database.buka() as kon:
        ada = {b[0] for b in kon.execute("SELECT id FROM siswa")}
        while not {1, 2} <= ada:
            ada.add(database.tambah_siswa(kon, "Anak Sintetis %d" % len(ada), "P4", pemilik="guru"))


def _catatan_les(siswa_id: int) -> None:
    catatan.catat(catatan.bentuk_baris(
        pertemuan_ref="kor_" + "f" * 32 + ":1", mulai="2026-11-19T02:00:00", pertemuan_ke=1,
        guru_akun=serah._id("guru-x"), materi=["Pembulatan"], catatan_anak_ortu={siswa_id: "Catatan"},
        catatan_kelompok=None, status="terkirim", dibuat="2026-11-19T05:00:00"))


def test_momen_jadwal_dan_catatan_dibaca_dari_data_asli(siap, admin, tmp_path, monkeypatch):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    _anak_sampai_dua()
    _sambungkan_wali([1, 2])
    pids = [p[0] for p in serah._item(oid=serah._tempatkan(siap, admin, siswa=1)).pertemuan]
    admin_id = serah._id(serah.AKUN_ADMIN[0])
    guru_izin.tetapkan_pengganti(pids[0], izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=serah._id("guru-x"),
                                 oleh=admin_id, kini=serah.KINI)
    guru_izin.tetapkan_banyak(pids[1:], cara=guru_izin.CARA_GANTI_GURU, guru_id=serah._id("guru-y"),
                              oleh=admin_id, kini=serah.KINI)
    monkeypatch.setattr(pesanan_alur, "_sekarang", lambda: serah.KINI)  # waktu penempatan ikut jam tes
    kelompok = _buat_kelompok(siap, admin, nama="Mini A")
    assert _tempat_mini(siap, admin, _aktif("mini", 2, 2), kelompok)[0] == 303
    _catatan_les(1)
    momen = surel_ortu_momen.momen_berakun(serah.KINI)
    jadwal = {(m.jenis, m.siswa_id) for akun, m in momen if akun == AKUN_A}
    assert {(dasar.JENIS_PENGGANTI, 1), (dasar.JENIS_GURU_BARU, 1), (dasar.JENIS_KELOMPOK, 2),
            (dasar.JENIS_CATATAN, 1)} <= jadwal
    assert len({m.kunci for _, m in momen}) == len(momen)
