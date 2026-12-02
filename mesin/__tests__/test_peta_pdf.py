"""PDF vektor Peta Kemampuan: A4 dua halaman, tanpa header/footer browser. Data sintetis saja."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402
import peta_pdf  # noqa: E402

MATERI = ("Pengukuran", "Bilangan dasar", "Data & diagram", "Geometri", "Pecahan")
BENAR = (1, 2, 2, 2, 4)
SIMBOL = "".join("B" * n + "S" * (4 - n) for n in BENAR)


def _peta(*, catatan="", sistem=True):
    ringkasan = {
        "status": "selesai", "kelas": 3, "skor": 55, "kategori": "Perlu penguatan",
        "jumlah_soal": 20, "selesai_pada": "2026-12-02 09:00:00",
        "ringkasan_kuat": ["Pecahan"],
        "ringkasan_perlu": list(MATERI[:4]),
        "per_materi": [{"materi": m, "benar": b, "total": 4} for m, b in zip(MATERI, BENAR)],
        "bahan": "ada", "hari_tersisa": 20,
    }
    soal = []
    for n, (s, d, k, t) in enumerate(zip(SIMBOL, (10 + 7 * (i % 9) for i in range(20)),
                                         ((None, "K", "H", "B")[i % 4] for i in range(20)),
                                         ((1, 2, 3, 4)[i % 4] for i in range(20))), start=1):
        benar = int(s == "B")
        soal.append({"nomor": n, "dijawab": True, "benar": benar, "detik": d, "ganti": 0,
                     "materi": MATERI[(n - 1) // 4], "tingkat": t,
                     "jenis": pjk.jenis_kesalahan(k, d) if benar == 0 else None})
    isi = snap.bangun(ringkasan, proses={"soal": soal, "durasi_detik": 1080})
    return {"isi": isi, "catatan": catatan, "oleh_sistem": sistem}


def test_pdf_valid_dua_halaman_a4_tanpa_header_browser():
    pdf = peta_pdf.pdf_laporan(_peta())
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2
    assert re.search(rb"/MediaBox\s*\[0 0 595\.28 841\.89\]", pdf)
    for potongan in (b"Peta Kemampuan Matematika", b"Aspek berpikir", b"Jenis kesalahan",
                     b"Perilaku belajar", b"Yang bisa dilakukan di rumah", b"Rekomendasi pendampingan"):
        assert potongan in pdf
    for terlarang in (b"jagomat.id/murid", b"Halaman 1 dari", b"02/12/26", b"Pola kesalahan",
                      b"peringkat", b"persentil"):
        assert terlarang not in pdf


def test_catatan_guru_hanya_tampil_pada_jalur_manual():
    teks = "Catatan sintetis Guru untuk latihan minggu ini."
    manual = peta_pdf.pdf_laporan(_peta(catatan=teks, sistem=False))
    otomatis = peta_pdf.pdf_laporan(_peta(catatan=teks, sistem=True))
    assert teks.encode("cp1252") in manual
    assert teks.encode("cp1252") not in otomatis


def test_laporan_lama_tanpa_bagian_proses_tetap_bisa_diunduh():
    isi = snap.bangun({"status": "selesai", "kelas": 4, "skor": 47,
                       "kategori": "Perlu penguatan", "jumlah_soal": 2, "bahan": "ada",
                       "selesai_pada": "2026-11-18 09:00:00",
                       "per_materi": [{"materi": "Berhitung", "benar": 1, "total": 2}],
                       "ringkasan_kuat": [], "ringkasan_perlu": ["Berhitung"], "hari_tersisa": 30})
    pdf = peta_pdf.pdf_laporan({"isi": isi, "oleh_sistem": True})
    assert pdf.startswith(b"%PDF-") and len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2


def test_nama_berkas_tanpa_data_pribadi():
    assert peta_pdf.NAMA_BERKAS == "peta-kemampuan.pdf"
