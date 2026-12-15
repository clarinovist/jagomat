"""Sisa uji sesi remedial setelah fitur latihan ulang dicabut (keputusan Pemilik 2 Des 2026).

Yang masih dikunci di sini:
  1. Sesi remedial lama tetap terbaca (badge, topik tersimpan) tanpa form baru.
  2. Tombol latihan ulang tidak muncul di halaman anak.
  3. POST ke rute latihan gabungan dan remedial yang sudah dihapus tetap 404,
     tanpa membuat sesi atau soal baru.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import topics  # noqa: E402
import teacher_pages  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402


@pytest.fixture()
def db(tmp_path, monkeypatch):
    p = tmp_path / "uji.db"
    database.siapkan(p)
    monkeypatch.setattr(database, "BAWAAN", p)
    return p


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


def _sesi_dengan_kesalahan(kon, nama="AnakRemedial"):
    """Sesi yang sudah dinilai: soal 1 benar, soal 2 & 3 salah."""
    import reports

    sid = database.tambah_siswa(kon, nama, pemilik="guru")
    sesi_id = database.buat_sesi(kon, sid, seed=7, jumlah_soal=4)
    baris = database.isi_sesi(kon, sesi_id)
    database.simpan_jawaban(kon, baris[0]["sesi_soal_id"],
                            jawaban=baris[0]["kunci"], cara="hitung")
    for b in baris[1:3]:
        database.simpan_jawaban(kon, b["sesi_soal_id"],
                                jawaban="999999", cara="hitung")
    reports.diagnosa_murid(kon, sesi_id)
    database.tandai_selesai(kon, sesi_id)
    kon.execute(
        "UPDATE sesi SET direview = datetime('now', '+7 hours') WHERE id = ?",
        (sesi_id,),
    )
    return sid, sesi_id


def test_buat_sesi_dari_urutan_menolak_jenis_asing(db):
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "Anak Jenis", pemilik="guru")
        with pytest.raises(ValueError, match="jenis sesi"):
            database.buat_sesi_dari_urutan(
                kon,
                sid,
                seed=45,
                urutan=("soal_umur",),
                topik=topics.paket_untuk_template(["soal_umur"]),
                level="P3",
                jenis="asing",
            )
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(
                "INSERT INTO sesi (siswa_id, seed, jenis) VALUES (?, ?, ?)",
                (sid, 46, "asing"),
            )


# ── 3. Tombol + rute HTTP ─────────────────────────────────────────────


def _anak_dengan_kesalahan(server, nama="feby"):
    with server.buka() as kon:
        sid, _ = _sesi_dengan_kesalahan(kon, nama)
    return sid


@pytest.mark.usefixtures("tata_letak_guru_lama")
def test_tanpa_latihan_ulang_meski_ada_kesalahan(server):
    """Form remedial sudah dihapus: anak dengan kesalahan tercatat tetap tanpa tombolnya."""
    sid = _anak_dengan_kesalahan(server, "AnakTombolR")
    kode, isi, _ = server.minta(
        f"/anak/{sid}?section=latihan", auth=("guru", SANDI_GURU)
    )
    assert kode == 200
    assert "/sesi-remedial/" not in isi
    assert 'action="/sesi-baru/' in isi


def test_tombol_latihan_ulang_absen_kalau_belum_ada_kesalahan(server):
    """Tanpa dasar data, jangan menawarkan remedial."""
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakBaruBanget", pemilik="guru")
    kode, isi, _ = server.minta(f"/anak/{sid}", auth=("guru", SANDI_GURU))
    assert kode == 200
    assert "/sesi-remedial/" not in isi


def _hitung_sesi_dan_soal(server):
    with server.buka() as kon:
        sesi = kon.execute("SELECT COUNT(*) AS n FROM sesi").fetchone()["n"]
        soal = kon.execute("SELECT COUNT(*) AS n FROM sesi_soal").fetchone()["n"]
    return sesi, soal


def test_post_gabungan_dan_remedial_sudah_dihapus_jadi_404_tak_dikenal(server):
    """Fitur latihan gabungan dan remedial dihapus dari web.

    Guru pemilik yang sah tetap ditolak: POST ke rute yang dihapus harus
    menghasilkan respons identik dengan rute tak dikenal dan tidak membuat
    sesi atau soal baru.
    """
    sid = _anak_dengan_kesalahan(server, "AnakRuteHapus")
    fokus = "soal_umur"  # rute sudah dihapus: nilai ini hanya pengisi, tidak diproses
    kiriman = {
        "/sesi-gabungan/": {
            "topik": ["pola-bilangan", "aritmetika-dasar"],
            "jumlah_soal": "10",
            "mode": "drill",
        },
        "/sesi-remedial/": {"template_id": fokus, "jumlah_soal": "10"},
    }
    kode_kontrol, isi_kontrol, _ = server.minta(
        f"/sesi-tidak-ada/{sid}", auth=("guru", SANDI_GURU),
        data=kiriman["/sesi-remedial/"],
    )
    for awalan, data in kiriman.items():
        sebelum = _hitung_sesi_dan_soal(server)
        kode, isi, _ = server.minta(
            f"{awalan}{sid}", auth=("guru", SANDI_GURU), data=data,
        )
        assert kode == 404
        assert (kode, isi) == (kode_kontrol, isi_kontrol)
        assert _hitung_sesi_dan_soal(server) == sebelum


def test_remedial_topik_tersimpan_bisa_dibaca_ulang(db):
    """Kolom sesi.topik sesi remedial harus bisa direkonstruksi paketnya,
    supaya halaman lembar/cetak tidak jatuh ke paket bawaan yang salah."""
    paket_asal = topics.paket_untuk_template(["soal_umur"])
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakTopikSimpan", pemilik="guru")
        rem = database.buat_sesi_dari_urutan(
            kon, sid, seed=808, urutan=("soal_umur",) * 4, topik=paket_asal,
            level=next(iter(paket_asal.komposisi)), jenis="remedial",
        )
        nilai = kon.execute(
            "SELECT topik FROM sesi WHERE id = ?", (rem,)
        ).fetchone()["topik"]
        template = {b["template_id"] for b in database.isi_sesi(kon, rem)}
    paket = topics.dari_sesi(nilai)
    assert template <= set(paket.templates), (
        f"paket {nilai!r} tidak memuat template sesinya sendiri"
    )


def test_sesi_remedial_lama_tampil_berbadge_tanpa_form(db):
    """Sesi remedial yang sudah ada tetap terbaca dengan badge, tanpa form remedial baru."""
    paket = topics.paket_untuk_template(["soal_umur"])
    with database.buka(db) as kon:
        sid, _ = _sesi_dengan_kesalahan(kon, "AnakBadgeR")
        rem = database.buat_sesi_dari_urutan(
            kon, sid, seed=31, urutan=("soal_umur",) * 6, topik=paket,
            level=next(iter(paket.komposisi)), jenis="remedial",
        )
        halaman = teacher_pages.halaman_sesi_stitch(kon, rem).decode()
    assert '<span class="st-badge latihan">Remedial</span>' in halaman
    assert 'action="/sesi-remedial/' not in halaman
    assert 'name="sumber_sesi_id"' not in halaman
