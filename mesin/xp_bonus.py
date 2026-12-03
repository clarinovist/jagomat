"""Target harian dan bonus XP Latihan Harian (keputusan Pemilik 2 Des 2026, menggantikan "tanpa target/bonus" 30 Nov).

- Target = jumlah sesi Latihan Harian yang SELESAI per hari WIB: 1 untuk anak gratis, 3 untuk anak tanpa batas
  (langganan, murid les, atau paket kelas lunas), diambil dari `akses_harian.akses`.
- Bonus +50 XP dicatat sekali per anak per tanggal WIB di tabel aditif lazy `harian_bonus_target` di DB belajar
  (pola `ulangi_salah`/`lencana_anak`): `schema.py` dan tabel `harian_*` tidak berubah, sidik kontrak recovery tetap.
- Append-only: `INSERT OR IGNORE`, tanpa UPDATE. XP tidak pernah turun bila status akses anak berubah.
- Tulis HANYA di dalam transaksi `BEGIN IMMEDIATE` pemanggil (`harian_http._post_jawab`), hanya bila `xp_level.aktif()`.
  Galat SQLite pada pemasangan/insert dicatat log dan ditelan untuk bonus saja (savepoint), jawaban tetap tersimpan.
- Bacaan gagal-diam: tabel absen atau galat baca = 0/tanpa kartu. `siswa_id` selalu dari sesi server pemanggil.
  Sesi Ulangi soal salah tidak dihitung ke target.
"""
from __future__ import annotations

import html
import logging
import sqlite3

import design_tokens as T
import harian_waktu

_log = logging.getLogger(__name__)

TARGET_GRATIS = 1
TARGET_TANPA_BATAS = 3
BONUS_XP = 50
NAMA_TABEL = "harian_bonus_target"
DDL = (
    "CREATE TABLE IF NOT EXISTS harian_bonus_target (\n"
    "    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    tanggal TEXT NOT NULL,\n"
    "    target INTEGER NOT NULL,\n"
    "    xp INTEGER NOT NULL,\n"
    "    dicatat_epoch INTEGER NOT NULL,\n"
    "    PRIMARY KEY (siswa_id, tanggal)\n"
    ")",
)


def ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (NAMA_TABEL,)).fetchone() is not None


def _pasang(kon) -> None:
    for ddl in DDL:
        kon.execute(ddl)


def _wajib_transaksi(kon) -> None:
    if not kon.in_transaction:
        raise RuntimeError("pencatatan bonus XP wajib di dalam transaksi (BEGIN IMMEDIATE)")


def target(kon, siswa_id: int, sekarang) -> int:
    """Target sesi selesai hari ini dari status akses anak (gratis 1, tanpa batas 3)."""
    import akses_harian
    return (TARGET_TANPA_BATAS
            if akses_harian.akses(kon, siswa_id, harian_waktu.kini_baku(sekarang)).tanpa_batas
            else TARGET_GRATIS)


def selesai_hari_ini(kon, siswa_id: int, sekarang) -> int:
    """Jumlah sesi Latihan Harian SELESAI milik anak itu pada hari WIB `sekarang` (Ulangi tidak dihitung)."""
    awal, akhir = harian_waktu.batas_hari_wib(sekarang)
    return int(kon.execute(
        "SELECT COUNT(*) FROM harian_sesi WHERE siswa_id = ? AND status = 'selesai' "
        "AND selesai_epoch >= ? AND selesai_epoch < ?", (siswa_id, awal, akhir)).fetchone()[0])


def catat_bila_tercapai(kon, siswa_id: int, sekarang) -> bool:
    """Catat bonus sekali bila target hari itu tercapai dan sakelar XP hidup; True hanya bila baris baru dibuat.

    Dipanggil di dalam transaksi jawab yang sama, setelah `hs.jawab` mengembalikan `selesai=True`.
    Galat SQLite pada pemasangan/insert ditelan (savepoint) supaya jawaban tetap tersimpan.
    """
    import xp_level
    _wajib_transaksi(kon)
    if not xp_level.aktif():
        return False
    try:
        target_hari = target(kon, siswa_id, sekarang)
        if selesai_hari_ini(kon, siswa_id, sekarang) < target_hari:
            return False
    except sqlite3.Error as galat:
        _log.warning("target bonus XP dilewati: %s", type(galat).__name__)
        return False
    dibuat = False
    try:
        kon.execute("SAVEPOINT xp_bonus_catat")
        dibuat = True
        if not ada(kon):
            _pasang(kon)
        kursor = kon.execute(
            "INSERT OR IGNORE INTO harian_bonus_target (siswa_id, tanggal, target, xp, dicatat_epoch) "
            "VALUES (?, ?, ?, ?, ?)",
            (siswa_id, harian_waktu.tanggal_wib(sekarang), target_hari, BONUS_XP, int(sekarang)))
        baru = kursor.rowcount == 1
        kon.execute("RELEASE SAVEPOINT xp_bonus_catat")
    except sqlite3.Error as galat:
        _log.warning("penulisan bonus XP dilewati: %s", type(galat).__name__)
        if dibuat:
            kon.execute("ROLLBACK TO SAVEPOINT xp_bonus_catat")
            kon.execute("RELEASE SAVEPOINT xp_bonus_catat")
        return False
    return baru


def jumlah_xp(kon, siswa_id: int) -> int:
    """Total bonus XP tersimpan anak ini; tabel absen/galat baca = 0."""
    try:
        if not ada(kon):
            return 0
        return int(kon.execute(
            "SELECT COALESCE(SUM(xp), 0) FROM harian_bonus_target WHERE siswa_id = ?",
            (siswa_id,)).fetchone()[0])
    except sqlite3.Error as galat:
        _log.warning("bacaan bonus XP dilewati: %s", type(galat).__name__)
        return 0


def kartu_beranda(kon, siswa_id: int, sekarang) -> str:
    """Kartu "Target hari ini N/T" di beranda anak tanpa les; "" bila sakelar mati/galat baca. Hanya membaca."""
    import xp_level
    if not xp_level.aktif():
        return ""
    try:
        target_hari = target(kon, siswa_id, sekarang)
        selesai = selesai_hari_ini(kon, siswa_id, sekarang)
    except sqlite3.Error as galat:
        _log.warning("kartu target harian dilewati: %s", type(galat).__name__)
        return ""
    sisa = target_hari - selesai
    if sisa <= 0:
        isi = f"Target hari ini tercapai! +{BONUS_XP} XP bonus."
    elif sisa == 1:
        isi = f"Satu sesi lagi, dapat {BONUS_XP} XP bonus!"
    else:
        isi = f"{sisa} sesi lagi, dapat {BONUS_XP} XP bonus!"
    return ('<section class="murid-latihan-lain-st" aria-labelledby="judul-target-harian" style="margin-block-end: 1rem">'
            f'<div class="st-kartu" style="border-color:{T.AKSEN_MURID_UTAMA}">'
            f'<h2 id="judul-target-harian" style="color:{T.AKSEN_TEAL_TUA}">Target Latihan Harian hari ini</h2>'
            f'<p style="color:{T.TEKS_JUDUL}"><strong>Target hari ini {selesai}/{target_hari}</strong></p>'
            f'<p style="color:{T.TEKS_SUBTLE}">{html.escape(isi)}</p>'
            '</div></section>')


def hapus_siswa(kon, siswa_ids) -> None:
    """Penghapusan akun keluarga: buang baris bonus anak-anak ini saja. Tabel belum ada = tanpa efek."""
    ids = list(siswa_ids)
    if not ids or not ada(kon):
        return
    q = ",".join("?" for _ in ids)
    kon.execute("DELETE FROM harian_bonus_target WHERE siswa_id IN (%s)" % q, ids)
