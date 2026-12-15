"""Contoh publik Laporan Perkembangan (`/contoh-laporan-perkembangan`) dengan data SINTETIS.

Kartu yang tampil memakai `laporan_perkembangan.kartu_html`, renderer yang sama dengan halaman orang tua.
Data dibangun di kode dari angka per materi; tidak ada akses DB, sakelar, atau data anak nyata. Halaman 2 cetak
(`lengkap`) sengaja tidak ditampilkan: isi contoh ini yang disetujui Pemilik (3 Des 2026).
"""
from __future__ import annotations

import cek_gratis_skor
import cek_materi
import design_tokens as T
import funnel_pages as P
import laporan_perkembangan as lp
import laporan_perkembangan_materi as lpm
from orang_tua_style import GAYA_ORTU
from playful_style import GAYA_CERIA

JALUR = "/contoh-laporan-perkembangan"
COPY_TAUTAN = "Lihat contoh Laporan Perkembangan"
JUDUL_HALAMAN = "Contoh Laporan Perkembangan"
# Teks disetujui Pemilik 3 Des 2026 (setelah rilis 904e654c); pola `funnel_contoh`.
COPY_LABEL = (
    "Contoh dengan data sintetis. Nama dan angka di bawah fiktif, bukan hasil anak sungguhan. "
    "Laporan sungguhan berbeda untuk tiap anak."
)
NAMA_ANAK = "Contoh Anak"
NAMA_GURU = "Guru Contoh"
KELAS = 4
JUMLAH_SOAL_PER_MATERI = lpm.SOAL_PER_MATERI
SESI_PAKET = lpm.SESI_PAKET_BAWAAN
# "Kuat" = semua soal materi benar, sama dengan status "Sekarang dikuasai" di per materi (lpm), agar ringkasan
# dan baris per materi contoh tidak saling bertentangan.
BENAR_MIN_KUAT = lpm.SOAL_PER_MATERI
WAKTU_CEK_PERTAMA = "2026-11-02T03:00:00"  # UTC, 10.00 WIB
WAKTU_CEK_ULANG = "2026-11-30T03:00:00"  # UTC, 10.00 WIB
# Jumlah benar per kunci materi kelas 4 (urutan `cek_materi.urutan_materi`).
BENAR_PERTAMA = {"bilangan": 3, "pecahan": 1, "pengukuran": 2, "data": 3, "geometri": 2}
BENAR_ULANG = {"bilangan": 4, "pecahan": 3, "pengukuran": 2, "data": 3, "geometri": 4}
PAKET = {
    "hadir": 7,
    "jumlah": SESI_PAKET,
    "tugas": 8,
    "tugas_terkirim": 7,
    "bintang": 12,
    "lencana": [],
    "topik": ["Pecahan", "Pengukuran"],
}
_e = P._e
# Kartu dirancang untuk kolom halaman orang tua; tanpa batas ini grafik skor melebar penuh di layar lebar.
_GAYA_LEBAR = f".clp-isi {{ max-width: {T.LEBAR_KONTEN}; margin-inline: auto; }}"


def _per_nama(benar: dict) -> dict:
    return {cek_materi.NAMA_MATERI[kunci]: jumlah for kunci, jumlah in benar.items()}


def _ringkasan(benar: dict) -> dict:
    urut = [(cek_materi.NAMA_MATERI[k], benar[k]) for k in cek_materi.urutan_materi(KELAS)]
    return {
        "kuat": [nama for nama, jumlah in urut if jumlah >= BENAR_MIN_KUAT],
        "perlu": [nama for nama, jumlah in urut if jumlah < BENAR_MIN_KUAT],
    }


def _cek(benar: dict, waktu: str) -> dict:
    total = JUMLAH_SOAL_PER_MATERI * len(benar)
    skor = cek_gratis_skor.hitung_skor(sum(benar.values()), total)
    return {"skor": skor, "kategori": cek_gratis_skor.kategori_dari_skor(skor),
            "ringkasan": _ringkasan(benar), "selesai_pada": waktu}


def _per_materi() -> dict:
    urutan_perlu = _ringkasan(BENAR_ULANG)["perlu"]
    baris = lpm.susun(_per_nama(BENAR_PERTAMA), _per_nama(BENAR_ULANG), None, KELAS, False, urutan_perlu)
    return {"baris": baris, "berikutnya": lpm.cek_berikutnya(baris, urutan_perlu, SESI_PAKET), "kelas": KELAS}


def bangun_data() -> dict:
    """Data Laporan Perkembangan sintetis, bentuk sama dengan `cek_ulang.laporan` + `per_materi` (tanpa `lengkap`)."""
    return {
        "awal": _cek(BENAR_PERTAMA, WAKTU_CEK_PERTAMA),
        "akhir": _cek(BENAR_ULANG, WAKTU_CEK_ULANG),
        "paket": {**PAKET, "lencana": list(PAKET["lencana"]), "topik": list(PAKET["topik"])},
        "guru": NAMA_GURU,
        "per_materi": _per_materi(),
        "lengkap": None,
    }


def halaman_contoh_laporan() -> bytes:
    """Halaman publik contoh Laporan Perkembangan; tanpa DB, tanpa sesi."""
    kartu = lp.kartu_html(bangun_data(), NAMA_ANAK)
    isi = f"""{P._topbar(tautan_funnel=True)}
<main class="landing-bungkus-st funnel-halaman-st" id="konten" tabindex="-1">
<header class="funnel-bagian-st">
  <p class="funnel-alis-st">{_e(P.NAMA_PAKET)}</p>
  <h1 class="funnel-judul-halaman-st">{_e(JUDUL_HALAMAN)}</h1>
  <p class="funnel-contoh-label-st" role="note">{_e(COPY_LABEL)}</p>
</header>
<div class="funnel-alur-st clp-isi">
{kartu}
</div>
</main>
{P._footer(None)}"""
    return P._bungkus(JUDUL_HALAMAN, isi, css_tambahan=GAYA_CERIA + GAYA_ORTU + _GAYA_LEBAR)
