"""Halaman HTML Latihan Lomba untuk anak (murni render, tanpa akses DB).

Menerima data aman dari ``contest_store`` (``SoalAnak``, ``HasilRingkas``): kunci jawaban,
pembahasan, dan label pengecoh tidak pernah sampai ke sini. Semua teks dari DB di-escape; hanya
``svg`` dan ``gambar_pilihan`` (sudah divalidasi di generator soal) disisipkan sebagai markup.
JS hanya penghitung mundur (``contest_browser.SKRIP_TIMER``) sebagai ``<script>`` polos berhash CSP;
tanpa JS, semua halaman tetap berfungsi dan timer ditegakkan server.
"""
from __future__ import annotations

import html
import urllib.parse
from typing import AbstractSet

import brand
import contest_core as C
import contest_store as K
import lomba_gelap
import murid_shell as MS
from contest_browser import SKRIP_KUMPUL, SKRIP_TIMER
from contest_style import GAYA_LOMBA

DASAR = "/murid/lomba"
ALAMAT_AWAL = DASAR
ALAMAT_MULAI = DASAR + "/mulai"
ALAMAT_FOKUS = DASAR + "/fokus"    # layar pengantar Latihan Fokus (F1)
JUDUL_LOMBA = "Latihan Lomba"
JUDUL_FOKUS = "Latihan Fokus"
BATAS_MERAH_DETIK = 180
JUMLAH_SOAL = K.NOMOR_TERAKHIR    # banyak soal Latihan; sesi lebih panjang (Simulasi) memindahkan grid nomor ke bawah kartu
MAKS_ISI_GALAT = 12               # maxlength input isian = panjang ketikan galat yang dipertahankan; beri ruang untuk spasi ("1 2 3 4"), server tetap memvalidasi
PESAN_GALAT_ANGKA = "Tulis angkanya saja, tanpa huruf atau tanda baca. Contoh: 120"
_DETIK_PER_MENIT = 60


def alamat_sesi(sesi_id: int, nomor: int = 1, galat: bool = False, isi: str = "") -> str:
    """Alamat satu soal; `isi` (ketikan galat, dipotong MAKS_ISI_GALAT) ikut agar anak tak mengetik ulang."""
    alamat = f"{DASAR}/sesi/{int(sesi_id)}?no={int(nomor)}"
    if not galat:
        return alamat
    tambahan = "&isi=" + urllib.parse.quote(isi[:MAKS_ISI_GALAT], safe="") if isi else ""
    return alamat + "&galat=angka" + tambahan


def alamat_jawab(sesi_id: int) -> str:
    return f"{DASAR}/sesi/{int(sesi_id)}/jawab"


def alamat_hasil(sesi_id: int) -> str:
    return f"{DASAR}/hasil/{int(sesi_id)}"


def mmss(detik: int) -> str:
    detik = max(0, int(detik))
    return f"{detik // _DETIK_PER_MENIT:02d}:{detik % _DETIK_PER_MENIT:02d}"


def dokumen(judul: str, isi: str, skrip: str = "", gaya_tambahan: str = "") -> bytes:
    """Dokumen lengkap; CSS hanya dimuat di sini, skrip (bila ada) polos tanpa atribut."""
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala()}
{MS.kepala_murid(GAYA_LOMBA + gaya_tambahan + lomba_gelap.GAYA_LOMBA_GELAP, cetak=False)}</head>
<body class="lomba"><div class="bingkai murid-wadah-st">
{isi}
</div>{skrip}</body></html>""".encode()


def _skrip_timer() -> str:
    return f"<script>{SKRIP_TIMER}</script>"


def _skrip_kumpul() -> str:
    return f"<script>{SKRIP_KUMPUL}</script>"


def _timer(sesi_id: int, sisa: int) -> str:
    merah = " merah" if sisa <= BATAS_MERAH_DETIK else ""
    return (f'<div class="timer{merah}" id="timer" data-sisa="{int(sisa)}" '
            f'data-hasil="{alamat_hasil(sesi_id)}">{mmss(sisa)}</div>')


def _bilah(sesi_id: int, sisa: int, judul: str) -> str:
    """Topbar anak bersama, lalu bilah sesi navy (mockup Lomba layar 2): nama mode di kiri, timer amber di kanan."""
    return (MS.topbar_murid() + f'<div class="bilah-sesi"><span class="bilah-judul">{html.escape(judul)}</span>'
            f'{_timer(sesi_id, sisa)}</div>')


def _tombol_nomor(nomor: int, aktif: bool, terjawab: bool, ragu: bool = False) -> str:
    kelas = "nomor " + ("sudah" if terjawab else "belum") + (" ragu" if ragu else "") + (" aktif" if aktif else "")
    status = ("sudah dijawab" if terjawab else "belum dijawab") + (", ditandai ragu" if ragu else "")
    saat_ini = ' aria-current="step"' if aktif else ""
    return (f'<li><button type="submit" name="pindah" value="{nomor}" class="{kelas}"{saat_ini}>'
            f'{nomor}<span class="sr-saja"> {status}</span></button></li>')


def _strip_nomor(nomor_aktif: int, terjawab: AbstractSet[int], jumlah: int, ragu: AbstractSet[int] = frozenset()) -> str:
    butir = "".join(_tombol_nomor(n, n == nomor_aktif, n in terjawab, n in ragu) for n in range(1, jumlah + 1))
    return f'<nav aria-label="Nomor soal"><ol class="strip">{butir}</ol></nav>'


def _daftar_nomor(nomor_aktif: int, terjawab: AbstractSet[int], jumlah: int, ragu: AbstractSet[int] = frozenset()) -> str:
    """Grid nomor sesi panjang: dilipat di bawah kartu supaya teks soal terlihat di layar pertama HP.

    Tetap anak form yang sama: tombol nomor = submit `pindah` yang ikut menyimpan isian.
    """
    ringkas = f"Semua nomor · {len(terjawab)} dari {int(jumlah)} terjawab"
    return (f'<details class="daftar-nomor"><summary>{ringkas}</summary>'
            f'{_strip_nomor(nomor_aktif, terjawab, jumlah, ragu)}</details>')


def _tombol_pilihan(huruf: str, teks: str, gambar: str, dipilih: bool) -> str:
    kelas = "pilih dipilih" if dipilih else "pilih"
    isi = gambar if gambar else html.escape(teks)
    tersimpan = '<span class="tersimpan"><span aria-hidden="true">\u2713</span> tersimpan</span>' if dipilih else ""
    return (f'<button type="submit" name="jawaban" value="{huruf}" class="{kelas}" '
            f'aria-pressed="{"true" if dipilih else "false"}">'
            f'<span class="huruf">{huruf}</span><span class="isi-pilihan">{isi}</span>{tersimpan}</button>')


def _blok_pilihan(soal: K.SoalAnak) -> str:
    gambar = soal.gambar_pilihan or ("",) * len(soal.pilihan)
    tombol = "".join(_tombol_pilihan(huruf, teks, gambar[i], soal.jawaban == huruf)
                     for i, (huruf, teks) in enumerate(zip(C.huruf_pilihan(len(soal.pilihan)), soal.pilihan)))
    kelas = "pilihan bergambar" if any(gambar) else "pilihan"
    return f'<div class="{kelas}" role="group" aria-label="Pilihan jawaban">{tombol}</div>'


def _blok_isian(soal: K.SoalAnak, galat: bool, isi_galat: str) -> str:
    """Kolom angka tanpa tombol Simpan terlihat: Enter memakai tombol bawaan tersembunyi, pindah soal ikut menyimpan."""
    nilai = html.escape(isi_galat if galat and isi_galat else (soal.jawaban or ""), quote=True)
    pesan = f'<p class="galat" role="alert">{PESAN_GALAT_ANGKA}</p>' if galat else ""
    tersimpan = "1" if soal.jawaban else "0"
    return (f'<div class="isian"><label for="isi-jawaban">Tulis jawabanmu (angka saja)</label>'
            f'<input type="text" id="isi-jawaban" inputmode="numeric" pattern="[0-9]*" maxlength="{MAKS_ISI_GALAT}" '
            f'autocomplete="off" name="jawaban" value="{nilai}" data-tersimpan="{tersimpan}">{pesan}'
            '<p class="bantuan">Tekan Enter atau pindah soal, jawabanmu ikut tersimpan.</p></div>')


def _tombol_geser(nomor: int, jumlah: int) -> str:
    """Maju = tombol utama; mundur = sekunder. Pindah selalu menyimpan isian (teks bantuan isian menyebutnya)."""
    sebelumnya = (f'<button type="submit" name="pindah" value="{nomor - 1}" class="tombol sekunder geser">'
                  f'\u2039\u00a0Sebelumnya</button>') if nomor > K.NOMOR_PERTAMA else ""
    berikutnya = (f'<button type="submit" name="pindah" value="{nomor + 1}" class="tombol teal geser">'
                  f'Berikutnya\u00a0\u203a</button>') if nomor < jumlah else ""
    return f'<div class="aksi">{sebelumnya}{berikutnya}</div>'


def _tombol_ragu(ragu: bool) -> str:
    """"Aku masih ragu" sebagai sakelar. Nilai yang dikirim = keadaan yang DIMINTA (kebalikan dari keadaan sekarang),
    jadi klik ganda tidak membalik tanda."""
    nilai = "0" if ragu else "1"
    kelas = "tombol-ragu" + (" dipilih" if ragu else "")
    return (f'<button type="submit" name="ragu" value="{nilai}" class="{kelas}" '
            f'aria-pressed="{"true" if ragu else "false"}"><span class="kotak-centang" aria-hidden="true"></span>'
            'Aku masih ragu</button>')


def _tombol_selesai(kosong: int) -> str:
    """Kumpul dari layar soal. `data-kosong` dibaca skrip konfirmasi (`confirm()`); server tetap menerima kumpul tanpa itu."""
    return (f'<button type="submit" name="aksi" value="selesai" class="tombol tombol-kumpul" '
            f'data-kosong="{max(0, int(kosong))}">Kumpulkan</button>')


def halaman_soal(sesi_id: int, soal: K.SoalAnak, terjawab: AbstractSet[int], sisa: int,
                 galat: bool = False, isi_galat: str = "", jumlah: int = JUMLAH_SOAL,
                 ragu: AbstractSet[int] = frozenset(), judul: str = JUDUL_LOMBA) -> bytes:
    """Satu soal per layar (`jumlah` = banyak soal sesi: 10 Latihan, 35 Simulasi; `ragu` = nomor bertanda ragu).

    Urutan DOM: tombol Simpan bawaan (tersembunyi-visual) paling awal di form. Latihan: strip nomor di atas
    kartu; sesi lebih dari `JUMLAH_SOAL` soal: grid nomor dilipat di bawah kartu dan tombol geser.
    """
    isian = soal.jenis != C.JENIS_PG
    jawaban = _blok_isian(soal, galat, isi_galat) if isian else _blok_pilihan(soal)
    gambar = f'<div class="gambar">{soal.svg}</div>' if soal.svg else ""
    topik = html.escape(C.LABEL_TOPIK.get(soal.topik, ""))
    panjang = int(jumlah) > JUMLAH_SOAL
    strip_atas = "" if panjang else _strip_nomor(soal.nomor, terjawab, jumlah, ragu)
    daftar_bawah = _daftar_nomor(soal.nomor, terjawab, jumlah, ragu) if panjang else ""
    posisi = f"Soal {soal.nomor} dari {int(jumlah)}" + (f" · {topik}" if topik else "")
    isi = f"""{_bilah(sesi_id, sisa, judul)}
<main class="isi"><h1 class="sr-saja">{judul}</h1>
<form method="post" action="{alamat_jawab(sesi_id)}" novalidate>
<button type="submit" name="aksi" value="simpan" class="sr-saja">Simpan</button>
<input type="hidden" name="no" value="{soal.nomor}">
{strip_atas}
<section class="kartu kartu-soal"><p class="topik">{posisi}</p>
<p class="teks-soal">{html.escape(soal.teks)}</p>{gambar}{jawaban}{_tombol_ragu(soal.nomor in ragu)}</section>
{_tombol_geser(soal.nomor, jumlah)}
{daftar_bawah}
{_tombol_selesai(max(0, int(jumlah) - len(terjawab)))}
</form>
</main>"""
    return dokumen(f"Soal {soal.nomor}", isi, _skrip_timer() + _skrip_kumpul())


def halaman_gagal_siapkan() -> bytes:
    """Ramah anak saat soal gagal dirakit; tanpa detail teknis."""
    isi = f"""{MS.topbar_murid()}
<main class="isi"><section class="kartu">
<h1 class="judul">Soal belum bisa disiapkan</h1><p>Coba lagi nanti, ya.</p>
<a class="tombol besar" href="{ALAMAT_AWAL}">Kembali</a>
</section></main>"""
    return dokumen("Soal belum siap", isi)
