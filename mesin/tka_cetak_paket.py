"""Perakitan paket dan bank soal Tryout TKA dari semua cetakan `tka_cetak_*`.

Modul murni: tanpa DB, jaringan, atau LLM. Hasil sama untuk benih yang sama. Soalnya draf sampai diperiksa guru.
"""
from __future__ import annotations

import importlib
import pkgutil
import random
from collections import Counter
from pathlib import Path
from types import MappingProxyType
from typing import Optional

import tka_cetak as C
import tka_soal

AWALAN = "tka_cetak_"
SEBARAN = MappingProxyType({"Bilangan": 11, "Geometri dan pengukuran": 17, "Data": 2})
MAKS_PER_MATERI = 3
RENTANG_BENTUK = MappingProxyType({"pg": range(15, 19), "banyak": range(6, 9), "bs": range(6, 9)})
MIN_BERGAMBAR = 6
MAKS_SUSUN = 400
MAKS_COBA_BANK = 40


def _nama_modul() -> tuple:
    folder = str(Path(__file__).resolve().parent)
    return tuple(sorted(info.name for info in pkgutil.iter_modules([folder])
                        if info.name.startswith(AWALAN) and info.name != Path(__file__).stem))


def _periksa_katalog(daftar: tuple) -> None:
    ganda = sorted(nama for nama, n in Counter(c.id for c in daftar).items() if n > 1)
    if ganda:
        raise ValueError("id cetakan ganda: %s" % ", ".join(ganda))
    for c in daftar:
        if c.materi not in tka_soal.MATERI or c.bentuk not in tka_soal.BENTUK:
            raise ValueError("cetakan %s: materi atau bentuk tidak dikenal" % c.id)


def katalog() -> tuple:
    """Gabungan `CETAKAN` semua modul `tka_cetak_*` yang ada; id ganda ditolak."""
    daftar = tuple(c for nama in _nama_modul() for c in getattr(importlib.import_module(nama), "CETAKAN", ()))
    _periksa_katalog(daftar)
    return daftar


def _per_materi(daftar: tuple) -> dict:
    return {materi: tuple(sorted((c for c in daftar if c.materi == materi), key=lambda c: c.id))
            for materi in tka_soal.MATERI}


def _jatah_materi(rng, tersedia: dict) -> dict:
    """Banyak soal per materi: tiap materi minimal 1, maksimal 3, dan tidak melebihi banyak cetakannya."""
    jatah = {}
    for kelompok, banyak in SEBARAN.items():
        materi = tuple(m for m, k in tka_soal.MATERI.items() if k == kelompok)
        kosong = [m for m in materi if not tersedia[m]]
        if kosong:
            raise C.GagalMembuatSoal("materi tanpa cetakan: %s" % "; ".join(kosong))
        longgar = [m for m in materi for _ in range(min(MAKS_PER_MATERI, len(tersedia[m])) - 1)]
        sisa = banyak - len(materi)
        if not 0 <= sisa <= len(longgar):
            raise C.GagalMembuatSoal("cetakan kelompok %s tidak cukup untuk %d soal" % (kelompok, banyak))
        tambahan = Counter(rng.sample(longgar, sisa))
        jatah.update({m: 1 + tambahan[m] for m in materi})
    return jatah


def _jatah_bentuk(rng) -> dict:
    pilihan = [(pg, banyak, bs) for banyak in RENTANG_BENTUK["banyak"] for bs in RENTANG_BENTUK["bs"]
               for pg in (tka_soal.JUMLAH_SOAL - banyak - bs,) if pg in RENTANG_BENTUK["pg"]]
    return dict(zip(("pg", "banyak", "bs"), rng.choice(pilihan)))


def _pilih_cetakan(rng, tersedia: dict) -> tuple:
    """Pilih cetakan tanpa pengulangan; bentuk yang jatahnya masih banyak lebih sering terpilih."""
    jatah, sisa = _jatah_materi(rng, tersedia), _jatah_bentuk(rng)
    urutan = sorted(jatah, key=lambda m: (len({c.bentuk for c in tersedia[m]}), rng.random()))
    terpilih = ()
    for materi in urutan:
        calon = tersedia[materi]
        for _ in range(jatah[materi]):
            bobot = [max(sisa[c.bentuk], 0) + 0.05 for c in calon]
            ambil = rng.choices(calon, weights=bobot)[0]
            terpilih = terpilih + (ambil,)
            calon = tuple(c for c in calon if c.id != ambil.id)
            sisa = {**sisa, ambil.bentuk: sisa[ambil.bentuk] - 1}
    return terpilih


def _bentuk_pas(cetakan: tuple) -> bool:
    hitungan = Counter(c.bentuk for c in cetakan)
    return all(hitungan[bentuk] in rentang for bentuk, rentang in RENTANG_BENTUK.items())


def buat_paket(benih, daftar: Optional[tuple] = None) -> tuple:
    """Satu paket 30 butir sesuai `SEBARAN`, urut seperti `tka_soal.MATERI`."""
    tersedia = _per_materi(katalog() if daftar is None else daftar)
    urutan_materi = tuple(tka_soal.MATERI)
    jadi = {}
    for percobaan in range(MAKS_SUSUN):
        rng = random.Random("paket|%s|%d" % (benih, percobaan))
        cetakan = _pilih_cetakan(rng, tersedia)
        if not _bentuk_pas(cetakan):
            continue
        jadi.update({c.id: C.buat(c, benih) for c in cetakan if c.id not in jadi})
        paket = tuple(jadi[c.id] for c in cetakan)
        if sum(bool(b.gambar) for b in paket) >= MIN_BERGAMBAR:
            return tuple(sorted(paket, key=lambda b: urutan_materi.index(b.materi)))
    raise C.GagalMembuatSoal("paket tidak bisa disusun: campuran bentuk atau gambar tidak terpenuhi")


def _sidik_butir(butir) -> tuple:
    return butir.tanya, tuple(sorted(butir.opsi)), butir.gambar


def _butir_baru(cetakan, benih, putaran: int, terpakai: frozenset):
    for coba in range(MAKS_COBA_BANK):
        butir = C.buat(cetakan, "%s|%d|%d" % (benih, putaran, coba))
        if _sidik_butir(butir) not in terpakai:
            return butir
    return None


def bank(jumlah: int, benih, daftar: Optional[tuple] = None) -> tuple:
    """`jumlah` soal berbeda, dibagi bergiliran supaya merata antar cetakan."""
    if jumlah < 0:
        raise ValueError("jumlah soal tidak boleh negatif")
    cetakan = sorted(katalog() if daftar is None else daftar, key=lambda c: c.id)
    cetakan = random.Random("bank|%s" % benih).sample(cetakan, len(cetakan))
    hasil, terpakai = [], set()
    putaran = 0
    while len(hasil) < jumlah:
        sebelum = len(hasil)
        for c in cetakan:
            butir = _butir_baru(c, benih, putaran, terpakai) if len(hasil) < jumlah else None
            if butir is not None:
                hasil.append(butir)
                terpakai.add(_sidik_butir(butir))
        if len(hasil) == sebelum:
            raise C.GagalMembuatSoal("hanya bisa membuat %d soal berbeda dari %d" % (len(hasil), jumlah))
        putaran += 1
    return tuple(hasil)


def sebagai_dict(butir) -> dict:
    """Bentuk siap JSON: isi, kunci, dan pembahasan; tanpa id cetakan maupun parameter."""
    return {
        "materi": butir.materi,
        "kelompok": butir.kelompok,
        "bentuk": butir.bentuk,
        "tanya": butir.tanya,
        "opsi": list(butir.opsi),
        "kunci": list(butir.kunci),
        "langkah": [list(x) if butir.bentuk == "pg" else x for x in butir.langkah],
        "keliru": {str(i): list(pasangan) for i, pasangan in sorted(butir.keliru.items())},
        "gambar": butir.gambar,
        "alt": butir.alt,
    }
