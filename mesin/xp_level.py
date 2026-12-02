"""XP dan Level anak (Fase F sisa mockup, keputusan Pemilik 30 Nov 2026, P3): versi PALING SEDERHANA.

- +10 XP per jawaban BENAR Latihan Harian, termasuk jawaban benar di Ulangi soal salah. Salah, tugas, login, dan
  klik tidak memberi XP.
- Tambahan +50 XP SEKALI per hari WIB bila target harian tercapai, dicatat di `xp_bonus` (bukan dihitung ulang dari
  status), supaya XP tidak turun bila status akses anak berubah.
- Naik level tiap 500 XP tetap: Level = XP // 500 + 1. Tampil "Level N · x / 500 XP", TANPA julukan.
- XP dari jawaban DIHITUNG dari jawaban tersimpan; bonus dibaca dari baris tersimpan. Tanpa migrasi.
- Hanya untuk anak itu sendiri (beranda murid) dan halaman orang tua miliknya; tidak ada papan peringkat.
- Di balik sakelar Pengaturan les `xp_level_aktif` (bawaan MATI) bersama sakelar `LATIHAN_HARIAN`.
Hanya SELECT pada koneksi pemanggil.
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Optional

import ulangi_salah

XP_PER_BENAR = 10
XP_PER_LEVEL = 500


@dataclass(frozen=True)
class Xp:
    total: int

    @property
    def level(self) -> int:
        return self.total // XP_PER_LEVEL + 1

    @property
    def dalam_level(self) -> int:
        return self.total % XP_PER_LEVEL

    @property
    def teks(self) -> str:
        return f"Level {self.level} · {self.dalam_level} / {XP_PER_LEVEL} XP"


def aktif() -> bool:
    import akses_harian
    import pengaturan_les
    return akses_harian.aktif() and pengaturan_les.nilai("xp_level_aktif") is True


def _benar_harian(kon, siswa_id: int) -> int:
    if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_jawaban'").fetchone() is None:
        return 0
    return int(kon.execute("SELECT COUNT(*) FROM harian_jawaban j JOIN harian_sesi s ON s.id = j.sesi_id "
                           "WHERE s.siswa_id = ? AND j.benar = 1", (siswa_id,)).fetchone()[0])


def hitung(kon, siswa_id: int) -> Xp:
    """XP anak ini dari jawaban benar Latihan Harian + Ulangi + bonus harian tersimpan (`siswa_id` dari sesi).

    Bonus dibaca apa adanya dari `xp_bonus`, bukan dihitung ulang dari status akses.
    """
    import xp_bonus
    return Xp(XP_PER_BENAR * (_benar_harian(kon, siswa_id) + ulangi_salah.jumlah_benar(kon, siswa_id))
              + xp_bonus.jumlah_xp(kon, siswa_id))


def untuk(kon, siswa_id: int) -> Optional[Xp]:
    """XP bila sakelar hidup; None (tanpa tampilan) bila mati."""
    return hitung(kon, siswa_id) if aktif() else None


def kartu_beranda(xp: Optional[Xp]) -> str:
    """Baris "Level N · x / 500 XP" + bilah kemajuan native `<progress>` untuk beranda murid; "" bila None."""
    if xp is None:
        return ""
    return ('<section class="murid-latihan-lain-st" aria-labelledby="judul-xp" style="margin-block-end: 1rem">'
            f'<div class="st-kartu"><h2 id="judul-xp">{html.escape(xp.teks)}</h2>'
            f'<progress max="{XP_PER_LEVEL}" value="{xp.dalam_level}" style="width:100%">{xp.dalam_level}</progress>'
            f'<p>{XP_PER_LEVEL - xp.dalam_level} XP lagi ke Level {xp.level + 1}. Tiap jawaban benar +{XP_PER_BENAR} XP.</p>'
            '</div></section>')


def baris_orang_tua(xp: Optional[Xp]) -> str:
    return "" if xp is None else f"<p>{html.escape(xp.teks)}</p>"
