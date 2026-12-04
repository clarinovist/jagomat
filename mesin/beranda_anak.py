"""Kartu tambahan beranda anak tanpa les (mockup Ruang Anak 23 Nov 2026, Fase E1).

- Lencana terkumpul: hitungan baris `lencana_anak` lintas paket (tanpa nama/kode diagnosis).
- Peta kemampuan sudah jadi: hanya bila ada laporan Peta TERBIT untuk anak ini; kartu hanya mengajak membuka halaman
  orang tua ("Kabari Ayah/Bunda"), bukan menampilkan isi laporan.
- Promo "Latihan tanpa batas": dipasang `harian_http.promo_beranda_untuk` (hanya bila Latihan Harian aktif, halaman
  orang tua tersedia, dan anak belum tanpa batas).

Semua pembaca gagal-diam: galat DB = tanpa kartu, beranda tetap 200. Isi hanya dari server (anak dari sesi).
"""
from __future__ import annotations

import html
import logging
import sqlite3

import child_beranda_ikon as ikon
import lencana_anak
import paket_belajar_gate
import parent_report_store

_log = logging.getLogger(__name__)
RUTE_ORANG_TUA = "/murid/orang-tua"
COPY_GURU_JUDUL = "Belajar bareng guru"
COPY_GURU_ISI = ("Kalau mau belajar lebih rutin, Ayah/Bunda bisa melihat kelas Private atau Mini Class lewat "
                 "tombol Untuk Ayah/Bunda di bawah.")
COPY_PETA_JUDUL = "Peta kemampuanmu sudah jadi!"
COPY_PETA_ISI = ("Kamu sudah menyelesaikan cek kemampuan. Peta lengkapnya menunjukkan bagian mana yang sudah jago "
                 "dan mana yang perlu dilatih.")
COPY_KABARI = "Kabari Ayah/Bunda"
_GALAT_BACA = (sqlite3.Error, ValueError)


def _e(nilai) -> str:
    return html.escape(str(nilai))


def _bagian(judul_id: str, judul: str, isi: str, kelas: str = "") -> str:
    tambahan = f" {kelas}" if kelas else ""
    return (f'<section class="murid-latihan-lain-st" aria-labelledby="{judul_id}">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{judul_id}">{_e(judul)}</h2></div>'
            f'<div class="st-kartu{tambahan}">{isi}</div></section>')


def jumlah_lencana(kon, siswa_id: int) -> int:
    """Jumlah lencana terkumpul anak ini (satu baris per paket); tabel belum ada = 0."""
    try:
        return sum(lencana_anak.jumlah_per_kode(kon, siswa_id).values())
    except _GALAT_BACA as galat:
        _log.warning("lencana beranda dilewati: %s", type(galat).__name__)
        return 0


def kartu_lencana(kon, siswa_id: int) -> str:
    """Kartu "Lencana · N terkumpul"; "" bila anak belum punya lencana."""
    jumlah = jumlah_lencana(kon, siswa_id)
    if jumlah < 1:
        return ""
    isi = (f'<span class="murid-ik-st murid-ik-bintang-st">{ikon.BINTANG}</span><div>'
           f'<p><strong>{jumlah} terkumpul</strong></p>'
           '<p>Lencana tersimpan di akunmu, jadi bisa dikumpulkan dari paket ke paket.</p></div>')
    return _bagian("judul-lencana-anak", "Lencana", isi, "murid-buka-st")


def _kartu_belajar_guru() -> str:
    """Kartu berikon (mockup Ruang Anak): ikon kotak di kiri, judul DI DALAM kartu, bingkai putus-putus."""
    return ('<section class="murid-latihan-lain-st" aria-labelledby="judul-belajar-guru">'
            '<div class="st-kartu murid-buka-st murid-putus-st">'
            f'<span class="murid-ik-st">{ikon.ORANG}</span>'
            f'<div><h2 class="murid-judul-kartu-st" id="judul-belajar-guru">{_e(COPY_GURU_JUDUL)}</h2>'
            f'<p>{_e(COPY_GURU_ISI)}</p></div></div></section>')


def kartu_belajar_bareng(*, ada_paket: bool, ada_ortu: bool) -> str:
    """Kartu "Belajar bareng guru" tanpa paket aktif: ajakan netral tanpa harga (RA-1).

    Tanpa tombol sendiri (maintenance 2 Des 2026): pintu ke halaman orang tua cukup tautan bawah
    "Untuk Ayah/Bunda", yang selalu tampil bila `ada_ortu`.
    """
    if ada_paket or not ada_ortu or not paket_belajar_gate.aktif():
        return ""
    return _kartu_belajar_guru()


def peta_terbit(kon, siswa_id: int) -> bool:
    """True bila ada laporan Peta TERBIT untuk anak ini (isi laporan tidak dibaca oleh kartu)."""
    try:
        return parent_report_store.terbit_terbaru(kon, siswa_id) is not None
    except _GALAT_BACA as galat:
        _log.warning("kartu Peta beranda dilewati: %s", type(galat).__name__)
        return False


def kartu_peta(kon, siswa_id: int, *, ada_halaman_orang_tua: bool) -> str:
    """Kartu "Peta kemampuanmu sudah jadi" + satu tautan ke halaman orang tua; "" bila belum terbit/tak tersedia."""
    if not ada_halaman_orang_tua or not peta_terbit(kon, siswa_id):
        return ""
    isi = (f'<span class="murid-ik-st">{ikon.PETA}</span><div><p><strong>{_e(COPY_PETA_JUDUL)}</strong></p>'
           f'<p>{_e(COPY_PETA_ISI)}</p><a class="murid-kabari-st" href="{RUTE_ORANG_TUA}">{ikon.LONCENG}'
           f'<span>{_e(COPY_KABARI)}</span></a></div>')
    return _bagian("judul-peta-jadi-anak", "Bisa dibuka bersama Ayah/Bunda", isi, "murid-buka-st murid-buka-peta-st")
