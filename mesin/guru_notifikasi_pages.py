"""Layar Notifikasi Panel Guru v2 `/guru/notifikasi` (P8a): tujuan lonceng bilah atas.

Mockup diam soal layar ini; opsi teraman = satu kartu daftar (belum dibaca dulu) di shell v2 dengan tombol
"Tandai dibaca" yang memakai POST `/guru/notifikasi/baca` lama (token per sesi, tanpa jalur tulis baru).
"""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import guru_v2_shell as S

P = S.P
RUTE = "/guru/notifikasi"
RUTE_BACA = "/guru/notifikasi/baca"


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _tombol_baca(token: str, kunci: str) -> str:
    if not token:
        return ""
    return ('<form method="post" action="%s" style="display:inline"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="kunci" value="%s"><button type="submit" class="%st %st-garis %st-kecil">'
            'Tandai dibaca</button></form>' % (RUTE_BACA, _e(token), _e(kunci), P, P, P))


def _butir(n: Mapping, token: str) -> str:
    baru = not n.get("dibaca")
    status = S.chip("Baru", "koral") if baru else '<small>Sudah dibaca</small>'
    return ('<li><i></i><div><a class="%slnk-nama" href="%s">%s</a> %s</div>%s</li>'
            % (P, _e(n["tautan"]), _e(n["judul"]), status, _tombol_baca(token, n["kunci"]) if baru else ""))


def isi(daftar: Sequence[Mapping], token: str) -> str:
    """Kartu daftar notifikasi; belum dibaca di atas, urutan asli dipertahankan di tiap kelompok."""
    urut = [n for n in daftar if not n.get("dibaca")] + [n for n in daftar if n.get("dibaca")]
    if not urut:
        badan = '<p class="%ssub">Belum ada notifikasi.</p>' % P
    else:
        badan = '<ul class="%snotif">%s</ul>' % (P, "".join(_butir(n, token) for n in urut))
    return S.judul("Notifikasi", "Kabar izin, kelas pengganti, serah terima murid, dan honor.") + S.kartu(badan)


def halaman(daftar: Sequence[Mapping], token: str, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    belum = sum(1 for n in daftar if not n.get("dibaca"))
    return S.halaman(RUTE, menu, isi(daftar, token), judul="Notifikasi", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6", belum_notif=belum)
