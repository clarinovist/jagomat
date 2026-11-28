"""Penyimpanan antrean periksa guru (D2a): tabel `tinjauan_tugas` di guru-catatan.db, append-only.

Versi terbaru per (sesi, nomor soal) yang menang. Penanda selesai diperiksa = baris nomor 0 (bahas=1) dan hanya
ditulis sekali. Tulis yang identik dengan versi terkini tidak menambah baris. Tabel dipasang lazy oleh `simpan`
(`catatan.pasang_tambahan`); pembaca tanpa tabel mendapat hasil kosong dan tidak membuat berkas.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Set, Tuple

import auth
import guru_catatan_dasar as catatan
import guru_periksa_aturan as aturan
import guru_pertemuan_aturan as pertemuan

_SQL_SISIPKAN = ("INSERT INTO tinjauan_tugas (sesi_id, siswa_id, guru_akun, soal_ke, bahas_di_kelas, komentar, dibuat) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)")
_SQL_TERKINI = ("SELECT soal_ke, bahas_di_kelas, komentar FROM tinjauan_tugas WHERE id IN "
                "(SELECT MAX(id) FROM tinjauan_tugas WHERE sesi_id = ? GROUP BY soal_ke)")
_SQL_SELESAI = ("SELECT DISTINCT sesi_id FROM tinjauan_tugas WHERE soal_ke = ? AND bahas_di_kelas = 1 "
                "AND sesi_id IN ({tanda})")
_SQL_TAUTAN = ("SELECT sesi_id, pertemuan_ref, mulai, pertemuan_ke, tenggat FROM tugas_pertemuan "
               "WHERE sesi_id IN ({tanda})")


def _ids_sah(sesi_ids: Iterable[int]) -> List[int]:
    """ID sesi bilangan bulat murni, tanpa duplikat dan terurut. ID tak sah = ValueError sebelum baca."""
    hasil = set()
    for sesi_id in sesi_ids:
        if type(sesi_id) is not int or sesi_id < 1:
            raise ValueError("ID sesi tidak sah.")
        hasil.add(sesi_id)
    return sorted(hasil)


def _periksa_tulis(sesi_id, siswa_id, guru_akun, dibuat) -> None:
    _ids_sah([sesi_id])
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("ID siswa tidak sah.")
    if not auth.id_akun_sah(guru_akun):
        raise ValueError("ID akun guru tidak sah.")
    if not pertemuan.waktu_sah(dibuat):
        raise ValueError("Waktu pencatatan tidak sah.")


def _terkini_di(kon, sesi_id: int) -> Dict[int, Tuple[bool, str]]:
    return {soal_ke: (bool(bahas), komentar)
            for soal_ke, bahas, komentar in kon.execute(_SQL_TERKINI, (sesi_id,)).fetchall()}


def _sisipkan_yang_beda(kon, *, sesi_id: int, siswa_id: int, guru_akun: str, baris, dibuat: str) -> int:
    """Tulis baris yang beda dari versi terkini. Mengembalikan jumlah baris yang ditambahkan."""
    lama = _terkini_di(kon, sesi_id)
    tertulis = 0
    for nomor, bahas, komentar in baris:
        if lama.get(nomor) == (bahas, komentar):
            continue
        kon.execute(_SQL_SISIPKAN, (sesi_id, siswa_id, guru_akun, nomor, int(bahas), komentar, dibuat))
        tertulis += 1
    return tertulis


def simpan(*, sesi_id: int, siswa_id: int, guru_akun: str, soal, selesai: bool, dibuat: str, path=None) -> int:
    """Simpan tanda bahas dan komentar per soal; `selesai` menambah penanda selesai diperiksa (sekali).

    `soal`: daftar {"nomor", "bahas", "komentar"}. Semua divalidasi sebelum berkas disentuh. Mengembalikan jumlah
    baris yang ditambahkan (0 bila identik dengan versi terkini).
    """
    _periksa_tulis(sesi_id, siswa_id, guru_akun, dibuat)
    if type(selesai) is not bool:
        raise ValueError("Penanda selesai harus bool.")
    baris = list(aturan.bentuk_soal(soal))
    if selesai:
        baris.append((aturan.NOMOR_PENANDA_SELESAI, True, ""))

    def _tulis(kon) -> int:
        catatan.pasang_tambahan(kon)
        return _sisipkan_yang_beda(kon, sesi_id=sesi_id, siswa_id=siswa_id, guru_akun=guru_akun, baris=baris,
                                   dibuat=dibuat)
    return catatan.tulis(_tulis, path=path)


# --- baca (tanpa membuat berkas) ---------------------------------------------------------------

def _dengan_tabel(kon, fungsi, kosong):
    """Tabel tinjauan belum ada (berkas lama) = hasil kosong."""
    if not catatan.ada_tabel(kon, catatan.NAMA_TABEL_TINJAUAN):
        return kosong
    return fungsi(kon)


def terkini(sesi_id: int, *, path=None) -> Dict[int, dict]:
    """Versi terkini per nomor soal, tanpa penanda selesai: `{nomor: {"bahas", "komentar"}}`."""
    _ids_sah([sesi_id])
    mentah = catatan.baca(lambda kon: _dengan_tabel(kon, lambda k: _terkini_di(k, sesi_id), {}), {}, path=path)
    return {nomor: {"bahas": bahas, "komentar": komentar}
            for nomor, (bahas, komentar) in sorted(mentah.items()) if nomor >= 1}


def sudah_selesai_bulk(sesi_ids: Iterable[int], *, path=None) -> Set[int]:
    """Sesi (dari daftar) yang sudah ditandai selesai diperiksa."""
    ids = _ids_sah(sesi_ids)
    if not ids:
        return set()
    tanda = ",".join("?" * len(ids))

    def _baca_selesai(kon) -> Set[int]:
        return {baris[0] for baris in kon.execute(_SQL_SELESAI.format(tanda=tanda),
                                                  (aturan.NOMOR_PENANDA_SELESAI, *ids)).fetchall()}
    return catatan.baca(lambda kon: _dengan_tabel(kon, _baca_selesai, set()), set(), path=path)


def sudah_selesai(sesi_id: int, *, path=None) -> bool:
    return sesi_id in sudah_selesai_bulk([sesi_id], path=path)


def tautan_per_sesi(sesi_ids: Iterable[int], *, path=None) -> Dict[int, dict]:
    """Tautan tugas pertemuan per sesi: `{sesi_id: {pertemuan_ref, mulai, pertemuan_ke, tenggat}}`."""
    ids = _ids_sah(sesi_ids)
    if not ids:
        return {}
    tanda = ",".join("?" * len(ids))

    def _baca_tautan(kon) -> Dict[int, dict]:
        return {baris[0]: {"pertemuan_ref": baris[1], "mulai": baris[2], "pertemuan_ke": baris[3],
                           "tenggat": baris[4]}
                for baris in kon.execute(_SQL_TAUTAN.format(tanda=tanda), ids).fetchall()}
    return catatan.baca(_baca_tautan, {}, path=path)
