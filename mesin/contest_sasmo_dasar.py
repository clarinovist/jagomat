"""Dasar template Simulasi SASMO (P3–P6): kelas, bank, topik, pengecoh, pembuat soal, dan pendaftar keluarga.

Format SASMO (25 soal, PG 5 opsi A–E, isian 0–9999, skor awal 15 dengan +2/−1 dan +4, maks 85) dan perakitnya
diatur lapisan format per bank (`contest_format_bank`) dan `contest_session_sasmo`. Modul ini hanya menyiapkan
soal: satu keluarga = satu generator dengan kenop kelas, dipecah menjadi satu `Template` per kelas
(bank template per kelas `sasmo_p3`..`sasmo_p6` milik `contest_core`, id `sasmo_p<kelas>_<nama>`). Soal orisinal berparameter dari analisis jenis
soal 2019–2024 (riset lokal), bukan salinan soal berhak cipta. Murni: tanpa DB, jaringan, atau LLM.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Callable, Dict, Mapping, Sequence, Tuple, Union

import contest_core as C

KELAS = (3, 4, 5, 6)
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
JUMLAH_PENGECOH = 4        # PG SASMO 5 opsi: kunci + 4 pengecoh
BATAS_ISIAN = 9999         # isian SASMO: bilangan bulat 0000–9999
MAKS_KUNCI = 60            # sama dengan batas kunci di contest_core._validasi_kunci
BATAS_NILAI_PG = BATAS_ISIAN   # bank SASMO: semua angka (kunci dan pengecoh PG) 0..9999 (C.rentang_nilai)
MAKS_TEKS = C.MAKS_TEKS
MAKS_LANGKAH = C.MAKS_LANGKAH


def _normal(teks: str) -> str:
    return " ".join(str(teks).split()).casefold()


def _bilangan_wajar(teks: str) -> bool:
    return teks.isdigit() and (teks == "0" or not teks.startswith("0")) and int(teks) <= BATAS_NILAI_PG


def ambil_pengecoh(kunci: str, kandidat: Sequence[C.Pengecoh]) -> Tuple[C.Pengecoh, ...]:
    """Empat pengecoh pertama yang sah dari `kandidat` (urut prioritas kesalahan paling khas).

    Membuang kandidat yang sama dengan kunci atau kembar setelah normalisasi; bila kunci bilangan, kandidat yang
    bukan bilangan bulat wajar juga dibuang. Kurang dari empat -> `C.ParameterTidakSah` (parameter diulang),
    jadi pengecoh tidak pernah diisi angka sembarang.
    """
    terpakai = {_normal(kunci)}
    hasil = []
    for pengecoh in kandidat:
        nilai = _normal(pengecoh.nilai)
        if not nilai or nilai in terpakai:
            continue
        if kunci.isdigit() and not _bilangan_wajar(pengecoh.nilai):
            continue
        terpakai.add(nilai)
        hasil.append(pengecoh)
        if len(hasil) == JUMLAH_PENGECOH:
            return tuple(hasil)
    raise C.ParameterTidakSah(f"pengecoh sah kurang dari {JUMLAH_PENGECOH} untuk kunci {kunci!r}")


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
    if kunci.isdigit() and not _bilangan_wajar(kunci):
        raise C.ParameterTidakSah(f"kunci {kunci!r} di luar rentang angka SASMO 0-{BATAS_NILAI_PG}")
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


def validasi_soal(s: C.SoalLomba) -> None:
    """Gerbang SASMO untuk satu soal (padanan `C.validasi_soal` dengan topik, isian 0–9999, dan 4 pengecoh)."""
    if s.topik not in TOPIK:
        raise ValueError(f"topik SASMO tidak dikenal: {s.topik!r}")
    if s.jenis not in C.JENIS or s.tingkat not in C.TINGKAT:
        raise ValueError("jenis atau tingkat tidak dikenal")
    if not s.template_id.startswith(AWALAN_ID):
        raise ValueError(f"id template SASMO wajib berawalan {AWALAN_ID!r}")
    if not isinstance(s.teks, str) or not s.teks.strip() or len(s.teks) > MAKS_TEKS:
        raise ValueError("teks soal kosong atau terlalu panjang")
    if "<" in s.teks or ">" in s.teks:
        raise ValueError("teks soal tidak boleh memuat markup")
    if not s.kunci.strip() or len(s.kunci) > MAKS_KUNCI:
        raise ValueError(f"kunci wajib 1-{MAKS_KUNCI} karakter")
    if not s.pembahasan or len(s.pembahasan) > MAKS_LANGKAH or any(
            not isinstance(b, str) or not b.strip() for b in s.pembahasan):
        raise ValueError("pembahasan wajib 1-8 langkah tidak kosong")
    if s.jenis == C.JENIS_ISIAN:
        if not (s.kunci.isdigit() and _bilangan_wajar(s.kunci) and int(s.kunci) <= BATAS_ISIAN):
            raise ValueError(f"kunci isian wajib bilangan bulat 0-{BATAS_ISIAN}: {s.kunci!r}")
        if s.pengecoh:
            raise ValueError("isian tidak punya pengecoh")
    else:
        if len(s.pengecoh) != JUMLAH_PENGECOH:
            raise ValueError(f"PG SASMO wajib {JUMLAH_PENGECOH} pengecoh")
        semua = [_normal(s.kunci)] + [_normal(x.nilai) for x in s.pengecoh]
        if len(set(semua)) != len(semua):
            raise ValueError("pilihan kembar")
        if any(not x.kesalahan.strip() for x in s.pengecoh):
            raise ValueError("pengecoh wajib punya hipotesis kesalahan")
        if s.kunci.isdigit() and not _bilangan_wajar(s.kunci):
            raise ValueError(f"kunci PG di luar rentang angka SASMO: {s.kunci!r}")
        if s.kunci.isdigit() and any(not _bilangan_wajar(x.nilai) for x in s.pengecoh):
            raise ValueError("pengecoh kunci bilangan wajib bilangan bulat wajar")
    if s.kunci.isdigit() and s.nilai != int(s.kunci):
        raise ValueError("nilai wajib sama dengan kunci")
    data = json.loads(s.parameter)
    if not isinstance(data, dict) or C.kanonik(data) != s.parameter or data.get("kelas") not in KELAS:
        raise ValueError("parameter harus objek JSON kanonik yang memuat kelas")
    if s.svg:
        C.validasi_svg(s.svg)


def buat_soal(template: C.Template, rng: random.Random, maks_percobaan: int = C.MAKS_PERCOBAAN) -> C.SoalLomba:
    """Padanan `C.buat_soal` untuk SASMO: ulang hanya saat ParameterTidakSah, soal cacat tidak ditutupi."""
    for _ in range(maks_percobaan):
        try:
            p = template.sampler(rng)
            s = template.bangun(p)
        except C.ParameterTidakSah:
            continue
        if (s.template_id, s.topik, s.jenis, s.tingkat) != (template.id, template.topik, template.jenis,
                                                           template.tingkat):
            raise ValueError(f"soal tidak cocok dengan metadata template {template.id!r}")
        if s.parameter != C.kanonik(p):
            raise ValueError(f"parameter soal bukan hasil sampler {template.id!r}")
        validasi_soal(s)
        return s
    raise C.GagalMembuatSoal(f"template {template.id!r} gagal setelah {maks_percobaan} percobaan")
