"""Format sesi per bank soal Mode Lomba: data, bukan konstanta perakit (langkah 1 Bank Soal OSN).

Tiap bank punya satu `FormatBank`: topik (urut), format Latihan, dan format Simulasi. Perakit (`contest_session`)
membaca format dari sini, sehingga bank lain (mis. OSN: 5 topik, Simulasi 30 PG) bisa dirakit oleh perakit yang sama.
`FORMAT_COREXIS` memuat nilai yang dipakai Corexis sekarang; perilaku Corexis tidak boleh berubah (golden di __tests__).
Murni: tanpa I/O. Hanya mengimpor `contest_core` (topik, nama bank) dan `contest_paket` (angka wajib Corexis).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Sequence, Tuple

import contest_core as C
import contest_paket as PK

PasanganBatas = Tuple[Tuple[int, Tuple[int, int]], ...]   # ((tingkat, (minimal, maksimal)), ...), tuple agar beku
PasanganSebaran = Tuple[Tuple[str, int], ...]              # ((topik, jumlah soal), ...), urut topik bank
RentangIsian = Tuple[int, int]                             # (minimal, maksimal) isian yang bisa dirakit
PasanganBobot = Tuple[Tuple[int, float], ...]             # ((tingkat, bobot), ...)
PasanganPoin = Tuple[Tuple[str, Tuple[float, float, float]], ...]   # ((jenis, (benar, salah, kosong)), ...)

# Bank event program baru (keputusan Pemilik 13 Des 2026). Template OSN dimiliki bank template `C.BANK_OSN`;
# `contest_bank.pool` menandai ulang template ke bank event supaya format terbaca dari pool.
BANK_OSN_K = "osn_k"
BANK_OSN_P = "osn_p"


@dataclass(frozen=True)
class FormatLatihan:
    jumlah_soal: int
    isian_bawaan: int
    isian_rentang: RentangIsian
    soal_per_topik_dasar: int          # tiap topik minimal sekian soal; sisanya dibagi ke topik berbeda
    batas_per_tingkat: PasanganBatas   # banyak soal tiap tingkat
    maks_inggris: int
    jenis_utama: str = C.JENIS_PG      # jenis mayoritas; "isian_*" = banyak soal jenis LAIN (sisipan) per sesi


@dataclass(frozen=True)
class FormatSimulasi:
    jumlah_soal: int
    sebaran: PasanganSebaran           # jumlah soal tiap topik (tetap, bukan hasil acak)
    isian_bawaan: int
    isian_rentang: RentangIsian
    min_topik_isian: int               # isian harus tersebar di minimal sekian topik
    maks_isian_per_topik: int
    maks_pakai_jenis: int              # satu keluarga template paling banyak sekian kali per sesi
    maks_inggris: int
    batas_per_tingkat: PasanganBatas
    jenis_utama: str = C.JENIS_PG      # jenis mayoritas; "isian_*" = banyak soal jenis LAIN (sisipan) per sesi
    # Perakit khusus (mis. SASMO: section A/B, kurva tingkat per nomor): fn(seed, pool, tanda_terlarang, format_bank)
    # -> contest_session.Sesi. None = perakit generik `contest_session`.
    perakit: Optional[Callable] = None


@dataclass(frozen=True)
class AturanSkor:
    """Penilaian satu sesi: nilai = awal + jumlah bobot[tingkat] x poin[jenis][hasil], dibatasi lantai.

    Corexis: semua bobot 1 dan poin benar 1 -> nilai = banyak benar, maks = banyak soal (perilaku lama).
    """
    awal: float = 0.0
    bobot_tingkat: PasanganBobot = ((1, 1.0), (2, 1.0), (3, 1.0))
    poin: PasanganPoin = ((C.JENIS_PG, (1.0, 0.0, 0.0)), (C.JENIS_ISIAN, (1.0, 0.0, 0.0)))
    lantai: Optional[float] = None


def nilai_sesi(aturan: AturanSkor, butir: Sequence[Tuple[str, int, bool, bool]]) -> Tuple[float, float]:
    """(nilai, maks) untuk `butir` = (jenis, tingkat, benar, kosong). Kosong menang atas benar (tak terjawab)."""
    bobot = dict(aturan.bobot_tingkat)
    poin = dict(aturan.poin)
    nilai = maks = aturan.awal
    for jenis, tingkat, benar, kosong in butir:
        b_benar, b_salah, b_kosong = poin[jenis]
        faktor = bobot[tingkat]
        maks += faktor * b_benar
        nilai += faktor * (b_kosong if kosong else b_benar if benar else b_salah)
    if aturan.lantai is not None:
        nilai = max(nilai, aturan.lantai)
    return nilai, maks


SKOR_BIASA = AturanSkor()
# OSN (Panduan OSN 2026): mudah 1, sedang 1,25, sulit 1,5; salah atau kosong 0, tanpa minus.
SKOR_OSN = AturanSkor(bobot_tingkat=((1, 1.0), (2, 1.25), (3, 1.5)))
# SASMO (keputusan Pemilik 13 Des 2026): skor awal 15; bagian A pilihan ganda +2 benar, -1 salah, 0 kosong;
# bagian B isian +4 benar, 0 salah/kosong; lantai 0. Simulasi 15 PG + 10 isian -> maks 15 + 30 + 40 = 85.
SKOR_SASMO = AturanSkor(awal=15.0, poin=((C.JENIS_PG, (2.0, -1.0, 0.0)), (C.JENIS_ISIAN, (4.0, 0.0, 0.0))),
                        lantai=0.0)


@dataclass(frozen=True)
class FormatBank:
    id: str
    topik: Tuple[str, ...]
    latihan: FormatLatihan
    simulasi: FormatSimulasi
    skor_simulasi: AturanSkor = SKOR_BIASA
    skor_latihan: AturanSkor = SKOR_BIASA
    label_topik: Tuple[Tuple[str, str], ...] = ()   # label khusus program; kosong = `C.LABEL_TOPIK`
    nama_skor: str = "Skor"                         # nama skor berbobot di layar hasil (mis. "Skor OSN")

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id format bank wajib diisi")
        if sum(jumlah for _, jumlah in self.simulasi.sebaran) != self.simulasi.jumlah_soal:
            raise ValueError("jumlah sebaran topik Simulasi harus sama dengan jumlah soal Simulasi")
        if tuple(topik for topik, _ in self.simulasi.sebaran) != self.topik:
            raise ValueError("topik sebaran Simulasi harus sama dan urut dengan topik bank")
        _periksa_isian_bawaan("Latihan", self.latihan.isian_rentang, self.latihan.isian_bawaan)
        _periksa_isian_bawaan("Simulasi", self.simulasi.isian_rentang, self.simulasi.isian_bawaan)
        for fm in (self.latihan, self.simulasi):
            if fm.jenis_utama not in C.JENIS:
                raise ValueError(f"jenis utama tidak dikenal: {fm.jenis_utama!r}")

    def label(self, topik: str) -> str:
        """Label topik untuk tampilan: label program bila ada, lalu label umum, lalu id."""
        return dict(self.label_topik).get(topik) or C.LABEL_TOPIK.get(topik, topik)


def _periksa_isian_bawaan(mode: str, rentang: RentangIsian, bawaan: int) -> None:
    lo, hi = rentang
    if not lo <= bawaan <= hi:
        raise ValueError(f"isian bawaan {mode} {bawaan} di luar rentang {lo} sampai {hi}")


FORMAT_COREXIS = FormatBank(
    id="corexis",
    topik=C.TOPIK,
    latihan=FormatLatihan(
        jumlah_soal=PK.JUMLAH_SOAL_WAJIB,
        isian_bawaan=PK.JUMLAH_ISIAN_WAJIB,
        isian_rentang=PK.ISIAN_LATIHAN_RENTANG,
        soal_per_topik_dasar=2,
        batas_per_tingkat=((1, (2, 4)), (2, (2, 5)), (3, (2, 4))),
        maks_inggris=1,
    ),
    simulasi=FormatSimulasi(
        jumlah_soal=PK.JUMLAH_SOAL_SIMULASI_WAJIB,
        sebaran=(("bilangan", 9), ("operasi", 9), ("pengukuran", 8), ("bangun", 9)),   # ikut PDF contoh lomba
        isian_bawaan=PK.JUMLAH_ISIAN_SIMULASI_WAJIB,
        isian_rentang=PK.ISIAN_SIMULASI_RENTANG,
        min_topik_isian=3,
        maks_isian_per_topik=2,
        maks_pakai_jenis=2,
        maks_inggris=2,
        batas_per_tingkat=((1, (7, 14)), (2, (7, 17)), (3, (7, 14))),   # Latihan x3,5 dibulatkan
    ),
)

def _sebaran_rata(topik: Tuple[str, ...], per_topik: int) -> PasanganSebaran:
    return tuple((t, per_topik) for t in topik)


# OSN-K (Panduan 2026): 30 soal pilihan ganda, 60 menit, 5 topik silabus. Latihan 10 PG (2 per topik).
FORMAT_OSN_K = FormatBank(
    id=BANK_OSN_K,
    topik=C.TOPIK_OSN,
    latihan=FormatLatihan(
        jumlah_soal=10, isian_bawaan=0, isian_rentang=(0, 0), soal_per_topik_dasar=2,
        batas_per_tingkat=((1, (2, 4)), (2, (3, 6)), (3, (2, 4))), maks_inggris=0,
    ),
    simulasi=FormatSimulasi(
        jumlah_soal=30, sebaran=_sebaran_rata(C.TOPIK_OSN, 6), isian_bawaan=0, isian_rentang=(0, 0),
        min_topik_isian=0, maks_isian_per_topik=0, maks_pakai_jenis=2, maks_inggris=0,
        batas_per_tingkat=((1, (6, 12)), (2, (9, 16)), (3, (6, 12))),
    ),
    skor_simulasi=SKOR_OSN,
    nama_skor="Skor OSN",
)

# OSN-P (Panduan 2026): 20 soal isian singkat, 60 menit. Latihan 10 isian (2 per topik).
FORMAT_OSN_P = FormatBank(
    id=BANK_OSN_P,
    topik=C.TOPIK_OSN,
    latihan=FormatLatihan(
        jumlah_soal=10, isian_bawaan=0, isian_rentang=(0, 0), soal_per_topik_dasar=2,
        batas_per_tingkat=((1, (2, 4)), (2, (3, 6)), (3, (2, 4))), maks_inggris=0, jenis_utama=C.JENIS_ISIAN,
    ),
    simulasi=FormatSimulasi(
        jumlah_soal=20, sebaran=_sebaran_rata(C.TOPIK_OSN, 4), isian_bawaan=0, isian_rentang=(0, 0),
        min_topik_isian=0, maks_isian_per_topik=0, maks_pakai_jenis=2, maks_inggris=0,
        batas_per_tingkat=((1, (3, 8)), (2, (6, 12)), (3, (4, 9))), jenis_utama=C.JENIS_ISIAN,
    ),
    skor_simulasi=SKOR_OSN,
    nama_skor="Skor OSN",
)


def _rakit_sasmo(seed, pool, tanda_terlarang, format_bank):
    """Perakit Simulasi SASMO (bagian A/B); diimpor saat dipakai supaya tidak melingkar dengan `contest_session`."""
    import contest_session_sasmo
    return contest_session_sasmo.rakit_simulasi(seed, pool, tanda_terlarang, format_bank)


def _format_sasmo(bank_id: str) -> FormatBank:
    """SASMO per kelas: Simulasi 25 soal (15 PG A-E + 10 isian 0..9999, 5 per topik), Latihan 7 PG + 3 isian.

    Simulasi dirakit `contest_session_sasmo` (bagian A/B); sebaran 5 per topik di bawah hanya untuk perakit generik.
    """
    return FormatBank(
        id=bank_id,
        topik=C.TOPIK_SASMO,
        latihan=FormatLatihan(
            jumlah_soal=10, isian_bawaan=3, isian_rentang=(3, 3), soal_per_topik_dasar=2,
            batas_per_tingkat=((1, (2, 4)), (2, (3, 6)), (3, (2, 4))), maks_inggris=0,
        ),
        simulasi=FormatSimulasi(
            jumlah_soal=25, sebaran=_sebaran_rata(C.TOPIK_SASMO, 5), isian_bawaan=10, isian_rentang=(10, 10),
            min_topik_isian=4, maks_isian_per_topik=3, maks_pakai_jenis=2, maks_inggris=0,
            batas_per_tingkat=((1, (5, 12)), (2, (7, 14)), (3, (5, 11))), perakit=_rakit_sasmo,
        ),
        skor_simulasi=SKOR_SASMO,      # Latihan (10 soal) tetap skor biasa, seperti OSN; skor 85 hanya Simulasi
        nama_skor="Skor SASMO",
    )


FORMAT_SASMO = {bank: _format_sasmo(bank) for bank in C.BANK_SASMO_KELAS}

FORMAT_PER_BANK = {
    C.BANK_LEVEL_1: FORMAT_COREXIS, C.BANK_LEVEL_2: FORMAT_COREXIS,
    BANK_OSN_K: FORMAT_OSN_K, BANK_OSN_P: FORMAT_OSN_P,
    **FORMAT_SASMO,
}


def format_untuk_bank(bank_id: str) -> FormatBank:
    """Format milik `bank_id`; bank yang tidak dikenal -> KeyError."""
    return FORMAT_PER_BANK[bank_id]


def format_untuk_pool(pool: Iterable[C.Template]) -> FormatBank:
    """Format yang dipakai satu pool: bank tiap template harus memakai format yang sama.

    Pool kosong -> FORMAT_COREXIS. Lebih dari satu format berbeda -> ValueError (sesi tidak boleh campur format).
    """
    formats = {format_untuk_bank(template.bank) for template in pool}
    if not formats:
        return FORMAT_COREXIS
    if len(formats) > 1:
        raise ValueError("pool memuat template dari bank dengan format berbeda")
    (satu,) = formats
    return satu


def isian_efektif(rentang: RentangIsian, bawaan: int, jumlah_isian: Optional[int]) -> int:
    """Jumlah isian yang dipakai perakit untuk satu event.

    None -> bawaan. Rentang tetap (lo == hi) selalu lo: format berisian tetap mengabaikan nilai event.
    Selain itu nilai harus bilangan bulat (bukan bool) di dalam rentang, atau ValueError.
    """
    lo, hi = rentang
    if jumlah_isian is None:
        return bawaan
    if lo == hi:
        return lo
    if type(jumlah_isian) is not int or not lo <= jumlah_isian <= hi:
        raise ValueError(f"jumlah isian {jumlah_isian!r} di luar rentang {lo} sampai {hi}")
    return jumlah_isian


# --- Skor berbobot satu sesi tersimpan --------------------------------------------------------------

# Bank template program -> bank event menurut jenis soal mayoritas (template OSN dipakai OSN-K dan OSN-P).
_BANK_EVENT_TEMPLATE = {C.BANK_OSN: {C.JENIS_PG: BANK_OSN_K, C.JENIS_ISIAN: BANK_OSN_P}}


@dataclass(frozen=True)
class SkorBobot:
    nama: str
    nilai: float
    maks: float


def format_untuk_sesi(butir: Sequence[Tuple[str, str]]) -> Optional[FormatBank]:
    """Format sesi dari (template_id, jenis) soalnya; None bila template tak dikenal atau campur bank.

    Dibaca dari bank TEMPLATE yang tersimpan per soal, bukan dari bank event saat ini, jadi sesi lama tidak berubah
    nilainya bila admin mengganti bank event.
    """
    bank = set()
    for template_id, _ in butir:
        template = C.REGISTRY.get(template_id)
        if template is None:
            return None
        bank.add(template.bank)
    if len(bank) != 1:
        return None
    (pemilik,) = bank
    if pemilik in _BANK_EVENT_TEMPLATE:
        jenis = [j for _, j in butir]
        utama = max(_BANK_EVENT_TEMPLATE[pemilik], key=jenis.count)
        return FORMAT_PER_BANK[_BANK_EVENT_TEMPLATE[pemilik][utama]]
    return FORMAT_PER_BANK.get(pemilik)


def skor_bobot_sesi(mode: str, butir: Sequence[Tuple[str, str, int, bool, bool]]) -> Optional[SkorBobot]:
    """Skor berbobot untuk butir (template_id, jenis, tingkat, benar, kosong); None bila format memakai skor biasa."""
    fmt = format_untuk_sesi([(t, j) for t, j, _, _, _ in butir])
    if fmt is None:
        return None
    aturan = fmt.skor_simulasi if mode == PK.MODE_SIMULASI else fmt.skor_latihan
    if aturan == SKOR_BIASA:
        return None
    nilai, maks = nilai_sesi(aturan, [(j, t, b, k) for _, j, t, b, k in butir])
    return SkorBobot(fmt.nama_skor, nilai, maks)


def isian_nyata(fmt: FormatBank, mode: str, isian_event: int) -> int:
    """Banyak soal isian yang benar-benar dirakit untuk `mode` (rentang tetap mengabaikan nilai event).

    Untuk format berjenis utama isian (OSN-P), angka isian format = banyak sisipan pilihan ganda, jadi isian nyata =
    jumlah soal dikurangi sisipan itu.
    """
    bagian = fmt.simulasi if mode == PK.MODE_SIMULASI else fmt.latihan
    sisipan = isian_efektif(bagian.isian_rentang, bagian.isian_bawaan, isian_event)
    return bagian.jumlah_soal - sisipan if bagian.jenis_utama == C.JENIS_ISIAN else sisipan


def angka_skor(nilai: float) -> str:
    """12.75 -> "12,75"; 30.0 -> "30" (koma desimal Indonesia, tanpa nol di belakang)."""
    teks = f"{nilai:.2f}".rstrip("0").rstrip(".")
    return teks.replace(".", ",")
