"""Pembaca tab Riwayat di Detail anak: saring jurnal admin yang merujuk satu anak.

Modul ini hanya MEMBACA lewat ``admin_store.daftar_riwayat`` (proyeksi jurnal yang sudah aman, tanpa payload
mentah) dan menyaring baris di Python: baris dianggap milik anak bila ``target_id``/``hasil_id`` menyebut id siswa (``student_<id>``) atau id akun
murid anak itu; id siswa polos hanya untuk target berjenis siswa. Nilai perubahan (field lama/baru) TIDAK pernah
dipakai, jadi angka kecil seperti 0/1/kelas tidak lagi menarik entri anak lain. Tidak ada berkas baru, tidak ada
migrasi, dan store tidak diubah.

Hasil dibatasi ``BATAS`` baris terbaru dan pemindaian dibatasi ``PINDAI_MAKS`` baris terbaru supaya halaman detail
tidak membaca seluruh jurnal. Bila jurnal belum siap dibaca, ``gagal`` diisi dan halaman menampilkan kotak galat
jujur, bukan daftar kosong yang menyesatkan.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from typing import Iterable, Mapping, Optional, Sequence, Tuple

import admin_store
import guru_kontak_jurnal
import nama_akun as nama_akun_mod

_log = logging.getLogger(__name__)

BATAS = 50
PINDAI_MAKS = 500
PER_HALAMAN = 100
_GALAT_BACA = (admin_store.StoreBelumSiap, OSError, ValueError)
LABEL_AKSI = {
    "student_level_update": "Ubah tingkat",
    "student_school_grade_update": "Ubah kelas sekolah",
    "student_delete": "Hapus anak",
    "student_login_create": "Buat login murid",
    "account_password_reset": "Setel ulang sandi",
    "account_session_revoke": "Keluarkan perangkat",
    "account_login_delete": "Hapus login",
    "registration_config_update": "Ubah pendaftaran mandiri",
}
LABEL_JEJAK_PIN = {"hapus_admin": "PIN tirai dihapus admin"}
LABEL_JEJAK_KONTAK = {"ubah": "Ubah nomor WA orang tua"}
_FORMAT_JEJAK = "%Y-%m-%dT%H:%M:%S"


@dataclass(frozen=True)
class BarisRiwayat:
    """Satu baris tab Riwayat: waktu epoch, kode tindakan, dan pelaku (sudah aman ditampilkan)."""

    waktu: int
    aksi: str
    oleh: str


@dataclass(frozen=True)
class HasilRiwayat:
    baris: Tuple[BarisRiwayat, ...]
    dipindai: int
    gagal: bool = False


def _rujukan(siswa_id: int, akun_ids: Iterable[str]) -> frozenset:
    """Teks target yang merujuk anak ini: ``student_<id>`` dan id akun muridnya (tanpa id siswa polos)."""
    teks = {"student_%d" % siswa_id}
    teks.update(str(x) for x in akun_ids if x)
    return frozenset(teks)


def _cocok(nilai, rujukan: frozenset, siswa_id: int, jenis_target) -> bool:
    if nilai in rujukan:
        return True
    # Id siswa polos hanya sah bila target entri memang berjenis siswa.
    return jenis_target == "student" and nilai == "%d" % siswa_id


def _merujuk(entri, rujukan: frozenset, siswa_id: int) -> bool:
    jenis = getattr(entri, "jenis_target", None)
    if _cocok(entri.target_id, rujukan, siswa_id, jenis):
        return True
    return bool(entri.hasil_id) and _cocok(entri.hasil_id, rujukan, siswa_id, jenis)


def _nama_aksi(kode: str) -> str:
    return LABEL_AKSI.get(kode, kode)


def _epoch_utc(teks) -> Optional[int]:
    try:
        return int(datetime.strptime(teks, _FORMAT_JEJAK).replace(tzinfo=timezone.utc).timestamp())
    except (TypeError, ValueError):
        return None


def _peta_nama(nama_akun: Optional[Mapping[str, str]]) -> Mapping[str, str]:
    """Peta id -> nama login; None = baca sekali sekarang (pemanggil yang memberi peta tidak membaca ulang)."""
    return nama_akun_mod.peta() if nama_akun is None else nama_akun


def gabung_jejak_pin(hasil: HasilRiwayat, jejak: Sequence[tuple], *,
                     nama_akun: Optional[Mapping[str, str]] = None) -> HasilRiwayat:
    """Gabungkan jejak PIN tirai (DB utama: (aksi, oleh, dibuat UTC)) ke riwayat jurnal; terbaru dulu, maks `BATAS`.

    Jurnal gagal dibaca tidak menyembunyikan jejak PIN yang terbaca: `gagal` tetap dibawa supaya halaman jujur.
    """
    nama = _peta_nama(nama_akun)
    tambahan = []
    for aksi, oleh, dibuat in jejak:
        waktu = _epoch_utc(dibuat)
        if waktu is None:
            continue
        tambahan.append(BarisRiwayat(waktu, LABEL_JEJAK_PIN.get(aksi, aksi), nama_akun_mod.nama(oleh, nama)))
    if not tambahan:
        return hasil
    semua = sorted(hasil.baris + tuple(tambahan), key=lambda b: b.waktu, reverse=True)[:BATAS]
    return HasilRiwayat(tuple(semua), hasil.dipindai, gagal=hasil.gagal)


def baca_jejak_kontak(id_akun_murid: Optional[str]):
    """Entri jurnal nomor WA orang tua milik akun murid anak; None bila jurnal tidak terbaca (galat sudah dicatat)."""
    if not id_akun_murid:
        return ()
    try:
        return guru_kontak_jurnal.daftar(id_akun=id_akun_murid, batas=BATAS)
    except (guru_kontak_jurnal.GalatJurnal, ValueError) as galat:
        _log.error("Jurnal nomor WA orang tua tidak terbaca: %s", type(galat.__cause__ or galat).__name__)
        return None


def gabung_jejak_kontak(hasil: HasilRiwayat, entri, *, nama_akun: Optional[Mapping[str, str]] = None) -> HasilRiwayat:
    """Gabungkan jurnal nomor WA orang tua (tanpa nomor) ke riwayat. `entri` None (jurnal tak terbaca) dilewati
    seperti jejak PIN: galat sudah dicatat di `baca_jejak_kontak`, dan riwayat admin tetap tampil apa adanya."""
    if entri is None:
        return hasil
    nama = _peta_nama(nama_akun)
    tambahan = tuple(
        BarisRiwayat(int(item.pada), LABEL_JEJAK_KONTAK.get(item.aksi, item.aksi),
                     nama_akun_mod.nama(item.oleh, nama))
        for item in entri
    )
    if not tambahan:
        return hasil
    semua = sorted(hasil.baris + tambahan, key=lambda b: b.waktu, reverse=True)[:BATAS]
    return HasilRiwayat(tuple(semua), hasil.dipindai, gagal=hasil.gagal)


def baca(path_admin, siswa_id: int, akun_ids: Iterable[str] = (), *,
         nama_akun: Optional[Mapping[str, str]] = None) -> HasilRiwayat:
    """Baris jurnal terbaru yang merujuk satu anak; maksimal `BATAS` baris dari `PINDAI_MAKS` terbaru."""
    rujukan = _rujukan(int(siswa_id), akun_ids)
    nama = _peta_nama(nama_akun)
    hasil = []
    dipindai = 0
    halaman = 1
    try:
        while dipindai < PINDAI_MAKS and len(hasil) < BATAS:
            daftar = admin_store.daftar_riwayat(path_admin, halaman=halaman, per_halaman=PER_HALAMAN)
            dipindai += len(daftar.item)
            for entri in daftar.item:
                if not _merujuk(entri, rujukan, int(siswa_id)):
                    continue
                hasil.append(BarisRiwayat(
                    int(entri.dibuat), _nama_aksi(entri.aksi),
                    nama_akun_mod.nama(entri.actor_id, nama),
                ))
                if len(hasil) >= BATAS:
                    break
            if halaman >= daftar.jumlah_halaman or not daftar.item:
                break
            halaman += 1
    except _GALAT_BACA:
        return HasilRiwayat((), dipindai, gagal=True)
    return HasilRiwayat(tuple(hasil), dipindai)
