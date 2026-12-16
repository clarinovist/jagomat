"""Ruang sesi opsional untuk panel. Alamat bersama kembali ke router dan palang asli."""
import http.cookies
import re
import urllib.parse

PINTU = {"/admin/masuk": "admin", "/guru/masuk": "guru"}
BERSAMA = frozenset(("akun", "anak", "sesi", "lampiran", "lembar", "keluar", "lembaga",
                     "persetujuan", "langganan", "siklus", "latihan", "cetak", "laporan",
                     "pesanan", "paket-coba", "cek-kemampuan", "buat", "asisten"))
_ATRIBUT = re.compile(rb'((?:href|action|src)=")(/[^"]*)"')


def _bersama(url):
    return url.startswith("/") and re.split(r"[/#?]", url[1:], 1)[0] in BERSAMA


def siapkan(handler):
    """Pilih satu kuki menurut jalur. Alias bersama tidak pernah memakai sesi utama."""
    handler.panel = ""
    jalur = urllib.parse.urlparse(handler.path).path.rstrip("/")
    if jalur in PINTU:
        handler.panel = PINTU[jalur]
        return
    peran = jalur.split("/")[1] if jalur.startswith("/") else ""
    if peran not in PINTU.values():
        return
    awalan = "/" + peran + "/ruang"
    if handler.path.startswith(awalan + "/") and _bersama(handler.path[len(awalan):]):
        handler.panel = peran
        handler.path = handler.path[len(awalan):]
        return
    try:
        kuki = http.cookies.SimpleCookie(handler.headers.get("Cookie", ""))
    except http.cookies.CookieError:
        handler.panel = peran
        return
    if "osn_" + peran in kuki:
        handler.panel = peran


def alamat(panel, url):
    return "/" + panel + "/ruang" + url if panel and _bersama(url) else url


def tautan(handler, isi):
    """Pertahankan konteks panel untuk tautan dan form layanan bersama."""
    panel = getattr(handler, "panel", "")
    if not panel:
        return isi
    return _ATRIBUT.sub(lambda m: m[1] + alamat(panel, m[2].decode()).encode() + b'"', isi)
