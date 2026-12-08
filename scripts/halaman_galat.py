#!/usr/bin/env python3
"""Generator halaman galat statis Caddy: 503 (situs tertahan) dan 502/504 (app mati). Hanya stdlib.

Keluaran di scripts/halaman_galat/: 503.html, 502.html, dan caddy-handle-errors.caddy (snippet yang ditempel di dalam
blok jagomat.id). Warna diambil dari mesin/design_tokens.py; maskot disematkan sebagai data URI dan logo sebagai SVG
sebaris. Tanpa font, skrip, atau URL eksternal. Keluaran deterministik.

    python3 scripts/halaman_galat.py            # tulis ulang berkas di scripts/halaman_galat/
    python3 scripts/halaman_galat.py --periksa  # kode keluar 1 bila berkas yang di-commit beda dari hasil generator
"""
import argparse
import base64
import html
import importlib.util
import sys
from pathlib import Path
from string import Template

AKAR = Path(__file__).resolve().parents[1]
FOLDER = AKAR / "scripts" / "halaman_galat"
TOKEN = AKAR / "mesin" / "design_tokens.py"
MASKOT = AKAR / "mesin" / "aset" / "maskot-menyapa-v3-240.png"
NAMA_SNIPPET = "caddy-handle-errors.caddy"
# Harus sama dengan PENANDA_GALAT di scripts/tahan_akses.py (dijaga test_halaman_galat.py).
PENANDA = "# jagomat-halaman-galat v1"
REFRESH_DETIK = 30
MASKOT_PX = 112
LEBAR_KARTU = "360px"
FONT_SISTEM = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
HALAMAN = (
    ("503.html", "Jagomat sedang diperbarui",
     "Kami sedang memasang perbaikan. Biasanya selesai dalam 5–10 menit."),
    ("502.html", "Jagomat sedang tidak bisa dibuka",
     "Ada gangguan di server kami. Biasanya pulih sendiri sebentar lagi."),
)
CSS = Template("""\
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px 16px;background:$latar;color:$teks_sub;font-family:$font;line-height:1.5}
.kartu{width:100%;max-width:$lebar;text-align:center}
.merek{display:flex;align-items:center;justify-content:center;gap:8px;font-size:1.25rem;font-weight:800;color:$judul}
.maskot{display:block;width:${maskot_px}px;height:${maskot_px}px;margin:20px auto 12px}
h1{margin:0 0 8px;font-size:1.5rem;line-height:1.25;color:$judul}
.sub{margin:0 0 20px}
.aman{display:flex;align-items:flex-start;gap:10px;margin:0 0 20px;padding:12px 14px;border:1px solid $aman_tepi;border-radius:12px;background:$aman_latar;color:$aman_teks;font-size:.9375rem;text-align:left}
.aman p{margin:0}
.aman svg{flex:none;margin-top:2px}
.coba{display:flex;align-items:center;justify-content:center;min-height:48px;border-radius:12px;background:$koral;color:$putih;font-weight:700;text-decoration:none;box-shadow:0 4px 0 $koral_tepi}
.coba:hover{background:$koral_hover}
.coba:focus-visible{outline:3px solid $fokus;outline-offset:3px}
.auto{margin:14px 0 0;font-size:.875rem}
.kaki{margin:24px 0 0;font-size:.8125rem}
""")
SNIPPET = (
    f"\t{PENANDA} (scripts/halaman_galat/{NAMA_SNIPPET})\n"
    "\thandle_errors 503 {\n"
    "\t\troot * /opt/osn/halaman-galat\n"
    "\t\trewrite * /503.html\n"
    '\t\theader Cache-Control "no-store"\n'
    '\t\theader Retry-After "60"\n'
    "\t\tfile_server {\n"
    "\t\t\tstatus 503\n"
    "\t\t}\n"
    "\t}\n"
    "\thandle_errors 502 504 {\n"
    "\t\troot * /opt/osn/halaman-galat\n"
    "\t\trewrite * /502.html\n"
    '\t\theader Cache-Control "no-store"\n'
    '\t\theader Retry-After "60"\n'
    "\t\tfile_server {\n"
    "\t\t\tstatus {err.status_code}\n"
    "\t\t}\n"
    "\t}\n"
)


def _token():
    spec = importlib.util.spec_from_file_location("design_tokens", TOKEN)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _maskot_data_uri():
    return "data:image/png;base64," + base64.b64encode(MASKOT.read_bytes()).decode("ascii")


def _css(tok):
    return CSS.substitute(
        latar=tok.LATAR_MURID, teks_sub=tok.TEKS_SUBTLE, font=FONT_SISTEM, lebar=LEBAR_KARTU, judul=tok.TEKS_JUDUL,
        maskot_px=MASKOT_PX, aman_tepi=tok.BORDER_TERSIMPAN, aman_latar=tok.LATAR_TERSIMPAN,
        aman_teks=tok.TEKS_TERSIMPAN, koral=tok.AKSEN_KORAL_TUA, putih=tok.TEKS_PUTIH,
        koral_tepi=tok.AKSEN_KORAL_TEPI, koral_hover=tok.AKSEN_KORAL_HOVER, fokus=tok.FOKUS_AKSEN)


def _logo(warna):
    return (
        '<svg viewBox="0 0 48 48" width="26" height="26" fill="none" aria-hidden="true">'
        f'<path d="M6 30 C 10 18, 15 18, 19 27 C 22 34, 26 32, 28 26" stroke="{warna}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M30 24 H 42" stroke="{warna}" stroke-width="6" stroke-linecap="round"/></svg>'
    )


def _centang(warna):
    return (
        '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" aria-hidden="true" focusable="false">'
        f'<path d="M5 12.5l4.2 4.2L19 7" stroke="{warna}" stroke-width="2.4" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>'
    )


def _halaman(judul, sub, tok, maskot):
    judul_aman = html.escape(judul)
    return (
        "<!doctype html>\n"
        '<html lang="id">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta http-equiv="refresh" content="{REFRESH_DETIK}">\n'
        f"<title>{judul_aman}</title>\n"
        f"<style>\n{_css(tok)}</style>\n"
        "</head>\n"
        "<body>\n"
        '<main class="kartu">\n'
        f'<div class="merek">{_logo(tok.AKSEN_MURID_UTAMA)}<span>Jagomat</span></div>\n'
        f'<img class="maskot" src="{maskot}" width="{MASKOT_PX}" height="{MASKOT_PX}" alt="">\n'
        f"<h1>{judul_aman}</h1>\n"
        f'<p class="sub">{html.escape(sub)}</p>\n'
        f'<div class="aman">{_centang(tok.TEKS_TERSIMPAN)}<p><b>Jawaban yang sudah terkirim tetap aman.</b> '
        "Kalau tadi kamu menekan tombol kirim saat halaman ini muncul, ulangi lagi setelah Jagomat kembali.</p></div>\n"
        '<a class="coba" href="">Coba lagi</a>\n'
        f'<p class="auto">Halaman ini mencoba lagi sendiri setiap {REFRESH_DETIK} detik.</p>\n'
        "</main>\n"
        '<footer class="kaki">jagomat.id</footer>\n'
        "</body>\n"
        "</html>\n"
    )


def bangun_keluaran():
    """{nama berkas: isi}; satu-satunya sumber untuk tulis dan --periksa."""
    tok = _token()
    maskot = _maskot_data_uri()
    keluaran = {nama: _halaman(judul, sub, tok, maskot) for nama, judul, sub in HALAMAN}
    keluaran[NAMA_SNIPPET] = SNIPPET
    return keluaran


def _isi_berkas(jalur):
    return jalur.read_text(encoding="utf-8") if jalur.is_file() else None


def beda(keluaran, folder=FOLDER):
    """Nama berkas yang belum ada di folder atau isinya tidak sama dengan hasil generator."""
    return [nama for nama, isi in keluaran.items() if _isi_berkas(folder / nama) != isi]


def tulis(keluaran, folder=FOLDER):
    folder.mkdir(parents=True, exist_ok=True)
    for nama, isi in keluaran.items():
        (folder / nama).write_text(isi, encoding="utf-8")


def _periksa(keluaran):
    selisih = beda(keluaran)
    for nama in selisih:
        print(f"BEDA {nama}")
    if selisih:
        print("jalankan 'python3 scripts/halaman_galat.py' lalu commit ulang berkas di atas")
        return 1
    print("halaman galat sesuai generator")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tulis atau periksa halaman galat statis Caddy.")
    ap.add_argument("--periksa", action="store_true", help="kode keluar 1 bila berkas beda dari hasil generator")
    args = ap.parse_args(argv)
    keluaran = bangun_keluaran()
    if args.periksa:
        return _periksa(keluaran)
    tulis(keluaran)
    for nama, isi in keluaran.items():
        print(f"{nama}\t{len(isi.encode('utf-8'))} byte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
