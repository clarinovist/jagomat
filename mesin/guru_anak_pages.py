"""Renderer Panel Guru v2 untuk profil anak yang terdaftar langsung di akun guru (P3 tahap 3b, K2).

Profil berbasis anak tidak punya order, jadi tidak ada Beri tugas, kunci tingkat, serah terima, atau kehadiran.
Isi tab "Latihan & Diagnosis" (tahap 3c) dirender `guru_diagnosis_pages`; di sini hanya pembungkus tipis.
"""
from __future__ import annotations

from typing import Mapping, Sequence

import guru_diagnosis_pages as diag_pages
import guru_v2_shell as S

P = S.P
_e = S._e
RUTE_MURID = "/guru/murid"
LABEL_DIAGNOSIS = "Latihan & Diagnosis"
TAB_DIAGNOSIS = "diagnosis"
_SUB_PROFIL = "Guru matematika SD · 3–6"


def url_anak(siswa_id) -> str:
    return "/guru/anak/%d" % int(siswa_id)


def tombol_buat_sesi(profil: str) -> str:
    """Tombol kepala profil: tab Latihan & Diagnosis dengan panel Buat sesi terbuka."""
    return S.tombol("Buat sesi", "%s?tab=%s&buat=1#buat-sesi" % (profil, TAB_DIAGNOSIS), gaya="garis")


def _baris_anak(anak: Mapping) -> str:
    tautan = _e(url_anak(anak["siswa_id"]))
    return (
        '<tr><td><div class="%snm"><span class="%sav">%s</span><a class="%slnk-nama" href="%s">%s</a></div></td>'
        '<td><span class="%skode">%s</span></td><td>%s</td>'
        '<td><a class="%st %st-garis" href="%s">Buka</a></td></tr>'
        % (P, P, _e(S.inisial(anak["nama"])), P, tautan, _e(anak["nama"]),
           P, _e(anak["kode"]), _e(anak["kelas"]), P, P, tautan)
    )


ID_ANAK_AKUN = "anak-akun"
TAUTAN_ANAK_AKUN = "/guru/murid#" + ID_ANAK_AKUN


def bagian_anak_akun(anak: Sequence[Mapping], total: int, *, kosong: bool = False) -> str:
    """Kartu "Anak di akunmu" (K2) di bawah tabel Murid Private; kosong bila tidak ada anak di luar tabel itu.

    `kosong=True` (chip "Anak saya", P6e): tanpa anak tetap tampil kartu dengan pesan kosong."""
    if not anak:
        if kosong:
            return S.kartu('<h2 id="%s">Anak di akunmu</h2><p class="%ssub">Belum ada anak yang terdaftar langsung '
                           'di akunmu. Tambahkan dari <a href="/akun">Akun</a>.</p>' % (ID_ANAK_AKUN, P))
        return ""
    catatan = "" if total <= len(anak) else '<p class="%ssub">Menampilkan %d dari %d anak.</p>' % (
        P, len(anak), total)
    return S.kartu(
        '<h2 id="%s">Anak di akunmu %s</h2><p class="%ssub">Anak yang terdaftar langsung di akunmu.</p>'
        '<div class="%stabel-wrap"><table class="%stb"><thead><tr><th>Murid</th><th>Kode</th><th>Kelas</th>'
        '<th></th></tr></thead><tbody>%s</tbody></table></div>%s'
        % (ID_ANAK_AKUN, S.chip("Anak saya", "biru"), P, P, P, "".join(_baris_anak(a) for a in anak), catatan)
    )


def isi_tab_diagnosis(data: Mapping) -> str:
    """Isi tab "Latihan & Diagnosis"; `data` dari `guru_murid_http._data_diagnosis` (sesi, fokus, kode bulan ini)."""
    return diag_pages.isi_tab(data)


def penanda_perlu(jumlah: int) -> str:
    """Chip jumlah sesi perlu ditinjau pada label tab; kosong bila tidak ada."""
    return diag_pages.penanda_perlu(jumlah)


def _kepala_anak(data: Mapping) -> str:
    rincian = " &middot; ".join(_e(x) for x in (data["kode"], data["kelas"]) if x)
    return (
        '<section class="%sk"><div class="%skepala-m"><span class="%sav">%s</span><div><h2>%s %s</h2>'
        '<p class="%ssub">%s</p></div><div class="%saksi">%s</div></div></section>'
        % (P, P, P, _e(S.inisial(data["nama"])), _e(data["nama"]), S.chip("Anak saya", "biru"), P, rincian,
           P, tombol_buat_sesi(url_anak(data["siswa_id"])))
    )


def profil_anak(data: Mapping, ident, *, menu: list, nama_guru: str, wa: str = "",
                diagnosis: Mapping, perlu_tinjauan: int = 0) -> bytes:
    """Halaman profil anak (K2): kepala, kembali ke Murid, dan satu tab Latihan & Diagnosis."""
    nav = '<nav class="%stab-bar" aria-label="Tab profil anak"><a href="%s?tab=%s" aria-current="page">%s%s</a></nav>' % (
        P, url_anak(data["siswa_id"]), TAB_DIAGNOSIS, _e(LABEL_DIAGNOSIS), penanda_perlu(perlu_tinjauan))
    isi = (
        S.kembali(RUTE_MURID, "Murid") + _kepala_anak(data) + nav + isi_tab_diagnosis(diagnosis)
    )
    return S.halaman(RUTE_MURID, menu, isi, judul=data["nama"], nama=nama_guru, wa=wa, sub_profil=_SUB_PROFIL)

