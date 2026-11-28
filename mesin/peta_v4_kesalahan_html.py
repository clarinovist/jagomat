"""Kartu "Jenis kesalahan" laporan Peta versi 4 (DRAF): empat jenis awam dengan jumlah dan nomor soal dari `kesalahan`.

Label dibaca dari `peta_jenis_kesalahan.LABEL_JENIS_KESALAHAN` saat render. Keterangan per jenis tanpa kode diagnosis.
Segmen tumpuk digambar sebagai SVG dengan atribut lebar (tanpa `style=`); warnanya lewat kelas di
`peta_style_laporan_v4`. Bila tidak ada jawaban salah, kartu hanya memuat satu kalimat positif.
"""
from __future__ import annotations

import peta_jenis_kesalahan as pjk
from peta_v3_html import e, kartu

ID_KARTU = "ortu-peta-v4-h-salah"
COPY_JUDUL = "Jenis kesalahan"
COPY_SUB = "%d jawaban salah, dikelompokkan menurut penyebabnya."
COPY_SEMUA_BENAR = "Semua jawaban yang diisi sudah benar."
COPY_NOL = "Tidak ada soal dengan jenis ini."
COPY_SOAL = "Soal %s."
COPY_CEPAT = "Di bawah %d detik, kemungkinan menebak."
KETERANGAN = {
    "konsep": "Konsep dasarnya belum kokoh, perlu diulang dengan contoh nyata.",
    "langkah": "Caranya sudah benar di awal, lalu salah urutan.",
    "teliti": "Konsepnya benar, salah hitung atau salin angka.",
}
TINGGI_TUMPUK = 10


def _keterangan(jenis: str) -> str:
    if jenis == "cepat":
        return COPY_CEPAT % pjk.AMBANG_CEPAT_DETIK
    return KETERANGAN[jenis]


def _label_ringkas(kesalahan: list) -> str:
    """Teks alternatif tumpuk: "Belum paham konsep 3, Dijawab terlalu cepat 2." (hanya jenis yang berjumlah di atas nol)."""
    bagian = [f'{pjk.LABEL_JENIS_KESALAHAN[baris["jenis"]]} {baris["jumlah"]}'
              for baris in kesalahan if baris["jumlah"] > 0]
    return ", ".join(bagian) + "."


def _tumpuk(kesalahan: list, total: int) -> str:
    segmen = []
    awal = 0
    for baris in kesalahan:
        if baris["jumlah"] == 0:
            continue
        segmen.append(f'<rect class="ortu-peta-v4-warna-{baris["jenis"]}-st" x="{awal}" y="0" '
                      f'width="{baris["jumlah"]}" height="{TINGGI_TUMPUK}"></rect>')
        awal += baris["jumlah"]
    isi_segmen = "".join(segmen)
    alternatif = e(_label_ringkas(kesalahan))
    return (f'<svg class="ortu-peta-v4-tumpuk-st" viewBox="0 0 {total} {TINGGI_TUMPUK}" preserveAspectRatio="none" '
            f'role="img" aria-label="{alternatif}" focusable="false">{isi_segmen}</svg>')


def _baris(baris: dict) -> str:
    jenis, jumlah = baris["jenis"], baris["jumlah"]
    kelas = "ortu-peta-v4-salah-item-st" + (" ortu-peta-v4-nol-st" if jumlah == 0 else "")
    if jumlah == 0:
        keterangan, soal = COPY_NOL, ""
    else:
        keterangan = _keterangan(jenis)
        soal = COPY_SOAL % ", ".join(str(nomor) for nomor in baris["nomor"])
    soal_html = f'<span class="ortu-peta-v4-soal-st">{e(soal)}</span>' if soal else ""
    return (f'<li class="{kelas}">'
            f'<span class="ortu-peta-v4-titik-st ortu-peta-v4-warna-{jenis}-st" aria-hidden="true"></span>'
            f'<span class="ortu-peta-v4-teks-st"><b>{e(pjk.LABEL_JENIS_KESALAHAN[jenis])}</b>'
            f'<span class="ortu-peta-v4-ket-st">{e(keterangan)}</span>{soal_html}</span>'
            f'<span class="ortu-peta-v4-jml-st">{jumlah}</span></li>')


def bagian_kesalahan(isi: dict) -> str:
    """Kartu jenis kesalahan: subjudul dengan jumlah salah, tumpuk, dan empat baris; atau kalimat positif bila nol."""
    kesalahan = isi["kesalahan"]
    total = sum(baris["jumlah"] for baris in kesalahan)
    if total == 0:
        isi_kartu = f'<p class="ortu-peta-v4-positif-st">{e(COPY_SEMUA_BENAR)}</p>'
    else:
        daftar = "".join(_baris(baris) for baris in kesalahan)
        isi_kartu = (f'<p class="ortu-peta-v3-sub-st">{e(COPY_SUB % total)}</p>'
                     f'{_tumpuk(kesalahan, total)}'
                     f'<ul class="ortu-peta-v4-salah-st">{daftar}</ul>')
    return kartu(ID_KARTU, COPY_JUDUL, isi_kartu)
