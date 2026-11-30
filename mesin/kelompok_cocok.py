"""Label "Cocok dengan Peta Kemampuan" di pilihan kelompok Mini (keputusan Pemilik 30 Nov 2026, P1).

Fokus kelompok DITENTUKAN SISTEM, tanpa isian admin:
- kelompok yang sudah mulai: topik jurnal pertemuan terakhir yang sudah lewat dan bertopik (bukan `lainnya`);
- belum ada jurnal: materi "perlu dilatih" pertama yang paling banyak di antara Peta terbit anggota
  (seri: urutan label pertama kali muncul menurut `cek_materi.URUTAN_MATERI_SEMUA`, lalu abjad);
- kelompok tanpa jurnal dan tanpa anggota ber-Peta: tanpa fokus, tanpa label (tidak pernah menebak).

Cocok = materi pertama "perlu dilatih" Peta terbit anak termasuk label fokus kelompok, DAN kelas anak berada di rentang
kelas anggota (bila kelas anggota dan anak diketahui). Hanya baca: jadwal (koneksi admin pemanggil), latihan.db (ro),
dan berkas jurnal pertemuan (ro). Galat baca apa pun = tanpa label; halaman pilih tetap utuh. Tanpa nama atau kontak.
"""
from __future__ import annotations

import logging
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, Optional, Sequence, Tuple

_log = logging.getLogger(__name__)


def label_topik(topik_id: str, kelas: Optional[int] = None) -> FrozenSet[str]:
    """Label materi yang setara dengan satu topik jurnal: nama materi blueprint (`materi_topik`) dan label awam topik
    (kosakata `perlu_dilatih` Peta 15 soal lama). `lainnya` / tak dikenal = kosong."""
    import cek_materi
    import guru_pertemuan_aturan
    import materi_topik
    import topik_awam
    if topik_id == guru_pertemuan_aturan.TOPIK_LAINNYA:
        return frozenset()
    hasil = {cek_materi.NAMA_MATERI[m] for m in materi_topik.materi_untuk_topik(topik_id, kelas)}
    try:
        hasil.add(topik_awam.nama(topik_id))
    except (KeyError, ValueError):
        pass
    return frozenset(hasil)


def _urutan_label(label: str) -> Tuple[int, str]:
    import cek_materi
    nama = [cek_materi.NAMA_MATERI[m] for m in cek_materi.URUTAN_MATERI_SEMUA]
    return (nama.index(label) if label in nama else len(nama), label)


def mayoritas(label_anggota: Iterable[Optional[str]]) -> Optional[str]:
    """Label terbanyak (None dilewati); seri = urutan materi baku lalu abjad. Tanpa label = None."""
    hitung = Counter(x for x in label_anggota if x)
    if not hitung:
        return None
    tertinggi = max(hitung.values())
    return min((x for x, n in hitung.items() if n == tertinggi), key=_urutan_label)


def _buka_belajar():
    import database
    path = Path(database.BAWAAN)
    if not path.exists():
        return None
    kon = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
    kon.execute("PRAGMA query_only = ON")
    return kon


def peta_pertama(siswa_ids: Iterable[int]) -> Dict[int, Optional[str]]:
    """{siswa_id: materi pertama "perlu dilatih" Peta terbit, atau None}. Galat/berkas tidak ada = semua None."""
    import peta_laporan_store
    ids = sorted({int(i) for i in siswa_ids})
    hasil: Dict[int, Optional[str]] = {i: None for i in ids}
    try:
        kon = _buka_belajar()
        if kon is None:
            return hasil
        with closing(kon):
            for sid in ids:
                try:
                    terbit = peta_laporan_store.terbit_terakhir(kon, sid)
                except ValueError:
                    continue
                daftar = list(terbit["isi"].get("perlu_dilatih") or []) if terbit else []
                hasil[sid] = daftar[0] if daftar else None
    except sqlite3.Error as galat:
        _log.warning("peta anggota tidak terbaca: %s", type(galat).__name__)
    return hasil


def _topik_jurnal_terakhir(kon_admin, kelompok_id: str, kini: str) -> Optional[str]:
    import guru_pertemuan_aturan
    import guru_pertemuan_dasar
    baris = kon_admin.execute(
        "SELECT ke, mulai FROM jadwal_pertemuan WHERE kelompok_id=? AND dibatalkan=0 AND mulai<? ORDER BY ke DESC",
        (kelompok_id, kini)).fetchall()
    for ke, mulai in baris:
        topik = guru_pertemuan_dasar.terkini(guru_pertemuan_aturan.kunci_pertemuan(kelompok_id, int(ke)), mulai)["topik"]
        if topik and topik != guru_pertemuan_aturan.TOPIK_LAINNYA:
            return topik
    return None


def _anggota(kon_admin, kelompok_id: str) -> Tuple[int, ...]:
    return tuple(int(r[0]) for r in kon_admin.execute(
        "SELECT o.siswa_id FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id WHERE p.kelompok_id=?",
        (kelompok_id,)))


def fokus(kon_admin, kelompok_id: str, kini: str,
          kelas: Optional[int] = None) -> Tuple[FrozenSet[str], Tuple[int, ...]]:
    """(label fokus, siswa_id anggota). Jurnal menang atas Peta anggota; tanpa data = label kosong."""
    anggota = _anggota(kon_admin, kelompok_id)
    topik = _topik_jurnal_terakhir(kon_admin, kelompok_id, kini)
    if topik is not None:
        return label_topik(topik, kelas), anggota
    pilihan = mayoritas(peta_pertama(anggota).values())
    return (frozenset() if pilihan is None else frozenset({pilihan})), anggota


def _kelas_masuk(kelas_anak: Optional[int], kelas_anggota: Sequence[Optional[int]]) -> bool:
    diketahui = [k for k in kelas_anggota if k is not None]
    if kelas_anak is None or not diketahui:
        return True
    return min(diketahui) <= kelas_anak <= max(diketahui)


def kelompok_cocok(kon_admin, siswa_id: int, kelompok_ids: Iterable[str], kini: str) -> FrozenSet[str]:
    """Id kelompok yang cocok dengan Peta anak ini. Anak tanpa Peta terbit / galat = kosong."""
    import guru_kelas
    ids = tuple(kelompok_ids)
    if not ids:
        return frozenset()
    try:
        materi_anak = peta_pertama([siswa_id]).get(int(siswa_id))
        if materi_anak is None:
            return frozenset()
        kelas_anak = guru_kelas.kelas_siswa([siswa_id]).get(int(siswa_id))
        hasil = set()
        for kid in ids:
            label, anggota = fokus(kon_admin, kid, kini, kelas_anak)
            if materi_anak not in label:
                continue
            kelas = guru_kelas.kelas_siswa(anggota)
            if _kelas_masuk(kelas_anak, [kelas[a] for a in anggota]):
                hasil.add(kid)
        return frozenset(hasil)
    except Exception as galat:  # noqa: BLE001 - label hanya penanda; galat apa pun = tanpa label, halaman tetap utuh
        _log.warning("label cocok Peta gagal: %s", type(galat).__name__)
        return frozenset()
