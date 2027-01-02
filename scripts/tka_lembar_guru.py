#!/usr/bin/env python3
"""Membuat lembar periksa guru (HTML satu berkas per paket) untuk Tryout TKA. Tidak mengubah soal yang tayang.

  tka_lembar_guru.py <folder> --benih <teks>

Isi: paket draf Matematika 4-6 dari cetakan (beserta JSON-nya) dan Bahasa Indonesia 1-3. Kunci tersembunyi di balik
tombol supaya guru mengerjakan dulu. Soal di sini belum boleh tayang sebelum guru setuju.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mesin"))

import tka_bindo_soal as bindo  # noqa: E402
import tka_cetak_paket as paket  # noqa: E402

PAKET_DRAF = (4, 5, 6)
HURUF = "ABCD"
PETUNJUK = {"pg": "Pilih satu.", "banyak": "Pilih semua yang benar.", "bs": "Tentukan benar atau salah tiap pernyataan."}
GAYA = """
body{font:16px/1.55 system-ui,sans-serif;max-width:46rem;margin:0 auto;padding:1rem;color:#222}
article{border:1px solid #bbb;border-radius:8px;padding:1rem;margin:1rem 0;break-inside:avoid}
h3{margin:0;font-size:1rem}small{color:#555}svg{max-width:22rem;height:auto}ol{padding-left:1.6rem}
ol.opsi{list-style:upper-alpha}details{margin:.6rem 0;padding:.6rem;background:#f4f4f0;border-radius:6px}
.bacaan{background:#fbf8ee;border-radius:8px;padding:1rem;margin-top:2rem}.bacaan p{white-space:pre-line}
.nilai{border-top:1px dashed #bbb;margin-top:.8rem;padding-top:.6rem}textarea{width:100%;min-height:3rem;box-sizing:border-box}
"""
PENGANTAR = ("Kerjakan dulu tanpa membuka kunci, lalu cocokkan. Tandai tiap soal: setuju atau perlu diubah. "
             "Catatan di halaman ini tidak tersimpan otomatis, jadi cetak ke PDF (Ctrl+P atau Cmd+P) sebelum menutupnya.")


def _e(teks: object) -> str:
    return html.escape(str(teks))


def _nilai(no: int) -> str:
    return (f'<div class="nilai"><label><input type="radio" name="n{no}"> Setuju</label> '
            f'<label><input type="radio" name="n{no}"> Perlu diubah</label>'
            f'<textarea aria-label="Catatan soal {no}" placeholder="Catatan"></textarea></div>')


def _kunci(kunci: tuple, rincian: list) -> str:
    huruf = ", ".join(HURUF[i] for i in kunci) or "tidak ada yang benar"
    baris = "".join(f"<li>{_e(r)}</li>" for r in rincian)
    return f"<details><summary>Kunci dan pembahasan</summary><p><b>Kunci: {huruf}</b></p><ul>{baris}</ul></details>"


def _kartu(no: int, butir: dict, rincian: list) -> str:
    opsi = "".join(f"<li>{_e(o)}</li>" for o in butir["opsi"])
    return (f'<article><h3>Soal {no}</h3><small>{_e(butir["materi"])}</small><p>{_e(butir["tanya"])}</p>'
            f'{butir.get("gambar") or ""}<p><small>{PETUNJUK[butir["bentuk"]]}</small></p><ol class="opsi">{opsi}</ol>'
            f'{_kunci(tuple(butir["kunci"]), rincian)}{_nilai(no)}</article>')


def _halaman(judul: str, isi: str) -> str:
    return (f'<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f"<title>{_e(judul)}</title><style>{GAYA}</style><h1>{_e(judul)}</h1><p>{PENGANTAR}</p>{isi}</html>")


def _baris_langkah(langkah: object) -> list:
    return [" ".join(map(str, baris)) if isinstance(baris, (list, tuple)) else str(baris) for baris in langkah]


def _baris_keliru(keliru: dict) -> list:
    return [f"Salah langkah {HURUF[int(i)]}: {' '.join(map(str, isi))}" for i, isi in sorted(keliru.items(), key=str)]


def matematika(nomor: int, soal: list) -> str:
    kartu = "".join(_kartu(no, s, _baris_langkah(s["langkah"]) + _baris_keliru(s["keliru"])) for no, s in enumerate(soal, 1))
    return _halaman(f"Lembar periksa guru: Matematika paket draf {nomor}", kartu)


def _kartu_bindo(soal: bindo.Soal) -> str:
    butir = {"materi": soal.materi, "tanya": soal.tanya, "opsi": soal.opsi, "bentuk": soal.bentuk, "kunci": soal.kunci}
    rincian = ([soal.bahas] + [f"Bukti: {b}" for b in soal.bukti]
               + [f"Mengapa {HURUF[i]} salah: {alasan}" for i, alasan in sorted(soal.pengecoh.items())])
    return _kartu(soal.no, butir, rincian)


def bahasa(nomor: int, teks: tuple, soal: tuple) -> str:
    bagian = []
    for bacaan in teks:
        paragraf = "".join(f"<p>{_e(p)}</p>" for p in bacaan.isi)
        rujukan = f"<small>Dasar fakta: {_e(bacaan.rujukan)}</small>" if bacaan.rujukan else ""
        bagian.append(f'<section class="bacaan"><h2>{_e(bacaan.judul)}</h2>{paragraf}{rujukan}</section>')
        bagian.extend(_kartu_bindo(s) for s in soal if s.teks == bacaan.kode)
    return _halaman(f"Lembar periksa guru: Bahasa Indonesia paket {nomor}", "".join(bagian))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--benih", required=True)
    pilihan = parser.parse_args(argv)
    pilihan.folder.mkdir(parents=True, exist_ok=True)
    for nomor in PAKET_DRAF:
        soal = [paket.sebagai_dict(b) for b in paket.buat_paket(f"{pilihan.benih}-{nomor}")]
        (pilihan.folder / f"matematika-draf-{nomor}.json").write_text(
            json.dumps(soal, ensure_ascii=False, indent=1), encoding="utf-8")
        (pilihan.folder / f"matematika-draf-{nomor}.html").write_text(matematika(nomor, soal), encoding="utf-8")
    for nomor in bindo.NOMOR_TRYOUT:
        if bindo._paket(nomor) is None:
            print("Bahasa Indonesia %d dilewati: modul soalnya tidak ada" % nomor)
            continue
        teks, soal = bindo._isi(nomor)
        (pilihan.folder / f"bahasa-indonesia-{nomor}.html").write_text(bahasa(nomor, teks, soal), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
