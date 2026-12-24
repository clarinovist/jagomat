"""Renderer murni "Kotak masuk" admin (`/admin/pesanan`): satu daftar semua pembayaran (F2).

Halaman ini menggantikan daftar Peta Kemampuan, daftar "Semua pembayaran", dan antrean Langganan Harian: Peta
Kemampuan, Latihan Harian, dan Paket Belajar tampil dalam satu tabel. Dua baris chip menjadi saringan tautan GET —
**Jenis** (Semua / Paket Belajar / Latihan Harian / Peta Kemampuan) dan **Status** (Menunggu verifikasi / Menunggu
pembayaran / Lunas / Ditolak / Kedaluwarsa / Semua) — dengan jumlah per chip dari data yang sama.

Tanpa I/O, tanpa form tindakan, tanpa JavaScript. Tombol "Periksa" (status menunggu verifikasi) menuju halaman
verifikasi yang SUDAH ada untuk jenis baris itu; tombol lain menuju halaman Detail tagihan (`/admin/pesanan/tagihan`,
pola layar 48). Tanpa kontak orang tua: modul ini tidak pernah membaca nomor WhatsApp. Semua nilai dinamis di-escape;
waktu ledger (UTC naif) ditampilkan sebagai umur dan tanggal WIB manusiawi.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence
from urllib.parse import urlencode

import admin_labels as L
import admin_pembayaran_semua as S
import admin_pola
import admin_tagihan_pages as tagihan_pages
import pembayaran_lanjutan as pl
from admin_komponen import e
from pesanan_transfer_pages import rupiah

RUTE = S.RUTE_KOTAK_MASUK
RUTE_TAGIHAN = S.RUTE_TAGIHAN
RUTE_PENGATURAN_REKENING = "/admin/harga#rekening"
RUTE_SAKELAR = "/admin/sakelar"
RUTE_HARGA = "/admin/harga"
PER_HALAMAN = 8
JAM_SEHARI = 24  # ambang "sehari" untuk umur baris (jam)
JAM_MENUNGGU_TELAT = JAM_SEHARI  # "Menunggu verifikasi" yang lewat ini diberi penanda merah tebal
JUDUL = "Kotak masuk"
SUBJUDUL = "Semua pembayaran dalam satu daftar, terlama di atas. Periksa bukti langsung dari sini."
_KOLOM = (("Anak", ""), ("Jenis", ""), ("Nominal", ' data-angka'), ("Menunggu", ""), ("Status", ""),
          ("Aksi", ' class="admin-aksi"'))
COPY_JENIS = {S.JENIS_PETA: "Peta Kemampuan", S.JENIS_HARIAN: "Latihan Harian", S.JENIS_KELAS: "Paket Belajar",
              S.JENIS_LOMBA: "Paket Lomba"}
COPY_STATUS = {
    S.S_BELUM_BAYAR: "Menunggu pembayaran",
    S.S_MENUNGGU: "Menunggu verifikasi",
    S.S_LUNAS: "Lunas",
    S.S_DITOLAK: "Ditolak",
    S.S_KEDALUWARSA: "Kedaluwarsa",
    S.S_DIBATALKAN: "Dibatalkan oleh orang tua",
    S.S_PERLU_DIPERIKSA: "Perlu diperiksa",
    S.S_DIREFUND: "Dana dikembalikan",
}
# Nada chip mengikuti arti status, bukan jenisnya.
NADA_STATUS = {S.S_LUNAS: "baik", S.S_MENUNGGU: "perhatian", S.S_PERLU_DIPERIKSA: "perhatian",
               S.S_DITOLAK: "bahaya", S.S_KEDALUWARSA: "bahaya", S.S_DIBATALKAN: "bahaya"}
# Kode chip Status "Menunggu verifikasi" (filter `?status=`), berbeda dari nilai status S_MENUNGGU.
KODE_CHIP_VERIFIKASI = "menunggu"
COPY_PERIKSA = "Periksa bukti"
COPY_DETAIL = "Detail"
COPY_BUKTI_KE = "bukti ke-%d"
COPY_GAGAL = "Belum bisa membaca: %s. Daftar di bawah belum lengkap; coba lagi sebentar lagi."
COPY_KOSONG_JUDUL = "Tidak ada pembayaran di filter ini"
COPY_KOSONG_SARING = "Ganti filter, atau tunggu orang tua mengunggah bukti."
COPY_KOSONG_SEMUA = "Belum ada pembayaran sama sekali. Tagihan muncul setelah orang tua memilih paket."
COPY_TAMPILKAN_SEMUA = "Tampilkan semua"
COPY_CARI_LABEL = "Cari nama anak atau kode tagihan"
COPY_CARI_CONTOH = "Anak Contoh Dua, kor_2d04"
COPY_CARI_KOSONG_JUDUL = "Tidak ada yang cocok"
COPY_CARI_KOSONG = "Tidak ada pembayaran yang memuat “%s”. Coba nama anak atau kode tagihan."
COPY_CARI_HAPUS = "Hapus pencarian"
COPY_GERBANG_BUKA = "Pembayaran dibuka"
COPY_GERBANG_TUTUP = "Pembayaran ditutup (verifikasi bukti tetap bisa)"
COPY_REKENING_TERISI = "Rekening transfer terisi"
COPY_REKENING_KOSONG = "Rekening transfer belum diisi"
COPY_ATUR_LAYANAN = "Atur di Harga dan rekening"
COPY_SAKELAR_FITUR = "Sakelar fitur"
COPY_HARGA_REKENING = "Harga & rekening"
COPY_GALAT_JUDUL = "Daftar pembayaran tidak bisa dimuat"
COPY_TIDAK_SIAP = "Basis data pembayaran sedang sibuk. Tidak ada keputusan yang hilang; coba lagi sebentar lagi."
# Kode `?hasil=` yang diteruskan halaman verifikasi jenis (PRG) supaya keputusannya tetap terlihat di Kotak masuk.
COPY_HASIL = {
    "verifikasi_setuju": "Bukti transfer disetujui. Keputusan sudah dicatat.",
    "verifikasi_tolak": "Bukti transfer ditolak. Orang tua dapat mengunggah ulang.",
    "kelas_setuju": "Bukti transfer disetujui. Keputusan sudah dicatat.",
    "kelas_tolak": "Bukti transfer ditolak. Orang tua dapat mengunggah ulang.",
    "verifikasi_tolak" + pl.AKHIRAN_HABIS: pl.COPY_HASIL_HABIS,
    "kelas_tolak" + pl.AKHIRAN_HABIS: pl.COPY_HASIL_HABIS,
}
KODE_HASIL = frozenset(COPY_HASIL)


def _alamat(jenis: Optional[str] = None, status: Optional[str] = None, hal: Optional[int] = None) -> str:
    """Tautan GET Kotak masuk; kata kunci pencarian tidak pernah ikut (pencarian hanya lewat POST)."""
    pasangan = [(k, v) for k, v in (("jenis", jenis), ("status", status)) if v]
    if hal and hal > 1:
        pasangan.append(("hal", str(hal)))
    return RUTE + ("?" + urlencode(pasangan) if pasangan else "")


def form_cari(q: str, jenis: Optional[str], status: str, csrf: str) -> str:
    """Kotak cari POST (pola "Anak & orang tua"): kata kunci tidak masuk URL. Tanpa token CSRF = tanpa form."""
    if not csrf:
        return ""
    sembunyi = "".join('<input type="hidden" name="%s" value="%s">' % (k, e(v))
                       for k, v in (("jenis", jenis), ("status", status), ("csrf", csrf)) if v)
    return ('<form class="admin-form-cari admin-cari-kotak" method="post" action="%s" role="search">%s'
            '<label>%s<input type="search" name="q" value="%s" maxlength="60" autocomplete="off" '
            'placeholder="%s"></label><button class="admin-tombol admin-tombol-sekunder" type="submit">Cari</button></form>'
            % (RUTE, sembunyi, e(COPY_CARI_LABEL), e(q), e(COPY_CARI_CONTOH)))


def _chip(label: str, alamat: str, jumlah, aktif: bool, perhatian: bool = False) -> str:
    angka = ""
    if jumlah is not None:
        kelas = "admin-cnt admin-cnt-perhatian" if perhatian and int(jumlah) > 0 else "admin-cnt"
        angka = '<span class="%s">%d</span>' % (kelas, int(jumlah))
    return '<a class="admin-chip"%s href="%s">%s%s</a>' % (
        ' aria-current="true"' if aktif else "", e(alamat), e(label), angka)


def _baris_chip(judul: str, isi: Sequence[str]) -> str:
    return ('<nav class="admin-chip-baris" aria-label="Saring %s"><span class="admin-meta admin-chip-judul">%s</span>%s</nav>'
            % (e(judul), e(judul), "".join(isi)))


def chip_jenis(jenis: Optional[str], hitungan: Mapping) -> str:
    """Baris chip Jenis; jumlah per jenis dihitung atas semua baris (bukan atas status terpilih)."""
    return _baris_chip("Jenis", [_chip(label, _alamat(kode), hitungan.get(kode), kode == jenis)
                                 for kode, label in S.JENIS_FILTER])


def chip_status(jenis: Optional[str], status: str, hitungan: Mapping) -> str:
    """Baris chip Status; jumlah per kelompok dihitung atas jenis terpilih (sama dengan isi tabel)."""
    return _baris_chip("Status", [_chip(label, _alamat(jenis, kode), hitungan.get(kode), kode == status,
                                        kode == KODE_CHIP_VERIFIKASI)
                                  for kode, label in S.STATUS_FILTER])


def umur(dibuat, sekarang: float, *, telat: bool = False) -> str:
    """Umur baris ("2 jam", "3 hari"); `telat` menandai menunggu verifikasi yang lewat 24 jam (merah tebal)."""
    waktu = L.waktu(dibuat + "Z") if isinstance(dibuat, str) and dibuat else None
    if waktu is None:
        return '<span class="admin-sr">Umur tidak tersedia</span>'
    jam = max(0, int((sekarang - waktu.timestamp()) // 3600))
    if jam >= JAM_SEHARI:
        teks = "%d hari" % (jam // JAM_SEHARI)
    elif jam >= 1:
        teks = "%d jam" % jam
    else:
        teks = "baru saja"
    if telat and jam >= JAM_MENUNGGU_TELAT:
        return '<span class="admin-umur admin-umur-telat">%s</span>' % e(teks)
    return '<span class="admin-umur">%s</span>' % e(teks)


def _sel_anak(item: S.BarisBayar) -> str:
    """`nama (#id)` seperti daftar admin lain, dengan kode tagihan pendek di bawahnya (keputusan 8 Des 2026)."""
    kode = '<br><span class="admin-meta">%s</span>' % e(tagihan_pages.kode_pendek(item.order_id))
    return "<strong>%s</strong>%s" % (e(tagihan_pages.label_anak(item.nama_anak, item.siswa_id)), kode)


def _sel_jenis(item: S.BarisBayar) -> str:
    teks = e(COPY_JENIS.get(item.jenis, S.label_jenis(item.jenis)))
    if item.paket:
        teks += '<br><span class="admin-meta">%s</span>' % e(item.paket)
    return teks


def _sel_nominal(item: S.BarisBayar) -> str:
    """Nominal persis rata kanan, tanpa sorotan kode unik (mockup Kotak masuk) + jenis dan banyak bukti bila ada."""
    teks = e(rupiah(item.nominal)) if item.nominal else "—"
    if item.jumlah_bukti:
        rincian = COPY_BUKTI_KE % item.jumlah_bukti
        if item.mime_bukti:
            rincian = "%s · %s" % (tagihan_pages.LABEL_MIME.get(item.mime_bukti, "Berkas"), rincian)
        teks += '<br><span class="admin-meta">%s</span>' % e(rincian)
    return teks


def _sel_status(item: S.BarisBayar) -> str:
    return admin_pola.chip(COPY_STATUS.get(item.status, item.status), NADA_STATUS.get(item.status, "netral"))


def _sel_aksi(item: S.BarisBayar) -> str:
    """Satu tautan per baris: verifikasi bukti (menunggu) atau Detail tagihan; keduanya rute yang sudah ada."""
    if item.status == S.S_MENUNGGU:
        return '<a class="admin-tombol admin-tombol-kecil" href="%s">%s</a>' % (
            e(S.jalur_verifikasi(item.jenis, item.order_id)), e(COPY_PERIKSA))
    return admin_pola.tombol_baris(COPY_DETAIL, S.jalur_tagihan(item.order_id))


def baris(item: S.BarisBayar, sekarang: float) -> str:
    """Satu baris tabel Kotak masuk dengan `data-l` per sel (tabel jadi kartu di lebar HP)."""
    sel = (_sel_anak(item), _sel_jenis(item), _sel_nominal(item),
           umur(S.waktu_tunggu(item), sekarang, telat=item.status == S.S_MENUNGGU),
           _sel_status(item), _sel_aksi(item))
    return "<tr>%s</tr>" % "".join('<td data-l="%s"%s>%s</td>' % (e(label), atribut, isi)
                                   for (label, atribut), isi in zip(_KOLOM, sel))


def _peringatan_gagal(gagal: Sequence[str]) -> str:
    """Jenis yang gagal dibaca dilaporkan di atas tabel (bukan diam-diam kosong)."""
    if not gagal:
        return ""
    return '<p class="admin-kartu admin-catatan" role="alert">%s</p>' % e(
        COPY_GAGAL % ", ".join(COPY_JENIS.get(j, j) for j in gagal))


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in COPY_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])




def _strip_layanan(gerbang_terbuka: Optional[bool], rekening_terisi: Optional[bool]) -> str:
    """Strip amber hanya bila pembayaran ditutup atau rekening belum diisi, dengan tombol ke Harga dan Sakelar (ikut mockup)."""
    bagian = []
    if gerbang_terbuka is False:
        bagian.append(COPY_GERBANG_TUTUP)
    if rekening_terisi is False:
        bagian.append(COPY_REKENING_KOSONG)
    if not bagian:
        return ""
    tombol = [admin_pola.tombol_baris(COPY_SAKELAR_FITUR, RUTE_SAKELAR)]
    if rekening_terisi is False:
        tombol.insert(0, admin_pola.tombol_baris(COPY_HARGA_REKENING, RUTE_HARGA))
    return '<div class="admin-kartu admin-catatan" role="status"><span>%s</span> %s</div>' % (
        e(" · ".join(bagian)), " ".join(tombol))


def _kosong(jenis: Optional[str], status: str, q: str = "") -> str:
    if q:
        tautan = '<a class="admin-tombol admin-tombol-sekunder" href="%s">%s</a>' % (
            e(_alamat(jenis, status)), e(COPY_CARI_HAPUS))
        return admin_pola.kosong(COPY_CARI_KOSONG_JUDUL, COPY_CARI_KOSONG % q, tautan)
    if status == "semua" and jenis is None:
        return admin_pola.kosong(COPY_KOSONG_JUDUL, COPY_KOSONG_SEMUA)
    tautan = '<a class="admin-tombol admin-tombol-sekunder" href="%s">%s</a>' % (
        e(_alamat(jenis, "semua")), e(COPY_TAMPILKAN_SEMUA))
    return admin_pola.kosong(COPY_KOSONG_JUDUL, COPY_KOSONG_SARING, tautan)


def _form_pager_cari(nomor: int, label: str, jenis: Optional[str], status: str, q: str, csrf: str) -> str:
    """Pager hasil cari: POST membawa kata kunci di isian tersembunyi, bukan di URL."""
    isian = [("csrf", csrf), ("q", q), ("status", status), ("hal", str(nomor))]
    if jenis:
        isian.append(("jenis", jenis))
    return ('<form method="post" action="%s">%s<button class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" type="submit">%s</button></form>'
            % (RUTE, "".join('<input type="hidden" name="%s" value="%s">' % (k, e(v)) for k, v in isian), e(label)))


def _kontrol_pager(nomor: int, label: str, jenis: Optional[str], status: str, q: str, csrf: str,
                   jumlah: int) -> str:
    """Satu tombol pager: tautan bila halamannya ada, tombol nonaktif di ujung (ikut mockup)."""
    if not 1 <= nomor <= jumlah:
        return '<button class="%s" type="button" disabled>%s</button>' % (admin_pola.KELAS_TOMBOL_BARIS, e(label))
    if q:
        return _form_pager_cari(nomor, label, jenis, status, q, csrf)
    return admin_pola.tombol_baris(label, _alamat(jenis, status, nomor))


def _pager(halaman: int, total: int, jenis: Optional[str], status: str, q: str = "", csrf: str = "") -> str:
    """Pager hanya bila hasil lebih dari satu halaman; "Halaman n dari m" selalu menyebut jumlah pembayaran."""
    jumlah = max(1, -(-total // PER_HALAMAN))
    if jumlah <= 1:
        return ""
    kontrol = "".join(_kontrol_pager(nomor, label, jenis, status, q, csrf, jumlah)
                      for nomor, label in ((halaman - 1, "‹ Sebelumnya"), (halaman + 1, "Berikutnya ›")))
    return ('<div class="admin-pager"><span>Halaman %d dari %d · %d pembayaran</span><div class="admin-aksi-baca">%s</div></div>'
            % (halaman, jumlah, total, kontrol))


def _kaki(pager: str) -> str:
    return '<div class="admin-kartu-kaki">%s</div>' % pager if pager else ""


def halaman(baris_tampil: Sequence[S.BarisBayar], *, jenis: Optional[str], status: str, halaman: int,
            total: int, hitungan_jenis: Mapping, hitungan_status: Mapping, sekarang: float,
            gagal: Sequence[str] = (), hasil: Optional[str] = None, gerbang_terbuka: Optional[bool] = None,
            rekening_terisi: Optional[bool] = None, q: str = "", csrf: str = "") -> str:
    """Isi section Kotak masuk. `baris_tampil` sudah disaring, diurutkan, dan dipotong pemanggil."""
    kepala = "".join('<th scope="col"%s>%s</th>' % (atribut, e(label)) for label, atribut in _KOLOM)
    if baris_tampil:
        isi = "".join(baris(item, sekarang) for item in baris_tampil)
        tabel = (
            '<section class="admin-kartu admin-kartu-tabel admin-masuk-tabel" aria-label="Pembayaran">'
            '<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Pembayaran">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
            '%s</section>'
            % (kepala, isi, _kaki(_pager(halaman, total, jenis, status, q, csrf))))
    else:
        tabel = _kosong(jenis, status, q)
    return (_umpan_balik(hasil) + _strip_layanan(gerbang_terbuka, rekening_terisi) + _peringatan_gagal(gagal)
            + form_cari(q, jenis, status, csrf)
            + chip_jenis(jenis, hitungan_jenis) + chip_status(jenis, status, hitungan_status) + tabel)


def halaman_tidak_siap() -> str:
    """Kartu galat bila ketiga ledger tidak terbaca (503), bentuk galatKartu mockup: judul, kalimat, dan Coba lagi."""
    return admin_pola.galat_kartu(COPY_GALAT_JUDUL, COPY_TIDAK_SIAP)
