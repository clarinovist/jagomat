"""P9-3 (KP-27): tawar pengganti dari kartu Ketersediaan, terima otomatis, jalur <24 jam, pengingat 3 jam."""
from __future__ import annotations

import logging
import re

import pytest

import admin_http
import admin_security
import auth
import guru_izin
import guru_izin_aturan
import guru_pengganti
import guru_pengganti_tawar as gpt
import jadwal_dasar as jd
import kelas_kit
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, minta_mentah
from kelas_http_kit import baca_admin, jam, kidup, kmati, server  # noqa: F401
from test_sisa_mockup_admin_http import (  # noqa: F401
    KAPASITAS, TAK_ADA, _aktif_private, _kunci_admin, _penempatan_guru, guru_a_luas, jam_tetap, siap)


@pytest.fixture()
def tawar_hidup(siap, monkeypatch, tmp_path):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(gpt, "aktif", lambda: True)
    monkeypatch.setenv(gpt.ENV_BERKAS_DB, str(tmp_path / "guru-pengganti-uji.db"))


def _token(cookie, aksi, isi):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie), "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi)}


@pytest.fixture()
def skenario(siap, guru_a_luas, jam_tetap, jam, tawar_hidup):
    """Private milik guru B (dipilih sistem), izin guru B disetujui pada tanggal pertemuan pertama, guru A kosong."""
    admin = login_admin(siap)
    oid = _aktif_private()
    assert _kunci_admin(siap, admin, oid) == 303
    guru_b = auth.cari_akun("guru-b")["id_akun"]
    assert _penempatan_guru(oid) == [guru_b]
    p = baca_admin("SELECT id, mulai, menit FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai", (oid,))[0]
    izin_id = guru_izin.ajukan(guru_b, jd.tanggal_wib(p["mulai"]).isoformat(), "Acara keluarga", kini=kelas_kit.KINI)
    guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh="admin-uji", kini=kelas_kit.KINI)
    return {"siap": siap, "admin": admin, "oid": oid, "pid": int(p["id"]), "mulai": p["mulai"], "izin": izin_id,
            "guru_a": guru_a_luas, "guru_b": guru_b, "jam": jam}



KAPASITAS_AKSI = KAPASITAS + "?aksi="
SETUJU = guru_izin.PUTUSAN_SETUJU
AKUN_TAK_ADA = "akun_" + "0" * 32


def _kirim(s, aksi, isi, **isian):
    data = _token(s["admin"], aksi, isi)
    data.update(isian)
    return minta_admin(s["siap"], KAPASITAS_AKSI + aksi, s["admin"], data)[0]


def _isi_sesi(s):
    return {"target_id": s["pid"], "target_revisi": s["izin"]}


def _tawar(s, guru, **isian):
    return _kirim(s, "izin_tawar", _isi_sesi(s), guru_id=guru, **isian)


def _langsung(s, guru, **isian):
    return _kirim(s, "izin_pengganti", _isi_sesi(s), guru_id=guru, **isian)


def _jauh(s):
    """Waktu sebelum sesi lebih dari 24 jam (bawaan skenario: 5 jam sebelum sesi = mendadak)."""
    s["jam"].nilai = "2026-11-21T03:00:00"


def _halaman(s) -> str:
    kode, isi, _ = minta_admin(s["siap"], KAPASITAS, s["admin"])
    assert kode == 200
    return isi


def _tak_berubah(s):
    assert gpt.semua_tawaran() == []
    assert guru_izin.penanganan() == {}
    assert guru_pengganti.peta() == {}


# --- kartu -------------------------------------------------------------------------------------------

def test_kartu_keputusan_sesi_jauh_hanya_menawarkan(skenario):
    s = skenario
    _jauh(s)
    isi = _halaman(s)
    assert "Perlu keputusan" in isi and "Tawarkan ke guru" in isi
    assert 'name="guru_setuju"' not in isi and "Tetapkan pengganti" not in isi


def test_kartu_keputusan_sesi_mendadak_memuat_kotak_guru_setuju(skenario):
    s = skenario
    isi = _halaman(s)
    assert 'name="guru_setuju"' in isi and "Tetapkan pengganti" in isi
    assert "Tawarkan ke guru" in isi


def test_sakelar_tawar_mati_kartu_lama_dan_aksi_baru_404(skenario, monkeypatch):
    s = skenario
    monkeypatch.setattr(gpt, "aktif", lambda: False)
    isi = _halaman(s)
    assert "Perlu keputusan" not in isi and "Tetapkan pengganti dan kabari orang tua" in isi
    assert "Tawarkan ke guru" not in isi
    acuan = minta_mentah(s["siap"], TAK_ADA, None)[0]
    for aksi in ("izin_tawar", "tawar_batal", "tawar_konfirmasi"):
        assert _kirim(s, aksi, _isi_sesi(s), guru_id=s["guru_a"]) == acuan == 404
    _tak_berubah(s)


def test_sakelar_tawar_mati_tetapkan_langsung_tetap_bekerja_seperti_dulu(skenario, monkeypatch):
    s = skenario
    _jauh(s)
    monkeypatch.setattr(gpt, "aktif", lambda: False)
    assert _langsung(s, s["guru_a"]) == 303
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]


# --- tawar -------------------------------------------------------------------------------------------

def test_tawar_menyimpan_izin_dan_tidak_memindahkan_kepemilikan(skenario):
    s = skenario
    assert _tawar(s, s["guru_a"]) == 303
    [t] = gpt.semua_tawaran()
    assert (t["status"], t["izin_id"], t["pertemuan_id"], t["guru_asal"], t["guru_id"]) == (
        gpt.STATUS_DITAWARKAN, s["izin"], s["pid"], s["guru_b"], s["guru_a"])
    assert guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


@pytest.mark.parametrize("pilih", ["guru_b", "tak_ada", "admin"])
def test_tawar_calon_tidak_sah_409_tanpa_efek(skenario, pilih):
    s = skenario
    guru = {"guru_b": s["guru_b"], "tak_ada": AKUN_TAK_ADA, "admin": auth.cari_akun(AKUN_ADMIN[0])["id_akun"]}[pilih]
    assert _tawar(s, guru) == 409
    _tak_berubah(s)


def test_tawar_guru_yang_juga_izin_hari_itu_409(skenario):
    s = skenario
    izin_a = guru_izin.ajukan(s["guru_a"], "2026-11-23", "Sakit", kini=kelas_kit.KINI)
    guru_izin.putus(izin_a, SETUJU, oleh="admin-uji", kini=kelas_kit.KINI)
    assert _tawar(s, s["guru_a"]) == 409
    assert gpt.semua_tawaran() == []


def test_tawar_sesi_yang_sudah_ditangani_409(skenario):
    s = skenario
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh="admin-uji", kini=kelas_kit.KINI)
    assert _tawar(s, s["guru_a"]) == 409
    assert gpt.semua_tawaran() == []


def test_tawar_izin_dari_form_diabaikan_hanya_tinjauan_yang_dipakai(skenario):
    s = skenario
    assert _tawar(s, s["guru_a"], pertemuan_id="999", izin_id="999") == 400
    assert gpt.semua_tawaran() == []
    assert _kirim(s, "izin_tawar", {"target_id": 999999, "target_revisi": s["izin"]}, guru_id=s["guru_a"]) == 404
    assert _kirim(s, "izin_tawar", {"target_id": s["pid"], "target_revisi": 999}, guru_id=s["guru_a"]) == 404
    assert gpt.semua_tawaran() == []


def test_tawar_token_aksi_lain_403_tanpa_efek(skenario):
    s = skenario
    data = _token(s["admin"], "izin_pengganti", _isi_sesi(s))
    data["guru_id"] = s["guru_a"]
    assert minta_admin(s["siap"], KAPASITAS_AKSI + "izin_tawar", s["admin"], data)[0] == 403
    _tak_berubah(s)


def test_tawar_tanpa_guru_id_400(skenario):
    s = skenario
    data = _token(s["admin"], "izin_tawar", _isi_sesi(s))
    assert minta_admin(s["siap"], KAPASITAS_AKSI + "izin_tawar", s["admin"], data)[0] == 400
    assert gpt.semua_tawaran() == []


def test_post_non_admin_404_identik(skenario):
    s = skenario
    acuan = minta_mentah(s["siap"], TAK_ADA, None)[:2]
    for aksi in ("izin_tawar", "tawar_batal", "tawar_konfirmasi"):
        assert minta_mentah(s["siap"], KAPASITAS_AKSI + aksi, None)[:2] == acuan


# --- tetapkan langsung <24 jam ---------------------------------------------------------------------------

def test_langsung_sesi_jauh_ditolak_walau_guru_setuju_dicentang(skenario):
    s = skenario
    _jauh(s)
    assert _langsung(s, s["guru_a"], guru_setuju="1") == 409
    _tak_berubah(s)


@pytest.mark.parametrize("nilai", [None, "", "0", "on"])
def test_langsung_mendadak_tanpa_persetujuan_guru_400_tanpa_efek(skenario, nilai):
    s = skenario
    isian = {} if nilai is None else {"guru_setuju": nilai}
    assert _langsung(s, s["guru_a"], **isian) == 400
    _tak_berubah(s)


def test_langsung_mendadak_dengan_persetujuan_menetapkan_dan_mencatat_log(skenario, caplog):
    s = skenario
    with caplog.at_level(logging.WARNING):
        assert _langsung(s, s["guru_a"], guru_setuju="1") == 303
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    [catatan] = [r.getMessage() for r in caplog.records if "ditetapkan langsung" in r.getMessage()]
    assert "pertemuan=%d" % s["pid"] in catatan and s["guru_a"] in catatan and "Anak" not in catatan


def test_langsung_guru_yang_tidak_kosong_tetap_409(skenario):
    s = skenario
    assert _langsung(s, s["guru_b"], guru_setuju="1") == 409
    _tak_berubah(s)


# --- terima otomatis (domain) ------------------------------------------------------------------------------

def _ditawari(s):
    return gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], s["guru_a"], "admin-uji", s["jam"].nilai)


def _status(tid):
    return next(t["status"] for t in gpt.semua_tawaran() if t["id"] == tid)


def test_terima_langsung_terjadwal_dan_menutup_tawaran_lain(skenario):
    s = skenario
    tid = _ditawari(s)
    lain = gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], auth.cari_akun(AKUN_ADMIN[0])["id_akun"], "admin-uji", s["jam"].nilai)
    hasil = gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)
    assert hasil["status"] == gpt.STATUS_DIKONFIRMASI and hasil["oleh"] == s["guru_a"]
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"]
    assert _status(lain) == gpt.STATUS_BATAL


def test_terima_memberi_akses_terbatas_k5_tanpa_konfirmasi_admin(skenario):
    import admin_store
    import jadwal_store as js
    s = skenario
    gpt.respons_guru(_ditawari(s), s["guru_a"], True, s["jam"].nilai)
    with js.buka(admin_store.BAWAAN) as kon:
        info = gpt.akses_terbatas_pengganti(kon, s["guru_a"], s["pid"], s["jam"].nilai)
        assert info is not None and info["terkirim"] is False and info["target"].startswith("Private")
        assert gpt.akses_terbatas_pengganti(kon, s["guru_b"], s["pid"], s["jam"].nilai) is None


def test_terima_urutan_periksa_lalu_tetapkan_lalu_dikonfirmasi(skenario):
    s = skenario
    tid = _ditawari(s)
    lihat = {}

    def pemeriksa(pertemuan, izin, guru, path_izin):
        lihat["penanganan"] = dict(guru_izin.penanganan())  # sebelum penetapan: masih kosong

    gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=pemeriksa)
    assert lihat == {"penanganan": {}}
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI and s["pid"] in guru_izin.penanganan()


@pytest.mark.parametrize("galat", [jd.JadwalKonflik("x"), LookupError("x"), OSError("x"), RuntimeError("x")])
def test_terima_pemeriksaan_gagal_tetap_diterima_tanpa_penanganan(skenario, galat):
    s = skenario
    tid = _ditawari(s)

    def pemeriksa(*_a):
        raise galat

    hasil = gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=pemeriksa)
    assert hasil["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


def test_terima_penetapan_gagal_tetap_diterima(skenario, tmp_path):
    s = skenario
    tid = _ditawari(s)
    hasil = gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, path_izin=tmp_path, pemeriksa=lambda *_a: None)
    assert hasil["status"] == gpt.STATUS_DITERIMA


def test_tolak_tidak_memeriksa_dan_tidak_memindahkan(skenario):
    s = skenario
    tid = _ditawari(s)
    dipanggil = []

    def pemeriksa(*_a):
        dipanggil.append(1)  # lolos: kalau tolak ikut menerapkan, penanganan akan tertulis

    assert gpt.respons_guru(tid, s["guru_a"], False, s["jam"].nilai, pemeriksa=pemeriksa)["status"] == gpt.STATUS_DITOLAK
    assert dipanggil == [] and guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


def test_terima_pemeriksa_nyata_tolak_bila_sesi_sudah_jadwal_ulang(skenario):
    s = skenario
    tid = _ditawari(s)
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh="admin-uji", kini=s["jam"].nilai)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan()[s["pid"]]["cara"] == guru_izin.CARA_JADWAL_ULANG


def test_terima_pemeriksa_nyata_tolak_bila_guru_penerima_ikut_izin(skenario):
    s = skenario
    tid = _ditawari(s)
    izin_a = guru_izin.ajukan(s["guru_a"], "2026-11-23", "Sakit", kini=kelas_kit.KINI)
    guru_izin.putus(izin_a, SETUJU, oleh="admin-uji", kini=kelas_kit.KINI)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {}


def test_terima_tawaran_lama_tanpa_izin_id_menunggu_konfirmasi_admin(skenario):
    s = skenario
    tid = gpt.tawarkan(s["pid"], None, s["guru_b"], s["guru_a"], "admin-uji", s["jam"].nilai)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {}


def test_terima_izin_dicabut_atau_belum_disetujui_tidak_menjadwalkan(skenario):
    s = skenario
    izin_lain = guru_izin.ajukan(s["guru_b"], "2026-11-24", "Lain", kini=kelas_kit.KINI)  # menunggu, bukan izin sesi ini
    tid = gpt.tawarkan(s["pid"], izin_lain, s["guru_b"], s["guru_a"], "admin-uji", s["jam"].nilai)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {}


# --- kartu: tawaran berjalan, konfirmasi ulang, batal --------------------------------------------------------

def _id_tawaran_admin(s, aksi):
    [t] = gpt.semua_tawaran()
    return _kirim(s, aksi, {"target_id": t["id"]})


def test_kartu_menampilkan_umur_tawaran_dan_ingatan_tiga_jam(skenario):
    s = skenario
    _ditawari(s)
    s["jam"].nilai = "2026-11-23T04:00:00"
    isi = _halaman(s)
    assert "Ditawarkan ke guru · 1 jam lalu" in isi and "lewat 3 jam" not in isi
    s["jam"].nilai = "2026-11-23T06:00:00"
    isi = _halaman(s)
    assert "Ditawarkan ke guru · 3 jam lalu" in isi and "lewat 3 jam, tawarkan ke guru lain" in isi


def test_batal_dari_kartu_menutup_tawaran(skenario):
    s = skenario
    tid = _ditawari(s)
    assert _id_tawaran_admin(s, "tawar_batal") == 303
    assert _status(tid) == gpt.STATUS_BATAL and guru_izin.penanganan() == {}


def test_konfirmasi_dari_kartu_jalur_ulang_menjadwalkan_bila_syarat_masih_terpenuhi(skenario):
    s = skenario
    tid = _ditawari(s)
    gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=lambda *_a: (_ for _ in ()).throw(OSError("x")))
    assert _status(tid) == gpt.STATUS_DITERIMA
    assert _id_tawaran_admin(s, "tawar_konfirmasi") == 303
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI and guru_pengganti.peta()[s["pid"]] == s["guru_a"]


def test_konfirmasi_dari_kartu_ditolak_bila_sesi_sudah_ditangani_cara_lain(skenario):
    s = skenario
    tid = _ditawari(s)
    gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=lambda *_a: (_ for _ in ()).throw(OSError("x")))
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh="admin-uji", kini=s["jam"].nilai)
    assert _id_tawaran_admin(s, "tawar_konfirmasi") == 409
    assert _status(tid) == gpt.STATUS_DITERIMA


def test_konfirmasi_tawaran_yang_belum_diterima_409(skenario):
    s = skenario
    tid = _ditawari(s)
    assert _id_tawaran_admin(s, "tawar_konfirmasi") == 409
    assert _status(tid) == gpt.STATUS_DITAWARKAN


# --- antrean Hari ini: pengingat 3 jam -------------------------------------------------------------------------------

def _epoch(baku: str) -> float:
    import calendar
    import time
    return calendar.timegm(time.strptime(baku, "%Y-%m-%dT%H:%M:%S"))


def _judul_butir(sekarang):
    import admin_antrean_izin as ai
    return [b.judul if hasattr(b, "judul") else b[1] for b in ai.butir_guru(sekarang)]


@pytest.mark.parametrize("menit,lewat", [(0, False), (179, False), (180, True), (600, True)])
def test_antrean_tawaran_lewat_tiga_jam_jadi_penting(skenario, menit, lewat):
    import admin_antrean_izin as ai
    s = skenario
    _ditawari(s)
    from datetime import datetime, timedelta
    kini = (datetime.strptime(s["jam"].nilai, "%Y-%m-%dT%H:%M:%S") + timedelta(minutes=menit)).strftime("%Y-%m-%dT%H:%M:%S")
    butir = [b for b in ai.butir_guru(_epoch(kini)) if "tawaran guru pengganti" in b.judul]
    assert len(butir) == 1
    assert ("lebih dari 3 jam" in butir[0].judul) is lewat
    assert (butir[0].tingkat == "penting") is lewat


def test_tawaran_dibatalkan_memulihkan_guru_asal_dan_sesi_boleh_ditawarkan_lagi(skenario):
    s = skenario
    tid = _ditawari(s)
    gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    gpt.batalkan_admin(tid, "admin-uji", s["jam"].nilai)
    assert guru_pengganti.peta()[s["pid"]] == s["guru_b"]          # pulih ke guru asal
    assert "Izin disetujui, belum ada pengganti" in _halaman(s)     # kartu menganggapnya belum ditangani lagi
    assert _tawar(s, s["guru_a"]) == 303


def test_izin_yang_belum_disetujui_tidak_sah_untuk_tawar_maupun_terima(skenario, monkeypatch):
    import dataclasses
    s = skenario
    tid = _ditawari(s)
    asli = guru_izin.ambil
    monkeypatch.setattr(guru_izin, "ambil", lambda i, **k: dataclasses.replace(asli(i, **k), status="ditolak"))
    assert _tawar(s, s["guru_a"]) == 404
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {}


# --- halaman lama /admin/jadwal/pengganti: tawar memakai pemeriksaan calon (T1) ----------------------------------

LAMA = "/admin/jadwal/pengganti"


def _form_tawar_lama(s) -> dict:
    kode, isi, _ = minta_admin(s["siap"], LAMA, s["admin"])
    assert kode == 200
    m = re.search(r'<form[^>]*action="%s/tawar"[^>]*>(.*?)</form>' % LAMA, isi, re.S)
    assert m, isi[:300]
    return {nama: re.search(r'name="%s" value="([^"]*)"' % nama, m.group(1)).group(1) for nama in ("csrf", "tinjauan")}


def _tawar_lama(s, guru, **tambahan):
    data = {**_form_tawar_lama(s), "guru_id": guru, "reauth": AKUN_ADMIN[1], **tambahan}
    return minta_admin(s["siap"], LAMA + "/tawar", s["admin"], data)[0]


def test_halaman_lama_tawar_menyimpan_izin_id_dan_guru_asal_dari_data(skenario):
    s = skenario
    kandidat = _form_tawar_lama(s)  # form hanya muncul bila ada calon
    assert kandidat["csrf"] and _tawar_lama(s, s["guru_a"]) == 303
    [t] = gpt.semua_tawaran()
    assert (t["izin_id"], t["guru_asal"], t["guru_id"], t["status"]) == (s["izin"], s["guru_b"], s["guru_a"], gpt.STATUS_DITAWARKAN)


@pytest.mark.parametrize("pilih", ["admin", "tak_ada", "guru_b"])
def test_halaman_lama_tawar_guru_di_luar_calon_409_tanpa_tawaran(skenario, pilih):
    s = skenario
    guru = {"admin": auth.cari_akun(AKUN_ADMIN[0])["id_akun"], "tak_ada": AKUN_TAK_ADA, "guru_b": s["guru_b"]}[pilih]
    assert _tawar_lama(s, guru) == 409
    assert gpt.semua_tawaran() == []


# --- uji ujung ke ujung: admin tawar dari kartu, guru terima lewat Panel Guru ---------------------------------------

def test_e2e_tawar_dari_kartu_guru_menerima_langsung_terjadwal_dan_k5(skenario, monkeypatch):
    import guru_panel_http
    from cek_http_kit import AKUN_A
    from test_admin_http_c import _hidden
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: True)
    s = skenario
    assert _tawar(s, s["guru_a"]) == 303
    [t] = gpt.semua_tawaran()
    assert guru_pengganti.peta() == {}                         # tawaran saja tidak memindahkan kepemilikan
    server = s["siap"]
    kode, beranda, _ = server.minta("/guru", auth=AKUN_A)
    assert kode == 200 and "Kelas pengganti" in beranda and "Terima" in beranda
    k, _b, _h = minta_mentah(server, "/guru/pengganti/terima", akun=AKUN_A,
                             data={"token": _hidden(beranda, "token"), "tawaran_id": str(t["id"])},
                             headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert k == 303
    [t2] = gpt.semua_tawaran()
    assert t2["status"] == gpt.STATUS_DIKONFIRMASI                     # tanpa Konfirmasi admin
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"]
    kartu = _halaman(s)
    assert "Sudah ditangani" in kartu and "Diganti guru" in kartu
    assert _lihat_pengganti(s) == _LIHAT_K5_BENAR


_LIHAT_K5_BENAR = {
    ("A", "kalender"): (200, True, False),   # K5 tampil, tanpa form persiapan guru utama
    ("B", "kalender"): (404, False, False),  # guru lain: 404 identik, tanpa K5
    ("B", "laporan"): (404, False, False),
}


def _lihat_pengganti(s) -> dict:
    """Apa yang dilihat guru pengganti (A) dan guru lain (B) sesudah pengganti ditetapkan. Halaman laporan guru A
    memang penuh (kepemilikan sesi berpindah, perilaku lama); kartu K5 dirender di detail kalender."""
    from cek_http_kit import AKUN_A, AKUN_B
    server, pid = s["siap"], s["pid"]
    hasil = {}
    for nama, akun in (("A", AKUN_A), ("B", AKUN_B)):
        k, isi, _ = server.minta("/guru/jadwal-mengajar?sesi=%d" % pid, auth=akun)
        hasil[(nama, "kalender")] = (k, "Anda pengganti · akses terbatas" in isi, "/persiapan" in isi)
    k, isi, _ = server.minta("/guru/pertemuan/%d" % pid, auth=AKUN_B)
    hasil[("B", "laporan")] = (k, "akses terbatas" in isi, "/persiapan" in isi)
    return hasil


def test_jalur_terima_otomatis_dan_jalur_konfirmasi_admin_memberi_akses_sama(skenario, monkeypatch):
    # Terima otomatis tidak boleh memberi lebih dari jalur lama (terima -> Konfirmasi admin): halaman yang
    # dilihat guru pengganti dan guru lain identik pada kedua jalur.
    import guru_panel_http
    from cek_http_kit import AKUN_A
    from test_admin_http_c import _hidden
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: True)
    s = skenario
    server = s["siap"]
    assert _tawar(s, s["guru_a"]) == 303
    [t] = gpt.semua_tawaran()
    # jalur lama: penerapan otomatis dimatikan sehingga tawaran berhenti di "diterima"
    monkeypatch.setattr(gpt, "_terapkan_terima", lambda *a, **k: False)
    _k, beranda, _h = server.minta("/guru", auth=AKUN_A)
    k, _b, _h = minta_mentah(server, "/guru/pengganti/terima", akun=AKUN_A,
                             data={"token": _hidden(beranda, "token"), "tawaran_id": str(t["id"])},
                             headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert k == 303 and gpt.semua_tawaran()[0]["status"] == gpt.STATUS_DITERIMA
    assert guru_pengganti.peta() == {}
    assert _lihat_pengganti(s)[("A", "kalender")][1] is False  # belum ada K5 sebelum pengganti ditetapkan
    gpt.konfirmasi_admin(t["id"], "admin-uji", s["jam"].nilai, pemeriksa=gpt._pemeriksa_bawaan)
    assert _lihat_pengganti(s) == _LIHAT_K5_BENAR


# --- halaman lama: Konfirmasi memakai pemeriksa ulang yang sama (follow-up P9-3) -------------------------------------

def _diterima_menunggu(s, izin_id="ada"):
    """Tawaran berstatus diterima tanpa penerapan otomatis (pemeriksa gagal), seperti sisa jalur lama."""
    iz = s["izin"] if izin_id == "ada" else None
    tid = gpt.tawarkan(s["pid"], iz, s["guru_b"], s["guru_a"], "admin-uji", s["jam"].nilai)
    gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=lambda *_a: (_ for _ in ()).throw(OSError("x")))
    assert _status(tid) == gpt.STATUS_DITERIMA
    return tid


def _konfirmasi_lama(s) -> int:
    kode, isi, _ = minta_admin(s["siap"], LAMA, s["admin"])
    assert kode == 200
    m = re.search(r'<form[^>]*action="%s/konfirmasi"[^>]*>(.*?)</form>' % LAMA, isi, re.S)
    assert m, isi[:300]
    data = {nama: re.search(r'name="%s" value="([^"]*)"' % nama, m.group(1)).group(1) for nama in ("csrf", "tinjauan")}
    return minta_admin(s["siap"], LAMA + "/konfirmasi", s["admin"], {**data, "reauth": AKUN_ADMIN[1]})[0]


def test_halaman_lama_konfirmasi_menjadwalkan_bila_syarat_masih_terpenuhi(skenario):
    s = skenario
    tid = _diterima_menunggu(s)
    assert _konfirmasi_lama(s) == 303
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"]


def test_halaman_lama_konfirmasi_ditolak_bila_sesi_sudah_ditangani_cara_lain(skenario):
    s = skenario
    tid = _diterima_menunggu(s)
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh="admin-uji", kini=s["jam"].nilai)
    assert _konfirmasi_lama(s) == 409
    assert _status(tid) == gpt.STATUS_DITERIMA and guru_pengganti.peta() == {}
    assert guru_izin.penanganan()[s["pid"]]["cara"] == guru_izin.CARA_JADWAL_ULANG


def test_halaman_lama_konfirmasi_ditolak_bila_guru_penerima_kini_ikut_izin(skenario):
    s = skenario
    tid = _diterima_menunggu(s)
    izin_a = guru_izin.ajukan(s["guru_a"], "2026-11-23", "Sakit", kini=kelas_kit.KINI)
    guru_izin.putus(izin_a, SETUJU, oleh="admin-uji", kini=kelas_kit.KINI)
    assert _konfirmasi_lama(s) == 409
    assert _status(tid) == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


def test_halaman_lama_konfirmasi_tawaran_tanpa_izin_id_409_tanpa_efek(skenario):
    s = skenario
    tid = _diterima_menunggu(s, izin_id=None)
    assert _konfirmasi_lama(s) == 409
    assert _status(tid) == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


def test_halaman_lama_konfirmasi_memanggil_pemeriksa_bersama(skenario, monkeypatch):
    s = skenario
    tid = _diterima_menunggu(s)
    dipanggil = []
    asli = gpt._pemeriksa_bawaan
    monkeypatch.setattr(gpt, "_pemeriksa_bawaan", lambda *a, **k: (dipanggil.append(a[:3]), asli(*a, **k))[1])
    assert _konfirmasi_lama(s) == 303
    assert dipanggil == [(s["pid"], s["izin"], s["guru_a"])]
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI
