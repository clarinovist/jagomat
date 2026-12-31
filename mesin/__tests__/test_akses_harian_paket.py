"""Akses Latihan Harian lewat order paket kelas LUNAS (F3, keputusan Pemilik D2): data sintetis, DB admin sementara.

Order lunas (status AKTIF) memberi tanpa batas sejak lunas, walau anak belum ditempatkan ke guru. Order lain
(belum bayar, menunggu, ditolak, kedaluwarsa, dibatalkan) dan order anak lain tidak membuka akses.
"""
import logging
import sqlite3

import pytest

import admin_store
import admin_store_core
import akses_harian as ah
import database
import feature_switch as fs
import jadwal_store as js
import kelas_batal
import kelas_dasar as dasar
import kelas_kit
import kelas_putusan
import kelas_status as ks
import lembaga_store
import paket_belajar_gate as gate
import schema_jadwal
import schema_tagihan_catatan
from pesanan_kit import AKUN_A

KINI_DALAM_JENDELA = "2026-11-21T09:00:00"   # sehari sesudah tagihan; jendela bayar 72 jam belum lewat
BARU_SEKARANG = "2026-11-20T10:00:00"        # sejam sesudah tagihan dibuat (kelas_kit.KINI)
GALAT_BACA_UJI = (admin_store_core.StoreBelumSiap, sqlite3.Error)
GRATIS = ah.Akses(False, "gratis", None)
PAKET = ah.Akses(True, "paket", None)


def _direktori(tmp_path, nama):
    folder = tmp_path / nama
    folder.mkdir()
    return folder


@pytest.fixture(autouse=True)
def _sakelar_terisolasi(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar-tidak-ada.db"))
    monkeypatch.delenv(gate.NAMA_SAKELAR, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture
def gate_nyala(monkeypatch):
    monkeypatch.setenv(gate.NAMA_SAKELAR, "1")


@pytest.fixture
def kon_belajar(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LEMBAGA_ANTREAN", "1")
    jalur = _direktori(tmp_path, "belajar") / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        lembaga_store.buat_lembaga(k, nama="Jagomat", pemilik="koordinator-uji")
        k.execute("INSERT INTO anggota_lembaga (lembaga_id, guru) VALUES (1, 'guru-anggota')")
        yield k


@pytest.fixture
def admin_db(tmp_path, monkeypatch):
    path = kelas_kit.siapkan_db_kelas(_direktori(tmp_path, "admin"))
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    monkeypatch.setattr(admin_store, "BAWAAN", path)
    return path


def _anak(kon, pemilik):
    nomor = kon.execute("SELECT COUNT(*) FROM siswa").fetchone()[0] + 1
    return kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', ?)",
                       ("Anak Uji %d" % nomor, pemilik)).lastrowid


def _status_order_terakhir(kon, siswa_id, kini):
    oid = kon.execute("SELECT id FROM kelas_order WHERE siswa_id=? ORDER BY rowid DESC LIMIT 1",
                      (siswa_id,)).fetchone()[0]
    return ks.status_dari(ks.baris_order(kon, oid), ks.fakta_order(kon, oid), kini)


def _jumlah_penempatan(kon):
    return kon.execute("SELECT COUNT(*) FROM jadwal_penempatan").fetchone()[0]


def _jumlah_order(kon, siswa_id):
    return kon.execute("SELECT COUNT(*) FROM kelas_order WHERE siswa_id=?", (siswa_id,)).fetchone()[0]


def _siapkan_tagihan(kon, siswa_id):
    kelas_kit.tagih(kon, siswa_id, "mini")


def _siapkan_menunggu(kon, siswa_id):
    kelas_kit.menunggu(kon, siswa_id, "mini")


def _siapkan_ditolak(kon, siswa_id):
    tagihan, bukti = kelas_kit.menunggu(kon, siswa_id, "mini")
    kelas_putusan.tolak(kon, tagihan.order_id, kelas_kit.ADMIN, "buram", kelas_kit.SESUDAH_UPLOAD,
                        bukti_dilihat=bukti)


def _siapkan_dibatalkan(kon, siswa_id):
    kelas_kit.tagih(kon, siswa_id, "mini")
    kelas_batal.batalkan_tagihan(kon, AKUN_A, siswa_id, "mini", BARU_SEKARANG)


@pytest.mark.parametrize(
    "siapkan, status, kini",
    [
        pytest.param(_siapkan_tagihan, dasar.STATUS_BELUM_BAYAR, KINI_DALAM_JENDELA, id="belum-bayar"),
        pytest.param(_siapkan_menunggu, dasar.STATUS_MENUNGGU, KINI_DALAM_JENDELA, id="menunggu"),
        pytest.param(_siapkan_ditolak, dasar.STATUS_DITOLAK, KINI_DALAM_JENDELA, id="ditolak"),
        pytest.param(_siapkan_dibatalkan, dasar.STATUS_DIBATALKAN, KINI_DALAM_JENDELA, id="dibatalkan"),
        pytest.param(_siapkan_tagihan, dasar.STATUS_KEDALUWARSA, kelas_kit.SESUDAH_JENDELA, id="kedaluwarsa"),
    ],
)
def test_order_belum_aktif_tetap_gratis(gate_nyala, kon_belajar, admin_db, siapkan, status, kini):
    siswa = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        siapkan(kon_admin, siswa)
        assert _status_order_terakhir(kon_admin, siswa, kini) == status
    assert ah.akses(kon_belajar, siswa, kini) == GRATIS


def test_order_lunas_belum_ditempatkan_memberi_tanpa_batas(gate_nyala, kon_belajar, admin_db):
    siswa = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, siswa, "mini")
        assert _status_order_terakhir(kon_admin, siswa, KINI_DALAM_JENDELA) == dasar.STATUS_AKTIF
        assert _jumlah_penempatan(kon_admin) == 0
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == PAKET


def test_order_lunas_masa_paket_lewat_kembali_gratis(gate_nyala, kon_belajar, admin_db):
    """Status lunas tetap AKTIF selamanya; masa paket (`kelas_akses.berakhir`) yang lewat menutup akses `paket`."""
    siswa = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, siswa, "mini")
        berakhir = kon_admin.execute("SELECT MAX(a.berakhir) FROM kelas_akses a JOIN kelas_order o ON o.id = a.order_id "
                                     "WHERE o.siswa_id=?", (siswa,)).fetchone()[0]
        assert berakhir is not None
        assert _status_order_terakhir(kon_admin, siswa, berakhir) == dasar.STATUS_AKTIF
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == PAKET
    assert ah.akses(kon_belajar, siswa, berakhir) == GRATIS


def test_order_lunas_anak_lain_tidak_membuka_akses_anak_ini(gate_nyala, kon_belajar, admin_db):
    anak_lunas = _anak(kon_belajar, "guru-luar")
    anak_lain = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, anak_lunas, "mini")
        assert _status_order_terakhir(kon_admin, anak_lunas, KINI_DALAM_JENDELA) == dasar.STATUS_AKTIF
        assert _jumlah_order(kon_admin, anak_lain) == 0
    assert ah.akses(kon_belajar, anak_lunas, KINI_DALAM_JENDELA) == PAKET
    assert ah.akses(kon_belajar, anak_lain, KINI_DALAM_JENDELA) == GRATIS


def _tidak_boleh_dibuka(*_args, **_kwargs):
    raise AssertionError("DB admin tidak boleh dibuka saat sakelar paket mati")


def test_sakelar_paket_mati_gratis_tanpa_membaca_db_admin(monkeypatch, kon_belajar, admin_db):
    siswa = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, siswa, "mini")
    monkeypatch.setenv(gate.NAMA_SAKELAR, "0")
    assert gate.aktif() is False
    monkeypatch.setattr(js, "buka", _tidak_boleh_dibuka)
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == GRATIS


def _admin_tak_siap(kasus, tmp_path):
    if kasus == "tanpa-jadwal":
        return kelas_kit.siapkan_db_kelas(_direktori(tmp_path, kasus))
    if kasus == "tidak-ada":
        return tmp_path / kasus / "admin.db"
    berkas = _direktori(tmp_path, kasus) / "admin.db"
    berkas.write_bytes(b"bukan sqlite")
    return berkas


@pytest.mark.parametrize("kasus", ["tanpa-jadwal", "tidak-ada", "bukan-sqlite"])
def test_db_admin_tak_terbaca_jadi_gratis_tanpa_galat(gate_nyala, kon_belajar, tmp_path, monkeypatch, caplog,
                                                       kasus):
    siswa = _anak(kon_belajar, "guru-luar")
    path = _admin_tak_siap(kasus, tmp_path)
    monkeypatch.setattr(admin_store, "BAWAAN", path)
    with pytest.raises(GALAT_BACA_UJI):
        with js.buka(path):
            pass
    with caplog.at_level(logging.WARNING):
        hasil = ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA)
    assert hasil == GRATIS
    assert any(rec.levelno == logging.WARNING for rec in caplog.records)
    assert str(path) not in caplog.text


def test_langganan_tetap_menang_atas_paket(gate_nyala, kon_belajar, admin_db, monkeypatch):
    siswa = _anak(kon_belajar, "guru-luar")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, siswa, "mini")
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == PAKET
    monkeypatch.setattr(ah, "_langganan_aktif", lambda kon, sid, kini: "2026-12-23")
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == ah.Akses(True, "langganan", "2026-12-23")


def test_les_tetap_menang_atas_paket(gate_nyala, kon_belajar, admin_db):
    siswa = _anak(kon_belajar, "guru-anggota")
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, siswa, "mini")
        assert _status_order_terakhir(kon_admin, siswa, KINI_DALAM_JENDELA) == dasar.STATUS_AKTIF
    assert ah.akses(kon_belajar, siswa, KINI_DALAM_JENDELA) == ah.Akses(True, "les", None)


def test_tawaran_tka_mengenali_paket_aktif(gate_nyala, kon_belajar, admin_db, monkeypatch):
    """`tka_tawaran`: hanya paket lunas yang masih berlaku menahan tawaran; DB tak terbaca = dianggap sudah punya."""
    from types import SimpleNamespace

    import harian_waktu
    import tka_tawaran

    monkeypatch.setattr(harian_waktu, "kini_baku", lambda _epoch: KINI_DALAM_JENDELA)
    lunas, belum = (SimpleNamespace(siswa_id=_anak(kon_belajar, "guru-luar")) for _ in range(2))
    with js.buka(admin_db, tulis_data=True) as kon_admin:
        kelas_kit.lunas(kon_admin, lunas.siswa_id, "mini")
    assert tka_tawaran._ada_paket_aktif((belum,)) is False
    assert tka_tawaran._ada_paket_aktif((belum, lunas)) is True
    monkeypatch.setattr(harian_waktu, "kini_baku", lambda _epoch: "2027-12-31T00:00:00")
    assert tka_tawaran._ada_paket_aktif((lunas,)) is False
    monkeypatch.setattr(admin_store, "BAWAAN", admin_db.parent / "tidak-ada.db")
    assert tka_tawaran._ada_paket_aktif((belum,)) is True
