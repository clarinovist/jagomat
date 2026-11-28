"""Bagian versi 4 laporan Peta: "Aspek berpikir" dan "Jenis kesalahan" (isi disetujui Pemilik, 29 Nov 2026).

Isi versi 4 = isi versi 3 ditambah `aspek` (empat tingkat berpikir: benar dan total per tingkat) dan `kesalahan`
(empat jenis kesalahan: jumlah dan nomor soal). Keduanya DIHITUNG ULANG dari butir soal saat diperiksa, jadi tidak bisa
diisi sembarang. Butir versi 4 membawa `tingkat` (1..4 atau None) dan `jenis` (enum atau None; hanya jawaban salah yang
sudah dinilai). Modul daun: tidak mengimpor snapshot (snapshot yang memanggil modul ini).
"""
from __future__ import annotations

from peta_aspek import NAMA_TINGKAT
from peta_jenis_kesalahan import AMBANG_CEPAT_DETIK, JENIS_KESALAHAN

TINGKAT_BERLAKU = tuple(sorted(NAMA_TINGKAT))
KUNCI_ASPEK = ("tingkat", "benar", "total")
KUNCI_KESALAHAN = ("jenis", "jumlah", "nomor")
JENIS_SALAH_BIASA = tuple(j for j in JENIS_KESALAHAN if j != "cepat")


def _bilangan(nilai, kecil: int, besar: int, nama: str) -> int:
    if type(nilai) is not int or not kecil <= nilai <= besar:
        raise ValueError("%s tidak sah" % nama)
    return nilai


def _jenis_sesuai(dasar: dict, jenis) -> bool:
    """Jenis hanya untuk jawaban salah yang sudah dinilai: "cepat" bila detik di bawah ambang, selain itu jenis biasa."""
    if not (dasar["dijawab"] and dasar["benar"] == 0):
        return jenis is None
    if dasar["detik"] is not None and dasar["detik"] < AMBANG_CEPAT_DETIK:
        return jenis == "cepat"
    return jenis in JENIS_SALAH_BIASA


def periksa_butir(butir: dict, dasar: dict) -> dict:
    """`tingkat` dan `jenis` satu butir versi 4, diperiksa terhadap butir dasar yang sudah bersih (`dasar`)."""
    tingkat = None if butir["tingkat"] is None else _bilangan(
        butir["tingkat"], TINGKAT_BERLAKU[0], TINGKAT_BERLAKU[-1], "tingkat")
    if not _jenis_sesuai(dasar, butir["jenis"]):
        raise ValueError("jenis kesalahan tidak sesuai butir")
    return {"tingkat": tingkat, "jenis": butir["jenis"]}


def hitung_aspek(soal: list) -> list:
    """Empat tingkat berurut: benar dan total dari butir yang bertingkat sama (total 0 bila tak ada soal di tingkat itu)."""
    return [{"tingkat": t,
             "benar": sum(1 for b in soal if b["tingkat"] == t and b["benar"] == 1),
             "total": sum(1 for b in soal if b["tingkat"] == t)} for t in TINGKAT_BERLAKU]


def _nomor_jenis(soal: list, jenis: str) -> list:
    return [b["nomor"] for b in soal if b["jenis"] == jenis]


def _kesalahan_jenis(soal: list, jenis: str) -> dict:
    nomor = _nomor_jenis(soal, jenis)
    return {"jenis": jenis, "jumlah": len(nomor), "nomor": nomor}


def hitung_kesalahan(soal: list) -> list:
    """Empat jenis berurut `JENIS_KESALAHAN`: jumlah dan nomor soal yang jenisnya itu (urut nomor)."""
    return [_kesalahan_jenis(soal, jenis) for jenis in JENIS_KESALAHAN]


def bagian(soal: list) -> dict:
    """`aspek` dan `kesalahan` dari butir soal bersih versi 4 (dipakai pembangun)."""
    return {"aspek": hitung_aspek(soal), "kesalahan": hitung_kesalahan(soal)}


def _aspek_bersih(nilai, jumlah: int) -> list:
    if type(nilai) is not list or len(nilai) != len(TINGKAT_BERLAKU):
        raise ValueError("aspek tidak sah")
    return [_baris_aspek(baris, tingkat, jumlah) for baris, tingkat in zip(nilai, TINGKAT_BERLAKU)]


def _baris_aspek(baris, tingkat: int, jumlah: int) -> dict:
    if type(baris) is not dict or set(baris) != set(KUNCI_ASPEK):
        raise ValueError("aspek tidak sah")
    return {"tingkat": _bilangan(baris["tingkat"], tingkat, tingkat, "tingkat"),
            "benar": _bilangan(baris["benar"], 0, jumlah, "benar"),
            "total": _bilangan(baris["total"], 0, jumlah, "total")}


def _kesalahan_bersih(nilai, jumlah: int) -> list:
    if type(nilai) is not list or len(nilai) != len(JENIS_KESALAHAN):
        raise ValueError("kesalahan tidak sah")
    return [_baris_kesalahan(baris, jenis, jumlah) for baris, jenis in zip(nilai, JENIS_KESALAHAN)]


def _baris_kesalahan(baris, jenis: str, jumlah: int) -> dict:
    if type(baris) is not dict or set(baris) != set(KUNCI_KESALAHAN) or baris["jenis"] != jenis:
        raise ValueError("kesalahan tidak sah")
    nomor = baris["nomor"]
    if type(nomor) is not list or any(type(n) is not int or not 1 <= n <= jumlah for n in nomor):
        raise ValueError("kesalahan tidak sah")
    return {"jenis": jenis, "jumlah": _bilangan(baris["jumlah"], 0, jumlah, "jumlah"), "nomor": list(nomor)}


def periksa_bagian(isi: dict, soal: list) -> dict:
    """`aspek` dan `kesalahan` harus persis hasil hitung ulang dari butir; tipe dibersihkan lebih dulu."""
    aspek = _aspek_bersih(isi["aspek"], len(soal))
    kesalahan = _kesalahan_bersih(isi["kesalahan"], len(soal))
    if aspek != hitung_aspek(soal) or kesalahan != hitung_kesalahan(soal):
        raise ValueError("aspek atau kesalahan tidak konsisten")
    return {"aspek": aspek, "kesalahan": kesalahan}
