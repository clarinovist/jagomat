"""Kerangka render bersama halaman "Detail tagihan" (pola layar 48) untuk tiga jenis pembayaran admin.

Satu bentuk untuk Peta Kemampuan, Latihan Harian, dan Paket Belajar: jejak "Kotak masuk › Tagihan <kode>", kepala
"Tagihan · <anak>" dengan chip status, lalu tiga tab (Ringkasan, Bukti (n), Perjalanan) lewat `?tab=` tanpa JavaScript.
Aksi yang tidak bisa dibatalkan (mis. catat pengembalian dana) ditaruh pemanggil di `admin_pola.zona_bahaya`.

Modul ini murni: tanpa I/O dan tanpa form sendiri (token tetap dibuat modul pemanggil dengan pola yang sudah ada).
Semua teks dari pemanggil di-escape; `bahaya_html` sengaja sudah aman. Waktu manusiawi lewat
`admin_pola.tanggal_wib`, chip lewat `admin_pola.chip`, dan daftar bukti memakai butir tanpa tabel, jadi tidak ada yang perlu digeser.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import admin_pola
import admin_tagihan_browser as tagihan_browser
import pesanan_dasar as dasar
from admin_komponen import e
from pesanan_transfer_pages import rupiah
import admin_pembayaran_semua as semua

RUTE_KOTAK_MASUK = "/admin/pesanan"
JUDUL = "Tagihan"
SUBJUDUL = "Ringkasan, bukti, dan perjalanan satu tagihan. Tanpa kontak dan tanpa nama berkas."
JUDUL_JEJAK = "Kotak masuk"
COPY_JUDUL = "Tagihan · %s"
COPY_ANAK_KOSONG = "Anak tidak tercatat"
COPY_BUKTI_KOSONG = "Belum ada bukti diunggah."
COPY_KEDALUWARSA = ("Lewat batas bayar %d jam tanpa bukti. Tagihan ini tidak bisa diaktifkan lagi; "
                   "orang tua membuat tagihan baru dari halaman orang tua.")
COPY_KEDALUWARSA_DITOLAK = "Lewat batas bayar %d jam dan buktinya ditolak. Tagihan ini tidak bisa diaktifkan lagi."
KELAS_AKSI_BUKTI = "admin-tombol admin-tombol-sekunder admin-tombol-kecil"
COPY_PERJALANAN_KOSONG = "Belum ada langkah yang tercatat."
COPY_BUKA = "Buka"
COPY_UNDUH_PDF = "Unduh PDF"  # PDF selalu diunduh (lihat admin_verifikasi_http._header_bukti)
COPY_SALIN = "Salin"
RUTE_TAGIHAN = RUTE_KOTAK_MASUK + "/tagihan"  # sama dengan admin_pembayaran_semua.RUTE_TAGIHAN
TAB_RINGKASAN, TAB_BUKTI, TAB_PERJALANAN = "ringkasan", "bukti", "perjalanan"
TAB_TAGIHAN = (TAB_RINGKASAN, TAB_BUKTI, TAB_PERJALANAN)
LABEL_TAB = "Bagian tagihan"
COPY_TAB_BUKTI = "Bukti (%d)"
# Nada chip per nilai status nyata (`admin_pembayaran_semua.S_*`, mockup stChip); status asing tampil netral.
NADA_STATUS = {
    semua.S_MENUNGGU: "perhatian",
    semua.S_BELUM_BAYAR: "netral",
    semua.S_LUNAS: "baik",
    semua.S_DITOLAK: "bahaya",
    semua.S_KEDALUWARSA: "netral",
    semua.S_DIBATALKAN: "netral",
    semua.S_PERLU_DIPERIKSA: "perhatian",
    semua.S_DIREFUND: "biru",
}
KEADAAN_BUKTI = {"menunggu": "Menunggu", "disetujui": "Disetujui", "ditolak": "Ditolak",
                 "diputuskan": "Sudah diputuskan", "dihapus": "Dihapus (retensi)"}
NADA_KEADAAN = {"menunggu": "perhatian", "disetujui": "baik", "ditolak": "bahaya", "diputuskan": "netral",
                "dihapus": "netral"}
LABEL_MIME = {"image/jpeg": "JPEG", "image/png": "PNG", "application/pdf": "PDF"}
PANJANG_KODE_PENDEK = 8  # `kor_` + 4 karakter, sama dengan contoh cari di mockup


def label_anak(nama: Optional[str], siswa_id) -> str:
    """`nama (#id)` seperti daftar admin lain; tanpa nama = `Anak #id`, tanpa keduanya = "Anak tidak tercatat"."""
    if nama and siswa_id is not None:
        return "%s (#%d)" % (nama, siswa_id)
    if nama:
        return str(nama)
    if isinstance(siswa_id, int) and not isinstance(siswa_id, bool):
        return "Anak #%d" % siswa_id
    return COPY_ANAK_KOSONG


def tanggal(nilai) -> str:
    """Tanggal WIB manusiawi untuk nilai ledger UTC naif; nilai kosong = "—"."""
    return admin_pola.tanggal_wib(nilai + "Z") if nilai else "—"


def id_tagihan(kode: str) -> str:
    """Kode tagihan penuh dalam `<code>` (bagian Ringkasan); potongan pendek dipakai jejak."""
    return '<code class="admin-id">%s</code>' % e(kode)


def kode_pendek(kode) -> str:
    """Kode tagihan pendek untuk daftar dan jejak (awalan + awal kode, mis. `kor_95ea`); kode lengkap tetap di Ringkasan."""
    return str(kode or "")[:PANJANG_KODE_PENDEK]


def kode_salin(kode: str) -> str:
    """Kode tagihan (teks tetap bisa diseleksi) + tombol "Salin kode tagihan" + status untuk skrip salin.

    Hanya untuk Detail tagihan: skripnya dipasang halaman itu lewat `admin_tagihan_browser.SKRIP_SALIN_KODE`.
    """
    return ('<code class="admin-id" id="%s">%s</code> '
            '<button class="admin-tombol admin-tombol-sekunder" type="button" id="%s">%s</button> '
            '<span class="admin-meta" id="%s" role="status" aria-live="polite"></span>'
            % (tagihan_browser.ID_KODE, e(kode), tagihan_browser.ID_TOMBOL, e(COPY_SALIN),
               tagihan_browser.ID_STATUS))


def jejak(kode: Optional[str] = None) -> str:
    """Jejak di atas kepala halaman: Kotak masuk › Tagihan <kode pendek> (kode lengkap ada di Ringkasan, bisa disalin)."""
    label = "Tagihan %s" % kode_pendek(kode) if kode else "Tagihan"
    return ('<nav class="admin-remah" aria-label="Jejak halaman"><a class="admin-tautan" href="%s">%s</a>'
            ' <span aria-hidden="true">›</span> <span>%s</span></nav>'
            % (RUTE_KOTAK_MASUK, e(JUDUL_JEJAK), e(label)))


def judul_halaman(nama_anak: Optional[str], siswa_id) -> str:
    """Judul satu-satunya h1 halaman Detail tagihan, "Tagihan · <anak>" seperti mockup (ditulis frame admin)."""
    return COPY_JUDUL % label_anak(nama_anak, siswa_id)


def _subjudul_kepala(subjudul: str) -> str:
    return '<p class="admin-meta">%s</p>' % e(subjudul) if subjudul else ""


def kepala(nama_anak: Optional[str], siswa_id, status: str, label_status: str, aksi_html: str = "",
           subjudul: str = "") -> str:
    """Kepala "Tagihan · <anak>" + chip status (nada mengikuti status seragam) + aksi tambahan pemanggil."""
    nada = NADA_STATUS.get(status, "netral")
    return ('<div class="admin-kepala-aksi"><div><h2>%s</h2>%s</div><div class="admin-aksi-baca">%s%s</div></div>'
            % (e(COPY_JUDUL % label_anak(nama_anak, siswa_id)), _subjudul_kepala(subjudul), admin_pola.chip(label_status, nada),
               aksi_html or ""))


def kepala_aksi(status: str, label_status: str, aksi_html: str = "") -> str:
    """Chip status (nada mengikuti status seragam) + aksi tambahan; judul dan subjudul ditulis frame admin."""
    nada = NADA_STATUS.get(status, "netral")
    return '<div class="admin-aksi-baca">%s%s</div>' % (admin_pola.chip(label_status, nada), aksi_html or "")


def subjudul(produk: str, paket: str, nominal: Optional[int]) -> str:
    """Subjudul detail tagihan seperti mockup: "<jenis> <paket> · Rp…"; nominal belum tercatat = "—"."""
    nama = produk + (" " + paket if paket else "")
    return "%s · %s" % (nama, rupiah(nominal) if nominal else "—")


def _baris(label: str, nilai_html: str) -> str:
    return "<div><dt>%s</dt><dd>%s</dd></div>" % (e(label), nilai_html)


def ringkasan(pasangan: Sequence) -> str:
    """Bagian Ringkasan dari pasangan (label, nilai_html); nilai_html sudah di-escape pemanggil."""
    return ('<section class="admin-kartu"><h2>Ringkasan</h2><dl class="admin-order-rincian">%s</dl></section>'
            % "".join(_baris(label, nilai) for label, nilai in pasangan))


def nominal_persis(nominal: Optional[int]) -> str:
    """Nominal persis (tebal di ringkasan); tanpa tagihan tercatat = "—"."""
    return "<strong>%s</strong>" % e(rupiah(nominal)) if nominal else "—"


def _chip_bukti(bukti: Mapping) -> str:
    """Chip keadaan: Menunggu, Disetujui, Ditolak: alasan (alasan hanya tampil di admin), atau keadaan lain."""
    keadaan = bukti.get("keadaan") or "menunggu"
    teks = KEADAAN_BUKTI.get(keadaan, KEADAAN_BUKTI["menunggu"])
    if keadaan == "ditolak" and bukti.get("alasan"):
        teks = "%s: %s" % (teks, bukti["alasan"])
    return admin_pola.chip(teks, NADA_KEADAAN.get(keadaan, "netral"))


def _tautan_bukti(bukti: Mapping) -> str:
    """Setiap bukti yang masih ada: Buka ke halaman verifikasi (mockup, juga untuk yang sudah diputuskan).
    Tanpa jalur verifikasi, berkas dibuka atau diunduh (PDF). Dihapus: tanpa tautan."""
    if (bukti.get("keadaan") or "menunggu") == "dihapus":
        return ""
    if bukti.get("jalur_verifikasi"):
        return _tautan_aksi(bukti["jalur_verifikasi"], COPY_BUKA)
    if not bukti.get("jalur"):
        return ""
    if bukti.get("mime") == "application/pdf":
        return _tautan_aksi(bukti["jalur"] + "&unduh=1", COPY_UNDUH_PDF)
    return _tautan_aksi(bukti["jalur"], COPY_BUKA, baru=True)


def _sel_bukti(bukti: Mapping) -> tuple:
    return (e("Bukti %d" % bukti.get("nomor", 0)), tanggal(bukti.get("waktu")),
            e(LABEL_MIME.get(bukti.get("mime") or "", "Berkas")), _chip_bukti(bukti), _tautan_bukti(bukti))


def _tautan_aksi(alamat: str, label: str, baru: bool = False) -> str:
    """Tombol kecil "Buka" atau "Unduh PDF" (mockup); "Buka" membuka tab baru seperti sebelumnya."""
    sasaran = ' target="_blank" rel="noopener noreferrer"' if baru else ""
    return '<a class="%s" href="%s"%s>%s</a>' % (KELAS_AKSI_BUKTI, e(alamat), sasaran, e(label))


def _bagian_bukti(isi: str) -> str:
    """Kartu Bukti berpadding (bukan kartu tabel tanpa padding); judul tab sudah menyebut "Bukti (n)"."""
    return '<section class="admin-kartu">%s</section>' % isi


def _butir_bukti(bukti: Mapping) -> str:
    """Satu bukti sebagai butir: nomor, jenis berkas, dan waktu; lalu chip keadaan dan tautan (Buka, atau Unduh PDF)."""
    nomor, waktu, jenis, chip, tautan = _sel_bukti(bukti)
    return ('<li><p><strong>%s</strong> · %s · %s</p><p>%s %s</p></li>' % (nomor, jenis, waktu, chip, tautan))


def bukti(daftar: Sequence[Mapping]) -> str:
    """Bagian Bukti: satu butir per bukti dengan chip keadaan dan tautan ke rute bukti yang sudah ada.

    Tanpa bukti cukup satu kalimat (seperti mockup). Daftar butir, bukan tabel, jadi tidak ada yang perlu digeser.
    """
    if not daftar:
        return _bagian_bukti('<p class="admin-meta admin-bukti-kosong">%s</p>' % e(COPY_BUKTI_KOSONG))
    butir = "".join(_butir_bukti(b) for b in daftar)
    return _bagian_bukti('<ul class="kurikulum-daftar" aria-label="Bukti transfer">%s</ul>' % butir)


def _satu_langkah(langkah: Mapping) -> str:
    nada = langkah.get("nada") or ""
    keterangan = (' · <span class="admin-meta">%s</span>' % e(langkah["keterangan"])
                  if langkah.get("keterangan") else "")
    waktu = ('<br><span class="admin-meta">%s</span>' % e(tanggal(langkah["waktu"]))
             if langkah.get("waktu") else "")
    return ('<li%s><span class="admin-titik"></span><span><strong>%s</strong>%s%s</span></li>'
            % (' class="admin-langkah-%s"' % e(nada) if nada else "", e(langkah["judul"]), keterangan, waktu))


def perjalanan(langkah: Sequence[Mapping]) -> str:
    """Bagian Perjalanan: garis waktu langkah yang datanya ada (dibangun pembaca, bukan di sini)."""
    if not langkah:
        return ('<section class="admin-kartu"><h2>Perjalanan</h2><p class="admin-meta">%s</p></section>'
                % e(COPY_PERJALANAN_KOSONG))
    return ('<section class="admin-kartu"><h2>Perjalanan</h2><ol class="admin-perjalanan">%s</ol></section>'
            % "".join(_satu_langkah(x) for x in langkah))


def tab_dari(nilai) -> str:
    """Tab dari `?tab=`; kosong atau nilai asing = Ringkasan (tanpa galat)."""
    return nilai if nilai in TAB_TAGIHAN else TAB_RINGKASAN


def tab_bagian(kode: str, aktif: str, jumlah_bukti: int) -> str:
    """Tab Ringkasan / Bukti (n) / Perjalanan (role=tablist, tautan ?tab=); server tetap otoritatif tanpa JavaScript."""
    butir = [(label, "%s?kode=%s&tab=%s" % (RUTE_TAGIHAN, kode, nama), nama == aktif)
             for nama, label in ((TAB_RINGKASAN, "Ringkasan"), (TAB_BUKTI, COPY_TAB_BUKTI % jumlah_bukti),
                                 (TAB_PERJALANAN, "Perjalanan"))]
    return admin_pola.tab_baris(LABEL_TAB, butir)


def catatan_kedaluwarsa(status: str, jam_bayar: int = dasar.KEDALUWARSA_JAM, *, ada_bukti: bool = False) -> str:
    """Paragraf catatan untuk tagihan yang sudah kedaluwarsa (mockup); status lain tidak punya catatan ini."""
    if status != dasar.STATUS_KEDALUWARSA:
        return ""
    copy = COPY_KEDALUWARSA_DITOLAK if ada_bukti else COPY_KEDALUWARSA
    return '<p class="admin-catatan">%s</p>' % e(copy % jam_bayar)


def _isi_tab(aktif: str, pasangan_ringkasan: Sequence, daftar_bukti: Sequence[Mapping], langkah: Sequence[Mapping],
             bahaya_html: str, status: str, jam_bayar: int) -> str:
    """Isi satu tab. Catatan kedaluwarsa dan zona bahaya (pengembalian dana) hanya menempel di tab Ringkasan."""
    if aktif == TAB_BUKTI:
        return bukti(daftar_bukti)
    if aktif == TAB_PERJALANAN:
        return perjalanan(langkah)
    return (ringkasan(pasangan_ringkasan) + catatan_kedaluwarsa(status, jam_bayar, ada_bukti=bool(daftar_bukti))
            + (bahaya_html or ""))


def halaman(*, kode: str, status: str, label_status: str, pasangan_ringkasan: Sequence, daftar_bukti: Sequence[Mapping],
            langkah: Sequence[Mapping], tab: str = TAB_RINGKASAN, aksi_html: str = "", bahaya_html: str = "",
            umpan_html: str = "", jam_bayar: int = dasar.KEDALUWARSA_JAM) -> str:
    """Isi satu halaman detail tagihan: chip dan aksi, banner hasil aksi, tab, lalu isi tab yang dipilih (`tab` nilai asing = Ringkasan).

    Jejak, judul, dan subjudul ditulis frame admin oleh pemanggil (satu h1 per halaman)."""
    aktif = tab_dari(tab)
    return (kepala_aksi(status, label_status, aksi_html) + umpan_html + tab_bagian(kode, aktif, len(daftar_bukti))
            + _isi_tab(aktif, pasangan_ringkasan, daftar_bukti, langkah, bahaya_html, status, jam_bayar))
