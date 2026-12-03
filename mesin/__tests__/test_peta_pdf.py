"""PDF vektor Peta Kemampuan: A4 dua halaman, tanpa header/footer browser. Data sintetis saja."""
import re
import struct
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import brand  # noqa: E402
import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402
import peta_pdf  # noqa: E402

MATERI = ("Pengukuran", "Bilangan dasar", "Data & diagram", "Geometri", "Pecahan")
BENAR = (1, 2, 2, 2, 4)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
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


def _isi_lama() -> dict:
    """Laporan versi 1 tanpa bagian proses (butir per soal), seperti laporan yang tersimpan sebelum versi 3."""
    return snap.bangun({"status": "selesai", "kelas": 4, "skor": 47,
                        "kategori": "Perlu penguatan", "jumlah_soal": 2, "bahan": "ada",
                        "selesai_pada": "2026-11-18 09:00:00",
                        "per_materi": [{"materi": "Berhitung", "benar": 1, "total": 2}],
                        "ringkasan_kuat": [], "ringkasan_perlu": ["Berhitung"], "hari_tersisa": 30})


def test_laporan_lama_tanpa_bagian_proses_tetap_bisa_diunduh():
    pdf = peta_pdf.pdf_laporan({"isi": _isi_lama(), "oleh_sistem": True})
    assert pdf.startswith(b"%PDF-") and len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2


def test_laporan_lama_tanpa_bagian_proses_tidak_memuat_kartu_butir():
    pdf = peta_pdf.pdf_laporan({"isi": _isi_lama(), "oleh_sistem": True})
    assert b"Perilaku belajar" not in pdf
    assert b"Cara mengerjakan" not in pdf
    assert b"Perlu penguatan" in pdf


def test_nama_berkas_tanpa_data_pribadi():
    assert peta_pdf.NAMA_BERKAS == "peta-kemampuan.pdf"


def _paeth(kiri: int, atas: int, kiri_atas: int) -> int:
    prediksi = kiri + atas - kiri_atas
    jarak_kiri, jarak_atas, jarak_pojok = abs(prediksi - kiri), abs(prediksi - atas), abs(prediksi - kiri_atas)
    if jarak_kiri <= jarak_atas and jarak_kiri <= jarak_pojok:
        return kiri
    return atas if jarak_atas <= jarak_pojok else kiri_atas


def _saring(tipe: int, baris: bytes, sebelum: bytes, bpp: int) -> bytes:
    """Penyaring PNG maju (encoder uji), ditulis terpisah dari dekoder agar keduanya saling menguji."""
    keluar = bytearray(len(baris))
    for i, nilai in enumerate(baris):
        kiri = baris[i - bpp] if i >= bpp else 0
        atas = sebelum[i]
        pojok = sebelum[i - bpp] if i >= bpp else 0
        prediksi = (0, kiri, atas, (kiri + atas) // 2, _paeth(kiri, atas, pojok))[tipe]
        keluar[i] = (nilai - prediksi) & 0xFF
    return bytes(keluar)


def _chunk(tipe: bytes, isi: bytes, crc_rusak: bool = False) -> bytes:
    crc = zlib.crc32(tipe + isi) & 0xFFFFFFFF
    if crc_rusak:
        crc ^= 1
    return struct.pack(">I", len(isi)) + tipe + isi + struct.pack(">I", crc)


def _png(lebar: int, tinggi: int, *, warna: int, baris: list, filter_baris: list, bit: int = 8,
         interlace: int = 0, plte: bytes = None, trns: bytes = None, crc_rusak: bool = False) -> bytes:
    """PNG uji: `baris` berisi byte mentah per baris; `filter_baris` menentukan tipe penyaring tiap baris."""
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[warna]
    sebelum = bytes(len(baris[0]))
    aliran = bytearray()
    for mentah, tipe in zip(baris, filter_baris):
        aliran += bytes([tipe]) + _saring(tipe, mentah, sebelum, bpp)
        sebelum = mentah
    ihdr = struct.pack(">IIBBBBB", lebar, tinggi, bit, warna, 0, 0, interlace)
    keluar = PNG_SIGNATURE + _chunk(b"IHDR", ihdr, crc_rusak)
    if plte is not None:
        keluar += _chunk(b"PLTE", plte)
    if trns is not None:
        keluar += _chunk(b"tRNS", trns)
    return keluar + _chunk(b"IDAT", zlib.compress(bytes(aliran))) + _chunk(b"IEND", b"")


def test_png_maskot_didekode_menjadi_rgb_dan_alfa_dari_trns():
    import peta_pdf_png
    isi, _ = brand.berkas("maskot-berpikir-v3-240.png")
    gambar = peta_pdf_png.muat_png(isi)
    assert (gambar.lebar, gambar.tinggi) == (240, 240)
    assert len(gambar.rgb) == 240 * 240 * 3 and len(gambar.alfa) == 240 * 240
    assert 0 in gambar.alfa and 255 in gambar.alfa


def test_png_memulihkan_kelima_jenis_penyaring_baris():
    import peta_pdf_png
    baris = [bytes((r * 37 + i * 11) % 256 for i in range(4 * 5)) for r in range(5)]
    isi = _png(5, 5, warna=6, baris=baris, filter_baris=[0, 1, 2, 3, 4])
    gambar = peta_pdf_png.muat_png(isi)
    harapan_rgb = b"".join(b[i:i + 3] for b in baris for i in range(0, 20, 4))
    harapan_alfa = b"".join(b[i + 3:i + 4] for b in baris for i in range(0, 20, 4))
    assert gambar.rgb == harapan_rgb and gambar.alfa == harapan_alfa


def test_png_palet_dengan_trns_menghasilkan_warna_dan_alfa():
    import peta_pdf_png
    plte = bytes([255, 0, 0, 0, 255, 0, 0, 0, 255])
    isi = _png(3, 1, warna=3, baris=[bytes([2, 0, 1])], filter_baris=[0], plte=plte, trns=bytes([128]))
    gambar = peta_pdf_png.muat_png(isi)
    assert gambar.rgb == bytes([0, 0, 255, 255, 0, 0, 0, 255, 0])
    assert gambar.alfa == bytes([255, 128, 255])


@pytest.mark.parametrize("nama,isi_uji", [
    ("16-bit-rgb", lambda: _png(1, 1, warna=2, bit=16, baris=[bytes(6)], filter_baris=[0])),
    ("abu-abu", lambda: _png(1, 1, warna=0, baris=[bytes(1)], filter_baris=[0])),
    ("interlaced", lambda: _png(1, 1, warna=6, baris=[bytes(4)], filter_baris=[0], interlace=1)),
    ("crc-rusak", lambda: _png(1, 1, warna=6, baris=[bytes(4)], filter_baris=[0], crc_rusak=True)),
    ("palet-tanpa-plte", lambda: _png(1, 1, warna=3, baris=[bytes(1)], filter_baris=[0])),
    ("bukan-png", lambda: b"GIF89a" + bytes(20)),
])
def test_png_menolak_format_di_luar_dukungan_dengan_valueerror(nama, isi_uji):
    import peta_pdf_png
    with pytest.raises(ValueError):
        peta_pdf_png.muat_png(isi_uji())


def test_pdf_memuat_maskot_sebagai_gambar_dengan_smask_dan_flate():
    pdf = peta_pdf.pdf_laporan(_peta())
    assert b"/Subtype /Image" in pdf and b"/SMask" in pdf and b"/Filter /FlateDecode" in pdf
    assert re.search(rb"/XObject << /\w+ \d+ 0 R >>", pdf)


def test_pdf_xref_dan_panjang_aliran_sah():
    pdf = peta_pdf.pdf_laporan(_peta())
    mulai = int(re.search(rb"startxref\n(\d+)\n%%EOF\n$", pdf).group(1))
    assert pdf[mulai:mulai + 4] == b"xref"
    jumlah = int(re.search(rb"xref\n0 (\d+)\n", pdf[mulai:]).group(1))
    entri = re.findall(rb"(\d{10}) (\d{5}) ([nf]) \n", pdf[mulai:])
    assert len(entri) == jumlah
    for nomor, (offset, _, jenis) in enumerate(entri):
        if jenis == b"n":
            assert pdf[int(offset):].startswith(b"%d 0 obj" % nomor)
    aliran = list(re.finditer(rb"/Length (\d+)[^\n]*>>\s*stream\n", pdf))
    assert len(aliran) >= 3
    for cocok in aliran:
        akhir = cocok.end() + int(cocok.group(1))
        assert pdf[akhir:akhir + len(b"\nendstream")] == b"\nendstream"


def test_aset_merek_hilang_menjadi_valueerror_agar_unduhan_503(monkeypatch):
    import brand
    import peta_pdf_merek
    peta_pdf_merek._lambang.cache_clear()
    peta_pdf_merek.maskot.cache_clear()
    monkeypatch.setattr(brand, "berkas", lambda nama: None)
    try:
        with pytest.raises(ValueError):
            peta_pdf.pdf_laporan({"isi": _isi_lama(), "oleh_sistem": True})
    finally:
        peta_pdf_merek._lambang.cache_clear()
        peta_pdf_merek.maskot.cache_clear()


def _catatan_hampir_penuh() -> str:
    paragraf = "Latihan pecahan dilanjutkan sedikit lagi karena jawaban sudah mulai rapi dan percaya diri. "
    return "\n\n".join([paragraf * 3] * 8)[:1990]


def test_halaman_satu_muat_dengan_catatan_hampir_penuh():
    import peta_pdf_gaya as g
    import peta_pdf_gambar as gambar
    import peta_pdf_halaman1 as halaman1
    import peta_v3_aturan as aturan
    isi = _peta(catatan=_catatan_hampir_penuh(), sistem=False)["isi"]
    batas = gambar.TINGGI_HALAMAN - 2 * g.MARGIN
    assert halaman1.tulis_halaman1(gambar.Kanvas(), isi, aturan.daftar_materi_berstatus(isi["per_materi"])) <= batas


def _halaman_alir(peta: dict) -> list:
    import peta_pdf
    import peta_pdf_alur as alur
    import peta_pdf_halaman1 as halaman1
    import peta_pdf_halaman2 as halaman2
    import peta_v3_aturan as aturan
    isi = peta["isi"]
    bagian = [halaman1.baris_halaman1(isi, aturan.daftar_materi_berstatus(isi["per_materi"])),
              halaman2.baris_halaman2(isi, halaman2.catatan_tampil(peta), peta_pdf.BATAS_ISI)]
    return alur.halaman_berbaris(bagian, peta_pdf.BATAS_ISI)


def _bawah_terjauh(kanvas) -> float:
    """Garis dasar teks terendah (koordinat PDF, dari bawah) di satu halaman."""
    import re
    angka = [float(m) for m in re.findall(r"([-\d.]+) Tm", "\n".join(kanvas.perintah))]
    return min(angka) if angka else 1e9


def _delapan_materi(peta: dict) -> dict:
    import cek_gratis
    import topik_awam
    materi = [{"materi": topik_awam.nama(t), "benar": i % 3, "total": 2} for i, t in enumerate(cek_gratis.semua_topik_cek())]
    return {**peta, "isi": {**peta["isi"], "per_materi": materi}}


def test_laporan_biasa_tetap_dua_halaman_dan_catatan_pendek_di_kolom_kanan():
    import peta_pdf
    peta = _peta(catatan="Catatan pendek dari guru.", sistem=False)
    assert len(_halaman_alir(peta)) == 2
    assert peta_pdf.pdf_laporan(peta).count(b"/Type /Page ") == 2


def test_catatan_guru_maksimal_mengalir_ke_halaman_tiga_tanpa_terpotong():
    import peta_pdf
    import peta_pdf_gaya as g
    peta = _peta(catatan=_catatan_hampir_penuh(), sistem=False)
    halaman = _halaman_alir(peta)
    assert len(halaman) == 3
    assert all(_bawah_terjauh(k) >= g.MARGIN - 1.0 for k in halaman)
    assert b"Catatan dari Guru" in "\n".join(halaman[2].perintah).encode("cp1252")
    assert peta_pdf.pdf_laporan(peta).count(b"/Type /Page ") == 3


def test_delapan_materi_jalur_cadangan_mengalir_tanpa_lewat_tepi_bawah():
    import peta_pdf
    import peta_pdf_gaya as g
    peta = _delapan_materi(_peta(sistem=False))
    halaman = _halaman_alir(peta)
    assert len(halaman) >= 3
    assert all(_bawah_terjauh(k) >= g.MARGIN - 1.0 for k in halaman)
    assert b"Perilaku belajar" in peta_pdf.pdf_laporan(peta)

class _KanvasRekam:
    """Kanvas pencatat: tepi kanan setiap kotak dan teks (rata kiri) yang digambar."""

    def __new__(cls):
        import peta_pdf_gambar as gambar

        class Rekam(gambar.Kanvas):
            def __init__(self):
                super().__init__()
                self.kanan = []

            def kotak(self, x, y, lebar, tinggi, **kw):
                self.kanan.append(x + lebar)
                return super().kotak(x, y, lebar, tinggi, **kw)

            def teks(self, x, y, isi, ukuran, **kw):
                lebar = super().teks(x, y, isi, ukuran, **kw)
                if kw.get("rata", "kiri") == "kiri":
                    self.kanan.append(x + lebar)
                return lebar
        return Rekam()


@pytest.mark.parametrize("jumlah", [3, 5, 8])
def test_peta_materi_banyak_pulau_dibungkus_tanpa_lewat_tepi_kanan(jumlah):
    import peta_pdf_gaya as g
    import peta_pdf_materi as materi
    import peta_v3_aturan as aturan
    status = [aturan.STATUS_DIKUASAI, "Perlu diperkuat", "Belum dikuasai"]
    daftar = [{"materi": "Materi uji %d" % i, "benar": 1, "total": 2, "status": status[i % 3]} for i in range(jumlah)]
    k = _KanvasRekam()
    tinggi = materi.blok_peta(daftar, 4)(k, 0.0, 0.0, g.LEBAR_ISI)
    assert tinggi > 0 and k.kanan
    assert max(k.kanan) <= g.LEBAR_ISI + 0.01
    for teks in ("Materi uji %d" % (jumlah - 1), "Belum dikuasai"):
        assert teks.encode() in "\n".join(k.perintah).encode()


def test_pdf_menyematkan_font_merek_truetype_bukan_helvetica():
    import peta_pdf
    import peta_pdf_ttf as ttf
    pdf = peta_pdf.pdf_laporan(_peta(catatan="Catatan pendek dari guru.", sistem=False))
    assert b"Helvetica" not in pdf
    assert pdf.count(b"/Subtype /TrueType") == 3 and pdf.count(b"/FontFile2 ") == 3
    assert b"/BaseFont /BeVietnamPro-Regular " in pdf and b"/BaseFont /BeVietnamPro-Bold " in pdf
    assert b"/BaseFont /PlusJakartaSans-ExtraBold " in pdf
    for tebal in (False, True, ttf.JUDUL):
        f = ttf.font(tebal)
        assert len(f.lebar) == ttf.KODE_AKHIR - ttf.KODE_AWAL + 1
        assert ("/Widths [%s]" % " ".join(str(v) for v in f.lebar)).encode() in pdf


def test_lebar_teks_mengikuti_lebar_glif_font_tersemat():
    import peta_pdf_huruf as huruf
    import peta_pdf_ttf as ttf
    teks = "Belum dikuasai, 2 dari 4"
    for tebal in (False, True, ttf.JUDUL):
        harapan = sum(ttf.lebar_kode(k, tebal) for k in teks.encode("cp1252")) * 10 / 1000.0
        assert huruf.lebar_teks(teks, 10, tebal) == pytest.approx(harapan)
    assert huruf.lebar_teks("W", 10, True) > huruf.lebar_teks("i", 10, True) > 0
    assert huruf.lebar_teks(chr(0x4E2D), 10) == huruf.lebar_teks("?", 10)   # luar cp1252 diukur sebagai '?' seperti aman()


def test_judul_kartu_dan_kepala_memakai_font_judul_badan_tetap_be_vietnam():
    import re
    import peta_pdf
    pdf = peta_pdf.pdf_laporan(_peta(catatan="Catatan pendek dari guru.", sistem=False)).decode("latin-1")
    judul = set(re.findall(r"/F3 [\d.]+ Tf .*?\((.*?)\) Tj", pdf))
    assert {"Peta Kemampuan", "Peta Kemampuan Matematika", "Detail penguasaan per materi", "Catatan dari Guru"} <= judul
    badan = set(re.findall(r"/F1 [\d.]+ Tf .*?\((.*?)\) Tj", pdf))
    assert "Catatan pendek dari guru." in badan and not judul & badan
