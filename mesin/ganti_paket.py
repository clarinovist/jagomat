"""Ganti paket berstatus (Fase 6 sisa mockup, keputusan Pemilik K-E 29 Nov 2026).

Orang tua menekan "Ganti ke Mini Class" / "Jeda" / "Berhenti" -> permintaan tercatat (append-only di jadwal-private.db)
lalu WhatsApp admin terbuka seperti sebelumnya. Selama permintaan TERBUKA: halaman orang tua menampilkan "Diproses" dan
"Tagihan paket berikut: Ditahan", dan server MENOLAK pembuatan tagihan Paket Belajar baru serta unggah bukti bayar
untuk anak itu (`ditahan` dipanggil `kelas_murid_http` sebelum store). Admin menutup permintaan sekali (selesai/batal)
dari halaman Penempatan Murid; setelah itu tagihan yang sesuai bisa terbit lagi. Satu permintaan terbuka per
(akun, anak): permintaan baru saat masih terbuka = tidak menulis apa pun (idempoten). Gagal baca = TIDAK ditahan
(fail-open terhadap pembayaran yang sudah berjalan, dicatat di log) supaya galat berkas tidak mengunci pembayaran.
Modul sengaja bukan berkas `*store*`.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

import auth
import jadwal_dasar as jd
import jadwal_private_dasar as dsr

_log = logging.getLogger(__name__)
TABEL = "ganti_paket_permintaan"
TUJUAN_SAH = ("mini", "jeda", "berhenti")
PUTUSAN_SAH = ("selesai", "batal")
LABEL_TUJUAN = {"mini": "Ganti ke Mini Class", "jeda": "Jeda les", "berhenti": "Berhenti les"}
GANTI_PAKET_AKTIF = True
_SQL_TERBUKA = ("SELECT m.id, m.akun_id, m.siswa_id, m.tujuan, m.alasan, m.dibuat FROM ganti_paket_permintaan m "
                "LEFT JOIN ganti_paket_putusan p ON p.permintaan_id = m.id WHERE p.id IS NULL")


@dataclass(frozen=True)
class Permintaan:
    id: int
    akun_id: str
    siswa_id: int
    tujuan: str
    alasan: Optional[str]
    dibuat: str

    @property
    def label(self) -> str:
        return LABEL_TUJUAN.get(self.tujuan, self.tujuan)


def aktif() -> bool:
    if GANTI_PAKET_AKTIF is not True:
        return False
    import pengaturan_les
    return pengaturan_les.nilai("ganti_paket_status_aktif") is True


def _dari(b) -> Permintaan:
    return Permintaan(int(b["id"]), b["akun_id"], int(b["siswa_id"]), b["tujuan"], b["alasan"], b["dibuat"])


def catat(akun_id: str, siswa_id: int, tujuan: str, alasan: Optional[str], kini: str, *, path=None) -> bool:
    """Catat permintaan; False (tanpa tulis) bila anak ini sudah punya permintaan terbuka."""
    if not auth.id_akun_sah(akun_id) or type(siswa_id) is not int or siswa_id < 1 or tujuan not in TUJUAN_SAH:
        raise jd.JadwalTidakSah("permintaan tidak sah")
    if alasan is not None and (type(alasan) is not str or not 1 <= len(alasan) <= 40):
        raise jd.JadwalTidakSah("permintaan tidak sah")
    with dsr.dengan_tulis(path, buat=True) as kon:
        if kon.execute(_SQL_TERBUKA + " AND m.akun_id=? AND m.siswa_id=?", (akun_id, siswa_id)).fetchone() is not None:
            return False
        kon.execute("INSERT INTO ganti_paket_permintaan (akun_id, siswa_id, tujuan, alasan, dibuat) VALUES (?,?,?,?,?)",
                    (akun_id, siswa_id, tujuan, alasan, kini))
        return True


def _baca(path, fungsi, kosong):
    def _f(kon):
        return kosong if not dsr.ada_tabel(kon, TABEL) else fungsi(kon)
    return dsr.dengan_baca(path, _f, kosong)


def terbuka_anak(akun_id: str, siswa_id: int, *, path=None) -> Optional[Permintaan]:
    return _baca(path, lambda kon: next((_dari(b) for b in kon.execute(
        _SQL_TERBUKA + " AND m.akun_id=? AND m.siswa_id=? ORDER BY m.id DESC LIMIT 1", (akun_id, siswa_id))), None),
        None)


def terbuka_semua(*, path=None) -> List[Permintaan]:
    return _baca(path, lambda kon: [_dari(b) for b in kon.execute(_SQL_TERBUKA + " ORDER BY m.dibuat, m.id")], [])


def ditahan(akun_id: str, siswa_id: int, *, path=None) -> bool:
    """True bila tagihan/pembayaran Paket Belajar anak ini sedang DITAHAN (sakelar hidup + permintaan terbuka)."""
    if not aktif():
        return False
    try:
        return terbuka_anak(akun_id, siswa_id, path=path) is not None
    except (dsr.GalatJadwalPrivate, OSError) as galat:
        _log.warning("permintaan ganti paket tidak terbaca: %s", type(galat).__name__)
        return False


def tutup(permintaan_id: int, putusan: str, *, oleh: str, kini: str, path=None) -> None:
    if type(permintaan_id) is not int or permintaan_id < 1 or putusan not in PUTUSAN_SAH:
        raise jd.JadwalTidakSah("putusan tidak sah")
    if type(oleh) is not str or not 1 <= len(oleh) <= 64:
        raise jd.JadwalTidakSah("pelaku tidak sah")
    with dsr.dengan_tulis(path) as kon:
        if kon.execute(_SQL_TERBUKA + " AND m.id=?", (permintaan_id,)).fetchone() is None:
            raise jd.JadwalTidakDitemukan()
        kon.execute("INSERT INTO ganti_paket_putusan (permintaan_id, putusan, oleh, dibuat) VALUES (?,?,?,?)",
                    (permintaan_id, putusan, oleh, kini))
