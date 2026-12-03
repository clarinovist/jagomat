"""CETAK-1 (K2): laporan Peta v4 dan Laporan Perkembangan tercetak tepat 2 halaman A4.

Data sintetis saja. Halaman dihitung dari PDF hasil Chrome headless (profil terisolasi) untuk data pendek dan panjang.
Tes dilewati bila Chrome tidak tersedia di mesin; aturan CSS cetak tetap diperiksa tanpa browser sebagai cadangan.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import laporan_perkembangan as lp  # noqa: E402
import orang_tua_pages  # noqa: E402
import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_ortu_pages as halaman  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
KANDIDAT_CHROME = (
    os.environ.get("CETAK_CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("google-chrome-stable") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
)
CHROME = next((k for k in KANDIDAT_CHROME if k and Path(k).exists()), None)
butuh_chrome = pytest.mark.skipif(CHROME is None, reason="Chrome/Chromium tidak tersedia untuk mencetak PDF")

MATERI = ("Berhitung", "Pengukuran", "Geometri datar")
PAKET = {"hadir": 8, "jumlah": 8, "tugas": 2, "tugas_terkirim": 2, "bintang": 5,
         "lencana": ["rajin"], "topik": ["Pecahan"]}
SIMBOL = "SBSSSBSBSSS-BBB"
DETIK = (30, 20, 40, 5, 25, 15, 50, 18, 33, 8, 44, None, 22, 9, 28)
KODE = ("K", None, "H", "B", "K", None, "E", None, "K", "N", "B", None, None, None, None)
TINGKAT = (1, 2, 3, 2, 2, 4, 4, 1, 3, 1, 2, 3, 4, 3, 4)


def _ringkasan(jumlah: int) -> dict:
    return {
        "status": "selesai", "kelas": 4, "skor": 60, "kategori": "Cukup baik", "jumlah_soal": jumlah,
        "selesai_pada": "2026-11-18 09:00:00", "ringkasan_kuat": ["Berhitung"],
        "ringkasan_perlu": ["Geometri datar"],
        "per_materi": [{"materi": "Berhitung", "benar": 5, "total": 5},
                       {"materi": "Pengukuran", "benar": 2, "total": 5},
                       {"materi": "Geometri datar", "benar": 2, "total": 5}],
        "bahan": "ada", "hari_tersisa": 20,
    }


def _butir(nomor: int, simbol: str, detik, kode, tingkat) -> dict:
    dijawab = simbol != "-"
    benar = int(simbol == "B") if dijawab else None
    jenis = pjk.jenis_kesalahan(kode, detik) if dijawab and benar == 0 else None
    return {"nomor": nomor, "dijawab": dijawab, "benar": benar, "detik": detik, "ganti": 0,
            "materi": MATERI[(nomor - 1) % len(MATERI)], "tingkat": tingkat, "jenis": jenis}


def _peta(simbol=SIMBOL, tingkat=TINGKAT, detik=DETIK, kode=KODE) -> dict:
    soal = [_butir(n, s, d, k, t) for n, (s, d, k, t) in enumerate(zip(simbol, detik, kode, tingkat), start=1)]
    return snap.bangun(_ringkasan(len(soal)), proses={"soal": soal, "durasi_detik": 900})


def _peta_panjang() -> dict:
    return _peta(simbol=SIMBOL + "SBSBSBSSS",
                 detik=DETIK + (12, 60, 4, 30, 18, 25, 50, 9, 40),
                 kode=KODE + (None, "K", "B", "H", None, "E", "K", None, "N"),
                 tingkat=TINGKAT + (1, 2, 3, 4, 2, 3, 1, 4, 2))


def _peta_pendek() -> dict:
    return _peta(simbol=SIMBOL[:9], detik=DETIK[:9], kode=KODE[:9], tingkat=TINGKAT[:9])


def _blok_peta(isi: dict) -> str:
    return halaman.blok_peta({"isi": isi, "catatan": "Catatan sintetis untuk uji cetak.\n\nBaris kedua.",
                              "diterbitkan": "2026-11-24 15:00:00"})


def _data_perkembangan(lengkap=None, jumlah: int = 8) -> dict:
    data = {
        "awal": {"skor": 25, "kategori": "Perlu pendampingan",
                 "ringkasan": {"kuat": [], "perlu": ["Pecahan", "Pengukuran"]},
                 "selesai_pada": "2026-11-14T02:00:00"},
        "akhir": {"skor": 60, "kategori": "Berkembang",
                  "ringkasan": {"kuat": ["Pecahan"], "perlu": ["Pengukuran"]},
                  "selesai_pada": "2026-12-26T02:00:00"},
        "paket": {**PAKET, "jumlah": jumlah},
        "per_materi": {
            "baris": [
                {"materi": "Pecahan", "awal": 1, "akhir": 4, "total": 4, "dilatih": "Dilatih di sesi 1–4",
                 "status": "Dikuasai"},
                {"materi": "Pengukuran", "awal": 1, "akhir": 2, "total": 4, "dilatih": "Dilatih di sesi 5–8",
                 "status": "Ikut naik"},
            ],
            "berikutnya": "Pengukuran, satu soal satuan campuran per hari.",
        },
    }
    if lengkap is not None:
        data["lengkap"] = lengkap
    return data


def _lengkap() -> dict:
    return {
        "riwayat": [{"label": "Cek pertama", "skor": 25, "waktu": "2026-11-14T02:00:00"},
                    {"label": "Cek ulang 1", "skor": 45, "waktu": "2026-12-01T02:00:00"},
                    {"label": "Cek ulang 2", "skor": 60, "waktu": "2026-12-26T02:00:00"}],
        "aspek": [[{"tingkat": t, "benar": 1, "total": 2} for t in (4, 3, 2, 1)],
                  [{"tingkat": t, "benar": 2, "total": 2} for t in (4, 3, 2, 1)]],
        "perilaku": [{"dilewati": 3, "rata_detik": 48, "cepat": 4},
                     {"dilewati": 0, "rata_detik": 55, "cepat": 1}],
        "catatan": {"teks": "Sudah percaya diri. Latihan pecahan dilanjutkan sedikit lagi."},
    }


def _data_penuh() -> dict:
    """Kasus terberat susunan mockup 4 Des: 5 materi, 4 aspek, 4 ubin perilaku, 5 urutan, catatan guru panjang."""
    nama = ("Bilangan dasar", "Pecahan", "Pengukuran", "Data & diagram", "Geometri")
    baris = [{"materi": m, "awal": a, "akhir": b, "total": 4, "dilatih": "Dilatih di sesi 1–8", "status": "Mulai terbentuk"}
             for m, a, b in zip(nama, (0, 0, 1, 1, 3), (1, 2, 2, 1, 3))]
    data = _data_perkembangan(_lengkap(), jumlah=12)
    data["akhir"]["ringkasan"] = {"kuat": [], "perlu": list(nama[:2])}
    data["per_materi"] = {"baris": baris, "berikutnya": "setelah 12 sesi lagi, untuk melihat apakah Pecahan sudah dikuasai.",
                          "kelas": 4}
    data["guru"] = "Kak Guru Sintetis"
    data["lengkap"] = {**data["lengkap"],
                       "aspek": ([{"tingkat": t, "benar": 1, "total": 5} for t in (1, 2, 3, 4)],
                                 [{"tingkat": t, "benar": 3, "total": 5} for t in (1, 2, 3, 4)]),
                       "perilaku": ({"dilewati": 3, "jumlah": 20, "cepat": 4, "ganti": 1, "maks_ganti": 1,
                                     "durasi_detik": 1500},
                                    {"dilewati": 0, "jumlah": 20, "cepat": 0, "ganti": 5, "maks_ganti": 2,
                                     "durasi_detik": 1700}),
                       "catatan": {"teks": "Catatan sintetis panjang untuk uji cetak. " * 14}}
    return data


def _dokumen(badan: str) -> bytes:
    return orang_tua_pages._dokumen(badan)


def _cetak(html: bytes, tmp_path: Path, nama: str) -> Path:
    masuk = tmp_path / f"{nama}.html"
    masuk.write_bytes(html)
    pdf = tmp_path / f"{nama}.pdf"
    hasil = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={tmp_path / ('profil-' + nama)}",
         "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
         "--no-pdf-header-footer", f"--print-to-pdf={pdf}", masuk.as_uri()],
        capture_output=True, timeout=120,
    )
    assert hasil.returncode == 0, hasil.stderr.decode("utf-8", "replace")[-800:]
    assert pdf.is_file() and pdf.stat().st_size > 0
    return pdf


def _jumlah_halaman(pdf: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf.read_bytes()))


def _ukuran_a4(pdf: Path) -> tuple:
    cocok = re.search(rb"/MediaBox\s*\[\s*0(?:\.0+)?\s+0(?:\.0+)?\s+([\d.]+)\s+([\d.]+)\s*\]",
                      pdf.read_bytes())
    assert cocok, "MediaBox tidak ditemukan di PDF"
    return float(cocok.group(1)), float(cocok.group(2))


@butuh_chrome
@pytest.mark.parametrize("nama,bangun", [("pendek", _peta_pendek), ("tipikal", _peta), ("panjang", _peta_panjang)])
def test_peta_v4_pdf_tepat_dua_halaman_a4(tmp_path, nama, bangun):
    pdf = _cetak(_dokumen(_blok_peta(bangun())), tmp_path, "peta-" + nama)
    assert _jumlah_halaman(pdf) == 2
    lebar, tinggi = _ukuran_a4(pdf)
    assert abs(lebar - 595.28) < 1.5 and abs(tinggi - 841.89) < 1.5


@butuh_chrome
@pytest.mark.parametrize("nama,data", [
    ("lengkap", lambda: _data_perkembangan(_lengkap(), jumlah=12)),
    ("tanpa-lengkap", lambda: _data_perkembangan()),
    ("mockup-penuh", lambda: _data_penuh()),
])
def test_laporan_perkembangan_pdf_tepat_dua_halaman_a4(tmp_path, nama, data):
    blok = lp.kartu_html(data(), "Alfa", "JM-K7P-4QX")
    pdf = _cetak(_dokumen(blok), tmp_path, "perkembangan-" + nama)
    assert _jumlah_halaman(pdf) == 2
    lebar, tinggi = _ukuran_a4(pdf)
    assert abs(lebar - 595.28) < 1.5 and abs(tinggi - 841.89) < 1.5


def test_aturan_cetak_peta_dan_perkembangan_terkunci_tanpa_browser():
    """Cadangan cepat: pemecah halaman dan pemadatan cetak tetap ada walau Chrome tidak tersedia."""
    import peta_style_laporan_v4 as gaya4
    assert "@page laporan-v4 { size: A4 portrait; margin: 8mm; }" in gaya4.GAYA_CETAK_V4
    assert "break-before: page" in gaya4.GAYA_CETAK_V4
    assert "break-inside: avoid" in gaya4.GAYA_CETAK_V4

    gaya = lp.GAYA
    assert "@page { size: A4 portrait; margin: 8mm; }" in gaya
    assert ".lp-hal2 { break-before: page; }" in gaya
    assert ".lp-dua" in gaya and "@container lp-kartu" in gaya
