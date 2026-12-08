"""Tinjau sesi di shell Panel Guru v2 (P3 tahap 3d): tampilan, jejak, CSP, dan tujuan kembali.

Data sintetis; sakelar v2 dipasang lewat monkeypatch seperti `test_guru_anak_v2.py`. Harness mutasi
(`test_guru_tinjau_mutation.py`) menyalin berkas ini bersama `*_kit.py` dan `test_teacher_corrections.py`.
"""
from __future__ import annotations

import base64
import hashlib
import re
import sqlite3
import types
import urllib.parse
from dataclasses import dataclass

import pytest

import admin_store
import assistant_browser
import database
import guru_kembali
import guru_murid_baca
import guru_murid_http
import guru_panel_http
import jadwal_store as js
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan
import teacher_pages
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, id_akun, minta_mentah, server, tambah_anak  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_teacher_corrections import FormKoreksi

ADMIN = "admin_sintetis"
LOKASI = "https://meet.google.com/abc-defg-hij"
KINI = "2026-11-24T02:00:00"
TANGGAL_MINI = "2026-11-21"
TANGGAL_PRIVAT = "2026-11-25"
NAMA_RUMAH = "Anak Sintetis Rumah"
NAMA_ALFA = "Anak Sintetis Alfa"
NAMA_TITIPAN = "Anak Sintetis Titipan"
SHELL_V2 = 'aria-label="Menu Panel Guru"'
TOPBAR_V1 = 'class="menu-keluar-st"'
ID_TIDAK_ADA = 999_999
PESAN_HAPUS = "Sesi %d dihapus."
PESAN_CABUT = "Tautan sesi dicabut — sesi #%d tidak bisa lagi dibuka dari link lama."


def _ganti_sakelar(monkeypatch, v2: bool) -> None:
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: v2)


@pytest.fixture()
def v2_hidup(monkeypatch):
    _ganti_sakelar(monkeypatch, True)


@pytest.fixture()
def v2_mati(monkeypatch):
    _ganti_sakelar(monkeypatch, False)


@pytest.fixture()
def jadwal_siap(server, jam):  # noqa: F811
    jam.nilai = KINI
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)


@dataclass(frozen=True)
class Dunia:
    rumah: int  # pemilik A, tanpa order
    alfa: int  # pemilik A, Mini di kelompok A
    titipan: int  # pemilik B, Private di A
    sesi_rumah: int
    sesi_alfa: int
    sesi_titipan: int
    ord_titipan: str


def _sesi(server, siswa: int, seed: int, *, selesai: bool) -> int:
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, siswa, seed=seed, level="P3", jumlah_soal=1)
        if selesai:
            database.tandai_selesai(kon, sesi)
    return sesi


@pytest.fixture()
def dunia(server, jadwal_siap):
    rumah = tambah_anak(server, NAMA_RUMAH, "guru", None)
    alfa = tambah_anak(server, NAMA_ALFA, "guru", None)
    titipan = tambah_anak(server, NAMA_TITIPAN, "guru-b", None)
    guru_a = id_akun(AKUN_A)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelompok = js.buat_kelompok(kon, ADMIN, nama="Mini Sintetis", lokasi=LOKASI, guru_id=guru_a, kuota=5,
                                    tanggal=TANGGAL_MINI, jam="09:00", sekarang=kelas_kit.KINI)
        mini = kelas_kit.lunas(kon, alfa, "mini", n=1)
        js.tempatkan(kon, ADMIN, mini.order_id, kelompok_id=kelompok, sekarang=kelas_kit.SESUDAH_UPLOAD)
        privat = kelas_kit.lunas(kon, titipan, "private", n=4)
        js.tempatkan(kon, ADMIN, privat.order_id, guru_id=guru_a, tanggal=TANGGAL_PRIVAT, jam="10:00",
                     sekarang=kelas_kit.SESUDAH_UPLOAD)
        kon.commit()
    return Dunia(rumah=rumah, alfa=alfa, titipan=titipan,
                 sesi_rumah=_sesi(server, rumah, 81, selesai=True),
                 sesi_alfa=_sesi(server, alfa, 82, selesai=True),
                 sesi_titipan=_sesi(server, titipan, 83, selesai=True),
                 ord_titipan=privat.order_id)


def _lihat(server, sid: int, akun=AKUN_A):
    return server.minta(f"/sesi/{sid}", auth=akun)


def _sesi_berbukti(server, siswa: int, seed: int) -> int:
    """Sesi sudah dijawab dan dikonfirmasi guru, sehingga batalkan diizinkan (berbukti)."""
    sid = _sesi(server, siswa, seed, selesai=True)
    with server.buka() as kon:
        butir = dict(database.isi_sesi(kon, sid)[0])
        kunci = str(butir["sesi_soal_id"])
        data = {"jwb_" + kunci: butir["kunci"], "cara_" + kunci: "Aku menghitung.", "kode_" + kunci: ""}
        teacher_pages.simpan_sesi(kon, sid, data)
        database.konfirmasi_hasil(kon, sid, guru="guru")
    return sid


def _direview(server, sid: int):
    with server.buka() as kon:
        return kon.execute("SELECT direview FROM sesi WHERE id = ?", (sid,)).fetchone()[0]


def _pos(server, jalur: str, data=None):
    kode, _, header = minta_mentah(server, jalur, akun=AKUN_A, data=data if data is not None else {})
    return kode, header.get("Location", "")


def _pecah(lokasi: str):
    hasil = urllib.parse.urlsplit(lokasi)
    return hasil.path, urllib.parse.parse_qs(hasil.query)


# --- tampilan di shell v2 ---------------------------------------------------------------------------------


def test_guru_pemilik_tanpa_order_melihat_tinjauan_di_shell_v2(server, dunia, v2_hidup):
    kode, isi, _ = _lihat(server, dunia.sesi_rumah)
    assert kode == 200
    assert SHELL_V2 in isi
    assert TOPBAR_V1 not in isi
    assert "form-koreksi-%d" % dunia.sesi_rumah in isi
    assert 'href="/guru/anak/%d?tab=diagnosis"' % dunia.rumah in isi
    assert "Semua sesi" not in isi


def test_guru_penugasan_private_jejak_ke_order_murid(server, dunia, v2_hidup):
    kode, isi, _ = _lihat(server, dunia.sesi_titipan)
    assert kode == 200
    assert 'href="/guru/murid/%s?tab=diagnosis"' % dunia.ord_titipan in isi
    assert 'href="/guru/anak/%d?tab=diagnosis"' % dunia.titipan not in isi


def test_order_private_membuka_tab_diagnosis(server, dunia, v2_hidup):
    kode, isi, _ = server.minta("/guru/murid/%s?tab=diagnosis" % dunia.ord_titipan, auth=AKUN_A)
    assert kode == 200
    assert 'href="/guru/murid/%s?tab=diagnosis" aria-current="page"' % dunia.ord_titipan in isi


def test_guru_mini_jejak_ke_profil_anak(server, dunia, v2_hidup):
    kode, isi, _ = _lihat(server, dunia.sesi_alfa)
    assert kode == 200
    assert 'href="/guru/anak/%d?tab=diagnosis"' % dunia.alfa in isi


def test_sesi_terkonfirmasi_v2_tanpa_tombol_rencana_lama(server, dunia, monkeypatch):
    """Tombol rencana v1 (/anak/<id>?section=rencana) tidak ikut ke shell v2; jejak ke tab diagnosis cukup."""
    sid = _sesi_berbukti(server, dunia.rumah, 7)
    _ganti_sakelar(monkeypatch, False)
    _, isi_v1, _ = _lihat(server, sid)
    _ganti_sakelar(monkeypatch, True)
    kode, isi_v2, _ = _lihat(server, sid)
    assert 'class="panduan-rencana-st"' in isi_v1
    assert kode == 200 and SHELL_V2 in isi_v2
    assert 'class="panduan-rencana-st"' not in isi_v2
    assert "section=rencana" not in isi_v2
    assert 'href="/guru/anak/%d?tab=diagnosis"' % dunia.rumah in isi_v2


def test_form_koreksi_v2_memuat_field_sama_dengan_v1(server, dunia, monkeypatch):
    _ganti_sakelar(monkeypatch, False)
    _, isi_v1, _ = _lihat(server, dunia.sesi_rumah)
    _ganti_sakelar(monkeypatch, True)
    _, isi_v2, _ = _lihat(server, dunia.sesi_rumah)
    field_v1 = FormKoreksi(isi_v1, dunia.sesi_rumah).data
    assert field_v1
    assert FormKoreksi(isi_v2, dunia.sesi_rumah).data.keys() == field_v1.keys()


def test_v2_mati_keluaran_identik_dengan_tampilan_lama(server, dunia, v2_mati):
    kode, isi, _ = _lihat(server, dunia.sesi_rumah)
    with server.buka() as kon:
        acuan = teacher_pages.halaman_sesi_stitch(kon, dunia.sesi_rumah, peran="guru", pengguna="guru")
    acuan, _ = assistant_browser.lengkapi_respons(acuan)  # tahap kirim yang sama dengan web._kirim_privat
    assert kode == 200
    assert SHELL_V2 not in isi
    assert isi == acuan.decode()


def test_admin_tetap_tampilan_lama_saat_v2_hidup(server, dunia, v2_hidup):
    kode, isi, _ = _lihat(server, dunia.sesi_rumah, akun=AKUN_ADMIN)
    assert kode == 200
    assert TOPBAR_V1 in isi
    assert SHELL_V2 not in isi


def test_guru_lain_404_identik_tanpa_efek(server, dunia, v2_hidup):
    sebelum = _direview(server, dunia.sesi_rumah)
    kode, isi, _ = _lihat(server, dunia.sesi_rumah, akun=AKUN_B)
    acuan = _lihat(server, ID_TIDAK_ADA, akun=AKUN_B)
    assert kode == 404
    assert (kode, isi) == acuan[:2]
    assert _direview(server, dunia.sesi_rumah) == sebelum


def test_csp_halaman_v2_berhash_dan_tanpa_simpan(server, dunia, v2_hidup):
    kode, isi, header = minta_mentah(server, "/sesi/%d" % dunia.sesi_rumah, akun=AKUN_A)
    assert kode == 200 and SHELL_V2 in isi
    assert header["Cache-Control"] == "no-store"
    csp = header["Content-Security-Policy"]
    skrip = re.findall(r"<script>(.*?)</script>", isi, re.S)
    assert skrip
    for badan in skrip:
        harap = "'sha256-" + base64.b64encode(hashlib.sha256(badan.encode()).digest()).decode() + "'"
        assert harap in csp


def test_sesi_belum_dikirim_di_shell_v2_tetap_privat(server, dunia, v2_hidup):
    sid = _sesi(server, dunia.rumah, 84, selesai=False)
    kode, isi, header = minta_mentah(server, "/sesi/%d" % sid, akun=AKUN_A)
    assert kode == 200 and SHELL_V2 in isi
    assert header["Cache-Control"] == "no-store"
    assert "Content-Security-Policy" in header


def test_menu_v2_gagal_jatuh_ke_tampilan_lama(server, dunia, v2_hidup, monkeypatch):
    def gagal(_principal):
        raise sqlite3.OperationalError("uji: jadwal tidak terbaca")

    monkeypatch.setattr(guru_murid_http, "_menu_v2", gagal)
    kode, isi, _ = _lihat(server, dunia.sesi_rumah)
    assert kode == 200
    assert TOPBAR_V1 in isi
    assert SHELL_V2 not in isi


# --- tujuan kembali pada aksi ------------------------------------------------------------------------------


def test_batalkan_tanpa_v2_tetap_ke_profil_lama(server, dunia, v2_mati):
    sid = _sesi_berbukti(server, dunia.rumah, 91)
    kode, lokasi = _pos(server, "/sesi/%d/batalkan" % sid)
    assert kode == 303
    assert lokasi == "/anak/%d?section=rencana" % dunia.rumah


def test_batalkan_v2_mengarah_ke_tab_diagnosis(server, dunia, v2_hidup):
    sid = _sesi_berbukti(server, dunia.rumah, 92)
    kode, lokasi = _pos(server, "/sesi/%d/batalkan" % sid)
    assert kode == 303
    assert _pecah(lokasi) == ("/guru/anak/%d" % dunia.rumah, {"tab": ["diagnosis"], "pesan": ["sesi-dibatalkan"]})


def test_hapus_tanpa_v2_tetap_ke_riwayat_profil_lama(server, dunia, v2_mati):
    sid = _sesi(server, dunia.rumah, 93, selesai=False)
    kode, lokasi = _pos(server, "/sesi/%d/hapus" % sid, data={"konfirmasi": "1"})
    assert kode == 303
    harap = urllib.parse.urlencode({"section": "riwayat", "pesan": PESAN_HAPUS % sid})
    assert lokasi == "/anak/%d?%s" % (dunia.rumah, harap)


def test_hapus_v2_mengarah_ke_tab_diagnosis_dengan_pesan(server, dunia, v2_hidup):
    sid = _sesi(server, dunia.rumah, 94, selesai=False)
    kode, lokasi = _pos(server, "/sesi/%d/hapus" % sid, data={"konfirmasi": "1"})
    assert kode == 303
    assert _pecah(lokasi) == ("/guru/anak/%d" % dunia.rumah,
                              {"tab": ["diagnosis"], "pesan": ["sesi-dihapus"]})
    kode_tab, isi_tab, _ = server.minta(lokasi, auth=AKUN_A)  # kode pesan tampil sebagai kabar di tab v2
    assert kode_tab == 200 and "Sesi sudah dihapus." in isi_tab


def test_hapus_v2_penugasan_private_mengarah_ke_order(server, dunia, v2_hidup):
    sid = _sesi(server, dunia.titipan, 95, selesai=False)
    kode, lokasi = _pos(server, "/sesi/%d/hapus" % sid, data={"konfirmasi": "1"})
    assert kode == 303
    assert _pecah(lokasi) == ("/guru/murid/%s" % dunia.ord_titipan,
                              {"tab": ["diagnosis"], "pesan": ["sesi-dihapus"]})


def test_cabut_tanpa_v2_tetap_ke_riwayat_profil_lama(server, dunia, v2_mati):
    kode, lokasi = _pos(server, "/sesi/%d/cabut-tautan" % dunia.sesi_rumah)
    assert kode == 303
    harap = urllib.parse.urlencode({"section": "riwayat", "pesan": PESAN_CABUT % dunia.sesi_rumah,
                                    "sorot": dunia.sesi_rumah})
    assert lokasi == "/anak/%d?%s" % (dunia.rumah, harap)


def test_cabut_v2_mengarah_ke_tab_diagnosis_dengan_sorot(server, dunia, v2_hidup):
    kode, lokasi = _pos(server, "/sesi/%d/cabut-tautan" % dunia.sesi_rumah)
    assert kode == 303
    assert _pecah(lokasi) == ("/guru/anak/%d" % dunia.rumah, {
        "tab": ["diagnosis"], "pesan": ["tautan-dicabut"], "sorot": [str(dunia.sesi_rumah)],
    })
    kode_tab, isi_tab, _ = server.minta(lokasi, auth=AKUN_A)
    assert kode_tab == 200 and "Tautan sesi dicabut." in isi_tab


# --- unit guru_kembali -------------------------------------------------------------------------------------


def _guru():
    return types.SimpleNamespace(peran="guru", pengguna="guru", id_akun="id-guru-a")


@pytest.fixture()
def v2_nyala(monkeypatch):
    _ganti_sakelar(monkeypatch, True)


@pytest.mark.parametrize("principal", [
    None,
    types.SimpleNamespace(peran="admin", pengguna="pengelola", id_akun="id-admin"),
    types.SimpleNamespace(peran="murid", pengguna="feby", id_akun="id-murid"),
])
def test_profil_v2_none_untuk_peran_selain_guru(v2_nyala, principal):
    assert guru_kembali.profil_v2(principal, 1) is None


@pytest.mark.parametrize("siswa_id", [0, "1", True, None])
def test_profil_v2_none_untuk_id_siswa_tidak_kanonis(v2_nyala, siswa_id):
    assert guru_kembali.profil_v2(_guru(), siswa_id) is None


def test_profil_v2_none_saat_panel_v2_mati(monkeypatch):
    _ganti_sakelar(monkeypatch, False)
    assert guru_kembali.profil_v2(_guru(), 1) is None


def test_profil_v2_none_saat_profil_murid_mati(monkeypatch):
    _ganti_sakelar(monkeypatch, True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: False)
    assert guru_kembali.profil_v2(_guru(), 1) is None


@pytest.mark.parametrize("baris,harap", [
    ([{"order_id": "ord-mini", "siswa_id": 7, "paket": "mini"}], "/guru/anak/7"),
    ([{"order_id": "ord-private", "siswa_id": 7, "paket": "private"}], "/guru/murid/ord-private"),
    ([{"order_id": "ord-lain", "siswa_id": 8, "paket": "private"}], "/guru/anak/7"),
])
def test_profil_v2_memilih_order_private_milik_anak_ini(server, jadwal_siap, v2_nyala, monkeypatch,
                                                        baris, harap):
    monkeypatch.setattr(guru_murid_baca, "murid_saya", lambda kon, guru_id, kini: baris)
    assert guru_kembali.profil_v2(_guru(), 7) == harap


def test_galat_jadwal_memakai_profil_anak(server, jadwal_siap, v2_nyala, monkeypatch):
    def gagal(kon, guru_id, kini):
        raise sqlite3.OperationalError("uji: jadwal tidak terbaca")

    monkeypatch.setattr(guru_murid_baca, "murid_saya", gagal)
    assert guru_kembali.profil_v2(_guru(), 7) == "/guru/anak/7"


def test_tujuan_menyusun_pesan_dan_sorot(server, jadwal_siap, v2_nyala, monkeypatch):
    monkeypatch.setattr(guru_murid_baca, "murid_saya", lambda kon, guru_id, kini: [])
    assert guru_kembali.tujuan(_guru(), 7) == "/guru/anak/7?tab=diagnosis"
    assert guru_kembali.tujuan(_guru(), 7, pesan="Sesi 3 dihapus.", sorot=3) == (
        "/guru/anak/7?tab=diagnosis&pesan=Sesi%203%20dihapus.&sorot=3")


def test_tujuan_none_saat_v2_mati(monkeypatch):
    _ganti_sakelar(monkeypatch, False)
    assert guru_kembali.tujuan(_guru(), 7, pesan="Sesi 3 dihapus.") is None
