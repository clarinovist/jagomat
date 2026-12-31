"""Kartu "Tryout TKA" di beranda anak (`/murid`), hanya untuk anak kelas 6 saat TKA terbuka.

Memakai ulang markup dan kelas kartu cek (`cek_murid.kartu_html`) supaya mode gelap ikut. Tanpa kunci atau hasil.
`siswa_id` hanya dari sesi murid (pemanggil). Hanya membaca.
"""
from __future__ import annotations

import cek_gratis
import design_tokens as T
import tka_soal
from akun_ortu_pages import RUTE_BAHAN_TKA

# Tombolnya tautan, sedangkan gaya koral bersama dibuat untuk <button>. Hanya dimuat bila kartunya tampil.
GAYA_KARTU = f"""
.murid-cek-st a.st-tombol-coral {{ box-sizing: border-box; display: flex; align-items: center; justify-content: center;
  min-height: {T.TINGGI_KONTROL}; color: {T.TEKS_PUTIH}; text-decoration: none; }}
"""


def kartu_beranda(kon, siswa_id: int) -> str:
    """"" kecuali TKA terbuka dan kelas sekolah anak ini kelas TKA."""
    if not tka_soal.terbuka() or cek_gratis._kelas_siswa(kon, siswa_id) != tka_soal.KELAS_TKA:
        return ""
    keterangan = "%d tryout, masing-masing %d soal." % (len(tka_soal.NOMOR_TRYOUT), tka_soal.JUMLAH_SOAL)
    return (
        '<section class="murid-cek-st" aria-labelledby="judul-tka-anak">'
        '<div class="murid-cek-atas-st"><h2 id="judul-tka-anak">Tryout TKA</h2></div>'
        f'<p class="murid-cek-teks-st">{keterangan}</p>'
        f'<a class="st-tombol-coral" href="{RUTE_BAHAN_TKA}">Buka tryout TKA</a></section>'
    )
