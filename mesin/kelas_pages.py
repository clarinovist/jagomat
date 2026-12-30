"""Render halaman Paket Belajar 1 Bulan untuk murid/orang tua: pilih paket dan tagihan (murni render, tanpa DB/HTTP/store).

Aturan isi:

- Semua angka dari kontrak (`PaketBelajar`, `Rincian`, `TagihanKelas`); tidak ada harga tulis tangan. Nominal
  transfer hanya dari tagihan (nominal + kode unik), tidak pernah dari form.
- Token form disuntik pemanggil lewat `token_untuk(aksi)` (pola Latihan Harian); tanpa JS baru, tanpa gambar baru.
- Halaman uang = tenang: tanpa maskot di tagihan; status selalu berupa teks (lencana), bukan hanya warna.
- Mini Class online tanpa lokasi fisik (keputusan Pemilik 25 Nov 2026): kolom lokasi kelompok berupa tautan Zoom
  atau Google Meet. Kartu jadwal menampilkannya sebagai tautan hanya bila lolos validasi ulang; selain itu teks biasa.
- Tidak ada klaim hasil belajar, id order, atau kontak. Semua nilai dinamis di-escape.
- Daftar paket SELALU tampil. Di atasnya satu kartu per tagihan terbuka (tautan per KODE paket, bukan id order). Hapus tagihan
  (konfirmasi GET + POST) hanya untuk tagihan belum bayar tanpa bukti dan bila tabel catatan tagihan sudah dipasang.
"""
from __future__ import annotations

import html
from dataclasses import replace
from typing import TYPE_CHECKING, Callable, Mapping, Optional, Sequence, Tuple

import harian_langganan_dasar as h
import harian_langganan_style
import jadwal_tautan as jt
import kelas_bilah
import kelas_langkah as langkah
import kelas_masa as km
from kelas_pilih_komponen import COPY_INFO_PILIH, SKRIP_PILIH_JADWAL, info_hijau, kotak_admin
import orang_tua_pintu as pintu
import ortu_ikon
import paket_belajar_katalog as k
import pesanan_murid_pages
import pembayaran_pages as byr
import playful_components as C
from format_tanggal import tanggal_pendek
from pesanan_transfer_pages import rupiah, waktu_wib
from pembayaran_style import GAYA_PEMBAYARAN
from playful_style import GAYA_CERIA

if TYPE_CHECKING:  # hanya untuk anotasi: tidak menarik DB/domain saat modul render dimuat
    from jadwal_tunggu_mini import StatusTunggu
    from pembayaran_identitas import Identitas

RUTE = "/murid/paket"
RUTE_BUAT = RUTE + "/buat"
RUTE_BUKTI = RUTE + "/bukti"
RUTE_TAGIHAN = RUTE + "/tagihan"
RUTE_HAPUS = RUTE + "/hapus"
RUTE_JADWAL = RUTE + "/jadwal"
RUTE_TUNGGU = RUTE + "/tunggu"
RUTE_TUNGGU_KELUAR = RUTE + "/tunggu/keluar"
RUTE_KALENDER = RUTE + "/kalender.ics"
RUTE_PILIH = RUTE + "/pilih"
RUTE_RINGKASAN = RUTE + "/ringkasan"
RUTE_TERDAFTAR = RUTE + "/terdaftar"
AKSI_JADWAL = "jadwal_pilih:"
AKSI_TUNGGU = "jadwal_tunggu_masuk:"
AKSI_TUNGGU_KELUAR = "jadwal_tunggu_keluar"
AKSI_BUAT = "kelas_buat:"
AKSI_HAPUS = "kelas_hapus:"
AKSI_BUKTI = "kelas_bukti:"
ID_JUDUL = "judul-paket"
COPY_JUDUL = "Paket belajar 1 bulan"
COPY_PENGANTAR = ("Pilih paket, lalu transfer ke rekening kami dan unggah bukti transfernya. "
                  "Tim akan memeriksa bukti Anda.")
COPY_SAPA = "Pilih yang cocok ya, Ayah/Bunda!"
COPY_PAKET_LAIN = "Lihat paket lain"
COPY_TOMBOL_DAFTAR = "Daftar paket ini"
COPY_TOMBOL_UNGGAH = "Unggah bukti"
COPY_TOMBOL_UNGGAH_ULANG = "Unggah ulang bukti"
COPY_LOKASI = "Kelas berlangsung online lewat Zoom atau Google Meet. Tautan dikirim setelah Anda daftar."
COPY_ADA_TAGIHAN = "Tagihan paket ini ada di atas."
COPY_JUDUL_JADWAL = "Jadwal pertemuan"
COPY_JUDUL_PILIH_JADWAL = "Pilih kelompok Mini Class"
COPY_SUB_MINI = "Kelas kecil, maksimal %d anak seumuran %s. %d pertemuan × %d menit, %s."
COPY_TOMBOL_GABUNG = "Gabung kelompok"
COPY_META_GABUNG = "Admin juga bisa memindahkan %s ke kelompok lain nanti."
COPY_ADMIN_MINI_JUDUL = "Kelompok yang cocok penuh atau jamnya tidak pas?"
COPY_ADMIN_MINI_KALIMAT = "Masuk daftar tunggu, atau admin bantu carikan kelompok lain."
COPY_ADMIN_TAUTAN = "Atur dengan admin"
COPY_PENUH = "Penuh"
COPY_TAG_SISA = "Sisa %d kursi"
COPY_COCOK_PETA = "Cocok dengan Peta Kemampuan"
COPY_SEMUA_PENUH = "Semua kelompok sedang penuh."
COPY_BELUM_ADA_KELOMPOK = ("Pembayaran sudah disetujui, tetapi belum ada kelompok Mini Class yang dibuka. Kelompok yang "
                           "dibuka akan muncul di halaman ini; tim juga bisa langsung menempatkan anak ke kelompok.")
COPY_TOMBOL_TUNGGU = "Masuk daftar tunggu"
COPY_TOMBOL_TUNGGU_KELUAR = "Keluar dari daftar tunggu"
COPY_TUNGGU_SAYA = "Anda di daftar tunggu kelompok %s. Urutan %d."
COPY_TUNGGU_PINDAH = "Anak hanya bisa di satu daftar tunggu. Masuk daftar lain menggantikan daftar ini."
COPY_SIMPAN_KALENDER = "Simpan ke kalender"
COPY_LIHAT_RINGKASAN = "Lihat ringkasan pendaftaran"
COPY_TAUTAN_KELAS = "Tautan kelas"
COPY_DIBATALKAN = "Dibatalkan"
COPY_KEDALUWARSA = "Waktu pembayaran tagihan ini sudah habis. Silakan daftar lagi dari halaman pilih paket."
COPY_KEMBALI = "Kembali ke pilih paket"
COPY_TAUTAN_TAGIHAN = "Lanjutkan pembayaran"
COPY_TAUTAN_HAPUS = "Hapus tagihan"
COPY_TOMBOL_HAPUS = "Ya, hapus tagihan"
COPY_BATAL = "Batal"
COPY_JUDUL_HAPUS = "Hapus tagihan"
COPY_AKIBAT_HAPUS = ("Jangan transfer ke tagihan ini setelah dihapus. Bila Anda sudah terlanjur mentransfer, hubungi tim "
                     "lewat WhatsApp dulu sebelum menghapus.")
COPY_PULIH = "Memilih lagi memulihkan tagihan yang tadi dihapus (sisa waktu bayar: %s)."
COPY_DIBATALKAN_ISI = "Tagihan ini sudah dihapus. Pilih paket lagi bila masih ingin mendaftar."
COPY_TOTAL_TRANSFER = "Total transfer:"
# Halaman Pembayaran (susunan bersama `pembayaran_pages`, mockup 30 Nov 2026)
COPY_RINCI_ISI = "Isi paket"
COPY_RINCI_GURU = "Guru"
COPY_RINCI_DIPILIH_SISTEM = "Dipilihkan sistem sesuai kelas"
COPY_RINCI_JADWAL = "Jadwal"
COPY_RINCI_KELOMPOK = "Kelompok"
COPY_RINCI_MENGIKUTI = "Mengikuti kelompok"
COPY_RINCI_SETELAH_LUNAS = "Dipilih setelah lunas"
COPY_POTONGAN_PETA = "Potongan Peta Kemampuan"
COPY_INFO_POTONGAN = "Potongan terpasang karena Peta Kemampuan %s sudah lunas."
COPY_INFO_HARGA_NORMAL = "Belum punya Peta Kemampuan, jadi harga normal."
COPY_INFO_LANJUTAN = "Paket lanjutan. Potongan Peta Kemampuan hanya untuk paket pertama."
COPY_KET_LANJUTAN = "Paket lanjutan"
COPY_RINCI_GURU_SEKARANG = "Guru sekarang"
COPY_LALU_PRIVATE = ("Setelah lunas: pilih jadwal", "Pilih 2 hari dan jam dari guru yang masih kosong.")
COPY_LALU_MINI = ("Setelah lunas: pilih kelompok", "Pilih kelompok %s yang masih ada kursi.")
COPY_LALU_MINI_TANPA_KELAS = ("Setelah lunas: pilih kelompok", "Pilih kelompok yang masih ada kursi.")
COPY_TAHAP_LANJUT_PRIVATE = "Lunas, lanjut pilih jadwal"
COPY_TAHAP_TERJADWAL_PRIVATE = "Lunas, jadwal sudah dipilih"
COPY_TAHAP_TERJADWAL_MINI = "Lunas, kelompok sudah dipilih"
COPY_TAHAP_LANJUT_MINI = "Lunas, lanjut pilih kelompok"
COPY_LALU_LANJUTAN = ("Setelah lunas: kembali ke halaman orang tua", "Jadwal paket lanjutan tampil di halaman orang tua.")
COPY_TAHAP_LANJUTAN = "Lunas, paket lanjutan aktif"
COPY_LUNAS_JUDUL = "Pembayaran lunas"
COPY_LUNAS_PRIVATE = "Sekarang pilih jadwal private %s."
COPY_LUNAS_MINI = "Sekarang pilih kelompok Mini Class %s."
COPY_AKTIF_SAMPAI = "Paket aktif sampai %s."
COPY_LUNAS_MINI_PENUH = "Kelompok penuh? Masuk daftar tunggu atau admin carikan kelompok lain."
COPY_TOMBOL_JADWAL = "Pilih jadwal"
COPY_TOMBOL_KELOMPOK = "Pilih kelompok"
COPY_TOMBOL_ORTU_LANJUT = "Kembali ke halaman orang tua"
_LABEL_MODE = {k.MODE_ONLINE: "Belajar online", k.MODE_OFFLINE: "Tatap muka (offline)"}
_STATUS = {k.STATUS_BELUM_BAYAR: ("kuning", "Menunggu pembayaran"),
           k.STATUS_MENUNGGU: ("kuning", "Menunggu verifikasi"),
           k.STATUS_DITOLAK: ("koral", "Ditolak"),
           k.STATUS_KEDALUWARSA: ("koral", "Kedaluwarsa"),
           k.STATUS_DIBATALKAN: ("koral", COPY_DIBATALKAN)}
_BOLEH_UNGGAH = (k.STATUS_BELUM_BAYAR, k.STATUS_DITOLAK)

TokenUntuk = Callable[[str], str]


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _tombol(teks: str, kelas: str = "") -> str:
    tambahan = f" {kelas}" if kelas else ""
    return f'<button type="submit" class="ceria-tombol{tambahan}">{_e(teks)}</button>'


def _tanggal(baku: str) -> str:
    return tanggal_pendek(h.tanggal_wib(baku))


def _label_status(tagihan: k.TagihanKelas) -> tuple:
    """(nada, teks lencana). Aktif memuat tanggal berakhir; selain itu dari tabel tetap."""
    if tagihan.status == k.STATUS_AKTIF:
        sampai = f" sampai {_tanggal(tagihan.berakhir)}" if tagihan.berakhir else ""
        return "hijau", "Aktif" + sampai
    return _STATUS.get(tagihan.status, ("kuning", tagihan.status))


# --- pilih paket ------------------------------------------------------------------------------

def _ringkas_isi(paket: k.PaketBelajar) -> str:
    baris = [f"{paket.pertemuan} pertemuan x {paket.menit} menit", _LABEL_MODE.get(paket.mode, paket.mode)]
    if paket.kuota:
        baris.append(f"Kelas kecil, maksimal {paket.kuota} anak")
    if paket.kode == k.KODE_MINI:
        baris.append(COPY_LOKASI)
    return "".join(_p(b, "lg-ket") for b in baris)


def _rincian_khusus(rincian: k.Rincian) -> str:
    if rincian.potongan_deposit:
        baris = f"Sudah dipotong deposit Peta {rupiah(rincian.potongan_deposit)}"
    else:
        return ""
    return _p(baris, "lg-hemat") + _p(f"Yang Anda bayar bulan ini: {rupiah(rincian.nominal)}", "lg-ket")


def _form_daftar(paket: k.PaketBelajar, token_untuk: TokenUntuk) -> str:
    return (f'<form method="post" action="{RUTE_BUAT}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_BUAT + paket.kode))}">'
            f'<input type="hidden" name="kode" value="{_e(paket.kode)}">'
            f'{_tombol(COPY_TOMBOL_DAFTAR)}</form>')


def _aksi_paket(kartu: k.KartuPaket, token_untuk: TokenUntuk, dibatalkan_sampai: Optional[str]) -> str:
    """Tombol Daftar, atau penanda 'ada di atas' bila paket sudah punya tagihan terbuka; catatan pulih bila dibatalkan."""
    if kartu.ada_tagihan_terbuka:
        return _p(COPY_ADA_TAGIHAN, "lg-kecil")
    pulih = _p(COPY_PULIH % waktu_wib(dibatalkan_sampai), "lg-kecil lg-pulih") if dibatalkan_sampai else ""
    return pulih + _form_daftar(kartu.paket, token_untuk)


def _kartu_paket(kartu: k.KartuPaket, token_untuk: TokenUntuk, dibatalkan_sampai: Optional[str] = None) -> str:
    paket = kartu.paket
    aksi = _aksi_paket(kartu, token_untuk, dibatalkan_sampai)
    return (f'<section class="lg-paket"><div class="lg-paket-kepala"><div class="lg-paket-nama">'
            f'<h3>{_e(paket.nama)}</h3>{_ringkas_isi(paket)}</div>'
            f'<p class="lg-harga">{_e(rupiah(paket.harga))}</p></div>'
            f'{_rincian_khusus(kartu.rincian)}{aksi}</section>')


def _baris_pertemuan(sesi: dict) -> str:
    """'Pertemuan N · <waktu WIB>' (+ ' · Dibatalkan'); status selalu teks, bukan hanya warna."""
    teks = f"Pertemuan {int(sesi['ke'])} · {waktu_wib(sesi['mulai'])}"
    if sesi["dibatalkan"]:
        teks += f" · {COPY_DIBATALKAN}"
    return _p(teks, "lg-ket")


def _baris_tautan(tautan: str) -> str:
    """Tautan Zoom/Meet yang sudah lolos validasi: buka di tab baru; href dan teks sama-sama di-escape."""
    return (f'<p>{_e(COPY_TAUTAN_KELAS)}: <strong><a href="{_e(tautan)}" target="_blank" '
            f'rel="noopener noreferrer nofollow">{_e(tautan)}</a></strong></p>')


def _baris_lokasi(lokasi: str) -> str:
    """Lokasi Mini sebagai tautan bila lolos validasi ulang (DB tidak dipercaya); selain itu teks biasa."""
    if not jt.tautan_meeting_sah(lokasi):
        return _baris("Lokasi", lokasi)
    return _baris_tautan(lokasi.strip())


def _tautan_kalender() -> str:
    """Tautan unduh berkas .ics (tanpa JS); hanya tampil bersama kartu jadwal yang sudah terpasang."""
    return f'<p><a href="{RUTE_KALENDER}">{_e(COPY_SIMPAN_KALENDER)}</a></p>'


def _tautan_terdaftar(kode: Optional[str]) -> str:
    """Tautan ke layar Terdaftar paket `kode`; kosong bila pemanggil tidak menawarkannya (syarat belum terpenuhi)."""
    if not kode:
        return ""
    return f'<p><a href="{RUTE_TERDAFTAR}?kode={_e(kode)}">{_e(COPY_LIHAT_RINGKASAN)}</a></p>'


def _kartu_jadwal(jadwal: Optional[dict], kode_terdaftar: Optional[str] = None) -> str:
    """Kartu 'Jadwal pertemuan': lokasi (atau tautan kelas), pertemuan berurut, tautan kalender, lalu tautan ringkasan.

    Tanpa guru atau id. Tautan ringkasan hanya bila `kode_terdaftar` diberikan pemanggil yang sudah memastikan syaratnya.
    """
    if jadwal is None:
        return ""
    sesi = "".join(_baris_pertemuan(x) for x in jadwal["sesi"])
    return _kartu(f"<h2>{_e(COPY_JUDUL_JADWAL)}</h2>{_baris_lokasi(jadwal['lokasi'])}{sesi}{_tautan_kalender()}"
                  f"{_tautan_terdaftar(kode_terdaftar)}")


def _baris_tunggu(pilihan, token_untuk: TokenUntuk, tunggu: Optional["StatusTunggu"]) -> str:
    """Daftar tunggu di bawah satu kelompok: status anak bila menunggu di sini, atau tombol masuk bila kelompok penuh.

    `tunggu` None = daftar tunggu tidak bisa dibaca: tanpa tombol apa pun (kartu pilih tetap utuh).
    """
    if tunggu is None:
        return ""
    saya = tunggu.saya
    if saya is not None and saya.kelompok_id == pilihan.kelompok_id:
        return (_p(COPY_TUNGGU_SAYA % (pilihan.nama, saya.urutan))
                + f'<form method="post" action="{RUTE_TUNGGU_KELUAR}">'
                f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_TUNGGU_KELUAR))}">'
                f'{_tombol(COPY_TOMBOL_TUNGGU_KELUAR, "lg-tombol-tunggu")}</form>')
    if not pilihan.penuh:
        return ""
    return (f'<form method="post" action="{RUTE_TUNGGU}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_TUNGGU + pilihan.kelompok_id))}">'
            f'<input type="hidden" name="kelompok" value="{_e(pilihan.kelompok_id)}">'
            f'{_tombol(COPY_TOMBOL_TUNGGU, "lg-tombol-tunggu")}</form>')


def _rinci_kelompok(pilihan, guru_kelompok: Mapping[str, str]) -> str:
    """'Selasa & Kamis, 16.00 · Bu Rina': hari dan jam pertemuan (WIB), lalu nama guru kelompok bila ada."""
    bagian = [pilihan.hari_jam or f"mulai {waktu_wib(pilihan.mulai)}"]
    guru = guru_kelompok.get(pilihan.kelompok_id)
    if guru:
        bagian.append(guru)
    return " · ".join(bagian)


def _tag_kelompok(pilihan, cocok: frozenset) -> str:
    """Lencana teks: 'Cocok dengan Peta Kemampuan' (bila cocok), lalu sisa kursi atau 'Penuh' (teks, bukan hanya warna)."""
    tag = []
    if pilihan.kelompok_id in cocok:
        tag.append(f'<span class="lg-tag lg-tag-cocok">{_e(COPY_COCOK_PETA)}</span>')
    if pilihan.penuh:
        tag.append(f'<span class="lg-tag lg-tag-penuh">{_e(COPY_PENUH)}</span>')
    else:
        tag.append(f'<span class="lg-tag lg-tag-sisa">{_e(COPY_TAG_SISA % int(pilihan.sisa))}</span>')
    return "".join(tag)


def _kartu_kelompok(pilihan, token_untuk: TokenUntuk, cocok: frozenset, guru_kelompok: Mapping[str, str],
                    terpilih: bool) -> str:
    """Satu kelompok sebagai kartu radio; penuh = disabled tanpa `data-token`, yang lain membawa tokennya sendiri."""
    nilai = _e(pilihan.kelompok_id)
    if pilihan.penuh:
        radio = f'<input type="radio" name="kelompok" value="{nilai}" disabled>'
    else:
        centang = " checked" if terpilih else ""
        token = _e(token_untuk(AKSI_JADWAL + pilihan.kelompok_id))
        radio = f'<input type="radio" name="kelompok" value="{nilai}" data-token="{token}"{centang}>'
    return (f'<label class="lg-pilih-kartu lg-kel">{radio}'
            f'<span class="lg-centang" aria-hidden="true"></span><b>{_e(pilihan.nama)}</b>'
            f'<span class="lg-kel-rinci">{_e(_rinci_kelompok(pilihan, guru_kelompok))}</span>'
            f'<span class="lg-tags">{_tag_kelompok(pilihan, cocok)}</span></label>')

def _daftar_mini(urut: Sequence, token_untuk: TokenUntuk, cocok: frozenset, guru_kelompok: Mapping[str, str],
                 nama_anak: str, tautan_admin: Optional[str]) -> str:
    """Semua kelompok dalam SATU form dengan satu tombol Gabung; tanpa form bila semua penuh."""
    terpilih = next((x for x in urut if not x.penuh), None)
    kartu = "".join(_kartu_kelompok(x, token_untuk, cocok, guru_kelompok, x is terpilih) for x in urut)
    admin = kotak_admin(COPY_ADMIN_MINI_JUDUL, COPY_ADMIN_MINI_KALIMAT, tautan_admin, COPY_ADMIN_TAUTAN)
    if terpilih is None:
        return f'<div class="lg-kel-daftar">{kartu}</div>{_p(COPY_SEMUA_PENUH, "lg-kecil")}{admin}'
    gabung = _tombol(COPY_TOMBOL_GABUNG) + _p(COPY_META_GABUNG % (nama_anak or "anak"), "lg-meta")
    return (f'<form method="post" action="{RUTE_JADWAL}" class="lg-kel-form">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_JADWAL + terpilih.kelompok_id))}">'
            f'{kartu}{admin}<div class="lg-dorong">{gabung}</div></form>')


def _tunggu_kelompok(pilihan, token_untuk: TokenUntuk, tunggu: Optional["StatusTunggu"]) -> str:
    """Daftar tunggu satu kelompok, di luar form utama; kelompok penuh diberi namanya supaya jelas."""
    isi = _baris_tunggu(pilihan, token_untuk, tunggu)
    return _p(pilihan.nama, "lg-kecil") + isi if pilihan.penuh and isi else isi


def _kartu_pilih_jadwal(pilihan: Sequence, token_untuk: TokenUntuk, html_tambahan: str = "",
                        tunggu: Optional["StatusTunggu"] = None, cocok: frozenset = frozenset(),
                        menunggu_kelompok: bool = False, *, nama_anak: str = "",
                        guru_kelompok: Optional[Mapping[str, str]] = None,
                        tautan_admin: Optional[str] = None) -> str:
    """Kartu 'Pilih kelompok Mini Class' (mockup 8 Des 2026); kosong = tanpa kartu, atau kabar bila `menunggu_kelompok`.

    Kelompok "cocok" naik ke atas; daftar tunggu di luar form; `guru_kelompok` dan `tautan_admin` dari pemanggil.
    """
    kepala = langkah.penanda_langkah(langkah.JADWAL, langkah.NAMA_KELOMPOK) + info_hijau(COPY_INFO_PILIH)
    judul = f"<h2>{_e(COPY_JUDUL_PILIH_JADWAL)}</h2>"
    if not pilihan:
        if not menunggu_kelompok:
            return ""
        return _kartu(kepala + judul + _p(COPY_BELUM_ADA_KELOMPOK, "lg-kecil"))
    urut = sorted(pilihan, key=lambda x: 0 if x.kelompok_id in cocok else 1)
    daftar = _daftar_mini(urut, token_untuk, cocok, guru_kelompok or {}, nama_anak, tautan_admin)
    tunggu_html = "".join(_tunggu_kelompok(x, token_untuk, tunggu) for x in urut)
    pindah = _p(COPY_TUNGGU_PINDAH, "lg-kecil") if tunggu is not None and tunggu.saya is not None else ""
    paket = k.ambil(k.KODE_MINI)
    sub = COPY_SUB_MINI % (int(paket.kuota or 0), nama_anak or "anak", paket.pertemuan, paket.menit, rupiah(paket.harga))
    return _kartu(kepala + judul + _p(sub, "lg-kecil") + daftar + tunggu_html + pindah + html_tambahan)


def _skrip_pilih(pilihan_jadwal: Sequence, privat: str) -> str:
    """Skrip pilih jadwal disisipkan sekali bila ada form Mini (kelompok tak penuh) atau form Private di halaman."""
    ada_mini = any(not x.penuh for x in pilihan_jadwal)
    return SKRIP_PILIH_JADWAL if ada_mini or 'class="lg-jp"' in privat else ""


def _boleh_hapus_tagihan(tagihan: k.TagihanKelas, boleh_hapus: bool) -> bool:
    return boleh_hapus and tagihan.status == k.STATUS_BELUM_BAYAR and not tagihan.jumlah_bukti


def _teks_tautan_tagihan(tagihan: k.TagihanKelas) -> str:
    """Teks tombol utama per keadaan: bayar, lihat status (menunggu), atau unggah ulang (ditolak)."""
    if tagihan.status == k.STATUS_MENUNGGU:
        return COPY_TAGIHAN_LIHAT
    if tagihan.status == k.STATUS_DITOLAK:
        return COPY_TOMBOL_UNGGAH_ULANG
    return COPY_TAUTAN_TAGIHAN


def _kartu_tagihan(tagihan: k.TagihanKelas, boleh_hapus: bool) -> str:
    """Kartu satu tagihan terbuka di atas daftar: nama paket, lencana status (teks), satu tombol ke halaman tagihan,
    dan tautan hapus bila diizinkan. Nominal dan batas waktu ada di halaman Pembayaran, bukan di kartu ini."""
    nada, teks = _label_status(tagihan)
    kode = _e(tagihan.kode_paket)
    tombol = (f'<a class="ceria-tombol by-tombol" href="{RUTE_TAGIHAN}?kode={kode}">'
              f'{_e(_teks_tautan_tagihan(tagihan))}</a>')
    hapus = (f'<p class="lg-kecil"><a href="{RUTE_HAPUS}?kode={kode}">{_e(COPY_TAUTAN_HAPUS)}</a></p>'
             if _boleh_hapus_tagihan(tagihan, boleh_hapus) else "")
    return _kartu(f'<h2>{_e(k.ambil(tagihan.kode_paket).nama)}</h2>{C.lencana(teks, nada)}<p>{tombol}</p>{hapus}')


def halaman_pilih_paket(kartu: Sequence[k.KartuPaket], tagihan_terbuka: Sequence[k.TagihanKelas],
                        token_untuk: TokenUntuk, galat: str = "", kabar: str = "",
                        jadwal: Optional[dict] = None, pilihan_jadwal: Sequence = (), privat: str = "", *,
                        dibatalkan: Optional[Mapping[str, str]] = None, boleh_hapus: bool = False,
                        tunggu: Optional["StatusTunggu"] = None, kode_terdaftar: Optional[str] = None,
                        cocok: frozenset = frozenset(), ada_paket_aktif: bool = False,
                        menunggu_kelompok: bool = False, nama_anak: str = "",
                        guru_kelompok: Optional[Mapping[str, str]] = None,
                        tautan_admin: Optional[str] = None) -> bytes:
    """Halaman /murid/paket: kartu yang sedang berjalan di atas, daftar paket di bawah.

    Bila ada yang sedang berjalan (tagihan terbuka, jadwal, pilih jadwal, kartu Private, atau `ada_paket_aktif`),
    daftar paket lain dilipat dalam `<details>` tanpa maskot/judul supaya tidak mengalihkan dari paket yang sedang dibayar
    atau diikuti (maintenance #4, 1 Des 2026; mockup Pembayaran: "Tidak ada pilihan produk di sini"). Tanpa itu,
    daftar tampil penuh seperti biasa.

    `tagihan_terbuka` = tagihan belum bayar, menunggu, atau ditolak milik anak (`kelas_store.tagihan_terbuka_semua`).
    `dibatalkan` = {kode paket: batas waktu WIB} untuk paket yang tagihannya baru dihapus (catatan pulih, tombol tetap ada).
    `boleh_hapus` = tautan hapus boleh tampil (tabel catatan terpasang dan tirai tidak menahan).
    `jadwal` (bacaan `jadwal_store.jadwal_untuk_murid`) menambah kartu jadwal pertemuan; None = tanpa kartu.
    `kode_terdaftar` (kode paket yang layar Terdaftarnya sudah bisa dibuka) menambah tautan ringkasan di kartu jadwal.
    `pilihan_jadwal` (`jadwal_pilih.pilihan_untuk`) menambah kartu pilih kelompok; kosong = tanpa kartu.
    `tunggu` (`jadwal_tunggu_mini.status_tunggu`) menambah tombol daftar tunggu di kartu pilih; None = tanpa tombol.
    `cocok` (`kelompok_cocok.kelompok_cocok`) = id kelompok yang diberi label cocok Peta Kemampuan.
    `menunggu_kelompok` = order Mini lunas belum ditempatkan dan belum ada kelompok terbuka (kartu kabar, tanpa tombol).
    `nama_anak`, `guru_kelompok` ({kelompok_id: nama guru}) dan `tautan_admin` mengisi kartu Mini.
    `privat` (kartu Jadwal Private dari `kelas_private_pages`) menambah kartu di bawahnya; "" = tanpa kartu.
    """
    pesan = ((_kartu(_p(galat)) if galat else "") + (_kartu(_p(kabar)) if kabar else "")
             + _kartu_jadwal(jadwal, kode_terdaftar)
             + _kartu_pilih_jadwal(pilihan_jadwal, token_untuk, tunggu=tunggu, cocok=cocok,
                                   menunggu_kelompok=menunggu_kelompok, nama_anak=nama_anak,
                                   guru_kelompok=guru_kelompok, tautan_admin=tautan_admin) + privat)
    skrip = _skrip_pilih(pilihan_jadwal, privat)
    kartu_tagihan = "".join(_kartu_tagihan(t, boleh_hapus) for t in tagihan_terbuka)
    tanda = dibatalkan or {}
    daftar = "".join(_kartu_paket(x, token_untuk, tanda.get(x.paket.kode)) for x in kartu)
    sedang_berjalan = bool(tagihan_terbuka or jadwal or pilihan_jadwal or privat or ada_paket_aktif or menunggu_kelompok)
    if sedang_berjalan:
        lipat = (f'<details class="lg-lain"><summary>{_e(COPY_PAKET_LAIN)}</summary>'
                 f'<div class="lg-lain-isi">{daftar}</div></details>') if daftar else ""
        bilah = kelas_bilah.bilah_pilih(nama_anak, pilihan_jadwal, menunggu_kelompok, privat)
        return bungkus_alur(pesan + kartu_tagihan + lipat + skrip, topbar=bilah)
    sapa = C.maskot_bicara("menunjuk", COPY_SAPA)
    judul = f'<div class="lg-pilih-judul"><h2>Pilih paket</h2>{_p(COPY_PENGANTAR)}</div>'
    return _bungkus(pesan + kartu_tagihan + sapa + judul + daftar + skrip)


# --- tagihan ----------------------------------------------------------------------------------

def _baris(label: str, nilai: str) -> str:
    return f"<p>{_e(label)}: <strong>{_e(nilai)}</strong></p>"


def halaman_konfirmasi_hapus(tagihan: k.TagihanKelas, paket: k.PaketBelajar, token_untuk: TokenUntuk) -> bytes:
    """Konfirmasi hapus tagihan belum bayar tanpa bukti: nama paket, total, akibat uang, tombol POST, dan batal kembali."""
    formulir = (f'<form method="post" action="{RUTE_HAPUS}">'
                f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_HAPUS + paket.kode))}">'
                f'<input type="hidden" name="kode" value="{_e(paket.kode)}">'
                f'{_tombol(COPY_TOMBOL_HAPUS)}</form>')
    kembali = f'<p class="lg-kembali"><a href="{RUTE_TAGIHAN}?kode={_e(paket.kode)}">{_e(COPY_BATAL)}</a></p>'
    isi = _kartu(f"<h2>{_e(COPY_JUDUL_HAPUS)} {_e(paket.nama)}?</h2>"
                 f"{_p(COPY_TOTAL_TRANSFER + ' ' + rupiah(tagihan.total))}{_p(COPY_AKIBAT_HAPUS, 'lg-kecil')}{formulir}")
    return _bungkus(isi + kembali)


def _rekening_baris(rekening: str) -> tuple:
    """Teks rekening ('Label: nilai' per baris) menjadi pasangan (label, nilai); baris tanpa ':' jadi nilai saja."""
    hasil = []
    for baris in rekening.splitlines():
        if not baris.strip():
            continue
        label, pisah, nilai = baris.partition(": ")
        if pisah and label == "Nomor rekening":
            label = "Nomor"
        hasil.append((label, nilai) if pisah else ("", baris))
    return tuple(hasil)


_MINGGU_PER_BULAN = 4  # paket 1 bulan: pertemuan dibagi empat minggu untuk kalimat "N× seminggu"


def _nama_bayar(paket: k.PaketBelajar) -> str:
    """Nama produk di halaman Pembayaran; katalog (`paket.nama`) dan halaman lain tidak berubah."""
    return kelas_bilah.LABEL_PRODUK.get(paket.kode, paket.nama)


def _keterangan_paket(paket: k.PaketBelajar, nama_anak: str) -> str:
    if paket.kode == k.KODE_MINI:
        if not paket.kuota:
            return "Kelas kecil"
        return f"Kelas kecil, maksimal {paket.kuota} anak seumuran"
    anak = nama_anak or "anak"
    cara = "online" if paket.mode == k.MODE_ONLINE else "tatap muka"
    return f"1 guru untuk {anak}, {paket.pertemuan // _MINGGU_PER_BULAN}× seminggu, {cara}"


def _rincian_paket(paket: k.PaketBelajar) -> tuple:
    isi = (COPY_RINCI_ISI, f"{paket.pertemuan} pertemuan × {paket.menit} menit")
    if paket.kode == k.KODE_MINI:
        return (isi, (COPY_RINCI_KELOMPOK, COPY_RINCI_SETELAH_LUNAS), (COPY_RINCI_JADWAL, COPY_RINCI_MENGIKUTI))
    return (isi, (COPY_RINCI_GURU, COPY_RINCI_DIPILIH_SISTEM), (COPY_RINCI_JADWAL, COPY_RINCI_SETELAH_LUNAS))


def _rincian_lanjutan(paket: k.PaketBelajar, guru_lanjutan: Optional[str]) -> tuple:
    """Paket lanjutan: guru paket sekarang sebagai info (tanpa janji slot ditahan) menggantikan baris Guru."""
    rincian = _rincian_paket(paket)
    if not guru_lanjutan:
        return rincian
    tanpa_guru = tuple(baris for baris in rincian if baris[0] != COPY_RINCI_GURU)
    return tanpa_guru + ((COPY_RINCI_GURU_SEKARANG, guru_lanjutan),)


def _baris_bayar(tagihan: k.TagihanKelas, paket: k.PaketBelajar) -> tuple:
    r = tagihan.rincian
    baris = [(f"{_nama_bayar(paket)}, {paket.pertemuan} pertemuan", r.harga_dasar)]
    if r.potongan_deposit:
        baris.append((COPY_POTONGAN_PETA, -r.potongan_deposit))
    return tuple(baris)


def _info_bayar(tagihan: k.TagihanKelas, nama_anak: str, lanjutan: bool) -> tuple:
    if tagihan.rincian.potongan_deposit:
        return "hijau", COPY_INFO_POTONGAN % (nama_anak or "anak")
    if lanjutan:
        return "teal", COPY_INFO_LANJUTAN
    return "kuning", COPY_INFO_HARGA_NORMAL


_TAHAP_KELAS = {k.STATUS_BELUM_BAYAR: byr.TAHAP_BAYAR, k.STATUS_MENUNGGU: byr.TAHAP_PERIKSA,
                k.STATUS_DITOLAK: byr.TAHAP_TOLAK, k.STATUS_AKTIF: byr.TAHAP_LUNAS}


def _setelah_lunas(paket: k.PaketBelajar, kelas_label: str) -> tuple:
    if paket.kode != k.KODE_MINI:
        return COPY_LALU_PRIVATE
    if not kelas_label:
        return COPY_LALU_MINI_TANPA_KELAS
    judul, kalimat = COPY_LALU_MINI
    return judul, kalimat % kelas_label.lower()


def _tahap_akhir(paket: k.PaketBelajar, terjadwal: bool = False) -> str:
    mini = paket.kode == k.KODE_MINI
    if terjadwal:
        return COPY_TAHAP_TERJADWAL_MINI if mini else COPY_TAHAP_TERJADWAL_PRIVATE
    return COPY_TAHAP_LANJUT_MINI if mini else COPY_TAHAP_LANJUT_PRIVATE


def _sub_lunas(paket: k.PaketBelajar, nama_anak: str) -> str:
    anak = nama_anak or "anak"
    if paket.kode == k.KODE_MINI:
        return f"{COPY_LUNAS_MINI % anak} {COPY_LUNAS_MINI_PENUH}"
    return COPY_LUNAS_PRIVATE % anak


def _tombol_lunas_paket(paket: k.PaketBelajar, lanjutan: bool) -> tuple:
    """`lanjutan` juga True untuk paket pertama yang jadwalnya sudah dipilih (tidak mengajak pilih lagi)."""
    if lanjutan:
        return COPY_TOMBOL_ORTU_LANJUT, pesanan_murid_pages.TUJUAN_ORANG_TUA
    if paket.kode == k.KODE_MINI:
        return COPY_TOMBOL_KELOMPOK, RUTE
    return COPY_TOMBOL_JADWAL, RUTE


def _kalimat_lunas(tagihan: k.TagihanKelas, lanjut: str, lanjutan: bool) -> str:
    """Paket pertama: ajakan pilih jadwal/kelompok saja; paket lanjutan: "Paket aktif sampai ..." (mockup 8 Des 2026)."""
    if not lanjutan or not tagihan.berakhir:
        return lanjut
    return f"{COPY_AKTIF_SAMPAI % _tanggal(tagihan.berakhir)} {lanjut}".rstrip()


def _info_selesai(tagihan: k.TagihanKelas) -> tuple:
    if tagihan.status == k.STATUS_KEDALUWARSA:
        return "koral", COPY_KEDALUWARSA
    return "kuning", COPY_DIBATALKAN_ISI


def _pembayaran_kelas(tagihan: k.TagihanKelas, paket: k.PaketBelajar, rekening: str, token_untuk: TokenUntuk,
                      nama_anak: str, kelas_label: str, kode_murid: str,
                      guru_lanjutan: Optional[str] = None, terjadwal: bool = False) -> byr.Pembayaran:
    tahap = _TAHAP_KELAS.get(tagihan.status, byr.TAHAP_SELESAI)
    unggah = None
    batas_unggah = tagihan.status in _BOLEH_UNGGAH and tagihan.jumlah_bukti >= h.MAKS_BUKTI
    if tagihan.status in _BOLEH_UNGGAH and not batas_unggah:
        unggah = byr.FormAksi(f"{RUTE_BUKTI}?kode={tagihan.kode_paket}", token_untuk(AKSI_BUKTI + tagihan.kode_paket),
                              COPY_TOMBOL_UNGGAH_ULANG if tagihan.status == k.STATUS_DITOLAK else COPY_TOMBOL_UNGGAH)
    lanjutan = guru_lanjutan is not None
    info = _info_selesai(tagihan) if tahap == byr.TAHAP_SELESAI else _info_bayar(tagihan, nama_anak, lanjutan)
    keterangan = (COPY_KET_LANJUTAN + " · " if lanjutan else "") + _keterangan_paket(paket, nama_anak)
    tautan = () if lanjutan or tahap == byr.TAHAP_LUNAS else (("Ganti pilihan kelas", RUTE),)
    selesai_pilih = lanjutan or terjadwal  # layar Lunas: tanpa ajakan pilih jadwal/kelompok, ke halaman orang tua
    sub_lunas = "" if selesai_pilih else _sub_lunas(paket, nama_anak)
    return byr.Pembayaran(
        produk=_nama_bayar(paket), keterangan=keterangan, tahap=tahap, untuk=nama_anak, kelas=kelas_label,
        kode_murid=kode_murid, ikon="kelas", rincian=_rincian_lanjutan(paket, guru_lanjutan),
        baris=_baris_bayar(tagihan, paket), info=info, nominal=tagihan.total, rekening=_rekening_baris(rekening),
        batas=tagihan.kedaluwarsa or "", form_unggah=unggah,
        setelah_lunas=COPY_LALU_LANJUTAN if lanjutan else _setelah_lunas(paket, kelas_label),
        tahap_akhir=COPY_TAHAP_LANJUTAN if lanjutan else _tahap_akhir(paket, terjadwal), lunas=(COPY_LUNAS_JUDUL, _kalimat_lunas(tagihan, sub_lunas, selesai_pilih)),
        tombol_lunas=_tombol_lunas_paket(paket, selesai_pilih), tautan=tautan,
        label_selesai=_label_status(tagihan)[1] if tahap == byr.TAHAP_SELESAI else "", batas_unggah=batas_unggah)


def halaman_tagihan(tagihan: k.TagihanKelas, paket: k.PaketBelajar, rekening: str,
                    token_untuk: TokenUntuk, galat: str = "", penanda: str = "", kode_murid: str = "",
                    identitas: Optional["Identitas"] = None, guru_lanjutan: Optional[str] = None,
                    waktu: tuple = byr.WAKTU_KOSONG, terjadwal: bool = False) -> bytes:
    """Halaman Pembayaran satu paket dengan susunan bersama `pembayaran_pages` (mockup Pembayaran 30 Nov 2026).

    `rekening` = teks polos (satu baris per bagian, 'Label: nilai'); selalu di-escape, bukan HTML.
    `penanda` = penanda langkah Bayar (`kelas_langkah.penanda_langkah`); kosong = tanpa penanda.
    `identitas` (`pembayaran_identitas.baca`) mengisi baris "Untuk"; None = tanpa nama/kelas (kode murid dari `kode_murid`).
    `waktu` (`pembayaran_waktu.kelas`) = jam di daftar tahap; kosong = tanpa jam.
    `guru_lanjutan` None = paket pertama; string = paket lanjutan (nama guru sekarang, "" bila belum berpenempatan).
    `terjadwal` = paket pertama yang lunas dan jadwal/kelompoknya sudah dipilih: layar Lunas tanpa ajakan pilih lagi.
    Nominal transfer = `tagihan.total` (harga - potongan + kode unik) dari ledger, tidak pernah dari form.
    """
    pesan = _kartu(_p(galat)) if galat else ""
    nama, kelas = (identitas.nama, identitas.kelas) if identitas is not None else ("", "")
    kode = identitas.kode_murid if identitas is not None and identitas.kode_murid else kode_murid
    data = replace(_pembayaran_kelas(tagihan, paket, rekening, token_untuk, nama, kelas, kode, guru_lanjutan, terjadwal),
                   waktu=waktu)
    return _bungkus(pesan + penanda + byr.isi(data), byr.COPY_JUDUL, topbar_produk=data.produk)


COPY_LABEL_KARTU_ORTU = "Private atau Mini Class"
COPY_JUDUL_KARTU_ORTU = "Belajar dengan guru"
COPY_TOMBOL_KARTU_ORTU = "Lihat kelas"
COPY_TAUTAN_MASUK = "Belajar bersama Guru: lihat paket belajar"


def tautan_masuk() -> str:
    """Satu tautan kecil ke `/murid/paket` untuk halaman langganan (pemanggil hanya memakainya bila sakelar aktif)."""
    return f'<p class="lg-kembali"><a href="{RUTE}">{_e(COPY_TAUTAN_MASUK)}</a></p>'


def kartu_orang_tua() -> str:
    """Kartu kecil halaman orang tua yang menuju `/murid/paket/pilih`; nama paket dan jumlah pertemuan dari katalog, tanpa klaim hasil."""
    nama = " atau ".join(p.nama for p in k.DAFTAR_PAKET)
    isi = _p(f"Pilih {nama}, {k.PERTEMUAN_PER_BULAN} pertemuan sebulan. Daftar lewat transfer, tim kami yang memeriksa.")
    return C.kartu_navy(_e(COPY_JUDUL_KARTU_ORTU), isi, RUTE_PILIH, COPY_TOMBOL_KARTU_ORTU,
                        label=COPY_LABEL_KARTU_ORTU, id_="ortu-paket", level=2)


def _baris_banner(masa: km.MasaPaket, nama_anak: str, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Satu baris banner untuk paket yang segera berakhir atau sudah habis; semua nilai dinamis di-escape."""
    anak = _e(nama_anak or "anak")
    paket = _e(masa.nama)
    tautan = pintu.tautan_akun(RUTE, "Perpanjang", baca_saja=baca_saja, nomor_wa=nomor_wa)
    if masa.status == km.STATUS_SEGERA:
        teks = f"Paket {paket} {anak} berakhir {masa.sisa_hari} hari lagi. {tautan}"
        lencana, nama_ikon = "Segera berakhir", "jam"
    else:
        teks = f"Paket {paket} {anak} sudah berakhir. {tautan} untuk mendapat jadwal baru."
        lencana, nama_ikon = "Sudah berakhir", "peringatan"
    return ortu_ikon.baris_banner(nama_ikon, f'{C.lencana(lencana, "koral")} {teks}')


def banner_orang_tua(masa: Sequence[km.MasaPaket], nama_anak: str, *, baca_saja: bool = False,
                     nomor_wa: str = "") -> str:
    """Banner perpanjang paket belajar: satu elemen `ortu-paket-banner`, satu baris per paket segera/habis; '' bila tak ada.

    Paket aktif (sisa di atas batas pengingat) tidak tampil. Pemanggil hanya memanggil bila sakelar PAKET_BELAJAR aktif.
    """
    baris = [_baris_banner(m, nama_anak, baca_saja=baca_saja, nomor_wa=nomor_wa) for m in masa
             if m.status in (km.STATUS_SEGERA, km.STATUS_HABIS)]
    if not baris:
        return ""
    return ('<p class="ortu-banner-st" id="ortu-paket-banner" role="status">' + "".join(baris) + "</p>")


_NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_BULAN_PENDEK = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
_KEADAAN_TAGIHAN = {k.STATUS_BELUM_BAYAR: "belum", k.STATUS_MENUNGGU: "periksa", k.STATUS_DITOLAK: "tolak",
                    k.STATUS_AKTIF: "lunas"}
_COPY_STATUS_TAGIHAN = {k.STATUS_BELUM_BAYAR: ("kuning", "Belum dibayar"),
                        k.STATUS_MENUNGGU: ("kuning", "Bukti diperiksa"),
                        k.STATUS_DITOLAK: ("koral", "Perlu unggah ulang"),
                        k.STATUS_AKTIF: ("hijau", "Lunas")}
COPY_TAGIHAN_JUDUL = "Tagihan paket %d"
COPY_TAGIHAN_BAYAR = "Bayar paket %d"
COPY_TAGIHAN_LIHAT = "Lihat status pembayaran"
COPY_TAGIHAN_TOLAK = "Bukti belum sesuai. Alasan dari tim: %s. Unggah ulang bukti yang benar."
COPY_TAGIHAN_TOLAK_TANPA_ALASAN = "Bukti belum sesuai. Unggah ulang bukti yang benar."
COPY_TAGIHAN_DIPERIKSA = ("Bukti transfer sudah kami terima. Tidak perlu bayar lagi. Biasanya selesai diperiksa di hari "
                          "yang sama, dan Bunda dikabari lewat WhatsApp.")
COPY_TAGIHAN_LUNAS = "Paket %d %s sudah aktif. Mulai %s."
COPY_TAGIHAN_LUNAS_TANPA_NAMA = "Paket %d sudah aktif. Mulai %s."
COPY_TAGIHAN_ADMIN = "Mau ganti jadwal atau format? %s"
COPY_TAGIHAN_HUBUNGI_ADMIN = "Hubungi admin"
KEPERLUAN_TAGIHAN = "ganti jadwal atau format les"
COPY_TAGIHAN_HUBUNGI_TIM = "Hubungi tim."


def _tanggal_panjang(baku: str) -> str:
    """Tanggal WIB panjang ala mockup: "Senin, 28 Des 2026"."""
    nilai = h.tanggal_wib(baku)
    return f"{_NAMA_HARI[nilai.weekday()]}, {nilai.day} {_BULAN_PENDEK[nilai.month - 1]} {nilai.year}"


def _tanggal_bulan(baku: str) -> str:
    """Tanggal WIB pendek tanpa tahun untuk baris "transfer 30 Nov"."""
    nilai = h.tanggal_wib(baku)
    return f"{nilai.day} {_BULAN_PENDEK[nilai.month - 1]}"


def _kalimat_tagihan(tagihan: km.KartuTagihan, nama_anak: str) -> str:
    """Satu kalimat keterangan status (mockup 30 Nov 2026); semua nilai dinamis di-escape."""
    if tagihan.status == k.STATUS_DITOLAK:
        if tagihan.alasan_tolak:
            return _p(COPY_TAGIHAN_TOLAK % tagihan.alasan_tolak, "ortu-tagihan-isi-st")
        return _p(COPY_TAGIHAN_TOLAK_TANPA_ALASAN, "ortu-tagihan-isi-st")
    if tagihan.status == k.STATUS_MENUNGGU:
        return _p(COPY_TAGIHAN_DIPERIKSA, "ortu-tagihan-isi-st")
    if tagihan.status == k.STATUS_AKTIF:
        nama = nama_anak
        if nama:
            return _p(COPY_TAGIHAN_LUNAS % (tagihan.nomor_paket, nama, _tanggal_panjang(tagihan.mulai)), "ortu-tagihan-isi-st")
        return _p(COPY_TAGIHAN_LUNAS_TANPA_NAMA % (tagihan.nomor_paket, _tanggal_panjang(tagihan.mulai)),
                  "ortu-tagihan-isi-st")
    return ""


def _tautan_admin(nomor_wa: str, kode_murid=None) -> str:
    """Tautan "Hubungi admin" ke WhatsApp dukungan dengan pesan siap kirim; nomor belum diatur = kalimat tanpa tautan."""
    if not nomor_wa:
        return _p(COPY_TAGIHAN_ADMIN % COPY_TAGIHAN_HUBUNGI_TIM, "ortu-tagihan-admin-st")
    href = pintu.href_wa_anak(nomor_wa, KEPERLUAN_TAGIHAN, kode_murid)
    tautan = (f'<a href="{_e(href)}" target="_blank" rel="noopener noreferrer">'
              f'{_e(COPY_TAGIHAN_HUBUNGI_ADMIN)}</a>')
    return f'<p class="ortu-tagihan-admin-st">{_e(COPY_TAGIHAN_ADMIN % "")}{tautan}</p>'


def banner_pindah(pindah: Optional[km.Pindah], nama_anak: str) -> str:
    """Banner "<nama> pindah ke <paket> mulai paket N." (4e-4); '' bila paket terbaru tidak beda jenis dari sebelumnya."""
    if pindah is None:
        return ""
    teks = f"{_e(nama_anak or 'anak')} pindah ke {_e(pindah.nama_paket)} mulai paket {int(pindah.nomor)}."
    return f'<p class="ortu-banner-st" id="ortu-pindah-banner" role="status">{teks}</p>'


def _aksi_tagihan(tagihan: km.KartuTagihan, teks: str, gaya: str, *, baca_saja: bool, nomor_wa: str) -> str:
    """Tombol ke halaman tagihan paket; di jalur tautan diganti tautan WA admin atau kalimat."""
    return pintu.tautan_akun(f"{RUTE_TAGIHAN}?kode={tagihan.kode_paket}", teks, baca_saja=baca_saja,
                             nomor_wa=nomor_wa, gaya=gaya)


def _kartu_satu_tagihan(tagihan: km.KartuTagihan, nama_anak: str, nomor_wa: str, *, baca_saja: bool = False,
                        kode_murid=None) -> str:
    """Satu kartu tagihan (empat keadaan): judul, lencana status, rincian, nominal, keterangan, aksi, dan admin."""
    paket = k.ambil(tagihan.kode_paket)
    nada, lencana = _COPY_STATUS_TAGIHAN.get(tagihan.status, ("kuning", tagihan.status))
    rinci = (f"{paket.pertemuan} pertemuan {paket.nama.lower()} × {paket.menit} menit · "
             f"jatuh tempo {_tanggal_panjang(tagihan.kedaluwarsa)}")
    if tagihan.status in (k.STATUS_MENUNGGU, k.STATUS_AKTIF) and tagihan.diunggah:
        nominal = f"{rupiah(tagihan.total)} · transfer {_tanggal_bulan(tagihan.diunggah)}"
    else:
        nominal = rupiah(tagihan.nominal)
    if tagihan.status == k.STATUS_AKTIF:
        aksi = ""
    elif tagihan.status == k.STATUS_MENUNGGU:
        aksi = _aksi_tagihan(tagihan, COPY_TAGIHAN_LIHAT, "ortu-tombol-st ortu-tombol-pinggir-st ortu-lebar-st",
                             baca_saja=baca_saja, nomor_wa=nomor_wa)
    elif tagihan.status == k.STATUS_DITOLAK:
        aksi = _aksi_tagihan(tagihan, COPY_TOMBOL_UNGGAH_ULANG, "ortu-tombol-st ortu-tombol-koral-st ortu-lebar-st",
                             baca_saja=baca_saja, nomor_wa=nomor_wa)
    else:
        aksi = _aksi_tagihan(tagihan, COPY_TAGIHAN_BAYAR % tagihan.nomor_paket,
                             "ortu-tombol-st ortu-tombol-koral-st ortu-lebar-st", baca_saja=baca_saja, nomor_wa=nomor_wa)
    admin = _tautan_admin(nomor_wa, kode_murid) if tagihan.status in (k.STATUS_BELUM_BAYAR, k.STATUS_DITOLAK) else ""
    keadaan = _KEADAAN_TAGIHAN.get(tagihan.status, "belum")
    return (f'<article class="ortu-tagihan-kartu-st" data-keadaan="{keadaan}">'
            f'<div class="ortu-tagihan-kepala-st"><h2>{_e(COPY_TAGIHAN_JUDUL % tagihan.nomor_paket)}</h2>'
            f'{C.lencana(lencana, nada)}</div>'
            f'<p class="ortu-tagihan-rinci-st">{_e(rinci)}</p>'
            f'<p class="ortu-tagihan-nominal-st">{_e(nominal)}</p>'
            f'{_kalimat_tagihan(tagihan, nama_anak)}{aksi}{admin}</article>')


def kartu_tagihan(tagihan: Sequence[km.KartuTagihan], nama_anak: str = "", nomor_wa: str = "", *,
                  baca_saja: bool = False, kode_murid=None) -> str:
    """Kartu tagihan paket belajar di halaman orang tua (mockup 30 Nov 2026): satu elemen `ortu-tagihan-banner`.

    '' bila tidak ada kartu. Pemanggil hanya memanggil bila sakelar PAKET_BELAJAR aktif. Empat keadaan: Belum dibayar,
    Bukti diperiksa, Perlu unggah ulang, Lunas. Kartu tidak menyebut janji slot (keputusan Pemilik 30 Nov 2026).
    """
    if not tagihan:
        return ""
    isi = "".join(_kartu_satu_tagihan(t, nama_anak, nomor_wa, baca_saja=baca_saja, kode_murid=kode_murid) for t in tagihan)
    return f'<section class="ortu-tagihan-st" id="ortu-tagihan-banner" role="status">{isi}</section>'


def kalimat_aktif(nama_paket: str, berakhir: str) -> str:
    """Satu kalimat status paket aktif (untuk `kabar` halaman pilih); `berakhir` = UTC naif baku."""
    return f"Paket {nama_paket} aktif sampai {_tanggal(berakhir)}."


def halaman_info(judul: str, teks: str, ikon: tuple = ("info", "amber")) -> bytes:
    """Pesan tetap tanpa form (galat/penutupan), dengan tautan kembali ke halaman pilih paket; `ikon` = (nama, nada) ubin."""
    isi = _kartu(ortu_ikon.info_berikon(f"<h2>{_e(judul)}</h2>", _p(teks), ikon)) + f'<p class="lg-kembali"><a href="{RUTE}">{_e(COPY_KEMBALI)}</a></p>'
    return _bungkus(isi)


def _bungkus(isi: str, judul: str = COPY_JUDUL, topbar_produk: Optional[str] = None, topbar_judul: Optional[str] = None) -> bytes:
    kelas_h1 = ' class="ceria-sr"' if topbar_produk is not None else ""
    badan = f'<div class="lg-isi"><h1 id="{ID_JUDUL}"{kelas_h1}>{_e(judul)}</h1>{isi}</div>'
    css = GAYA_CERIA + harian_langganan_style.GAYA_LANGGANAN_HARIAN + GAYA_PEMBAYARAN
    topbar = pesanan_murid_pages.topbar_pembayaran(topbar_produk, topbar_judul or judul) if topbar_produk is not None else None
    return pesanan_murid_pages.halaman_murid(
        judul, ID_JUDUL, badan, pesanan_murid_pages.TUJUAN_ORANG_TUA, pesanan_murid_pages.LABEL_ORANG_TUA,
        css_tambahan=css, topbar_kustom=topbar)


PENANDA_LEBAR_HP = '<span class="lg-halaman-hp" hidden></span>'  # laptop: satu kolom seukuran HP (pembayaran_style)


def bungkus_alur(isi: str, topbar: Optional[Tuple[str, str]] = None) -> bytes:
    """Kerangka alur pembelian (Pilih, Ringkasan, Terdaftar, kartu jadwal). `isi` sudah di-escape pemanggil;
    `topbar` = (baris tebal, baris kedua). Diawali `PENANDA_LEBAR_HP` supaya di laptop tetap selebar HP (mockup)."""
    tebal, kedua = topbar or (None, None)
    return _bungkus(PENANDA_LEBAR_HP + isi, topbar_produk=kedua, topbar_judul=tebal)
