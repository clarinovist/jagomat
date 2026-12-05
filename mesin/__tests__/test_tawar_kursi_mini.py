"""Tawaran kursi Mini (T4c-2): momen "kursi" di antrean WA admin, diturunkan dari daftar tunggu dan kursi kosong nyata.

Data sintetis: DB admin-control dan DB belajar sementara, DB private dari conftest. Tidak ada pengiriman dari server;
penempatan tetap manual oleh admin. Mutasi dijalankan di salinan source terisolasi (harian_mutasi_kit).
"""
from __future__ import annotations

from pathlib import Path

import pytest

import database
import jadwal_mini_aksi as jma
import jadwal_pilih as jp
import jadwal_store as js
import jadwal_tunggu_mini as jt
import kelas_kit
import schema_jadwal
import wa_antrean
import wa_tanda
import jadwal_admin_pages as ui
from harian_mutasi_kit import uji_mutasi
from pesanan_kit import AKUN_A, AKUN_B

ADMIN_DOMAIN = "admin_sintetis"
GURU = "akun_" + "9" * 32
LOKASI = "https://meet.google.com/abc-defg-hij"
KINI = "2026-11-25T03:00:00"
T0 = "2026-11-25T04:00:00"          # saat kursi ditandai terkirim oleh admin
T_JAM_1 = "2026-11-25T05:00:00"
T_JAM_23 = "2026-11-26T03:00:00"
T_JAM_24 = "2026-11-26T04:00:00"    # tepat 24 jam sesudah T0: sudah lewat batas
KURSI = "kursi:"
TES_MUTASI = "test_kursi_nol_tanpa_momen"


@pytest.fixture()
def db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


@pytest.fixture()
def kb(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


def _kelompok(kon, kuota=1):
    return js.buat_kelompok(kon, ADMIN_DOMAIN, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=kuota,
                            tanggal="2026-11-26", jam="09:00", sekarang=kelas_kit.KINI)


def _siswa(kb, nama):
    return database.tambah_siswa(kb, nama, tingkat="P4", pemilik="guru")


def _isi_penuh(kon, kid, siswa):
    """Anak pertama menempati kursi (penempatan sendiri oleh orang tua, jalur yang sama dengan penempatan kelompok)."""
    kelas_kit.lunas(kon, siswa=siswa, n=siswa, akun=AKUN_A)
    jp.pilih_kelompok(kon, AKUN_A, siswa, kid, KINI)


def _antre(kon, kid, siswa):
    """Anak masuk daftar tunggu kelompok yang penuh (syarat masuk: kelompok belum punya kursi kosong)."""
    kelas_kit.lunas(kon, siswa=siswa, n=siswa, akun=AKUN_B)
    jt.masuk(kon, AKUN_B, siswa, kid, KINI)


def _order(kon, siswa):
    return kon.execute("SELECT id FROM kelas_order WHERE siswa_id=? ORDER BY dibuat DESC, id DESC LIMIT 1",
                       (siswa,)).fetchone()[0]


def _tunggu_id(kon, kid, siswa):
    oid = _order(kon, siswa)
    return next(e.id for e in jt.daftar_admin(kon, kid) if e.order_id == oid)


def _momen_kursi(kb, kon, kini):
    return [i for i in wa_antrean.antrean(kb, kon, kini) if i["kunci"].startswith(KURSI)]


def _kunci_kursi(kb, kon, kini):
    return {i["kunci"] for i in _momen_kursi(kb, kon, kini)}


# --- aturan murni ------------------------------------------------------------------------------

def test_keadaan_tawaran_belum_ditandai_tanpa_batas():
    assert jt.keadaan_tawaran(None, T_JAM_1) == jt.KEADAAN_BELUM


def test_keadaan_tawaran_masih_ditawarkan_sebelum_dua_puluh_empat_jam():
    assert jt.keadaan_tawaran(T0, T_JAM_23) == jt.KEADAAN_DITAWARKAN


def test_keadaan_tawaran_lewat_batas_tepat_dua_puluh_empat_jam_sesudah_tandai():
    assert jt.keadaan_tawaran(T0, T_JAM_24) == jt.KEADAAN_LEWAT


def test_batas_tawaran_dua_puluh_empat_jam_sesudah_tandai():
    assert jt.batas_tawaran(T0) == T_JAM_24


def test_copy_kursi_menyebut_tawaran_otomatis_dan_batas_sesuai_kode():
    """Copy kursi tidak boleh membantah perilaku: tawaran otomatis lewat antrean WA, batas 24 jam, lalu urutan berikutnya."""
    catatan, konfirmasi = ui.COPY_TEMPATKAN_CATATAN, ui.COPY_TEMPATKAN_KONFIRMASI
    assert "tidak menawarkan kursi" not in catatan + konfirmasi
    assert "ditawarkan ke urutan pertama secara otomatis" in catatan and "antrean WA" in catatan
    assert "%d jam" % jt.BATAS_TAWARAN_JAM in catatan and "urutan berikutnya" in catatan
    assert "tidak lagi ditawari kursi" in konfirmasi


def test_tawaran_terbit_kursi_nol_tidak_menawarkan_apa_pun():
    assert jt.tawaran_terbit(((1, None), (2, None)), 0, KINI) == ()


def test_tawaran_terbit_entri_ditandai_dalam_batas_memakan_kursi():
    assert jt.tawaran_terbit(((1, T0), (2, None), (3, None)), 2, T_JAM_1) == (2,)


def test_tawaran_terbit_entri_lewat_batas_tidak_memakan_kursi():
    assert jt.tawaran_terbit(((1, T0), (2, None)), 1, T_JAM_24) == (2,)


def test_kunci_sah_kursi_menerima_angka_dan_menolak_bentuk_lain():
    assert wa_tanda.kunci_sah("kursi:12") is True
    for kunci in ("kursi:", "kursi:abc", "kursi:1:2"):
        assert wa_tanda.kunci_sah(kunci) is False


# --- momen kursi di antrean (DB sintetis) -------------------------------------------------------

def test_kursi_nol_tanpa_momen(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    _antre(kon, kid, _siswa(kb, "Anak B"))

    assert _kunci_kursi(kb, kon, KINI) == set()


def test_kursi_satu_hanya_menawarkan_urutan_pertama(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    siswa_b = _siswa(kb, "Anak B")
    siswa_c = _siswa(kb, "Anak C")
    _antre(kon, kid, siswa_b)
    _antre(kon, kid, siswa_c)
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=2, sekarang=KINI)

    momen = _momen_kursi(kb, kon, KINI)

    assert [i["kunci"] for i in momen] == [f"kursi:{_tunggu_id(kon, kid, siswa_b)}"]
    assert momen[0]["siswa_id"] == siswa_b


def test_urutan_ditandai_hilang_lalu_urutan_kedua_muncul_setelah_dua_puluh_empat_jam(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    siswa_b = _siswa(kb, "Anak B")
    siswa_c = _siswa(kb, "Anak C")
    _antre(kon, kid, siswa_b)
    _antre(kon, kid, siswa_c)
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=2, sekarang=KINI)
    tunggu_b = _tunggu_id(kon, kid, siswa_b)
    tunggu_c = _tunggu_id(kon, kid, siswa_c)
    assert _kunci_kursi(kb, kon, KINI) == {f"kursi:{tunggu_b}"}

    wa_tanda.tandai(kb, f"kursi:{tunggu_b}", siswa_b, "admin_sintetis", T0)

    assert _kunci_kursi(kb, kon, T_JAM_1) == set()
    assert _kunci_kursi(kb, kon, T_JAM_23) == set()
    assert _kunci_kursi(kb, kon, T_JAM_24) == {f"kursi:{tunggu_c}"}


def test_urutan_yang_sudah_ditempatkan_tidak_dihitung_dan_tidak_muncul(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    siswa_b = _siswa(kb, "Anak B")
    siswa_c = _siswa(kb, "Anak C")
    _antre(kon, kid, siswa_b)
    _antre(kon, kid, siswa_c)
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=3, sekarang=KINI)
    tunggu_b = _tunggu_id(kon, kid, siswa_b)
    tunggu_c = _tunggu_id(kon, kid, siswa_c)
    assert _kunci_kursi(kb, kon, KINI) == {f"kursi:{tunggu_b}", f"kursi:{tunggu_c}"}

    jma.tempatkan_mini(kon, ADMIN_DOMAIN, _order(kon, siswa_b), kelompok_id=kid, sekarang=KINI)

    assert _kunci_kursi(kb, kon, KINI) == {f"kursi:{tunggu_c}"}


def test_entri_dihapus_admin_tidak_muncul(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    siswa_b = _siswa(kb, "Anak B")
    siswa_c = _siswa(kb, "Anak C")
    _antre(kon, kid, siswa_b)
    _antre(kon, kid, siswa_c)
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=2, sekarang=KINI)
    tunggu_c = _tunggu_id(kon, kid, siswa_c)

    jt.hapus_admin(ADMIN_DOMAIN, _tunggu_id(kon, kid, siswa_b), KINI)

    assert _kunci_kursi(kb, kon, KINI) == {f"kursi:{tunggu_c}"}


def test_kelompok_yang_sudah_tutup_tidak_menawarkan_kursi(kb, kon):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    siswa_b = _siswa(kb, "Anak B")
    _antre(kon, kid, siswa_b)
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=2, sekarang=KINI)
    assert _kunci_kursi(kb, kon, KINI) == {f"kursi:{_tunggu_id(kon, kid, siswa_b)}"}

    assert _kunci_kursi(kb, kon, "2026-12-10T03:00:00") == set()


# --- halaman admin daftar tunggu: status turunan ------------------------------------------------

def test_daftar_tunggu_admin_menampilkan_status_turunan_penawaran():
    entri = (
        jt.EntriAdmin(1, "kor_" + "a" * 32, "2026-11-25T01:00:00", 1, False),
        jt.EntriAdmin(2, "kor_" + "b" * 32, "2026-11-25T01:10:00", 2, False),
        jt.EntriAdmin(3, "kor_" + "c" * 32, "2026-11-25T01:20:00", 3, False),
    )
    tawaran = {
        1: (jt.KEADAAN_BELUM, None, None),
        2: (jt.KEADAAN_DITAWARKAN, T0, T_JAM_24),
        3: (jt.KEADAAN_LEWAT, T0, T_JAM_24),
    }

    halaman = ui.blok_tunggu(entri, {}, None, (), tawaran=tawaran)

    assert "Belum ditawarkan" in halaman
    assert "Ditawarkan " in halaman and "batas " in halaman
    assert "Lewat batas" in halaman


def test_daftar_tunggu_admin_tanpa_penawaran_tampil_seperti_semula():
    entri = (jt.EntriAdmin(1, "kor_" + "a" * 32, "2026-11-25T01:00:00", 1, False),)

    assert ui.blok_tunggu(entri, {}) == ui.blok_tunggu(entri, {}, tawaran={})
    assert "Belum ditawarkan" not in ui.blok_tunggu(entri, {})


# --- mutasi: syarat kursi kosong harus dijaga -------------------------------------------------

def test_mutasi_kursi_nol_harus_merah_lalu_hijau_setelah_dipulihkan(tmp_path):
    salin = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", Path(__file__).name)
    ganti = [("    jatah = max(0, sisa - memakan)", "    jatah = len(belum)")]
    uji_mutasi(tmp_path, "jadwal_tunggu_mini.py", ganti, Path(__file__).name, TES_MUTASI, salin)


# --- status di halaman kelompok (kabel jadwal_admin_http) --------------------------------------

def test_keadaan_kursi_membaca_waktu_tandai_dan_batas(kon, kb):
    kid = _kelompok(kon)
    _isi_penuh(kon, kid, _siswa(kb, "Sintetis Satu"))
    s2 = _siswa(kb, "Sintetis Dua")
    _antre(kon, kid, s2)
    tid = _tunggu_id(kon, kid, s2)
    assert wa_antrean.keadaan_kursi(kb, [tid], T_JAM_1) == {tid: (jt.KEADAAN_BELUM, None, None)}
    wa_tanda.tandai(kb, KURSI + str(tid), s2, ADMIN_DOMAIN, T0)
    assert wa_antrean.keadaan_kursi(kb, [tid], T_JAM_23)[tid] == (jt.KEADAAN_DITAWARKAN, T0, T_JAM_24)
    assert wa_antrean.keadaan_kursi(kb, [tid], T_JAM_24)[tid][0] == jt.KEADAAN_LEWAT


def test_status_halaman_kelompok_mengikuti_sakelar_antrean_wa(monkeypatch, tmp_path):
    import jadwal_admin_http
    import wa_antrean_aturan
    jalur = tmp_path / "belajar-status.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    entri = [type("E", (), {"id": 7, "sudah_ditempatkan": False})(),
             type("E", (), {"id": 8, "sudah_ditempatkan": True})()]
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: False)
    assert jadwal_admin_http._tawaran_kursi(entri) is None
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: True)
    assert jadwal_admin_http._tawaran_kursi(entri) == {7: (jt.KEADAAN_BELUM, None, None)}
    assert jadwal_admin_http._tawaran_kursi([entri[1]]) is None
