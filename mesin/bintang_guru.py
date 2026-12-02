"""Bintang guru (KP-32): reducer murni dari metrik mengajar ke bintang 1-5, lencana, dan peringkat Guru terbaik.

Tanpa DB, tanpa I/O. Rumus mengikuti mockup admin-baru: enam hal berbobot (hadir sesuai jadwal, jarang izin dan ganti
jadwal, tanpa keluhan, mau jadi pengganti, laporan sesi tepat waktu, murid lanjut paket). Beda dari mockup, dan sengaja:
hal yang BELUM punya sumber data (hadir, keluhan, laporan tepat waktu) bernilai None, bukan 0 dan bukan 100. Bintang
dihitung hanya dari hal yang tersedia dengan bobot dinormalkan ulang, dan baru tampil bila minimal MIN_KOMPONEN hal
tersedia (keputusan Pemilik lewat orkestrator 2 Des 2026). Hanya untuk admin: tidak pernah tampil ke murid, orang tua, atau
guru. Pembulatan memakai Fraction agar sama dengan Math.round mockup (setengah ke atas) tanpa derau float.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, Mapping, Optional, Sequence, Tuple

HADIR, IZIN, KELUHAN, PENGGANTI, LAPOR, LANJUT = "hadir", "izin", "keluhan", "pengganti", "lapor", "lanjut"
KOMPONEN = (HADIR, IZIN, KELUHAN, PENGGANTI, LAPOR, LANJUT)
LABEL_KOMPONEN = {
    HADIR: "hadir sesuai jadwal",
    IZIN: "jarang izin dan ganti jadwal",
    KELUHAN: "tanpa keluhan",
    PENGGANTI: "mau jadi pengganti",
    LAPOR: "laporan sesi tepat waktu",
    LANJUT: "murid lanjut paket",
}
BOBOT_BAWAAN: Dict[str, int] = {HADIR: 25, IZIN: 15, KELUHAN: 15, PENGGANTI: 10, LAPOR: 15, LANJUT: 20}
TOTAL_BOBOT = 100
MIN_KOMPONEN = 3
JUMLAH_TERBAIK = 3
HUKUMAN_IZIN = 15
HUKUMAN_UBAH = 10
SKOR_KELUHAN = 70
AMBANG_LENCANA_LANJUT = 80
PENUH = 100

LENCANA_TANPA_IZIN = "Tidak pernah izin atau ganti jadwal"
LENCANA_PENGGANTI = "Selalu siap jadi pengganti"
LENCANA_TANPA_KELUHAN = "Tanpa keluhan"
LENCANA_LANJUT = "Murid banyak lanjut paket"
COPY_BELUM_CUKUP = "Belum cukup data"


@dataclass(frozen=True)
class Metrik:
    """Metrik satu guru dalam satu bulan; None = sumber datanya belum ada atau tidak terbaca (bukan nol).

    izin/ubah: jumlah izin disetujui dan jumlah izin yang berujung jadwal ulang. pengganti: (diterima, ditanggapi).
    lanjut: (anak yang lanjut paket, anak yang paketnya berakhir dan sudah bisa dinilai). hadir/lapor: persen 0-100.
    keluhan: jumlah keluhan (0 = tidak ada).
    """

    izin: Optional[int] = None
    ubah: Optional[int] = None
    pengganti: Optional[Tuple[int, int]] = None
    lanjut: Optional[Tuple[int, int]] = None
    hadir: Optional[int] = None
    lapor: Optional[int] = None
    keluhan: Optional[int] = None


@dataclass(frozen=True)
class Hasil:
    nilai: Optional[float]
    tersedia: Tuple[str, ...]
    belum: Tuple[str, ...]
    lencana: Tuple[str, ...]

    @property
    def tampil(self) -> bool:
        return self.nilai is not None


def bobot_sah(bobot: Mapping[str, int]) -> bool:
    """Tepat enam kunci, tiap bobot bilangan bulat 0..100, jumlah 100."""
    return (set(bobot) == set(KOMPONEN) and all(type(v) is int and 0 <= v <= TOTAL_BOBOT for v in bobot.values())
            and sum(bobot.values()) == TOTAL_BOBOT)


def _rasio(pasangan: Optional[Tuple[int, int]]) -> Optional[Fraction]:
    if pasangan is None:
        return None
    benar, total = pasangan
    return None if total <= 0 else Fraction(PENUH * benar, total)


def skor_komponen(m: Metrik) -> Dict[str, Optional[Fraction]]:
    """Skor 0-100 per hal, atau None bila datanya tidak tersedia."""
    izin = None
    if m.izin is not None and m.ubah is not None:
        izin = Fraction(max(0, PENUH - m.izin * HUKUMAN_IZIN - m.ubah * HUKUMAN_UBAH))
    if m.pengganti is None:
        pengganti = None
    else:  # tidak pernah ditawari = tidak pernah menolak (sama dengan mockup)
        pengganti = Fraction(PENUH) if m.pengganti[1] <= 0 else _rasio(m.pengganti)
    return {
        HADIR: None if m.hadir is None else Fraction(m.hadir),
        IZIN: izin,
        KELUHAN: None if m.keluhan is None else Fraction(SKOR_KELUHAN if m.keluhan else PENUH),
        PENGGANTI: pengganti,
        LAPOR: None if m.lapor is None else Fraction(m.lapor),
        LANJUT: _rasio(m.lanjut),
    }


def lencana(m: Metrik) -> Tuple[str, ...]:
    """Lencana teks dari data yang tersedia; hal tanpa data tidak pernah menghasilkan lencana."""
    hasil = []
    if m.izin == 0 and m.ubah == 0:
        hasil.append(LENCANA_TANPA_IZIN)
    if m.pengganti is not None and m.pengganti[1] > 0 and m.pengganti[0] == m.pengganti[1]:
        hasil.append(LENCANA_PENGGANTI)
    if m.keluhan == 0:
        hasil.append(LENCANA_TANPA_KELUHAN)
    rasio = _rasio(m.lanjut)
    if rasio is not None and rasio >= AMBANG_LENCANA_LANJUT:
        hasil.append(LENCANA_LANJUT)
    return tuple(hasil)


def _bulatkan(nilai: Fraction) -> float:
    """Math.round(nilai * 10) / 10 (setengah ke atas) dengan pecahan eksak."""
    satuan = nilai * 10
    bawah = satuan.numerator // satuan.denominator
    naik = 1 if satuan - bawah >= Fraction(1, 2) else 0
    return (bawah + naik) / 10


def hitung(m: Metrik, bobot: Mapping[str, int] = BOBOT_BAWAAN) -> Hasil:
    """Bintang 1-5 (satu desimal) dari hal yang tersedia; kurang dari MIN_KOMPONEN hal = nilai None."""
    if not bobot_sah(bobot):
        raise ValueError("bobot bintang tidak sah")
    skor = skor_komponen(m)
    ada = tuple(k for k in KOMPONEN if skor[k] is not None)
    belum = tuple(k for k in KOMPONEN if skor[k] is None)
    pembagi = sum(bobot[k] for k in ada)
    if len(ada) < MIN_KOMPONEN or pembagi == 0:
        return Hasil(None, ada, belum, lencana(m))
    jumlah = sum(bobot[k] * skor[k] for k in ada) / pembagi
    return Hasil(_bulatkan(jumlah / 20), ada, belum, lencana(m))


def peringkat(hasil: Mapping[str, Hasil], nama: Mapping[str, str],
              jumlah: int = JUMLAH_TERBAIK) -> Sequence[str]:
    """Id guru terbaik: hanya yang bintangnya tampil, bintang menurun, lalu nama, lalu id (stabil)."""
    layak = [i for i, h in hasil.items() if h.tampil]
    layak.sort(key=lambda i: (-hasil[i].nilai, (nama.get(i) or "").casefold(), i))
    return tuple(layak[:jumlah])


def teks_cara_hitung(bobot: Mapping[str, int], belum: Sequence[str]) -> str:
    """Penjelasan "Cara menghitung bintang" yang jujur: bobot berlaku dan hal yang belum dihitung."""
    urut = ", ".join("%s (%d%%)" % (LABEL_KOMPONEN[k], bobot[k]) for k in KOMPONEN)
    teks = ("Bintang 1–5 dari enam hal: %s. Bobotnya bisa diubah di Sistem › Aturan les. Dihitung otomatis dari "
            "data mengajar, bukan dari penilaian admin." % urut)
    if belum:
        teks += (" Belum dihitung karena datanya belum ada atau fiturnya belum dinyalakan: %s. Bobot hal yang belum dihitung dibagi ke hal yang sudah "
                 "ada, dan bintang baru tampil bila minimal %d hal sudah ada." %
                 (", ".join(LABEL_KOMPONEN[k] for k in belum), MIN_KOMPONEN))
    return teks
