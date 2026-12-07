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
from contest_format import label_tanggal_relatif, tanggal_panjang_penuh
from contest_style import GAYA_AWAL

if TYPE_CHECKING:
    from contest_anak import RingkasAnak

BATAS_LATIHAN_TERAKHIR = 5
CATATAN_WAKTU = "Waktu terus berjalan walaupun kamu keluar dari halaman ini. Jawabanmu tetap tersimpan."
KETERANGAN_SIMULASI = " · seperti lomba asli"


CATATAN_SIMULASI = "Simulasi Lomba mirip lomba sungguhan: {pg} pilihan ganda + {isian} isian."


def isi_tombol_mode(format_mode, tambahan: str = "") -> str:
    """Dua baris yang disengaja: nama mode, lalu "35 soal · 60 menit" (tidak patah acak di HP)."""
    detail = f"{format_mode.jumlah_soal} soal \u00b7 {format_mode.durasi_menit} menit{tambahan}"
    return (f'<span class="mode-nama">{html.escape(format_mode.label)}</span>'
            f'<span class="mode-detail">{html.escape(detail)}</span>')


def _tombol_mode(paket, mode: str, kelas: str) -> str:
    format_mode = paket.format_mode(mode)
    tambahan = KETERANGAN_SIMULASI if mode == PK.MODE_SIMULASI else ""
    return (f'<form method="post" action="{P.ALAMAT_MULAI}"><input type="hidden" name="mode" value="{mode}">'
            f'<button type="submit" class="{kelas}">{isi_tombol_mode(format_mode, tambahan)}</button></form>')


def _tombol_fokus(paket) -> str:
    """Tombol ketiga "Latihan Fokus" (GET ke pengantar F1, bukan POST): hanya dipanggil bila fitur tersedia untuk anak."""
    latihan = paket.format_mode(PK.MODE_LATIHAN)
    detail = f"{latihan.jumlah_soal} soal · {latihan.durasi_menit} menit · soal yang perlu diulang"
    return (f'<a class="tombol besar sekunder" href="{P.ALAMAT_FOKUS}">'
            f'<span class="mode-nama">{html.escape(PK.LABEL_FOKUS)}</span>'
            f'<span class="mode-detail">{html.escape(detail)}</span></a>')


def _pilih_mode(paket, fokus_tersedia: bool = False) -> str:
    simulasi = paket.format_mode(PK.MODE_SIMULASI)
    catatan = CATATAN_SIMULASI.format(pg=simulasi.jumlah_pg, isian=simulasi.jumlah_isian)
    fokus = _tombol_fokus(paket) if fokus_tersedia else ""
    return ('<div class="pilih-mode">' + _tombol_mode(paket, PK.MODE_LATIHAN, "tombol besar")
            + _tombol_mode(paket, PK.MODE_SIMULASI, "tombol besar sekunder") + fokus + "</div>"
            + f'<p class="catatan-kecil">{html.escape(catatan)}</p>')


def _aksi(ringkas: "RingkasAnak", fokus_tersedia: bool = False) -> str:
    if ringkas.berjalan is None:
        return _pilih_mode(ringkas.paket, fokus_tersedia)
    sesi = ringkas.berjalan
    siapa = PK.LABEL_BERJALAN.get(sesi.mode, PK.LABEL_BERJALAN[PK.MODE_LATIHAN])
    status = (f'<p class="catatan">{siapa} masih berjalan. Sisa waktu: <strong>{P.mmss(ringkas.sisa_detik)}</strong>'
              f' &middot; {len(ringkas.terisi)} dari {int(sesi.jumlah_soal)} soal terisi</p>')
    return status + f'<a class="tombol besar" href="{P.alamat_sesi(sesi.id, ringkas.nomor_lanjut)}">Lanjutkan</a>'


def _kartu_kemajuan(ringkas: "RingkasAnak") -> str:
    isi = KP.blok_hitung_mundur(ringkas.hitung_mundur) + KP.blok_target(
        ringkas.selesai_hari_ini, ringkas.paket.target_harian)
    return f'<section class="kartu" aria-label="Kemajuanmu">{isi}</section>' if isi else ""


def _baris_terbaik(label: str, nilai, jumlah: int) -> str:
    return f'<p class="nilai-terbaik-baris"><span>{label}</span><strong>{int(nilai)}/{int(jumlah)}</strong></p>'


def _nilai_terbaik(ringkas: "RingkasAnak") -> str:
    """Nilai terbaik per mode (Latihan dari 10, Simulasi dari 35); kosong bila belum ada sesi sah."""
    paket = ringkas.paket
    baris = []
    if ringkas.nilai_terbaik is not None:
        baris.append(_baris_terbaik("Nilai terbaikmu" if ringkas.terbaik_simulasi is None else "Latihan terbaik",
                                    ringkas.nilai_terbaik, paket.jumlah_soal))
    if ringkas.terbaik_simulasi is not None:
        baris.append(_baris_terbaik("Simulasi terbaik", ringkas.terbaik_simulasi, paket.jumlah_soal_simulasi))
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
                 fokus_tersedia: bool = False) -> bytes:
    """Penjelasan singkat + Mulai, atau Lanjutkan (ke soal kosong pertama) bila ada sesi berjalan."""
    paket = ringkas.paket
    isi = f"""{KP.bilah_beranda()}
<main class="isi"><section class="kartu kartu-awal">
{KP.maskot_kartu("menunjuk")}
<h1 class="judul">{PK.JUDUL_ANAK}</h1>
<p class="catatan-kecil">{CATATAN_WAKTU}</p>
{_tanggal_lomba(paket)}
{_aksi(ringkas, fokus_tersedia)}
</section>{_kartu_kemajuan(ringkas)}{_nilai_terbaik(ringkas)}{_latihan_terakhir(ringkas)}{_hasil_resmi(hasil)}</main>"""
    return P.dokumen("Latihan Lomba", isi, gaya_tambahan=GAYA_AWAL)
