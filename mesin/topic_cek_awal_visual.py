"""Proyeksi bergambar untuk jenis soal cek kelas 1-2 milik topik `cek-blueprint` (keputusan Pemilik 15 Des 2026).

Jenis di sini memakai descriptor `adegan_awal` v1 yang sudah ada dan ikut sakelar keluarga visual
`matematika-awal` (didaftarkan lewat `topic_matematika_awal_visual._PROYEKTOR`). Kunci, pilihan ganda,
malrule, dan pembahasan tetap milik soal sumber. Kalimat pertanyaan DIAMBIL dari teks soal sumber; bila
bentuk teks sumber berubah proyeksi gagal keras (ValueError).

`data_selisih_gambar_awal` (kelas 1 nomor 19): tiga baris ikon menggantikan deret titik hitam. Tambahan
("Lalu ... ditambah N lagi") sengaja tetap di kalimat, karena itu langkah hitung, bukan isi gambar.
`turus_baca_awal` (kelas 1 nomor 9): garis turus digambar (kelompok lima dengan coretan miring) menggantikan
deretan karakter `|`; nilai sampai 18 garis per baris.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Tuple

import cek_blueprint_p1 as sumber
from visual_contract import DescriptorVisual

TEMPLATE_SELISIH_GAMBAR = "data_selisih_gambar_awal"
_FIELD_SELISIH_GAMBAR = {"data", "nilai", "i", "j", "t"}
# Kategori soal sumber -> nama ikon di allow-list `adegan_awal_data.IKON_DIDUKUNG`.
IKON_KATEGORI = {"apel": "apel", "jeruk": "jeruk", "pisang": "pisang", "bola": "bola", "mobil": "mobil",
                 "boneka": "boneka"}
SATUAN_IKON = 1


def _pertanyaan_selisih_gambar(parameter: Mapping[str, Any], soal) -> str:
    """Dua kalimat penutup soal sumber (tambahan + pertanyaan), setelah deret titik dibuang."""
    judul, kategori, satuan = sumber.DATA_GAMBAR[parameter["data"]]
    baris = " ".join(f"{k.capitalize()}: {'●' * n}" for k, n in zip(kategori, parameter["nilai"]))
    kepala = f"Diagram gambar {judul}. Satu titik hitam mewakili {SATUAN_IKON} {satuan}. {baris} "
    if not soal.teks.startswith(kepala):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    sisa = soal.teks[len(kepala):]
    if "●" in sisa or not sisa.startswith("Lalu ") or not sisa.endswith("?"):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def proyeksi_selisih_gambar(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    if set(parameter) != _FIELD_SELISIH_GAMBAR:
        raise ValueError(f"field parameter {TEMPLATE_SELISIH_GAMBAR} tidak tepat: {sorted(parameter)!r}")
    soal = sumber.data_selisih_gambar_awal(**dict(parameter))
    _judul, kategori, satuan = sumber.DATA_GAMBAR[parameter["data"]]
    data = {
        "adegan": "deret_ikon",
        "baris": [{"nama": k.capitalize(), "ikon": IKON_KATEGORI[k], "jumlah": n}
                  for k, n in zip(kategori, parameter["nilai"])],
        "satuan_ikon": SATUAN_IKON,
        "tanya": {"varian": "selisih", "x": parameter["i"], "y": parameter["j"]},
    }
    teks = (f"Perhatikan gambar. Satu gambar mewakili {SATUAN_IKON} {satuan}.\n"
            f"{_pertanyaan_selisih_gambar(parameter, soal)}")
    return teks, DescriptorVisual("adegan_awal", 1, data)


# ── turus_baca_awal ──────────────────────────────────────────────────────

TEMPLATE_TURUS_BACA = "turus_baca_awal"
_FIELD_TURUS_BACA = {"data", "nilai", "i", "k"}
NARASI_TURUS = ("Perhatikan gambar turus. Satu garis berarti satu, tiap lima garis dikelompokkan "
                "dengan coretan miring.")


def _pertanyaan_turus_baca(parameter: Mapping[str, Any], soal) -> str:
    judul, kategori, _satuan = sumber.DATA_TURUS[parameter["data"]]
    baris = " ".join(f"{nama.capitalize()}: {sumber._turus(n)}" for nama, n in zip(kategori, parameter["nilai"]))
    kepala = f"Turus banyak {judul}. Satu garis (|) berarti satu, dan ||||| berarti lima. {baris} "
    sisa = soal.teks[len(kepala):]
    if not soal.teks.startswith(kepala) or "|" in sisa or any(h.isdigit() for h in sisa) \
            or not sisa.startswith("Berapa banyak ") or not sisa.endswith("?"):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def proyeksi_turus_baca(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    if set(parameter) != _FIELD_TURUS_BACA:
        raise ValueError(f"field parameter {TEMPLATE_TURUS_BACA} tidak tepat: {sorted(parameter)!r}")
    soal = sumber.turus_baca_awal(**dict(parameter))
    kategori = sumber.DATA_TURUS[parameter["data"]][1]
    data = {
        "adegan": "turus",
        "baris": [{"nama": nama.capitalize(), "jumlah": n} for nama, n in zip(kategori, parameter["nilai"])],
        "tanya": {"varian": "baca", "i": parameter["i"]},
    }
    return f"{NARASI_TURUS}\n{_pertanyaan_turus_baca(parameter, soal)}", DescriptorVisual("adegan_awal", 1, data)


PROYEKTOR = {TEMPLATE_SELISIH_GAMBAR: proyeksi_selisih_gambar, TEMPLATE_TURUS_BACA: proyeksi_turus_baca}
