"""Markup halaman Tryout TKA kelas 6 (`/tka/tryout/<n>` dan `/tka/bahasa/tryout/<n>`), dipakai anak di HP atau laptop.

Satu renderer untuk semua mapel; bedanya dibawa `tka_mapel.Mapel`.

Renderer murni: soal (tanpa kunci dan pembahasan) masuk lewat argumen dan ditanam sebagai blok JSON; kunci baru
diambil skrip (`tka_tryout_browser`) lewat `data-kunci` setelah anak selesai. Semua layar ada sebagai markup
tersembunyi; skrip hanya mengisi teks dan menampilkan satu layar. Ajakan daftar dan tautan bahan ditulis server
supaya `?dari=` bisa diteruskan.
"""
from __future__ import annotations

import functools
import html
import json
from typing import Mapping, Optional, Sequence
from urllib.parse import quote

import brand
import landing
import tka_asal
import tka_mapel
import tka_perkiraan
import tka_soal
from tka_mapel import Mapel
from tka_tryout_browser import SKRIP_TRYOUT
from tka_tryout_style import GAYA_TRYOUT

SUMBER_BAWAAN = "langsung"
AWALAN_SIMPANAN = tka_mapel.MATEMATIKA.awalan
COPY_CONTOH = "Soal contoh, bukan tryout sebenarnya"
COPY_SIMPAN = "Jawaban hanya tersimpan di perangkat ini."
COPY_KIRA = "Perkiraan nilai TKA %s"
COPY_RERATA = "Rata-rata nasional 2026: %s"
COPY_UJIAN_KET = "Di mode ujian, waktu berhenti dulu bila halaman ditutup."
COPY_KOSONG = "Kerjakan soal yang kosong"


@functools.lru_cache(maxsize=None)
def _tabel_perkiraan(rerata: float) -> dict:
    """Tabel rentang per jumlah tryout selesai; bukan kunci, jadi boleh tertanam di halaman."""
    return {str(k): tka_perkiraan.tabel(k, rerata) for k in range(1, len(tka_soal.NOMOR_TRYOUT) + 1)}


def _e(teks: str) -> str:
    return html.escape(teks, quote=True)


def _alamat_kunci(nomor: int, sidik: str, sumber: str, mapel: Mapel) -> str:
    """Membawa sidik soal yang tampil: server menolak bila bank soalnya sudah berganti (`tka_http._kunci`)."""
    dasar = f"{mapel.alamat_kunci(nomor)}?s={quote(sidik, safe='')}"
    return dasar if sumber == SUMBER_BAWAAN else f"{dasar}&dari={quote(sumber, safe='')}"


def _tombol(id_tombol: str, teks: str, kelas: str = "tka-t-tombol", atribut: str = "") -> str:
    return f'<button type="button" class="{kelas}" id="{id_tombol}"{atribut}>{_e(teks)}</button>'


def _tombol_kedua(id_tombol: str, teks: str) -> str:
    return _tombol(id_tombol, teks, "tka-t-tombol tka-t-kedua")


def _kartu_bagian(urut: int, bagian: tuple) -> str:
    """Satu kartu jejak; keadaan selesai/giliran/terkunci diisi skrip dari simpanan."""
    awal, akhir = sum(bagian[:urut - 1]) + 1, sum(bagian[:urut])
    menit = int(tka_soal.MENIT * bagian[urut - 1] / tka_soal.JUMLAH_SOAL + 0.5)  # sama dengan Math.round di skrip
    return f"""<li><button type="button" class="tka-t-jj" id="tka-bagian-{urut}" disabled>
<span class="tka-t-jj-n" id="tka-bagian-n-{urut}" aria-hidden="true">{urut}</span>
<span><b>Bagian {urut}</b><span class="tka-t-jj-ket" id="tka-bagian-ket-{urut}">Soal {awal} sampai {akhir}, sekitar {menit} menit</span></span>
</button></li>"""


def _layar_buka(nomor: int, mapel: Mapel) -> str:
    jumlah = len(mapel.bagian)
    kartu = "".join(_kartu_bagian(urut, mapel.bagian) for urut in range(1, jumlah + 1))
    pengantar = f"{tka_soal.JUMLAH_SOAL} soal, dicicil {jumlah} bagian. Boleh dilanjut besok di perangkat yang sama."
    ujian = f"Mau seperti ujian? {tka_soal.JUMLAH_SOAL} soal, {tka_soal.MENIT} menit"
    return f"""<section data-layar="buka">
<div class="tka-t-buka-atas">
<div><h1 tabindex="-1">Tryout {nomor}</h1><p id="tka-cicil-ket">{_e(pengantar)}</p></div>
{brand.maskot("membaca")}
</div>
<p id="tka-kabar-bagian" class="tka-t-usai" role="status"></p>
<ol id="tka-jejak" class="tka-t-jejak">{kartu}</ol>
<p class="tka-t-siapkan">{_e(mapel.siapkan)}</p>
<p id="tka-simpan-ket">{_e(COPY_SIMPAN)}</p>
<p id="tka-lanjutan" class="tka-t-lanjutan"></p>
{_tombol("tka-mulai", "Mulai bagian 1", atribut=" disabled")}
{_tombol("tka-ujian", ujian, "tka-t-tautan", " hidden")}
<p id="tka-ujian-ket" class="tka-t-ujian-ket" hidden>{_e(COPY_UJIAN_KET)}</p>
{_tombol("tka-cicil", f"Cicil {jumlah} bagian saja", "tka-t-tautan", " hidden")}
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


def _kotak_bacaan() -> str:
    """Wadah bacaan di atas soal (HP) atau di kiri soal (layar lebar); isinya diisi skrip."""
    return f"""<section id="tka-bacaan" class="tka-t-kartu tka-t-bacaan" aria-labelledby="tka-bacaan-judul">
<p id="tka-bacaan-ket" class="tka-t-bacaan-ket"></p>
<h3 id="tka-bacaan-judul"></h3>
{_tombol("tka-bacaan-lipat", "Sembunyikan bacaan", "tka-t-tautan tka-t-bacaan-lipat",
         ' aria-expanded="true" aria-controls="tka-bacaan-isi"')}
<div id="tka-bacaan-isi" class="tka-t-bacaan-isi" tabindex="0" role="region" aria-labelledby="tka-bacaan-judul"></div>
</section>"""


def _soal_dan_nav(mapel: Mapel) -> str:
    isi = f"""<article class="tka-t-kartu">
<h2 id="tka-judul-soal" tabindex="-1"></h2>
<p id="tka-tanya" class="tka-t-tanya"></p>
<div id="tka-gambar" class="tka-t-gambar"></div>
<div id="tka-jawab"></div>
<label class="tka-t-ragu"><input type="checkbox" id="tka-ragu" aria-describedby="tka-ragu-ket"><span>Tandai ragu-ragu</span></label>
<p id="tka-ragu-ket" class="tka-t-ragu-ket">Jawabanmu tetap dinilai.</p>
</article>
<nav class="tka-t-nav" aria-label="Pindah soal">{_tombol_kedua("tka-mundur", "Sebelumnya")}{_tombol("tka-maju", "Berikutnya")}</nav>"""
    if not mapel.ada_bacaan:
        return isi
    return f'<div class="tka-t-belah">{_kotak_bacaan()}<div class="tka-t-sisi-soal">{isi}</div></div>'


def _layar_kerja(mapel: Mapel = tka_mapel.MATEMATIKA) -> str:
    return f"""<section data-layar="kerja" hidden>
<div class="tka-t-kolom-soal">
<div id="tka-bilah" class="tka-t-bilah"><div><b id="tka-posisi"></b><span id="tka-sisa"></span></div>
{_tombol_kedua("tka-buka-daftar", "Daftar nomor")}</div>
<div id="tka-ruas" class="tka-t-ruas" role="img" hidden></div>
<p id="tka-habis" class="tka-t-tenang" role="status"></p>
{_soal_dan_nav(mapel)}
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
<ol id="tka-kosong-nomor" class="tka-t-kisi" aria-label="Soal yang belum dijawab" hidden></ol>
<p id="tka-kosong-ket" hidden></p>
<div class="tka-t-aksi">{_tombol_kedua("tka-belum", "Kembali mengerjakan")}{_tombol("tka-ya", "Ya, lihat hasil")}</div>
</section>
<section data-layar="muat" class="tka-t-kartu" hidden>
<h2 id="tka-muat-judul" tabindex="-1">Menyiapkan hasil</h2>
<p id="tka-muat-pesan" role="status"></p>
<div class="tka-t-aksi">{_tombol_kedua("tka-muat-kembali", "Kembali ke soal")}{_tombol("tka-coba", "Coba lagi")}</div>
</section>"""


def _ajakan(punya_akun: bool, mapel: Mapel) -> str:
    if punya_akun:
        return '<p><a class="tka-t-tombol" href="/tka/bahan">Kembali ke bahan TKA</a></p>'
    return (
        '<div class="tka-t-ajakan"><h3>Simpan bahan TKA-nya</h3>'
        f"<p>{_e(mapel.ajakan)}</p>"
        f'<a class="tka-t-tombol tka-t-koral" href="{tka_asal.tandai("/daftar")}">Daftar gratis</a></div>'
    )


def _perkiraan(mapel: Mapel) -> str:
    """Wadah rentang nilai; angkanya diisi skrip dari tabel di blok data."""
    rerata = COPY_RERATA % ("%.2f" % (mapel.rerata * 100)).replace(".", ",")
    return f"""<div id="tka-kira" class="tka-t-kira" hidden>
<p class="tka-t-kira-judul">{_e(COPY_KIRA % mapel.nama)}</p>
<p id="tka-kira-rentang" class="tka-t-kira-rentang"></p>
<p id="tka-kira-ket"></p>
{_tombol("tka-isi-kosong", COPY_KOSONG, "tka-t-tombol tka-t-kedua tka-t-isi-kosong", " hidden")}
<p id="tka-kira-mentah"></p>
<p class="tka-t-kira-banding">{_e(rerata)}</p>
</div>"""


def _puncak_hasil(nomor: int, mapel: Mapel) -> str:
    return f"""<div class="tka-t-puncak">
{brand.maskot("memeriksa", kelas="tka-t-maskot")}
<p class="tka-t-skor"><strong id="tka-benar"></strong> dari {tka_soal.JUMLAH_SOAL}</p>
<h2 tabindex="-1">Hasil tryout {nomor}</h2>
<p id="tka-jumlah-kosong"></p>
{_perkiraan(mapel)}
</div>"""


def _saran_dan_grafik() -> str:
    return """<div class="tka-t-saran-kotak">
<p id="tka-saran-label" class="tka-t-mulai-dari">Mulai dari sini</p>
<h3 id="tka-saran-judul"></h3>
<p id="tka-saran-utama" class="tka-t-urutan-judul">Urutan topik yang paling menaikkan nilai:</p>
<ol id="tka-saran" class="tka-t-saran"></ol>
<p id="tka-saran-pesan"></p>
</div>
<div class="tka-t-kartu"><div id="tka-kelompok"></div></div>"""


def _legenda_hasil() -> str:
    butir = (("benar", "✓ Tepat"), ("keliru", "! Belum tepat"), ("kosong", "– Belum dijawab"),
             ("separuh", "… Belum lengkap"))
    daftar = "".join(f'<li class="tka-t-h tka-t-h-{jenis}">{_e(teks)}</li>' for jenis, teks in butir)
    return f'<ul class="tka-t-legenda">{daftar}</ul>'


def _pembahasan_hasil(mapel: Mapel) -> str:
    return f"""<h3 id="tka-bahas-judul" class="tka-t-judul-bahas"></h3>
<p class="tka-t-petunjuk">Tekan nomor untuk membuka caranya.</p>
<ol id="tka-bahas-kisi" class="tka-t-kisi-hasil"></ol>
{_legenda_hasil()}
<div id="tka-bahas"></div>
<p class="tka-t-hati">{_e(mapel.hati)}</p>"""


def _ulangi() -> str:
    return f"""<div class="tka-t-ulangi">{_tombol_kedua("tka-ulangi", "Ulangi dari awal")}
<div id="tka-ulangi-yakin" hidden><p>Semua jawaban tryout ini akan dihapus dari perangkat ini. Lanjutkan?</p>
<div class="tka-t-aksi">{_tombol_kedua("tka-ulangi-batal", "Batal")}{_tombol("tka-ulangi-ya", "Ya, hapus")}</div></div>
</div>"""


def _layar_hasil(nomor: int, punya_akun: bool, mapel: Mapel) -> str:
    """Urutan tetap: nilai, saran, grafik, ajakan (tepat di bawah grafik), pembahasan, lalu ulangi."""
    return f"""<section data-layar="hasil" hidden>
<div>{_puncak_hasil(nomor, mapel)}
{_saran_dan_grafik()}
{_ajakan(punya_akun, mapel)}</div>
<div>{_pembahasan_hasil(mapel)}
{_ulangi()}</div>
</section>"""


def _ringkasan_lain(sidik_lain: Mapping[int, str], mapel: Mapel) -> list:
    """Nama `localStorage` ringkasan hasil tryout lain mapel yang sama (ditulis `tka_hasil_browser.simpanRingkas`)."""
    return [mapel.nama_simpanan(n, s) + "_hasil" for n, s in sorted(sidik_lain.items())]


_KOLOM_BACAAN = ("kode", "jenis", "judul", "isi")


def _data_soal(butir: list, sidik_lain: Mapping[int, str], mapel: Mapel, bacaan: Sequence) -> str:
    """Soal (dan bacaannya) sebagai blok data. Hanya kolom publik yang ikut, jadi kunci tidak pernah tertanam;
    tanda "<" di-escape JSON supaya teks soal tidak bisa menutup blok."""
    publik = [{kolom: soal[kolom] for kolom in mapel.kolom_publik} for soal in butir]
    data = {"butir": publik, "kelompok": list(mapel.bank.KELOMPOK), "materi": list(mapel.bank.MATERI),
            "perkiraan": _tabel_perkiraan(mapel.rerata), "lain": _ringkasan_lain(sidik_lain, mapel),
            "bagian": list(mapel.bagian), "semuaTepat": mapel.semua_tepat, "judulBahas": mapel.judul_bahas}
    if mapel.ada_bacaan:
        data["bacaan"] = [{kolom: teks[kolom] for kolom in _KOLOM_BACAAN} for teks in bacaan]
    teks = json.dumps(data, ensure_ascii=False)
    return f'<script type="application/json" id="tka-data">{teks.replace("<", chr(92) + "u003c")}</script>'


def _kepala(nomor: int, mapel: Mapel) -> str:
    return (f'<header class="tka-t-atas"><a class="tka-merek" href="/tka">{brand.mark("topbar")}'
            f'<span><span class="tka-t-nama">{_e(tka_soal.NAMA_TRYOUT)}</span>'
            f'<small>{_e(mapel.nama)}</small></span></a>'
            f'<span class="tka-t-atas-nomor">Tryout {nomor}</span></header>')


def _isi(nomor: int, butir: list, *, sidik: str, sumber: str, contoh: bool, punya_akun: bool,
         sidik_lain: Mapping[int, str], mapel: Mapel, bacaan: Sequence) -> str:
    pita = f'<p class="tka-t-pita">{_e(COPY_CONTOH)}</p>' if contoh else ""
    simpanan = mapel.nama_simpanan(nomor, sidik)
    kelas = "tka-tryout tka-t-berbacaan" if mapel.ada_bacaan else "tka-tryout"
    return f"""<div class="{kelas}" data-kunci="{_e(_alamat_kunci(nomor, sidik, sumber, mapel))}" data-simpan="{_e(simpanan)}" data-menit="{tka_soal.MENIT}">
<a class="landing-lewati-st" href="#konten">Lewati ke konten</a>
{_kepala(nomor, mapel)}
{pita}
<main id="konten" tabindex="-1">
<p id="tka-kabar" class="tka-t-peringatan" role="status"></p>
{_layar_buka(nomor, mapel)}
{_layar_kerja(mapel)}
{_layar_daftar_dan_yakin()}
{_layar_hasil(nomor, punya_akun, mapel)}
</main>
<footer class="tka-t-kaki"><p>{_e(tka_soal.BUKAN_PENYELENGGARA)}</p></footer>
</div>
{_data_soal(butir, sidik_lain, mapel, bacaan)}
<script>{SKRIP_TRYOUT}</script>"""


def halaman(nomor: int, butir: list, *, sidik: str, sumber: str, contoh: bool, punya_akun: bool,
            sidik_lain: Optional[Mapping[int, str]] = None, mapel: Mapel = tka_mapel.MATEMATIKA,
            bacaan: Sequence = ()) -> bytes:
    """Halaman tryout. `butir` = `mapel.bank.publik(nomor)`: tanpa kunci dan pembahasan. `sidik_lain` = {nomor: sidik}
    tryout lain, untuk membaca ringkasannya di HP. `bacaan` = `mapel.bacaan(nomor)`."""
    isi = _isi(nomor, butir, sidik=sidik, sumber=sumber, contoh=contoh, punya_akun=punya_akun,
               sidik_lain=sidik_lain or {}, mapel=mapel, bacaan=bacaan)
    return landing._halaman_publik_stitch(
        tka_soal.NAMA_TRYOUT, isi, kelas_badan="tka-badan", css_tambahan=GAYA_TRYOUT,
    )
