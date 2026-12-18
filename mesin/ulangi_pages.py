"""Kartu "Ulangi soal salah" di layar awal Latihan Harian (P5 5b, mockup 2 Des 2026): murni render.

Ulangi tidak punya halaman awal/ringkasan sendiri: soal dan ringkasannya memakai layar Latihan Harian
(`harian_pages.halaman_soal/halaman_ringkasan` dengan `RUTE` di bawah). Data AMAN dari `ulangi_salah`: soal tanpa kunci
sebelum dijawab; `UmpanBalik` hanya setelah dijawab di sesi ulangi. Tanpa JS, tanpa peringkat.
"""
from __future__ import annotations

import html
from typing import Optional

import harian_pages as P

DASAR = P.DASAR + "/ulangi"
ALAMAT_MULAI = DASAR + "/mulai"
COPY_JUDUL = "Ulangi soal salah"
COPY_PLUS = "Jagoan Plus"
COPY_PLUS_ISI = "Ulangi soal salah bisa dipakai setelah Ayah/Bunda berlangganan Latihan Harian."
COPY_AJAK = "Soal yang dulu belum tepat, dengan angka baru."  # KP-1 (5e): isi Ulangi = angka baru
COPY_MENUNGGU = "%d soal menunggu"
COPY_BERJALAN = "Sesi Ulangi belum selesai"
IKON_ULANGI = "↻"  # ikon putar seperti mockup 2d
COPY_SISA_ADA = "Masih %d soal menunggu."
COPY_SISA_HABIS = "Semua soal salah sudah kamu taklukkan!"


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def alamat_sesi(sesi_id: int, nomor: Optional[int] = None) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}" + ("" if nomor is None else f"?no={int(nomor)}")


def alamat_jawab(sesi_id: int) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}/jawab"


def alamat_ringkasan(sesi_id: int) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}/ringkasan"


RUTE = P.Rute(sesi=alamat_sesi, jawab=alamat_jawab, ringkasan=alamat_ringkasan, tutup=P.ALAMAT_AWAL, judul=COPY_JUDUL)


def info_plus() -> str:
    """Kalimat keterangan di bawah baris Ulangi terkunci (anak gratis); dipisah agar layar pilih kelas bisa membuangnya."""
    return f'<p class="hr-ulangi-plus">{_e(COPY_PLUS_ISI)}</p>'


def kalimat_sisa(sisa: int) -> str:
    """Kalimat ringkasan sesi Ulangi: sisa antrean, atau semua sudah ditaklukkan."""
    return f'<p class="hr-ulangi-info">{_e(COPY_SISA_ADA % int(sisa) if sisa else COPY_SISA_HABIS)}</p>'


def _isi_baris(judul: str, ket: str) -> str:
    """Isi satu baris pilihan Ulangi (mockup 2d): ikon putar, judul, keterangan."""
    return (f'<span class="hr-no" aria-hidden="true">{IKON_ULANGI}</span>'
            f'<span class="hr-baris-isi"><b>{_e(judul)}</b><span class="hr-ket">{ket}</span></span>')


def _baris_berjalan(jumlah: int, berjalan) -> str:
    """Sesi Ulangi belum selesai: baris bertautan "Lanjutkan" dengan bar kemajuan."""
    persen = round(100 * berjalan.terjawab / berjalan.jumlah_soal) if berjalan.jumlah_soal else 0
    ket = (f'<span class="hr-bar" aria-hidden="true"><i style="width:{max(0, min(100, persen))}%"></i></span>'
           f'{int(berjalan.terjawab)} dari {int(berjalan.jumlah_soal)} soal sudah kamu jawab')
    judul = COPY_MENUNGGU % int(jumlah) if jumlah > 0 else COPY_BERJALAN
    return (f'<a class="hr-baris" href="{alamat_sesi(berjalan.id, berjalan.nomor_berikut)}">'
            f'{_isi_baris(judul, ket)}<span class="hr-chip teal">Lanjutkan</span></a>')


def kartu_layar_awal(jumlah: int, berjalan, langganan: bool) -> str:
    """Bagian "Ulangi soal salah" di layar awal Latihan Harian: SATU baris pilihan (mockup Ruang Anak 2d).

    Pelanggan: baris = tombol POST `mulai` (chip Ulangi), atau tautan Lanjutkan bila ada sesi berjalan. Anak gratis:
    baris nonaktif berchip Jagoan Plus + keterangan. 0 soal menunggu dan tanpa sesi berjalan = tanpa bagian.
    """
    if berjalan is not None and langganan:
        baris, info = _baris_berjalan(jumlah, berjalan), ""
    elif jumlah <= 0:
        return ""
    elif not langganan:
        baris = (f'<div class="hr-baris hr-plus" aria-disabled="true">{_isi_baris(COPY_MENUNGGU % int(jumlah), _e(COPY_AJAK))}'
                 f'<span class="hr-chip plus">{_e(COPY_PLUS)}</span></div>')
        info = info_plus()
    else:
        baris = (f'<form method="post" action="{ALAMAT_MULAI}"><input type="hidden" name="mulai" value="1">'
                 f'<button type="submit" class="hr-baris">{_isi_baris(COPY_MENUNGGU % int(jumlah), _e(COPY_AJAK))}'
                 '<span class="hr-chip perhatian">Ulangi</span></button></form>')
        info = ""
    return (f'<section class="hr-ulangi" aria-labelledby="judul-ulangi"><h2 id="judul-ulangi">{COPY_JUDUL}</h2>'
            f'<ul class="hr-daftar"><li>{baris}</li></ul>{info}</section>')
