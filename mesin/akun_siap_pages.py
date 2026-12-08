"""Layar "Akun siap" sesudah daftar akun anak (mockup Pintu Masuk layar 3, keputusan Pemilik 3 Des 2026).

Layar jeda baca-saja supaya Ayah/Bunda sempat mencatat nama login, lalu mulai cek gratis. Sisi murid:
`siswa_id` dan nama login hanya dari sesi (lihat `student_http`). Sengaja TIDAK menampilkan sandi, nomor
WhatsApp orang tua, atau kode murid. Aman dibuka ulang: tidak menulis apa pun.
"""
from __future__ import annotations

import html
from typing import Optional

import brand
from murid_shell import bungkus_murid, ikon_murid, kepala_murid, topbar_murid
from style_stitch import gaya_stitch

RUTE = "/murid/akun-siap"
RUTE_MULAI_CEK = "/murid/cek/mulai"
ALAMAT_MASUK = "jagomat.id/masuk"
COPY_ALIS = "Berhasil"
COPY_SUB = "%s sudah masuk di HP ini. Simpan info di bawah supaya bisa masuk lagi nanti."
COPY_JUDUL_INFO = "Info masuk %s"
COPY_SANDI = "yang tadi Bunda/Ayah buat"
COPY_CATATAN = (
    "Tulis atau simpan nama login ini. Kalau sandinya lupa, Bunda/Ayah cukup chat admin dari nomor WhatsApp "
    "yang tadi diisi."
)
# (bagian tebal, lanjutan) per langkah, mockup Pintu Masuk layar 3.
COPY_LANGKAH_CEK = (
    ("20 soal sesuai kelasnya, sekitar 25–30 menit.", "Biarkan %s mengerjakan sendiri."),
    ("Hasilnya muncul di halaman Ayah/Bunda.", "Pasang PIN kalau Bunda tidak ingin %s membukanya."),
)
COPY_TOMBOL_CEK = "Mulai cek kemampuan"
COPY_NANTI = "Nanti saja, ke beranda %s"
COPY_KE_BERANDA = "Ke beranda %s"


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def nama_sapaan(nama_lengkap: Optional[str]) -> str:
    """Kata pertama nama anak; "Anak" bila kosong."""
    kata = (nama_lengkap or "").split()
    return kata[0] if kata else "Anak"


def _kartu_info(nama_login: str, sapaan: str) -> str:
    baris = (
        ("Nama login", '<span class="siap-kode-st">%s</span>' % _e(nama_login)),
        ("Sandi", '<span class="siap-sandi-st">%s</span>' % _e(COPY_SANDI)),
        ("Masuk di", _e(ALAMAT_MASUK)),
    )
    isi = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (_e(k), v) for k, v in baris)
    return ('<section class="siap-info-st" aria-labelledby="judul-info">'
            '<h2 id="judul-info">%s</h2><dl>%s</dl>'
            '<p class="siap-catatan-st">%s<span>%s</span></p></section>') % (
                _e(COPY_JUDUL_INFO % sapaan), isi, ikon_murid("info"), _e(COPY_CATATAN))


def _bagian_cek(sapaan: str, cek_aktif: bool) -> str:
    if not cek_aktif:
        return ('<p class="siap-aksi-st"><a class="siap-tombol-st" href="/murid">%s</a></p>'
                % _e(COPY_KE_BERANDA % sapaan))
    langkah = "".join('<li><span class="siap-no-st" aria-hidden="true">%d</span><span><b>%s</b> %s</span></li>'
                      % (n, _e(tebal), _e(lanjut % sapaan))
                      for n, (tebal, lanjut) in enumerate(COPY_LANGKAH_CEK, 1))
    return ('<section class="siap-cek-st" aria-labelledby="judul-cek">'
            '<h2 id="judul-cek">Selanjutnya: cek kemampuan gratis</h2><ol>%s</ol></section>'
            '<form class="siap-aksi-st" method="post" action="%s">'
            '<button class="siap-tombol-st" type="submit">%s%s</button></form>'
            '<p class="siap-nanti-st"><a href="/murid">%s</a></p>') % (
                langkah, _e(RUTE_MULAI_CEK), _e(COPY_TOMBOL_CEK), ikon_murid("panah"), _e(COPY_NANTI % sapaan))


def halaman(*, nama_login: str, nama_lengkap: Optional[str], kelas: Optional[int], cek_aktif: bool) -> bytes:
    """Render layar Akun siap. Semua nilai di-escape; tidak ada sandi, kontak, atau kode murid."""
    sapaan = nama_sapaan(nama_lengkap)
    label = sapaan + (" · Kelas %d" % kelas if type(kelas) is int else "")
    isi = (
        topbar_murid('<span class="siap-label-st">%s</span>' % _e(label))
        + '<main class="siap-badan-st" aria-labelledby="judul-siap">'
        + '<div class="siap-sapa-st">'
        + brand.maskot("merayakan", 96, kelas="siap-maskot-st")
        + '<p class="siap-alis-st">%s</p>' % _e(COPY_ALIS)
        + '<h1 id="judul-siap">Akun %s sudah siap</h1>' % _e(sapaan)
        + '<p class="siap-sub-st">%s</p></div>' % _e(COPY_SUB % sapaan)
        + _kartu_info(nama_login, sapaan)
        + _bagian_cek(sapaan, cek_aktif)
        + "</main>"
    )
    halaman_html = ("<!DOCTYPE html><html lang=\"id\"><head><meta charset=\"utf-8\">"
                    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                    "<title>%s</title>%s%s</head><body class=\"st\">%s</body></html>") % (
        _e(brand.judul("Akun siap")), brand.tag_kepala(), kepala_murid(gaya_stitch()), bungkus_murid(isi))
    return halaman_html.encode()
