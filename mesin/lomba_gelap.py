"""CSS mode gelap Latihan Lomba sisi anak (awal, pengantar, soal, Latihan Belajar, hasil): palet Laut Malam.

`GAYA_LOMBA_GELAP` dimuat paling akhir oleh `contest_pages.dokumen`, jadi hanya halaman anak (`body.lomba`) yang terkena;
halaman guru yang memakai `GAYA_HASIL` tidak berubah. Aturan halaman hasil (`hl-*`) dipisah di `GAYA_HASIL_GELAP` dan hanya
dimuat `halaman_hasil_anak`: layar soal tidak boleh memuat nama kelas hasil (palang murid, `test_contest_pages`). Diagram SVG bertinta gelap diberi alas terang, warnanya tidak dibalik.
"""
from __future__ import annotations

import design_tokens as T
from gelap_dasar import dasar, media

_B = "body.lomba"
_KARTU = f"background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; color: {T.MALAM_TEKS};"
_KONTROL = f"background: {T.MALAM_KARTU}; border-color: {T.MALAM_BATAS_PILIHAN}; color: {T.MALAM_TEKS};"
_BAIK = f"background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; color: {T.MALAM_BAIK_TEKS};"
_SALAH = f"background: {T.MALAM_SALAH_LATAR}; border-color: {T.MALAM_SALAH_BORDER}; color: {T.MALAM_SALAH_TEKS};"
_HANGAT = f"background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; color: {T.MALAM_HANGAT_TEKS};"
_TEAL = f"background: {T.MALAM_AKSEN_LATAR}; border-color: {T.MALAM_AKSEN}; color: {T.MALAM_TEKS};"
_NETRAL = f"background: {T.MALAM_LENCANA}; color: {T.MALAM_TEKS};"


def _daftar(*selektor: str) -> str:
    return ", ".join(f"{_B} {s}" for s in selektor)


_ALAS = (f"box-sizing: border-box; padding: {T.SP_2}; background: {T.MALAM_ALAS_DIAGRAM}; "
         f"border-radius: {T.RADIUS_SEDANG};")

GAYA_LOMBA_GELAP = media(f"""
  :root {{ background: {T.MALAM_LATAR}; }}""" + dasar(_B) + f"""
  {_B} .murid-topbar-st {{ background: {T.MALAM_LATAR}; }}
  {_B} :is(h1, h2, h3) {{ color: {T.MALAM_TEKS}; }}
  {_daftar(".kartu", ".daftar-nomor", ".target-baris", ".peta-berjalan li")} {{ {_KARTU} }}
  {_daftar(".tombol.sekunder", ".pilih", ".nomor.belum", ".isian input", ".pilihan-mode", ".tautan-latihan",
           ".belajar-baris")} {{ {_KONTROL} }}
  {_daftar(".target-baris b", ".nilai-terbaik-baris strong", ".judul", ".berjalan-judul", ".tombol-ragu")} {{ color: {T.MALAM_TEKS}; }}
  {_daftar(".mode-detail", ".pm-panah", ".catatan-kecil", ".nilai-terbaik-baris > span:not(.label-mode)", ".topik",
           ".belajar-panah", ".bantuan")} {{ color: {T.MALAM_REDUP}; }}
  {_daftar(".tersimpan", ".tersimpan span", ".target-baris.capai b")} {{ color: {T.MALAM_BAIK_TEKS}; }}
  {_B} .berjalan-sisa {{ color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .isian input {{ color-scheme: dark; }}
  {_daftar(".pilih .huruf", ".label-mode")} {{ {_NETRAL} }}
  {_daftar(".pilih.dipilih", ".nomor.sudah", ".label-mode.latihan", ".pm-ik.lat", ".peta-berjalan li.isi")} {{ {_TEAL} }}
  {_B} .pilih.dipilih {{ box-shadow: inset 0 0 0 1px {T.MALAM_AKSEN}; }}
  {_B} .pilih.dipilih .huruf {{ background: {T.MALAM_AKSEN}; color: {T.MALAM_LATAR}; }}
  {_daftar(".target-baris.capai", ".target-capai span", ".belajar-sudah", ".belajar-hasil.benar", ".pm-ik.fok")} {{ {_BAIK} }}
  {_daftar(".belajar-hasil.salah", ".kotak-berjalan", ".label-mode.simulasi", ".pm-ik.sim", ".nomor.ragu")} {{ {_HANGAT} }}
  {_B} .kotak-berjalan .pm-ik {{ background: {T.MALAM_KARTU}; }}
  {_daftar(".galat", ".bilah-sesi .timer.merah")} {{ {_SALAH} }}
  {_daftar(".bilah-sesi", ".lomba-hero")} {{ border: {T.TEBAL_GARIS} solid {T.MALAM_BORDER}; }}
  {_daftar(".kartu-soal svg", ".pilih svg")} {{ {_ALAS} }}
""")

GAYA_HASIL_GELAP = media(f"""
  {_daftar(".hl-kartu", ".hl-lipat", ".hl-soal", ".hl-ubin-topik li")} {{ {_KARTU} }}
  {_B} .hl-ai-tombol {{ {_KONTROL} }}
  {_daftar(".hl-mode", ".angka-besar small", ".hl-sub", ".hl-topik", ".hl-ai-teks small")} {{ color: {T.MALAM_REDUP}; }}
  {_B} .angka-besar {{ color: {T.MALAM_AKSEN}; }}
  {_B} .hl-banding {{ color: {T.MALAM_BAIK_TEKS}; }}
  {_daftar(".hl-huruf", ".hl-nomor", ".peta-nomor.hl-kosong-jawab", ".hl-status.hl-kosong-jawab")} {{ {_NETRAL} }}
  {_B} .hl-pilih.hl-dipilih {{ {_TEAL} }}
  {_daftar(".peta-nomor.hl-benar", ".hl-status.hl-benar", ".hl-pilih.hl-kunci")} {{ {_BAIK} }}
  {_daftar(".peta-nomor.hl-salah", ".hl-status.hl-salah", ".hl-habis")} {{ {_SALAH} }}
  {_B} .hl-soal svg {{ {_ALAS} }}
""")
