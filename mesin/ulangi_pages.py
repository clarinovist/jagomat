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
COPY_PLUS = "Untuk Jagoan Plus"
COPY_PLUS_ISI = "Ulangi soal salah bisa dipakai setelah Ayah/Bunda berlangganan Latihan Harian."
COPY_AJAK = "Soal yang dulu belum tepat, dengan angka baru."  # KP-1 (5e): isi Ulangi = angka baru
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


def kalimat_sisa(sisa: int) -> str:
    """Kalimat ringkasan sesi Ulangi: sisa antrean, atau semua sudah ditaklukkan."""
    return f'<p class="hr-ulangi-info">{_e(COPY_SISA_ADA % int(sisa) if sisa else COPY_SISA_HABIS)}</p>'


def kartu_layar_awal(jumlah: int, berjalan, langganan: bool) -> str:
    """Kartu "Ulangi soal salah · N soal menunggu" di layar awal Latihan Harian.

    Pelanggan: tombol Mulai (POST `mulai`) atau Lanjutkan bila ada sesi berjalan. Anak gratis: hanya keterangan Jagoan Plus.
    0 soal menunggu dan tanpa sesi berjalan = tanpa kartu.
    """
    if berjalan is not None and langganan:
        aksi = (f'<p>{berjalan.terjawab} dari {berjalan.jumlah_soal} soal sudah kamu jawab</p>'
                f'<a class="hr-tombol" href="{alamat_sesi(berjalan.id, berjalan.nomor_berikut)}">Lanjutkan</a>')
    elif jumlah <= 0:
        return ""
    elif not langganan:
        aksi = f'<p class="hr-redup">{_e(COPY_PLUS)}</p><p>{_e(COPY_PLUS_ISI)}</p>'
    else:
        aksi = (f'<form method="post" action="{ALAMAT_MULAI}"><input type="hidden" name="mulai" value="1">'
                '<button type="submit" class="hr-tombol">Ulangi</button></form>')
    menunggu = f'<p class="hr-kelas">{int(jumlah)} soal menunggu</p>' if jumlah > 0 else ""
    return (f'<section class="hr-kartu" aria-labelledby="judul-ulangi"><h2 id="judul-ulangi">{COPY_JUDUL}</h2>'
            f'{menunggu}<p class="hr-redup">{_e(COPY_AJAK)}</p>{aksi}</section>')
