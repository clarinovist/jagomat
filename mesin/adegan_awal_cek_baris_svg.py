"""SVG tiga sub-adegan berbaris untuk soal cek kelas 1-2: `banding_satuan`, `deret_benda`, `pita_potong`.

KONTRAK BACA (dipakai solver di tes):
  - banding_satuan: tiap benda = satu `<g class="baris-banding">` berisi satu `<text>` (nama) dan TEPAT
    `jumlah` elemen `class="satuan-banding"` (lingkaran kelereng atau kotak klip yang bersambung);
  - deret_benda: tiap benda = satu `<g class="benda-deret">` berisi satu `<image>` dan satu `<text>`
    (nama), urut dokumen = urut kiri ke kanan;
  - pita_potong: tiap pita = satu `<g class="baris-pita">` berisi satu `<text>` (warna) lalu, per potong,
    satu `<rect class="potong-pita">` selebar panjangnya dan satu `<text class="angka-pita">` (cm).
Informasi selalu dibawa teks atau banyak elemen, bukan warna saja. Data sudah divalidasi.
"""
from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Any

import design_tokens as T
from adegan_awal_dasar_svg import bungkus_svg, daftar_nama, garis_pemisah, jalur_ikon

ISI_WARNA = {"merah": T.ADEGAN_ISI_MERAH, "biru": T.ADEGAN_ISI_BIRU, "hijau": T.ADEGAN_ISI_HIJAU,
             "kuning": T.ADEGAN_ISI_KUNING, "ungu": T.ADEGAN_ISI_UNGU, "putih": T.ADEGAN_ISI_PUTIH}
_RUANG_ISI = T.ADEGAN_LEBAR - T.ADEGAN_MARGIN - T.ADEGAN_CEK_ISI_X
_LANGKAH_SATUAN = 16  # jarak pusat antar satuan; 15 satuan tepat muat di ruang isi
_JARI_KELERENG = 6.5
_TINGGI_KLIP = 12
_TIMBANGAN_X = 84  # gambar timbangan kecil di antara nama dan kelereng


def _teks(isi: str, x: float, y: float, kelas: str = "", jangkar: str = "", font: int = T.ADEGAN_FONT) -> str:
    atribut = (f' class="{kelas}"' if kelas else "") + (f' text-anchor="{jangkar}"' if jangkar else "")
    return (f'<text{atribut} x="{x:g}" y="{y:g}" font-size="{font}" '
            f'fill="{T.TEKS_UTAMA}">{html.escape(isi)}</text>')


def _kotak(kelas: str, x: float, y: float, lebar: float, tinggi: float, isi: str) -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return (f'<rect{atribut} x="{x:g}" y="{y:g}" width="{lebar:g}" height="{tinggi:g}" fill="{isi}" '
            f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_CEK_TEBAL}"/>')


# ── banding_satuan ───────────────────────────────────────────────────────

def _timbangan(tengah: float) -> str:
    x, y = _TIMBANGAN_X, tengah + 6
    return (f'<path d="M{x:g} {y:g} h18 m-9 0 v-12 m-12 0 h24" fill="none" stroke="{T.TEKS_UTAMA}" '
            f'stroke-width="{T.ADEGAN_CEK_TEBAL}"/>')


def _satuan(satuan: str, urut: int, tengah: float) -> str:
    x = T.ADEGAN_CEK_ISI_X + urut * _LANGKAH_SATUAN
    if satuan == "kelereng":
        return (f'<circle class="satuan-banding" cx="{x + _LANGKAH_SATUAN / 2:g}" cy="{tengah:g}" '
                f'r="{_JARI_KELERENG}" fill="{T.ADEGAN_ISI_BIRU}" stroke="{T.TEKS_UTAMA}" '
                f'stroke-width="{T.ADEGAN_CEK_TEBAL}"/>')
    return _kotak("satuan-banding", x, tengah - _TINGGI_KLIP / 2, _LANGKAH_SATUAN, _TINGGI_KLIP,
                  T.ADEGAN_PITA_ISI_NETRAL)


def render_banding_satuan(data: Mapping[str, Any], namespace: str) -> str:
    satuan, bagian = data["satuan"], []
    for indeks, isi in enumerate(data["baris"]):
        atas = T.ADEGAN_MARGIN + indeks * T.ADEGAN_CEK_BARIS
        tengah = atas + T.ADEGAN_CEK_BARIS / 2
        unit = "".join(_satuan(satuan, urut, tengah) for urut in range(isi["jumlah"]))
        hias = _timbangan(tengah) if satuan == "kelereng" else ""
        nama = _teks(isi["nama"], T.ADEGAN_MARGIN, tengah + T.ADEGAN_FONT / 3,
                     font=T.ADEGAN_CEK_FONT_KECIL if len(isi["nama"]) > 9 else T.ADEGAN_FONT)
        bagian.append(f'<g class="baris-banding">{nama}{unit}</g>{hias}'
                      + garis_pemisah(atas + T.ADEGAN_CEK_BARIS))
    tinggi = 2 * T.ADEGAN_MARGIN + len(data["baris"]) * T.ADEGAN_CEK_BARIS
    cara = "kelereng yang seimbang dengannya" if satuan == "kelereng" else "klip sepanjang benda itu"
    uraian = (f"Tiap baris memuat nama benda dan {cara}: "
              f"{daftar_nama([isi['nama'] for isi in data['baris']])}. Hitung satuan pada tiap baris.")
    return bungkus_svg(namespace, tinggi, "Gambar perbandingan benda", uraian, "".join(bagian))


def ringkasan_banding_satuan(data: Mapping[str, Any]) -> str:
    daftar = ", ".join(f"{isi['nama']} {isi['jumlah']} {data['satuan']}" for isi in data["baris"])
    return f"Fakta visual: {daftar}."


# ── deret_benda ──────────────────────────────────────────────────────────

_ARAH_Y = 20
_IKON_Y = 32
_MEJA_TINGGI = 8


def render_deret_benda(data: Mapping[str, Any], namespace: str) -> str:
    benda = data["benda"]
    kiri, kanan = T.ADEGAN_MARGIN, T.ADEGAN_LEBAR - T.ADEGAN_MARGIN
    sel = (kanan - kiri) / len(benda)
    sisi = T.ADEGAN_BENDA_IKON
    meja_y = _IKON_Y + sisi
    arah = (_teks("kiri", kiri, _ARAH_Y, font=T.ADEGAN_CEK_FONT_KECIL)
            + _teks("kanan", kanan, _ARAH_Y, jangkar="end", font=T.ADEGAN_CEK_FONT_KECIL)
            + f'<path d="M{kiri + 34:g} {_ARAH_Y - 4:g} H{kanan - 46:g} m-8 -5 l8 5 l-8 5" fill="none" '
              f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_GARIS}"/>')
    bagian = []
    for indeks, isi in enumerate(benda):
        pusat = kiri + indeks * sel + sel / 2
        bagian.append(
            f'<g class="benda-deret"><image href="{jalur_ikon(isi["ikon"])}" x="{pusat - sisi / 2:g}" '
            f'y="{_IKON_Y}" width="{sisi}" height="{sisi}"/>'
            + _teks(isi["nama"], pusat, meja_y + _MEJA_TINGGI + T.ADEGAN_FONT + 4, jangkar="middle") + "</g>")
    meja = _kotak("", kiri, meja_y, kanan - kiri, _MEJA_TINGGI, T.ADEGAN_MEJA_ISI)
    tinggi = meja_y + _MEJA_TINGGI + T.ADEGAN_FONT + 4 + 2 * T.ADEGAN_MARGIN
    uraian = f"Benda berjajar di atas meja dari kiri ke kanan: {daftar_nama([isi['nama'] for isi in benda])}."
    return bungkus_svg(namespace, tinggi, "Gambar benda berjajar", uraian, arah + meja + "".join(bagian))


def ringkasan_deret_benda(data: Mapping[str, Any]) -> str:
    return "Fakta visual: benda berjajar dari kiri ke kanan: " + ", ".join(i["nama"] for i in data["benda"]) + "."


# ── pita_potong ──────────────────────────────────────────────────────────

_PITA_X = 70
_PITA_TINGGI = 22


def render_pita_potong(data: Mapping[str, Any], namespace: str) -> str:
    bagian = []
    for indeks, isi in enumerate(data["pita"]):
        atas = T.ADEGAN_MARGIN + indeks * T.ADEGAN_CEK_BARIS
        tengah = atas + T.ADEGAN_CEK_BARIS / 2
        potongan, x = [], _PITA_X
        for cm in isi["potong"]:
            lebar = cm * T.ADEGAN_PITA_CM
            potongan.append(_kotak("potong-pita", x, tengah - _PITA_TINGGI / 2, lebar, _PITA_TINGGI,
                                   ISI_WARNA[isi["warna"]])
                            + _teks(str(cm), x + lebar / 2, tengah + T.ADEGAN_CEK_FONT_KECIL / 3, "angka-pita",
                                    "middle", T.ADEGAN_CEK_FONT_KECIL))
            x += lebar
        nama = _teks(isi["warna"].capitalize(), T.ADEGAN_MARGIN, tengah + T.ADEGAN_FONT / 3)
        bagian.append(f'<g class="baris-pita">{nama}{"".join(potongan)}</g>')
    tinggi = 2 * T.ADEGAN_MARGIN + len(data["pita"]) * T.ADEGAN_CEK_BARIS
    uraian = (f"Pita {daftar_nama([isi['warna'] for isi in data['pita']])} dipotong-potong. Angka pada tiap "
              "potongan adalah panjangnya dalam cm.")
    return bungkus_svg(namespace, tinggi, "Gambar potongan pita", uraian, "".join(bagian))


def ringkasan_pita_potong(data: Mapping[str, Any]) -> str:
    daftar = "; ".join(f"pita {isi['warna']} dipotong {', '.join(str(cm) for cm in isi['potong'])} cm"
                       for isi in data["pita"])
    return f"Fakta visual: {daftar}."
