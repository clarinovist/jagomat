"""Markup halaman Tryout TKA kelas 6 (`/tka/tryout/<n>`), dipakai anak di HP atau laptop.

Renderer murni: soal (tanpa kunci dan pembahasan) masuk lewat argumen dan ditanam sebagai blok JSON; kunci baru
diambil skrip (`tka_tryout_browser`) lewat `data-kunci` setelah anak selesai. Semua layar ada sebagai markup
tersembunyi; skrip hanya mengisi teks dan menampilkan satu layar. Ajakan daftar dan tautan bahan ditulis server
supaya `?dari=` bisa diteruskan.
"""
from __future__ import annotations

import html
import json
from urllib.parse import quote

import brand
import design_tokens as T
import landing
import tka_asal
import tka_soal
from tka_tryout_browser import SKRIP_TRYOUT
from tka_tryout_style import GAYA_TRYOUT

SUMBER_BAWAAN = "langsung"
AWALAN_SIMPANAN = "jagomat_tka"
KOLOM_PUBLIK = ("no", "materi", "kelompok", "bentuk", "tanya", "opsi", "gambar")
COPY_CONTOH = "Soal contoh, bukan tryout sebenarnya"
COPY_SIMPAN = "Jawaban hanya tersimpan di perangkat ini."
COPY_SIAPKAN = "Siapkan kertas untuk menghitung"
SOAL_PER_BAGIAN = 10
JUMLAH_BAGIAN = tka_soal.JUMLAH_SOAL // SOAL_PER_BAGIAN
COPY_HATI = "Tiap materi baru dilihat dari satu atau dua soal, jadi anggap ini petunjuk awal."


def _e(teks: str) -> str:
    return html.escape(teks, quote=True)


def _alamat_kunci(nomor: int, sumber: str) -> str:
    dasar = f"/tka/kunci/{nomor}"
    return dasar if sumber == SUMBER_BAWAAN else f"{dasar}?dari={quote(sumber, safe='')}"


def _tombol(id_tombol: str, teks: str, kelas: str = "tka-t-tombol", atribut: str = "") -> str:
    return f'<button type="button" class="{kelas}" id="{id_tombol}"{atribut}>{_e(teks)}</button>'


def _tombol_kedua(id_tombol: str, teks: str) -> str:
    return _tombol(id_tombol, teks, "tka-t-tombol tka-t-kedua")


def _kartu_bagian(urut: int) -> str:
    """Satu kartu jejak; keadaan selesai/giliran/terkunci diisi skrip dari simpanan."""
    awal, akhir = (urut - 1) * SOAL_PER_BAGIAN + 1, urut * SOAL_PER_BAGIAN
    menit = tka_soal.MENIT // JUMLAH_BAGIAN
    return f"""<li><button type="button" class="tka-t-jj" id="tka-bagian-{urut}" disabled>
<span class="tka-t-jj-n" id="tka-bagian-n-{urut}" aria-hidden="true">{urut}</span>
<span><b>Bagian {urut}</b><span class="tka-t-jj-ket" id="tka-bagian-ket-{urut}">Soal {awal} sampai {akhir}, sekitar {menit} menit</span></span>
</button></li>"""


def _layar_buka(nomor: int) -> str:
    kartu = "".join(_kartu_bagian(urut) for urut in range(1, JUMLAH_BAGIAN + 1))
    pengantar = f"{tka_soal.JUMLAH_SOAL} soal, dicicil {JUMLAH_BAGIAN} bagian. Boleh dilanjut besok di perangkat yang sama."
    ujian = f"Mau seperti ujian? {tka_soal.JUMLAH_SOAL} soal, {tka_soal.MENIT} menit"
    return f"""<section data-layar="buka">
<div class="tka-t-buka-atas">
<div><h1 tabindex="-1">Tryout {nomor}</h1><p id="tka-cicil-ket">{_e(pengantar)}</p></div>
{brand.maskot("membaca")}
</div>
<p id="tka-kabar-bagian" class="tka-t-usai" role="status"></p>
<ol id="tka-jejak" class="tka-t-jejak">{kartu}</ol>
<p class="tka-t-siapkan">{_e(COPY_SIAPKAN)}</p>
<p id="tka-simpan-ket">{_e(COPY_SIMPAN)}</p>
<p id="tka-lanjutan" class="tka-t-lanjutan"></p>
{_tombol("tka-mulai", "Mulai bagian 1", atribut=" disabled")}
{_tombol("tka-ujian", ujian, "tka-t-tautan", " hidden")}
{_tombol("tka-cicil", f"Cicil {JUMLAH_BAGIAN} bagian saja", "tka-t-tautan", " hidden")}
<noscript><p>Tryout ini butuh JavaScript. Nyalakan JavaScript di peramban, lalu muat ulang halaman.</p></noscript>
</section>"""


def _legenda_daftar() -> str:
    return ('<ul class="tka-t-legenda"><li class="tka-t-l-terisi">Terjawab</li><li class="tka-t-l-separuh">Belum lengkap</li>'
            '<li class="tka-t-l-belum">Belum</li><li class="tka-t-l-ragu">? Ragu-ragu</li></ul>')


def _samping() -> str:
    """Daftar nomor di sebelah soal, hanya tampil di layar lebar (pengganti tombol "Daftar nomor")."""
    return f"""<aside class="tka-t-kartu tka-t-samping" aria-labelledby="tka-samping-judul">
<h3 id="tka-samping-judul">Daftar nomor</h3>
<ol id="tka-kisi-samping" class="tka-t-kisi"></ol>
{_legenda_daftar()}
{_tombol_kedua("tka-selesai-samping", "Selesai mengerjakan")}
</aside>"""


def _layar_kerja() -> str:
    return f"""<section data-layar="kerja" hidden>
<div class="tka-t-kolom-soal">
<div class="tka-t-bilah"><div><b id="tka-posisi"></b><span id="tka-sisa"></span></div>
{_tombol_kedua("tka-buka-daftar", "Daftar nomor")}</div>
<div id="tka-ruas" class="tka-t-ruas" role="img" hidden></div>
<p id="tka-habis" class="tka-t-tenang" role="status"></p>
<article class="tka-t-kartu">
<h2 id="tka-judul-soal" tabindex="-1"></h2>
<p id="tka-tanya" class="tka-t-tanya"></p>
<div id="tka-gambar" class="tka-t-gambar"></div>
<div id="tka-jawab"></div>
<label class="tka-t-ragu"><input type="checkbox" id="tka-ragu" aria-describedby="tka-ragu-ket"><span>Tandai ragu-ragu</span></label>
<p id="tka-ragu-ket" class="tka-t-ragu-ket">Jawabanmu tetap dinilai.</p>
</article>
<nav class="tka-t-nav" aria-label="Pindah soal">{_tombol_kedua("tka-mundur", "Sebelumnya")}{_tombol("tka-maju", "Berikutnya")}</nav>
</div>
{_samping()}
</section>"""


def _layar_daftar_dan_yakin() -> str:
    return f"""<section data-layar="daftar" class="tka-t-kartu" hidden>
<h2 tabindex="-1">Daftar nomor</h2>
{_legenda_daftar()}
<ol id="tka-kisi" class="tka-t-kisi"></ol>
<div class="tka-t-aksi">{_tombol_kedua("tka-kembali", "Kembali ke soal")}{_tombol("tka-selesai", "Selesai mengerjakan")}</div>
</section>
<section data-layar="yakin" class="tka-t-kartu" hidden>
<h2 id="tka-yakin-judul" tabindex="-1">Selesai sekarang?</h2>
<p id="tka-sisa-soal"></p>
<div class="tka-t-aksi">{_tombol_kedua("tka-belum", "Kembali mengerjakan")}{_tombol("tka-ya", "Ya, lihat hasil")}</div>
</section>
<section data-layar="muat" class="tka-t-kartu" hidden>
<h2 id="tka-muat-judul" tabindex="-1">Menyiapkan hasil</h2>
<p id="tka-muat-pesan" role="status"></p>
<div class="tka-t-aksi">{_tombol_kedua("tka-muat-kembali", "Kembali ke soal")}{_tombol("tka-coba", "Coba lagi")}</div>
</section>"""


def _ajakan(punya_akun: bool) -> str:
    if punya_akun:
        return '<p><a class="tka-t-tombol" href="/tka/bahan">Kembali ke bahan TKA</a></p>'
    return (
        '<div class="tka-t-ajakan"><h3>Simpan bahan TKA-nya</h3>'
        "<p>Tryout 2 dan 3, 4 ringkasan materi, dan panduan untuk Bunda. Gratis.</p>"
        f'<a class="tka-t-tombol tka-t-koral" href="{tka_asal.tandai("/daftar")}">Daftar gratis</a></div>'
    )


def _puncak_hasil(nomor: int) -> str:
    return f"""<div class="tka-t-puncak">
{brand.maskot("memeriksa", kelas="tka-t-maskot")}
<p class="tka-t-skor"><strong id="tka-benar"></strong> dari {tka_soal.JUMLAH_SOAL}</p>
<h2 tabindex="-1">Hasil tryout {nomor}</h2>
<p id="tka-jumlah-kosong"></p>
</div>"""


def _saran_dan_grafik() -> str:
    return """<div class="tka-t-saran-kotak">
<p id="tka-saran-label" class="tka-t-mulai-dari">Mulai dari sini</p>
<h3 id="tka-saran-judul"></h3>
<p id="tka-saran-utama">Terutama:</p>
<ul id="tka-saran" class="tka-t-saran"></ul>
<p id="tka-saran-pesan"></p>
</div>
<div class="tka-t-kartu"><div id="tka-kelompok"></div></div>"""


def _legenda_hasil() -> str:
    butir = (("benar", "✓ Tepat"), ("keliru", "! Belum tepat"), ("kosong", "– Belum dijawab"),
             ("separuh", "… Belum lengkap"))
    daftar = "".join(f'<li class="tka-t-h tka-t-h-{jenis}">{_e(teks)}</li>' for jenis, teks in butir)
    return f'<ul class="tka-t-legenda">{daftar}</ul>'


def _pembahasan_hasil() -> str:
    return f"""<h3 id="tka-bahas-judul" class="tka-t-judul-bahas"></h3>
<p class="tka-t-petunjuk">Tekan nomor untuk membuka caranya.</p>
<ol id="tka-bahas-kisi" class="tka-t-kisi-hasil"></ol>
{_legenda_hasil()}
<div id="tka-bahas"></div>
<p class="tka-t-hati">{_e(COPY_HATI)}</p>"""


def _ulangi() -> str:
    return f"""<div class="tka-t-ulangi">{_tombol_kedua("tka-ulangi", "Ulangi dari awal")}
<div id="tka-ulangi-yakin" hidden><p>Semua jawaban tryout ini akan dihapus dari perangkat ini. Lanjutkan?</p>
<div class="tka-t-aksi">{_tombol_kedua("tka-ulangi-batal", "Batal")}{_tombol("tka-ulangi-ya", "Ya, hapus")}</div></div>
</div>"""


def _layar_hasil(nomor: int, punya_akun: bool) -> str:
    """Urutan tetap: nilai, saran, grafik, ajakan (tepat di bawah grafik), pembahasan, lalu ulangi."""
    return f"""<section data-layar="hasil" hidden>
<div>{_puncak_hasil(nomor)}
{_saran_dan_grafik()}
{_ajakan(punya_akun)}</div>
<div>{_pembahasan_hasil()}
{_ulangi()}</div>
</section>"""


def _data_soal(butir: list) -> str:
    """Soal sebagai blok data. Hanya kolom `KOLOM_PUBLIK` yang ikut, jadi kunci tidak pernah tertanam;
    tanda "<" di-escape JSON supaya teks soal tidak bisa menutup blok."""
    publik = [{kolom: soal[kolom] for kolom in KOLOM_PUBLIK} for soal in butir]
    teks = json.dumps({"butir": publik, "kelompok": list(tka_soal.KELOMPOK)}, ensure_ascii=False)
    return f'<script type="application/json" id="tka-data">{teks.replace("<", chr(92) + "u003c")}</script>'


def _isi(nomor: int, butir: list, *, sidik: str, sumber: str, contoh: bool, punya_akun: bool) -> str:
    pita = f'<p class="tka-t-pita">{_e(COPY_CONTOH)}</p>' if contoh else ""
    simpanan = f"{AWALAN_SIMPANAN}_{nomor}_{sidik}"
    return f"""<div class="tka-tryout" data-kunci="{_e(_alamat_kunci(nomor, sumber))}" data-simpan="{_e(simpanan)}" data-menit="{tka_soal.MENIT}">
<a class="landing-lewati-st" href="#konten">Lewati ke konten</a>
<header class="tka-t-atas"><a class="tka-merek" href="/tka">{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a><span>Tryout {nomor}</span></header>
{pita}
<main id="konten" tabindex="-1">
<p id="tka-kabar" class="tka-t-peringatan" role="status"></p>
{_layar_buka(nomor)}
{_layar_kerja()}
{_layar_daftar_dan_yakin()}
{_layar_hasil(nomor, punya_akun)}
</main>
</div>
{_data_soal(butir)}
<script>{SKRIP_TRYOUT}</script>"""


def halaman(nomor: int, butir: list, *, sidik: str, sumber: str, contoh: bool, punya_akun: bool) -> bytes:
    """Halaman tryout. `butir` = `tka_soal.publik(nomor)`: tanpa kunci dan pembahasan."""
    isi = _isi(nomor, butir, sidik=sidik, sumber=sumber, contoh=contoh, punya_akun=punya_akun)
    return landing._halaman_publik_stitch(
        f"Tryout TKA {nomor}", isi, kelas_badan="tka-badan", css_tambahan=GAYA_TRYOUT,
    )
