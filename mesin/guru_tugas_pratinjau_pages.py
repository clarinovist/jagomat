"""Kartu Pratinjau soal di form Buat tugas v2: soal per level beserta kunci, plus tombol Ganti dan Kirim ini.

Soal dirender dengan renderer guru (`visual_renderer`, gaya "guru") dari penyajian yang sama dengan yang disimpan
`session_store`, jadi teksnya identik dengan sesi yang kelak dibuat. Kartu ini hanya untuk sisi guru.
"""
from __future__ import annotations

import html
from typing import Sequence, Tuple

import guru_tugas_buat_v2 as buat_v2
import guru_v2_shell as S
import question_views
import templates
import visual_renderer

P = S.P
NAMA_SEED = "seed"
NAMA_TOKEN_PRATINJAU = "token_pratinjau"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _kartu_soal(nomor: int, soal, namespace: str) -> str:
    penyajian = question_views.penyajian_dari_soal(soal)
    badan = visual_renderer.render_pertanyaan(penyajian, gaya="guru", namespace=namespace)
    return f'<li class="{P}soal-pratinjau">{badan}<p class="{P}kunci">Kunci: <b>{_e(soal.kunci)}</b></p></li>'


def _blok(indeks: int, level: str, lembar) -> str:
    judul = _e(templates.label_kelas(level))
    isi = "".join(_kartu_soal(n, s, f"pratinjau-{indeks}-{n}") for n, s in enumerate(lembar.soal, 1))
    return f'<section class="{P}pratinjau-blok"><h4>Soal {judul}</h4><ol>{isi}</ol></section>'


def kartu(blok: Sequence[Tuple[str, object]], seed: int, token: str) -> str:
    """Kartu di dalam form; tombolnya ikut mengirim form. Seed dan token pratinjau disimpan sebagai field tersembunyi."""
    isi = "".join(_blok(i, level, lembar) for i, (level, lembar) in enumerate(blok, 1))
    return (f'<div class="{P}pratinjau"><h3>Pratinjau soal</h3>'
            f'<p class="{P}sub">Soal ini belum tersimpan. Tugas dibuat setelah kamu menekan Kirim tugas ini.</p>'
            f'{isi}'
            f'<input type="hidden" name="{NAMA_SEED}" value="{seed}">'
            f'<input type="hidden" name="{NAMA_TOKEN_PRATINJAU}" value="{_e(token)}">'
            f'<div class="{P}baris-aksi">'
            f'<button class="{P}t" type="submit" name="aksi" value="pratinjau">Ganti semua soal</button>'
            f'{buat_v2.tombol_draf()}'
            f'<button class="{P}t {P}t-koral" type="submit" name="aksi" value="kirim">Kirim tugas ini</button>'
            f'</div></div>')
