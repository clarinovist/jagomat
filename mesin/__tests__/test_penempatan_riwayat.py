"""Arsip penempatan: perpanjangan tidak menghilangkan pertemuan lampau milik guru lama.

Penempatan lama dihapus saat perpanjangan (trigger satu penempatan per anak); arsipnya (guru-pertemuan.db) dipakai
pembaca pertemuan yang SUDAH mulai, bukan daftar murid, tugas, atau profil anak. Data sintetis.
"""
from __future__ import annotations

import calendar
import logging
import os
import sqlite3
import stat
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

import admin_antrean_jurnal
import admin_guru_terakhir
import admin_jurnal_koreksi_baca as koreksi
import auth
import database
import guru_catatan_dasar as catatan_sesi
import guru_honor_hitung as honor
import guru_izin
import guru_izin_aturan
import guru_jadwal_baca as gj
import guru_kalender_baca as kalender
import guru_kelas
import guru_kelompok_tabel
import guru_murid_baca
import guru_murid_http
import guru_panel_baca
import guru_panel_sesi
import guru_pengganti as gp
import guru_pengganti_tawar as gpt
import guru_pertemuan_aturan as aturan
import guru_pertemuan_bentuk
import guru_pertemuan_dasar as jurnal
import guru_tugas_baca
import guru_tugas_dasar
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import kelompok_cocok
import schema_jadwal

ADMIN = "admin_sintetis"
G, H = ("akun_" + c * 32 for c in "9a")
SEKARANG = kelas_kit.SESUDAH_UPLOAD
KINI = "2026-12-18T00:00:00"            # sesi ke-8 order lama (17 Des) sudah lewat; akses lama habis 20 Des
KINI_ANTREAN = "2026-12-19T00:00:00"    # > 24 jam sesudah sesi ke-8
KINI_AKSES_LEWAT = "2026-12-21T00:00:00"


@pytest.fixture(autouse=True)
def berkas(tmp_path, monkeypatch):
    for env, nama in (("JADWAL_PRIVATE_DB", "jadwal-private.db"), ("GURU_PENGGANTI_DB", "guru-pengganti.db"),
                      ("GURU_PERTEMUAN_DB", "guru-pertemuan.db"), ("GURU_CATATAN_DB", "guru-catatan.db"),
                      ("GURU_HONOR_DB", "guru-honor.db")):
        monkeypatch.setenv(env, str(tmp_path / nama))
    monkeypatch.setattr(auth, "BERKAS_SANDI", tmp_path / "sandi.json")
    monkeypatch.setattr(aturan, "PERTEMUAN_WAJIB_SEJAK", "2026-11-01T00:00:00")
    return tmp_path


@pytest.fixture()
def db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


def _catat(kunci, sesi, order_id, *, catatan=True):
    jurnal.catat(kunci=kunci, pertemuan_id=sesi["id"], mulai=sesi["mulai"], topik="lainnya",
                 hadir={order_id: "hadir"}, oleh=G, peran="guru", pada=sesi["mulai"])
    if catatan:
        catatan_sesi.catat(catatan_sesi.bentuk_baris(
            pertemuan_ref=kunci, mulai=sesi["mulai"], pertemuan_ke=sesi["ke"], guru_akun=G, materi=["Pecahan"],
            catatan_anak_ortu={1: "catatan sintetis"}, catatan_kelompok=None, status="terkirim",
            dibuat=sesi["mulai"]))


def _privat(kon, *, sampai_ke=7):
    """Order Private lama guru G dengan jurnal sampai pertemuan `sampai_ke`, plus order perpanjangan yang lunas."""
    lama = kelas_kit.lunas(kon, 1, "private", n=1).order_id
    js.tempatkan(kon, ADMIN, lama, guru_id=G, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)
    baru = kelas_kit.lunas(kon, 1, "private", n=2).order_id
    sesi = js.ringkas_order(kon, lama)["sesi"]
    for s in sesi[:sampai_ke]:
        _catat(aturan.kunci_pertemuan(lama, s["ke"]), s, lama)
    return lama, baru, sesi[-1]


def _perpanjang(kon, baru, guru=G, kini=KINI):
    js.tempatkan(kon, ADMIN, baru, guru_id=guru, tanggal="2026-12-21", jam="16:30", sekarang=kini)


def _honor(kon, guru=G):
    data = honor.hitung_semua(kon, kon, "2026-12").get(guru, {})
    return data.get("jumlah_sesi", 0), data.get("total_rupiah", 0)


def _ids_jendela(kon, guru=G, kini=KINI):
    return [p["id"] for p in gj.pertemuan_dalam_jendela(kon, guru, kini)]


def _anggota(kon, pertemuan_id, guru=G, kini=KINI):
    milik = gj.pertemuan_milik(kon, guru, pertemuan_id, kini)
    return None if milik is None else [a["siswa_id"] for a in milik["anggota"]]


# --- Private -----------------------------------------------------------------------------------

def test_guru_lama_tetap_bisa_mencatat_pertemuan_ke8_setelah_perpanjangan(kon):
    _lama, baru, ke8 = _privat(kon)
    _perpanjang(kon, baru)
    assert ke8["id"] in _ids_jendela(kon)
    assert _anggota(kon, ke8["id"]) == [1]
    assert len(koreksi.pertemuan_untuk_koreksi(kon, ke8["id"], KINI)["anggota"]) == 1
    assert gp.guru_asal(kon, ke8["id"]) == G


def test_guru_lama_tetap_bisa_mencatat_setelah_akses_lama_habis(kon):
    _lama, baru, ke8 = _privat(kon)
    _perpanjang(kon, baru, guru=H, kini=KINI_AKSES_LEWAT)
    assert _anggota(kon, ke8["id"], kini=KINI_AKSES_LEWAT) == [1]


def test_honor_bulan_itu_tidak_hilang(kon):
    _lama, baru, _ke8 = _privat(kon)
    sebelum = _honor(kon)
    assert sebelum[0] > 0
    _perpanjang(kon, baru)
    assert _honor(kon) == sebelum


def test_antrean_jurnal_admin_masih_menagih_pertemuan_lama(db, kon):
    _lama, baru, _ke8 = _privat(kon)
    _perpanjang(kon, baru)
    hasil = admin_antrean_jurnal.daftar(db, calendar.timegm(time.strptime(KINI_ANTREAN, "%Y-%m-%dT%H:%M:%S")))
    assert [(p["ke"], p["guru_id"]) for p in hasil["perlu_diisi"]] == [(8, G)]


def test_terakhir_mengajar_dan_hitungan_bulan_ini_tidak_berubah(db, kon):
    _lama, baru, ke8 = _privat(kon)
    selesai = guru_panel_baca._sesi_selesai_bulan_ini(kon, G, KINI)
    _perpanjang(kon, baru, guru=H)
    assert admin_guru_terakhir.peta_terakhir_mengajar(db, KINI) == {G: ke8["mulai"]}
    assert selesai > 0 and guru_panel_baca._sesi_selesai_bulan_ini(kon, G, KINI) == selesai
    assert guru_panel_baca._sesi_selesai_bulan_ini(kon, H, KINI) == 0


def test_kalender_guru_lama_tetap_memuat_pertemuan_lampau_saja(kon):
    _lama, baru, _ke8 = _privat(kon)

    def _ids(guru):
        return [s["id"] for s in kalender.daftar_sesi(kon, guru, "2026-11-01T00:00:00", "2027-02-01T00:00:00", KINI)]

    sebelum = _ids(G)
    _perpanjang(kon, baru, guru=H)
    assert _ids(G) == sebelum and len(sebelum) == 8
    assert len(_ids(H)) == 8 and not set(_ids(H)) & set(sebelum)


def test_guru_lain_tetap_tidak_mendapat_apa_pun(kon):
    _lama, baru, ke8 = _privat(kon)
    _perpanjang(kon, baru)
    assert _ids_jendela(kon, H) == [] and _anggota(kon, ke8["id"], guru=H) is None


def test_perpanjangan_ke_guru_baru_tidak_mengembalikan_anak_ke_guru_lama(kon):
    _lama, baru, ke8 = _privat(kon)
    _perpanjang(kon, baru, guru=H)
    assert guru_murid_baca.murid_saya(kon, G, KINI) == []
    assert guru_tugas_baca.daftar_tertaut(kon, G, KINI) == []
    assert gj.pertemuan_mendatang(kon, G, KINI) == []
    assert [m["siswa_id"] for m in guru_murid_baca.murid_saya(kon, H, KINI)] == [1]
    assert _anggota(kon, ke8["id"]) == [1] and _anggota(kon, ke8["id"], guru=H) is None


@pytest.fixture()
def peta_terbaca(tmp_path, monkeypatch):
    """Profil murid dan Peta "menyala"; mencatat siswa mana yang Petanya dibaca."""
    dibaca = []
    belajar = tmp_path / "belajar-ada.db"
    belajar.write_bytes(b"")
    monkeypatch.setattr(database, "BAWAAN", belajar)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_baca, "_belajar_ro", lambda: SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(guru_murid_baca, "_peta", lambda _kon, sid: dibaca.append(sid) or {"urutan": ["materi-x"]})
    monkeypatch.setattr(guru_kelas, "kelas_siswa", lambda _ids: {})
    monkeypatch.setattr(kelompok_cocok, "label_topik", lambda _t, _k: {"materi-x"})
    monkeypatch.setattr(guru_tugas_dasar, "daftar_siswa", lambda _sid: [])
    return dibaca


def _saran(kon, pertemuan_id):
    milik = gj.pertemuan_milik(kon, G, pertemuan_id, KINI)
    return guru_panel_sesi.disarankan(G, milik, [("topik-a", "Topik A")])


def test_pertemuan_arsip_tidak_membuka_profil_dan_peta(kon, peta_terbaca):
    _lama, baru, ke8 = _privat(kon)
    sebelum = kalender.detail_sesi(kon, G, ke8["id"], KINI)
    assert sebelum["profil_href"] and sebelum["peta_ringkas"] and _saran(kon, ke8["id"]) == ["topik-a"]
    peta_terbaca.clear()
    _perpanjang(kon, baru, guru=H)
    sesudah = kalender.detail_sesi(kon, G, ke8["id"], KINI)
    assert sesudah["profil_href"] is None and sesudah["peta_ringkas"] is None
    assert _saran(kon, ke8["id"]) == [] and peta_terbaca == []


def test_pengganti_pertemuan_arsip_tidak_mendapat_peta(kon, peta_terbaca, monkeypatch):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(gpt, "aktif", lambda: True)
    _lama, baru, ke8 = _privat(kon)
    guru_izin.tetapkan_pengganti(ke8["id"], izin_id=None, cara="pengganti", guru_id=H, oleh=ADMIN, kini=SEKARANG)
    assert gpt.akses_terbatas_pengganti(kon, H, ke8["id"], KINI)["anak"][0]["lemah"] == ["materi-x"]
    peta_terbaca.clear()
    _perpanjang(kon, baru)
    assert gpt.akses_terbatas_pengganti(kon, H, ke8["id"], KINI)["anak"][0]["lemah"] == []
    assert peta_terbaca == []


def test_pertemuan_sesudah_dipensiunkan_tidak_dibaca_dari_arsip(db, kon):
    _lama, baru, ke8 = _privat(kon, sampai_ke=8)
    _perpanjang(kon, baru, guru=H)                       # sampai = KINI (18 Des)
    sebelum, selesai = _honor(kon)[0], guru_panel_baca._sesi_selesai_bulan_ini(kon, G, KINI)
    kon.execute("UPDATE jadwal_pertemuan SET mulai='2026-12-19T02:00:00' WHERE id=?", (ke8["id"],))
    kon.commit()
    kini = "2026-12-19T12:00:00"
    assert _anggota(kon, ke8["id"], kini=kini) is None and ke8["id"] not in _ids_jendela(kon, kini=kini)
    assert gp.guru_asal(kon, ke8["id"]) is None
    assert ke8["id"] not in [s["id"] for s in kalender.daftar_sesi(
        kon, G, "2026-12-01T00:00:00", "2027-01-01T00:00:00", kini)]
    assert admin_guru_terakhir.peta_terakhir_mengajar(db, kini)[G] < "2026-12-17"
    assert guru_panel_baca._sesi_selesai_bulan_ini(kon, G, kini) == selesai - 1
    assert _honor(kon)[0] == sebelum - 1


# --- Mini --------------------------------------------------------------------------------------

def _kelompok(kon, nama, tanggal, kuota=5):
    return js.buat_kelompok(kon, ADMIN, nama=nama, lokasi="Ruang 1", guru_id=G, kuota=kuota, tanggal=tanggal,
                            jam="09:00", sekarang=kelas_kit.KINI)


def _mini(kon, siswa, n, kid, sekarang=SEKARANG):
    order = kelas_kit.lunas(kon, siswa, "mini", n=n).order_id
    js.tempatkan(kon, ADMIN, order, kelompok_id=kid, sekarang=sekarang)
    return order


def _perpanjang_mini(kon, *, kuota_tujuan=5):
    """Anak 1 (order lama) dan anak 2 di kelompok A; anak 1 punya order perpanjangan untuk kelompok B."""
    a = _kelompok(kon, "Mini A", "2026-11-21")
    b = _kelompok(kon, "Mini B", "2026-12-21", kuota=kuota_tujuan)
    lama = _mini(kon, 1, 1, a)
    _mini(kon, 2, 2, a)
    baru = kelas_kit.lunas(kon, 1, "mini", n=3).order_id
    return a, b, lama, baru


def _sesi_kelompok(kon, kid):
    return js.detail_kelompok(kon, kid)["sesi"]


def test_anggota_lama_tetap_di_pertemuan_lampau_kelompok_lama(kon):
    a, b, lama, baru = _perpanjang_mini(kon)
    terakhir = _sesi_kelompok(kon, a)[-1]
    _catat(aturan.kunci_pertemuan(a, terakhir["ke"]), terakhir, lama, catatan=True)
    sebelum = _honor(kon)
    js.tempatkan(kon, ADMIN, baru, kelompok_id=b, sekarang=KINI)
    assert sorted(_anggota(kon, terakhir["id"])) == [1, 2]
    assert sebelum[0] == 1 and _honor(kon) == sebelum
    detail = gj.detail_kelas(kon, G, a, KINI)
    assert [s["anggota_n"] for s in detail["sesi"]] == [2] * 8
    assert [x["siswa_id"] for x in detail["anggota"]] == [2]
    baris = guru_kelompok_tabel.tabel(kon, a, detail, {}, G, KINI)
    assert [x["order_id"] for x in baris] != [] and lama not in [x["order_id"] for x in baris]


def test_anggota_lama_tidak_muncul_di_pertemuan_sesudah_dipensiunkan(kon):
    a, b, _lama, baru = _perpanjang_mini(kon)
    terakhir = _sesi_kelompok(kon, a)[-1]
    js.tempatkan(kon, ADMIN, baru, kelompok_id=b, sekarang=KINI)
    kon.execute("UPDATE jadwal_pertemuan SET mulai='2026-12-19T02:00:00' WHERE id=?", (terakhir["id"],))
    kon.commit()
    assert _anggota(kon, terakhir["id"], kini="2026-12-19T12:00:00") == [2]


# --- aturan arsip ------------------------------------------------------------------------------

def _arsip_mentah(tmp_path, order_id, guru, sampai=KINI):
    with closing(sqlite3.connect(str(tmp_path / "guru-pertemuan.db"))) as kon_a:
        kon_a.execute("INSERT INTO penempatan_arsip(order_id,kelompok_id,guru_id,dibuat,sampai) VALUES(?,NULL,?,?,?)",
                      (order_id, guru, SEKARANG, sampai))
        kon_a.commit()


def test_penempatan_hidup_menang_atas_arsip_dan_arsip_terbaru_yang_dipakai(kon, berkas):
    lama, baru, ke8 = _privat(kon)
    _perpanjang(kon, baru)
    _arsip_mentah(berkas, baru, H)                       # baru masih hidup (guru G): arsip diabaikan
    sesi_baru = js.ringkas_order(kon, baru)["sesi"][0]
    kini_baru = "2026-12-22T00:00:00"
    assert _anggota(kon, sesi_baru["id"], kini=kini_baru) == [1]
    assert _anggota(kon, sesi_baru["id"], guru=H, kini=kini_baru) is None
    _arsip_mentah(berkas, lama, H)                       # arsip terbaru order lama menang
    assert _anggota(kon, ke8["id"], guru=H) == [1] and _anggota(kon, ke8["id"]) is None


def test_perpanjangan_batal_tidak_menggandakan_anggota(kon):
    a, b, lama, baru = _perpanjang_mini(kon, kuota_tujuan=1)
    kelas_kit.lunas(kon, 3, "mini", n=4)                 # dua bulan: aksesnya mencakup jadwal Mini B
    _mini(kon, 3, 5, b)
    terakhir = _sesi_kelompok(kon, a)[-1]
    with pytest.raises(jd.JadwalPenuh):
        js.tempatkan(kon, ADMIN, baru, kelompok_id=b, sekarang=KINI)
    assert js.ringkas_order(kon, lama)["kelompok_id"] == a
    assert sorted(_anggota(kon, terakhir["id"])) == [1, 2]


def test_arsip_gagal_ditulis_perpanjangan_tetap_jalan(kon, berkas, monkeypatch, caplog):
    lama, baru, _ke8 = _privat(kon, sampai_ke=0)
    monkeypatch.setenv("GURU_PERTEMUAN_DB", str(berkas / "tak-ada" / "p.db"))
    with caplog.at_level(logging.ERROR):
        _perpanjang(kon, baru)
    assert js.ringkas_order(kon, lama) is None and js.ringkas_order(kon, baru) is not None
    assert "arsip penempatan" in caplog.text
    assert lama not in caplog.text and G not in caplog.text


def test_arsip_rusak_pembaca_memakai_penempatan_hidup_saja(kon, berkas, caplog):
    _lama, baru, ke8 = _privat(kon, sampai_ke=0)
    _perpanjang(kon, baru)
    (berkas / "guru-pertemuan.db").write_bytes(b"bukan basis data " * 100)
    with caplog.at_level(logging.WARNING):
        assert gj.pertemuan_dalam_jendela(kon, G, KINI) == []
    assert _anggota(kon, ke8["id"]) is None
    assert gj.pertemuan_mendatang(kon, G, KINI)
    assert "arsip penempatan" in caplog.text


def test_perpanjangan_tidak_macet_saat_kunci_tulis_jadwal_private_dipegang(kon):
    _lama, baru, ke8 = _privat(kon, sampai_ke=0)
    mulai = time.monotonic()
    with dsr.dengan_tulis(None, buat=True):
        _perpanjang(kon, baru)
    assert time.monotonic() - mulai < 3
    assert _anggota(kon, ke8["id"]) == [1]


def test_berkas_dibuat_oleh_arsip_lengkap_privat_dan_hanya_boleh_ditambah(kon, berkas):
    _lama, baru, ke8 = _privat(kon, sampai_ke=0)
    assert not (berkas / "guru-pertemuan.db").exists()
    _perpanjang(kon, baru)
    path = berkas / "guru-pertemuan.db"
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    with closing(sqlite3.connect(str(path))) as kon_a:
        tabel = {b[0] for b in kon_a.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert set(guru_pertemuan_bentuk.TABEL_SKEMA) | {"penempatan_arsip"} <= tabel
        assert kon_a.execute("PRAGMA user_version").fetchone()[0] == guru_pertemuan_bentuk.VERSI_SKEMA
        for sql in ("UPDATE penempatan_arsip SET guru_id=NULL", "DELETE FROM penempatan_arsip"):
            with pytest.raises(sqlite3.IntegrityError):
                kon_a.execute(sql)
    _catat(aturan.kunci_pertemuan("kor_" + "0" * 32, 1), ke8, "kor_" + "0" * 32, catatan=False)


def test_penempatan_pertama_tidak_membuat_berkas_arsip(kon, berkas):
    order = kelas_kit.lunas(kon, 1, "private", n=1).order_id
    js.tempatkan(kon, ADMIN, order, guru_id=G, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)
    assert gj.pertemuan_dalam_jendela(kon, G, KINI)
    assert not (berkas / "guru-pertemuan.db").exists()
