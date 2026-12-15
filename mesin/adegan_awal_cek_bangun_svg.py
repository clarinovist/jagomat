"""SVG tiga sub-adegan soal cek kelas 1-2: `pola`, `penggaris`, `susun_bangun`.

KONTRAK BACA (dipakai solver di tes):
  - pola: tiap suku yang tampak = satu `<g class="suku-pola">`, urut dokumen = urut baca (kiri ke kanan,
    lalu baris berikutnya); kotak tanya = satu `<g class="tanya-pola">` setelah suku terakhir. Suku bangun
    berisi TEPAT SATU elemen bentuk (`polygon` atau `circle`; jenisnya hanya dari geometri), suku ikon
    berisi `<image>` + `<text>` nama, suku warna berisi `<circle>` + `<text>` nama warna;
  - penggaris: benda = satu `<rect class="benda-ukur">`; tiap angka = `<text class="angka-cm">` yang x-nya
    sama dengan garis cm-nya. Ujung benda selalu tepat di sebuah garis cm;
  - susun_bangun: tiap keping = satu `<polygon class="keping-susun">`; keping menutup bangun besar tanpa
    celah dan tanpa tumpang tindih.
Data sudah divalidasi oleh `adegan_awal_svg.render_adegan_awal`.
"""
from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Any

import design_tokens as T
from adegan_awal_bangun_svg import gambar_bangun
from adegan_awal_cek_baris_svg import ISI_WARNA, _teks
from adegan_awal_cek_data import kolom_pola
from adegan_awal_dasar_svg import bungkus_svg, jalur_ikon

# ── pola ─────────────────────────────────────────────────────────────────

# Rupa tetap tiap bangun pada pola: bentuk (bukan warna) yang membedakan.
_RUPA_BANGUN = {
    "segitiga": {"ragam": "samasisi", "putar": 0, "warna": "kuning"},
    "persegi": {"ragam": "biasa", "putar": 0, "warna": "biru"},
    "persegi panjang": {"ragam": "mendatar", "putar": 0, "warna": "kuning"},
    "lingkaran": {"ragam": "biasa", "putar": 0, "warna": "hijau"},
}
_TINGGI_SUKU = {"bangun": 56, "ikon": 66, "warna": 66}


def _isi_suku(jenis: str, suku: str, cx: float, atas: float) -> str:
    sisi = T.ADEGAN_POLA_ISI
    cy = atas + 6 + sisi / 2
    if jenis == "bangun":
        return gambar_bangun({"nama": suku, "ukuran": "besar", **_RUPA_BANGUN[suku]}, cx, cy, sisi + 8)
    label = _teks(suku, cx, atas + 6 + sisi + T.ADEGAN_CEK_FONT_KECIL + 2, jangkar="middle",
                  font=T.ADEGAN_CEK_FONT_KECIL)
    if jenis == "ikon":
        return (f'<image href="{jalur_ikon(suku)}" x="{cx - sisi / 2:g}" y="{atas + 6:g}" width="{sisi}" '
                f'height="{sisi}"/>' + label)
    return (f'<circle cx="{cx:g}" cy="{cy:g}" r="{sisi / 2 - 3:g}" fill="{ISI_WARNA[suku]}" '
            f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_CEK_TEBAL}"/>' + label)


def _kotak_tanya(cx: float, atas: float) -> str:
    sisi = T.ADEGAN_POLA_ISI
    x, y = cx - sisi / 2, atas + 6
    return (f'<g class="tanya-pola"><path d="M{x:g} {y:g} h{sisi} v{sisi} h-{sisi} z" fill="none" '
            f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_CEK_TEBAL}" stroke-dasharray="5 4"/>'
            + _teks("?", cx, y + sisi / 2 + 8, jangkar="middle", font=22) + "</g>")


def render_pola(data: Mapping[str, Any], namespace: str) -> str:
    jenis, suku = data["jenis"], data["suku"]
    kolom, tinggi_suku = kolom_pola(len(suku)), _TINGGI_SUKU[jenis]
    sel = (T.ADEGAN_LEBAR - 2 * T.ADEGAN_MARGIN) / max(kolom, 5)
    bagian = []
    for indeks in range(len(suku) + 1):
        baris, urut = divmod(indeks, kolom)
        cx = T.ADEGAN_MARGIN + urut * sel + sel / 2
        atas = T.ADEGAN_MARGIN + baris * tinggi_suku
        if indeks == len(suku):
            bagian.append(_kotak_tanya(cx, atas))
        else:
            bagian.append(f'<g class="suku-pola">{_isi_suku(jenis, suku[indeks], cx, atas)}</g>')
    larik = -(-(len(suku) + 1) // kolom)
    uraian = ("Barisan gambar yang berulang, dibaca dari kiri ke kanan lalu baris berikutnya. "
              "Kotak bertanda tanya adalah gambar berikutnya yang dicari.")
    return bungkus_svg(namespace, 2 * T.ADEGAN_MARGIN + larik * tinggi_suku, "Gambar pola berulang", uraian,
                       "".join(bagian))


def ringkasan_pola(data: Mapping[str, Any]) -> str:
    return f"Fakta visual: pola {data['jenis']} berurutan: {', '.join(data['suku'])}, lalu satu kotak kosong."


# ── penggaris ────────────────────────────────────────────────────────────

_GARIS_NOL = 18  # x garis cm 0
_GARIS_AKHIR = T.ADEGAN_LEBAR - 18
_CM_MIN_TAMPIL = 15
_BENDA_Y, _BENDA_TINGGI = 10, 14
_BADAN_Y = 36
_TANDA_PENDEK, _TANDA_PANJANG = 8, 13
_JARAK_RAPAT = 16  # di bawah jarak ini angka dipasang selang-seling pada dua baris


def cm_tampil(akhir: int) -> int:
    """Angka terbesar pada penggaris: paling sedikit 15 cm dan selalu melewati ujung benda."""
    return max(_CM_MIN_TAMPIL, min(akhir + 2, 30))


def render_penggaris(data: Mapping[str, Any], namespace: str) -> str:
    awal, akhir = data["awal"], data["akhir"]
    maks = cm_tampil(akhir)
    langkah = (_GARIS_AKHIR - _GARIS_NOL) / maks
    rapat = langkah < _JARAK_RAPAT
    font = T.ADEGAN_PENGGARIS_FONT

    def x_cm(cm: int) -> float:
        return round(_GARIS_NOL + cm * langkah, 2)

    tinggi_badan = _TANDA_PANJANG + (2 if rapat else 1) * (font + 3) + 6
    badan = (f'<rect x="{T.ADEGAN_MARGIN}" y="{_BADAN_Y}" width="{T.ADEGAN_LEBAR - 2 * T.ADEGAN_MARGIN}" '
             f'height="{tinggi_badan}" fill="{T.ADEGAN_ISI_KUNING}" stroke="{T.TEKS_UTAMA}" '
             f'stroke-width="{T.ADEGAN_CEK_TEBAL}"/>')
    tanda = []
    for cm in range(maks + 1):
        x = x_cm(cm)
        panjang = _TANDA_PANJANG if cm % 5 == 0 else _TANDA_PENDEK
        baris = cm % 2 if rapat else 0
        tanda.append(
            f'<line x1="{x:g}" y1="{_BADAN_Y}" x2="{x:g}" y2="{_BADAN_Y + panjang}" stroke="{T.TEKS_UTAMA}" '
            f'stroke-width="{T.ADEGAN_GARIS}"/>'
            + _teks(str(cm), x, _BADAN_Y + _TANDA_PANJANG + (baris + 1) * (font + 3), "angka-cm", "middle", font))
    benda = (f'<rect class="benda-ukur" x="{x_cm(awal):g}" y="{_BENDA_Y}" '
             f'width="{round(x_cm(akhir) - x_cm(awal), 2):g}" height="{_BENDA_TINGGI}" '
             f'fill="{T.ADEGAN_ISI_MERAH}" stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_CEK_TEBAL}"/>')
    pandu = "".join(
        f'<line x1="{x_cm(cm):g}" y1="{_BENDA_Y + _BENDA_TINGGI}" x2="{x_cm(cm):g}" y2="{_BADAN_Y}" '
        f'stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_GARIS}" stroke-dasharray="3 3"/>'
        for cm in (awal, akhir))
    uraian = ("Sebuah benda diletakkan di atas penggaris sentimeter. Baca angka pada ujung kiri dan ujung "
              "kanan benda.")
    return bungkus_svg(namespace, _BADAN_Y + tinggi_badan + T.ADEGAN_MARGIN, "Gambar benda di atas penggaris",
                       uraian, badan + "".join(tanda) + pandu + benda)


def ringkasan_penggaris(data: Mapping[str, Any]) -> str:
    return (f"Fakta visual: ujung kiri benda di angka {data['awal']} dan ujung kanannya di angka "
            f"{data['akhir']} pada penggaris cm.")


# ── susun_bangun ─────────────────────────────────────────────────────────

_SUSUN_TINGGI = 124
_PERSEGI = (130, 12, 230, 112)  # kiri, atas, kanan, bawah
_PANJANG = (100, 22, 260, 102)
_ISI_KEPING = (T.ADEGAN_ISI_KUNING, T.ADEGAN_ISI_BIRU, T.ADEGAN_ISI_HIJAU, T.ADEGAN_ISI_MERAH)


def _keping(susunan: str) -> tuple:
    """Titik sudut tiap keping; bersama-sama menutup bangun besar tepat satu kali."""
    if susunan.startswith("persegi_panjang"):
        x0, y0, x1, y1 = _PANJANG
    else:
        x0, y0, x1, y1 = _PERSEGI
    xt, yt = (x0 + x1) / 2, (y0 + y1) / 2
    if susunan == "persegi_empat_segitiga":
        sudut = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        return tuple((sudut[i], sudut[(i + 1) % 4], (xt, yt)) for i in range(4))
    if susunan == "persegi_panjang_dua_persegi":
        return (((x0, y0), (xt, y0), (xt, y1), (x0, y1)), ((xt, y0), (x1, y0), (x1, y1), (xt, y1)))
    return (((x0, y0), (x1, y0), (x0, y1)), ((x1, y0), (x1, y1), (x0, y1)))


def render_susun_bangun(data: Mapping[str, Any], namespace: str) -> str:
    bagian = "".join(
        f'<polygon class="keping-susun" points="{" ".join(f"{x:g},{y:g}" for x, y in titik)}" '
        f'fill="{_ISI_KEPING[indeks]}" stroke="{T.TEKS_UTAMA}" stroke-width="{T.ADEGAN_BANGUN_TEBAL}"/>'
        for indeks, titik in enumerate(_keping(data["susunan"])))
    uraian = "Satu bangun besar yang disusun dari beberapa keping bangun. Hitung kepingnya."
    return bungkus_svg(namespace, _SUSUN_TINGGI, "Gambar susunan bangun", uraian, bagian)


def ringkasan_susun_bangun(data: Mapping[str, Any]) -> str:
    return f"Fakta visual: satu bangun besar tersusun dari {len(_keping(data['susunan']))} keping."
