"""Bagian tawaran Mini Class di halaman bahan TKA. Murni render; ditulis tersembunyi dan dibuka `tka_bahan_browser`.

Pesan yang dijaga: tidak menyebut "kelas TKA", tidak menjanjikan nilai, dan contoh catatan diberi label contoh.
"""
from __future__ import annotations

import html

import design_tokens as T
from tka_tawaran import Tawaran

MINGGU = 4
KURSI_ANAK = 2
# Contoh catatan sesudah tiap pertemuan: (materi, catatan). Karangan, bukan catatan anak sungguhan.
CATATAN = (
    ("Keliling persegi panjang", "Sudah ingat menjumlah keempat sisi."),
    ("Keliling di soal cerita", "Masih tertukar dengan luas. Kita ulang."),
    ("Luas persegi panjang", "Sudah bisa membedakan keliling dan luas."),
    ("Luas bangun gabungan", "Masih dibantu saat memotong bangunnya."),
    ("Satuan panjang", "Lancar mengubah meter ke sentimeter."),
    ("Volume balok", "Sudah hafal caranya, tinggal teliti."),
    ("Soal campuran", "Mulai membaca soal sampai selesai."),
    ("Latihan seperti tryout", "Berani mencoba tryout lagi."),
)
TEMAN = (("membaca-v3", T.LATAR_UBIN_KORAL), ("berhitung-v4", T.LATAR_UBIN_NAVY), ("semangat-v4", T.AKSEN_MURID_AMBER),
         ("menulis-v3", T.ANAK_BAIK_LATAR), ("berpikir-v3", T.ANAK_PERHATIAN_LATAR))

_PAPAN = f"""<svg viewBox="-12 0 190 130" aria-hidden="true"><rect x="26" y="26" width="138" height="58" rx="3" fill="{T.ANAK_BAIK_LATAR}" stroke="{T.AKSEN_TEAL_TUA}" stroke-width="5"/>
<g font-weight="800" fill="{T.TEKS_JUDUL}" text-anchor="middle"><text x="95" y="17" font-size="15">12 m</text><text x="6" y="60" font-size="15">8 m</text><text x="95" y="116" font-size="18">2 × (12 + 8) = 40 m</text></g></svg>"""


def _e(teks: str) -> str:
    return html.escape(teks, quote=True)


def rupiah(nilai: int) -> str:
    return "Rp" + format(nilai, ",").replace(",", ".")


def _maskot(pose: str, ukuran: int = 240) -> str:
    return f'<img src="/aset/maskot-{pose}-{ukuran}.png" alt="" width="{ukuran}" height="{ukuran}" loading="lazy">'


def _kursi(urut: int, pose: str, latar: str, nama_anak: str) -> str:
    anak = urut == KURSI_ANAK
    label = f"<span>{_e(nama_anak)}</span>" if anak else ""
    return f'<div class="{"bm-anak" if anak else ""}" style="background:{latar}">{_maskot(pose, 96)}{label}</div>'


def _kelas(tawaran: Tawaran, nama_anak: str) -> str:
    kursi = "".join(_kursi(n, pose, latar, nama_anak) for n, (pose, latar) in enumerate(TEMAN[:tawaran.paket.kuota]))
    return (f'<div class="bm-kelas"><div class="bm-papan">{_PAPAN}{_maskot("menunjuk-v3")}<span class="bm-label">Guru</span></div>'
            f'<div class="bm-kursi">{kursi}</div></div>'
            f'<p class="bm-judul">Paling banyak {tawaran.paket.kuota} anak, jadi {_e(nama_anak)} bisa leluasa bertanya.</p>')


def _tombol_temu(urut: int) -> str:
    return f'<button type="button" data-temu="{urut}" aria-label="Pertemuan {urut + 1}" aria-pressed="false">{urut + 1}</button>'


def _buku(tawaran: Tawaran) -> str:
    per_minggu = tawaran.paket.pertemuan // MINGGU
    minggu = "".join(
        f"<div>Minggu {m + 1}{''.join(_tombol_temu(m * per_minggu + n) for n in range(per_minggu))}</div>"
        for m in range(MINGGU))
    catatan = "".join(
        f'<div data-catatan="{n}" hidden><small>Contoh catatan pertemuan {n + 1}</small><b>{_e(materi)}</b><p>{_e(teks)}</p></div>'
        for n, (materi, teks) in enumerate(CATATAN[:tawaran.paket.pertemuan]))
    return (f'<div class="bm-buku"><h3>{tawaran.paket.pertemuan} pertemuan, Bunda dapat catatannya</h3>'
            f'<p class="bm-ket">Tekan angkanya.</p><div class="bm-minggu">{minggu}</div>'
            f'<div class="bm-catat" role="status">{catatan}{_maskot("menulis-v3")}</div></div>')


def _harga(tawaran: Tawaran) -> str:
    paket = tawaran.paket
    per_temu, sisa = divmod(paket.harga, paket.pertemuan)
    pil = "" if sisa else f'<p class="bm-pil">{rupiah(per_temu)} per pertemuan</p>'
    luar = ' target="_blank" rel="noopener noreferrer"' if tawaran.lewat_wa else ""
    label = "Tanya jadwal di WhatsApp" if tawaran.lewat_wa else "Lihat Mini Class"
    return f"""<div class="bm-tiket"><b>{rupiah(paket.harga)}</b><p>sebulan</p>{pil}
<a class="tka-tombol" href="{_e(tawaran.tujuan)}"{luar}>{label}</a>
<details><summary>Baca dulu sebelum daftar</summary><ul><li>Online, {paket.menit} menit, lewat Zoom atau Google Meet.</li>
<li>Hari, jam, dan materi mengikuti kelompok.</li><li>Tidak diperpanjang otomatis.</li>
<li>Biaya yang sudah dibayar tidak dikembalikan.</li><li>Kami tidak menjanjikan nilai tertentu.</li></ul></details></div>"""


def _bunda() -> str:
    return (f'<div class="bm-isi bm-sendiri" data-isi="bunda" hidden>{_maskot("membaca-v3")}<h3 id="bm-bunda-judul"></h3>'
            '<p id="bm-bunda-isi"></p><a class="tka-tombol tka-teal" data-ke-ringkasan href="#" hidden>Buka ringkasan</a>'
            '<button type="button" class="tka-tombol tka-teal" data-ke-bahas hidden>Lihat pembahasannya</button></div>')


def bagian(tawaran: Tawaran, nama_anak: str) -> str:
    return f"""<section class="bm-temani" id="bm-tawaran" aria-labelledby="bm-tawaran-judul" hidden>
<h2 id="bm-tawaran-judul">Minggu ini, {_e(nama_anak)} ditemani siapa?</h2>
<div class="bm-geser"><button type="button" data-pilih="bunda" aria-pressed="false">Bunda<small>Gratis</small></button>
<button type="button" data-pilih="guru" aria-pressed="true">Guru Jagomat<small>{_e(tawaran.paket.nama)}</small></button></div>
<div class="bm-isi" data-isi="guru">{_kelas(tawaran, nama_anak)}{_buku(tawaran)}{_harga(tawaran)}</div>
{_bunda()}
</section>"""
