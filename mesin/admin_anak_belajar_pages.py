"""Kartu tab "Belajar" Detail anak admin (P9-4, KP-44; mockup `admin-baru.html` tab Belajar): Peta, Kehadiran les, Tugas guru,
Latihan Harian 7 hari. Render murni dari `admin_anak_belajar.RingkasanBelajar`; semua teks di-escape, tanpa JS."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

import admin_anak_belajar as B
import admin_labels as L
from admin_komponen import e

STRIP = "—"
COPY_TAK_TERBACA = "Tidak terbaca sekarang"
COPY_PETA = {B.PETA_BELUM: "Belum dibuat", B.PETA_DRAF: "Draf, belum terbit"}
COPY_HADIR_KOSONG = "belum ada pertemuan tercatat"
COPY_HADIR_PENUH = "tidak pernah absen"
COPY_TUGAS_KOSONG = "belum ada tugas"
COPY_HARIAN_KOSONG = "belum ada latihan"
_HURUF_HARI = "SSRKJSM"  # Senin..Minggu; indeks dari `weekday()`


def _tanggal_pendek(nilai: Optional[str]) -> str:
    """`YYYY-MM-DD...` -> "3 Des"; teks tak sah jadi "—"."""
    try:
        d = datetime.strptime(str(nilai)[:10], "%Y-%m-%d")
    except ValueError:
        return STRIP
    return "%d %s" % (d.day, L.BULAN[d.month - 1])


def _stat(label: str, nilai: str, keterangan: str, tautan: str = "") -> str:
    return ('<div class="admin-stat"><h3>%s</h3><div><strong>%s</strong><span>%s</span></div>%s</div>'
            % (e(label), e(nilai), e(keterangan), tautan))


def _kartu_peta(peta: Optional[B.PetaRingkas], anak_id: int) -> str:
    if peta is None:
        return _stat("Peta Kemampuan", STRIP, COPY_TAK_TERBACA)
    if peta.status == B.PETA_TERBIT:
        return _stat("Peta Kemampuan", "Terbit %s" % _tanggal_pendek(peta.waktu), "dilihat orang tua",
                     '<a class="admin-tautan" href="/anak/%d/peta">Buka laporan</a>' % anak_id)
    tautan = '<a class="admin-tautan" href="/anak/%d/peta">Buka</a>' % anak_id if peta.status == B.PETA_DRAF else ""
    return _stat("Peta Kemampuan", COPY_PETA[peta.status], "belum terlihat orang tua", tautan)


def _kartu_hadir(hadir: Optional[B.HadirRingkas]) -> str:
    if hadir is None:
        return _stat("Kehadiran les", STRIP, COPY_TAK_TERBACA)
    if hadir.total == 0:
        return _stat("Kehadiran les", STRIP, COPY_HADIR_KOSONG)
    absen = hadir.total - hadir.hadir
    return _stat("Kehadiran les", "%d/%d" % (hadir.hadir, hadir.total),
                 COPY_HADIR_PENUH if absen == 0 else "%d pertemuan tidak hadir atau izin" % absen)


def _kartu_tugas(tugas: Optional[B.TugasRingkas]) -> str:
    if tugas is None:
        return _stat("Tugas guru", STRIP, COPY_TAK_TERBACA)
    if tugas.total == 0:
        return _stat("Tugas guru", STRIP, COPY_TUGAS_KOSONG)
    belum = tugas.total - tugas.terkirim
    if belum == 0:
        return _stat("Tugas guru", "%d/%d" % (tugas.terkirim, tugas.total), "semua sudah dikirim")
    ket = "%d belum dikirim" % belum
    if tugas.tenggat_terdekat:
        ket += ", tenggat %s" % _tanggal_pendek(tugas.tenggat_terdekat)
    return _stat("Tugas guru", "%d/%d" % (tugas.terkirim, tugas.total), ket)


def _hari_chip(tanggal: str, aktif: bool) -> str:
    try:
        huruf = _HURUF_HARI[datetime.strptime(tanggal, "%Y-%m-%d").weekday()]
    except ValueError:
        huruf = "?"
    return ('<li class="admin-hari%s"><span class="admin-hari-kotak" aria-hidden="true"></span>%s'
            '<span class="admin-sr">%s: %s</span></li>'
            % (" admin-hari-aktif" if aktif else "", e(huruf), e(_tanggal_pendek(tanggal)),
               "ada latihan" if aktif else "tidak ada"))


def _kartu_harian(harian: Optional[B.HarianRingkas]) -> str:
    kepala = "<h3>Latihan Harian · 7 hari terakhir</h3>"
    if harian is None:
        return '<section class="admin-kartu">%s<p class="admin-meta">%s</p></section>' % (kepala, COPY_TAK_TERBACA)
    aktif = sum(1 for _t, ada in harian.hari if ada)
    if harian.soal_dikerjakan == 0:
        ringkas = "%s · 0 dari 7 hari" % COPY_HARIAN_KOSONG
    else:
        persen = round(100 * harian.soal_benar / harian.soal_dikerjakan)
        ringkas = "%d dari 7 hari · %d%% benar (%d soal)" % (aktif, persen, harian.soal_dikerjakan)
    return ('<section class="admin-kartu">%s<ul class="admin-hari-daftar" aria-label="Latihan Harian 7 hari terakhir">%s</ul>'
            '<p class="admin-meta">%s</p></section>'
            % (kepala, "".join(_hari_chip(t, ada) for t, ada in harian.hari), e(ringkas)))


def kartu_belajar(ringkasan: Optional[B.RingkasanBelajar], anak_id: int) -> str:
    """Tiga kartu stat + kartu Latihan Harian; kosong bila ringkasan tidak dibaca sama sekali (`None`)."""
    if ringkasan is None:
        return ""
    return ('<div class="admin-grid-stat admin-belajar-stat">%s%s%s</div>%s'
            % (_kartu_peta(ringkasan.peta, anak_id), _kartu_hadir(ringkasan.hadir), _kartu_tugas(ringkasan.tugas),
               _kartu_harian(ringkasan.harian)))
