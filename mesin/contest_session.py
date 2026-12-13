"""Perakit sesi Latihan Lomba: Latihan 10 soal (bawaan 8 PG + 2 isian) atau Simulasi 35 soal (bawaan 30 PG + 5 isian).

Format (jumlah soal, sebaran topik, isian, batas tingkat, batas Inggris) dibaca per bank soal dari `contest_format_bank`,
bukan dari konstanta modul. Bank Corexis (Level 1 dan Level 2) memakai `FORMAT_COREXIS` dan merakit bit per bit sama
seperti sebelum format menjadi data. `format_bank=None` berarti format dari pool (`format_untuk_pool`).

Aturan rakitan: tiap topik 2-3 soal; dua isian dari topik berbeda; satu template paling
banyak sekali; paling banyak satu soal berbahasa Inggris; banyak soal tiap tingkat dalam batas
(mudah 2-4, sedang 2-5, sulit 2-4); urut kasar mudah ke sulit; posisi kunci A-D seimbang (dua per
huruf); tidak memakai ulang soal yang `tanda_tangan`-nya dilarang (soal dari beberapa sesi terakhir);
jenis soal dari dua sesi terakhir dihindari selama masih memungkinkan (rotasi).

Simulasi (format lomba asli, jalur perakitan terpisah supaya Latihan tetap identik per seed): sebaran topik tetap
`SEBARAN_SIMULASI` (Bilangan 9, Operasi 9, Pengukuran 8, Bangun 9); lima isian tersebar di minimal tiga topik
(maks dua per topik); satu jenis soal (keluarga template) paling banyak dua kali dengan angka/gambar berbeda; tidak
ada soal kembar (tanda tangan unik); paling banyak dua soal berbahasa Inggris; tingkat dalam batas proporsional;
urut kasar mudah ke sulit; posisi kunci 30 PG seimbang (7-8 per huruf); tanpa rotasi jenis.

`rakit_dengan_pelonggaran`: bila larangan soal dari sesi-sesi terakhir membuat perakitan gagal, larangan dari
sesi tertua dilepas lebih dulu, sampai tanpa larangan, supaya anak tidak melihat galat.
Murni dan deterministik untuk `seed` yang sama; tidak menyentuh DB.

`jumlah_isian` (per event): Latihan 0 sampai 3, Simulasi 3 sampai 5; None = bawaan (2 dan 5). Jumlah soal tetap
(10 dan 35), jadi jumlah PG = jumlah soal - jumlah isian. Nilai bawaan merakit bit per bit sama dengan sebelum
parameter ini ada (dijaga golden di __tests__).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from collections import Counter
from typing import AbstractSet, Dict, List, Optional, Sequence, Tuple

import contest_core as C
import contest_format_bank as FB
from contest_paket import MODE_LATIHAN, MODE_SIMULASI

_FORMAT_CORE = FB.FORMAT_COREXIS
_LATIHAN = _FORMAT_CORE.latihan
_SIMULASI = _FORMAT_CORE.simulasi

# Konstanta lama tetap ada sebagai alias format Corexis (test dan modul lain memakainya).
JUMLAH_SOAL = _LATIHAN.jumlah_soal
JUMLAH_ISIAN = _LATIHAN.isian_bawaan   # bawaan isian Latihan (dipakai bila pemanggil tidak menyebut event)
SOAL_PER_TOPIK_DASAR = _LATIHAN.soal_per_topik_dasar   # tiap topik minimal dua; sisanya dibagi ke topik berbeda
MAKS_INGGRIS = _LATIHAN.maks_inggris
BATAS_PER_TINGKAT = dict(_LATIHAN.batas_per_tingkat)   # (minimal, maksimal) soal per tingkat
RIWAYAT_SESI = 5                  # soal dari sesi sejauh ini yang tidak boleh diulang
ROTASI_SESI = 2                   # jenis soal (template) dari sesi sejauh ini dihindari selama bisa
MAKS_PERCOBAAN_RAKIT = 200
MAKS_PERCOBAAN_VARIAN = 30

JUMLAH_SOAL_SIMULASI = _SIMULASI.jumlah_soal
JUMLAH_ISIAN_SIMULASI = _SIMULASI.isian_bawaan   # bawaan isian Simulasi (dipakai bila pemanggil tidak menyebut event)
SEBARAN_SIMULASI = dict(_SIMULASI.sebaran)   # ikut PDF contoh lomba
MIN_TOPIK_ISIAN_SIMULASI = _SIMULASI.min_topik_isian
MAKS_ISIAN_PER_TOPIK_SIMULASI = _SIMULASI.maks_isian_per_topik
MAKS_PAKAI_JENIS_SIMULASI = _SIMULASI.maks_pakai_jenis      # satu keluarga template paling banyak dua kali per simulasi
MAKS_INGGRIS_SIMULASI = _SIMULASI.maks_inggris
BATAS_PER_TINGKAT_SIMULASI = dict(_SIMULASI.batas_per_tingkat)   # Latihan x3,5 dibulatkan


class GagalMerakitSesi(RuntimeError):
    """Kumpulan template tidak cukup (atau varian habis) untuk merakit sesi yang sah."""


@dataclass(frozen=True)
class ButirSesi:
    nomor: int
    soal: C.SoalLomba
    pilihan: Tuple[str, ...]            # () untuk isian
    gambar_pilihan: Tuple[str, ...]     # () untuk isian; ("",)*4 bila pilihan teks
    posisi_kunci: int                   # 0-3 (A-D) atau 0-4 (A-E, bank 5 pilihan); -1 untuk isian


@dataclass(frozen=True)
class Sesi:
    seed: int
    butir: Tuple[ButirSesi, ...]


def _kelompokkan(pool: Sequence[C.Template]) -> Dict[Tuple[str, str], List[C.Template]]:
    kelompok: Dict[Tuple[str, str], List[C.Template]] = {}
    for template in sorted(pool, key=lambda t: t.id):
        kelompok.setdefault((template.topik, template.jenis), []).append(template)
    return kelompok


def _jenis_utama_sisipan(jenis_utama: str) -> Tuple[str, str]:
    """(jenis mayoritas, jenis sisipan). Corexis: PG utama, isian sisipan; OSN-P: isian utama, tanpa sisipan."""
    return (C.JENIS_PG, C.JENIS_ISIAN) if jenis_utama == C.JENIS_PG else (C.JENIS_ISIAN, C.JENIS_PG)


def _jumlah_pg(soal_semua: Sequence[C.SoalLomba]) -> int:
    return sum(1 for soal in soal_semua if soal.jenis == C.JENIS_PG)


def _pilih_template(rng: random.Random, kelompok: Dict[Tuple[str, str], List[C.Template]],
                    fb: FB.FormatBank, jumlah_isian: int) -> Optional[List[C.Template]]:
    fl = fb.latihan
    utama, sisipan = _jenis_utama_sisipan(fl.jenis_utama)
    jumlah = {topik: fl.soal_per_topik_dasar for topik in fb.topik}
    for topik in rng.sample(fb.topik, fl.jumlah_soal - fl.soal_per_topik_dasar * len(fb.topik)):
        jumlah[topik] += 1
    bertopik_isian = [t for t in fb.topik if kelompok.get((t, sisipan))]
    if len(bertopik_isian) < jumlah_isian:
        return None
    topik_isian = rng.sample(bertopik_isian, jumlah_isian)
    terpilih: List[C.Template] = []
    for topik in fb.topik:
        isian = 1 if topik in topik_isian else 0
        calon_pg = kelompok.get((topik, utama), [])
        if len(calon_pg) < jumlah[topik] - isian:
            return None
        terpilih += rng.sample(calon_pg, jumlah[topik] - isian)
        if isian:
            terpilih += rng.sample(kelompok[(topik, sisipan)], 1)
    keluarga = [template.keluarga or template.id for template in terpilih]
    return terpilih if len(set(keluarga)) == len(keluarga) else None


def _tingkat_seimbang(templates: Sequence[C.Template], batas_per_tingkat: FB.PasanganBatas) -> bool:
    tingkat = [t.tingkat for t in templates]
    return all(minimal <= tingkat.count(level) <= maksimal
               for level, (minimal, maksimal) in batas_per_tingkat)


def _bangun_semua(rng: random.Random, templates: Sequence[C.Template],
                  terlarang: AbstractSet[str]) -> Optional[List[C.SoalLomba]]:
    hasil: List[C.SoalLomba] = []
    for template in templates:        # template berbeda semua, jadi tanda tangan antarsoal pasti berbeda
        for _ in range(MAKS_PERCOBAAN_VARIAN):
            soal = C.buat_soal(template, random.Random(rng.getrandbits(64)))
            if C.tanda_tangan(soal) in terlarang:
                continue
            hasil.append(soal)
            break
        else:
            return None
    return hasil


def _rakit(seed: int, pool: Sequence[C.Template], tanda_terlarang: AbstractSet[str],
           fb: FB.FormatBank, jumlah_isian: int) -> Sesi:
    rng = random.Random(seed)
    kelompok = _kelompokkan(pool)
    fl = fb.latihan
    for _ in range(MAKS_PERCOBAAN_RAKIT):
        templates = _pilih_template(rng, kelompok, fb, jumlah_isian)
        if templates is None or not _tingkat_seimbang(templates, fl.batas_per_tingkat):
            continue
        soal_semua = _bangun_semua(rng, templates, tanda_terlarang)
        if soal_semua is None or sum(1 for s in soal_semua if s.inggris) > fl.maks_inggris:
            continue
        return _susun_jumlah(seed, rng, soal_semua, _jumlah_pg(soal_semua))
    raise GagalMerakitSesi(
        f"tidak bisa merakit sesi dari {len(pool)} template setelah {MAKS_PERCOBAAN_RAKIT} percobaan")


def _keluarga(template: C.Template) -> str:
    return template.keluarga or template.id


def _ambil_berganda(rng: random.Random, calon: Sequence[C.Template], banyak: int,
                    maks_pakai: int) -> Optional[List[C.Template]]:
    """`banyak` template dari `calon`, tiap template paling banyak `maks_pakai` kali."""
    wadah = [template for template in calon for _ in range(maks_pakai)]
    if len(wadah) < banyak:
        return None
    return rng.sample(wadah, banyak)


def _isian_per_topik(rng: random.Random, kelompok: Dict[Tuple[str, str], List[C.Template]],
                     fb: FB.FormatBank, jumlah_isian: int) -> Optional[Dict[str, int]]:
    fs = fb.simulasi
    _, sisipan = _jenis_utama_sisipan(fs.jenis_utama)
    slot = [topik for topik in fb.topik if kelompok.get((topik, sisipan))
            for _ in range(fs.maks_isian_per_topik)]
    if len(slot) < jumlah_isian:
        return None
    hitung = Counter(rng.sample(slot, jumlah_isian))
    return dict(hitung) if len(hitung) >= fs.min_topik_isian else None


def _pilih_template_simulasi(rng: random.Random, kelompok: Dict[Tuple[str, str], List[C.Template]],
                             fb: FB.FormatBank, jumlah_isian: int) -> Optional[List[C.Template]]:
    fs = fb.simulasi
    utama, sisipan = _jenis_utama_sisipan(fs.jenis_utama)
    isian = _isian_per_topik(rng, kelompok, fb, jumlah_isian)
    if isian is None:
        return None
    sebaran = dict(fs.sebaran)
    terpilih: List[C.Template] = []
    for topik in fb.topik:
        banyak_isian = isian.get(topik, 0)
        pg = _ambil_berganda(rng, kelompok.get((topik, utama), []), sebaran[topik] - banyak_isian,
                             fs.maks_pakai_jenis)
        isi = _ambil_berganda(rng, kelompok.get((topik, sisipan), []), banyak_isian, fs.maks_pakai_jenis)
        if pg is None or isi is None:
            return None
        terpilih += pg + isi
    if max(Counter(_keluarga(t) for t in terpilih).values()) > fs.maks_pakai_jenis:
        return None
    tingkat = Counter(t.tingkat for t in terpilih)
    if not all(minimal <= tingkat[level] <= maksimal
               for level, (minimal, maksimal) in fs.batas_per_tingkat):
        return None
    return terpilih


def _bangun_unik(rng: random.Random, templates: Sequence[C.Template],
                 terlarang: AbstractSet[str]) -> Optional[List[C.SoalLomba]]:
    """Seperti `_bangun_semua`, tetapi template boleh berulang: tanda tangan soal dalam satu sesi wajib unik."""
    dipakai = set(terlarang)
    hasil: List[C.SoalLomba] = []
    for template in templates:
        for _ in range(MAKS_PERCOBAAN_VARIAN):
            soal = C.buat_soal(template, random.Random(rng.getrandbits(64)))
            tanda = C.tanda_tangan(soal)
            if tanda in dipakai:
                continue
            dipakai.add(tanda)
            hasil.append(soal)
            break
        else:
            return None
    return hasil


def _rakit_simulasi(seed: int, pool: Sequence[C.Template], tanda_terlarang: AbstractSet[str],
                    fb: FB.FormatBank, jumlah_isian: int) -> Sesi:
    rng = random.Random(seed)
    kelompok = _kelompokkan(pool)
    fs = fb.simulasi
    for _ in range(MAKS_PERCOBAAN_RAKIT):
        templates = _pilih_template_simulasi(rng, kelompok, fb, jumlah_isian)
        if templates is None:
            continue
        soal_semua = _bangun_unik(rng, templates, tanda_terlarang)
        if soal_semua is None or sum(1 for s in soal_semua if s.inggris) > fs.maks_inggris:
            continue
        return _susun_jumlah(seed, rng, soal_semua, _jumlah_pg(soal_semua))
    raise GagalMerakitSesi(
        f"tidak bisa merakit simulasi dari {len(pool)} template setelah {MAKS_PERCOBAAN_RAKIT} percobaan")


def _banyak_pilihan(soal_semua: Sequence[C.SoalLomba]) -> int:
    """Banyak pilihan PG sesi (kunci + pengecoh); satu sesi tidak boleh mencampur 4 dan 5 pilihan."""
    banyak = {len(soal.pengecoh) + 1 for soal in soal_semua if soal.jenis == C.JENIS_PG}
    if len(banyak) > 1:
        raise ValueError(f"sesi mencampur banyak pilihan: {sorted(banyak)}")
    return banyak.pop() if banyak else len(C.HURUF)


def _susun_jumlah(seed: int, rng: random.Random, soal_semua: Sequence[C.SoalLomba], jumlah_pg: int) -> Sesi:
    """Acak, urutkan mudah ke sulit, lalu tata pilihan dengan posisi kunci seimbang untuk `jumlah_pg` soal PG."""
    diacak = list(soal_semua)
    rng.shuffle(diacak)
    urut = sorted(diacak, key=lambda soal: soal.tingkat)    # stabil: seri tetap acak
    posisi = iter(C.posisi_seimbang(jumlah_pg, rng, _banyak_pilihan(urut)))
    butir = []
    for nomor, soal in enumerate(urut, start=1):
        if soal.jenis == C.JENIS_ISIAN:
            butir.append(ButirSesi(nomor, soal, (), (), -1))
            continue
        letak = next(posisi)
        pilihan = C.susun_pilihan(soal, letak, rng)
        butir.append(ButirSesi(nomor, soal, pilihan, C.gambar_pilihan(soal, pilihan), letak))
    return Sesi(seed=seed, butir=tuple(butir))



def _unik_keluarga(templates: Sequence[C.Template]) -> List[C.Template]:
    """Satu template per keluarga (urut awal dipertahankan): padanan Inggris tidak muncul bersama dalam satu sesi."""
    dilihat: set = set()
    hasil: List[C.Template] = []
    for template in templates:
        if _keluarga(template) not in dilihat:
            dilihat.add(_keluarga(template))
            hasil.append(template)
    return hasil


def _rakit_fokus_sekali(seed: int, rng: random.Random, templates: Sequence[C.Template],
                        terlarang: AbstractSet[str], jumlah: int) -> Optional[Sesi]:
    slot = [templates[indeks % len(templates)] for indeks in range(jumlah)]   # bergilir: urutan prioritas dipertahankan
    try:
        soal_semua = _bangun_unik(rng, slot, terlarang)
    except C.GagalMembuatSoal as galat:
        raise GagalMerakitSesi(f"soal fokus gagal dibuat: {galat}") from galat
    if soal_semua is None:
        return None
    jumlah_pg = sum(1 for soal in soal_semua if soal.jenis == C.JENIS_PG)
    return _susun_jumlah(seed, rng, soal_semua, jumlah_pg)


def _rakit_fokus(seed: int, templates: Sequence[C.Template], terlarang: AbstractSet[str], jumlah: int) -> Sesi:
    rng = random.Random(seed)            # satu rng untuk semua percobaan: tiap percobaan memakai angka berbeda
    for _ in range(MAKS_PERCOBAAN_RAKIT):
        sesi = _rakit_fokus_sekali(seed, rng, templates, terlarang, jumlah)
        if sesi is not None:
            return sesi
    raise GagalMerakitSesi(f"tidak bisa merakit fokus dari {len(templates)} jenis setelah {MAKS_PERCOBAAN_RAKIT} percobaan")


def _satu_banyak_pilihan(templates: Sequence[C.Template]) -> List[C.Template]:
    """Fokus lintas bank: hanya PG dengan banyak pilihan sama seperti PG prioritas teratas (isian selalu ikut).

    Satu sesi tidak boleh mencampur 4 dan 5 pilihan (`_banyak_pilihan`); jenis yang tersisih menunggu sesi Fokus lain.
    """
    pg = [t for t in templates if t.jenis == C.JENIS_PG]
    if not pg:
        return list(templates)
    acuan = C.jumlah_pilihan(pg[0].bank)
    return [t for t in templates if t.jenis != C.JENIS_PG or C.jumlah_pilihan(t.bank) == acuan]


def rakit_fokus(seed: int, templates: Sequence[C.Template], tanda_terlarang: AbstractSet[str],
                jumlah: int = JUMLAH_SOAL) -> Sesi:
    """Sesi Latihan Fokus: `jumlah` soal bergilir dari `templates` (urut prioritas, paling sering salah dulu).

    Hanya jenis yang dipilih yang dipakai; tanpa aturan tingkat dan topik (kumpulan kecil tidak bisa memenuhinya).
    Tanda soal unik dalam sesi, jumlah PG mengikuti soal yang benar-benar terbentuk (0 sampai `jumlah` PG), posisi
    kunci seimbang. Larangan `tanda_terlarang` dilepas bila gagal; gagal juga tanpa larangan -> GagalMerakitSesi.
    Murni dan deterministik untuk `seed` yang sama; tidak menyentuh DB.
    """
    pilihan = _satu_banyak_pilihan(_unik_keluarga(templates))
    if not pilihan:
        raise GagalMerakitSesi("tidak ada jenis untuk fokus")
    try:
        return _rakit_fokus(seed, pilihan, tanda_terlarang, jumlah)
    except GagalMerakitSesi:
        if not tanda_terlarang:
            raise
    return _rakit_fokus(seed, pilihan, frozenset(), jumlah)


def _format_pool(pool: Sequence[C.Template], format_bank: Optional[FB.FormatBank]) -> FB.FormatBank:
    """`format_bank` bila diberikan; bila tidak, format dari bank template di pool (Corexis untuk bank Lomba)."""
    return format_bank if format_bank is not None else FB.format_untuk_pool(pool)


def rakit_dengan_pelonggaran(seed: int, pool: Sequence[C.Template],
                             larangan_per_sesi: Sequence[AbstractSet[str]],
                             template_dihindari: AbstractSet[str] = frozenset(),
                             mode: str = MODE_LATIHAN, jumlah_isian: Optional[int] = None,
                             format_bank: Optional[FB.FormatBank] = None) -> Sesi:
    """Rakit sesi dengan larangan soal dari sesi-sesi terakhir (`larangan_per_sesi`: terbaru dulu).

    Percobaan pertama memakai semua larangan (sama dengan `rakit_sesi`). Bila gagal, larangan sesi TERTUA
    dilepas satu per satu sampai tanpa larangan; baru bila itu pun gagal, `GagalMerakitSesi` dilempar.
    `format_bank` hanya diteruskan bila diberikan; None diresolve `rakit_sesi` dari pool lengkap (sama tiap percobaan).
    """
    argumen_format = {} if format_bank is None else {"format_bank": format_bank}
    for banyak in range(len(larangan_per_sesi), -1, -1):
        terlarang = frozenset().union(*larangan_per_sesi[:banyak])
        try:
            return rakit_sesi(seed, pool, terlarang, template_dihindari=template_dihindari, mode=mode,
                              jumlah_isian=jumlah_isian, **argumen_format)
        except GagalMerakitSesi:
            if banyak == 0:
                raise
    raise GagalMerakitSesi("tidak ada percobaan perakitan")   # tak terjangkau: range selalu memuat 0


def _jumlah_isian_mode(mode: str, jumlah_isian: Optional[int], fb: FB.FormatBank) -> int:
    """Jumlah isian sesi `mode` menurut format bank: bawaan bila None; nilai di luar rentang ditolak sebelum merakit."""
    if mode == MODE_LATIHAN:
        fm = fb.latihan
    elif mode == MODE_SIMULASI:
        fm = fb.simulasi
    else:
        raise ValueError(f"mode tidak dikenal: {mode!r}")
    return FB.isian_efektif(fm.isian_rentang, fm.isian_bawaan, jumlah_isian)


def rakit_sesi(seed: int, pool: Sequence[C.Template], tanda_terlarang: AbstractSet[str],
               template_dihindari: AbstractSet[str] = frozenset(), mode: str = MODE_LATIHAN,
               jumlah_isian: Optional[int] = None, format_bank: Optional[FB.FormatBank] = None) -> Sesi:
    """Rakit satu sesi.

    `tanda_terlarang`: tanda tangan soal dari `RIWAYAT_SESI` sesi terakhir (wajib tidak dipakai ulang).
    `template_dihindari`: id template dari `ROTASI_SESI` sesi terakhir; dihindari agar jenis soal
    berganti-ganti, tetapi dilepas bila tanpa mereka sesi tidak bisa dirakit (tidak pernah gagal karenanya).
    `mode`: Latihan (bawaan, jalur lama apa adanya) atau Simulasi (tanpa rotasi jenis).
    `jumlah_isian`: isian sesi dari event (None = bawaan mode, 2 Latihan dan 5 Simulasi).
    `format_bank`: format bank yang dipakai (None = format dari pool, lihat `contest_format_bank.format_untuk_pool`).
    """
    fb = _format_pool(pool, format_bank)
    isian = _jumlah_isian_mode(mode, jumlah_isian, fb)
    if mode == MODE_SIMULASI:
        if fb.simulasi.perakit is not None:
            return fb.simulasi.perakit(seed, pool, tanda_terlarang, fb)
        return _rakit_simulasi(seed, pool, tanda_terlarang, fb, isian)
    if template_dihindari:
        segar = [template for template in pool if template.id not in template_dihindari]
        try:
            return _rakit(seed, segar, tanda_terlarang, fb, isian)
        except GagalMerakitSesi:
            pass
    return _rakit(seed, pool, tanda_terlarang, fb, isian)
