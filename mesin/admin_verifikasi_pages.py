"""Renderer murni halaman admin detail verifikasi transfer rekening (tanpa I/O, tanpa JS baru).

Isi: nominal yang harus masuk (49.000 + kode unik, persis), daftar bukti dengan pratinjau lewat rute
admin-saja (`/admin/pesanan/bukti?id=`), riwayat keputusan, dan dua form (Setujui, Tolak) hanya bila
status `menunggu_verifikasi` dan sesi berkuki (form Tolak dilipat dalam `<details>`; token tinjauan tetap per aksi). Tidak menampilkan nama berkas tersimpan, nama berkas klien,
sha256, atau kontak. Nama anak (`nama (#id)`) tampil di halaman verifikasi sesuai keputusan Pemilik 1 Des 2026
untuk antrean Harian/Paket Belajar dan tampilan Kotak masuk (F2), dari peta `nama_anak` lapisan HTTP.

Sejak F3 modul ini juga memuat SATU tata letak bersama (:func:`tata_letak`) untuk tiga halaman verifikasi bukti
(Peta, Latihan Harian, Paket Belajar): jejak "Kotak masuk › Bukti · <anak>", dua kolom di desktop (bukti besar kiri,
nominal + keputusan kanan) yang menumpuk satu kolom di HP, tab bukti lama lewat `?bukti=<id>`, dan tautan
"Lanjut ke bukti berikutnya". Hanya render: handler POST, CSRF, sandi per aksi, dan validasinya tidak berubah.
Semua nilai dinamis di-escape; waktu ledger (UTC naif) ditampilkan dalam WIB.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import admin_labels as L
import admin_pola
import alasan_tolak
import pembayaran_lanjutan as pl
from admin_komponen import e
from admin_pesanan_pages import COPY_STATUS, RUTE, KELAS_BADGE
from pesanan_transfer_pages import rupiah

RUTE_VERIFIKASI = RUTE + "/verifikasi"
RUTE_BUKTI = RUTE + "/bukti"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_TOLAK = RUTE + "/tolak"
JUDUL = "Verifikasi transfer"
SUBJUDUL = "Periksa bukti transfer terhadap nominal persis, lalu setujui atau tolak. Tanpa kontak dan nama anak."
AKSI_SETUJUI = "setujui_transfer"
AKSI_TOLAK = "tolak_transfer"
STATUS_MENUNGGU = "menunggu_verifikasi"
BYTE_PER_KB = 1024
_EKSTENSI = {"image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf"}
_LABEL_MIME = {"image/jpeg": "JPEG", "image/png": "PNG", "application/pdf": "PDF"}
_LABEL_KEADAAN = {"menunggu": "Menunggu keputusan", "diputuskan": "Sudah diputuskan",
                  "dihapus": "Dihapus (retensi 30 hari)"}
_LABEL_KEPUTUSAN = {"setuju": "Disetujui", "tolak": "Ditolak"}

COPY_KONFIRMASI_SETUJUI = (
    "Setujui transfer ini? Pesanan menjadi lunas dan keputusan tidak dapat dibatalkan; hanya catatan refund "
    "yang dapat ditambahkan sesudahnya."
)
COPY_KONFIRMASI_TOLAK = pl.COPY_KONFIRMASI_TOLAK
COPY_NOMINAL_KEMBAR = (
    "Nominal ini juga dipakai tagihan lain yang belum selesai. Cocokkan nama pengirim, waktu transfer, dan "
    "detail order sebelum menyetujui; nominal yang sama bisa berasal dari dua produk berbeda."
)


def spanduk_nominal_kembar(kembar: bool = False) -> str:
    """Peringatan sebelum ACC bila nominal yang sama juga dipegang tagihan produk lain (kosong bila tidak)."""
    if not kembar:
        return ""
    return ('<section class="admin-kartu admin-catatan" role="alert"><p><b>Periksa nominal kembar</b> <span>%s</span></p></section>'
            % e(COPY_NOMINAL_KEMBAR))
COPY_CATATAN_NOMINAL = (
    "Cocokkan nominal di mutasi rekening dengan angka di atas sampai tiga digit terakhir. Hanya bukti yang "
    "Anda lihat di halaman ini yang akan diputuskan; bila guru mengunggah bukti baru, buka ulang halaman ini."
)
COPY_LANJUT = {
    "verifikasi_setuju": "Transfer sebelumnya disetujui. Ini transfer berikutnya.",
    "verifikasi_tolak": "Transfer sebelumnya ditolak. Ini transfer berikutnya.",
    "verifikasi_tolak" + pl.AKHIRAN_HABIS: pl.COPY_HASIL_HABIS + " Ini transfer berikutnya.",
}
COPY_RINGKAS_TOLAK = "Tolak bukti…"
JUMLAH_DIGIT_UNIK = 3
COPY_BUKTI_DIHAPUS = "Berkas sudah dihapus sesuai retensi."
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk menyetujui atau menolak."
COPY_TIDAK_ADA_BUKTI = "Belum ada bukti."
COPY_TIDAK_ADA_KEPUTUSAN = "Belum ada keputusan."
COPY_BUKTI_TIDAK_TERSEDIA = "Berkas bukti tidak tersedia (sudah dihapus sesuai retensi atau tidak ditemukan)."
COPY_GALAT_KONFLIK = (
    "Pesanan ini tidak sedang menunggu verifikasi, sudah diputuskan, atau ada bukti baru sejak Anda membuka "
    "halaman verifikasi. Buka ulang halaman verifikasi; tidak ada yang diubah."
)
COPY_GALAT_ALASAN = alasan_tolak.COPY_GALAT_ALASAN
COPY_BERKAS_RUSAK = "Berkas bukti tidak bisa ditampilkan. Tidak ada yang diubah; periksa penyimpanan bukti."


def nama_unduhan(mime: str) -> str:
    """Nama berkas generik untuk Content-Disposition (tidak pernah nama dari klien)."""
    return "bukti-transfer" + _EKSTENSI[mime]


def _waktu(nilai: str) -> str:
    return e(L.tanggal(nilai + "Z"))


def _hidden(csrf: str, tinjauan: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(csrf), e(tinjauan)))


SANDI = ('<label>Sandi admin saat ini<input type="password" name="reauth" required '
         'autocomplete="current-password"></label>')
_SANDI = SANDI  # nama lama tetap dipakai modul pemanggil yang belum diubah
COPY_LABEL_SANDI_BUKTI = "Sandi admin (sekali, berlaku 15 menit)"
COPY_KETERANGAN_SANDI_BUKTI = ("Diisi sekali. Setelah Setujui atau Tolak, sandi berlaku 15 menit "
                              "untuk bukti berikutnya.")
# Kolom sandi form keputusan bukti (Peta). SANDI tetap apa adanya: modul lain memakainya untuk aksi tanpa jendela.
SANDI_BUKTI = ('<label>%s<input type="password" name="reauth" required autocomplete="current-password"></label>'
              '<p class="admin-meta">%s</p>' % (e(COPY_LABEL_SANDI_BUKTI), e(COPY_KETERANGAN_SANDI_BUKTI)))


COPY_SANDI_HABIS = ("Masa berlaku sandi 15 menit sudah habis. Centang dan pilihan Anda tidak hilang; "
                    "isi sandi lagi untuk melanjutkan.")


def kolom_sandi(teks_berlaku: str = "", *, habis: bool = False) -> str:
    """Kolom sandi form aksi rutin: teks jendela sah (sudah di-escape), atau kolom sandi biasa.

    habis = jendela yang tadi sah sudah lewat: spanduk amber di atas kolom sandi (centang dan pilihan tetap).
    """
    if teks_berlaku:
        return ('<p class="admin-meta admin-sandi-jendela" data-jendela="1">%s</p>' % e(teks_berlaku))
    if not habis:
        return SANDI
    return '<p class="admin-catatan" role="status">%s</p>%s' % (e(COPY_SANDI_HABIS), SANDI)


def _sandi_bukti(sandi: str) -> str:
    """Kolom sandi bukti: label 15 menit di setiap kolom biasa (juga di belakang spanduk); teks jendela dibiarkan."""
    return sandi.replace(SANDI, SANDI_BUKTI)


COPY_BANTU_SETUJUI = "Centang kecocokan nominal dan isi sandi admin untuk menyetujui."
COPY_BANTU_CEK = "Centang kecocokan nominal untuk menyetujui."
COPY_BANTU_SANDI = "Isi sandi admin untuk menyetujui."


def _bantu_setujui() -> str:
    """Teks bantu di bawah Setujui; skrip SKRIP_KUNCI_SETUJU menggantinya sesuai centang dan sandi."""
    return ('<p class="admin-meta" data-bantu-setujui data-cek-sandi="%s" data-cek="%s" data-sandi="%s">%s</p>'
            % (e(COPY_BANTU_SETUJUI), e(COPY_BANTU_CEK), e(COPY_BANTU_SANDI), e(COPY_BANTU_SETUJUI)))


def _form_setujui(token: Tuple[str, str], sandi: str = SANDI) -> str:
    """Form Setujui: field kiriman TIDAK berubah (csrf, tinjauan, reauth); centang wajib hanya di browser."""
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s'
            '<button class="admin-tombol" type="submit">Setujui transfer</button>%s</form>'
            % (RUTE_SETUJUI, e(COPY_KONFIRMASI_SETUJUI), _hidden(*token), _sandi_bukti(sandi), cek_nominal(),
               _bantu_setujui()))


def _form_tolak(token: Tuple[str, str], sandi: str = SANDI) -> str:
    """Tombol "Tolak bukti…" membuka form tolak. Form mulai tersembunyi; skrip kecil membukanya (tanpa jaringan)."""
    return ('<div class="admin-form-tolak"><button class="admin-tombol admin-tombol-sekunder" type="button" '
            'data-buka-tolak aria-expanded="false">%s</button>'
            '<form method="post" action="%s" data-konfirmasi="%s" hidden>%s'
            '%s%s'
            '<button class="admin-tombol admin-bahaya" type="submit">Tolak bukti</button></form></div>'
            % (e(COPY_RINGKAS_TOLAK), RUTE_TOLAK, e(COPY_KONFIRMASI_TOLAK), _hidden(*token),
               alasan_tolak.field_html(), _sandi_bukti(sandi)))


def nominal_sorot(nominal: int) -> str:
    """`Rp49.007` dengan tiga digit terakhir (kode unik) disorot; teks tetap terbaca utuh tanpa jeda."""
    teks = rupiah(nominal)
    awal, kode = teks[:-JUMLAH_DIGIT_UNIK], teks[-JUMLAH_DIGIT_UNIK:]
    return '%s<mark class="admin-digit-unik">%s</mark>' % (e(awal), e(kode))


def _pratinjau(bukti: Mapping) -> str:
    alamat = "%s?id=%d" % (RUTE_BUKTI, bukti["id"])
    if bukti["keadaan"] == "dihapus":
        return e(COPY_BUKTI_DIHAPUS)
    gambar = ('<img src="%s" alt="Bukti transfer nomor %d" class="admin-bukti-gambar">' % (alamat, bukti["id"])
              if bukti["mime"].startswith("image/") else "")
    return gambar + ('<p><a class="admin-tautan" href="%s" target="_blank" rel="noopener noreferrer">Buka</a> '
                     '<a class="admin-tautan" href="%s&amp;unduh=1">Unduh</a></p>' % (alamat, alamat))


# --- tata letak bersama tiga halaman verifikasi bukti (F3) -------------------------------------
# Rute Kotak masuk F2 dan detail tagihan F2 (sengaja literal: modul ini murni, tanpa impor pembaca DB).
RUTE_KOTAK_MASUK = "/admin/pesanan"
RUTE_TAGIHAN = RUTE + "/tagihan"
JUDUL_PERIKSA = "Periksa bukti"
JUDUL_JEJAK = "Kotak masuk"
COPY_JEJAK_BUKTI = "Bukti"
COPY_BUKTI_N = "Bukti %d"
COPY_BUKTI_BARU = "baru"
COPY_BUKTI_DITOLAK = "ditolak"
COPY_NOMINAL_JUDUL = "Nominal yang harus masuk"
COPY_JUDUL_KEPUTUSAN = "Keputusan"
COPY_CEK_NOMINAL = "Nominal di mutasi rekening sama persis, sampai 3 digit terakhir"
COPY_BUKA_PENUH = "Buka ukuran penuh"
COPY_UNDUH = "Unduh"
COPY_DETAIL_TAGIHAN = "Detail tagihan"
COPY_LEWAT = "lewat 24 jam"
COPY_LANJUT_BUKTI = "Lanjut ke bukti berikutnya (%d) ›"
COPY_TIDAK_ADA_LANJUT = "Tidak ada bukti lain yang menunggu."
COPY_HASIL_SETUJU = "Disetujui. Keputusan sudah dicatat dan tidak dapat dibatalkan."
COPY_HASIL_TOLAK = "Ditolak. Orang tua melihat alasannya dan dapat mengunggah ulang."
COPY_CATATAN_LAMA = "Ditolak %s: %s. Hanya untuk dibandingkan."
COPY_CATATAN_LAMA_TANPA_WAKTU = "Ditolak: %s. Hanya untuk dibandingkan."
COPY_CATATAN_LAMA_TANPA_ALASAN = "Bukti lama yang sudah diputuskan. Hanya untuk dibandingkan."
COPY_TANPA_BUKTI_BARU = "Belum ada bukti transfer yang bisa diperiksa."
COPY_KEMBALI_DAFTAR = "Kembali ke daftar menunggu verifikasi"


@dataclass(frozen=True)
class BuktiTampil:
    """Satu bukti di kolom kiri halaman verifikasi (tanpa berkas, sha256, atau nama berkas).

    `id` = id ledger sebagai teks (dipakai tautan `?bukti=`), `waktu` = waktu unggah UTC naif,
    `alamat` = rute pratinjau yang SUDAH divalidasi pemanggil (kosong = tidak bisa dibuka).
    """

    id: str
    waktu: str
    mime: str
    ukuran: int = 0
    keadaan: str = "menunggu"
    alamat: str = ""


def label_berkas(mime: str) -> str:
    """Jenis berkas versi UI ("JPEG"/"PNG"/"PDF"); mime asing tampil apa adanya."""
    return _LABEL_MIME.get(mime, mime or "Berkas")


def label_anak(nama: Optional[str], siswa_id) -> Optional[str]:
    """`nama (#id)` seperti daftar admin lain; tanpa nama = `Anak #id`; tanpa id = nama apa adanya/None."""
    if isinstance(siswa_id, int) and not isinstance(siswa_id, bool):
        return "%s (#%d)" % (nama, siswa_id) if nama else "Anak #%d" % siswa_id
    return nama or None


def umur_bukti(diunggah: Optional[str], sekarang: Optional[float]) -> Tuple[str, bool]:
    """(teks umur, lewat 24 jam) sejak bukti terakhir diunggah; tanpa waktu/epoch = ("—", False)."""
    if not diunggah or sekarang is None:
        return "—", False
    waktu = L.waktu(str(diunggah) + "Z")
    if waktu is None:
        return "—", False
    jam = max(0, int((sekarang - waktu.timestamp()) // 3600))
    if jam >= 24:
        return "%d hari" % (jam // 24), True
    if jam >= 1:
        return "%d jam" % jam, False
    return "baru saja", False


def tolak_terakhir(keputusan) -> Optional[Mapping]:
    """Keputusan tolak terakhir (dict `alasan`,`dibuat`) atau None; toleran pada data tanpa kunci itu."""
    hasil = None
    for k in keputusan or ():
        if k.get("keputusan") == "tolak":
            hasil = k
    return hasil


def cek_nominal() -> str:
    """Centang wajib di dalam form Setujui (validasi native browser; server tidak berubah).

    Tidak punya `name`, jadi tidak menambah field kiriman: form lama tetap diterima server apa adanya.
    """
    return ('<label class="admin-cek-nominal"><input type="checkbox" required> %s</label>'
            % e(COPY_CEK_NOMINAL))


def kartu_hasil(ditolak: Optional[bool]) -> str:
    """Hasil keputusan sebagai pengganti form setelah diputuskan; None = belum diputuskan (tanpa kartu)."""
    if ditolak is None:
        return ""
    nada = "bahaya" if ditolak else "baik"
    teks = COPY_HASIL_TOLAK if ditolak else COPY_HASIL_SETUJU
    return '<p class="admin-hasil-bukti admin-hasil-%s" role="status">%s</p>' % (nada, e(teks))


COPY_BERKAS_TIDAK_BISA = "Berkas bukti tidak bisa dibuka"
COPY_BERKAS_TIDAK_BISA_KALIMAT = ('Berkas tidak cocok dengan catatan unggahan. Jangan setujui; tolak dengan alasan '
                                  '"Bukti tidak terbaca" supaya orang tua mengunggah ulang.')


def _kartu_berkas_rusak() -> str:
    """Kartu galat bila berkas bukti hilang atau tidak cocok (keputusan Setujui disembunyikan pemanggil)."""
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>%s</h2><p>%s</p></section>'
            % (e(COPY_BERKAS_TIDAK_BISA), e(COPY_BERKAS_TIDAK_BISA_KALIMAT)))


def _isi_bukti(bukti: Optional[BuktiTampil], alt: str = "Bukti transfer", rusak: bool = False) -> str:
    """Gambar bukti (atau catatan PDF/terhapus/tidak tersedia/berkas rusak) untuk kolom bukti."""
    if rusak and bukti is not None:
        return _kartu_berkas_rusak()
    if bukti is None:
        return '<p class="admin-meta">%s</p>' % e(COPY_TANPA_BUKTI_BARU)
    if bukti.keadaan == "dihapus":
        return '<p class="admin-meta">%s</p>' % e(COPY_BUKTI_DIHAPUS)
    if not bukti.alamat:
        return '<p class="admin-meta">%s</p>' % e(COPY_BUKTI_TIDAK_TERSEDIA)
    if bukti.mime.startswith("image/"):
        return ('<a href="%s" target="_blank" rel="noopener noreferrer"><img src="%s" alt="%s" '
                'class="admin-bukti-utama-gambar"></a>' % (bukti.alamat, bukti.alamat, e(alt)))
    return '<p>%s</p><p><a class="admin-tombol admin-tombol-sekunder" href="%s&amp;unduh=1">%s</a></p>' % (
        e(COPY_BUKTI_PDF), bukti.alamat, e(COPY_UNDUH_PDF))


def _baris_aksi(bukti: Optional[BuktiTampil]) -> str:
    if bukti is None or bukti.keadaan == "dihapus" or not bukti.alamat:
        return ""
    ukuran = max(1, -(-int(bukti.ukuran or 0) // BYTE_PER_KB))
    if not bukti.mime.startswith("image/"):  # PDF selalu diunduh: tanpa "Buka ukuran penuh" yang menipu
        return ('<div class="admin-aksi-baca"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s&amp;unduh=1">%s</a>'
                '<span class="admin-meta">%s · %d KB · diunggah %s</span></div>'
                % (bukti.alamat, e(COPY_UNDUH_PDF), e(label_berkas(bukti.mime)), ukuran, _waktu(bukti.waktu)))
    return ('<div class="admin-aksi-baca">'
            '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
            '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s&amp;unduh=1">%s</a>'
            '<span class="admin-meta">%s · %d KB · diunggah %s</span></div>'
            % (bukti.alamat, e(COPY_BUKA_PENUH), bukti.alamat, e(COPY_UNDUH),
               e(label_berkas(bukti.mime)), ukuran, _waktu(bukti.waktu)))


def _catatan_dihapus(daftar: Sequence[BuktiTampil]) -> str:
    """Penanda bukti yang sudah ditandai dihapus retensi; dulu hilang bersama tabel bukti yang dibuang."""
    if not daftar:
        return ""
    teks = "; ".join("Bukti %s · %s" % (e(b.id), e(_LABEL_KEADAAN["dihapus"])) for b in daftar)
    return '<p class="admin-meta admin-bukti-dihapus">%s. %s</p>' % (teks, e(COPY_BUKTI_DIHAPUS))


def _tab_bukti(daftar: Sequence[BuktiTampil], dipilih: Optional[BuktiTampil], order_id: str,
               rute_verifikasi: str, ada_tolak: bool) -> str:
    """Tautan tab GET `?bukti=<id>` bila ada lebih dari satu bukti; terbaru di kiri.

    Bukti lama disebut "ditolak" bila ada keputusan tolak atau bukti itu sudah diputuskan (bukti baru hanya
    diunggah setelah penolakan); selain itu "baru".
    """
    if len(daftar) < 2:
        return ""
    jumlah = len(daftar)
    butir = []
    for nomor, b in reversed(list(enumerate(daftar, 1))):
        lama = nomor < jumlah
        ditolak = lama and (ada_tolak or b.keadaan == "diputuskan")
        status = COPY_BUKTI_DITOLAK if ditolak else COPY_BUKTI_BARU
        alamat = "%s?order=%s&bukti=%s" % (rute_verifikasi, order_id, b.id)
        butir.append(("%s · %s" % (COPY_BUKTI_N % nomor, status), alamat, b is dipilih))
    return admin_pola.tab_baris("Pilih bukti", butir)


def _catatan_lama(lihat_lama: bool, alasan_tolak: Optional[Mapping]) -> str:
    """Catatan pembanding di atas bukti lama; kosong bila yang dilihat bukti terbaru."""
    if not lihat_lama:
        return ""
    alasan = (alasan_tolak or {}).get("alasan")
    if not alasan:
        return '<p class="admin-catatan-tolak">%s</p>' % e(COPY_CATATAN_LAMA_TANPA_ALASAN)
    if (alasan_tolak or {}).get("dibuat"):
        teks = COPY_CATATAN_LAMA % (_waktu(alasan_tolak["dibuat"]), e(alasan))
    else:
        teks = COPY_CATATAN_LAMA_TANPA_WAKTU % e(alasan)
    return '<p class="admin-catatan-tolak" role="status">%s</p>' % teks


def _tautan_lanjut(lanjut: Optional[Tuple[str, int]]) -> str:
    if not lanjut:
        return '<p class="admin-meta">%s</p>' % e(COPY_TIDAK_ADA_LANJUT)
    jalur, jumlah = lanjut
    return '<p>%s</p>' % admin_pola.tombol_baris(COPY_LANJUT_BUKTI % max(1, int(jumlah)), jalur)


def remah_bukti(anak: Optional[str]) -> str:
    """Jejak halaman di atas judul: "Kotak masuk › Bukti · <anak>" (label ter-escape).

    Dipakai tiga halaman verifikasi (Peta, Latihan Harian, Paket Belajar); detail tagihan punya jalurnya sendiri.
    """
    label = COPY_JEJAK_BUKTI + (" · %s" % anak if anak else "")
    return admin_pola.jejak(((JUDUL_JEJAK, RUTE_KOTAK_MASUK), (label, None)))


def tata_letak(bukti: Sequence[BuktiTampil], *, order_id: str, rute_verifikasi: str,
               nominal: Optional[int], ringkasan_html: str = "", anak: Optional[str] = None,
               jenis_paket: str = "", terpilih=None, sekarang: Optional[float] = None,
               form_setujui: str = "", form_tolak: str = "", hasil_html: str = "",
               catatan_nominal_html: str = "", alasan_tolak: Optional[Mapping] = None,
               lanjut: Optional[Tuple[str, int]] = None, berkas_rusak: bool = False) -> str:
    """Tata letak bersama halaman verifikasi bukti (Peta, Latihan Harian, Paket Belajar); jejak di atas h1 terpisah.

    Urutan: kepala "Periksa bukti · <anak>" + "<jenis> <paket> · menunggu
    <umur>" (+ chip "lewat 24 jam"), ringkasan pemanggil, lalu dua kolom: bukti besar kiri (tab bukti lama, catatan
    penolakan pembanding) dan nominal + form keputusan kanan (sticky lewat CSS, tanpa JS). Bukti lama yang ditolak
    menyembunyikan form keputusan: keputusan hanya atas bukti terbaru yang dilihat admin (penegakan tetap di server).
    `form_setujui`/`form_tolak`/`hasil_html`/`catatan_nominal_html` sudah HTML aman dari pemanggil.
    """
    daftar = [b for b in bukti if b.keadaan != "dihapus" and b.alamat]
    dihapus = [b for b in bukti if b.keadaan == "dihapus"]
    terbaru = daftar[-1] if daftar else None
    dipilih = None
    if terpilih not in (None, ""):
        dipilih = next((b for b in daftar if str(b.id) == str(terpilih)), None)
    if dipilih is None:
        dipilih = terbaru
    lihat_lama = terbaru is not None and dipilih is not None and dipilih is not terbaru
    terakhir = terbaru.waktu if terbaru is not None else None
    umur, telat = umur_bukti(terakhir, sekarang)
    anak_label = " · %s" % e(anak) if anak else ""
    bagian = [p for p in (jenis_paket, ("menunggu %s" % umur) if terakhir else "") if p]
    chip = admin_pola.chip(COPY_LEWAT, "bahaya") if telat else ""
    kepala = ('<div class="admin-kepala-bukti"><h2>%s%s</h2><p class="admin-meta">%s%s</p></div>'
              % (e(JUDUL_PERIKSA), anak_label, e(" · ".join(bagian)) if bagian else "",
                 (" " + chip) if chip else ""))
    kiri = ('<section class="%s" aria-label="Bukti transfer">%s%s%s%s%s</section>'
            % ("admin-kartu admin-bukti-utama" if dipilih else "admin-kartu admin-bukti-kosong",
               _tab_bukti(daftar, dipilih, order_id, rute_verifikasi, alasan_tolak is not None),
               _catatan_dihapus(dihapus),
               _catatan_lama(lihat_lama, alasan_tolak), _isi_bukti(dipilih, rusak=berkas_rusak),
               "" if berkas_rusak else _baris_aksi(dipilih)))
    setujui = "" if berkas_rusak else form_setujui
    isian = "" if lihat_lama else (setujui + form_tolak)
    kanan = ('<section class="admin-kartu admin-keputusan-bukti" aria-label="Keputusan">'
             '<h2>%s</h2><p class="admin-meta">%s</p><p class="admin-nominal-besar">%s</p>%s%s%s%s'
             '%s</section>'
             % (e(COPY_JUDUL_KEPUTUSAN), e(COPY_NOMINAL_JUDUL), nominal_sorot(nominal) if nominal else "&mdash;",
                catatan_nominal_html, hasil_html, isian, _tautan_lanjut(lanjut),
                admin_pola.tombol_baris(COPY_DETAIL_TAGIHAN, "%s?kode=%s" % (RUTE_TAGIHAN, order_id))))
    return kepala + (ringkasan_html or "") + '<div class="admin-verif">%s%s</div>' % (kiri, kanan)


COPY_BUKTI_TERBARU = "Bukti terbaru"
COPY_BUKTI_TERBARU_CATATAN = "Cocokkan bukti ini dengan nominal di atas sebelum memutuskan. Semua bukti ada di tabel di bawah."
COPY_BUKTI_PDF = "Bukti berupa PDF. Unduh lalu buka berkasnya untuk memeriksa sebelum memutuskan."
COPY_UNDUH_PDF = "Unduh PDF"


def kartu_bukti_terbaru(alamat: Optional[str], mime: str, waktu_html: str, alt: str) -> str:
    """Kartu bukti besar (kontrak 4b93c07e) SEBELUM tabel bukti.

    Di lebar HP kolom Pratinjau ada di bagian tabel yang harus digeser; kartu ini memastikan bukti terlihat sebelum
    tombol Setujui. Sejak F3 halaman verifikasi memakai `tata_letak` (kolom bukti + tab), jadi helper ini hanya
    dipakai pemanggil lama; potongan markupnya sama (`_isi_bukti`/`_baris_aksi`). `alamat` = rute bukti yang sudah
    divalidasi pemanggil (None = tidak ada bukti yang bisa dibuka); `waktu_html` sudah di-escape (hasil `_waktu`).
    """
    if not alamat:
        return ""
    bukti = BuktiTampil("", "", mime, 0, "menunggu", alamat)
    return ('<section class="admin-kartu admin-bukti-utama" aria-label="%s"><h2>%s</h2>'
            '<p class="admin-meta">Diunggah %s</p>%s%s<p class="admin-meta">%s</p></section>'
            % (e(COPY_BUKTI_TERBARU), e(COPY_BUKTI_TERBARU), waktu_html, _isi_bukti(bukti, alt),
               _baris_aksi(bukti), e(COPY_BUKTI_TERBARU_CATATAN)))


def bukti_terbaru_map(daftar, rute: str, alt: str) -> str:
    """Kartu untuk bukti ber-id terbesar yang belum dihapus (bentuk Mapping: id, diunggah, mime, keadaan)."""
    hidup = [b for b in daftar if b["keadaan"] != "dihapus" and isinstance(b["id"], int)]
    if not hidup:
        return ""
    b = max(hidup, key=lambda x: x["id"])
    return kartu_bukti_terbaru("%s?id=%d" % (rute, b["id"]), b["mime"], _waktu(b["diunggah"]), "%s nomor %d" % (alt, b["id"]))


KEPALA_TABEL_BUKTI = ("No.", "Diunggah", "Jenis", "Ukuran", "Keadaan", "Pratinjau")


def _baris_bukti(bukti: Mapping) -> str:
    """Satu baris tabel bukti; `data-l` membuatnya jadi kartu di HP (`admin-tabel-kartu`)."""
    ukuran = max(1, -(-bukti["ukuran"] // BYTE_PER_KB))
    sel = (bukti["id"], _waktu(bukti["diunggah"]), e(_LABEL_MIME.get(bukti["mime"], bukti["mime"])),
           "%d KB" % ukuran, e(_LABEL_KEADAAN[bukti["keadaan"]]), _pratinjau(bukti))
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi)
                                    for label, isi in zip(KEPALA_TABEL_BUKTI, sel))


def _tabel(judul: str, kepala: Tuple[str, ...], baris: str, kosong: str, *, kartu: bool = False) -> str:
    th = "".join('<th scope="col">%s</th>' % k for k in kepala)
    isi = baris or '<tr><td colspan="%d" class="admin-kosong">%s</td></tr>' % (len(kepala), e(kosong))
    kelas = "admin-tabel admin-tabel-kartu" if kartu else "admin-tabel"
    return ('<section class="admin-kartu admin-kartu-tabel"><div class="admin-kartu-kepala"><h2>%s</h2></div>'
            '<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s"><table class="%s">'
            '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></section>'
            % (e(judul), e(judul), kelas, th, isi))


def _butir_riwayat(keputusan: Mapping) -> str:
    """Satu butir garis waktu: keputusan tebal, alasan bila ada, lalu waktu (mockup); tolak diberi tanda merah."""
    nada = "" if keputusan["keputusan"] == "setuju" else "merah"
    alasan = (" · %s" % e(keputusan["alasan"])) if keputusan.get("alasan") else ""
    label = _LABEL_KEPUTUSAN.get(keputusan["keputusan"], keputusan["keputusan"])
    return ('<li%s><span class="admin-titik"></span><span><strong>%s</strong>%s<br><span class="admin-meta">%s</span></span></li>'
            % (' class="admin-langkah-%s"' % nada if nada else "", e(label), alasan, _waktu(keputusan["dibuat"])))


def _riwayat(keputusan) -> str:
    """Riwayat keputusan sebagai garis waktu (mockup); kosong = satu kalimat, tanpa tabel."""
    if not keputusan:
        isi = '<p class="admin-meta">%s</p>' % e(COPY_TIDAK_ADA_KEPUTUSAN)
    else:
        isi = '<ol class="admin-perjalanan">%s</ol>' % "".join(_butir_riwayat(k) for k in reversed(tuple(keputusan)))
    return '<section class="admin-kartu" aria-label="Riwayat keputusan"><h2>Riwayat keputusan</h2>%s</section>' % isi


def _akun_ringkas(detail: Mapping) -> str:
    """Nama login pemesan bila sudah dibaca (`akun_nama`, diisi HTTP); tanpa itu hanya awalan id akun."""
    if detail.get("akun_nama"):
        return e(detail["akun_nama"])
    return '<code class="admin-id">%s</code>' % e(detail["akun"])


def _ringkasan(detail: Mapping) -> str:
    """Ringkasan order di bawah kepala halaman (nominal besar ada di kolom keputusan)."""
    status = detail["status"]
    badge = '<span class="admin-badge%s">%s</span>' % (KELAS_BADGE.get(status, ""), e(COPY_STATUS.get(status, status)))
    return ('<section class="admin-kartu"><h2>%s</h2>'
            '<p>Order %s · Akun %s · %s</p>'
            '<p><a class="admin-tautan" href="%s?status=menunggu">Kembali ke daftar menunggu verifikasi</a></p>'
            '</section>' % (e(JUDUL), L.referensi(detail["order_id"]), _akun_ringkas(detail), badge, RUTE))


def _form_keputusan(detail: Mapping, forms: Optional[Mapping], sandi: str = SANDI) -> str:
    """Dua form keputusan (tanpa bingkai kartu; kolom keputusan yang membungkusnya)."""
    if detail["status"] != STATUS_MENUNGGU or not forms:
        return ""
    return _form_setujui(forms["setujui"], sandi) + _form_tolak(forms["tolak"], sandi)


def _diputuskan(status: str) -> Optional[bool]:
    """True = disetujui, False = ditolak, None = belum diputuskan (status lain tanpa keputusan)."""
    if status == STATUS_MENUNGGU:
        return None
    if status == "ditolak":
        return True
    if status in ("sudah_dibayar", "perlu_diperiksa", "direfund"):
        return False
    return None


def daftar_bukti(detail: Mapping) -> Tuple[BuktiTampil, ...]:
    """Bukti detail peta sebagai `BuktiTampil` (id ledger bilangan bulat; bukti terhapus tanpa alamat)."""
    daftar = []
    for b in detail["bukti"]:
        if not isinstance(b.get("id"), int):
            continue
        alamat = "" if b["keadaan"] == "dihapus" else "%s?id=%d" % (RUTE_BUKTI, b["id"])
        daftar.append(BuktiTampil(str(b["id"]), b["diunggah"], b["mime"], b["ukuran"], b["keadaan"], alamat))
    return tuple(daftar)


def _banner_lanjut(lanjut: Optional[str]) -> str:
    if lanjut not in COPY_LANJUT:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_LANJUT[lanjut])


def halaman(detail: Mapping, forms: Optional[Mapping], *, baca_saja: bool = False,
            lanjut: Optional[str] = None, kembar: bool = False, sekarang: Optional[float] = None,
            nama_anak: Optional[Mapping[int, str]] = None, bukti_id: Optional[str] = None,
            bukti_berikut: Optional[Tuple[str, int]] = None, sandi: str = SANDI,
            berkas_rusak: bool = False) -> str:
    """Isi section detail. `forms` = {'setujui': (csrf, tinjauan), 'tolak': (csrf, tinjauan)} atau None.

    `lanjut` = kode hasil keputusan sebelumnya (tampil sebagai banner "transfer berikutnya") atau None.
    `kembar` = nominal yang sama juga dipegang tagihan produk lain (spanduk peringatan).
    `sekarang` = epoch untuk umur "menunggu"; `nama_anak` = peta siswa_id -> nama (tanpa kontak);
    `bukti_id` = `?bukti=` yang dipilih (None = bukti terbaru); `bukti_berikut` = (jalur, jumlah) item menunggu
    terlama berikutnya lintas jenis (sumber Kotak masuk F2).
    """
    sesi = '<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI) if baca_saja else ""
    anak = label_anak((nama_anak or {}).get(detail.get("siswa_id")), detail.get("siswa_id"))
    isian = bool(forms and detail["status"] == STATUS_MENUNGGU)
    # Kartu ringkasan lama dibuang (mockup: jejak + kepala + dua kolom). Tautan "Kembali" tetap ada
    # di bawah dua kolom supaya aksinya tidak hilang; tabel bukti bawah juga dibuang karena bukti sudah
    # tampil di kolom kiri (tab ?bukti= untuk bukti lama). Riwayat keputusan tetap SATU kali di bawah.
    kembali = '<p class="admin-aksi-baca"><a class="admin-tautan" href="%s?status=menunggu">%s</a></p>' % (
        RUTE, e(COPY_KEMBALI_DAFTAR))
    return (spanduk_nominal_kembar(kembar) + _banner_lanjut(lanjut)
            + tata_letak(daftar_bukti(detail), order_id=detail["order_id"], rute_verifikasi=RUTE_VERIFIKASI,
                         nominal=detail["nominal"], ringkasan_html="", anak=anak,
                         jenis_paket="Peta Kemampuan", terpilih=bukti_id, sekarang=sekarang,
                         form_setujui=_form_setujui(forms["setujui"], sandi) if isian else "",
                         form_tolak=_form_tolak(forms["tolak"], sandi) if isian else "",
                         hasil_html=kartu_hasil(_diputuskan(detail["status"])),
                         catatan_nominal_html='<p class="admin-meta">%s</p>' % e(COPY_CATATAN_NOMINAL),
                         alasan_tolak=tolak_terakhir(detail["keputusan"]), lanjut=bukti_berikut,
                         berkas_rusak=berkas_rusak)
            + kembali + sesi
            + _riwayat(detail["keputusan"]))


def halaman_bukti_tidak_tersedia() -> str:
    """Kartu ramah (status 404) untuk bukti terhapus, hilang, atau id tak dikenal."""
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>Bukti tidak tersedia</h2><p>%s</p></section>'
            % e(COPY_BUKTI_TIDAK_TERSEDIA))


def halaman_bukti_rusak() -> str:
    """Kartu jujur (status 503) bila berkas bukti tidak cocok dengan catatan atau tak bisa dibaca aman."""
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>Bukti tidak bisa ditampilkan</h2><p>%s</p>'
            '</section>' % e(COPY_BERKAS_RUSAK))
