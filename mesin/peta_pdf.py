"""PDF vektor Peta Kemampuan: unduhan dua halaman A4 tanpa header/footer browser.

Dibuat dengan Python stdlib saja (tanpa Chrome, Playwright, atau pustaka PDF).
Isi berasal dari snapshot yang sama dengan laporan HTML (`peta_laporan_snapshot`),
dicetak ulang sebagai teks + kartu/batang sederhana. Tidak ada data baru, kunci,
malrule, kontak, peringkat, atau tulisan dari dialog cetak Safari.

`pdf_laporan(peta)` mengembalikan bytes PDF; `NAMA_BERKAS` dipakai header unduhan.
"""
from __future__ import annotations

import design_tokens as T
import peta_aspek
import peta_jenis_kesalahan
import peta_saran_rumah
import peta_v3_aturan as aturan
import peta_v3_halaman1 as halaman1
import peta_v3_halaman2 as halaman2
import peta_v3_html as html_v3

LEBAR, TINGGI = 595.28, 841.89  # A4 dalam titik PostScript
MARJIN = 26.0
ATAS = TINGGI - 34.0
BAWAH = 42.0
NAMA_BERKAS = "peta-kemampuan.pdf"
JUDUL = "Peta Kemampuan"


def _rgb(hexa: str) -> tuple:
    """Ubah token warna `#rgb`/`#rrggbb` menjadi triplet 0..1 untuk operator PDF `rg`."""
    isi = hexa.lstrip("#")
    if len(isi) == 3:
        isi = "".join(dua * 2 for dua in isi)
    return tuple(int(isi[i:i + 2], 16) / 255 for i in (0, 2, 4))


WARNA = {
    "teal": _rgb(T.AKSEN_TEAL_TUA),
    "teal_muda": _rgb(T.AKSEN_MURID_UTAMA),
    "amber": _rgb(T.AKSEN_MURID_AMBER),
    "navy": _rgb(T.TEKS_JUDUL),
    "abu": _rgb(T.TEKS_VARIAN),
    "garis": _rgb(T.ANAK_BORDER),
    "trek": _rgb(T.LAPORAN_GRID_BAR),
    "kartu": _rgb(T.LATAR_KARTU),
    "putih": _rgb(T.TEKS_PUTIH),
}

_PENGGANTI = {
    "✓": "v", "✗": "x", "→": "->", "←": "<-", "…": "...", "’": "'",
    "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "·": "-", "×": "x", "÷": "/",
}


def _aman(teks) -> str:
    """Teks WinAnsi aman untuk PDF: karakter di luar cp1252 diganti, tanda kurun di-escape."""
    hasil = str(teks)
    for asal, pengganti in _PENGGANTI.items():
        hasil = hasil.replace(asal, pengganti)
    hasil = hasil.encode("cp1252", "replace").decode("cp1252").replace("\n", " ")
    return hasil.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _lebar(teks: str, ukuran: float) -> float:
    """Perkiraan lebar Helvetica; cukup untuk merekatkan teks di kanan kartu."""
    return sum(0.52 if c.isupper() else 0.5 for c in str(teks)) * ukuran


def _potong(teks: str, ukuran: float, maks: float) -> list:
    """Bungkus teks per kata agar tidak melewati lebar kartu."""
    hasil, baris = [], ""
    for kata in str(teks).split():
        calon = (baris + " " + kata).strip()
        if baris and _lebar(calon, ukuran) > maks:
            hasil.append(baris)
            baris = kata
        else:
            baris = calon
    if baris:
        hasil.append(baris)
    return hasil or [""]


class _Kertas:
    """Kumpulan halaman PDF dengan cursor y dari atas ke bawah."""

    def __init__(self):
        self.halaman = []
        self.arus = []
        self.y = ATAS

    def baru(self) -> None:
        if self.arus:
            self.halaman.append("\n".join(self.arus))
        self.arus = []
        self.y = ATAS

    def ruang(self, tinggi: float) -> None:
        self.y -= tinggi

    def cukup(self, tinggi: float) -> None:
        if self.y - tinggi < BAWAH:
            self.baru()

    def teks(self, x: float, y: float, isi, *, ukuran: float = 9.5, tebal: bool = False,
             warna: str = "navy") -> None:
        r, g, b = WARNA[warna]
        self.arus.append(
            f"BT /{('F2' if tebal else 'F1')} {float(ukuran):.2f} Tf {r:.3f} {g:.3f} {b:.3f} rg "
            f"1 0 0 1 {x:.2f} {y:.2f} Tm ({_aman(isi)}) Tj ET"
        )

    def kotak(self, x: float, y: float, lebar: float, tinggi: float, warna: str) -> None:
        r, g, b = WARNA[warna]
        self.arus.append(
            f"{r:.3f} {g:.3f} {b:.3f} rg {x:.2f} {y:.2f} {lebar:.2f} {tinggi:.2f} re f"
        )

    def garis(self, x: float, y: float, lebar: float, warna: str = "garis") -> None:
        self.kotak(x, y, lebar, 0.6, warna)

    def baris(self, isi, *, ukuran: float = 9.5, tebal: bool = False, warna: str = "navy",
              x: float = MARJIN, tinggi: float = 13, maks: float = LEBAR - 2 * MARJIN) -> None:
        for potongan in _potong(isi, ukuran, maks):
            self.cukup(tinggi)
            self.teks(x, self.y, potongan, ukuran=ukuran, tebal=tebal, warna=warna)
            self.ruang(tinggi)

    def judul(self, isi: str) -> None:
        self.cukup(30)
        self.ruang(4)
        self.teks(MARJIN, self.y, isi, ukuran=12, tebal=True, warna="teal")
        self.ruang(17)

    def kanan(self, y: float, isi, *, ukuran: float = 8.5, warna: str = "abu") -> None:
        x = LEBAR - MARJIN - _lebar(str(isi), ukuran)
        self.teks(x, y, isi, ukuran=ukuran, warna=warna)


def _kop(d: _Kertas, isi: dict) -> None:
    d.kotak(0, ATAS - 46, LEBAR, 46, "teal")
    d.teks(MARJIN, ATAS - 19, JUDUL, ukuran=17, tebal=True, warna="putih")
    d.teks(MARJIN, ATAS - 35, "Jago karena tahu caranya.", ukuran=8.5, warna="putih")
    d.kanan(ATAS - 27, "Hasil cek kemampuan", ukuran=9, warna="putih")
    d.y = ATAS - 62
    d.baris("Kelas %d SD - %s" % (isi["kelas"], html_v3.tanggal(isi["tanggal_cek"])),
            ukuran=9, warna="abu", tinggi=14)


def _ringkasan(d: _Kertas, isi: dict, daftar: list) -> None:
    d.judul("Gambaran kemampuan anak")
    for kalimat in halaman1.kalimat_ringkas(daftar):
        d.baris(kalimat, ukuran=10)
    d.ruang(3)
    d.kotak(MARJIN, d.y - 34, LEBAR - 2 * MARJIN, 34, "kartu")
    d.teks(MARJIN + 8, d.y - 13, "Skor keseluruhan", ukuran=8.5, warna="abu")
    d.teks(MARJIN + 8, d.y - 29, "%d dari 100 - %s" % (isi["skor"], isi["kategori"]),
           ukuran=13, tebal=True, warna="teal")
    d.kanan(d.y - 22, "%d dari %d soal benar" % (isi["grid"].count(1), isi["jumlah_soal"]), ukuran=9)
    d.ruang(44)
    for status in aturan.URUTAN_STATUS:
        jumlah = sum(1 for m in daftar if m["status"] == status)
        d.baris("%s: %d materi" % (status, jumlah), ukuran=9, warna="abu", tinggi=12)


def _materi(d: _Kertas, daftar: list) -> None:
    d.judul("Peta Kemampuan Matematika")
    d.baris("Diurutkan dari yang paling perlu dilatih dulu.", ukuran=8.5, warna="abu", tinggi=12)
    for butir in daftar:
        d.cukup(25)
        warna = {"Dikuasai": "teal_muda", "Perlu diperkuat": "amber", "Belum dikuasai": "abu"}[butir["status"]]
        d.teks(MARJIN + 4, d.y, butir["materi"], ukuran=9.5, tebal=True)
        d.kanan(d.y, butir["status"], ukuran=8)
        d.kotak(MARJIN + 4, d.y - 8, 110, 5, "trek")
        d.kotak(MARJIN + 4, d.y - 8, 110 * butir["benar"] / butir["total"], 5, warna)
        d.teks(MARJIN + 120, d.y - 8, "%d/%d benar" % (butir["benar"], butir["total"]), ukuran=8, warna="abu")
        d.ruang(24)


def _lanjutan(d: _Kertas, isi: dict, daftar: list) -> None:
    d.judul("Target berikutnya")
    perlu = isi.get("perlu_dilatih") or []
    d.baris("Mulai dari materi yang paling perlu dilatih: %s." % (", ".join(perlu[:3]) or "-"), ukuran=9)

    d.judul("Detail penguasaan per materi")
    for butir in daftar:
        d.cukup(13)
        d.teks(MARJIN + 4, d.y, butir["materi"], ukuran=9)
        d.kanan(d.y, "%d dari %d benar - %s" % (butir["benar"], butir["total"], butir["status"]), ukuran=8)
        d.ruang(12)

    d.judul("Perilaku belajar")
    soal = isi.get("soal") or []
    akhir = sum(1 for b in soal[-5:] if b.get("benar") == 1)
    fokus, _ = aturan.status_fokus_akhir(akhir, len(soal[-5:]))
    ketekunan, _ = aturan.status_ketekunan(isi.get("dilewati", 0))
    ganti = sum(b.get("ganti", 0) for b in soal)
    d.baris("Ketekunan: %s. Fokus sampai akhir: %s." % (ketekunan, fokus), ukuran=9)
    d.baris("Saat soal sulit: %s." % ("Cenderung menebak" if isi.get("jumlah_cepat", 0) >= aturan.AMBANG_TEBAK_CEPAT
                                     else "Tidak terlihat menebak"), ukuran=9)
    d.baris("Memeriksa ulang: %s." % ("Sering" if ganti >= aturan.AMBANG_PERIKSA_ULANG else "Jarang"), ukuran=9)


def _halaman_dua(d: _Kertas, isi: dict, oleh_sistem: bool) -> None:
    d.baru()
    d.teks(MARJIN, d.y, "Peta Kemampuan - lanjutan", ukuran=11, tebal=True, warna="teal")
    d.ruang(22)

    if isi.get("aspek"):
        d.judul("Aspek berpikir")
        for baris in isi["aspek"]:
            d.cukup(14)
            nama = peta_aspek.NAMA_TINGKAT.get(baris["tingkat"], "")
            d.teks(MARJIN + 4, d.y, "Tingkat %d - %s" % (baris["tingkat"], nama), ukuran=9)
            d.kanan(d.y, "%d/%d" % (baris["benar"], baris["total"]), ukuran=8.5)
            d.ruang(13)
        d.baris("Artinya: lihat tingkat dengan hasil paling kuat dan paling perlu dilatih.",
                ukuran=8.5, warna="abu", tinggi=12)

    if isi.get("kesalahan"):
        d.judul("Jenis kesalahan")
        for baris in isi["kesalahan"]:
            nama = peta_jenis_kesalahan.LABEL_JENIS_KESALAHAN[baris["jenis"]]
            nomor = ", ".join(str(n) for n in baris["nomor"][:8])
            d.baris("%s: %d%s" % (nama, baris["jumlah"], (" - soal " + nomor) if nomor else ""),
                    ukuran=9, tinggi=12)

    d.judul("Cara mengerjakan")
    for angka, keterangan in halaman2._ubin(isi):
        d.baris("%s - %s" % (angka, keterangan), ukuran=9, tinggi=12)

    saran = peta_saran_rumah.pilih_saran(isi.get("perlu_dilatih") or [], isi.get("dilewati", 0),
                                        peta_saran_rumah.kelas_saran(isi))
    if saran:
        d.judul("Yang bisa dilakukan di rumah")
        for butir in saran:
            d.baris("- " + butir, ukuran=9, tinggi=12)

    rekomendasi = halaman2.TEKS_REKOMENDASI.get(isi["kategori"], "")
    if rekomendasi:
        d.judul("Rekomendasi pendampingan")
        d.baris(rekomendasi, ukuran=9, tinggi=12)

    if not oleh_sistem and (isi.get("catatan") or "").strip():
        d.judul("Catatan Guru")
        d.baris(isi["catatan"], ukuran=9, tinggi=12)

    d.ruang(4)
    d.garis(MARJIN, d.y, LEBAR - 2 * MARJIN)
    d.ruang(10)
    d.baris(halaman2.COPY_CATATAN % (isi["jumlah_soal"], html_v3.tanggal(isi["tanggal_cek"])),
            ukuran=8, warna="abu", tinggi=11)
    d.baris("Setiap jawaban salah adalah petunjuk, bukan nilai akhir. Anak bisa jago karena tahu caranya.",
            ukuran=8.5, tebal=True, warna="teal", tinggi=11)


def _serat(objek: int, isi: bytes) -> bytes:
    return ("%d 0 obj\n" % objek).encode("ascii") + isi + b"\nendobj\n"


def pdf_laporan(peta: dict) -> bytes:
    """Bangun PDF A4 dua halaman dari `peta` (dict yang sama dengan HTML); ValueError bila isi tidak layak."""
    # Salinan dangkal: laporan lama (v1/v2) tidak punah bagian proses v4, jadi isi ditambah nilai aman.
    isi = {**peta["isi"]}
    for kunci, nilai in (("grid", []), ("soal", []), ("dilewati", 0), ("jumlah_cepat", 0),
                         ("menit_total", None), ("rata_detik", None), ("rata_detik_soal", None),
                         ("perlu_dilatih", []), ("catatan", "")):
        isi.setdefault(kunci, nilai)
    if peta.get("catatan"):
        isi["catatan"] = peta["catatan"]
    daftar = aturan.daftar_materi_berstatus(isi["per_materi"])
    oleh_sistem = bool(peta.get("oleh_sistem", False))
    kertas = _Kertas()
    _kop(kertas, isi)
    _ringkasan(kertas, isi, daftar)
    _materi(kertas, daftar)
    _lanjutan(kertas, isi, daftar)
    _halaman_dua(kertas, isi, oleh_sistem)
    kertas.baru()

    halaman = [perintah.encode("cp1252") for perintah in kertas.halaman]
    if not halaman:
        raise ValueError("laporan tidak dapat dibuat")

    objek = {}
    objek[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join("%d 0 R" % (5 + 2 * i) for i in range(len(halaman)))
    objek[2] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(halaman))).encode("ascii")
    objek[3] = (b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objek[4] = (b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    for i, isi_halaman in enumerate(halaman):
        nomor = 5 + 2 * i
        objek[nomor] = (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] "
            "/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>"
            % (LEBAR, TINGGI, nomor + 1)
        ).encode("ascii")
        objek[nomor + 1] = ("<< /Length %d >>\nstream\n" % len(isi_halaman)).encode("ascii") \
            + isi_halaman + b"\nendstream"

    keluar = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posisi = {0: 0}
    for nomor in sorted(objek):
        posisi[nomor] = len(keluar)
        keluar.extend(_serat(nomor, objek[nomor]))
    awal_xref = len(keluar)
    keluar.extend(("xref\n0 %d\n" % (len(objek) + 1)).encode("ascii"))
    keluar.extend(b"0000000000 65535 f \n")
    for nomor in sorted(objek):
        keluar.extend(("%010d 00000 n \n" % posisi[nomor]).encode("ascii"))
    keluar.extend(("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                   % (len(objek) + 1, awal_xref)).encode("ascii"))
    return bytes(keluar)
