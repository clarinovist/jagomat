"""Tugas guru untuk anak pendaftar: `siswa.tingkat` kosong, kelas ada di profil belajar (keputusan Pemilik 28 Des 2026).

Level soal mengikuti kelas sekolah (kelas n = Pn) hanya bila tingkat kosong; tingkat yang terisi menang dan kolom itu
tidak pernah ditulis dari sini. Data sepenuhnya sintetis.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import guru_tugas_aturan as aturan
import guru_tugas_buat as gtb
import guru_tugas_penilaian_http as tp_http
import tingkat_soal
import topics
from cek_http_kit import AKUN_A, id_akun, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from harian_mutasi_kit import uji_mutasi
from kesulitan_kit import keadaan, kirim_buat, sesi_anak, set_tingkat, token_buat, topik_tanpa
from test_guru_tugas_penilaian_v2 import _hidden, berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

KINI = "2026-11-24T01:55:00"
TES = Path(__file__).name
SALIN_TES = tuple(p.name for p in Path(__file__).parent.glob("*.py"))


def _pendaftar(server, siswa_id: int, kelas) -> None:
    """Keadaan anak hasil pendaftaran publik: tingkat kosong, kelas sekolah di profil belajar."""
    set_tingkat(server, siswa_id, "")
    with server.buka() as kon:
        kon.execute("INSERT INTO profil_belajar (siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1) "
                    "ON CONFLICT(siswa_id) DO UPDATE SET kelas_sekolah = excluded.kelas_sekolah", (siswa_id, kelas))
        kon.commit()


def _topik_bukan_level_pertama(level: str) -> str:
    """Topik tugas yang punya `level` tetapi level pertamanya lain: level mentah '' akan jatuh ke level pertama itu."""
    for id_topik, _label in aturan.daftar_topik_tugas():
        komposisi = topics.ambil(id_topik).komposisi
        if level in komposisi and next(iter(komposisi)) != level:
            return id_topik
    raise AssertionError("tidak ada topik uji untuk " + level)


def _isian(jadwal, topik, kesulitan="sedang", **lain) -> dict:
    return {"untuk": "privat:" + jadwal["ord_beta"], "topik": topik, "jumlah": "5", "kesulitan": kesulitan, **lain}


def _tingkat_mentah(server, siswa_id: int) -> str:
    with server.buka() as kon:
        return kon.execute("SELECT tingkat FROM siswa WHERE id=?", (siswa_id,)).fetchone()[0]


@pytest.mark.parametrize("kelas, kesulitan, level", [(2, "sedang", "P2"), (2, "mudah", "P1"), (5, "sedang", "P5"),
                                                    (5, "sulit", "P6")])
def test_tugas_anak_pendaftar_tersimpan_di_level_kelasnya(server, jadwal, jam, v2_hidup, kelas, kesulitan, level):
    jam.nilai = KINI
    beta = jadwal["beta"]
    _pendaftar(server, beta, kelas)
    topik = _topik_bukan_level_pertama(level) if level != "P1" else "matematika-awal"

    kode, isi, _ = kirim_buat(server, token_buat(server), _isian(jadwal, topik, kesulitan))

    assert kode == 200 and "Tugas berhasil dibuat." in isi
    assert [lv for _id, lv in sesi_anak(server, beta)] == [level]
    assert _tingkat_mentah(server, beta) == ""


def test_pratinjau_lalu_kirim_memakai_level_yang_sama(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    beta = jadwal["beta"]
    _pendaftar(server, beta, 2)
    topik = _topik_bukan_level_pertama("P2")
    _, pratinjau, _ = kirim_buat(server, token_buat(server), _isian(jadwal, topik, aksi="pratinjau"))
    seed = int(_hidden(pratinjau, "seed"))

    kode, isi, _ = kirim_buat(server, _hidden(pratinjau, "token"), _isian(
        jadwal, topik, aksi="kirim", seed=str(seed), token_pratinjau=_hidden(pratinjau, "token_pratinjau")))

    assert kode == 200 and "Tugas berhasil dibuat." in isi
    with server.buka() as kon:
        assert tuple(kon.execute("SELECT seed, level FROM sesi WHERE siswa_id=?", (beta,)).fetchone()) == (seed, "P2")


def test_jalur_bersama_tanpa_level_memakai_kelas_sekolah(server, jadwal, jam, v2_hidup):
    """Titik kirim yang dipakai form lama dan form Setelah sesi (`level` tidak diisi)."""
    _pendaftar(server, jadwal["beta"], 2)

    gtb.buat_sesi_dan_catat(id_akun(AKUN_A), jadwal["beta"], _topik_bukan_level_pertama("P2"), None, KINI)

    assert [lv for _id, lv in sesi_anak(server, jadwal["beta"])] == ["P2"]
    assert gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"])) == gtb.opsi_topik("P2") != []


def test_label_kesulitan_mengikuti_kelas_sekolah(server, jadwal):
    _pendaftar(server, jadwal["beta"], 4)
    assert tp_http._tingkat_siswa_banyak([jadwal["beta"]]) == {jadwal["beta"]: "P4"}


def test_tingkat_terisi_menang_atas_kelas_sekolah(server, jadwal):
    _pendaftar(server, jadwal["beta"], 2)
    set_tingkat(server, jadwal["beta"], "P4")
    assert gtb.tingkat_anak(jadwal["beta"]) == "P4"


def test_anak_tidak_ada_berbeda_dari_kelas_kosong(server, jadwal):
    _pendaftar(server, jadwal["beta"], None)
    assert gtb.tingkat_anak(jadwal["beta"]) == ""
    assert gtb.tingkat_anak(999_999) is None


@pytest.mark.parametrize("kesulitan", ["mudah", "sedang", "sulit"])
def test_kelas_belum_diisi_ditolak_dengan_alasan_tanpa_efek(server, jadwal, jam, v2_hidup, kesulitan):
    jam.nilai = KINI
    _pendaftar(server, jadwal["beta"], None)
    token, sebelum = token_buat(server), keadaan()

    kode, isi, _ = kirim_buat(server, token, _isian(jadwal, "matematika-awal", kesulitan))

    assert kode == 400 and tp_http.TEKS_KELAS_BELUM_DIISI in isi
    assert keadaan() == sebelum


def test_topik_tanpa_soal_di_level_menyebut_topik_yang_tersedia(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _pendaftar(server, jadwal["beta"], 2)
    token, sebelum = token_buat(server), keadaan()

    kode, isi, _ = kirim_buat(server, token, _isian(jadwal, topik_tanpa("P2")))

    assert kode == 400 and "belum punya soal untuk level Kelas 2" in isi
    assert all(label in isi for _id, label in gtb.opsi_topik("P2"))
    assert keadaan() == sebelum


@pytest.mark.parametrize("berkas, lama, baru, tes", [
    ("tingkat_soal.py", "if tingkat or kelas is None:", "if True:", "tersimpan_di_level_kelasnya"),
    ("tingkat_soal.py", "if tingkat or kelas is None:", "if kelas is None:", "tingkat_terisi_menang"),
    ("guru_tugas_buat.py", "level = tingkat_soal.efektif(kon, siswa_id)", "level = None", "jalur_bersama_tanpa_level"),
], ids=["tanpa-fallback", "kelas-menang", "titik-kirim"])
def test_mutasi_level_kelas_sekolah(tmp_path, berkas, lama, baru, tes):
    uji_mutasi(tmp_path, berkas, [(lama, baru)], TES, tes, SALIN_TES)
