"""Saran topik tugas di form pertemuan Panel Guru: dari materi Peta Kemampuan anak dan tugas terakhirnya.

Cek 20 soal memakai nama materi ("Data & diagram", "Pecahan"), sedangkan pilihan tugas memakai topik ("Statistika",
"Berhitung"). Saran dulu membandingkan nama topik cek 15 soal, jadi hampir tidak pernah muncul untuk cek 20 soal.
"""
from __future__ import annotations

from contextlib import nullcontext

import pytest

import guru_kelas
import guru_murid_baca
import guru_panel_sesi
import guru_tugas_dasar

GURU = "akun_" + "a" * 32
GURU_LAIN = "akun_" + "b" * 32
OPSI = [(t, t) for t in ("pola-bilangan", "statistika", "geometri-datar", "berhitung-sekolah", "pengukuran",
                         "aritmetika-dasar")]


@pytest.fixture()
def saran(monkeypatch):
    """saran({siswa_id: (kelas, materi perlu dilatih)}, tugas={siswa_id: [baris tugas]}) -> id topik yang disarankan."""
    def hitung(anak: dict, tugas=None):
        monkeypatch.setattr(guru_murid_baca, "_belajar_ro", lambda: nullcontext_tertutup())
        monkeypatch.setattr(guru_murid_baca, "_peta",
                            lambda _kon, sid: None if anak[sid][1] is None else {"urutan": list(anak[sid][1])})
        monkeypatch.setattr(guru_kelas, "kelas_siswa", lambda ids: {i: anak[i][0] for i in ids})
        monkeypatch.setattr(guru_tugas_dasar, "daftar_siswa", lambda sid: (tugas or {}).get(sid, []))
        return guru_panel_sesi.disarankan(GURU, {"anggota": [{"siswa_id": s} for s in anak]}, OPSI)
    return hitung


class nullcontext_tertutup(nullcontext):
    """Koneksi tiruan: `closing()` memanggil `close()`."""

    def close(self):
        return None


@pytest.mark.parametrize("kelas,materi,topik", [
    (4, "Data & diagram", ["statistika"]),
    (4, "Geometri", ["geometri-datar"]),
    (4, "Pecahan", ["berhitung-sekolah"]),
    (6, "Pecahan", ["aritmetika-dasar"]),
    (4, "Pengukuran", ["pengukuran"]),
])
def test_materi_cek_20_soal_menyarankan_topik_kelasnya(saran, kelas, materi, topik):
    assert saran({1: (kelas, [materi])}) == topik


def test_nama_topik_hasil_cek_lama_tetap_dikenali(saran):
    assert saran({1: (4, ["Geometri datar"])}) == ["geometri-datar"]


def test_tiap_anak_kelompok_memakai_kelasnya_sendiri(saran):
    assert saran({1: (4, ["Data & diagram"]), 2: (6, ["Pecahan"])}) == ["statistika", "aritmetika-dasar"]


def test_tugas_terakhir_dari_guru_ini_ikut_disarankan(saran):
    tugas = {1: [{"guru_akun": GURU, "topik": "pola-bilangan"}], 2: [{"guru_akun": GURU_LAIN, "topik": "pengukuran"}]}
    assert saran({1: (4, None), 2: (4, None)}, tugas) == ["pola-bilangan"]


def test_tanpa_peta_dan_tanpa_tugas_tidak_ada_saran(saran):
    assert saran({1: (4, None)}) == [] and saran({1: (None, [])}) == []
