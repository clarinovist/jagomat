"""Pembaca TrueType stdlib untuk PDF Peta Kemampuan: metrik WinAnsi dan objek font tersemat (FontFile2).

Font merek (lisensi SIL OFL; berkas sama dengan webfont `font_lokal`) disematkan utuh tanpa subset: Be Vietnam Pro 400/700
untuk badan (gaya False/True) dan Plus Jakarta Sans 800 untuk judul (gaya `JUDUL`, seperti FONT_HEADLINE web),
dengan encoding WinAnsi supaya teks tetap cp1252 seperti sebelumnya. Hanya membaca tabel yang perlu: head, hhea,
hmtx, cmap (format 4), OS/2, post, dan name. Berkas dibaca sekali per proses.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import struct
import zlib

import brand

KODE_AWAL = 32
KODE_AKHIR = 255
JUDUL = "judul"  # gaya huruf judul; nilai lain parameter `tebal` tetap bool
BERKAS = {False: "font-be-vietnam-pro-400-v1.ttf", True: "font-be-vietnam-pro-700-v1.ttf",
          JUDUL: "font-plus-jakarta-sans-800-v1.ttf"}
FS_TYPE_TERBATAS = 0x0002  # OS/2 fsType: Restricted License embedding (tidak boleh disematkan)
FLAG_NONSIMBOLIK = 32


@dataclass(frozen=True)
class FontTtf:
    nama_ps: str
    lebar: tuple  # lebar per kode cp1252 KODE_AWAL..KODE_AKHIR, per 1000 em
    bbox: tuple
    ascent: int
    descent: int
    cap_height: int
    italic_angle: float
    tebal: bool  # bobot tebal (700 atau 800), untuk StemV
    data: bytes


def _tabel(data: bytes) -> dict:
    jumlah = struct.unpack(">H", data[4:6])[0]
    hasil = {}
    for i in range(jumlah):
        tag, _, offset, panjang = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        hasil[tag.decode("latin-1")] = data[offset:offset + panjang]
    return hasil


def _cmap4(cmap: bytes) -> dict:
    """Peta kode Unicode -> id glif dari subtabel format 4 (platform 3/1 atau 0/x)."""
    jumlah = struct.unpack(">H", cmap[2:4])[0]
    for i in range(jumlah):
        platform, enkode, offset = struct.unpack(">HHI", cmap[4 + 8 * i:12 + 8 * i])
        if (platform, enkode) in ((3, 1), (0, 3), (0, 4)) and struct.unpack(">H", cmap[offset:offset + 2])[0] == 4:
            return _baca_format4(cmap[offset:])
    raise ValueError("font tanpa cmap format 4")


def _baca_format4(sub: bytes) -> dict:
    seg = struct.unpack(">H", sub[6:8])[0] // 2
    akhir = struct.unpack(">%dH" % seg, sub[14:14 + 2 * seg])
    awal_pos = 16 + 2 * seg
    awal = struct.unpack(">%dH" % seg, sub[awal_pos:awal_pos + 2 * seg])
    delta = struct.unpack(">%dh" % seg, sub[awal_pos + 2 * seg:awal_pos + 4 * seg])
    rentang_pos = awal_pos + 4 * seg
    rentang = struct.unpack(">%dH" % seg, sub[rentang_pos:rentang_pos + 2 * seg])
    peta = {}
    for i in range(seg):
        for kode in range(awal[i], akhir[i] + 1):
            if kode == 0xFFFF:
                continue
            if rentang[i] == 0:
                glif = (kode + delta[i]) & 0xFFFF
            else:
                pos = rentang_pos + 2 * i + rentang[i] + 2 * (kode - awal[i])
                glif = struct.unpack(">H", sub[pos:pos + 2])[0]
                glif = (glif + delta[i]) & 0xFFFF if glif else 0
            peta[kode] = glif
    return peta


def _nama_ps(name: bytes) -> str:
    jumlah, simpan = struct.unpack(">HH", name[2:6])
    for i in range(jumlah):
        platform, _, _, id_nama, panjang, offset = struct.unpack(">6H", name[6 + 12 * i:18 + 12 * i])
        if id_nama != 6:
            continue
        mentah = name[simpan + offset:simpan + offset + panjang]
        teks = mentah.decode("utf-16-be") if platform in (0, 3) else mentah.decode("latin-1")
        return "".join(c for c in teks if c.isalnum() or c in "-_")
    raise ValueError("font tanpa nama PostScript")


def _skala(nilai: float, unit: int) -> int:
    return int(round(nilai * 1000.0 / unit))


def baca(data: bytes, tebal: bool) -> FontTtf:
    """Metrik WinAnsi satu berkas TTF; ValueError bila struktur tak dikenal atau lisensi melarang penyematan."""
    t = _tabel(data)
    unit = struct.unpack(">H", t["head"][18:20])[0]
    bbox = tuple(_skala(v, unit) for v in struct.unpack(">4h", t["head"][36:44]))
    n_metrik = struct.unpack(">H", t["hhea"][34:36])[0]
    maju = struct.unpack(">%dH" % (2 * n_metrik), t["hmtx"][:4 * n_metrik])[::2]
    os2 = t["OS/2"]
    if struct.unpack(">H", os2[8:10])[0] & 0x000F == FS_TYPE_TERBATAS:
        raise ValueError("lisensi font melarang penyematan")
    ascent, descent = struct.unpack(">hh", os2[68:72])
    cap = struct.unpack(">h", os2[88:90])[0] if len(os2) >= 90 else ascent
    italic = struct.unpack(">i", t["post"][4:8])[0] / 65536.0
    peta = _cmap4(t["cmap"])
    lebar = []
    for kode in range(KODE_AWAL, KODE_AKHIR + 1):
        try:
            huruf = bytes([kode]).decode("cp1252")
        except UnicodeDecodeError:
            lebar.append(0)
            continue
        glif = peta.get(ord(huruf), 0)
        lebar.append(_skala(maju[min(glif, n_metrik - 1)], unit))
    return FontTtf(_nama_ps(t["name"]), tuple(lebar), bbox, _skala(ascent, unit), _skala(descent, unit),
                   _skala(cap, unit), italic, tebal, data)


def gaya(tebal) -> object:
    """Kunci gaya huruf: `JUDUL`, atau bool untuk huruf badan biasa/tebal."""
    return JUDUL if tebal == JUDUL else bool(tebal)


@lru_cache(maxsize=None)
def font(tebal) -> FontTtf:
    kunci = gaya(tebal)
    return baca(brand.FOLDER_ASET.joinpath(BERKAS[kunci]).read_bytes(), kunci is not False)


def lebar_kode(kode: int, tebal) -> int:
    """Lebar (per 1000 em) satu kode cp1252 pada gaya `tebal`; kode di bawah KODE_AWAL = 0."""
    return font(gaya(tebal)).lebar[kode - KODE_AWAL] if KODE_AWAL <= kode <= KODE_AKHIR else 0


def objek_font(f: FontTtf, nomor_deskriptor: int) -> bytes:
    lebar = " ".join(str(v) for v in f.lebar)
    return (f"<< /Type /Font /Subtype /TrueType /BaseFont /{f.nama_ps} /FirstChar {KODE_AWAL} /LastChar {KODE_AKHIR} "
            f"/Widths [{lebar}] /Encoding /WinAnsiEncoding /FontDescriptor {nomor_deskriptor} 0 R >>").encode("ascii")


def objek_deskriptor(f: FontTtf, nomor_berkas: int) -> bytes:
    bbox = " ".join(str(v) for v in f.bbox)
    stem = 140 if f.tebal else 80
    return (f"<< /Type /FontDescriptor /FontName /{f.nama_ps} /Flags {FLAG_NONSIMBOLIK} /FontBBox [{bbox}] "
            f"/ItalicAngle {f.italic_angle:g} /Ascent {f.ascent} /Descent {f.descent} /CapHeight {f.cap_height} "
            f"/StemV {stem} /FontFile2 {nomor_berkas} 0 R >>").encode("ascii")


def data_berkas(f: FontTtf) -> tuple:
    """(kamus aliran tanpa /Length, isi terkompres) untuk objek FontFile2."""
    return f"/Length1 {len(f.data)} /Filter /FlateDecode", zlib.compress(f.data, 9)
