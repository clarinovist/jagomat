"""CSS mode gelap lembar tugas anak (Kirim tugas, Tugas terkirim, Paket selesai, materi les): palet Laut Malam.

Dimuat paling akhir oleh `tugas_anak_pages._halaman`. Markup, mode terang, dan apa yang boleh tampil ke anak tidak
berubah: gaya ini hanya mengganti warna.
"""
from __future__ import annotations

import design_tokens as T
from gelap_dasar import dasar, kartu_les, media

_B = "body.st"
_I = f"{_B} .la-isi"
_KARTU = f"background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; color: {T.MALAM_TEKS};"
_HANGAT = f"background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; color: {T.MALAM_HANGAT_TEKS};"
_PERMUKAAN = ", ".join(f"{_I} {s}" for s in (
    ".la-lampir", ".la-skor-kartu", ".la-riwayat-kartu", ".la-panel", ".la-komentar li", ".la-angka li", ".la-nomor",
    ".la-info", ".la-lencana-grid li.belum", ".la-materi-kartu"))

GAYA_TUGAS_GELAP = media(dasar(_B) + kartu_les(_B) + f"""
  {_I} :is(h1, h2, h3) {{ color: {T.MALAM_TEKS}; }}
  {_PERMUKAAN} {{ {_KARTU} }}
  {_I} .la-nomor {{ border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_I} .la-nomor.ragu, {_I} .la-info.kuning, {_I} .la-pita, {_I} .la-lencana-grid li {{ {_HANGAT} }}
  {_I} .la-lencana-grid li.belum {{ {_KARTU} }}
  {_I} .la-lencana-grid li.belum .la-lencana-ikon {{ background: {T.MALAM_LENCANA}; color: {T.MALAM_REDUP}; }}
  {_I} .la-btn.garis {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_AKSEN}; color: {T.MALAM_AKSEN}; }}
  {_I} .la-ch.netral {{ background: {T.MALAM_LENCANA}; color: {T.MALAM_TEKS}; }}
  {_I} .la-galat-foto {{ background: {T.MALAM_SALAH_LATAR}; color: {T.MALAM_SALAH_TEKS}; }}
  {_I} .la-baik-foto {{ background: {T.MALAM_BAIK_LATAR}; color: {T.MALAM_BAIK_TEKS}; }}
  {_I} .la-foto {{ background: {T.MALAM_AKSEN_LATAR}; border-color: {T.MALAM_AKSEN}; color: {T.MALAM_AKSEN}; }}
  {_I} .la-bintang-kosong {{ fill: {T.MALAM_LENCANA}; stroke: {T.MALAM_BATAS_PILIHAN}; }}
  {_I} :is(.la-riwayat, .la-komentar, .la-lencana-grid) li b, {_I} .la-skor-angka b {{ color: {T.MALAM_TEKS}; }}
  {_I} :is(.la-riwayat, .la-komentar, .la-lencana-grid, .la-angka) li small, {_I} .la-skor-angka small {{ color: {T.MALAM_REDUP}; }}
  {_I} .la-angka li b, {_I} .la-riwayat li b.baru, {_I} .la-tautan-redup {{ color: {T.MALAM_AKSEN}; }}
  {_I} .la-bintang {{ color: {T.MALAM_SOROT}; }}
  {_I} .la-pita b {{ color: {T.MALAM_HANGAT_TEKS}; }}
  {_I} .la-sapa-meta, {_I} .la-redup, {_I} .la-catatan-tengah, {_I} .la-rayakan p, {_I} > p, {_I} > p b {{ color: {T.MALAM_REDUP}; }}
""")
