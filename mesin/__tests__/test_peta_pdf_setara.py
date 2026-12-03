"""Kesetaraan PDF Peta Kemampuan dengan laporan web v3 (F6): teks tampak sama, berurutan, dan tanpa teks tambahan.

Teks web diambil dari HTML `blok_peta_v3` yang tampak: tanpa script, style, noscript, teks sr-only, dan tombol unduh.
Teks PDF dibaca dari operator `Tj` tiap halaman. Spasi dibuang dari kedua sisi; tanda centang digambar sebagai vektor
dan tidak punya teks. Data sintetis saja.
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import brand  # noqa: E402
import cek_gratis_skor as skor  # noqa: E402
import design_tokens as T  # noqa: E402
import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_ortu_v3 as web  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402
import peta_pdf  # noqa: E402

MATERI = ("Pengukuran", "Bilangan dasar", "Data & diagram", "Geometri", "Pecahan")
SIMBOL_TIPIKAL = "SBSSSBSBSSSBBSSBSSBS"
SIMBOL_SEMUA_BENAR = "B" * 20
TANDA_CENTANG = chr(0x2713)  # digambar sebagai vektor di PDF, tidak punya teks
TAG_KOSONG = {"img", "br", "hr", "input", "meta", "link", "col", "source", "wbr", "area", "base", "embed", "param"}
TAG_TERSEMBUNYI = {"script", "style", "noscript"}
KELAS_TERSEMBUNYI = {"ortu-peta-v3-sr-st", "ortu-peta-v3-cetak-st", "ortu-peta-v3-cetak-baris-st"}
_TJ = re.compile(rb"\(((?:\\.|[^\\()])*)\)\s*Tj")
_ALIRAN = re.compile(rb"obj\s*<<(.*?)>>\s*stream\r?\n(.*?)\r?\nendstream", re.DOTALL)


class _TeksTampak(HTMLParser):
    """Kumpulkan teks yang tampak; subpohon elemen tersembunyi dilewati, elemen aria-hidden yang terlihat tetap ikut."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.potongan = []
        self.tumpukan = []  # (tag, tersembunyi)

    def handle_starttag(self, tag, attrs):
        if tag in TAG_KOSONG:
            return
        kelas = set((dict(attrs).get("class") or "").split())
        tersembunyi = tag in TAG_TERSEMBUNYI or bool(kelas & KELAS_TERSEMBUNYI)
        self.tumpukan.append((tag, tersembunyi))

    def handle_endtag(self, tag):
        for indeks in range(len(self.tumpukan) - 1, -1, -1):
            if self.tumpukan[indeks][0] == tag:
                del self.tumpukan[indeks:]
                return

    def handle_data(self, data):
        if not any(tersembunyi for _, tersembunyi in self.tumpukan):
            self.potongan.append(data)


def _teks_tampak_web(html: str) -> str:
    parser = _TeksTampak()
    parser.feed(html)
    return "".join(parser.potongan).replace(TANDA_CENTANG, "")


def _buka_escape(isi: bytes) -> bytes:
    return re.sub(rb"\\(.)", rb"\1", isi)


def _aliran_konten(pdf: bytes) -> list:
    """Isi aliran konten per halaman (bukan gambar atau berkas font), dalam urutan kemunculan di berkas."""
    return [isi for kamus, isi in _ALIRAN.findall(pdf) if b"/Image" not in kamus and b"/Length1" not in kamus]


def _teks_pdf_per_halaman(pdf: bytes) -> list:
    return ["".join(_buka_escape(m.group(1)).decode("cp1252") for m in _TJ.finditer(aliran))
            for aliran in _aliran_konten(pdf)]


def _tanpa_spasi(teks: str) -> str:
    return re.sub(r"\s+", "", teks)


def _soal(simbol: str, *, v4: bool, dilewati=()) -> list:
    soal = []
    for nomor, huruf in enumerate(simbol, start=1):
        dijawab = nomor not in dilewati
        benar = int(huruf == "B") if dijawab else None
        detik = 6 + (7 * nomor) % 41 if dijawab else None
        butir = {"nomor": nomor, "dijawab": dijawab, "benar": benar, "detik": detik, "ganti": nomor % 3 // 2,
                 "materi": MATERI[(nomor - 1) // 4]}
        if v4:
            butir["tingkat"] = (nomor % 4) + 1
            kode = "K" if nomor % 3 == 0 else "B"
            butir["jenis"] = pjk.jenis_kesalahan(kode, detik) if dijawab and benar == 0 else None
        soal.append(butir)
    return soal


def _peta(simbol=SIMBOL_TIPIKAL, *, v4=True, dilewati=(), kelas=3, catatan="", sistem=True) -> dict:
    soal = _soal(simbol, v4=v4, dilewati=dilewati)
    per_materi = []
    for materi in MATERI:
        dalam = [b for b in soal if b["materi"] == materi]
        per_materi.append({"materi": materi, "benar": sum(1 for b in dalam if b["benar"] == 1), "total": len(dalam)})
    nilai = round(100 * sum(m["benar"] for m in per_materi) / len(soal))
    ringkasan = {
        "status": "selesai", "kelas": kelas, "skor": nilai, "kategori": skor.kategori_dari_skor(nilai),
        "jumlah_soal": len(soal), "selesai_pada": "2026-12-02 09:00:00",
        "ringkasan_kuat": ["Pecahan"], "ringkasan_perlu": list(MATERI[:4]),
        "per_materi": per_materi, "bahan": "ada", "hari_tersisa": 20,
    }
    isi = snap.bangun(ringkasan, proses={"soal": soal, "durasi_detik": 1080})
    return {"isi": isi, "catatan": catatan, "oleh_sistem": sistem}


CATATAN_BANYAK = "Latihan pecahan dilanjutkan sedikit lagi.\n\nSudah percaya diri,\nbaris kedua catatan sintetis."
SKENARIO = (
    ("tipikal-v4", lambda: _peta()),
    ("catatan-guru-manual", lambda: _peta(catatan=CATATAN_BANYAK, sistem=False)),
    ("catatan-sistem-diabaikan", lambda: _peta(catatan=CATATAN_BANYAK, sistem=True)),
    ("ada-soal-dilewati", lambda: _peta(dilewati=(3, 12, 19))),
    ("semua-dikuasai-tanpa-kesalahan", lambda: _peta(SIMBOL_SEMUA_BENAR)),
    ("tanpa-kelas-target", lambda: _peta(kelas=None)),
    ("v3-tanpa-halaman-dua", lambda: _peta(v4=False)),
)


def _pesan_selisih(web_teks: str, pdf_teks: str) -> str:
    indeks = next((i for i, (a, b) in enumerate(zip(web_teks, pdf_teks)) if a != b), min(len(web_teks), len(pdf_teks)))
    potongan = slice(max(0, indeks - 60), indeks + 60)
    return "teks PDF tidak setara dengan web pada posisi %d\n web: ...%s\n pdf: ...%s" % (
        indeks, web_teks[potongan], pdf_teks[potongan])


@pytest.mark.parametrize("nama,bangun", SKENARIO, ids=[nama for nama, _ in SKENARIO])
def test_teks_pdf_sama_dan_berurutan_dengan_teks_tampak_web(nama, bangun):
    peta = bangun()
    web_teks = _tanpa_spasi(_teks_tampak_web(web.blok_peta_v3(peta)))
    pdf_teks = _tanpa_spasi("".join(_teks_pdf_per_halaman(peta_pdf.pdf_laporan(peta))))
    assert pdf_teks == web_teks, _pesan_selisih(web_teks, pdf_teks)


def test_halaman_kedua_dimulai_di_aspek_berpikir_seperti_web_cetak():
    halaman = _teks_pdf_per_halaman(peta_pdf.pdf_laporan(_peta()))
    assert len(halaman) == 2
    assert _tanpa_spasi("Perilaku belajar") in _tanpa_spasi(halaman[0])
    assert _tanpa_spasi("Cara mengerjakan") not in _tanpa_spasi(halaman[0])
    assert _tanpa_spasi(halaman[1]).startswith(_tanpa_spasi("Aspek berpikir"))


def test_teks_khusus_layar_tidak_ikut_ke_pdf():
    teks = "".join(_teks_pdf_per_halaman(peta_pdf.pdf_laporan(_peta(catatan=CATATAN_BANYAK, sistem=False))))
    for terlarang in ("Unduh laporan", "Unduh PDF", "print()", "data-peta-cetak", "@page"):
        assert terlarang not in teks


def test_warna_logo_pdf_sama_dengan_aset_merek():
    svg = brand.berkas("mark-sederhana.svg")[0].decode("utf-8")
    hexa = re.search(r'stroke="#([0-9A-Fa-f]{6})"', svg).group(1)
    assert "#" + hexa.upper() == T.AKSEN_MURID_UTAMA.upper()
    rgb = " ".join("%.3f" % (int(hexa[i:i + 2], 16) / 255) for i in (0, 2, 4))
    assert f"{rgb} RG".encode("ascii") in peta_pdf.pdf_laporan(_peta())
