"""Halaman "Ulangi soal salah" (Fase E, 30 Nov 2026): murni render, memakai komponen Latihan Harian.

Data AMAN dari `ulangi_salah`: soal tanpa kunci sebelum dijawab; `UmpanBalik` hanya setelah dijawab di sesi ulangi.
Teks DB di-escape (`pecahan.render`), markup visual dari `visual_renderer`. Tanpa JS, tanpa peringkat.
"""
from __future__ import annotations

import html
from typing import Optional

import harian_latihan_store as hs
import harian_pages as P
import harian_style
import murid_shell as MS
import pecahan
import playful_components as C
import visual_renderer

DASAR = P.DASAR + "/ulangi"
ALAMAT_MULAI = DASAR + "/mulai"
COPY_JUDUL = "Ulangi soal salah"
COPY_PLUS = "Untuk Jagoan Plus"
COPY_KOSONG = "Belum ada soal yang perlu diulang. Hebat!"
COPY_AJAK = "Soal yang belum tepat di Latihan Harian dikumpulkan di sini supaya bisa dicoba lagi."
COPY_PLUS_ISI = "Ulangi soal salah bisa dipakai setelah Ayah/Bunda berlangganan Latihan Harian."


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def alamat_sesi(sesi_id: int, nomor: Optional[int] = None) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}" + ("" if nomor is None else f"?no={int(nomor)}")


def alamat_jawab(sesi_id: int) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}/jawab"


def alamat_ringkasan(sesi_id: int) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}/ringkasan"


def _teks_menunggu(jumlah: int) -> str:
    return f"{int(jumlah)} soal menunggu"


def halaman_awal(jumlah: int, berjalan, langganan: bool) -> bytes:
    """Awal: lanjutkan sesi, mulai (maks 10 soal), kosong, atau ajakan berlangganan (anak gratis)."""
    if berjalan is not None and langganan:
        badan = (f'<section class="hr-kartu"><p class="hr-kelas">{_e(_teks_menunggu(jumlah))}</p>'
                 f'<h2>Ulanganmu masih berjalan</h2><p>{berjalan.terjawab} dari {berjalan.jumlah_soal} soal sudah kamu jawab</p>'
                 f'<a class="hr-tombol" href="{alamat_sesi(berjalan.id, berjalan.nomor_berikut)}">Lanjutkan</a></section>')
    elif jumlah == 0:
        badan = f'<section class="hr-kartu"><p>{_e(COPY_KOSONG)}</p><a class="hr-tombol" href="{P.ALAMAT_AWAL}">' \
                'Latihan Harian</a></section>'
    elif not langganan:
        badan = (f'<section class="hr-kartu"><p class="hr-kelas">{_e(_teks_menunggu(jumlah))}</p>'
                 f'<p>{_e(COPY_PLUS_ISI)}</p></section>' + P.kartu_ajakan_langganan())
    else:
        badan = (f'<section class="hr-kartu"><p class="hr-kelas">{_e(_teks_menunggu(jumlah))}</p>'
                 f'<p>Satu putaran berisi paling banyak 10 soal, mulai dari yang terbaru.</p>'
                 f'<form method="post" action="{ALAMAT_MULAI}"><input type="hidden" name="mulai" value="1">'
                 '<button type="submit" class="hr-tombol">Mulai ulangi</button></form></section>')
    isi = (f'<header><p class="hr-redup">LATIHAN HARIAN</p><h1>{COPY_JUDUL}</h1>'
           f'<p class="hr-redup">{_e(COPY_AJAK)}</p></header>' + badan)
    return P.dokumen(COPY_JUDUL, isi)


def _lanjut(umpan: hs.UmpanBalik, nomor: int, jumlah: int, sesi_id: int) -> str:
    cara = ('<section class="hr-cara" aria-labelledby="judul-cara"><h2 id="judul-cara" class="hr-cara-judul">'
            f'Cara mengerjakannya</h2><div>{pecahan.render(umpan.pembahasan).replace(chr(10), "<br>")}</div></section>')
    tujuan = (f'<a class="hr-tombol" href="{alamat_sesi(sesi_id, nomor + 1)}">Soal berikutnya</a>' if nomor < jumlah
              else f'<a class="hr-tombol" href="{alamat_ringkasan(sesi_id)}">Lihat hasilku</a>')
    return cara + f'<div class="hr-aksi">{tujuan}</div>'


def halaman_soal(sesi_id: int, soal: hs.SoalAnak, umpan: Optional[hs.UmpanBalik], terjawab: int) -> bytes:
    """Satu soal ulangi. Tanpa `umpan`: form tanpa kunci/pembahasan. Dengan `umpan`: terkunci + pembahasan."""
    penyajian = visual_renderer.render_pertanyaan(soal.penyajian, gaya="stitch", namespace="u%d" % soal.nomor)
    if umpan is None:
        bawah = (f'<form method="post" action="{alamat_jawab(sesi_id)}"><input type="hidden" name="no" '
                 f'value="{soal.nomor}">{P._opsi_belum_dijawab(soal.opsi)}<div class="hr-aksi"><button type="submit" '
                 'class="hr-tombol">Periksa jawabanku</button></div></form>')
    else:
        bawah = P._banner_umpan(umpan) + P._opsi_terkunci(soal.opsi, umpan) + _lanjut(umpan, soal.nomor, soal.jumlah,
                                                                                      sesi_id)
    sudah = min(max(terjawab, 0), soal.jumlah)
    isi = (f'<header><p class="hr-redup hr-info">{_e(COPY_JUDUL)} · Soal {soal.nomor} dari {soal.jumlah}</p></header>'
           f'{C.progres_soal(sudah, soal.nomor, soal.jumlah)}'
           f'<section class="hr-kartu"><h1 class="hr-sr">Soal {soal.nomor}</h1><div class="hr-soal">{penyajian}</div>'
           f'</section>{bawah}')
    return P.dokumen("Ulangi soal %d" % soal.nomor, isi, MS.aksi_topbar(DASAR, "Tutup"))


def halaman_ringkasan(benar: int, jumlah: int, sisa: int) -> bytes:
    sapa = C.maskot_bicara("merayakan", "Putaran ulangi ", "selesai", "! Kamu mau mencoba lagi, itu hebat.")
    sisa_teks = f"Masih {int(sisa)} soal menunggu." if sisa else "Semua soal salah sudah kamu taklukkan!"
    isi = (f'<h1 class="hr-sr">Ulangi selesai</h1>' + C.hero(sapa + C.skor_besar(benar, jumlah) + f'<p>{_e(sisa_teks)}</p>')
           + f'<div class="hr-aksi"><a class="hr-tombol" href="{DASAR}">Ulangi lagi</a>'
           '<a class="hr-tombol sekunder" href="/murid">Kembali ke ruang belajar</a></div>')
    return P.dokumen("Ulangi selesai", isi)


def kartu_beranda(jumlah: int, langganan: bool) -> str:
    """Kartu beranda "Ulangi soal salah · N soal menunggu"; anak gratis melihat label Jagoan Plus. 0 soal = tanpa kartu."""
    if jumlah <= 0:
        return ""
    label = "" if langganan else f'<p class="hr-redup">{_e(COPY_PLUS)}</p>'
    tombol = "Ulangi sekarang" if langganan else "Lihat"
    return (f'<style>{harian_style.GAYA_KARTU}</style>'
            '<section class="murid-latihan-lain-st" aria-labelledby="judul-ulangi" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="judul-ulangi">{COPY_JUDUL}</h2></div>'
            f'<div class="st-kartu hr-kartu-beranda"><p class="hr-kelas">{_e(_teks_menunggu(jumlah))}</p>{label}'
            f'<a class="hr-tombol" href="{DASAR}">{_e(tombol)}</a></div></section>')
