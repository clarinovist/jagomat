"""Cache cerita LLM (B2): transaksi pemanggil dan tampilan halaman sesi.

Tombol guru "Ubah cerita soal" dan jalur bungkus_sesi sudah dihapus. Tes
penyajian cerita untuk sesi lama ada di test_question_views.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import llm  # noqa: E402
import teacher_pages  # noqa: E402

PENANDA_UBAH_CERITA = (
    "Ubah cerita soal",
    "Opsi tambahan",
    "cerita-tambahan-st",
    "kartu-variasi",
    "Mengubah redaksi",
    "/cerita/",
)


@pytest.fixture()
def db(tmp_path, monkeypatch):
    p = tmp_path / "uji.db"
    database.siapkan(p)
    monkeypatch.setattr(database, "BAWAAN", p)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-uji")
    return p


def test_cache_bungkus_mengikuti_rollback_transaksi_pemanggil(
    db, monkeypatch
):
    with database.buka(db) as kon:
        llm.ensure_table(kon)
        siswa = database.tambah_siswa(kon, "Anak")
        sesi = database.buat_sesi(kon, siswa, seed=42, jumlah_soal=1)
        soal = teacher_pages._soal_dari_baris(database.isi_sesi(kon, sesi)[0])
        monkeypatch.setattr(llm, "_panggil", lambda _pesan: soal.teks)
        kon.commit()
        kon.execute("SAVEPOINT transaksi_luar")

        assert llm.bungkus(kon, soal) is not None
        kon.execute("ROLLBACK TO SAVEPOINT transaksi_luar")
        kon.execute("RELEASE SAVEPOINT transaksi_luar")

        assert kon.execute("SELECT COUNT(*) FROM llm_cache").fetchone()[0] == 0


def test_halaman_sesi_dan_cetak_tidak_menawarkan_ubah_cerita(db):
    """Tombol "Ubah cerita soal" sudah dihapus: tidak muncul di halaman sesi
    maupun cetak, walau kunci DeepSeek terpasang (fixture db)."""
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "Anak")
        ses = database.buat_sesi(kon, sid, seed=42)
        html_sesi = teacher_pages.halaman_sesi_stitch(kon, ses).decode()
        html_cetak = teacher_pages.halaman_sesi_cetak(kon, ses).decode()
    for penanda in PENANDA_UBAH_CERITA:
        assert penanda not in html_sesi
        assert penanda not in html_cetak
