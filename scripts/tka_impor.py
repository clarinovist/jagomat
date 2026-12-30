#!/usr/bin/env python3
"""Impor soal Tryout TKA dari lembar guru (.xlsx) ke `mesin/tka_data_<n>.py`. Stdlib saja.

Pakai: `python scripts/tka_impor.py "Tryout TKA - Mutia.xlsx" [--tryout N] [--gambar NO=KUNCI ...] [--tulis]`

Bawaannya hanya memeriksa (dry-run). Semua tryout yang dipilih harus lolos, atau tidak ada yang ditulis.
Lembar "Tryout N": kepala di baris 4, soal di baris 5-34; A No, B Materi, C Bentuk soal, D Soal, E-H pilihan A-D,
I Kunci, J Pembahasan, K Jawaban Mutia. Kunci dipakai hanya bila sama dengan jawaban Mutia.
"""
from __future__ import annotations

import argparse
import os
import posixpath
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree

MESIN = Path(__file__).resolve().parent.parent / "mesin"
sys.path.insert(0, str(MESIN))

import tka_gambar  # noqa: E402
import tka_soal  # noqa: E402

BARIS_KEPALA = 4
BARIS_PERTAMA = 5
BATAS_BYTE_XML = 20 * 1024 * 1024
# Kolom -> awalan judul di baris kepala; menolak lembar yang kolomnya bergeser.
KEPALA = (("A", "no"), ("B", "materi"), ("C", "bentuk"), ("D", "soal"), ("E", "a"), ("F", "b"), ("G", "c"),
          ("H", "d"), ("I", "kunci"), ("J", "pembahasan"), ("K", "jawaban"))
KOLOM = tuple(kolom for kolom, _ in KEPALA)
KOLOM_PILIHAN = ("E", "F", "G", "H")
BENTUK_LEMBAR = {"pilihan ganda": "pg", "jawaban lebih dari satu": "banyak", "kategori benar/salah": "bs"}
HURUF = "abcd"
TANPA_ISI = "-"
# numFmtId yang tampil apa adanya: General, bulat, teks. Persen/tanggal/pecahan mengubah arti angka.
FORMAT_POLOS = (0, 49)
FORMAT_BULAT = (0, 1, 49)
# Format buatan sendiri (numFmtId >= 164) yang sama artinya dengan bawaan.
SETARA_FORMAT = {"General": 0, "0": 1, "@": 49}
_POLA_GAMBAR = re.compile(r"\[\s*gambar\s*:[^\]]*\]", re.IGNORECASE)
_POLA_PEMISAH = re.compile(r"(?:\bdan\b|[\s,;&+.])+")


class GalatImpor(Exception):
    """Berkas atau argumen tidak bisa dipakai; pesannya untuk pengguna."""


# ── Membaca xlsx ─────────────────────────────────────────────────────────


def _lokal(elemen) -> str:
    return elemen.tag.rsplit("}", 1)[-1]


def _anak(elemen, nama: str) -> list:
    return [a for a in elemen if _lokal(a) == nama]


def _xml(zf: zipfile.ZipFile, nama: str):
    try:
        if zf.getinfo(nama).file_size > BATAS_BYTE_XML:
            raise GalatImpor("isi berkas terlalu besar: " + nama)
        return ElementTree.fromstring(zf.read(nama))
    except KeyError as galat:
        raise GalatImpor("bagian berkas tidak ada: " + nama) from galat
    except ElementTree.ParseError as galat:
        raise GalatImpor("bagian berkas rusak: " + nama) from galat


def _teks_kaya(elemen) -> str:
    """Teks `<si>`/`<is>`: `<t>` langsung atau per potongan `<r>`; teks fonetik diabaikan."""
    bagian = _anak(elemen, "t") + [t for r in _anak(elemen, "r") for t in _anak(r, "t")]
    return "".join(t.text or "" for t in bagian)


def _teks_bagikan(zf) -> list:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    return [_teks_kaya(si) for si in _anak(_xml(zf, "xl/sharedStrings.xml"), "si")]


def _format_gaya(zf) -> list:
    """numFmtId per indeks gaya sel; format buatan yang setara disamakan dengan id bawaannya."""
    if "xl/styles.xml" not in zf.namelist():
        return []
    akar = _xml(zf, "xl/styles.xml")
    buatan = {int(f.get("numFmtId", "0")): SETARA_FORMAT.get(f.get("formatCode", ""))
              for daftar in _anak(akar, "numFmts") for f in _anak(daftar, "numFmt")}
    dipakai = [int(xf.get("numFmtId", "0")) for daftar in _anak(akar, "cellXfs") for xf in _anak(daftar, "xf")]
    return [nomor if buatan.get(nomor) is None else buatan[nomor] for nomor in dipakai]


def _path_lembar(zf) -> dict:
    """Nama lembar -> path di dalam zip."""
    relasi = {r.get("Id"): r.get("Target", "") for r in _anak(_xml(zf, "xl/_rels/workbook.xml.rels"), "Relationship")}
    hasil = {}
    for daftar in _anak(_xml(zf, "xl/workbook.xml"), "sheets"):
        for lembar in _anak(daftar, "sheet"):
            id_relasi = next((v for k, v in lembar.attrib.items() if k.endswith("}id")), None)
            target = relasi.get(id_relasi, "")
            path = target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target)
            hasil[lembar.get("name", "")] = posixpath.normpath(path)
    return hasil


def _angka(mentah: str, format_id: int) -> tuple:
    try:
        nilai = float(mentah)
    except ValueError:
        return "", "isi angka tidak terbaca"
    bulat = nilai.is_integer()
    if format_id not in (FORMAT_BULAT if bulat else FORMAT_POLOS):
        return "", "diformat sebagai persen/tanggal/angka khusus; ketik ulang sebagai teks"
    return (str(int(nilai)) if bulat else repr(nilai).replace(".", ",")), ""


def _nilai_sel(sel, bagikan: list, gaya: list) -> tuple:
    """(teks, galat) satu sel."""
    jenis = sel.get("t", "n")
    if jenis == "inlineStr":
        return "".join(_teks_kaya(i) for i in _anak(sel, "is")).strip(), ""
    nilai = "".join(v.text or "" for v in _anak(sel, "v"))
    if not nilai:
        return "", ""
    if jenis == "s":
        if not nilai.isdigit() or int(nilai) >= len(bagikan):
            return "", "teks sel tidak ditemukan"
        return bagikan[int(nilai)].strip(), ""
    if jenis == "str":
        return nilai.strip(), ""
    if jenis != "n":
        return "", "berisi nilai BENAR/SALAH, tanggal, atau galat rumus; ketik ulang sebagai teks"
    indeks = int(sel.get("s", "0"))
    return _angka(nilai, gaya[indeks] if indeks < len(gaya) else 0)


def _isi_lembar(zf, path: str, bagikan: list, gaya: list) -> dict:
    """{nomor baris: {kolom: (teks, galat)}} untuk kolom A-K."""
    hasil = {}
    for data in _anak(_xml(zf, path), "sheetData"):
        for baris in _anak(data, "row"):
            for sel in _anak(baris, "c"):
                cocok = re.fullmatch(r"([A-Z]+)([0-9]+)", sel.get("r", ""))
                if cocok is None:
                    raise GalatImpor("berkas tidak memuat alamat sel; simpan ulang sebagai .xlsx")
                if cocok.group(1) in KOLOM:
                    hasil.setdefault(int(cocok.group(2)), {})[cocok.group(1)] = _nilai_sel(sel, bagikan, gaya)
    return hasil


def baca_lembar(berkas: Path, nomor: tuple) -> dict:
    """{nomor tryout: isi lembar "Tryout N"}."""
    try:
        with zipfile.ZipFile(berkas) as zf:
            path, bagikan, gaya = _path_lembar(zf), _teks_bagikan(zf), _format_gaya(zf)
            hilang = [n for n in nomor if "Tryout %d" % n not in path]
            if hilang:
                raise GalatImpor('lembar "Tryout %d" tidak ada' % hilang[0])
            return {n: _isi_lembar(zf, path["Tryout %d" % n], bagikan, gaya) for n in nomor}
    except (OSError, zipfile.BadZipFile) as galat:
        raise GalatImpor("berkas xlsx tidak bisa dibuka: %s" % type(galat).__name__) from galat


# ── Menyusun soal ────────────────────────────────────────────────────────


def _rapi(teks: str) -> str:
    return " ".join(teks.split())


def _periksa_kepala(baris: dict) -> list:
    salah = []
    for kolom, awalan in KEPALA:
        judul = _rapi(baris.get(kolom, ("", ""))[0]).lower()
        cocok = judul == awalan if kolom in KOLOM_PILIHAN else judul.startswith(awalan)
        if not cocok:
            salah.append('Baris %d kolom %s: judul seharusnya diawali "%s"' % (BARIS_KEPALA, kolom, awalan))
    return salah


def huruf_kunci(teks: str) -> Optional[tuple]:
    """"B" / "A,C" / "a dan c" -> indeks; "-" = tidak ada yang benar; None = tidak terbaca."""
    if teks.strip() == TANPA_ISI:
        return ()
    potongan = [p for p in _POLA_PEMISAH.split(teks.lower()) if p]
    if not potongan or any(len(p) != 1 or p not in HURUF for p in potongan):
        return None
    return tuple(sorted({HURUF.index(p) for p in potongan}))


def _kunci_sah(isi: dict) -> tuple:
    """(kunci, daftar masalah) dari kolom I dan K."""
    masalah = []
    hasil = []
    for kolom, nama in (("I", "kunci"), ("K", "jawaban Mutia")):
        huruf = huruf_kunci(isi[kolom]) if isi[kolom] else None
        if not isi[kolom]:
            masalah.append("%s kosong (kolom %s)" % (nama, kolom))
        elif huruf is None:
            masalah.append('%s tidak terbaca (kolom %s): tulis seperti "B" atau "A,C"' % (nama, kolom))
        hasil.append(huruf)
    if not masalah and hasil[0] != hasil[1]:
        masalah.append("kunci (kolom I) dan jawaban Mutia (kolom K) beda")
    return (() if masalah else hasil[0]), masalah


def _pasang_gambar(tanya: str, no: int, gambar: dict) -> tuple:
    """(teks soal, kunci gambar, masalah)."""
    kunci = gambar.get(no, "")
    if kunci:
        return _POLA_GAMBAR.sub("", tanya).strip(), kunci, []
    if _POLA_GAMBAR.search(tanya):
        return tanya, "", ["soal minta gambar; buat gambarnya lalu beri --gambar %d=<kunci>" % no]
    return tanya, "", []


def susun_soal(no: int, baris: dict, gambar: dict) -> tuple:
    """(Soal atau None, daftar masalah) dari satu baris lembar."""
    isi = {kolom: baris.get(kolom, ("", ""))[0] for kolom in KOLOM}
    rusak = ["kolom %s %s" % (kolom, baris[kolom][1]) for kolom in KOLOM if baris.get(kolom, ("", ""))[1]]
    if rusak:
        return None, rusak
    if not any(isi[kolom] for kolom in KOLOM[3:]):
        return None, ["soal belum diisi"]
    bentuk = BENTUK_LEMBAR.get(_rapi(isi["C"]).lower())
    if bentuk is None:
        return None, ['bentuk soal tidak dikenal: "%s"' % isi["C"]]
    jumlah = tka_soal.ATURAN_BENTUK[bentuk][0]
    lebih = [k for k in KOLOM_PILIHAN[jumlah:] if isi[k] not in ("", TANPA_ISI)]
    kunci, masalah = _kunci_sah(isi)
    tanya, kunci_gambar, soal_gambar = _pasang_gambar(isi["D"], no, gambar)
    if lebih:
        masalah = masalah + ['kolom %s harus "-" untuk soal benar/salah' % lebih[0]]
    masalah = masalah + soal_gambar
    if not isi["A"].isdigit():
        masalah = masalah + ["nomor di kolom A tidak terbaca"]
    if masalah:
        return None, masalah
    materi = _rapi(isi["B"])
    return tka_soal.Soal(
        int(isi["A"]), materi, tka_soal.MATERI.get(materi, ""), bentuk, tanya,
        tuple(isi[k] for k in KOLOM_PILIHAN[:jumlah]), kunci, isi["J"], kunci_gambar), []


def susun_tryout(lembar: dict, gambar: dict) -> tuple:
    """(soal, daftar masalah) satu tryout."""
    masalah = _periksa_kepala(lembar.get(BARIS_KEPALA, {}))
    if masalah:
        return (), masalah
    soal = []
    for no in range(1, tka_soal.JUMLAH_SOAL + 1):
        butir, salah = susun_soal(no, lembar.get(BARIS_PERTAMA + no - 1, {}), gambar)
        masalah = masalah + ["Soal %d: %s" % (no, s) for s in salah]
        if butir is not None:
            soal.append(butir)
    return tuple(soal), masalah or list(tka_soal.periksa(tuple(soal)))


# ── Menulis modul data ───────────────────────────────────────────────────


def isi_modul(nomor: int, soal: tuple) -> str:
    baris = "".join(
        "    Soal(no=%r, materi=%r, kelompok=%r, bentuk=%r,\n         tanya=%r,\n         opsi=%r, kunci=%r,\n"
        "         bahas=%r, gambar=%r),\n"
        % (s.no, s.materi, s.kelompok, s.bentuk, s.tanya, s.opsi, s.kunci, s.bahas, s.gambar) for s in soal)
    return ('"""Soal Tryout TKA %d. Dibuat `scripts/tka_impor.py`; jangan diubah tangan, impor ulang."""\n'
            "from tka_soal import Soal\n\nSOAL = (\n%s)\n" % (nomor, baris))


def _tulis(path: Path, isi: str) -> None:
    """Ganti berkas secara atomik; isi yang tidak bisa dikompilasi tidak pernah ditulis."""
    compile(isi, str(path), "exec")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=str(path.parent), delete=False) as sementara:
        sementara.write(isi)
    try:
        os.chmod(sementara.name, 0o644)
        os.replace(sementara.name, path)
    finally:
        if os.path.exists(sementara.name):
            os.unlink(sementara.name)


# ── Perintah ─────────────────────────────────────────────────────────────


def _argumen(argv) -> argparse.Namespace:
    urai = argparse.ArgumentParser(description="Impor soal Tryout TKA dari xlsx.")
    urai.add_argument("berkas", type=Path)
    urai.add_argument("--tryout", type=int, choices=tka_soal.NOMOR_TRYOUT, help="hanya satu tryout")
    urai.add_argument("--gambar", action="append", default=[], metavar="NO=KUNCI",
                      help="pasang gambar tka_gambar ke soal NO (butuh --tryout)")
    urai.add_argument("--tulis", action="store_true", help="tulis modul data (tanpa ini hanya memeriksa)")
    return urai.parse_args(argv)


def _baca_gambar(butir: list, tryout: Optional[int]) -> dict:
    if butir and tryout is None:
        raise GalatImpor("--gambar butuh --tryout, supaya nomor soalnya tidak tertukar antar tryout")
    hasil = {}
    for teks in butir:
        no, _, kunci = teks.partition("=")
        if not no.isdigit() or not 1 <= int(no) <= tka_soal.JUMLAH_SOAL or int(no) in hasil:
            raise GalatImpor("--gambar salah nomor: " + teks)
        if kunci not in tka_gambar.GAMBAR:
            raise GalatImpor("gambar tidak dikenal: %s (ada: %s)" % (kunci, ", ".join(sorted(tka_gambar.GAMBAR))))
        hasil = {**hasil, int(no): kunci}
    return hasil


def impor(args: argparse.Namespace, folder: Path) -> int:
    nomor = (args.tryout,) if args.tryout else tka_soal.NOMOR_TRYOUT
    gambar = _baca_gambar(args.gambar, args.tryout)
    hasil = {n: susun_tryout(lembar, gambar) for n, lembar in baca_lembar(args.berkas, nomor).items()}
    gagal = [n for n, (_soal, masalah) in hasil.items() if masalah]
    for n, (soal, masalah) in hasil.items():
        for satu in masalah:
            print("Tryout %d: %s" % (n, satu))
        if not masalah:
            print("Tryout %d: sah, %d soal." % (n, len(soal)))
    if gagal:
        print("Ditolak. Tidak ada berkas yang ditulis.")
        return 1
    if not args.tulis:
        print("Hanya diperiksa. Tambahkan --tulis untuk menulis.")
        return 0
    for n, (soal, _masalah) in hasil.items():
        path = folder / ("tka_data_%d.py" % n)
        _tulis(path, isi_modul(n, soal))
        print("Ditulis: %s" % path)
    return 0


def utama(argv=None, *, folder: Path = MESIN) -> int:
    try:
        return impor(_argumen(argv), folder)
    except GalatImpor as galat:
        print("Gagal: %s" % galat)
        return 2


if __name__ == "__main__":
    sys.exit(utama())
