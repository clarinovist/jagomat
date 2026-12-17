"""Lapisan dasar mode gelap halaman anak (palet Laut Malam `T.MALAM_*`), dipakai gaya gelap per permukaan.

`media(isi)` membungkus aturan dalam satu `@media screen and (prefers-color-scheme: dark)`, jadi mode terang dan
cetak tidak berubah. `dasar(b)` = latar halaman, teks, topbar shell murid, dan cincin fokus untuk awalan body `b`.
`kartu_les(b)` = kartu les (`les_anak_style.GAYA_KARTU`) yang tampil di beranda maupun lembar tugas.
"""
from __future__ import annotations

import design_tokens as T

MEDIA_GELAP = "@media screen and (prefers-color-scheme: dark)"


def media(isi: str) -> str:
    return f"\n{MEDIA_GELAP} {{\n  :root {{ color-scheme: dark; }}{isi}}}\n"


def dasar(b: str) -> str:
    topbar = f"{b} .murid-topbar-st"
    return f"""
  {b} {{ background: {T.MALAM_LATAR}; color: {T.MALAM_TEKS}; }}
  {topbar} {{ border-bottom-color: {T.MALAM_BORDER}; }}
  {topbar} .murid-brand-st, {topbar} :is(a, button) {{ color: {T.MALAM_AKSEN}; }}
  {topbar} :is(a, button):hover {{ background: {T.MALAM_KARTU}; }}
  {topbar} .murid-topbar-label-st, {topbar} .la-topbar-anak b {{ color: {T.MALAM_TEKS}; }}
  {topbar} .murid-topbar-sub-st, {topbar} .la-topbar-anak span {{ color: {T.MALAM_REDUP}; }}
  {b} :focus-visible {{ outline-color: {T.MALAM_FOKUS}; }}
"""


def kartu_les(b: str) -> str:
    return f"""
  {b} .la-tugas {{ background: {T.MALAM_KARTU}; color: {T.MALAM_TEKS}; }}
  {b} .la-tugas.telat {{ background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; }}
  {b} .la-tugas.selesai {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; }}
  {b} .la-ch.amber {{ color: {T.MALAM_HANGAT_TEKS}; background: {T.MALAM_KARTU}; }}
  {b} .la-ch.koral {{ color: {T.MALAM_SALAH_TEKS}; background: {T.MALAM_SALAH_LATAR}; }}
  {b} .la-ch.hijau {{ color: {T.MALAM_BAIK_TEKS}; background: {T.MALAM_BAIK_LATAR}; }}
  {b} .la-bar {{ background: {T.MALAM_PROGRES_KOSONG}; }}
  {b} .la-tugas-lbl, {b} .la-meta2 {{ color: {T.MALAM_REDUP}; }}
  {b} .la-btn.teal {{ background: {T.MALAM_AKSEN}; color: {T.MALAM_LATAR}; }}
"""
