"""Nama penghuni sel Ketersediaan Per guru (N1b): murid untuk sesi Private, nama kelompok untuk sesi Mini.

Dua bagian. `muat_nama` hanya membaca nama untuk id sesi yang sudah dibaca `kapasitas_baca`: nama kelompok dari basis
admin, lalu nama murid dari order dan basis belajar (baca-saja). `penghuni_pekan` murni: untuk setiap sel terisi pada
peta pekan, memberi nama sesi guru itu yang beririsan dengan sel, atau "Izin" bila guru izin pada tanggal itu. Sumbernya
peta yang sama dengan status terisi, jadi jumlah sel berlabel selalu sama dengan jumlah sel terisi.

Hanya untuk halaman admin. Nama tidak dicatat ke log dan tidak dipakai di tautan.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Dict, List, Mapping, Sequence, Set, Tuple

import admin_antrean_nama as antrean_nama
import admin_store
import jadwal_store as js
import kapasitas

_log = logging.getLogger(__name__)

LABEL_IZIN = "Izin"
LABEL_TERISI = "Terisi"
LABEL_KELOMPOK = "Kelompok Mini"
LABEL_MURID = "Murid"
UKURAN_POTONG = 400

Penghuni = Dict[Tuple[int, int], Dict[str, str]]


def _tanda(jumlah: int) -> str:
    return ",".join("?" * jumlah)


def _potong(nilai: Sequence) -> List[list]:
    return [list(nilai[i:i + UKURAN_POTONG]) for i in range(0, len(nilai), UKURAN_POTONG)]


def _kamus_dari_kueri(kon, kueri: str, ids: Set) -> Dict:
    """{kolom 1: kolom 2} untuk id yang diminta. `kueri` punya satu %s untuk daftar tanda tanya; dipotong agar muat."""
    hasil: Dict = {}
    for potong in _potong(sorted(ids)):
        baris = kon.execute(kueri % _tanda(len(potong)), potong).fetchall()
        hasil.update({b[0]: b[1] for b in baris})
    return hasil


def _nama_dari_admin(kon, sesi: Sequence[Mapping]) -> Tuple[Dict[str, str], Dict[str, int]]:
    kelompok = _kamus_dari_kueri(
        kon, "SELECT id, nama FROM jadwal_kelompok WHERE id IN (%s)",
        {s["kelompok_id"] for s in sesi if s.get("kelompok_id")})
    siswa = _kamus_dari_kueri(
        kon, "SELECT id, siswa_id FROM kelas_order WHERE id IN (%s)",
        {s["order_id"] for s in sesi if s.get("order_id")})
    return kelompok, siswa


def muat_nama(sesi: Sequence[Mapping]) -> Tuple[Dict[str, str], Dict[str, str]]:
    """({id kelompok: nama}, {order_id: nama murid}) untuk sesi yang diberi. Galat baca = kamus kosong; pemanggil
    lalu memakai label cadangan supaya sel terisi tetap berlabel."""
    if not sesi:
        return {}, {}
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            kelompok, siswa = _nama_dari_admin(kon, sesi)
    except Exception as galat:  # noqa: BLE001 - nama hanya tampilan; galat baca tidak boleh menjatuhkan halaman
        _log.warning("Nama penghuni Ketersediaan tidak terbaca (%s); memakai label cadangan", type(galat).__name__)
        return {}, {}
    murid = antrean_nama.nama_siswa(siswa.values())
    return kelompok, {oid: antrean_nama.nama_anak(murid, sid) for oid, sid in siswa.items()}


def _label_sesi(sesi: Mapping, kelompok: Mapping[str, str], murid: Mapping[str, str]) -> str:
    if sesi.get("kelompok_id"):
        return kelompok.get(sesi["kelompok_id"]) or LABEL_KELOMPOK
    return murid.get(sesi.get("order_id")) or LABEL_MURID


def _penghuni_guru(guru: str, tanggal: date, rentang: tuple, berinterval: Sequence[Tuple[Mapping, tuple]],
                   izin, kelompok, murid) -> str:
    if (guru, tanggal) in izin:
        return LABEL_IZIN
    namanya = [_label_sesi(s, kelompok, murid) for s, ada in berinterval
               if s["guru"] == guru and kapasitas._beririsan(rentang, ada)]
    return ", ".join(dict.fromkeys(namanya)) or LABEL_TERISI


def penghuni_pekan(peta_pekan: Mapping, sesi: Sequence[Mapping], izin, senin: date,
                   kelompok: Mapping[str, str], murid: Mapping[str, str]) -> Penghuni:
    """{(hari ISO, menit mulai): {guru: label}} untuk setiap guru terisi pada peta pekan. Sesi memakai guru efektif
    (pengganti sudah diterapkan `kapasitas_baca`), sama dengan yang membentuk status terisi."""
    berinterval = [(s, kapasitas.interval(s["mulai"], s["menit"])) for s in sesi]
    hasil: Penghuni = {}
    for (hari, menit), isi in peta_pekan.items():
        tanggal = senin + timedelta(days=hari - 1)
        rentang = kapasitas.interval(kapasitas.ke_baku_wib(tanggal, menit), kapasitas.MENIT_SESI_BAWAAN)
        hasil[(hari, menit)] = {g: _penghuni_guru(g, tanggal, rentang, berinterval, izin, kelompok, murid)
                                for g in isi.terisi}
    return hasil
