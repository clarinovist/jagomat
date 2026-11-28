"""Kartu "Aspek berpikir" laporan Peta versi 4 (DRAF): empat tingkat dari Menalar ke Mengingat, benar dan total per tingkat.

Angka datang dari `aspek` isi versi 4 yang sudah diperiksa ulang di snapshot. Nama tingkat dibaca dari
`peta_aspek.NAMA_TINGKAT` saat render, tidak disalin. Kalimat "Artinya" deterministik: tingkat dengan rasio tertinggi dan
terendah, dibandingkan persis memakai `Fraction` (tanpa float); seri dipecah menurut tingkat yang lebih rendah. Nadanya
deskriptif, tanpa klaim medis atau diagnosis.
"""
from __future__ import annotations

from fractions import Fraction

import peta_aspek
import peta_v4_meter
from peta_v3_html import e, kartu

ID_KARTU = "ortu-peta-v4-h-aspek"
COPY_JUDUL = "Aspek berpikir"
COPY_SUB = "Tiap soal diukur pada satu tingkat berpikir, dari yang paling dasar ke yang paling tinggi."
COPY_ANGKA_SR = "%d dari %d benar"
COPY_BELUM = "Belum ada soal di tingkat ini."
COPY_ARTINYA = "Artinya:"
COPY_ARTI_UTAMA = "hasil paling kuat ada di tingkat %s, dan paling perlu dilatih di tingkat %s."
COPY_ARTI_SATU = "baru ada soal di tingkat %s, jadi belum cukup untuk membandingkan tingkat lain."
COPY_ARTI_SAMA = "hasil di setiap tingkat sama."
COPY_ARTI_SEMPURNA = "semua soal di setiap tingkat sudah benar."
COPY_ARTI_NOL = "belum ada jawaban benar di tingkat mana pun."
DESKRIPSI_TINGKAT = {
    4: "Memecahkan soal cerita yang perlu beberapa langkah.",
    3: "Memakai cara hitung yang tepat pada soal baru.",
    2: "Menjelaskan arti konsep, misalnya kenapa 1/2 sama dengan 2/4.",
    1: "Mengenali fakta dan istilah, misalnya nama bangun datar.",
}


def _nama(baris: dict) -> str:
    return peta_aspek.NAMA_TINGKAT[baris["tingkat"]]


def _aktif(aspek: list) -> list:
    """Tingkat yang punya minimal satu soal; tingkat tanpa soal tidak ikut dibandingkan."""
    return [baris for baris in aspek if baris["total"] > 0]


def _rasio(baris: dict) -> Fraction:
    return Fraction(baris["benar"], baris["total"])


def _pembanding(aktif: list):
    """(tertinggi, terendah) bila rasio tingkat aktif tidak semuanya sama; None bila sama."""
    if len({_rasio(baris) for baris in aktif}) < 2:
        return None
    tertinggi = max(aktif, key=lambda baris: (_rasio(baris), baris["tingkat"]))
    terendah = min(aktif, key=lambda baris: (_rasio(baris), baris["tingkat"]))
    return tertinggi, terendah


def kalimat_artinya(aspek: list) -> str:
    """Kalimat "Artinya" tanpa label; string kosong bila tidak ada tingkat yang punya soal."""
    aktif = _aktif(aspek)
    if not aktif:
        return ""
    if len(aktif) == 1:
        return COPY_ARTI_SATU % _nama(aktif[0])
    pembanding = _pembanding(aktif)
    if pembanding is not None:
        tertinggi, terendah = pembanding
        return COPY_ARTI_UTAMA % (_nama(tertinggi), _nama(terendah))
    rasio = _rasio(aktif[0])
    if rasio == 1:
        return COPY_ARTI_SEMPURNA
    if rasio == 0:
        return COPY_ARTI_NOL
    return COPY_ARTI_SAMA


def _angka(baris: dict) -> str:
    if baris["total"] == 0:
        return f'<span class="ortu-peta-v4-belum-st">{e(COPY_BELUM)}</span>'
    teks = f'{baris["benar"]}/{baris["total"]}'
    sr = COPY_ANGKA_SR % (baris["benar"], baris["total"])
    return (f'<span class="ortu-peta-v4-angka-st" aria-hidden="true">{teks}</span>'
            f'<span class="ortu-peta-v3-sr-st">{e(sr)}</span>')


def _meter(baris: dict) -> str:
    if baris["total"] == 0:
        return ""
    kelas = peta_v4_meter.kelas_meter(baris["benar"], baris["total"])
    return (f'<meter class="ortu-peta-v3-meter-st {peta_v4_meter.KELAS_METER_V4} {kelas}" min="0" '
            f'max="{baris["total"]}" value="{baris["benar"]}" aria-hidden="true"></meter>')


def _baris(baris: dict) -> str:
    tingkat = baris["tingkat"]
    return ('<li class="ortu-peta-v4-tingkat-st">'
            f'<span class="ortu-peta-v4-lv-st"><span aria-hidden="true">{tingkat}</span>'
            f'<span class="ortu-peta-v3-sr-st">Tingkat {tingkat}</span></span>'
            '<span class="ortu-peta-v4-atas-st">'
            f'<b class="ortu-peta-v4-nama-st">{e(_nama(baris))}</b>{_meter(baris)}{_angka(baris)}</span>'
            f'<small class="ortu-peta-v4-deskripsi-st">{e(DESKRIPSI_TINGKAT[tingkat])}</small></li>')


def bagian_aspek(isi: dict) -> str:
    """Kartu aspek dengan empat baris dari tingkat 4 ke 1; string kosong bila semua tingkat tidak punya soal."""
    aspek = isi["aspek"]
    if not _aktif(aspek):
        return ""
    baris = "".join(_baris(b) for b in sorted(aspek, key=lambda b: b["tingkat"], reverse=True))
    isi_kartu = (f'<p class="ortu-peta-v3-sub-st">{e(COPY_SUB)}</p>'
                 f'<ul class="ortu-peta-v4-tangga-st">{baris}</ul>'
                 f'<p class="ortu-peta-v3-sorot-st"><b>{e(COPY_ARTINYA)}</b> {e(kalimat_artinya(aspek))}</p>')
    return kartu(ID_KARTU, COPY_JUDUL, isi_kartu)
