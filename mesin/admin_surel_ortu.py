"""Pantauan email orang tua untuk admin: pembaca baca-saja atas `surel-ortu.db`.

Berkas DB tidak pernah dibuat di sini. DB belum ada = semua nol; DB tak terbaca = `GalatSurelOrtu`, supaya admin
tidak melihat nol palsu. Alamat email, token, `id_akun`, kolom `data`, `kunci`, dan nomor lengkap tidak masuk hasil:
`id_akun` hanya dipakai sementara untuk mencari nomor (lalu disamarkan) dan anak di DB belajar.
"""
from __future__ import annotations

import logging
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import akun_ortu_store as ortu
import database
import surel_ortu_batas as batas
import surel_ortu_dasar as d
import surel_resend
from admin_anak_pages import samar_wa

_log = logging.getLogger(__name__)

JENIS_SANDI = "sandi"  # literal lokal: tidak bergantung pada konstanta yang ditambahkan di `surel_ortu_dasar`
LABEL_JENIS = (
    (d.JENIS_KONFIRMASI, "Konfirmasi"), (JENIS_SANDI, "Ganti sandi"), (d.JENIS_TAGIHAN, "Tagihan"),
    (d.JENIS_BUKTI_SETUJU, "Bukti diterima"), (d.JENIS_BUKTI_TOLAK, "Bukti ditolak"),
    (d.JENIS_SEGERA_HABIS, "Paket hampir habis"), (d.JENIS_HABIS, "Paket habis"),
    (d.JENIS_PENGGANTI, "Guru pengganti"), (d.JENIS_GURU_BARU, "Guru baru"),
    (d.JENIS_KELOMPOK, "Kelompok baru"), (d.JENIS_CATATAN, "Catatan les"),
)
LABEL_LAINNYA = "Lainnya"
BARIS_AKUN_MAKS = 20
_GALAT_BELAJAR = (sqlite3.Error, OSError, ValueError)

_SQL_TERKIRIM = "SELECT jenis, COUNT(*) FROM kiriman WHERE status = ? AND selesai > ? GROUP BY jenis"
_SQL_ANTRE = "SELECT jenis, COUNT(*) FROM kiriman WHERE status = ? GROUP BY jenis"
_SQL_GAGAL = ("SELECT jenis, COUNT(*), SUM(selesai > ?) FROM kiriman WHERE status = ? AND selesai > ? "
              "GROUP BY jenis")
_SQL_ALAMAT = "SELECT status, COUNT(*) FROM alamat GROUP BY status"
_SQL_BELUM_KONFIRMASI = (
    "SELECT a.id_akun, MAX(k.selesai) AS terkirim FROM alamat a JOIN kiriman k ON k.id_akun = a.id_akun "
    "WHERE a.status = ? AND k.jenis = ? AND k.status = ? GROUP BY a.id_akun HAVING MAX(k.selesai) < ? "
    "ORDER BY terkirim, a.id_akun")
_SQL_AKUN_GAGAL = ("SELECT id_akun, MAX(selesai) AS gagal FROM kiriman WHERE status = ? AND selesai > ? "
                   "GROUP BY id_akun ORDER BY gagal DESC, id_akun")


@dataclass(frozen=True)
class Angka:
    """Hitungan saja. `terkirim*` = 24 jam bergulir; `gagal_per_jenis` = 7 hari, pasangan (label, jumlah)."""

    terkirim: int = 0
    terkirim_konfirmasi: int = 0
    terkirim_sandi: int = 0
    batas: int = batas.BATAS_BAWAAN
    batas_konfirmasi: int = 0
    batas_sandi: int = 0
    antre: int = 0
    antre_konfirmasi: int = 0
    antre_sandi: int = 0
    gagal_sehari: int = 0
    gagal_per_jenis: Tuple[Tuple[str, int], ...] = ()
    alamat_aktif: int = 0
    alamat_menunggu: int = 0
    alamat_berhenti: int = 0

    @property
    def gagal_pekan(self) -> int:
        return sum(jumlah for _label, jumlah in self.gagal_per_jenis)

    @property
    def alamat_tersimpan(self) -> int:
        return self.alamat_aktif + self.alamat_menunggu + self.alamat_berhenti

    @property
    def jatah_habis(self) -> bool:
        """Jatah total habis, atau jatah konfirmasi/ganti sandi habis dan masih ada antrean jenis itu."""
        return (self.terkirim >= self.batas
                or (self.antre_konfirmasi > 0 and self.terkirim_konfirmasi >= self.batas_konfirmasi)
                or (self.antre_sandi > 0 and self.terkirim_sandi >= self.batas_sandi))


@dataclass(frozen=True)
class AkunBaris:
    """`nomor_samar` kosong = tidak diketahui; `siswa_id` None = belum tersambung ke anak."""

    nomor_samar: str
    waktu: str
    siswa_id: Optional[int]


@dataclass(frozen=True)
class DaftarAkun:
    baris: Tuple[AkunBaris, ...] = ()
    total: int = 0


@dataclass(frozen=True)
class Pantauan:
    """`angka` None = DB email belum terbaca; `kontak_terbaca` False = nomor dan anak belum terbaca."""

    kunci_terpasang: bool
    angka: Optional[Angka]
    belum_konfirmasi: DaftarAkun = DaftarAkun()
    gagal_dikirim: DaftarAkun = DaftarAkun()
    kontak_terbaca: bool = True


def kunci_terpasang() -> bool:
    return bool(os.environ.get(surel_resend.ENV_KUNCI, "").strip())


# ── Angka ───────────────────────────────────────────────────────────────


def _per_jenis(kon, sql: str, argumen: tuple) -> dict:
    return {baris[0]: baris[1] for baris in kon.execute(sql, argumen)}


def _gagal(kon, waktu: str) -> Tuple[int, Tuple[Tuple[str, int], ...]]:
    """(gagal 24 jam, rincian 7 hari per label). Jenis tak dikenal digabung sebagai "Lainnya"."""
    baris = kon.execute(_SQL_GAGAL, (d.geser(waktu, jam=-24), d.KIRIM_GAGAL, d.geser(waktu, hari=-7))).fetchall()
    dikenal = dict(LABEL_JENIS)
    per_label: dict = {}
    for jenis, jumlah, _sehari in baris:
        label = dikenal.get(jenis, LABEL_LAINNYA)
        per_label = {**per_label, label: per_label.get(label, 0) + jumlah}
    urutan = [label for _jenis, label in LABEL_JENIS] + [LABEL_LAINNYA]
    rincian = tuple((label, per_label[label]) for label in urutan if label in per_label)
    return sum(sehari or 0 for _jenis, _jumlah, sehari in baris), rincian


def _batas_saja() -> Angka:
    return Angka(batas=batas.harian(), batas_konfirmasi=batas.konfirmasi(), batas_sandi=batas.sandi())


def _angka(kon, waktu: str) -> Angka:
    terkirim = _per_jenis(kon, _SQL_TERKIRIM, (d.KIRIM_TERKIRIM, d.geser(waktu, jam=-24)))
    antre = _per_jenis(kon, _SQL_ANTRE, (d.KIRIM_ANTRE,))
    alamat = _per_jenis(kon, _SQL_ALAMAT, ())
    gagal_sehari, gagal_per_jenis = _gagal(kon, waktu)
    return Angka(
        terkirim=sum(terkirim.values()), terkirim_konfirmasi=terkirim.get(d.JENIS_KONFIRMASI, 0),
        terkirim_sandi=terkirim.get(JENIS_SANDI, 0), batas=batas.harian(), batas_konfirmasi=batas.konfirmasi(),
        batas_sandi=batas.sandi(), antre=sum(antre.values()), antre_konfirmasi=antre.get(d.JENIS_KONFIRMASI, 0),
        antre_sandi=antre.get(JENIS_SANDI, 0), gagal_sehari=gagal_sehari, gagal_per_jenis=gagal_per_jenis,
        alamat_aktif=alamat.get(d.STATUS_AKTIF, 0), alamat_menunggu=alamat.get(d.STATUS_MENUNGGU, 0),
        alamat_berhenti=alamat.get(d.STATUS_BERHENTI, 0))


def baca_angka(sekarang, *, path=None) -> Angka:
    """Hitungan tanpa menyentuh DB belajar; `GalatSurelOrtu` bila DB email tidak terbaca."""
    with d.buka_baca(path) as kon:
        return _batas_saja() if kon is None else _angka(kon, d.ke_baku(sekarang))


# ── Daftar akun ─────────────────────────────────────────────────────────


def _mentah(kon, waktu: str) -> Tuple[list, list]:
    """(id_akun, waktu) untuk yang belum konfirmasi > 24 jam dan yang gagal 7 hari; hanya dipakai di modul ini."""
    belum = kon.execute(_SQL_BELUM_KONFIRMASI, (
        d.STATUS_MENUNGGU, d.JENIS_KONFIRMASI, d.KIRIM_TERKIRIM, d.geser(waktu, jam=-24))).fetchall()
    gagal = kon.execute(_SQL_AKUN_GAGAL, (d.KIRIM_GAGAL, d.geser(waktu, hari=-7))).fetchall()
    return belum, gagal


def _kontak(kon, id_akun: str) -> Tuple[str, Optional[int]]:
    """(nomor samar, id anak pertama) untuk satu akun."""
    nomor = ortu.nomor_dari(kon, id_akun)
    anak = ortu.anak_dari(kon, id_akun)
    return (samar_wa(nomor) if nomor else ""), (anak[0] if anak else None)


def _kontak_banyak(daftar_id: Sequence[str]) -> Tuple[dict, bool]:
    """({id_akun: (nomor samar, anak)}, terbaca). DB belajar tidak pernah dibuat dari sini."""
    if not daftar_id:
        return {}, True
    if not Path(database.BAWAAN).exists():
        return {}, False
    try:
        with database.buka() as kon:
            return {id_akun: _kontak(kon, id_akun) for id_akun in daftar_id}, True
    except _GALAT_BELAJAR as galat:
        _log.warning("pantauan email, kontak tidak terbaca: %s", type(galat).__name__)
        return {}, False


def _daftar(mentah: list, kontak: dict) -> DaftarAkun:
    baris: List[AkunBaris] = []
    for id_akun, waktu in mentah[:BARIS_AKUN_MAKS]:
        nomor, siswa_id = kontak.get(id_akun, ("", None))
        baris.append(AkunBaris(nomor, waktu, siswa_id))
    return DaftarAkun(tuple(baris), len(mentah))


def baca(sekarang, *, path=None) -> Pantauan:
    """Seluruh isi halaman pantauan. DB email tak terbaca = `angka` None, bukan nol."""
    waktu = d.ke_baku(sekarang)
    try:
        with d.buka_baca(path) as kon:
            angka = _batas_saja() if kon is None else _angka(kon, waktu)
            belum, gagal = ([], []) if kon is None else _mentah(kon, waktu)
    except d.GalatSurelOrtu as galat:
        _log.warning("pantauan email tidak terbaca: %s", type(galat).__name__)
        return Pantauan(kunci_terpasang(), None)
    tampil = dict.fromkeys(id_akun for id_akun, _waktu in belum[:BARIS_AKUN_MAKS] + gagal[:BARIS_AKUN_MAKS])
    kontak, terbaca = _kontak_banyak(tuple(tampil))
    return Pantauan(kunci_terpasang(), angka, _daftar(belum, kontak), _daftar(gagal, kontak), terbaca)
