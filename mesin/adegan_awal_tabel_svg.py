"""SVG sub-adegan `tabel`: tabel dua kolom (nama kategori, bilangan).

KONTRAK BACA: tiap baris data = SATU `<g class="baris-tabel">` berisi tepat dua `<text>`: nama lalu bilangan
(`class="nilai-tabel"`). Kepala tabel memakai `<g class="kepala-tabel">` dan garis memakai kelas
`garis-tabel`, di luar grup baris. Informasi dibawa teks, bukan warna. Data sudah divalidasi oleh
`adegan_awal_svg.render_adegan_awal`.
"""
from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Any

import design_tokens as T
from adegan_awal_dasar_svg import bungkus_svg, daftar_nama

_JUDUL = "Tabel data"
_JARAK_TEKS = 10  # teks dari tepi kiri selnya


def _garis(x1: float, y1: float, x2: float, y2: float) -> str:
    return (f'<line class="garis-tabel" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
            f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_TABEL_TEBAL}"/>')


def _teks(isi: str, x: float, atas: float, kelas: str = "") -> str:
    atribut_kelas = f' class="{kelas}"' if kelas else ""
    dasar = atas + (T.ADEGAN_TABEL_BARIS + T.ADEGAN_FONT) / 2 - 2
    return (f'<text{atribut_kelas} x="{x:g}" y="{dasar:g}" font-size="{T.ADEGAN_FONT}" '
            f'fill="{T.TEKS_UTAMA}">{html.escape(isi)}</text>')


def _baris(kiri_nama: float, kiri_nilai: float, atas: float, nama: str, nilai: str, grup: str) -> str:
    kelas_nilai = "nilai-tabel" if grup == "baris-tabel" else ""
    return f'<g class="{grup}">' + _teks(nama, kiri_nama, atas) + _teks(nilai, kiri_nilai, atas, kelas_nilai) + "</g>"


def render_tabel(data: Mapping[str, Any], namespace: str) -> str:
    kiri, kanan = T.ADEGAN_TABEL_KIRI, T.ADEGAN_TABEL_KIRI + T.ADEGAN_TABEL_LEBAR
    tengah = kiri + T.ADEGAN_TABEL_KOLOM_NILAI
    atas = T.ADEGAN_MARGIN
    banyak = len(data["baris"]) + 1
    bawah = atas + banyak * T.ADEGAN_TABEL_BARIS
    bagian = [_baris(kiri + _JARAK_TEKS, tengah + _JARAK_TEKS, atas, data["kepala"][0], data["kepala"][1],
                     "kepala-tabel")]
    for indeks, isi in enumerate(data["baris"], start=1):
        bagian.append(_baris(kiri + _JARAK_TEKS, tengah + _JARAK_TEKS, atas + indeks * T.ADEGAN_TABEL_BARIS,
                             isi["nama"], str(isi["nilai"]), "baris-tabel"))
    garis = [_garis(kiri, atas + i * T.ADEGAN_TABEL_BARIS, kanan, atas + i * T.ADEGAN_TABEL_BARIS)
             for i in range(banyak + 1)]
    garis += [_garis(x, atas, x, bawah) for x in (kiri, tengah, kanan)]
    uraian = (f"Tabel dua kolom, {data['kepala'][0]} dan {data['kepala'][1]}, dengan baris "
              f"{daftar_nama([isi['nama'] for isi in data['baris']])}. Baca bilangan pada baris yang ditanyakan.")
    return bungkus_svg(namespace, bawah + T.ADEGAN_MARGIN, _JUDUL, uraian, "".join(garis) + "".join(bagian))


def ringkasan_tabel(data: Mapping[str, Any]) -> str:
    daftar = ", ".join(f"{isi['nama']} {isi['nilai']}" for isi in data["baris"])
    return f"Fakta visual: tabel {data['kepala'][0]} dan {data['kepala'][1]}: {daftar}."
