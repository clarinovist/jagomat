"""Perakit Simulasi SASMO (bank `sasmo_p2`..`sasmo_p6`): 25 soal seperti paper asli.

Section A nomor 1–15: pilihan ganda 5 opsi (A–E), urut mudah ke sulit; wajib memuat satu soal logika (kelas 2: urutan
berbaris; kelas 3–6: jujur-bohong) dan satu soal spasial (keduanya tingkat sulit, jadi jatuh di nomor akhir Section A seperti paper 2019–2024).
Section B nomor 16–25: isian 0–9999; nomor 16 soal menghitung bangun (segitiga/persegi panjang), nomor 25
kriptaritma, sisanya urut mudah ke sulit. Satu jenis soal paling banyak dua kali (angka berbeda), tanda tangan soal
unik, soal dari sesi-sesi terakhir (`tanda_terlarang`) tidak dipakai ulang. Tiap topik minimal dua soal dan Penalaran
Non-rutin minimal lima. Posisi kunci 15 PG seimbang: tiga per huruf.

Hook perakit untuk lapisan format per bank (`contest_format_bank`, kontrak sesi OSN): `rakit_simulasi(seed, pool,
tanda_terlarang, fmt)` -> `contest_session.Sesi`. Murni dan deterministik untuk seed yang sama; tidak menyentuh DB.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import AbstractSet, List, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_session as S

JUMLAH_PG = 15
JUMLAH_ISIAN = 10
JUMLAH_SOAL = JUMLAH_PG + JUMLAH_ISIAN
JUMLAH_PILIHAN = D.JUMLAH_PILIHAN
MAKS_PAKAI_JENIS = 2
MIN_PER_TOPIK = 2
MIN_NONRUTIN = 5
WAJIB_A = ("logika_jujur", "putar_cermin")
WAJIB_A_PER_KELAS = {2: ("urutan_baris", "putar_cermin")}   # kelas 2: logika urutan (jujur-bohong belum di P2)
AWAL_B = ("hitung_segitiga", "hitung_persegi_panjang")
AKHIR_B = ("kriptaritma",)
MAKS_PERCOBAAN_RAKIT = 200
MAKS_PERCOBAAN_VARIAN = 30


def jenis(template: C.Template) -> str:
    """Nama keluarga SASMO dari template (`sasmo_p5_umur_rantai` -> `umur_rantai`)."""
    return D.nama_jenis(template.id)


def _ambil(rng: random.Random, calon: Sequence[C.Template], banyak: int,
           wajib: Sequence[str]) -> Optional[List[C.Template]]:
    """`banyak` template: satu dari tiap jenis wajib, sisanya acak dengan tiap jenis paling banyak dua kali."""
    per_jenis = {jenis(t): t for t in calon}
    if any(w not in per_jenis for w in wajib):
        return None
    hasil = [per_jenis[w] for w in wajib]
    sisa = [t for t in calon for _ in range(MAKS_PAKAI_JENIS)]
    for t in hasil:
        sisa.remove(t)
    rng.shuffle(sisa)
    hasil += sisa[:banyak - len(hasil)]
    return hasil if len(hasil) == banyak else None


def _sebaran_sah(templates: Sequence[C.Template]) -> bool:
    topik = Counter(t.topik for t in templates)
    return all(topik[x] >= MIN_PER_TOPIK for x in D.TOPIK) and topik["nonrutin"] >= MIN_NONRUTIN


def _bangun_unik(rng: random.Random, templates: Sequence[C.Template],
                 terlarang: AbstractSet[str]) -> Optional[List[C.SoalLomba]]:
    dipakai = set(terlarang)
    hasil = []
    for template in templates:
        for _ in range(MAKS_PERCOBAAN_VARIAN):
            soal = D.buat_soal(template, random.Random(rng.getrandbits(64)))
            tanda = C.tanda_tangan(soal)
            if tanda not in dipakai:
                dipakai.add(tanda)
                hasil.append(soal)
                break
        else:
            return None
    return hasil


def _urut_a(rng: random.Random, soal: Sequence[C.SoalLomba]) -> List[C.SoalLomba]:
    diacak = list(soal)
    rng.shuffle(diacak)
    return sorted(diacak, key=lambda s: s.tingkat)


def _urut_b(rng: random.Random, soal: Sequence[C.SoalLomba]) -> List[C.SoalLomba]:
    diacak = list(soal)
    rng.shuffle(diacak)
    awal = next(s for s in diacak if D.nama_jenis(s.template_id) in AWAL_B)
    akhir = next(s for s in diacak if D.nama_jenis(s.template_id) in AKHIR_B and s is not awal)
    tengah = sorted((s for s in diacak if s is not awal and s is not akhir), key=lambda s: s.tingkat)
    return [awal] + tengah + [akhir]


def susun_pilihan(soal: C.SoalLomba, letak: int, rng: random.Random) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """(pilihan, gambar pilihan) 5 opsi lewat `C.susun_pilihan`/`C.gambar_pilihan`; kunci di `letak` (0–4)."""
    if len(soal.pengecoh) + 1 != JUMLAH_PILIHAN:
        raise ValueError("PG SASMO wajib 5 pilihan")
    pilihan = C.susun_pilihan(soal, letak, rng)
    return pilihan, C.gambar_pilihan(soal, pilihan)


def wajib_a(kelas: int) -> Tuple[str, ...]:
    """Jenis PG yang wajib ada di bagian A untuk kelas ini (satu soal logika dan satu soal spasial)."""
    return WAJIB_A_PER_KELAS.get(kelas, WAJIB_A)


def _pilih_template(rng: random.Random, pool: Sequence[C.Template], kelas: int) -> Optional[List[C.Template]]:
    pg = [t for t in pool if t.jenis == C.JENIS_PG]
    isian = [t for t in pool if t.jenis == C.JENIS_ISIAN]
    a = _ambil(rng, pg, JUMLAH_PG, wajib_a(kelas))
    b_awal = [t for t in isian if jenis(t) in AWAL_B]
    if a is None or not b_awal:
        return None
    b = _ambil(rng, isian, JUMLAH_ISIAN, (jenis(rng.choice(b_awal)),) + AKHIR_B)
    if b is None or not _sebaran_sah(a + b):
        return None
    return a + b


def rakit_simulasi(seed: int, pool: Sequence[C.Template], tanda_terlarang: AbstractSet[str] = frozenset(),
                   fmt=None) -> S.Sesi:
    """Rakit satu Simulasi SASMO dari `pool` satu kelas.

    `fmt` diterima demi kontrak hook dan tidak dibaca: susunan bagian A/B dan sebaran topik diatur modul ini
    (sebaran 5 per topik di `FormatSimulasi` hanya dipakai perakit generik; Data & Peluang baru punya dua jenis).

    Semua template wajib milik satu bank kelas SASMO (`sasmo_p<kelas>`) dan id-nya dari kelas yang sama.
    """
    banks = {t.bank for t in pool}
    if (len(banks) != 1 or not banks <= set(D.BANK_KELAS.values())
            or {D.kelas_template(t.id) for t in pool} != {int(next(iter(banks))[len("sasmo_p"):])}):
        raise ValueError("pool Simulasi SASMO wajib template SASMO dari satu kelas")
    kelas = D.kelas_template(pool[0].id)
    rng = random.Random(seed)
    for _ in range(MAKS_PERCOBAAN_RAKIT):
        templates = _pilih_template(rng, pool, kelas)
        if templates is None:
            continue
        soal = _bangun_unik(rng, templates, tanda_terlarang)
        if soal is None:
            continue
        urut = _urut_a(rng, soal[:JUMLAH_PG]) + _urut_b(rng, soal[JUMLAH_PG:])
        posisi = iter(C.posisi_seimbang(JUMLAH_PG, rng, JUMLAH_PILIHAN))
        butir = []
        for nomor, s in enumerate(urut, start=1):
            if s.jenis == C.JENIS_ISIAN:
                butir.append(S.ButirSesi(nomor, s, (), (), -1))
                continue
            letak = next(posisi)
            pilihan, gambar = susun_pilihan(s, letak, rng)
            butir.append(S.ButirSesi(nomor, s, pilihan, gambar, letak))
        return S.Sesi(seed=seed, butir=tuple(butir))
    raise S.GagalMerakitSesi(f"tidak bisa merakit Simulasi SASMO dari {len(pool)} template")
