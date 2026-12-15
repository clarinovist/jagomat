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
import cek_blueprint_p2 as sumber_p2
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


# ── tabel: data_terbanyak_awal, data_selisih_awal, data_cerita_dua_langkah_awal ──

TEMPLATE_TERBANYAK = "data_terbanyak_awal"
TEMPLATE_SELISIH_TABEL = "data_selisih_awal"
TEMPLATE_DUA_LANGKAH = "data_cerita_dua_langkah_awal"
KEPALA_NILAI = "Banyak"


def _tabel(kepala: str, kategori, nilai) -> DescriptorVisual:
    data = {"adegan": "tabel", "kepala": [kepala, KEPALA_NILAI],
            "baris": [{"nama": nama.capitalize(), "nilai": n} for nama, n in zip(kategori, nilai)]}
    return DescriptorVisual("adegan_awal", 1, data)


def _sisa_setelah(teks: str, kepala: str) -> str:
    """Kalimat soal sumber setelah bagian data; tidak boleh lagi memuat angka."""
    sisa = teks[len(kepala):]
    if not teks.startswith(kepala) or not sisa.endswith("?") or any(h.isdigit() for h in sisa):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def _periksa_field(parameter: Mapping[str, Any], field: set, nama: str) -> None:
    if set(parameter) != field:
        raise ValueError(f"field parameter {nama} tidak tepat: {sorted(parameter)!r}")


def proyeksi_terbanyak(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"data", "nilai", "besar"}, TEMPLATE_TERBANYAK)
    soal = sumber.data_terbanyak_awal(**dict(parameter))
    judul, kategori, _satuan = sumber.DATA_PILIH[parameter["data"]]
    isi = ", ".join(f"{k} {n}" for k, n in zip(kategori, parameter["nilai"]))
    sisa = _sisa_setelah(soal.teks, f"Tabel {judul}: {isi}. ")
    return f"Perhatikan tabel {judul}.\n{sisa}", _tabel("Pilihan", kategori, parameter["nilai"])


def _proyeksi_tabel_p2(template_id: str) -> Any:
    def proyeksi(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
        _periksa_field(parameter, {"data", "nilai", "i", "j", "k"}, template_id)
        soal = getattr(sumber_p2, template_id)(**dict(parameter))
        judul, kategori, _satuan = sumber_p2.DATA_TABEL[parameter["data"]]
        kepala = f"Tabel banyak {judul}: {sumber_p2._baris_tabel(kategori, parameter['nilai'])}. "
        sisa = _sisa_setelah(soal.teks, kepala)
        return f"Perhatikan tabel banyak {judul}.\n{sisa}", _tabel("Jenis", kategori, parameter["nilai"])
    return proyeksi


PROYEKTOR = {
    TEMPLATE_SELISIH_GAMBAR: proyeksi_selisih_gambar,
    TEMPLATE_TURUS_BACA: proyeksi_turus_baca,
    TEMPLATE_TERBANYAK: proyeksi_terbanyak,
    TEMPLATE_SELISIH_TABEL: _proyeksi_tabel_p2(TEMPLATE_SELISIH_TABEL),
    TEMPLATE_DUA_LANGKAH: _proyeksi_tabel_p2(TEMPLATE_DUA_LANGKAH),
}
