"""Halaman awal Latihan Lomba untuk anak (``/murid/lomba``): dua tombol mode, Lanjutkan, hitung mundur, target, riwayat.

Dua tombol mulai: "Latihan" / "10 soal · 15 menit" dan "Simulasi Lomba" / "35 soal · 60 menit · seperti lomba asli";
angka menit dari paket
yang sudah ditimpa durasi Guru untuk anak itu (`contest_anak.paket_untuk_anak`). Riwayat diberi label mode.

Murni render dari `contest_anak.RingkasAnak` (tanpa DB, tanpa kunci jawaban). Tanpa skrip: sisa waktu sesi
berjalan hanya angka statis dari server. Hasil resmi (7f) dikirim pemanggil sebagai daftar; bagian itu hanya
menampilkan nama pendek event dan hasil, tanpa catatan Guru.
"""
from __future__ import annotations

import html
from typing import TYPE_CHECKING, Sequence

import contest_komponen as KP
import contest_paket as PK
import lomba_hasil_resmi as hasil_resmi
import contest_pages as P
import contest_belajar_pages as BP
from contest_format import label_tanggal_relatif, tanggal_panjang_penuh
from contest_style import GAYA_AWAL

if TYPE_CHECKING:
    from contest_anak import RingkasAnak

BATAS_LATIHAN_TERAKHIR = 5
BATAS_TITIK_TARGET = 10       # target lebih besar tetap tampil angka "N dari M"
BATAS_PETA_BERJALAN = 10      # peta nomor sesi berjalan hanya untuk Latihan (Simulasi 35 terlalu panjang)
CATATAN_WAKTU = "Waktu terus berjalan walaupun kamu keluar dari halaman ini. Jawabanmu tetap tersimpan."
KETERANGAN_SIMULASI = " · seperti lomba asli"


CATATAN_SIMULASI = "Simulasi Lomba mirip lomba sungguhan: {pg} pilihan ganda + {isian} isian."


def _catatan_simulasi(pg: int, isian: int) -> str:
    """Bagian yang nol tidak disebut (OSN-K: hanya pilihan ganda; OSN-P: hanya isian)."""
    if not isian:
        return f"Simulasi Lomba mirip lomba sungguhan: {pg} pilihan ganda."
    if not pg:
        return f"Simulasi Lomba mirip lomba sungguhan: {isian} isian singkat."
    return CATATAN_SIMULASI.format(pg=pg, isian=isian)


def isi_tombol_mode(format_mode, tambahan: str = "") -> str:
    """Dua baris yang disengaja: nama mode, lalu "35 soal · 60 menit" (tidak patah acak di HP)."""
    detail = f"{format_mode.jumlah_soal} soal \u00b7 {format_mode.durasi_menit} menit{tambahan}"
    return (f'<span class="mode-nama">{html.escape(format_mode.label)}</span>'
            f'<span class="mode-detail">{html.escape(detail)}</span>')


def _isi_baris_mode(ikon: str, kelas_ikon: str, isi: str) -> str:
    """Isi baris pilihan mode (mockup Lomba layar 1): ubin ikon, nama + detail, panah."""
    return (f'<span class="pm-ik {kelas_ikon}" aria-hidden="true">{ikon}</span>'
            f'<span class="pm-teks">{isi}</span><span class="pm-panah" aria-hidden="true">›</span>')


def _tombol_mode(paket, mode: str) -> str:
    format_mode = paket.format_mode(mode)
    tambahan = KETERANGAN_SIMULASI if mode == PK.MODE_SIMULASI else ""
    ikon, kelas_ikon = (KP.IKON_PIALA, "sim") if mode == PK.MODE_SIMULASI else (KP.IKON_JAM, "lat")
    isi = _isi_baris_mode(ikon, kelas_ikon, isi_tombol_mode(format_mode, tambahan))
    return (f'<form method="post" action="{P.ALAMAT_MULAI}"><input type="hidden" name="mode" value="{mode}">'
            f'<button type="submit" class="pilihan-mode">{isi}</button></form>')


def _tombol_fokus(paket) -> str:
    """Baris ketiga "Latihan Fokus" (GET ke pengantar F1, bukan POST): hanya dipanggil bila fitur tersedia untuk anak."""
    latihan = paket.format_mode(PK.MODE_LATIHAN)
    detail = f"{latihan.jumlah_soal} soal · {latihan.durasi_menit} menit · soal yang perlu diulang"
    isi = (f'<span class="mode-nama">{html.escape(PK.LABEL_FOKUS)}</span>'
           f'<span class="mode-detail">{html.escape(detail)}</span>')
    return f'<a class="pilihan-mode" href="{P.ALAMAT_FOKUS}">{_isi_baris_mode(KP.IKON_BINTANG, "fok", isi)}</a>'


def _pilih_mode(paket, fokus_tersedia: bool = False, belajar_tersedia: bool = False) -> str:
    simulasi = paket.format_mode(PK.MODE_SIMULASI)
    catatan = _catatan_simulasi(simulasi.jumlah_pg, simulasi.isian_tampil)
    fokus = _tombol_fokus(paket) if fokus_tersedia else ""
    return ('<div class="pilih-mode">' + _tombol_mode(paket, PK.MODE_LATIHAN)
            + _tombol_mode(paket, PK.MODE_SIMULASI) + fokus + "</div>"
            + f'<p class="catatan-kecil">{html.escape(catatan)}</p>' + (BP.tombol_awal() if belajar_tersedia else ""))


def _aksi(ringkas: "RingkasAnak", fokus_tersedia: bool = False, belajar_tersedia: bool = False) -> str:
    if ringkas.berjalan is None:
        return _pilih_mode(ringkas.paket, fokus_tersedia, belajar_tersedia)
    sesi = ringkas.berjalan
    siapa = PK.LABEL_BERJALAN.get(sesi.mode, PK.LABEL_BERJALAN[PK.MODE_LATIHAN])
    status = (f'<div class="kotak-berjalan" role="status"><span class="pm-ik sim" aria-hidden="true">{KP.IKON_JAM}</span>'
              f'<p class="berjalan-judul">{siapa} masih berjalan</p><p>Sisa waktu</p>'
              f'<p class="berjalan-sisa">{P.mmss(ringkas.sisa_detik)}</p>'
              f'<p>{len(ringkas.terisi)} dari {int(sesi.jumlah_soal)} soal terisi</p></div>')
    return (status + _peta_berjalan(ringkas)
            + f'<a class="tombol besar tombol-amber" href="{P.alamat_sesi(sesi.id, ringkas.nomor_lanjut)}">Lanjutkan</a>'
            + f'<p class="catatan-kecil catatan-tengah">{CATATAN_WAKTU}</p>')


def _peta_berjalan(ringkas: "RingkasAnak") -> str:
    """Peta nomor statis sesi berjalan (terisi teal, nomor lanjut bergaris); hanya untuk sesi pendek."""
    jumlah = int(ringkas.berjalan.jumlah_soal)
    if jumlah > BATAS_PETA_BERJALAN:
        return ""
    def kelas(n: int) -> str:
        if n == ringkas.nomor_lanjut:
            return ' class="kini"'
        return ' class="isi"' if n in ringkas.terisi else ""
    butir = "".join(f"<li{kelas(n)}>{n}</li>" for n in range(1, jumlah + 1))
    return f'<ol class="peta-berjalan" aria-label="Soal yang sudah terisi">{butir}</ol>'


def _hero(ringkas: "RingkasAnak") -> str:
    """Kartu navy berpiala (mockup layar 1): judul halaman, hitung mundur, dan tanggal lomba."""
    return (f'<section class="lomba-hero"><span class="hero-ikon" aria-hidden="true">{KP.IKON_PIALA}</span>'
            f'<h1 class="judul">{PK.JUDUL_ANAK}</h1>{KP.blok_hitung_mundur(ringkas.hitung_mundur)}'
            f'{_tanggal_lomba(ringkas.paket)}</section>')


def _baris_target(ringkas: "RingkasAnak") -> str:
    """"Target hari ini" + titik per sesi + "1 dari 2"; hijau dan chip bila tercapai; kosong bila target 0."""
    target, selesai = int(ringkas.paket.target_harian), int(ringkas.selesai_hari_ini)
    if target <= 0:
        return ""
    capai = selesai >= target
    lebih = selesai - target
    angka = f"Tercapai (+{lebih})" if lebih > 0 else f"{selesai} dari {target}"
    label = (f"Target hari ini tercapai, {selesai} latihan (lebih {lebih})" if lebih > 0
             else f"Target hari ini {selesai} dari {target}")
    titik = "".join('<i class="on"></i>' if n < selesai else "<i></i>" for n in range(min(target, BATAS_TITIK_TARGET)))
    baris = (f'<div class="target-baris{" capai" if capai else ""}" role="group" '
             f'aria-label="{label}"><span>Target hari ini</span>'
             f'<span class="titik-target" aria-hidden="true">{titik}</span><b>{angka}</b></div>')
    chip = (f'<p class="target-capai"><span>{KP.IKON_BINTANG_KECIL}Target hari ini tercapai!</span></p>'
            if capai else "")
    return baris + chip


def _baris_terbaik(label: str, nilai, jumlah: int, chip: str = "") -> str:
    return (f'<p class="nilai-terbaik-baris"><span>{label}</span><strong>{int(nilai)}/{int(jumlah)}</strong>'
            f'{chip}</p>')


def _nilai_terbaik(ringkas: "RingkasAnak") -> str:
    """Nilai terbaik per mode (Latihan dari 10, Simulasi dari 35); kosong bila belum ada sesi sah."""
    paket = ringkas.paket
    baris = []
    if ringkas.nilai_terbaik is not None:
        baris.append(_baris_terbaik("Nilai terbaikmu" if ringkas.terbaik_simulasi is None else "Latihan terbaik",
                                    ringkas.nilai_terbaik, paket.jumlah_soal, _chip_mode(PK.MODE_LATIHAN)))
    if ringkas.terbaik_simulasi is not None:
        baris.append(_baris_terbaik("Simulasi terbaik", ringkas.terbaik_simulasi, paket.jumlah_soal_simulasi,
                                    _chip_mode(PK.MODE_SIMULASI)))
    if not baris:
        return ""
    return f'<section class="kartu nilai-terbaik" aria-label="Nilai terbaikmu">{"".join(baris)}</section>'


def _latihan_terakhir(ringkas: "RingkasAnak") -> str:
    """Sesi selesai terbaru (maks BATAS_LATIHAN_TERAKHIR, terbaru dulu) dengan tanggal relatif; kosong -> tak tampil."""
    if not ringkas.riwayat:
        return ""
    butir = "".join(
        f'<li><a class="tautan-latihan" href="{P.alamat_hasil(sesi.sesi_id)}">'
        f'<span>{html.escape(label_tanggal_relatif(sesi.mulai_epoch, ringkas.sekarang))}'
        f' <span class="label-mode">{_label_riwayat(sesi)}</span></span>'
        f'<strong>{int(sesi.nilai)}/{int(sesi.jumlah_soal)}</strong></a></li>'
        for sesi in ringkas.riwayat[:BATAS_LATIHAN_TERAKHIR])
    return (f'<section class="latihan-terakhir" aria-labelledby="judul-terakhir"><h2 id="judul-terakhir">'
            f'Latihan terakhir</h2><ul>{butir}</ul></section>')


def _chip_mode(mode: str) -> str:
    kelas = "simulasi" if mode == PK.MODE_SIMULASI else "latihan"
    return f'<span class="label-mode {kelas}">{PK.LABEL_MODE_PENDEK.get(mode, "")}</span>'


def _label_riwayat(sesi) -> str:
    """Label mode di riwayat anak: "Fokus" untuk Latihan Fokus, selain itu label mode biasa."""
    return PK.LABEL_FOKUS_PENDEK if sesi.fokus else PK.LABEL_MODE_PENDEK.get(sesi.mode, "")


def _tanggal_lomba(paket) -> str:
    """Tanggal panjang event tanpa tahun ("Sabtu, 12 Desember"); kosong bila event tanpa tanggal."""
    teks = "" if paket.tanggal_lomba is None else tanggal_panjang_penuh(paket.tanggal_lomba)
    return f'<p class="catatan-kecil">{html.escape(teks)}</p>' if teks else ""


def _hasil_resmi(hasil: Sequence[hasil_resmi.HasilResmi]) -> str:
    """Hasil resmi anak ini, mis. "Grand Final Corexis · Perak"; kosong bila belum ada. Tanpa catatan Guru."""
    if not hasil:
        return ""
    butir = "".join(
        f'<li><span>{html.escape(h.nama_pendek)} · {html.escape(hasil_resmi.LABEL_HASIL.get(h.hasil, ""))}</span>'
        '</li>' for h in hasil)
    return (f'<section class="kartu hasil-resmi" aria-labelledby="judul-hasil-resmi"><h2 id="judul-hasil-resmi">'
            f'Hasil resmi</h2><ul>{butir}</ul></section>')


def halaman_awal(ringkas: "RingkasAnak", hasil: Sequence[hasil_resmi.HasilResmi] = (),
                 fokus_tersedia: bool = False, belajar_tersedia: bool = False) -> bytes:
    """Penjelasan singkat + Mulai, atau Lanjutkan (ke soal kosong pertama) bila ada sesi berjalan."""
    isi = f"""{KP.bilah_beranda()}
<main class="isi awal-lomba">{_hero(ringkas)}{_baris_target(ringkas)}
<section class="aksi-awal" aria-label="Pilih latihan">{_aksi(ringkas, fokus_tersedia, belajar_tersedia)}</section>
{_nilai_terbaik(ringkas)}{_latihan_terakhir(ringkas)}{_hasil_resmi(hasil)}</main>"""
    return P.dokumen("Latihan Lomba", isi, gaya_tambahan=GAYA_AWAL)
