"""Renderer murni halaman admin "Detail order" `/admin/pesanan/order?id=` (Fase C, dirapikan F2): tanpa I/O.

Sejak F2 halaman ini memakai kerangka "Detail tagihan" yang sama dengan `/admin/pesanan/tagihan` (pola layar 48):
jejak "Kotak masuk › Tagihan <kode>", kepala "Tagihan · <anak>" + chip status, lalu Ringkasan, Bukti, dan Perjalanan.
Tindakan yang tidak bisa dibatalkan (catat uang kembali) pindah ke `admin_pola.zona_bahaya`; form, token, dan handler-nya
tidak berubah (csrf + tinjauan terikat aksi dan sesi + sandi ulang, hanya untuk sesi berkuki).

Data hanya proyeksi minimal dari `pesanan_admin_order.detail_order` + daftar bukti `pesanan_admin_transfer.detail`:
tanpa kontak, nama berkas, sha256, transaksi_id, atau payload. Semua nilai dinamis di-escape; waktu ledger (UTC naif)
ditampilkan dalam WIB.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple

import admin_labels as L
import admin_pesanan_cek_pages as cek_pages
import admin_pesanan_pages as ui
import admin_pola
import admin_tagihan_pages as tp
import pesanan_admin_order as po
import purna
from admin_komponen import e
import admin_verifikasi_pages
import kontrol_pil
import pesanan_refund_alasan as refund_alasan
from admin_verifikasi_pages import nominal_sorot
from pesanan_dasar import STATUS_DIREFUND
from pesanan_transfer_pages import rupiah

JUDUL = "Tagihan"
SUBJUDUL = "Ringkasan, bukti, dan perjalanan satu tagihan. Tanpa kontak dan tanpa nama berkas."
PRODUK = "Peta Kemampuan"
COPY_KEMBALI = "← Kotak masuk"
COPY_LIHAT_BUKTI = "Lihat bukti transfer"
COPY_CARA = {po.CARA_TRANSFER: "Transfer rekening", po.CARA_QRIS: "QRIS (penyedia pembayaran)"}
COPY_LANGKAH = {
    po.LANGKAH_DIBUAT: "Order dibuat",
    po.LANGKAH_BUKTI: "Bukti transfer diunggah",
    po.LANGKAH_SETUJU: "Transfer disetujui",
    po.LANGKAH_TOLAK: "Bukti ditolak",
    po.LANGKAH_LUNAS: "Pembayaran dikonfirmasi penyedia",
    po.LANGKAH_PERLU_DIPERIKSA: "Pembayaran perlu diperiksa",
    po.LANGKAH_REFUND: "Uang kembali dicatat",
    po.LANGKAH_KEDALUWARSA: "Waktu bayar habis",
}
COPY_DUA_JALUR = "Dibayar lewat dua jalur — cek refund"
COPY_BUKTI_DIPAKAI_ULANG = (
    "Bukti dengan berkas identik juga muncul di %d order lain. Cocokkan dengan mutasi bank sebelum menyetujui."
)
COPY_RINGKAS_PERIKSA = "Periksa status ke penyedia pembayaran"
COPY_PERIKSA_JELAS = (
    "Tanyakan status order ini ke penyedia pembayaran; status pesanan mengikuti jawabannya. "
    "Hanya berguna untuk pembayaran QRIS."
)
COPY_PERIKSA_GERBANG = "Pembayaran sedang ditutup, jadi pemeriksaan ke penyedia pembayaran tidak tersedia."
COPY_PERIKSA_TIDAK_PERLU = (
    "Pemeriksaan hanya untuk order yang belum dibayar atau sudah kedaluwarsa. Status order ini tidak perlu diperiksa."
)
COPY_TOMBOL_PERIKSA = "Periksa status"
COPY_RINGKAS_REFUND = "Pengembalian dana"
COPY_KEBIJAKAN_REFUND = (
    "Peta Kemampuan tidak ada uang kembali otomatis. Catat hanya untuk pengecualian "
    "yang diputuskan tim. Aplikasi hanya mencatat; dana dikembalikan manual lewat rekening."
)
COPY_KEBIJAKAN_REFUND_LOMBA = (
    "Paket Lomba tidak ada uang kembali otomatis. Catat hanya untuk pengecualian yang diputuskan tim. Mode Lomba anak "
    "langsung berhenti saat dicatat; riwayat latihannya tetap. Dana dikembalikan manual lewat rekening."
)
COPY_KONFIRMASI_REFUND_LOMBA = (
    "Catat uang kembali untuk Paket Lomba ini? Mode Lomba anak berhenti saat ini juga, riwayat latihannya tetap. "
    "Aplikasi tidak mengembalikan dana; catatan ini ber-audit dan tidak dapat dibatalkan."
)
COPY_TOMBOL_REFUND = "Catat pengembalian"
# Latihan Harian (5 Des 2026): akses anak berhenti saat refund dicatat, penuh maupun sebagian.
COPY_KEBIJAKAN_REFUND_HARIAN = (
    "Langganan Latihan Harian tidak ada uang kembali otomatis. Catat hanya untuk pengecualian yang diputuskan tim. "
    "Akses Latihan Harian anak langsung berhenti saat dicatat. Aplikasi hanya mencatat; dana dikembalikan manual lewat rekening."
)
COPY_KONFIRMASI_REFUND_HARIAN = (
    "Catat uang kembali untuk langganan ini? Akses Latihan Harian anak berhenti saat ini juga. Aplikasi tidak "
    "mengembalikan dana; catatan ini ber-audit dan tidak dapat dibatalkan."
)
# Paket Belajar (kelas, 5 Des 2026, disederhanakan): refund hanya catatan uang; paket dan jadwal tidak diubah otomatis.
COPY_KEBIJAKAN_REFUND_KELAS = (
    "Paket Belajar tidak ada uang kembali otomatis. Catat hanya untuk pengecualian yang diputuskan tim. "
    "Catatan ini hanya mencatat uang kembali: paket, akses, jadwal, kursi, dan honor tidak berubah. Bila paket perlu "
    "dihentikan, lepas kursi atau slot dan batalkan pertemuan lewat menu Jadwal. Dana dikembalikan manual lewat rekening."
)
COPY_KONFIRMASI_REFUND_KELAS = (
    "Catat uang kembali untuk paket ini? Hanya uang yang dicatat: paket, akses, jadwal, kursi, dan honor tidak "
    "berubah (atur sendiri lewat menu Jadwal bila perlu). Aplikasi tidak mengembalikan dana; catatan ini ber-audit "
    "dan tidak dapat dibatalkan."
)
COPY_KONFIRMASI_REFUND = (
    "Catat uang kembali untuk order ini? Aplikasi tidak mengembalikan dana; catatan ini ber-audit "
    "dan tidak dapat dibatalkan."
)
COPY_SATU_CATATAN = "Satu order hanya bisa punya satu catatan uang kembali."
COPY_PERINGATAN_DEPOSIT = (
    "Deposit dari order ini sedang dipotongkan di tagihan kelas yang masih terbuka; bila direfund, tagihan itu tidak "
    "bisa disetujui.")
# K1b (5 Des 2026): nominal sebagian dan centang "uang sudah saya transfer balik" wajib (server juga memeriksa).
COPY_LABEL_NOMINAL = "Nominal dikembalikan (Rp, tanpa titik)"
COPY_PETUNJUK_NOMINAL = "Boleh sebagian, paling banyak %s."
COPY_PETUNJUK_KODE_UNIK = (
    "Boleh sebagian, paling banyak %s (tagihan). Orang tua mentransfer %s termasuk kode unik; "
    "selisihnya dikembalikan di luar aplikasi bila perlu."
)
COPY_LABEL_TRANSFER_BALIK = "Uang sudah saya transfer balik ke rekening orang tua"
COPY_GALAT_TRANSFER_BALIK = 'Centang "Uang sudah saya transfer balik" dulu. Tidak ada yang diubah.'
COPY_GALAT_NOMINAL = (
    "Nominal uang kembali tidak sah: isi angka bulat tanpa titik atau koma, dari 1 sampai jumlah tagihan. "
    "Tidak ada yang diubah.")
COPY_NOMINAL_BELUM_AKTIF = "Refund sebagian belum aktif; catat refund penuh atau hubungi pengelola teknis."
COPY_DIKEMBALIKAN_SEBAGIAN = "Dikembalikan %s (sebagian)"
COPY_DIKEMBALIKAN_PENUH = "Dikembalikan penuh"
COPY_LABEL_URAIAN_KEMBALI = "Uang kembali"
COPY_PERIKSA_TAGIHAN = "Periksa bukti"
# Status Peta yang masih menunggu keputusan admin (`pesanan_dasar.STATUS_MENUNGGU_VERIFIKASI`).
STATUS_MENUNGGU = "menunggu_verifikasi"
# Enum `catatan_kode` yang diterima server tidak berubah. `kebijakan` (pengecualian yang diputuskan tim,
# mis. laporan terlambat) menjadi pilihan pertama (bawaan <select>).
URUTAN_ALASAN_REFUND = ("kebijakan", "kesalahan_sistem", "permintaan_pembeli", "lainnya")
COPY_ALASAN_REFUND = {
    "kebijakan": "Laporan terlambat (pengecualian kebijakan)",
    "kesalahan_sistem": "Kesalahan sistem",
    "permintaan_pembeli": "Permintaan keluarga",
    "lainnya": "Lainnya",
}
# K5b: alasan tulis sendiri saat "Lainnya" (aturan di `pesanan_refund_alasan`; tampil hanya di admin).
COPY_LABEL_ALASAN_TEKS = "Tulis alasan (wajib bila memilih Lainnya)"
COPY_PETUNJUK_ALASAN_TEKS = ("%d–%d karakter. Jangan tulis nama anak atau orang tua, email, atau nomor HP: "
                             "catatan ini tersimpan permanen dan tidak bisa dihapus." % (
                                 refund_alasan.TEKS_MIN, refund_alasan.TEKS_MAKS))
COPY_GALAT_ALASAN_REFUND = (
    "Alasan uang kembali tidak sah: pilih Lainnya bila menulis alasan sendiri, isi %d–%d karakter, "
    "tanpa email atau nomor HP. Tidak ada yang diubah." % (refund_alasan.TEKS_MIN, refund_alasan.TEKS_MAKS))
COPY_ALASAN_TERCATAT = "Alasan uang kembali: %s"
COPY_TANPA_KETERANGAN = "tanpa keterangan"

COPY_JUDUL_PURNA = "Voucher dan laporan"
COPY_PURNA_BELUM = "Voucher dan laporan belum dipasang di database ini."
COPY_VOUCHER = {
    purna.VOUCHER_AKTIF: "Aktif",
    purna.VOUCHER_BELUM_LUNAS: "Belum aktif (order belum lunas)",
    purna.VOUCHER_DIPAKAI: "Sudah dipakai",
    purna.VOUCHER_KEDALUWARSA: "Kedaluwarsa",
    purna.VOUCHER_BATAL: "Dibatalkan (order direfund)",
    purna.VOUCHER_DITAHAN: "Ditahan (pembayaran perlu diperiksa)",
}
COPY_LAPORAN_BELUM = "Belum terbit"
COPY_LAPORAN_SUDAH = "Sudah terbit"
COPY_LAPORAN_TERLAMBAT = "Terlambat sejak %s"
COPY_TOMBOL_VOUCHER = "Catat voucher dipakai"
COPY_KONFIRMASI_VOUCHER = "Voucher ditandai sudah dipakai dan order ini tidak bisa direfund lagi. Tidak bisa dibatalkan."
COPY_DITAHAN = (
    "Pembayaran order ini perlu diperiksa, jadi voucher dan laporan terbit ditahan sampai statusnya normal. "
    "Catat uang kembali tetap bisa dilakukan."
)
COPY_REFUND_VOUCHER_DIPAKAI = "Voucher sudah dipakai; refund tidak tersedia."
# Enum `catatan_kode` pemakaian voucher (sama dengan `schema_purna.CATATAN_PAKAI`).
URUTAN_ALASAN_VOUCHER = ("kelas", "lainnya")
COPY_ALASAN_VOUCHER = {"kelas": "Dipakai untuk kelas", "lainnya": "Lainnya"}

_SANDI = ('<label>Sandi admin saat ini<input type="password" name="reauth" required '
          'autocomplete="current-password"></label>')


def _waktu(nilai: str) -> str:
    return e(L.tanggal(nilai + "Z"))


def _hidden(csrf: str, tinjauan: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(csrf), e(tinjauan)))


def _form_periksa(token: Tuple[str, str]) -> str:
    return ('<form method="post" action="%s">%s%s<button class="admin-tombol admin-tombol-sekunder" '
            'type="submit">%s</button></form>' % (ui.RUTE_PERIKSA, _hidden(*token), _SANDI, e(COPY_TOMBOL_PERIKSA)))


def _form_refund(token: Tuple[str, str], tagihan: int, transfer: Optional[int] = None, *,
                 konfirmasi: str = COPY_KONFIRMASI_REFUND) -> str:
    # K5a (4 Des 2026): wajib pilih, tanpa pilihan awal; server tetap menolak kode kosong/di luar enum.
    alasan = kontrol_pil.kartu_radio(
        "catatan_kode", [(k, COPY_ALASAN_REFUND[k], "") for k in URUTAN_ALASAN_REFUND],
        legend="Alasan", required=True, tanpa_pilihan_awal=True)
    # Batal sebaris dengan submit (mockup): tautan halaman yang sama, bukan tombol, jadi tidak mengirim form.
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s%s%s%s'
            '<div class="admin-aksi-baca"><button class="admin-tombol admin-bahaya" type="submit">%s</button>'
            '<a class="admin-tombol admin-tombol-sekunder" href="">%s</a></div></form>'
            % (ui.RUTE_REFUND, e(konfirmasi), _hidden(*token), alasan, _alasan_teks(),
               _isian_nominal(tagihan, transfer), _cek_transfer_balik(), _SANDI, e(COPY_TOMBOL_REFUND),
               e(COPY_BATAL_REFUND)))


def _petunjuk_nominal(tagihan: int, transfer: Optional[int]) -> str:
    """Batas tetap tagihan; bila transfer memuat kode unik (beda dari tagihan), sebut jumlah yang ditransfer."""
    if transfer is None or transfer == tagihan:
        return COPY_PETUNJUK_NOMINAL % rupiah(tagihan)
    return COPY_PETUNJUK_KODE_UNIK % (rupiah(tagihan), rupiah(transfer))


def _isian_nominal(tagihan: int, transfer: Optional[int] = None) -> str:
    """Nominal uang kembali (K1b): bawaan = tagihan (refund penuh), boleh diturunkan (sebagian). Server tetap memeriksa."""
    return ('<div class="refund-nominal"><label for="refund-nominal">%s</label>'
            '<input id="refund-nominal" name="nominal" type="text" inputmode="numeric" pattern="[0-9]+" required '
            'value="%d" aria-describedby="refund-nominal-petunjuk">'
            '<p class="admin-meta" id="refund-nominal-petunjuk">%s</p></div>'
            % (e(COPY_LABEL_NOMINAL), tagihan, e(_petunjuk_nominal(tagihan, transfer))))


def _cek_transfer_balik() -> str:
    """Centang wajib. Tanpa JS, `required` menahan kirim di peramban; server tetap menolak tanpa centang."""
    return ('<label><input type="checkbox" name="transfer_balik" value="1" required> %s</label>'
            % e(COPY_LABEL_TRANSFER_BALIK))


def baris_uang_kembali(status: Optional[str], nominal: Optional[int]) -> tuple:
    """Baris "Uang kembali" hanya untuk order yang sudah direfund: sebagian bila nominalnya tercatat.

    Satu sumber untuk Detail order dan Detail tagihan; `status` harus status mentah (`direfund`).
    """
    if status != STATUS_DIREFUND:
        return ()
    teks = COPY_DIKEMBALIKAN_SEBAGIAN % rupiah(nominal) if nominal else COPY_DIKEMBALIKAN_PENUH
    return ((COPY_LABEL_URAIAN_KEMBALI, e(teks)),)


def _alasan_teks() -> str:
    """Isian alasan tulis sendiri (K5b). Tampil lewat CSS `:has()` saat Lainnya dipilih; tanpa dukungan `:has()`
    selalu tampil. Isian kosong bersama kode lain sah di server; wajib-isi ditegakkan server untuk Lainnya."""
    return ('<div class="refund-teks"><label for="refund-keterangan">%s</label>'
            '<textarea id="refund-keterangan" name="keterangan" rows="2" maxlength="%d" '
            'aria-describedby="refund-keterangan-petunjuk"></textarea>'
            '<p class="admin-meta" id="refund-keterangan-petunjuk">%s</p></div>'
            % (e(COPY_LABEL_ALASAN_TEKS), refund_alasan.TEKS_MAKS, e(COPY_PETUNJUK_ALASAN_TEKS)))


def _form_voucher(token: Tuple[str, str]) -> str:
    dipakai = kontrol_pil.pil(
        "catatan_kode", [(k, COPY_ALASAN_VOUCHER[k]) for k in URUTAN_ALASAN_VOUCHER],
        URUTAN_ALASAN_VOUCHER[0], legend="Dipakai untuk", required=True)
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s'
            '<button class="admin-tombol admin-bahaya-garis" type="submit">%s</button></form>'
            % (ui.RUTE_VOUCHER, e(COPY_KONFIRMASI_VOUCHER), _hidden(*token), dipakai, _SANDI, e(COPY_TOMBOL_VOUCHER)))


def _baris_rincian(label: str, nilai: str) -> str:
    return "<div><dt>%s</dt><dd>%s</dd></div>" % (e(label), nilai)


def _akun_html(detail: Mapping) -> str:
    """Nama login pemesan bila terbaca; id singkat hanya bila nama tidak ada (akun dihapus/tak terbaca)."""
    return (e(detail["akun_nama"]) if detail.get("akun_nama")
            else '<code class="admin-id">%s</code>' % e(detail["akun"]))


def _ringkasan(detail: Mapping, nama_anak: Optional[str] = None, siswa_id=None) -> str:
    """Bagian Ringkasan kerangka Detail tagihan: anak, produk, akun, nominal persis, status, waktu, kode."""
    status = detail["status"]
    badge = '<span class="admin-badge%s">%s</span>' % (
        ui.KELAS_BADGE.get(status, ""), e(ui.COPY_STATUS.get(status, status)))
    nominal = nominal_sorot(detail["nominal"]) if detail["nominal"] else "—"
    pasangan = (
        ("Anak", e(tp.label_anak(nama_anak, siswa_id))),
        ("Produk", e(PRODUK)),
        ("Akun", _akun_html(detail)),
        ("Nominal transfer", "<strong>%s</strong>" % nominal),
        ("Dibayar lewat", e(COPY_CARA.get(detail["cara"], COPY_CARA[po.CARA_QRIS]))),
        ("Status", badge),
        ("Dibuat", _waktu(detail["dibuat"])),
        ("Batas bayar", _waktu(detail["kedaluwarsa"])),
        ("Kode tagihan", tp.id_tagihan(detail["order_id"])),
    ) + baris_uang_kembali(detail["status"], detail.get("refund_nominal"))
    return tp.ringkasan(pasangan)


def _bukti(detail: Mapping) -> str:
    """Bagian Bukti: daftar bukti transfer (dari `pesanan_admin_transfer.detail`) + tautan Buka.

    Kunci `bukti` tidak wajib: pemanggil lama tanpa daftar bukti menampilkan keadaan kosong yang jujur.
    """
    daftar = tuple({"nomor": nomor, "waktu": b.get("diunggah"), "mime": b.get("mime"),
                    "ukuran": b.get("ukuran"), "keadaan": b.get("keadaan") or "menunggu",
                    "jalur": "%s?id=%s" % (admin_verifikasi_pages.RUTE_BUKTI, b.get("id"))}
                   for nomor, b in enumerate(detail.get("bukti") or (), 1))
    return tp.bukti(daftar)


def _status_laporan(pur: Mapping) -> str:
    if pur["terlambat"]:
        return COPY_LAPORAN_TERLAMBAT % _waktu(pur["batas_pilihan"])
    if pur["terbit"] is not None:
        return e(COPY_LAPORAN_SUDAH)
    return e(COPY_LAPORAN_BELUM) if pur["lunas"] else "—"


def _tanggal_atau_strip(nilai) -> str:
    return "—" if nilai is None else _waktu(nilai)


def _rincian_purna(pur: Mapping) -> str:
    return "".join((
        _baris_rincian("Kode voucher", '<code class="admin-id">%s</code>' % e(pur["kode"])),
        _baris_rincian("Status voucher", e(COPY_VOUCHER.get(pur["voucher"], pur["voucher"]))),
        _baris_rincian("Berlaku hingga", _tanggal_atau_strip(pur["berlaku_hingga"])),
        _baris_rincian("Janji terbit", _tanggal_atau_strip(pur["janji_terbit"])),
        _baris_rincian("Status laporan", _status_laporan(pur)),
        _baris_rincian("Waktu terbit", _tanggal_atau_strip(pur["terbit"]))))


def _kartu_purna(detail: Mapping, gerbang_terbuka: bool, forms: Mapping) -> str:
    """Kartu "Voucher dan laporan": keadaan purna + form voucher sesuai `ui.aksi_tersedia` dan token."""
    pur = detail.get("purna") or {}
    kepala = "<h2>%s</h2>" % e(COPY_JUDUL_PURNA)
    if not pur.get("terpasang"):
        return '<section class="admin-kartu">%s<p class="admin-meta">%s</p></section>' % (kepala, e(COPY_PURNA_BELUM))
    tersedia = ui.aksi_tersedia(detail, gerbang_terbuka)
    form = ""
    if ui.AKSI_VOUCHER in tersedia and ui.AKSI_VOUCHER in forms:
        form += _form_voucher(forms[ui.AKSI_VOUCHER])
    catatan = '<p class="admin-meta">%s</p>' % e(COPY_DITAHAN) if pur.get("ditahan") else ""
    return '<section class="admin-kartu">%s<dl class="admin-order-rincian">%s</dl>%s%s</section>' % (
        kepala, _rincian_purna(pur), catatan, form)


def _kartu_cek(detail: Mapping) -> str:
    """Kartu "Data cek untuk laporan" hanya bila pemanggil menyertakan kunci `cek` (order lunas); None = tidak terbaca."""
    return cek_pages.kartu(detail["cek"]) if "cek" in detail else ""


def _peringatan(detail: Mapping) -> str:
    """Penanda admin: dua jalur bayar dan bukti yang dipakai ulang (hanya jumlah order lain, tanpa id)."""
    teks = []
    if detail.get("dua_jalur"):
        teks.append(COPY_DUA_JALUR)
    if detail.get("bukti_dipakai_ulang"):
        teks.append(COPY_BUKTI_DIPAKAI_ULANG % detail["bukti_dipakai_ulang"])
    return "".join('<p class="admin-kartu admin-catatan" role="note">%s</p>' % e(t) for t in teks)


def _langkah(langkah: Mapping) -> str:
    label = COPY_LANGKAH.get(langkah["kode"], langkah["kode"])
    banyak = langkah["kode"] == po.LANGKAH_BUKTI and langkah["jumlah"] > 1
    jumlah = " (%d berkas)" % langkah["jumlah"] if banyak else ""
    return '<li><span class="admin-titik"></span><span>%s%s<br><span class="admin-meta">%s</span></span></li>' % (
        e(label), e(jumlah), _waktu(langkah["waktu"]))


def _perjalanan(detail: Mapping) -> str:
    tautan = ""
    if detail["jumlah_bukti"]:
        tautan = '<p><a class="admin-tautan" href="%s?order=%s">%s</a></p>' % (
            ui.RUTE_VERIFIKASI, e(detail["order_id"]), e(COPY_LIHAT_BUKTI))
    return ('<section class="admin-kartu"><h2>Perjalanan order</h2><ol class="admin-perjalanan">%s</ol>%s%s</section>'
            % ("".join(_langkah(x) for x in detail["langkah"]), _alasan_tercatat(detail), tautan))


def _alasan_tercatat(detail: Mapping) -> str:
    """Alasan refund yang tercatat (kode + teks tulis sendiri bila ada); kosong bila belum direfund."""
    alasan = detail.get("refund_alasan")
    if not alasan:
        return ""
    label = COPY_ALASAN_REFUND.get(alasan["kode"], alasan["kode"])
    if alasan["kode"] == refund_alasan.KODE_TEKS:
        label += " — " + (alasan.get("teks") or COPY_TANPA_KETERANGAN)
    return '<p class="admin-meta refund-alasan-tercatat">%s</p>' % e(COPY_ALASAN_TERCATAT % label)


def _lipat(ringkas: str, isi: str) -> str:
    return ('<details class="admin-kartu admin-lipat"><summary>%s</summary>'
            '<div class="admin-lipat-isi">%s</div></details>' % (e(ringkas), isi))


def _penjelasan_periksa(detail: Mapping, gerbang_terbuka: bool, tersedia: bool) -> str:
    if tersedia:
        return COPY_PERIKSA_JELAS
    if not gerbang_terbuka and detail["status"] in ui.STATUS_PERIKSA:
        return COPY_PERIKSA_GERBANG
    return COPY_PERIKSA_TIDAK_PERLU


def _periksa(detail: Mapping, gerbang_terbuka: bool, forms: Mapping) -> str:
    tersedia = ui.AKSI_PERIKSA in ui.aksi_tersedia(detail, gerbang_terbuka)
    form = _form_periksa(forms[ui.AKSI_PERIKSA]) if tersedia and ui.AKSI_PERIKSA in forms else ""
    teks = _penjelasan_periksa(detail, gerbang_terbuka, tersedia)
    return _lipat(COPY_RINGKAS_PERIKSA, "<p>%s</p>%s" % (e(teks), form))


def _catatan(teks: str) -> str:
    return '<p class="admin-kartu admin-catatan" role="note">%s</p>' % e(teks)


def _refund(detail: Mapping, gerbang_terbuka: bool, forms: Mapping) -> str:
    """Zona bahaya "Pengembalian dana": hanya untuk order yang boleh dicatat uang kembalinya.

    Voucher sudah dipakai = catatan pengganti (penegakan sebenarnya di domain). Form dan handler tidak berubah.
    """
    pur = detail.get("purna") or {}
    if ui.AKSI_REFUND not in ui.aksi_tersedia(detail, gerbang_terbuka):
        return _catatan(COPY_REFUND_VOUCHER_DIPAKAI) if pur.get("dipakai") else ""
    form = form_refund(forms[ui.AKSI_REFUND], detail["rupiah"], detail.get("nominal")) if ui.AKSI_REFUND in forms else ""
    return zona_refund(form, catatan=peringatan_deposit(detail))


def peringatan_deposit(detail: Mapping) -> str:
    """Peringatan (bukan penghalang) bila deposit order Peta ini sedang dipotongkan di tagihan kelas terbuka."""
    return _catatan(COPY_PERINGATAN_DEPOSIT) if detail.get("deposit_dipotongkan") else ""


def form_refund(token: Tuple[str, str], tagihan: int, transfer: Optional[int] = None, *,
                 konfirmasi: str = COPY_KONFIRMASI_REFUND) -> str:
    """Form "Catat uang kembali" (token final admin); dipakai halaman Detail order dan Detail tagihan."""
    return _form_refund(token, tagihan, transfer, konfirmasi=konfirmasi)


COPY_BUKA_REFUND = "Catat pengembalian dana…"
COPY_BATAL_REFUND = "Batal"


def _lipatan_refund(form_html: str) -> str:
    """Form refund terlipat di balik tombol "Catat pengembalian dana…" (tanpa JavaScript).

    Batal ada di dalam form (sebaris dengan submit, _form_refund): tautan href kosong memuat ulang halaman dengan
    lipatan tertutup. Isi form tidak berubah: field kiriman dan centang wajib tetap seperti _form_refund.
    """
    return ('<details class="admin-lipatan-refund"><summary class="admin-tombol admin-bahaya-garis">%s</summary>'
            '%s</details>' % (e(COPY_BUKA_REFUND), form_html))


def zona_refund(form_html: str = "", *, kebijakan: str = COPY_KEBIJAKAN_REFUND, catatan: str = "") -> str:
    """Zona bahaya pengembalian dana untuk kerangka Detail tagihan (kartu merah terpisah, pola layar 49/50).

    `catatan` = HTML jadi (sudah di-escape) yang tampil di atas form, mis. :func:`peringatan_deposit`.
    """
    isi = ('<p>%s</p>%s%s<p class="admin-meta">%s</p>'
           % (e(kebijakan), catatan, _lipatan_refund(form_html) if form_html else "", e(COPY_SATU_CATATAN)))
    return admin_pola.zona_bahaya(COPY_RINGKAS_REFUND, isi)


def _aksi_periksa(detail: Mapping) -> str:
    """Tombol "Periksa" di kepala tagihan bila masih menunggu verifikasi (rute verifikasi yang sudah ada)."""
    if detail["status"] != STATUS_MENUNGGU:
        return ""
    return ('<a class="admin-tombol" href="%s?order=%s">%s</a>'
            % (ui.RUTE_VERIFIKASI, e(detail["order_id"]), e(COPY_PERIKSA_TAGIHAN)))


def halaman(detail: Mapping, *, gerbang_terbuka: bool, forms: Optional[Mapping] = None,
            hasil: Optional[str] = None, baca_saja: bool = False,
            nama_anak: Optional[str] = None, siswa_id=None) -> str:
    """Isi section Detail tagihan Peta. `forms` = {aksi: (csrf, tinjauan)} hanya untuk aksi yang tampil.

    `hasil` = kode hasil aksi sebelumnya (banner) atau None; `baca_saja` = sesi bukan kuki (tanpa tombol);
    `nama_anak`/`siswa_id` = label anak "nama (#id)" dari lapisan HTTP (tanpa kontak).
    """
    token = forms or {}
    return (tp.jejak()
            + tp.kepala(nama_anak, siswa_id, detail["status"],
                        ui.COPY_STATUS.get(detail["status"], detail["status"]), _aksi_periksa(detail))
            + _banner_form(baca_saja)
            + _umpan(hasil)
            + _peringatan(detail) + _kembali()
            + _ringkasan(detail, nama_anak, siswa_id)
            + _kartu_purna(detail, gerbang_terbuka, token) + _kartu_cek(detail)
            + _bukti(detail)
            + _perjalanan(detail)
            + _periksa(detail, gerbang_terbuka, token) + _refund(detail, gerbang_terbuka, token))


def _banner_form(baca_saja: bool) -> str:
    return '<p class="admin-meta">%s</p>' % e(ui.COPY_TANPA_SESI) if baca_saja else ""


def _umpan(hasil: Optional[str]) -> str:
    return ui.umpan_balik(hasil if hasil in ui.KODE_HASIL_DETAIL else None)


def _kembali() -> str:
    return '<p><a class="admin-tautan" href="%s">%s</a></p>' % (ui.RUTE, e(COPY_KEMBALI))
