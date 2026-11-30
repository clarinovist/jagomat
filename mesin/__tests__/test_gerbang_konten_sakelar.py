"""Empat gerbang konten dibaca lewat sakelar admin; env hanya fallback saat baris DB belum ada.

Untuk tiap gerbang: (1) tanpa berkas DB, env dibaca persis seperti sebelumnya (bawaan, "0"/"1", nilai ngawur
ValueError); (2) baris DB menang atas env tanpa menyentuh env; (3) DB rusak atau skema salah mematikan tanpa
menyentuh env; (4) registri memuat tiga belas nama berurutan dan tiap dari_env terhubung; (5) DB lama sembilan
nama dimigrasi (CHECK diperlebar, baris dan audit lama utuh); (6) palang topik dan template mengikuti DB.
Semua DB uji di tmp_path lewat SAKELAR_BERKAS_DB; data sintetis.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

import basic_numbers_versions as dasar
import blueprint_versions as blueprint
import feature_switch as fs
import matematika_awal_versions as matawal
import question_context
import sakelar_registry as reg
import school_numbers_versions as sekolah

NAMA_SEMBILAN = (
    "FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF", "OSN_CETAK_RINGKAS", "OSN_BANK_KALIMAT",
    "OSN_LOMBA", "DAFTAR_AKUN_ANAK", "LATIHAN_HARIAN", "PAKET_BELAJAR", "DAFTAR_GURU",
)
NAMA_GERBANG = (
    "OSN_CEK_BLUEPRINT", "OSN_BILANGAN_SEKOLAH",
    "OSN_MATEMATIKA_AWAL", "OSN_MATERI_DASAR",
)
# (nama sakelar, fungsi aktif, bawaan bila env tidak diatur)
GERBANG = (
    ("OSN_CEK_BLUEPRINT", blueprint.blueprint_aktif, False),
    ("OSN_BILANGAN_SEKOLAH", sekolah.bilangan_sekolah_aktif, False),
    ("OSN_MATEMATIKA_AWAL", matawal.matematika_awal_aktif, True),
    ("OSN_MATERI_DASAR", question_context.materi_dasar_aktif, False),
)
PERINGATAN = ("Nyalakan hanya setelah isi materinya disetujui dan cadangan pemulihan sudah mengenali "
              "jenis soal barunya.")
SEED_KOSONG = {nama: False for nama in fs.NAMA_SAKELAR}
DDL_AUDIT = (
    "CREATE TABLE audit_sakelar (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, lama INTEGER, "
    "baru INTEGER NOT NULL, revisi INTEGER NOT NULL, actor_id TEXT NOT NULL, dibuat TEXT NOT NULL)")


@pytest.fixture(autouse=True)
def lingkungan_bersih(monkeypatch):
    for nama in NAMA_GERBANG + ("OSN_DASAR_LENGKAP",):
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture
def berkas(tmp_path, monkeypatch):
    path = tmp_path / "sakelar.db"
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(path))
    return path


def _atur(path, nama, aktif, revisi=1):
    return fs.ubah(nama, aktif, actor_id="uji", revisi_diharapkan=revisi, seed=SEED_KOSONG, path=path)


def _baca(path, sql, parameter=()):
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as kon:
        return kon.execute(sql, parameter).fetchall()


def _db_sembilan_nama(path):
    """DB sakelar persis seperti rilis sebelum gerbang konten: CHECK sembilan nama, user_version 1, satu audit."""
    daftar = ", ".join("'%s'" % nama for nama in NAMA_SEMBILAN)
    with closing(sqlite3.connect(path)) as kon, kon:
        kon.execute(
            "CREATE TABLE sakelar (nama TEXT PRIMARY KEY CHECK (nama IN (%s)), "
            "aktif INTEGER NOT NULL CHECK (aktif IN (0, 1)), "
            "revisi INTEGER NOT NULL CHECK (revisi >= 1), diperbarui TEXT NOT NULL)" % daftar)
        kon.execute(DDL_AUDIT)
        kon.executemany(
            "INSERT INTO sakelar VALUES (?, ?, ?, '2026-11-01T00:00:00+00:00')",
            [(nama, i % 2, 1 + i % 3) for i, nama in enumerate(NAMA_SEMBILAN)])
        kon.execute("INSERT INTO audit_sakelar(nama, lama, baru, revisi, actor_id, dibuat)"
                    " VALUES ('FUNNEL_AKTIF', 0, 1, 2, 'pemilik', '2026-11-01T00:00:00+00:00')")
        kon.execute("PRAGMA user_version = 1")


# --- (1) tanpa berkas DB: perilaku env lama -------------------------------------------------

@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_tanpa_berkas_db_bawaan_dan_nilai_env_seperti_sebelumnya(nama, aktif_fn, bawaan, berkas, monkeypatch):
    assert aktif_fn() is bawaan
    monkeypatch.setenv(nama, "1")
    assert aktif_fn() is True
    monkeypatch.setenv(nama, "0")
    assert aktif_fn() is False
    assert not berkas.exists()


@pytest.mark.parametrize("nilai", ["2", "ya", "true", "on", "", "01"])
@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_tanpa_berkas_db_nilai_env_ngawur_valueerror(nama, aktif_fn, bawaan, nilai, berkas, monkeypatch):
    monkeypatch.setenv(nama, nilai)
    with pytest.raises(ValueError, match=nama):
        aktif_fn()


# --- (2) baris DB menang atas env ------------------------------------------------------------

@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_baris_db_aktif_menang_atas_env_mati(nama, aktif_fn, bawaan, berkas, monkeypatch):
    _atur(berkas, nama, True)
    monkeypatch.setenv(nama, "0")
    assert aktif_fn() is True


@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_baris_db_mati_menang_atas_env_hidup(nama, aktif_fn, bawaan, berkas, monkeypatch):
    _atur(berkas, nama, False)
    monkeypatch.setenv(nama, "1")
    assert aktif_fn() is False


@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_baris_db_menang_tanpa_membaca_env(nama, aktif_fn, bawaan, berkas, monkeypatch):
    _atur(berkas, nama, True)
    monkeypatch.setenv(nama, "ngawur")  # bila env ikut dibaca, ValueError
    assert aktif_fn() is True


# --- (3) DB rusak atau skema salah: mati tanpa menyentuh env -------------------------------

@pytest.mark.parametrize("nilai", ["1", "ngawur"])
@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_db_rusak_mati_walau_env_hidup_atau_tak_sah(nama, aktif_fn, bawaan, nilai, berkas, monkeypatch):
    berkas.write_text("bukan sqlite")
    monkeypatch.setenv(nama, nilai)
    assert aktif_fn() is False


@pytest.mark.parametrize("nilai", ["1", "ngawur"])
@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_skema_db_tak_dikenal_mati_tanpa_menyentuh_env(nama, aktif_fn, bawaan, nilai, berkas, monkeypatch):
    with closing(sqlite3.connect(berkas)) as kon, kon:
        kon.execute("PRAGMA user_version = 7")
    monkeypatch.setenv(nama, nilai)
    assert aktif_fn() is False


# --- (4) registri: tiga belas nama, urutan, dan dari_env terhubung --------------------------

def test_nama_sakelar_sembilan_lama_lalu_empat_gerbang_konten_berurutan():
    assert fs.NAMA_SAKELAR == NAMA_SEMBILAN + NAMA_GERBANG


def test_versi_skema_tetap_satu_agar_kode_lama_tetap_bisa_membaca():
    assert fs.VERSI_SKEMA == 1


def test_seed_env_memuat_tiga_belas_nama_berurutan_sebagai_bool(monkeypatch):
    for nama in NAMA_GERBANG:
        monkeypatch.delenv(nama, raising=False)
    seed = reg.seed_env()
    assert tuple(seed) == fs.NAMA_SAKELAR
    assert all(type(nilai) is bool for nilai in seed.values())
    assert seed["OSN_MATEMATIKA_AWAL"] is True and seed["OSN_CEK_BLUEPRINT"] is False


@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_dari_env_registri_terhubung_ke_nilai_env(nama, aktif_fn, bawaan, monkeypatch):
    monkeypatch.setenv(nama, "1")
    assert reg.info(nama).dari_env() is True
    monkeypatch.setenv(nama, "0")
    assert reg.info(nama).dari_env() is False
    monkeypatch.setenv(nama, "ngawur")
    with pytest.raises(ValueError):
        reg.info(nama).dari_env()
    assert reg.seed_env()[nama] is False  # nilai ngawur tampil mati, tidak merambat ke halaman


@pytest.mark.parametrize("nama", NAMA_GERBANG)
def test_teks_gerbang_untuk_pemilik_berkelompok_belajar_dan_berperingatan(nama):
    info = reg.info(nama)
    assert info.kelompok == reg.KELOMPOK_BELAJAR
    assert info.label.strip() and info.dampak.strip()
    assert PERINGATAN in info.dampak
    assert not set(info.dampak) & set("'\"&")
    assert "env" not in (info.label + info.dampak + info.akibat_mati).lower()


@pytest.mark.parametrize("nama", NAMA_GERBANG)
def test_akibat_mati_menjaga_soal_yang_sudah_ada(nama):
    akibat = reg.info(nama).akibat_mati
    assert akibat.endswith(".")
    assert "tidak berubah" in akibat and "tetap terbaca" in akibat


# --- (5) migrasi DB sembilan nama ------------------------------------------------------------

@pytest.mark.parametrize("nama,aktif_fn,bawaan", GERBANG)
def test_db_lama_tanpa_baris_gerbang_mengikuti_env_seperti_rilis_sekarang(nama, aktif_fn, bawaan, berkas, monkeypatch):
    _db_sembilan_nama(berkas)
    monkeypatch.setenv(nama, "1")
    assert aktif_fn() is True
    monkeypatch.setenv(nama, "0")
    fs.bersihkan_cache()
    assert aktif_fn() is False


def test_ubah_pertama_memperlebar_check_dan_mempertahankan_baris_serta_audit_lama(berkas):
    _db_sembilan_nama(berkas)
    baris_lama = _baca(berkas, "SELECT nama, aktif, revisi, diperbarui FROM sakelar ORDER BY nama")
    audit_lama = _baca(berkas, "SELECT id, nama, lama, baru, revisi, actor_id, dibuat FROM audit_sakelar ORDER BY id")

    _atur(berkas, "OSN_CEK_BLUEPRINT", True)

    baris_kini = _baca(berkas, "SELECT nama, aktif, revisi, diperbarui FROM sakelar ORDER BY nama")
    audit_kini = _baca(berkas, "SELECT id, nama, lama, baru, revisi, actor_id, dibuat FROM audit_sakelar ORDER BY id")
    assert all(baris in baris_kini for baris in baris_lama)
    assert audit_kini[:len(audit_lama)] == audit_lama
    assert len(audit_kini) == len(audit_lama) + 1
    assert audit_kini[-1][1:4] == ("OSN_CEK_BLUEPRINT", 0, 1)
    sql = _baca(berkas, "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'sakelar'")[0][0]
    assert all("'%s'" % nama in sql for nama in fs.NAMA_SAKELAR)
    assert _baca(berkas, "PRAGMA user_version") == [(1,)]


def test_nama_gerbang_baru_tersimpan_setelah_migrasi_dan_nama_asing_tetap_ditolak(berkas):
    _db_sembilan_nama(berkas)
    _atur(berkas, "OSN_MATERI_DASAR", True)
    assert _baca(berkas, "SELECT aktif FROM sakelar WHERE nama = ?", ("OSN_MATERI_DASAR",)) == [(1,)]
    with closing(sqlite3.connect(berkas)) as kon, kon:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO sakelar VALUES ('PENDAMPING_AKTIF', 1, 1, '2026-11-01T00:00:00+00:00')")


# --- (6) palang topik dan template mengikuti DB ----------------------------------------------

def test_palang_cek_blueprint_mengikuti_baris_db(berkas, monkeypatch):
    monkeypatch.setenv("OSN_CEK_BLUEPRINT", "0")
    tid = sorted(blueprint.TEMPLATE_BARU)[0]
    _atur(berkas, "OSN_CEK_BLUEPRINT", True)
    assert blueprint.topik_dibuka("cek-blueprint") is True
    assert blueprint.template_dibuka(tid) is True
    _atur(berkas, "OSN_CEK_BLUEPRINT", False, revisi=2)
    assert blueprint.topik_dibuka("cek-blueprint") is False
    assert blueprint.template_dibuka(tid) is False


def test_palang_bilangan_sekolah_mengikuti_baris_db(berkas, monkeypatch):
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "1")
    tid = sorted(sekolah.TEMPLATE_BARU)[0]
    _atur(berkas, "OSN_BILANGAN_SEKOLAH", False)
    assert sekolah.topik_dibuka("bilangan-sekolah") is False
    assert sekolah.template_dibuka(tid) is False
    _atur(berkas, "OSN_BILANGAN_SEKOLAH", True, revisi=1)  # False dari seed: tak ada revisi baru
    assert sekolah.topik_dibuka("bilangan-sekolah") is True
    assert sekolah.template_dibuka(tid) is True


def test_palang_matematika_awal_mengikuti_baris_db(berkas, monkeypatch):
    monkeypatch.setenv("OSN_MATEMATIKA_AWAL", "1")
    tid = sorted(matawal.TEMPLATE_BARU)[0]
    _atur(berkas, "OSN_MATEMATIKA_AWAL", False)
    assert matawal.topik_dibuka("matematika-awal") is False
    assert matawal.template_dibuka(tid) is False
    _atur(berkas, "OSN_MATEMATIKA_AWAL", True, revisi=1)  # False dari seed: tak ada revisi baru
    assert matawal.topik_dibuka("matematika-awal") is True


def test_dasar_lengkap_tetap_env_saja_sakelar_admin_tidak_memengaruhi(berkas, monkeypatch):
    """Gerbang OSN_DASAR_LENGKAP SENGAJA env-only, bukan sakelar admin.

    Alasan: komposisi writer dan keterangan level Bilangan Dasar dibekukan saat impor topic_basic_numbers
    (baris ~339 dan ~346). Sakelar yang diubah saat proses berjalan tidak konsisten dengan writer itu, jadi
    gerbang ini tetap di luar feature_switch sampai topic_basic_numbers/topics membaca saat dipanggil.
    Tes ini mengunci tiga hal: nama tidak ada di NAMA_SAKELAR, DB sakelar tidak bisa menyimpannya, dan
    dasar_lengkap_aktif() hanya mengikuti env walau DB sakelar sudah ada.
    """
    assert "OSN_DASAR_LENGKAP" not in fs.NAMA_SAKELAR
    _atur(berkas, "OSN_CEK_BLUEPRINT", True)  # DB sakelar ada, tanpa baris untuk gerbang ini
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    assert dasar.dasar_lengkap_aktif() is True
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")
    assert dasar.dasar_lengkap_aktif() is False
    with pytest.raises(ValueError, match="tidak dikenal"):
        _atur(berkas, "OSN_DASAR_LENGKAP", True)


def test_palang_dasar_lengkap_mengikuti_env_saja(monkeypatch):
    tid = sorted(dasar.TEMPLATE_BARU)[0]
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    assert dasar.template_dibuka(tid) is True
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")
    assert dasar.template_dibuka(tid) is False


def test_materi_dasar_mengikuti_baris_db_di_daftar_dan_pastikan(berkas, monkeypatch):
    monkeypatch.setenv("OSN_MATERI_DASAR", "1")
    _atur(berkas, "OSN_MATERI_DASAR", False)
    assert "bilangan-dasar" not in question_context.daftar_topik_latihan()
    with pytest.raises(ValueError, match="Materi ini belum dibuka"):
        question_context.pastikan_materi_dibuka(["bilangan-dasar"])
    _atur(berkas, "OSN_MATERI_DASAR", True, revisi=1)  # False dari seed: tak ada revisi baru
    assert "bilangan-dasar" in question_context.daftar_topik_latihan()
    question_context.pastikan_materi_dibuka(["bilangan-dasar"])
