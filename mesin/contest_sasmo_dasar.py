"""Dasar template Simulasi SASMO (P2–P6): kelas, bank, topik, pengecoh, pembuat soal, dan pendaftar keluarga.

Format SASMO (25 soal, PG 5 opsi A–E, isian 0–9999, skor awal 15 dengan +2/−1 dan +4, maks 85) dan perakitnya
diatur lapisan format per bank (`contest_format_bank`) dan `contest_session_sasmo`. Modul ini hanya menyiapkan
soal: satu keluarga = satu generator dengan kenop kelas, dipecah menjadi satu `Template` per kelas
(bank template per kelas `sasmo_p2`..`sasmo_p6` milik `contest_core`, id `sasmo_p<kelas>_<nama>`). Soal orisinal berparameter dari analisis jenis
soal 2019–2024 (riset lokal), bukan salinan soal berhak cipta. Murni: tanpa DB, jaringan, atau LLM.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Callable, Dict, Mapping, Sequence, Tuple, Union

import contest_core as C

KELAS = (2, 3, 4, 5, 6)
BANK_KELAS: Dict[int, str] = {int(b[len("sasmo_p"):]): b for b in C.BANK_SASMO_KELAS}   # bank template per kelas
AWALAN_ID = C.AWALAN_BANK[C.BANK_SASMO]   # "sasmo_"; per kelas "sasmo_p<kelas>_" (C.AWALAN_BANK)
TOPIK = C.TOPIK_SASMO
LABEL_TOPIK = {
    "aritmetika": "Aritmetika & Bilangan",
    "soal_cerita": "Soal Cerita",
    "geometri": "Geometri & Pengukuran",
    "statistika": "Data & Peluang",
    "nonrutin": "Penalaran Non-rutin",
}
JUMLAH_PILIHAN = C.jumlah_pilihan(C.BANK_SASMO_KELAS[0])   # PG SASMO 5 opsi A–E (C.PILIHAN_PER_BANK)
JUMLAH_PENGECOH = C.jumlah_pengecoh(C.BANK_SASMO_KELAS[0])
BATAS_ISIAN = C.rentang_nilai(C.BANK_SASMO_KELAS[0])[1]         # isian SASMO: bilangan bulat 0–9999


def ambil_pengecoh(kunci: str, kandidat: Sequence[C.Pengecoh]) -> Tuple[C.Pengecoh, ...]:
    """Empat pengecoh pertama yang sah (`C.ambil_pengecoh` dengan aturan bank SASMO: 4 pengecoh, angka 0–9999)."""
    return C.ambil_pengecoh(kunci, kandidat, C.BANK_SASMO_KELAS[0])


def id_template(kelas: int, nama: str) -> str:
    return f"{AWALAN_ID}p{kelas}_{nama}"


def kelas_template(template_id: str) -> int:
    """Kelas dari id template SASMO (`sasmo_p5_umur_rantai` -> 5); id asing -> ValueError."""
    if not template_id.startswith(AWALAN_ID + "p"):
        raise ValueError(f"bukan id template SASMO: {template_id!r}")
    kelas = int(template_id[len(AWALAN_ID) + 1:].split("_", 1)[0])
    if kelas not in KELAS:
        raise ValueError(f"kelas SASMO tidak dikenal: {kelas!r}")
    return kelas


def nama_jenis(template_id: str) -> str:
    """Nama keluarga dari id template SASMO (`sasmo_p5_umur_rantai` -> `umur_rantai`)."""
    kelas_template(template_id)
    return template_id.split("_", 2)[2]


def soal(nama: str, p: Mapping, topik: str, jenis: str, tingkat: int, teks: str, kunci: str,
         pengecoh: Sequence[C.Pengecoh], pembahasan: Sequence[str], svg: str = "") -> C.SoalLomba:
    """SoalLomba SASMO; `p` wajib memuat `kelas`. Kunci bilangan otomatis membawa `nilai`."""
    if kunci.isdigit() and not C.angka_sah(kunci, BANK_KELAS[p["kelas"]]):
        raise C.ParameterTidakSah(f"kunci {kunci!r} di luar rentang angka SASMO 0-{BATAS_ISIAN}")
    nilai = int(kunci) if kunci.isdigit() else None
    return C.SoalLomba(template_id=id_template(p["kelas"], nama), topik=topik, jenis=jenis, tingkat=tingkat,
                       teks=teks, svg=svg, kunci=kunci, pengecoh=tuple(pengecoh), pembahasan=tuple(pembahasan),
                       parameter=C.kanonik(p), nilai=nilai)


def nama_anak(p: Mapping, kunci: str = "nama") -> str:
    return C.NAMA_ANAK[p[kunci] % len(C.NAMA_ANAK)]


def nama_berbeda(rng: random.Random, banyak: int) -> list:
    """Indeks `banyak` nama sintetis berbeda (untuk cerita dengan beberapa tokoh)."""
    return rng.sample(range(len(C.NAMA_ANAK)), banyak)


@dataclass(frozen=True)
class Keluarga:
    """Satu jenis soal SASMO untuk beberapa kelas.

    `sampler(rng, kelas)` wajib mengembalikan dict yang memuat `kelas`; `bangun(p)` dan `verifikator(p)`
    membaca kelas dari `p`. `tingkat` boleh satu angka atau peta per kelas (soal yang sama terasa lebih mudah
    di kelas atas).
    """

    nama: str
    topik: str
    jenis: str
    tingkat: Union[int, Mapping[int, int]]
    kelas: Tuple[int, ...]
    sampler: Callable[[random.Random, int], Dict]
    bangun: Callable[[Mapping], C.SoalLomba]
    verifikator: Callable[[Mapping], str]

    def tingkat_kelas(self, kelas: int) -> int:
        return self.tingkat if isinstance(self.tingkat, int) else self.tingkat[kelas]


def _sampler_kelas(keluarga: Keluarga, kelas: int) -> Callable[[random.Random], Dict]:
    def sampler(rng: random.Random) -> Dict:
        p = keluarga.sampler(rng, kelas)
        if p.get("kelas") != kelas:
            raise ValueError(f"sampler {keluarga.nama!r} wajib mengisi kelas {kelas}")
        return p
    return sampler


def template_keluarga(keluarga: Keluarga) -> Tuple[C.Template, ...]:
    """Satu `C.Template` per kelas keluarga ini (belum didaftarkan ke `C.REGISTRY`)."""
    hasil = []
    for kelas in keluarga.kelas:
        if kelas not in KELAS:
            raise ValueError(f"kelas SASMO tidak dikenal: {kelas!r}")
        hasil.append(C.Template(
            id=id_template(kelas, keluarga.nama), topik=keluarga.topik, jenis=keluarga.jenis,
            tingkat=keluarga.tingkat_kelas(kelas), sampler=_sampler_kelas(keluarga, kelas),
            bangun=keluarga.bangun, verifikator=keluarga.verifikator,
            keluarga=f"{AWALAN_ID}k_{keluarga.nama}", bank=BANK_KELAS[kelas]))
    return tuple(hasil)


def _cek_kelas(s: C.SoalLomba) -> int:
    kelas = kelas_template(s.template_id)
    if s.topik not in TOPIK:   # C.validasi_soal menerima semua topik program; topik per bank dicek di sini
        raise ValueError(f"topik SASMO tidak dikenal: {s.topik!r}")
    data = json.loads(s.parameter)
    if not isinstance(data, dict) or data.get("kelas") != kelas:
        raise ValueError("parameter soal SASMO wajib memuat kelas yang sama dengan id template")
    return kelas


def validasi_soal(s: C.SoalLomba) -> None:
    """`C.validasi_soal` dengan bank kelas soal ini (5 pilihan, angka 0–9999), ditambah cek kelas di parameter."""
    C.validasi_soal(s, BANK_KELAS[_cek_kelas(s)])


def buat_soal(template: C.Template, rng: random.Random, maks_percobaan: int = C.MAKS_PERCOBAAN) -> C.SoalLomba:
    """`C.buat_soal` (validasi per bank) ditambah cek kelas di parameter."""
    s = C.buat_soal(template, rng, maks_percobaan)
    _cek_kelas(s)
    return s
