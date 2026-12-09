"""Renderer murni halaman admin Paket Belajar: antrean bukti menunggu dan detail verifikasi (tanpa I/O).

Mengikuti `harian_langganan_admin_pages`: mengembalikan fragmen HTML (str) yang dibungkus `admin_http._halaman_admin`
oleh pemanggil. Nama anak (`nama (#id)`, fallback `Anak #id`) tampil di antrean, peserta, dan detail verifikasi sesuai
keputusan Pemilik 1 Des 2026, dari peta `nama_anak` yang disiapkan lapisan HTTP; tanpa kontak, nama berkas, atau sha256.
Bukti hanya referensi (`BuktiView`, id = bilangan ledger `kelas_bukti`, sama dengan `kelas_putusan.bukti_meta`).
Nominal disorot persis (tiga digit terakhir = kode unik). Form Setujui (tanpa alasan) dan Tolak (alasan wajib) hanya
untuk status menunggu dan sesi berkuki; token tinjauan terikat ke order dan bukti yang dilihat dibuat pemanggil
(`forms = {'setujui': (csrf, tinjauan), 'tolak': (csrf, tinjauan)}`). Semua nilai dinamis di-escape.

`blok_peserta` tetap di modul ini tetapi sejak F6 dirender halaman Penempatan & peserta, bukan `/admin/kelas`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import AbstractSet, List, Mapping, Optional, Sequence, Tuple

from admin_komponen import e
import admin_pola
import admin_verifikasi_pages as vp
import alasan_tolak
import paket_belajar_katalog as k
from pesanan_transfer_pages import rupiah

HASIL_SETUJU = "kelas_setuju"
HASIL_TOLAK = "kelas_tolak"
PESAN_HASIL = {HASIL_SETUJU: "Bukti disetujui. Paket langsung aktif.",
               HASIL_TOLAK: "Bukti ditolak. Pembeli dapat mengunggah ulang selama waktu pembayaran terbuka."}

RUTE = "/admin/kelas"
RUTE_VERIFIKASI = RUTE + "/verifikasi"
RUTE_BUKTI = RUTE + "/bukti"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_TOLAK = RUTE + "/tolak"
RUTE_PRIVATE = RUTE + "/private"  # antrean pola Jadwal Private (jadwal_private_admin_pages.RUTE)
SECTION = "kelas_belajar"
JUDUL = "Paket Belajar 1 Bulan"
SUBJUDUL = "Periksa bukti transfer paket Private/Mini Class terhadap nominal persis, lalu setujui atau tolak."
AKSI_SETUJUI = "setujui_kelas"
AKSI_TOLAK = "tolak_kelas"
COPY_ANTREAN_KOSONG = "Tidak ada bukti paket belajar yang menunggu verifikasi."
COPY_PRIVATE_MENUNGGU = "%d pengajuan jadwal Private menunggu"
COPY_PRIVATE_LIHAT = "Lihat"
COPY_PRIVATE_CHIP = "● Private"
JUDUL_PESERTA = "Peserta paket aktif"
COPY_PESERTA_KOSONG = "Belum ada paket aktif."
COPY_KONFIRMASI_SETUJUI = ("Setujui transfer ini? Paket aktif bila semua syaratnya terpenuhi (termasuk deposit Peta). "
                          "Keputusan tidak dapat dibatalkan.")
COPY_KONFIRMASI_TOLAK = ("Tolak bukti ini? Orang tua akan melihat bahwa bukti ditolak dan dapat mengunggah ulang "
                         "selama waktu pembayaran terbuka.")
COPY_CATATAN_NOMINAL = ("Cocokkan nominal di mutasi rekening dengan angka di atas sampai tiga digit terakhir. Hanya "
                        "bukti yang Anda lihat di halaman ini yang akan diputuskan; bila ada bukti baru, buka ulang.")
COPY_GALAT_KONFLIK = ("Bukti ini tidak sedang menunggu verifikasi, sudah diputuskan, atau ada bukti baru sejak Anda "
                      "membuka halaman verifikasi. Buka ulang halaman verifikasi; tidak ada yang diubah.")
COPY_GALAT_ALASAN = alasan_tolak.COPY_GALAT_ALASAN
COPY_STATUS = {k.STATUS_AKTIF: "Disetujui", k.STATUS_MENUNGGU: "Menunggu verifikasi",
               k.STATUS_DITOLAK: "Ditolak (menunggu unggah ulang)", k.STATUS_KEDALUWARSA: "Kedaluwarsa",
               k.STATUS_BELUM_BAYAR: "Menunggu pembayaran", k.STATUS_DIBATALKAN: "Dibatalkan oleh orang tua"}
MAKS_ANGKA_ID_BUKTI = 18
_ID_BUKTI = re.compile(r"[0-9]{1,%d}" % MAKS_ANGKA_ID_BUKTI)
_LABEL_MIME = {"image/jpeg": "JPEG", "image/png": "PNG", "application/pdf": "PDF"}

Token = Tuple[str, str]


@dataclass(frozen=True)
class BuktiView:
    """Referensi satu bukti: id ledger (bilangan bulat dalam teks), waktu UTC naif, ukuran byte, mime.

    Tanpa isi berkas dan tanpa nama berkas tersimpan. `keadaan` (`menunggu`/`diputuskan`) HANYA dipakai render
    (label tab bukti lama); kolom lain tidak berubah supaya pemanggil dan tes lama tetap sah.
    """
    id: str
    waktu: str
    ukuran: int
    mime: str
    keadaan: str = ""


def _banner(pesan: str) -> str:
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(pesan) if pesan else ""


def _nama_paket(kode: str) -> str:
    try:
        return k.ambil(kode).nama
    except ValueError:
        return kode


KEPALA_ANTREAN = ("Anak", "Paket", "Nominal", "Bukti terakhir", "Aksi")


def _baris_antrean(item: k.ItemAntrean, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """Satu baris antrean dengan `data-l` (tabel jadi kartu di HP supaya tautan tidak perlu digeser)."""
    tautan = '<a class="admin-tautan" href="%s?order=%s">Periksa bukti</a>' % (RUTE_VERIFIKASI, e(item.order_id))
    sel = (e(_label_anak(item.siswa_id, nama_anak)), e(_nama_paket(item.kode_paket)), vp.nominal_sorot(item.total),
           vp._waktu(item.bukti_terakhir), tautan)
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi)
                                    for label, isi in zip(KEPALA_ANTREAN, sel))


def _label_anak(siswa_id: int, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    nama = (nama_anak or {}).get(siswa_id)
    return "%s (#%d)" % (nama, siswa_id) if nama else "Anak #%d" % siswa_id


COPY_HABIS_7_HARI = "habis ≤7 hari"
CHIP_HABIS = '<span class="admin-chip admin-chip-perhatian">%s</span>' % COPY_HABIS_7_HARI
COPY_BELUM_TEMPAT = "Belum ditempatkan"
CHIP_BELUM_TEMPAT = '<span class="admin-chip admin-chip-perhatian">%s</span>' % COPY_BELUM_TEMPAT
COPY_RINGKAS_PESERTA = "%d anak · %d habis ≤ 7 hari · %d belum ditempatkan"
KEPALA_PESERTA = ("Anak", "Paket", "Guru / kelompok", "Sesi", "Sampai")
RUTE_ANAK = "/admin?section=siswa"  # detail anak admin (tab Ringkasan); nama anak di tabel adalah tautan ke sini


def _nama_tombol(siswa_id: int, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """Nama anak untuk tautan ke detail, tanpa "(#id)" (itu hanya di antrean); tanpa nama: "Anak #id"."""
    return (nama_anak or {}).get(siswa_id) or "Anak #%d" % siswa_id


def _sampai(peserta, habis) -> str:
    """Tanggal berakhir, plus chip amber bila paket berakhir dalam 7 hari (`habis` = order yang memenuhi)."""
    chip = " " + CHIP_HABIS if peserta.order_id in habis else ""
    return vp._waktu(peserta.berakhir) + chip


def _sel_peserta(peserta, nama_anak, tempat, sesi, habis) -> List[str]:
    """Isi sel satu baris, berurutan seperti `KEPALA_PESERTA`. Belum ada guru/kelompok = chip amber, bukan tanda strip."""
    tautan = '<a class="admin-tautan" href="%s&amp;id=%d">%s</a>' % (
        RUTE_ANAK, peserta.siswa_id, e(_nama_tombol(peserta.siswa_id, nama_anak)))
    guru = (tempat or {}).get(peserta.order_id)
    kolom_guru = e(guru) if guru else CHIP_BELUM_TEMPAT
    kolom_sesi = e((sesi or {}).get(peserta.order_id) or "—")
    return [tautan, e(_nama_paket(peserta.kode_paket)), kolom_guru, kolom_sesi, _sampai(peserta, habis)]


def _baris_peserta(peserta, nama_anak: Optional[Mapping[int, str]] = None, tempat: Optional[Mapping[str, str]] = None,
                   sesi: Optional[Mapping[str, str]] = None, habis: AbstractSet[str] = frozenset()) -> str:
    """Satu baris peserta dengan `data-l` (tabel jadi kartu di HP)."""
    sel = _sel_peserta(peserta, nama_anak, tempat, sesi, habis)
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi) for label, isi in zip(KEPALA_PESERTA, sel))


def _ringkasan_peserta(daftar: Sequence, tempat: Optional[Mapping[str, str]], habis: AbstractSet[str]) -> str:
    belum = sum(1 for p in daftar if not (tempat or {}).get(p.order_id))
    return COPY_RINGKAS_PESERTA % (len(daftar), sum(1 for p in daftar if p.order_id in habis), belum)


def _tabel_peserta(daftar: Sequence, nama_anak, tempat, sesi, habis) -> str:
    kepala = "".join('<th scope="col">%s</th>' % e(k) for k in KEPALA_PESERTA)
    baris = "".join(_baris_peserta(p, nama_anak, tempat, sesi, habis) for p in daftar)
    return ('<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
            % (e(JUDUL_PESERTA), kepala, baris))


def blok_peserta(daftar: Sequence, *, nama_anak: Optional[Mapping[int, str]] = None,
                 tempat: Optional[Mapping[str, str]] = None, sesi: Optional[Mapping[str, str]] = None,
                 habis: AbstractSet[str] = frozenset()) -> str:
    """Kartu Peserta paket aktif seperti mockup: kepala dengan ringkasan, lalu kolom Anak, Paket, Guru / kelompok,
    Sesi, dan Sampai. `tempat` (order -> guru/kelompok), `sesi` (order -> "N/T"), `habis` = order yang berakhir
    dalam 7 hari."""
    kepala = ('<div class="admin-kartu-kepala"><h2 id="h-peserta">%s</h2><span class="admin-meta">%s</span></div>'
              % (e(JUDUL_PESERTA), e(_ringkasan_peserta(daftar, tempat, habis))))
    isi = (_tabel_peserta(daftar, nama_anak, tempat, sesi, habis) if daftar
           else '<div class="admin-kartu-kaki"><p class="admin-meta">%s</p></div>' % e(COPY_PESERTA_KOSONG))
    return '<section class="admin-kartu admin-kartu-tabel" aria-labelledby="h-peserta">%s%s</section>' % (kepala, isi)


def halaman_antrean(daftar: Sequence[k.ItemAntrean], pesan: str = "",
                    nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """Daftar bukti menunggu verifikasi (urutan dari pemanggil) dengan nama anak bila tersedia."""
    baris = "".join(_baris_antrean(i, nama_anak) for i in daftar)
    return _banner(pesan) + vp._tabel("Menunggu verifikasi", KEPALA_ANTREAN, baris, COPY_ANTREAN_KOSONG, kartu=True)


def tautan_private(menunggu: int) -> str:
    """Banner pengajuan Private menunggu (mockup b3BannerPrivate): chip, jumlah, dan tombol Lihat (hanya angka, tanpa nama anak)."""
    if menunggu < 1:
        return ""
    return ('<section class="admin-kartu"><div class="admin-aksi-baca">%s<span>%s</span>%s</div></section>'
            % (admin_pola.chip(COPY_PRIVATE_CHIP, "perhatian"), e(COPY_PRIVATE_MENUNGGU % menunggu),
               admin_pola.tombol_baris(COPY_PRIVATE_LIHAT, RUTE_PRIVATE)))


def _form_setujui(token: Token, sandi: str = vp.SANDI) -> str:
    """Form Setujui: field kiriman TIDAK berubah (csrf, tinjauan, reauth); centang wajib hanya di browser."""
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s'
            '<button class="admin-tombol" type="submit">Setujui transfer</button>%s</form>'
            % (RUTE_SETUJUI, e(COPY_KONFIRMASI_SETUJUI), vp._hidden(*token), vp._sandi_bukti(sandi), vp.cek_nominal(),
               vp._bantu_setujui()))


def _form_tolak(token: Token, sandi: str = vp.SANDI) -> str:
    """Tombol "Tolak bukti…" membuka form tolak seperti halaman verifikasi (skrip SKRIP_KUNCI_SETUJU).

    Tombol ada di pembungkus `hidden` (CSS tombol memakai display sendiri, jadi atribut hidden pada tombol
    tidak cukup); form tampil di markup, sehingga tanpa JavaScript Tolak tetap bisa dilakukan.
    """
    return ('<div class="admin-form-tolak"><div hidden><button class="admin-tombol admin-tombol-sekunder" '
            'type="button" data-buka-tolak aria-expanded="false">%s</button></div>'
            '<form method="post" action="%s" data-konfirmasi="%s">%s%s'
            '%s<button class="admin-tombol admin-bahaya" type="submit">Tolak bukti</button></form></div>'
            % (e(vp.COPY_RINGKAS_TOLAK), RUTE_TOLAK, e(COPY_KONFIRMASI_TOLAK), vp._hidden(*token),
               alasan_tolak.field_html(), vp._sandi_bukti(sandi)))


def _pratinjau(bukti: BuktiView) -> str:
    if not _ID_BUKTI.fullmatch(bukti.id):
        return "—"
    alamat = "%s?id=%s" % (RUTE_BUKTI, bukti.id)
    gambar = ('<img src="%s" alt="Bukti transfer" class="admin-bukti-gambar">' % alamat
              if bukti.mime.startswith("image/") else "")
    return gambar + ('<p><a class="admin-tautan" href="%s" target="_blank" rel="noopener noreferrer">Buka</a> '
                     '<a class="admin-tautan" href="%s&amp;unduh=1">Unduh</a></p>' % (alamat, alamat))


def _bukti_terbaru(bukti: Sequence[BuktiView]) -> str:
    """Kartu bukti terakhir yang id-nya sah (urutan ledger), tampil sebelum tabel."""
    sah = [b for b in bukti if _ID_BUKTI.fullmatch(b.id)]
    if not sah:
        return ""
    b = sah[-1]
    return vp.kartu_bukti_terbaru("%s?id=%s" % (RUTE_BUKTI, b.id), b.mime, vp._waktu(b.waktu), "Bukti transfer")


KEPALA_TABEL_BUKTI = ("No.", "Diunggah", "Jenis", "Ukuran", "Pratinjau")


def _baris_bukti(nomor: int, bukti: BuktiView) -> str:
    """Satu baris tabel bukti dengan `data-l` (jadi kartu di HP lewat `admin-tabel-kartu`)."""
    ukuran = max(1, -(-bukti.ukuran // vp.BYTE_PER_KB))
    sel = (nomor, vp._waktu(bukti.waktu), e(_LABEL_MIME.get(bukti.mime, bukti.mime)), "%d KB" % ukuran,
           _pratinjau(bukti))
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi)
                                    for label, isi in zip(KEPALA_TABEL_BUKTI, sel))


def _daftar_bukti(bukti: Sequence[BuktiView]) -> Tuple[vp.BuktiTampil, ...]:
    """Bukti halaman ini sebagai `vp.BuktiTampil`; id yang tidak sah tidak punya alamat pratinjau."""
    daftar = []
    for b in bukti:
        alamat = "%s?id=%s" % (RUTE_BUKTI, b.id) if _ID_BUKTI.fullmatch(b.id) else ""
        daftar.append(vp.BuktiTampil(b.id, b.waktu, b.mime, b.ukuran, b.keadaan or "menunggu", alamat))
    return tuple(daftar)


def _diputuskan(status: str) -> Optional[bool]:
    """True = disetujui, False = ditolak, None = belum diputuskan."""
    if status == k.STATUS_AKTIF:
        return False
    if status == k.STATUS_DITOLAK:
        return True
    return None


def _rincian(tagihan: k.TagihanKelas) -> str:
    r = tagihan.rincian
    baris = ["<p>Harga paket: <strong>%s</strong></p>" % e(rupiah(r.harga_dasar))]
    if r.potongan_deposit:
        baris.append("<p>Potongan deposit Peta: <strong>-%s</strong></p>" % e(rupiah(r.potongan_deposit)))
    return "".join(baris)


def _status(tagihan: k.TagihanKelas) -> str:
    """Lencana status tagihan di kolom keputusan (dulu di kartu ringkasan yang dibuang)."""
    return '<p><span class="admin-badge">%s</span></p>' % e(COPY_STATUS.get(tagihan.status, tagihan.status))


def halaman_detail(item: k.ItemAntrean, tagihan: k.TagihanKelas, bukti: Sequence[BuktiView],
                   forms: Optional[Mapping[str, Token]] = None, *, baca_saja: bool = False,
                   kembar: bool = False, nama_anak: Optional[Mapping[int, str]] = None,
                   sekarang: Optional[float] = None, bukti_id: Optional[str] = None,
                   bukti_berikut: Optional[Tuple[str, int]] = None,
                   alasan_tolak: Optional[Mapping] = None, sandi: str = vp.SANDI,
                   keputusan: Sequence[Mapping] = (), berkas_rusak: bool = False) -> str:
    """Detail verifikasi. Form hanya bila `forms` ada dan tagihan menunggu; `baca_saja` memberi catatan tanpa sesi.

    `kembar` = nominal yang sama juga dipegang tagihan produk lain (spanduk sebelum ACC). `sekarang` = epoch untuk
    umur "menunggu"; `bukti_id` = `?bukti=` yang dipilih (None = bukti terbaru); `bukti_berikut` = (jalur, jumlah)
    item menunggu terlama berikutnya lintas jenis (sumber Kotak masuk F2); `alasan_tolak` = keputusan tolak terakhir
    (dict `alasan`,`dibuat`) untuk catatan pembanding saat bukti lama dilihat.
    """
    sesi = '<p class="admin-meta">%s</p>' % e(vp.COPY_TANPA_SESI) if baca_saja else ""
    anak = _label_anak(item.siswa_id, nama_anak) if nama_anak is not None else None
    isian = bool(forms and tagihan.status == k.STATUS_MENUNGGU)
    # Kartu ringkasan lama ("Paket Belajar 1 Bulan") dan tabel bukti bawah dibuang (mockup): bukti
    # tampil di kolom kiri dengan tab ?bukti= untuk bukti lama. Tautan "Kembali" tetap ada.
    kembali = ('<p class="admin-aksi-baca"><a class="admin-tautan" href="%s">%s</a></p>'
               % (RUTE, e(vp.COPY_KEMBALI_DAFTAR)))
    return (vp.spanduk_nominal_kembar(kembar)
            + vp.tata_letak(_daftar_bukti(bukti), order_id=item.order_id, rute_verifikasi=RUTE_VERIFIKASI,
                            nominal=tagihan.total, ringkasan_html="", anak=anak,
                            jenis_paket="Paket Belajar %s" % _nama_paket(item.kode_paket), terpilih=bukti_id,
                            sekarang=sekarang,
                            form_setujui=_form_setujui(forms["setujui"], sandi) if isian else "",
                            form_tolak=_form_tolak(forms["tolak"], sandi) if isian else "",
                            hasil_html=vp.kartu_hasil(_diputuskan(tagihan.status)),
                            catatan_nominal_html='%s<p class="admin-meta">%s</p>%s' % (
                                _status(tagihan), e(COPY_CATATAN_NOMINAL), _rincian(tagihan)),
                            alasan_tolak=alasan_tolak, lanjut=bukti_berikut,
                            berkas_rusak=berkas_rusak)
            + kembali + sesi + vp._riwayat(keputusan))
