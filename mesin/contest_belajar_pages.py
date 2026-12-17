"""Layar Belajar jenis soal untuk anak (U2-U4): daftar jenis, contoh, soal satu per satu dengan umpan balik, dan selesai.

Murni render, tanpa akses DB. Pengecualian palang murid yang disengaja (keputusan Pemilik 16 Des 2026): halaman ini
MENAMPILKAN kunci dan langkah soal Belajar, tetapi hanya untuk soal Belajar (yang tidak pernah sama dengan soal sesi anak itu);
label kesalahan pengecoh tidak pernah dirender (dan sudah dikosongkan di `SoalBelajar`). Soal tidak berwaktu. Semua teks
di-escape; hanya `svg` dan `gambar_pilihan` (divalidasi generator soal) disisipkan sebagai markup.
"""
from __future__ import annotations

import html
import urllib.parse
from typing import AbstractSet, Sequence

import contest_belajar as B
import contest_core as C
import contest_komponen as KP
import contest_pages as P
import contest_store as K
import lomba_video_pemutar as LVP
from contest_belajar_style import GAYA_BELAJAR
from contest_style import GAYA_AWAL

DASAR = P.DASAR + "/belajar"
ALAMAT_DAFTAR = DASAR
ALAMAT_JAWAB = DASAR + "/jawab"
JUDUL_DAFTAR = "Mau belajar yang mana?"
JUDUL_CONTOH = "Contoh"
JUDUL_SELESAI = "Selesai!"
LABEL_TOMBOL_AWAL = "Belajar jenis soal"
TOMBOL_MULAI = "Coba 5 soal"
TOMBOL_BERIKUTNYA = "Soal berikutnya"
TOMBOL_SELESAI = "Selesai"
TOMBOL_ULANG = "Coba lagi"
TOMBOL_PILIH_LAIN = "Pilih jenis lain"
TANDA_SUDAH = "Sudah"
PESAN_BENAR = "Benar!"
_BANTUAN_SESI = '<p class="bantuan">Tekan Enter atau pindah soal, jawabanmu ikut tersimpan.</p>'   # teks sesi lomba
PESAN_BELUM_PUTARAN = "Jenis ini belum bisa dipelajari sekarang. Coba jenis lain, ya."


def _t(template_id: str) -> str:
    return urllib.parse.quote(template_id, safe="")


def _href(alamat: str) -> str:
    """Alamat untuk atribut href (ampersand query di-escape)."""
    return html.escape(alamat, quote=True)


def alamat_jenis(template_id: str) -> str:
    return f"{DASAR}/jenis?t={_t(template_id)}"


def alamat_soal(template_id: str, putaran: int, nomor: int) -> str:
    return f"{DASAR}/soal?t={_t(template_id)}&p={int(putaran)}&n={int(nomor)}"


def alamat_selesai(template_id: str, putaran: int) -> str:
    return f"{DASAR}/selesai?t={_t(template_id)}&p={int(putaran)}"


def tombol_awal() -> str:
    """Tombol sekunder di layar awal Latihan Lomba (U1)."""
    return f'<a class="tombol sekunder tombol-belajar" href="{ALAMAT_DAFTAR}">{LABEL_TOMBOL_AWAL}</a>'


def _dokumen(judul: str, isi: str) -> bytes:
    """Dokumen Belajar; skrip dan gaya video hanya bila `isi` memuat tombol video sungguhan (selain itu byte-identik)."""
    ada_video = LVP.ada_tombol(isi)
    return P.dokumen(judul, f'{KP.bilah_beranda()}\n<main class="isi belajar">{isi}</main>',
                     skrip=LVP.SKRIP_VIDEO if ada_video else "",
                     gaya_tambahan=GAYA_AWAL + GAYA_BELAJAR + (LVP.GAYA_VIDEO if ada_video else ""))


def _baris_jenis(template: C.Template, selesai: AbstractSet[str]) -> str:
    penanda = (f'<span class="belajar-sudah">{TANDA_SUDAH}</span>' if template.id in selesai
               else '<span class="belajar-panah" aria-hidden="true">›</span>')
    return (f'<li><a class="belajar-baris" href="{alamat_jenis(template.id)}">'
            f'<span class="belajar-nama">{html.escape(B.nama_jenis(template.id))}</span>{penanda}</a></li>')


def halaman_daftar(jenis: Sequence[C.Template], selesai: AbstractSet[str]) -> bytes:
    """U2: daftar datar semua jenis event (sudah berurut topik lalu tingkat), tanda Sudah atau panah per baris."""
    baris = "".join(_baris_jenis(template, selesai) for template in jenis)
    isi = (f'<h1 class="judul">{JUDUL_DAFTAR}</h1><ul class="belajar-daftar">{baris}</ul>'
           f'<a class="tombol sekunder" href="{P.ALAMAT_AWAL}">Kembali</a>')
    return _dokumen(JUDUL_DAFTAR, isi)


def _gambar(svg: str) -> str:
    return f'<div class="gambar">{svg}</div>' if svg else ""


def _langkah(pembahasan: Sequence[str]) -> str:
    if not pembahasan:
        return ""
    butir = "".join(f"<li>{html.escape(baris)}</li>" for baris in pembahasan)
    return f'<ol class="belajar-langkah">{butir}</ol>'


def _teks_kunci(soal: C.SoalLomba) -> str:
    """Jawaban contoh: gambar pilihan benar bila ada, selain itu teks kunci."""
    return soal.kunci_svg if soal.kunci_svg else html.escape(soal.kunci)


def halaman_contoh(template: C.Template, contoh, bisa_mulai: bool, video_id: str = "") -> bytes:
    """U3: kartu Contoh (soal, langkah, jawaban), tombol "Tonton caranya" bila jenis ini punya video (`video_id`), lalu
    satu tombol "Coba 5 soal"; tanpa contoh/putaran = pesan, tanpa tombol."""
    nama = html.escape(B.nama_jenis(template.id))
    topik = html.escape(C.LABEL_TOPIK.get(template.topik, ""))
    if contoh is None or not bisa_mulai:
        kartu = (f'<section class="kartu kartu-soal"><p class="topik">{nama}</p><p>{PESAN_BELUM_PUTARAN}</p></section>')
        mulai = ""
    else:
        kartu = (f'<section class="kartu kartu-soal"><p class="topik">{JUDUL_CONTOH} · {topik}</p>'
                 f'<h1 class="judul">{nama}</h1><p class="teks-soal">{html.escape(contoh.teks)}</p>{_gambar(contoh.svg)}'
                 f'{_langkah(contoh.pembahasan)}<p class="belajar-jawaban">Jawaban: <strong>{_teks_kunci(contoh)}</strong></p>'
                 f'{LVP.tombol(video_id)}</section>')
        mulai = f'<a class="tombol besar" href="{_href(alamat_soal(template.id, 0, 1))}">{TOMBOL_MULAI}</a>'
    return _dokumen(JUDUL_CONTOH, f'{kartu}{mulai}<a class="tombol sekunder" href="{ALAMAT_DAFTAR}">Kembali</a>')


def _soal_anak(butir: B.SoalBelajar) -> K.SoalAnak:
    """Pandangan aman soal (tanpa kunci, pembahasan, label pengecoh) supaya komponen soal lomba dipakai ulang."""
    soal = butir.soal
    return K.SoalAnak(nomor=butir.nomor, jenis=soal.jenis, topik=soal.topik, teks=soal.teks, svg=soal.svg,
                      pilihan=butir.pilihan, gambar_pilihan=butir.gambar_pilihan, jawaban=None)


def _posisi(butir: B.SoalBelajar) -> str:
    topik = html.escape(C.LABEL_TOPIK.get(butir.soal.topik, ""))
    return f"Soal {butir.nomor} dari {B.JUMLAH_SOAL}" + (f" · {topik}" if topik else "")


def _tersembunyi(template_id: str, putaran: int, butir: B.SoalBelajar) -> str:
    return (f'<input type="hidden" name="t" value="{html.escape(template_id, quote=True)}">'
            f'<input type="hidden" name="p" value="{int(putaran)}"><input type="hidden" name="n" value="{int(butir.nomor)}">'
            f'<input type="hidden" name="s" value="{B.sidik(butir)}">')


def halaman_soal(template: C.Template, putaran: int, butir: B.SoalBelajar, galat: bool = False,
                 isi_galat: str = "") -> bytes:
    """U4 (sebelum jawab): soal + isian atau pilihan; pilihan langsung mengirim, isian lewat tombol Periksa."""
    soal = _soal_anak(butir)
    isian = butir.soal.jenis != C.JENIS_PG
    jawaban = (P._blok_isian(soal, galat, isi_galat).replace(_BANTUAN_SESI, "") if isian   # Belajar tidak menyimpan jawaban
               else P._blok_pilihan(soal))
    periksa = '<button type="submit" class="tombol besar">Periksa</button>' if isian else ""
    isi = (f'<form method="post" action="{ALAMAT_JAWAB}" novalidate>{_tersembunyi(template.id, putaran, butir)}'
           f'<section class="kartu kartu-soal"><p class="topik">{_posisi(butir)}</p>'
           f'<p class="teks-soal">{html.escape(butir.soal.teks)}</p>{_gambar(butir.soal.svg)}{jawaban}</section>{periksa}</form>'
           f'<a class="tombol sekunder" href="{ALAMAT_DAFTAR}">{TOMBOL_PILIH_LAIN}</a>')
    return _dokumen(f"Soal {butir.nomor}", isi)


def _teks_jawaban(butir: B.SoalBelajar) -> str:
    """"B. teks" untuk PG (hanya huruf bila pilihan bergambar); angka kunci untuk isian."""
    soal = butir.soal
    if soal.jenis != C.JENIS_PG:
        return html.escape(soal.kunci)
    if any(butir.gambar_pilihan):
        return html.escape(butir.huruf_kunci or "")
    return f"{html.escape(butir.huruf_kunci or '')}. {html.escape(soal.kunci)}"


def halaman_umpan(template: C.Template, putaran: int, butir: B.SoalBelajar, benar: bool) -> bytes:
    """U4 (sesudah jawab): "Benar!" atau "Belum tepat. Jawabannya X.", langkah, lalu tombol lanjut. Tanpa label pengecoh."""
    hasil = (f'<p class="belajar-hasil benar" role="status">{PESAN_BENAR}</p>' if benar else
             f'<p class="belajar-hasil salah" role="status">Belum tepat. Jawabannya {_teks_jawaban(butir)}.</p>')
    terakhir = butir.nomor >= B.JUMLAH_SOAL
    lanjut = _href(alamat_selesai(template.id, putaran) if terakhir else alamat_soal(template.id, putaran, butir.nomor + 1))
    isi = (f'<section class="kartu kartu-soal"><p class="topik">{_posisi(butir)}</p>'
           f'<p class="teks-soal">{html.escape(butir.soal.teks)}</p>{_gambar(butir.soal.svg)}</section>'
           f'{hasil}<section class="kartu">{_langkah(butir.soal.pembahasan)}</section>'
           f'<a class="tombol besar" href="{lanjut}">{TOMBOL_SELESAI if terakhir else TOMBOL_BERIKUTNYA}</a>')
    return _dokumen(f"Soal {butir.nomor}", isi)


def halaman_selesai(template: C.Template, putaran: int) -> bytes:
    """Layar selesai sederhana: "Coba lagi" (putaran berikutnya, angka baru; hilang di putaran terakhir) dan "Pilih jenis lain"."""
    ulang = (f'<a class="tombol besar" href="{_href(alamat_soal(template.id, putaran + 1, 1))}">{TOMBOL_ULANG}</a>'
             if putaran < B.MAKS_PUTARAN else "")
    isi = (f'<section class="kartu kartu-awal belajar-selesai">{KP.maskot_kartu("menunjuk")}'
           f'<h1 class="judul">{JUDUL_SELESAI}</h1><p class="catatan-kecil">{html.escape(B.nama_jenis(template.id))}</p></section>'
           f'{ulang}<a class="tombol sekunder" href="{ALAMAT_DAFTAR}">{TOMBOL_PILIH_LAIN}</a>')
    return _dokumen(JUDUL_SELESAI, isi)
