"""Retensi bukti transfer Paket Lomba: hapus berkas 30 hari sesudah keputusan, lalu tandai di `lombapaket_bukti_hapus`.

Aturan dan jalurnya sama dengan `harian_bukti_retensi` (dipanggil `pesanan_retensi.main`, DB belajar yang sama, subfolder
`lomba/`): berkas dihapus dulu baru ditandai, bukti menunggu tidak pernah dihapus, folder hilang = gagal tanpa menandai,
tanpa sapuan yatim, dan ringkasan hanya angka.
"""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Optional

import bukti_berkas
import database
import harian_bukti_retensi as harian
import lomba_paket_berkas as berkas
import lomba_paket_dasar as dasar
import pesanan_dasar as d
import pesanan_retensi as pr

_TABEL_WAJIB = frozenset({"lombapaket_bukti", "lombapaket_verifikasi", "lombapaket_bukti_hapus"})


def _pilih_kedaluwarsa(kon, batas: str, bukti_id: Optional[int] = None) -> tuple:
    baris = kon.execute(
        "SELECT b.id,b.order_id,b.berkas FROM lombapaket_bukti b "
        "WHERE NOT EXISTS(SELECT 1 FROM lombapaket_bukti_hapus x WHERE x.bukti_id=b.id) "
        "AND EXISTS(SELECT 1 FROM lombapaket_verifikasi v WHERE v.order_id=b.order_id "
        "AND v.bukti_hingga_id>=b.id AND v.dibuat<=?) AND (? IS NULL OR b.id=?) ORDER BY b.id",
        (batas, bukti_id, bukti_id))
    return tuple({"bukti_id": b["id"], "order_id": b["order_id"], "berkas": b["berkas"]} for b in baris)


def tandai_dihapus(kon, bukti_id, sekarang, hari: int = harian.HARI_RETENSI_BUKTI) -> dict:
    """Tandai satu bukti terhapus; idempoten. Belum cukup umur = BeliKonflik, id asing = PesananTidakDitemukan."""
    d.periksa_koneksi(kon)
    d.periksa_bilangan(bukti_id, "bukti_id")
    batas, kini = harian._batas_retensi(sekarang, hari), d.waktu_baku(sekarang)
    with d.tulis(kon):
        if kon.execute("SELECT 1 FROM lombapaket_bukti WHERE id=?", (bukti_id,)).fetchone() is None:
            raise d.PesananTidakDitemukan()
        if kon.execute("SELECT 1 FROM lombapaket_bukti_hapus WHERE bukti_id=?", (bukti_id,)).fetchone():
            return {"bukti_id": bukti_id, "baru": False}
        if not _pilih_kedaluwarsa(kon, batas, bukti_id):
            raise dasar.BeliKonflik("bukti belum kedaluwarsa")
        kon.execute("INSERT INTO lombapaket_bukti_hapus(bukti_id,dihapus) VALUES(?,?)", (bukti_id, kini))
    return {"bukti_id": bukti_id, "baru": True}


def sapu(kon, folder, sekarang, *, hari: int = harian.HARI_RETENSI_BUKTI) -> pr.HasilSapu:
    """Satu sapuan; `folder` = folder bukti INDUK. Idempoten."""
    d.periksa_koneksi(kon)
    sub = Path(folder) / berkas.SUBFOLDER
    kedaluwarsa = _pilih_kedaluwarsa(kon, harian._batas_retensi(sekarang, hari))
    if not sub.is_dir():
        return pr.HasilSapu(gagal=len(kedaluwarsa))
    hasil = pr.HasilSapu()
    for bukti in kedaluwarsa:
        hasil = pr._tambah(hasil, **pr._sapu_satu(kon, sub, bukti, sekarang, hari, tandai=tandai_dihapus))
    return pr._tambah(hasil, sementara_dibersihkan=pr._bersihkan_sementara(sub, sekarang))


def _siap(path: Path) -> bool:
    if not path.is_file():
        return False
    with closing(sqlite3.connect("%s?mode=ro" % path.resolve().as_uri(), uri=True)) as baca:
        ada = {b[0] for b in baca.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return _TABEL_WAJIB <= ada


def sapu_dari_jalur(opsi_belajar: Optional[str], path_admin: Path, folder, sekarang: str) -> Optional[pr.HasilSapu]:
    """Sapuan untuk CLI; None bila DB belajar tidak ada atau belum punya tabelnya. DB terkunci/rusak = gagal 1."""
    path = harian.jalur_belajar(opsi_belajar, path_admin)
    try:
        if not _siap(path):
            return None
        with database.buka(path) as kon:
            return sapu(kon, folder, sekarang)
    except (sqlite3.Error, OSError, d.PesananError, bukti_berkas.BuktiBerkasError):
        return pr.HasilSapu(gagal=1)


def ringkasan(hasil: pr.HasilSapu) -> str:
    return ("Sapu retensi Paket Lomba selesai: %d bukti ditandai, %d berkas dihapus, %d berkas sudah hilang, "
            "%d gagal (dicoba lagi pada sapu berikutnya), %d sisa sementara dibuang."
            % (hasil.ditandai, hasil.berkas_dihapus, hasil.berkas_sudah_hilang, hasil.gagal, hasil.sementara_dibersihkan))
