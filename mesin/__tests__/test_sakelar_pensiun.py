"""Enam sakelar yang dipensiunkan 15 Des 2026: fiturnya permanen, barisnya di DB dibiarkan apa adanya.

Yang dijaga:
  * soal dan cek 20 soal tersedia apa pun keadaan DB sakelar dan env lama (tanpa DB, DB rusak, baris lama mati);
  * menyimpan di halaman admin dan memperlebar DB lama tidak mengubah atau membuang baris pensiun, dan CHECK tetap
    memuat namanya (integrity_check SQLite ikut memeriksa CHECK; image lama harus tetap bisa membaca DB ini);
  * kode tidak lagi bisa membaca atau mengubah nama pensiun, dan riwayat admin tetap menamai perubahan lamanya.
Data sintetis; semua DB di tmp_path lewat SAKELAR_BERKAS_DB. Kiriman form dibangun dari halaman yang dirender.
"""
from __future__ import annotations

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_riwayat_gabungan  # noqa: E402
import admin_sakelar_pages as sak  # noqa: E402
import cek_gratis_skor  # noqa: E402
import feature_switch as fs  # noqa: E402
import generator  # noqa: E402
import question_context  # noqa: E402
import sakelar_registry as reg  # noqa: E402
from admin_transfer_kit import login_admin, minta_admin  # noqa: E402
from pesanan_transfer_http_kit import jam, keluarga, server, tertutup  # noqa: E402,F401
from test_admin_sakelar_form_tunggal import SAKELAR, _keadaan, _kirim  # noqa: E402

# Urutan CHECK DB produksi Des 2026 (15 nama); sembilan pertama = DB rilis sebelum lima gerbang materi ada.
NAMA_LIMA_BELAS = (
    "FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF", "OSN_CETAK_RINGKAS", "OSN_BANK_KALIMAT", "OSN_LOMBA",
    "DAFTAR_AKUN_ANAK", "LATIHAN_HARIAN", "PAKET_BELAJAR", "DAFTAR_GURU", "OSN_CEK_BLUEPRINT",
    "OSN_DASAR_LENGKAP", "OSN_BILANGAN_SEKOLAH", "OSN_MATEMATIKA_AWAL", "OSN_MATERI_DASAR", "OSN_LOMBA_SASMO",
)
NAMA_SEMBILAN = NAMA_LIMA_BELAS[:9]
KALIMAT = "OSN_BANK_KALIMAT"
WAKTU = "2026-12-01T00:00:00+00:00"
KEADAAN_DB = ("tanpa-db", "db-rusak", "baris-pensiun-mati")


@pytest.fixture
def berkas(tmp_path, monkeypatch):
    path = tmp_path / "sakelar.db"
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(path))
    for nama in fs._NAMA_SKEMA:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield path
    fs.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _buat_db(path, nama_check, baris):
    """DB sakelar buatan rilis lama: CHECK `nama_check`, user_version 1, satu audit untuk baris berevisi di atas 1."""
    daftar = ", ".join("'%s'" % nama for nama in nama_check)
    with closing(sqlite3.connect(path)) as kon, kon:
        kon.execute("CREATE TABLE sakelar (nama TEXT PRIMARY KEY CHECK (nama IN (%s)), "
                    "aktif INTEGER NOT NULL CHECK (aktif IN (0, 1)), "
                    "revisi INTEGER NOT NULL CHECK (revisi >= 1), diperbarui TEXT NOT NULL)" % daftar)
        kon.execute("CREATE TABLE audit_sakelar (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, "
                    "lama INTEGER, baru INTEGER NOT NULL, revisi INTEGER NOT NULL, actor_id TEXT NOT NULL, "
                    "dibuat TEXT NOT NULL)")
        for nama, aktif, revisi in baris:
            kon.execute("INSERT INTO sakelar VALUES (?, ?, ?, ?)", (nama, aktif, revisi, WAKTU))
            if revisi > 1:
                kon.execute("INSERT INTO audit_sakelar(nama, lama, baru, revisi, actor_id, dibuat) "
                            "VALUES (?, ?, ?, ?, 'pemilik', ?)", (nama, 1 - aktif, aktif, revisi, WAKTU))
        kon.execute("PRAGMA user_version = 1")
    fs.bersihkan_cache()


def _baca(path, sql):
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as kon:
        return kon.execute(sql).fetchall()


def _baris(path) -> dict:
    return {b[0]: b for b in _baca(path, "SELECT nama, aktif, revisi, diperbarui FROM sakelar")}


def _baris_pensiun(path) -> dict:
    return {nama: b for nama, b in _baris(path).items() if nama in fs.NAMA_PENSIUN}


# --- isi materi permanen ------------------------------------------------------------------

@pytest.fixture(params=KEADAAN_DB)
def keadaan(request, berkas, monkeypatch):
    """Tiga keadaan terburuk untuk sakelar lama, ditambah env lama yang mencoba mematikan."""
    if request.param == "db-rusak":
        berkas.write_bytes(b"bukan sqlite")
    elif request.param == "baris-pensiun-mati":
        _buat_db(berkas, NAMA_LIMA_BELAS, [(n, int(n not in fs.NAMA_PENSIUN), 2) for n in NAMA_LIMA_BELAS])
    for nama in fs.NAMA_PENSIUN:
        monkeypatch.setenv(nama, "0")
    fs.bersihkan_cache()
    return request.param


def test_materi_dan_cek_20_soal_permanen_apa_pun_keadaan_db_dan_env_lama(keadaan):
    # OSN_CEK_BLUEPRINT: cek baru kelas 1-6 selalu 20 soal.
    assert [cek_gratis_skor.jumlah_soal_untuk_kelas(kelas) for kelas in range(1, 7)] == [20] * 6
    # OSN_MATERI_DASAR, OSN_BILANGAN_SEKOLAH, OSN_MATEMATIKA_AWAL: topik ditawarkan dan soalnya bisa dibuat.
    ditawarkan = question_context.daftar_topik_latihan()
    for topik, level in (("bilangan-dasar", "P1"), ("bilangan-sekolah", "P4"), ("matematika-awal", "P1")):
        assert topik in ditawarkan, topik
        assert generator.buat_lembar(3, level=level, topik=topik).soal, topik
    # OSN_DASAR_LENGKAP: lembar bawaan bilangan dasar memuat lima jenis, bukan hanya penjumlahan.
    jenis = {soal.template_id for soal in generator.buat_lembar(3, level="P1", topik="bilangan-dasar").soal}
    assert len(jenis) == 5, jenis


# --- baris pensiun di DB dibiarkan --------------------------------------------------------

def test_simpan_di_halaman_admin_tidak_menyentuh_baris_pensiun(berkas, tertutup, admin):
    _buat_db(berkas, NAMA_LIMA_BELAS, [
        (nama, i % 2 if nama in fs.NAMA_PENSIUN else int(nama == KALIMAT), 1 + i % 3)
        for i, nama in enumerate(NAMA_LIMA_BELAS)])
    pensiun_sebelum = _baris_pensiun(berkas)
    audit_sebelum = _baca(berkas, "SELECT COUNT(*) FROM audit_sakelar")[0][0]
    assert len(pensiun_sebelum) == len(fs.NAMA_PENSIUN) == 6

    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: False})

    assert kode == 303 and _keadaan(KALIMAT) is False
    assert _baris_pensiun(berkas) == pensiun_sebelum
    audit_baru = _baca(berkas, "SELECT nama FROM audit_sakelar ORDER BY id")[audit_sebelum:]
    assert audit_baru == [(KALIMAT,)]
    halaman = minta_admin(tertutup, SAKELAR, admin)[1]
    for nama in fs.NAMA_PENSIUN:
        assert 'name="%s"' % nama not in halaman and sak.id_kartu(nama) not in halaman, nama
    assert _baca(berkas, "PRAGMA integrity_check") == [("ok",)]


def test_memperlebar_db_sembilan_nama_menyimpan_semua_baris_dan_lolos_integrity_check(berkas):
    _buat_db(berkas, NAMA_SEMBILAN, [(nama, i % 2, 1 + i % 3) for i, nama in enumerate(NAMA_SEMBILAN)])
    baris_lama = _baris(berkas)
    audit_lama = _baca(berkas, "SELECT id, nama, lama, baru, revisi, actor_id, dibuat FROM audit_sakelar ORDER BY id")

    fs.ubah(KALIMAT, False, actor_id="uji", revisi_diharapkan=baris_lama[KALIMAT][2], seed=reg.seed_env(), path=berkas)

    baris_kini = _baris(berkas)
    assert {nama: baris_kini[nama] for nama in NAMA_SEMBILAN if nama != KALIMAT} == {
        nama: b for nama, b in baris_lama.items() if nama != KALIMAT}  # termasuk OSN_CETAK_RINGKAS yang pensiun
    assert set(baris_kini) == set(NAMA_SEMBILAN) | set(fs.NAMA_SAKELAR)  # nama pensiun baru tidak disemai
    audit_kini = _baca(berkas, "SELECT id, nama, lama, baru, revisi, actor_id, dibuat FROM audit_sakelar ORDER BY id")
    assert audit_kini[:len(audit_lama)] == audit_lama and audit_kini[-1][1:4] == (KALIMAT, 1, 0)
    sql = _baca(berkas, "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'sakelar'")[0][0]
    assert all("'%s'" % nama in sql for nama in NAMA_LIMA_BELAS)
    assert _baca(berkas, "PRAGMA user_version") == [(1,)] and _baca(berkas, "PRAGMA integrity_check") == [("ok",)]


def test_check_db_baru_tetap_menerima_nama_pensiun_untuk_image_lama_dan_menolak_nama_asing(berkas):
    fs.ubah(KALIMAT, True, actor_id="uji", revisi_diharapkan=1, seed=reg.seed_env(), path=berkas)
    assert set(_baris(berkas)) == set(fs.NAMA_SAKELAR)
    with closing(sqlite3.connect(berkas)) as kon, kon:
        for nama in fs.NAMA_PENSIUN:  # seperti image lama yang menyemai barisnya sendiri setelah rollback
            kon.execute("INSERT INTO sakelar VALUES (?, 1, 1, ?)", (nama, WAKTU))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO sakelar VALUES ('PENDAMPING_AKTIF', 1, 1, ?)", (WAKTU,))
    assert _baca(berkas, "PRAGMA integrity_check") == [("ok",)]


# --- nama pensiun tidak lagi bisa dipakai kode ---------------------------------------------

@pytest.mark.parametrize("nama", fs.NAMA_PENSIUN)
def test_nama_pensiun_ditolak_aktif_dan_ubah_tanpa_menulis(nama, berkas):
    _buat_db(berkas, NAMA_LIMA_BELAS, [(n, 1, 2) for n in NAMA_LIMA_BELAS])
    sebelum = _baris(berkas)
    with pytest.raises(ValueError, match="tidak dikenal"):
        fs.aktif(nama, lambda: True, path=berkas)
    with pytest.raises(ValueError, match="tidak dikenal"):
        fs.ubah(nama, False, actor_id="uji", revisi_diharapkan=2, seed=reg.seed_env(), path=berkas)
    with pytest.raises(KeyError):
        reg.info(nama)
    assert _baris(berkas) == sebelum


# --- riwayat ------------------------------------------------------------------------------

def test_riwayat_admin_tetap_menamai_perubahan_sakelar_pensiun(berkas):
    _buat_db(berkas, NAMA_LIMA_BELAS, [(n, 1, 2) for n in NAMA_LIMA_BELAS])

    tindakan = [entri.tindakan for entri in admin_riwayat_gabungan.baca_sakelar(50)]

    assert len(tindakan) == len(NAMA_LIMA_BELAS)
    assert '"Cek 20 soal per kelas" dinyalakan' in tindakan
    for nama, label in reg.LABEL_PENSIUN.items():
        assert '"%s" dinyalakan' % label in tindakan, nama
    assert not any(nama in teks for nama in NAMA_LIMA_BELAS for teks in tindakan)  # bukan nama teknis
