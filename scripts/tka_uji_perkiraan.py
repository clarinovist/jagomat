"""Uji perkiraan nilai TKA: kunci perkiraan sebelum ujian, lalu bandingkan dengan nilai asli di bulan Mei.

Luring dan manual. Skrip ini TIDAK mengambil data dari aplikasi: jawaban anak hanya ada di HP keluarga. Masukannya CSV
yang dikumpulkan dengan izin orang tua, memakai kode acak (bukan nama, nomor HP, atau akun).

Kunci   : python scripts/tka_uji_perkiraan.py kunci perkiraan.csv --keluar kunci.json
          kolom: kode,benar,tryout  (benar = jumlah benar dari tryout x 30 soal)
Banding : python scripts/tka_uji_perkiraan.py banding kunci.json nilai.csv
          kolom: kode,nilai          (nilai TKA Matematika asli, 0 sampai 100)

Sidik SHA-256 di berkas kunci dicetak saat mengunci; simpan di tempat lain (mis. pesan bertanggal) supaya bisa
dibuktikan perkiraannya tidak diubah sesudah nilai keluar.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mesin"))

import tka_perkiraan  # noqa: E402

HARI_UJIAN_PERTAMA = date(2027, 4, 5)
ANAK_MIN = 200
MELESET_MAKS = 9.0
SOAL = tka_perkiraan.SOAL_UJIAN
TRYOUT_MAKS = 3


class DataTidakSah(ValueError):
    pass


def _baca_csv(path: Path, kolom: tuple) -> list:
    with path.open(encoding="utf-8-sig", newline="") as berkas:
        pembaca = csv.DictReader(berkas)
        if tuple(pembaca.fieldnames or ()) != kolom:
            raise DataTidakSah("kolom harus persis: %s" % ",".join(kolom))
        baris = list(pembaca)
    kode = [b["kode"] for b in baris]
    if not all(kode) or len(set(kode)) != len(kode):
        raise DataTidakSah("ada kode kosong atau kembar")
    return baris


def _satu_perkiraan(baris: dict) -> dict:
    try:
        tryout, benar = int(baris["tryout"]), int(baris["benar"])
    except (TypeError, ValueError):
        raise DataTidakSah("kode %s: benar dan tryout harus angka bulat" % baris["kode"]) from None
    if not 1 <= tryout <= TRYOUT_MAKS or not 0 <= benar <= tryout * SOAL:
        raise DataTidakSah("kode %s: angka di luar batas" % baris["kode"])
    bawah, tengah, atas = tka_perkiraan.tabel(tryout)[benar]
    return {"kode": baris["kode"], "bawah": bawah, "tengah": tengah, "atas": atas,
            "mentah": round(benar / (tryout * SOAL) * 100, 2)}


def _sidik(isi: dict) -> str:
    return hashlib.sha256(json.dumps(isi, sort_keys=True).encode("utf-8")).hexdigest()


def kunci(path: Path, hari_ini: date) -> dict:
    if hari_ini >= HARI_UJIAN_PERTAMA:
        raise DataTidakSah("ujian sudah mulai; perkiraan hanya boleh dikunci sebelum %s" % HARI_UJIAN_PERTAMA)
    isi = {"tanggal": hari_ini.isoformat(),
           "perkiraan": [_satu_perkiraan(b) for b in _baca_csv(path, ("kode", "benar", "tryout"))]}
    return {**isi, "sidik": _sidik(isi)}


def _nilai(baris: dict) -> float:
    try:
        nilai = float(baris["nilai"].replace(",", "."))
    except (AttributeError, ValueError):
        raise DataTidakSah("kode %s: nilai bukan angka" % baris["kode"]) from None
    if not 0 <= nilai <= 100:
        raise DataTidakSah("kode %s: nilai di luar 0 sampai 100" % baris["kode"])
    return nilai


def banding(terkunci: dict, path_nilai: Path) -> dict:
    isi = {k: terkunci[k] for k in ("tanggal", "perkiraan")}
    if _sidik(isi) != terkunci.get("sidik"):
        raise DataTidakSah("isi berkas kunci berubah sejak dikunci")
    asli = {b["kode"]: _nilai(b) for b in _baca_csv(path_nilai, ("kode", "nilai"))}
    pasangan = [(p, asli[p["kode"]]) for p in terkunci["perkiraan"] if p["kode"] in asli]
    if not pasangan:
        raise DataTidakSah("tidak ada kode yang cocok")
    n = len(pasangan)
    meleset = sum(abs(p["tengah"] - y) for p, y in pasangan) / n
    mentah = sum(abs(p["mentah"] - y) for p, y in pasangan) / n
    return {"anak": n, "meleset": round(meleset, 2), "meleset_mentah": round(mentah, 2),
            "di_dalam_rentang": round(sum(p["bawah"] <= y <= p["atas"] for p, y in pasangan) / n, 3),
            "cukup_anak": n >= ANAK_MIN, "lolos": n >= ANAK_MIN and meleset <= MELESET_MAKS and meleset < mentah}


def utama(argumen=None) -> int:
    pengurai = argparse.ArgumentParser(description="Kunci dan bandingkan perkiraan nilai TKA")
    sub = pengurai.add_subparsers(dest="aksi", required=True)
    satu = sub.add_parser("kunci")
    satu.add_argument("csv", type=Path)
    satu.add_argument("--keluar", type=Path, required=True)
    dua = sub.add_parser("banding")
    dua.add_argument("kunci", type=Path)
    dua.add_argument("csv", type=Path)
    a = pengurai.parse_args(argumen)
    try:
        if a.aksi == "kunci":
            hasil = kunci(a.csv, date.today())
            with a.keluar.open("x", encoding="utf-8") as berkas:  # tidak pernah menimpa kunci lama
                json.dump(hasil, berkas, ensure_ascii=False, indent=1)
            print("Terkunci %d perkiraan, sidik %s" % (len(hasil["perkiraan"]), hasil["sidik"]))
            return 0
        hasil = banding(json.loads(a.kunci.read_text(encoding="utf-8")), a.csv)
        print(json.dumps(hasil, ensure_ascii=False, indent=1))
        return 0 if hasil["lolos"] else 1
    except (DataTidakSah, FileExistsError) as galat:
        print("Ditolak: %s" % galat, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(utama())
