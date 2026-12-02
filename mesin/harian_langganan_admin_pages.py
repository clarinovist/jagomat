"""Renderer murni halaman admin langganan Latihan Harian: antrean bukti menunggu dan detail verifikasi (tanpa I/O).

Tanpa kontak, id akun, nama berkas, atau sha256; nominal disorot persis (harga paket + kode unik). Nama anak
(`nama (#id)`, fallback `Anak #id`) ikut di antrean dan detail sesuai keputusan Pemilik 1 Des 2026, dari peta
`nama_anak` yang disiapkan lapisan HTTP; tanpa nomor WhatsApp atau email.
Form Setujui/Tolak hanya untuk status menunggu dan sesi berkuki; sandi admin diminta tiap aksi (token tinjauan terikat
ke order dan bukti terakhir yang dilihat). Memakai ulang potongan renderer verifikasi transfer (tabel, sorot nominal,
kolom sandi) supaya admin melihat bentuk yang sama; semua nilai dinamis di-escape, waktu ledger ditampilkan dalam WIB.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple

from admin_komponen import e
import admin_verifikasi_pages as vp  # tabel, sorot nominal, kolom sandi, label bersama
import harian_langganan_dasar as h
from schema_transfer import BATAS_ALASAN

RUTE = "/admin/langganan"
RUTE_VERIFIKASI = RUTE + "/verifikasi"
RUTE_BUKTI = RUTE + "/bukti"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_TOLAK = RUTE + "/tolak"
SECTION = "langganan_harian"
JUDUL = "Langganan Latihan Harian"
SUBJUDUL = "Periksa bukti transfer paket Bulanan/Tahunan terhadap nominal persis, lalu setujui atau tolak. Tanpa kontak."
AKSI_SETUJUI = "setujui_langganan"
AKSI_TOLAK = "tolak_langganan"
HASIL_SETUJU = "verifikasi_setuju"
HASIL_TOLAK = "verifikasi_tolak"
COPY_HASIL = {HASIL_SETUJU: "Langganan disetujui dan masa aktif sudah dicatat.",
              HASIL_TOLAK: "Bukti ditolak; orang tua melihat alasannya dan dapat mengunggah ulang."}
COPY_BUKTI_DIHAPUS = "Sudah dihapus (retensi 30 hari)"
COPY_ANTREAN_KOSONG = "Tidak ada bukti langganan yang menunggu verifikasi."
COPY_KONFIRMASI_SETUJUI = (
    "Setujui transfer ini? Langganan langsung aktif dan keputusan tidak dapat dibatalkan.")
COPY_KONFIRMASI_TOLAK = (
    "Tolak bukti ini? Orang tua akan melihat alasannya dan dapat mengunggah ulang selama waktu pembayaran terbuka.")
COPY_CATATAN_NOMINAL = (
    "Cocokkan nominal di mutasi rekening dengan angka di atas sampai tiga digit terakhir. Hanya bukti yang Anda lihat "
    "di halaman ini yang akan diputuskan; bila ada bukti baru, buka ulang halaman ini.")
COPY_GALAT_KONFLIK = (
    "Tagihan ini tidak sedang menunggu verifikasi, sudah diputuskan, atau ada bukti baru sejak Anda membuka halaman "
    "verifikasi. Buka ulang halaman verifikasi; tidak ada yang diubah.")
COPY_GALAT_ALASAN = (
    "Alasan penolakan wajib diisi (1 sampai %d karakter, tanpa karakter kontrol). Tidak ada yang diubah." % BATAS_ALASAN)
COPY_STATUS = {h.STATUS_AKTIF: "Disetujui", h.STATUS_MENUNGGU: "Menunggu verifikasi",
               h.STATUS_DITOLAK: "Ditolak (menunggu unggah ulang)", h.STATUS_KEDALUWARSA: "Kedaluwarsa",
               h.STATUS_BELUM_BAYAR: "Menunggu pembayaran"}

COPY_KEADAAN_BUKTI = {"menunggu": "Menunggu keputusan", "diputuskan": "Sudah diputuskan", "dihapus": COPY_BUKTI_DIHAPUS}

Token = Tuple[str, str]


def _banner(hasil: Optional[str]) -> str:
    if hasil not in COPY_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _label_anak(siswa_id, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """`nama (#id)`, fallback `Anak #id`; id kosong (data lama) = "-"."""
    if siswa_id is None:
        return "-"
    nama = (nama_anak or {}).get(siswa_id)
    return "%s (#%d)" % (nama, siswa_id) if nama else "Anak #%d" % siswa_id


KEPALA_ANTREAN = ("Anak", "Paket", "Nominal", "Bukti terakhir", "Aksi")


def _baris_antrean(item: Mapping, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """Satu baris antrean dengan `data-l` (tabel jadi kartu di HP supaya tautan tidak perlu digeser)."""
    nama = h.PAKET[item["paket"]].nama
    tautan = '<a class="admin-tautan" href="%s?order=%s">Periksa bukti</a>' % (RUTE_VERIFIKASI, e(item["order_id"]))
    sel = (e(_label_anak(item.get("siswa_id"), nama_anak)), e(nama), vp.nominal_sorot(item["nominal"]),
           vp._waktu(item["diunggah"]), tautan)
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi)
                                    for label, isi in zip(KEPALA_ANTREAN, sel))


def halaman_antrean(antrean, *, hasil: Optional[str] = None,
                    nama_anak: Optional[Mapping[int, str]] = None) -> str:
    """Daftar bukti menunggu, bukti terakhir paling lama dulu."""
    baris = "".join(_baris_antrean(i, nama_anak) for i in antrean)
    return _banner(hasil) + vp._tabel("Menunggu verifikasi", KEPALA_ANTREAN, baris, COPY_ANTREAN_KOSONG, kartu=True)


def _hidden(token: Token) -> str:
    return vp._hidden(*token)


def _form_setujui(token: Token, sandi: str = vp.SANDI) -> str:
    """Form Setujui: field kiriman TIDAK berubah (csrf, tinjauan, reauth); centang wajib hanya di browser."""
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s'
            '<button class="admin-tombol" type="submit">Setujui transfer</button></form>'
            % (RUTE_SETUJUI, e(COPY_KONFIRMASI_SETUJUI), _hidden(token), sandi, vp.cek_nominal()))


def _form_tolak(token: Token, sandi: str = vp.SANDI) -> str:
    return ('<details class="admin-form-tolak"><summary>%s</summary>'
            '<form method="post" action="%s" data-konfirmasi="%s">%s'
            '<label>Alasan penolakan<input type="text" name="alasan" required maxlength="%d" autocomplete="off">'
            '</label>%s<button class="admin-tombol admin-bahaya" type="submit">Tolak bukti</button></form></details>'
            % (e(vp.COPY_RINGKAS_TOLAK), RUTE_TOLAK, e(COPY_KONFIRMASI_TOLAK), _hidden(token), BATAS_ALASAN,
               sandi))


def _pratinjau(bukti: Mapping) -> str:
    if bukti["keadaan"] == "dihapus":
        return ""
    alamat = "%s?id=%d" % (RUTE_BUKTI, bukti["id"])
    gambar = ('<img src="%s" alt="Bukti transfer nomor %d" class="admin-bukti-gambar">' % (alamat, bukti["id"])
              if bukti["mime"].startswith("image/") else "")
    return gambar + ('<p><a class="admin-tautan" href="%s" target="_blank" rel="noopener noreferrer">Buka</a> '
                     '<a class="admin-tautan" href="%s&amp;unduh=1">Unduh</a></p>' % (alamat, alamat))


KEPALA_TABEL_BUKTI = ("No.", "Diunggah", "Jenis", "Ukuran", "Keadaan", "Pratinjau")


def _baris_bukti(bukti: Mapping) -> str:
    """Satu baris tabel bukti dengan `data-l` (jadi kartu di HP lewat `admin-tabel-kartu`)."""
    ukuran = max(1, -(-bukti["ukuran"] // vp.BYTE_PER_KB))
    keadaan = COPY_KEADAAN_BUKTI[bukti["keadaan"]]
    sel = (bukti["id"], vp._waktu(bukti["diunggah"]), e(vp._LABEL_MIME.get(bukti["mime"], bukti["mime"])),
           "%d KB" % ukuran, e(keadaan), _pratinjau(bukti))
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (e(label), isi)
                                    for label, isi in zip(KEPALA_TABEL_BUKTI, sel))


KEPALA_TABEL_RIWAYAT = ("Keputusan", "Alasan", "Waktu")


def _riwayat(keputusan) -> str:
    """Riwayat keputusan sebagai tabel kartu di HP (tanpa tombol atau bukti yang perlu digeser)."""
    baris = "".join("<tr>%s</tr>" % "".join(
        '<td data-l="%s">%s</td>' % (e(label), isi) for label, isi in zip(KEPALA_TABEL_RIWAYAT, (
            e(vp._LABEL_KEPUTUSAN.get(k["keputusan"], k["keputusan"])), e(k["alasan"] or "—"), vp._waktu(k["dibuat"]))))
        for k in keputusan)
    return vp._tabel("Riwayat keputusan", KEPALA_TABEL_RIWAYAT, baris, vp.COPY_TIDAK_ADA_KEPUTUSAN, kartu=True)


def _ringkasan(detail: Mapping) -> str:
    """Ringkasan order di bawah kepala halaman (nama anak dan nominal besar ada di kepala/kolom keputusan)."""
    status = detail["status"]
    badge = '<span class="admin-badge">%s</span>' % e(COPY_STATUS.get(status, status))
    return ('<section class="admin-kartu"><h2>%s</h2><p>Paket %s · %s</p>'
            '<p><a class="admin-tautan" href="%s">Kembali ke daftar menunggu verifikasi</a></p></section>'
            % (e(JUDUL), e(detail["paket"]), badge, RUTE))


def _status(detail: Mapping) -> str:
    """Lencana status tagihan di kolom keputusan (dulu di kartu ringkasan yang dibuang)."""
    status = detail["status"]
    return '<p><span class="admin-badge">%s</span></p>' % e(COPY_STATUS.get(status, status))


def _diputuskan(status: str) -> Optional[bool]:
    """True = disetujui, False = ditolak, None = belum diputuskan."""
    if status == h.STATUS_AKTIF:
        return False
    if status == h.STATUS_DITOLAK:
        return True
    return None


def _daftar_bukti(detail: Mapping) -> tuple:
    """Bukti detail sebagai `vp.BuktiTampil` (id ledger bilangan bulat; bukti terhapus tanpa alamat)."""
    daftar = []
    for b in detail["bukti"]:
        if not isinstance(b.get("id"), int):
            continue
        alamat = "" if b["keadaan"] == "dihapus" else "%s?id=%d" % (RUTE_BUKTI, b["id"])
        daftar.append(vp.BuktiTampil(str(b["id"]), b["diunggah"], b["mime"], b["ukuran"], b["keadaan"], alamat))
    return tuple(daftar)


def halaman_detail(detail: Mapping, forms: Optional[Mapping], *, baca_saja: bool = False,
                   kembar: bool = False, nama_anak: Optional[Mapping[int, str]] = None,
                   sekarang: Optional[float] = None, bukti_id: Optional[str] = None,
                   bukti_berikut: Optional[Tuple[str, int]] = None, sandi: str = vp.SANDI) -> str:
    """Isi detail. `forms` = {'setujui': (csrf, tinjauan), 'tolak': (csrf, tinjauan)} atau None.

    `kembar` = nominal yang sama juga dipegang tagihan produk lain (spanduk sebelum ACC).
    `nama_anak` = peta siswa_id -> nama dari lapisan HTTP (tanpa kontak). `sekarang` = epoch untuk umur
    "menunggu"; `bukti_id` = `?bukti=` yang dipilih; `bukti_berikut` = (jalur, jumlah) item menunggu berikutnya.
    """
    sesi = '<p class="admin-meta">%s</p>' % e(vp.COPY_TANPA_SESI) if baca_saja else ""
    label = _label_anak(detail.get("siswa_id"), nama_anak)
    anak = None if label == "-" else label
    isian = bool(forms and detail["status"] == h.STATUS_MENUNGGU)
    # Kartu ringkasan lama dan tabel bukti bawah dibuang (mockup): bukti tampil di kolom kiri, tab ?bukti=
    # untuk bukti lama, dan riwayat keputusan tetap SATU kali di bawah. Tautan "Kembali" tetap ada.
    kembali = ('<p class="admin-aksi-baca"><a class="admin-tautan" href="%s">%s</a></p>'
               % (RUTE, e(vp.COPY_KEMBALI_DAFTAR)))
    # Bukti yang sudah dihapus retensi tidak punya pratinjau; keadaannya tetap disebut (bukan hilang diam-diam).
    dihapus = sum(1 for b in detail["bukti"] if b.get("keadaan") == "dihapus")
    catatan_hapus = ('<p class="admin-meta">%s</p>' % e(vp.COPY_BUKTI_DIHAPUS)) if dihapus else ""
    return (vp.spanduk_nominal_kembar(kembar)
            + vp.tata_letak(_daftar_bukti(detail), order_id=detail["order_id"], rute_verifikasi=RUTE_VERIFIKASI,
                            nominal=detail["nominal"], ringkasan_html="", anak=anak,
                            jenis_paket="Latihan Harian %s" % detail["paket"], terpilih=bukti_id, sekarang=sekarang,
                            form_setujui=_form_setujui(forms["setujui"], sandi) if isian else "",
                            form_tolak=_form_tolak(forms["tolak"], sandi) if isian else "",
                            hasil_html=vp.kartu_hasil(_diputuskan(detail["status"])),
                            catatan_nominal_html='%s<p class="admin-meta">%s</p>' % (
                                _status(detail), e(COPY_CATATAN_NOMINAL)),
                            alasan_tolak=vp.tolak_terakhir(detail["keputusan"]), lanjut=bukti_berikut)
            + kembali + catatan_hapus + sesi
            + _riwayat(detail["keputusan"]))
