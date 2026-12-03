"""Halaman 2 PDF Peta Kemampuan (F6): aspek dan jenis kesalahan (v4), cara mengerjakan, saran di rumah, rekomendasi,
catatan guru, catatan kaki, dan penutup.

Urutan gambar, dan karena itu urutan teks di berkas, mengikuti _halaman_2 di peta_laporan_ortu_v3. Dua penolong privat
dipakai dari peta_v3_halaman2 (_ubin, _rata_detik) karena tidak ada padanan publik; keduanya hanya membaca data.
"""
from __future__ import annotations

import re

import design_tokens as T
import peta_aspek
import peta_jenis_kesalahan as pjk
import peta_laporan_ortu_pages as v1
import peta_laporan_snapshot as snap
import peta_pdf_gaya as g
import peta_pdf_grafik as grafik
import peta_pdf_kartu as kt
from peta_pdf_proses import punya_proses
from peta_pdf_alur import ukur
import peta_v3_aturan as aturan
import peta_v3_grafik as grafik_web
import peta_v3_halaman2 as web
import peta_v4_aspek_html as aspek_web
import peta_v4_kesalahan_html as kesalahan_web
from peta_laporan_ortu_v2 import TEKS_REKOMENDASI
from peta_pdf_alur import JARAK_BLOK, baris_kolom, blok_kosong, tumpuk
from peta_pdf_gambar import SPASI, Kanvas
from peta_pdf_huruf import lebar_teks
from peta_saran_rumah import kelas_saran, pilih_saran
from peta_v3_html import tanggal

PEMISAH_PARAGRAF = re.compile(r"\n[ \t]*\n")  # sama dengan _PEMISAH_PARAGRAF di peta_laporan_ortu_pages
KOLOM_DUA = (1.3, 1.0)
JARAK_ASPEK = 6.0
JARAK_BARIS_ASPEK = 6.0
JARAK_SALAH = 6.0
TINGGI_TUMPUK = 6.0
DIAMETER_TITIK = 6.0
LEBAR_LV = 14.0
JARAK_LV = 8.0
TINGGI_METER = 5.0
UKURAN_UBIN_ANGKA = 13.0
PAD_UBIN = 6.0
JARAK_UBIN = 6.0
JARAK_CARA = 8.0
JARAK_SARAN = 4.0
JARAK_CATATAN = 4.0
UKURAN_PENUTUP = 10.8  # .86rem pada p penutup (override v4)
JARAK_KAKI_PENUTUP = 4.0
PAD_PENUTUP = 14.0


def paragraf_catatan(catatan) -> list:
    """Paragraf catatan Guru seperti web: dipisah baris kosong, dirapikan, paragraf kosong dibuang."""
    teks = str(catatan).replace("\r\n", "\n").replace("\r", "\n").strip()
    return [p.strip() for p in PEMISAH_PARAGRAF.split(teks) if p.strip()]


def catatan_tampil(peta: dict) -> list:
    """Catatan Guru hanya untuk laporan jalur lama; catatan sistem tidak pernah ditampilkan (seperti web)."""
    if bool(peta.get("oleh_sistem", False)):
        return []
    return paragraf_catatan(peta.get("catatan") or "")


def berpikir_tampil(isi: dict) -> bool:
    """Sama dengan bagian_berpikir di web: hanya versi 4 dengan minimal satu tingkat yang berisi soal."""
    return isi.get("versi") == snap.VERSI_ISI_V4 and any(b["total"] > 0 for b in isi.get("aspek") or ())


def _paragraf_blok(teks: str, ukuran: float, *, tebal: bool = False, warna: str = g.TEKS_ISI):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        return k.paragraf(x, y, lebar, teks, ukuran, warna=warna, tebal=tebal)
    return blok


def _tumpuk_blok(blok_daftar: list, jarak: float):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        return tumpuk(k, x, y, lebar, blok_daftar, jarak)
    return blok


# --- Aspek berpikir (v4) ----------------------------------------------------------------------------------------------

def _baris_aspek(k, x: float, y: float, lebar: float, baris: dict) -> float:
    """Tingkat: angka tingkat, nama tebal, angka benar/total (atau kalimat belum ada), meter, lalu deskripsi."""
    tingkat, benar, total = baris["tingkat"], baris["benar"], baris["total"]
    k.kotak(x, y, LEBAR_LV, LEBAR_LV, isi=g.AKSEN_SOROT, jari=LEBAR_LV / 2)
    k.teks(x + LEBAR_LV / 2, y + (LEBAR_LV - g.UKURAN_KECIL * SPASI) / 2, str(tingkat), g.UKURAN_KECIL,
           warna=g.TEKS_PUTIH, tebal=True, rata="tengah")
    x_isi = x + LEBAR_LV + JARAK_LV
    lebar_isi = lebar - LEBAR_LV - JARAK_LV
    angka = f"{benar}/{total}" if total else aspek_web.COPY_BELUM
    lebar_angka = lebar_teks(angka, g.UKURAN_KECIL, True)
    h_nama = k.paragraf(x_isi, y, lebar_isi - lebar_angka - 6, peta_aspek.NAMA_TINGKAT[tingkat], g.UKURAN_ISI,
                        warna=g.TEKS_JUDUL, tebal=True)
    k.teks(x + lebar, y, angka, g.UKURAN_KECIL, warna=g.TEKS_JUDUL if total else g.TEKS_ISI, tebal=bool(total),
           rata="kanan")
    cur = y + max(h_nama, g.UKURAN_KECIL * SPASI) + 3
    if total:
        warna_meter = g.STATUS_WARNA[aturan.status_materi(benar, total)]["titik"]
        kt.batang_meter(k, x_isi, cur, lebar_isi, TINGGI_METER, benar, total, warna_meter)
        cur += TINGGI_METER + 3
    h_deskripsi = k.paragraf(x_isi, cur, lebar_isi, aspek_web.DESKRIPSI_TINGKAT[tingkat], g.UKURAN_KECIL,
                             warna=g.TEKS_ISI)
    return cur + h_deskripsi - y


def _isi_aspek(aspek: list):
    urut = sorted(aspek, key=lambda b: b["tingkat"], reverse=True)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        cur = y + k.paragraf(x, y, lebar, aspek_web.COPY_SUB, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        cur += JARAK_ASPEK
        for baris in urut:
            cur += _baris_aspek(k, x, cur, lebar, baris) + JARAK_BARIS_ASPEK
        runs = [(aspek_web.COPY_ARTINYA, True, g.TEKS_JUDUL, None), (" ", False, g.TEKS_ISI, None),
                (aspek_web.kalimat_artinya(aspek), False, g.TEKS_ISI, None)]
        cur += k.paragraf_campur(x, cur, lebar, runs, g.UKURAN_KECIL)
        return cur - y
    return blok


def _blok_aspek(isi: dict):
    return kt.blok_kartu(aspek_web.COPY_JUDUL, _isi_aspek(isi["aspek"]))


# --- Jenis kesalahan (v4) ---------------------------------------------------------------------------------------------

def _keterangan(jenis: str) -> str:
    if jenis == "cepat":
        return kesalahan_web.COPY_CEPAT % pjk.AMBANG_CEPAT_DETIK
    return kesalahan_web.KETERANGAN[jenis]


def _tumpuk_salah(k, x: float, y: float, lebar: float, kesalahan: list, total: int) -> float:
    """Batang tumpuk tanpa teks: satu segmen per jenis, lebarnya sebanding jumlah."""
    cur = x
    for baris in kesalahan:
        if baris["jumlah"] == 0:
            continue
        lebar_segmen = lebar * baris["jumlah"] / total
        k.kotak(cur, y, lebar_segmen, TINGGI_TUMPUK, isi=g.JENIS_WARNA[baris["jenis"]])
        cur += lebar_segmen
    return TINGGI_TUMPUK


def _baris_salah(k, x: float, y: float, lebar: float, baris: dict) -> float:
    """Jenis: titik warna, label tebal, keterangan, daftar soal (bila ada), lalu jumlah di kanan."""
    jenis, jumlah = baris["jenis"], baris["jumlah"]
    if jumlah == 0:
        keterangan, soal = kesalahan_web.COPY_NOL, ""
    else:
        keterangan = _keterangan(jenis)
        soal = kesalahan_web.COPY_SOAL % ", ".join(str(nomor) for nomor in baris["nomor"])
    k.kotak(x, y + 3, DIAMETER_TITIK, DIAMETER_TITIK, isi=g.JENIS_WARNA[jenis], jari=DIAMETER_TITIK / 2)
    x_teks = x + DIAMETER_TITIK + JARAK_SALAH
    lebar_teks_baris = lebar - DIAMETER_TITIK - 2 * JARAK_SALAH - lebar_teks(str(jumlah), g.UKURAN_ISI, True)
    cur = y + k.paragraf(x_teks, y, lebar_teks_baris, pjk.LABEL_JENIS_KESALAHAN[jenis], g.UKURAN_ISI,
                         warna=g.TEKS_JUDUL, tebal=True)
    cur += k.paragraf(x_teks, cur, lebar_teks_baris, keterangan, g.UKURAN_KECIL, warna=g.TEKS_ISI)
    if soal:
        cur += k.paragraf(x_teks, cur, lebar_teks_baris, soal, g.UKURAN_KECIL, warna=g.TEKS_ISI, tebal=True)
    k.teks(x + lebar, y, str(jumlah), g.UKURAN_ISI, warna=g.TEKS_JUDUL, tebal=True, rata="kanan")
    return cur - y


def _isi_kesalahan(kesalahan: list):
    total = sum(baris["jumlah"] for baris in kesalahan)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        if total == 0:
            return k.paragraf(x, y, lebar, kesalahan_web.COPY_SEMUA_BENAR, g.UKURAN_ISI, warna=g.TEKS_ISI)
        cur = y + k.paragraf(x, y, lebar, kesalahan_web.COPY_SUB % total, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        cur += JARAK_SALAH
        cur += _tumpuk_salah(k, x, cur, lebar, kesalahan, total) + JARAK_SALAH
        for baris in kesalahan:
            cur += _baris_salah(k, x, cur, lebar, baris) + JARAK_SALAH
        return cur - y - JARAK_SALAH
    return blok


def _blok_kesalahan(isi: dict):
    return kt.blok_kartu(kesalahan_web.COPY_JUDUL, _isi_kesalahan(isi["kesalahan"]))


# --- Cara mengerjakan -------------------------------------------------------------------------------------------------

def _tinggi_ubin(ubin: list, lebar_kotak: float) -> float:
    dalam = lebar_kotak - 2 * PAD_UBIN
    return max(2 * PAD_UBIN + kt.tinggi_teks(angka, dalam, UKURAN_UBIN_ANGKA, tebal=True) + 2
               + kt.tinggi_teks(keterangan, dalam, g.UKURAN_KECIL) for angka, keterangan in ubin)


def _ubin_blok(ubin: list):
    """Kotak angka cara mengerjakan: angka tebal, lalu keterangan kecil; semua kotak setinggi yang terbesar."""
    def blok(k, x, y, lebar, tinggi_min=0.0):
        lebar_kotak = (lebar - JARAK_UBIN * (len(ubin) - 1)) / len(ubin)
        tinggi = max(tinggi_min, _tinggi_ubin(ubin, lebar_kotak))
        for indeks, (angka, keterangan) in enumerate(ubin):
            kx = x + indeks * (lebar_kotak + JARAK_UBIN)
            dalam = lebar_kotak - 2 * PAD_UBIN
            k.kotak(kx, y, lebar_kotak, tinggi, isi=g.UBIN_LATAR, jari=g.JARI_KARTU)
            h_angka = k.paragraf(kx + PAD_UBIN, y + PAD_UBIN, dalam, angka, UKURAN_UBIN_ANGKA,
                                 warna=g.TEKS_JUDUL, tebal=True)
            k.paragraf(kx + PAD_UBIN, y + PAD_UBIN + h_angka + 2, dalam, keterangan, g.UKURAN_KECIL,
                       warna=g.TEKS_ISI)
        return tinggi
    return blok


def _isi_cara(isi: dict):
    ubin = web._ubin(isi)
    rata = web._rata_detik(isi)
    soal = isi["soal"]
    terlama = grafik_web.soal_terlama(soal)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        total = _ubin_blok(ubin)(k, x, y, lebar)
        total += JARAK_CARA
        total += grafik.grafik_waktu(k, x, y + total, lebar, soal, rata)
        if terlama is not None:
            total += JARAK_CARA
            total += k.paragraf(x, y + total, lebar,
                                web.COPY_TERLAMA % (terlama["nomor"], terlama["detik"]), g.UKURAN_ISI,
                                warna=g.TEKS_JUDUL)
        return total
    return blok


# --- Dua kolom: saran di rumah | rekomendasi, catatan, kaki ----------------------------------------------------------

def _isi_rumah(saran: list):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        total = 0.0
        for teks in saran:
            k.kotak(x, y + total + 4, DIAMETER_TITIK, DIAMETER_TITIK, isi=g.AKSEN_SOROT, jari=DIAMETER_TITIK / 2)
            total += k.paragraf(x + DIAMETER_TITIK + 6, y + total, lebar - DIAMETER_TITIK - 6, teks, g.UKURAN_ISI,
                                warna=g.TEKS_ISI) + JARAK_SARAN
        return max(total - JARAK_SARAN, 0.0)
    return blok


def _blok_rumah(isi: dict):
    # Laporan lama tidak menyimpan jumlah soal dilewati; tanpa data itu, saran dilewati tidak ditampilkan.
    saran = pilih_saran(isi["perlu_dilatih"], isi.get("dilewati", 0), kelas_saran(isi))
    if not saran:
        return blok_kosong
    return kt.blok_kartu(web.COPY_RUMAH, _isi_rumah(saran))


def _blok_rekom(kategori: str):
    kalimat = TEKS_REKOMENDASI.get(kategori)
    if kalimat is None:
        return blok_kosong
    return kt.blok_kartu(web.COPY_REKOM, _paragraf_blok(kalimat, g.UKURAN_ISI))


def _blok_catatan(paragraf: list):
    if not paragraf:
        return blok_kosong
    baris = [b for p in paragraf for b in p.split("\n") if b.strip()]
    isi_catatan = _tumpuk_blok([_paragraf_blok(b, g.UKURAN_ISI) for b in baris], JARAK_CATATAN)
    return kt.blok_kartu(v1.COPY_CATATAN_JUDUL, isi_catatan)


def _blok_kanan(isi: dict, catatan: list):
    """Kolom kanan seperti web; catatan [] bila catatan Guru dipindah ke baris sendiri."""
    kolom = [_blok_rekom(isi["kategori"]), _blok_catatan(catatan),
             _paragraf_blok(web.COPY_CATATAN % (isi["jumlah_soal"], tanggal(isi["tanggal_cek"])), g.UKURAN_KECIL)]
    return _tumpuk_blok(kolom, JARAK_BLOK)


# --- Penutup ----------------------------------------------------------------------------------------------------------

def _runs_penutup() -> list:
    """Kalimat penutup tebal putih di atas teal; sorotan kuning memakai teks gelap seperti web."""
    return [(web.COPY_PENUTUP + " ", True, T.TEKS_PUTIH, None),
            (web.COPY_PENUTUP_SOROT, True, g.TEKS_JUDUL, g.PENUTUP_SOROT_LATAR),
            (".", True, T.TEKS_PUTIH, None)]


def _blok_teks_penutup(k, x, y, lebar, tinggi_min=0.0):
    """Kalimat penutup lalu nama tim di dalam kotak; mengembalikan tinggi isi."""
    tinggi_kutipan = k.paragraf_campur(x, y, lebar, _runs_penutup(), UKURAN_PENUTUP)
    y_kaki = y + tinggi_kutipan + JARAK_KAKI_PENUTUP
    tinggi_kaki = k.paragraf(x, y_kaki, lebar, f"Tim {T.NAMA_PRODUK}", g.UKURAN_KECIL, warna=T.TEKS_PUTIH)
    return max(tinggi_min, tinggi_kutipan + JARAK_KAKI_PENUTUP + tinggi_kaki)


def _blok_penutup():
    """Kotak penutup teal seperti web: kalimat putih, sorotan kuning, dan nama tim di dalam kotak."""
    def blok(k, x, y, lebar, tinggi_min=0.0):
        dalam = lebar - 2 * PAD_PENUTUP
        tinggi = max(tinggi_min, 2 * PAD_PENUTUP + ukur(_blok_teks_penutup, dalam))
        k.kotak(x, y, lebar, tinggi, isi=T.AKSEN_TEAL_TUA, jari=g.JARI_KARTU)
        _blok_teks_penutup(k, x + PAD_PENUTUP, y + PAD_PENUTUP, dalam)
        return tinggi
    return blok


def _baris_dua(kiri, kanan):
    return lambda k, x, y, lebar, tinggi_min=0.0: baris_kolom(k, x, y, lebar, [(KOLOM_DUA[0], kiri), (KOLOM_DUA[1], kanan)])


def _baris_susun(isi: dict, catatan: list, catatan_terpisah: bool) -> list:
    baris = []
    if berpikir_tampil(isi):
        baris.append(_baris_dua(_blok_aspek(isi), _blok_kesalahan(isi)))
    if punya_proses(isi):
        baris.append(kt.blok_kartu(web.COPY_CARA, _isi_cara(isi)))
    baris.append(_baris_dua(_blok_rumah(isi), _blok_kanan(isi, [] if catatan_terpisah else catatan)))
    if catatan_terpisah:
        baris.append(_blok_catatan(catatan))
    baris.append(_blok_penutup())
    return baris


def baris_halaman2(isi: dict, catatan: list, batas: float) -> list:
    """Baris halaman 2. Catatan Guru tetap di kolom kanan seperti web bila semuanya muat satu halaman; bila tidak,
    catatan pindah ke baris selebar halaman (dan bisa mengalir ke halaman berikut), tidak pernah dipotong."""
    biasa = _baris_susun(isi, catatan, False)
    if not catatan or tumpuk(Kanvas(simpan=False), 0.0, 0.0, g.LEBAR_ISI, biasa) <= batas:
        return biasa
    return _baris_susun(isi, catatan, True)


def tulis_halaman2(k: Kanvas, isi: dict, catatan: list) -> float:
    """Gambar semua baris halaman 2 (susunan web) tanpa paginasi; mengembalikan tinggi isi tanpa margin."""
    return tumpuk(k, g.MARGIN, g.MARGIN, g.LEBAR_ISI, _baris_susun(isi, catatan, False))
