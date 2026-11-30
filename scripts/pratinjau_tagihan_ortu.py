#!/usr/bin/env python3
"""Pratinjau visual kartu tagihan orang tua memakai shell halaman asli.

Halaman uji HTML telanjang pernah menyesatkan: `document.fonts` kosong sehingga
judul dan nominal jatuh ke Helvetica, teks badan ke Times, dan latar putih —
padahal halaman `/orang-tua` memuat @font-face lokal dari `/aset/`, `body.st`,
dan `bungkus_murid()`. Skrip ini membangun dokumen lewat `orang_tua_pages._dokumen`
(yaitu `kepala_murid()` + `body.st` + `bungkus_murid()`) lalu menyajikan `/aset/`
dari allow-list `brand.berkas`, supaya yang tampil sama dengan halaman asli.

Isinya hanya contoh sintetis empat keadaan kartu; tanpa DB, store, atau data anak.

Jalankan:
    mesin/.venv/bin/python scripts/pratinjau_tagihan_ortu.py [--port 8799]
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys

AKAR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AKAR / "mesin"))

import brand  # noqa: E402
import kelas_masa as km  # noqa: E402
import kelas_pages as kp  # noqa: E402
import orang_tua_pages as op  # noqa: E402

NOMOR_WA_CONTOH = "https://wa.me/628000000000"


def contoh_tagihan() -> list:
    """Empat keadaan kartu mockup 30 Nov 2026, semuanya data sintetis."""
    return [
        km.KartuTagihan("private", "Private", 1, "belum_bayar", "2026-12-02T10:00:00",
                        640_000, 640_123),
        km.KartuTagihan("mini", "Mini Class", 2, "menunggu", "2026-12-02T10:00:00",
                        300_000, 300_456, diunggah="2026-11-30T09:00:00"),
        km.KartuTagihan("private", "Private", 3, "ditolak", "2026-12-02T10:00:00",
                        640_000, 640_789, alasan_tolak="Nominal tidak sesuai",
                        diunggah="2026-11-30T09:00:00"),
        km.KartuTagihan("mini", "Mini Class", 4, "aktif", "2026-12-02T10:00:00",
                        300_000, 300_012, diunggah="2026-11-30T09:00:00",
                        mulai="2026-12-05T00:00:00"),
    ]


def dokumen() -> bytes:
    """Dokumen kartu di dalam shell asli halaman orang tua."""
    kartu = kp.kartu_tagihan(contoh_tagihan(), "Anak Contoh", NOMOR_WA_CONTOH)
    badan = '<div class="funnel-alur-st">' + op._kepala() + kartu + "</div>"
    return op._dokumen(badan, ceria=True)


class Penangan(BaseHTTPRequestHandler):
    """Hanya `/` dan aset brand lewat allow-list; tidak membaca filesystem bebas."""

    halaman = b""

    def do_GET(self) -> None:  # noqa: N802
        jalur = self.path.split("?", 1)[0]
        if jalur in ("/", "/index.html"):
            return self._kirim(self.halaman, "text/html; charset=utf-8")
        if jalur.startswith("/aset/"):
            got = brand.berkas(jalur[len("/aset/"):])
            if got is not None:
                return self._kirim(*got)
        self.send_error(404)

    def _kirim(self, isi: bytes, mime: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(isi)

    def log_message(self, format, *args) -> None:  # noqa: A002
        pass


def utama() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8799)
    arg = parser.parse_args()
    Penangan.halaman = dokumen()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", arg.port), Penangan)
    except OSError as exc:
        print(f"Port {arg.port} tidak bisa dipakai: {exc}", file=sys.stderr)
        return 1
    print(f"Pratinjau kartu tagihan (shell asli): http://127.0.0.1:{arg.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(utama())
