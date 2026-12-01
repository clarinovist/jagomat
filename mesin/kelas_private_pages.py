"""Render kartu 'Jadwal Private' di /murid/paket (sisi orang tua): slot yang boleh diajukan dan pengajuan menunggu.

Tanpa nama guru dan tanpa id guru: slot hanya tampil sebagai hari dan waktu WIB. Id slot ikut sebagai nilai form
bertoken. Semua nilai dinamis di-escape. Murni render (tanpa DB, HTTP, atau store).
"""
from __future__ import annotations

import html
from typing import Callable, Optional, Sequence

import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import paket_belajar_katalog as katalog
from jadwal_private_baca import SlotTerbuka, StatusPengajuan
from jadwal_private_pola_aturan import NAMA_HARI, Pola, teks_pola
import kelas_langkah as langkah
from kelas_pages import RUTE
from pesanan_transfer_pages import waktu_wib

RUTE_PRIVATE = RUTE + "/jadwal-private"
RUTE_AJUKAN = RUTE_PRIVATE + "/ajukan"
RUTE_BATAL = RUTE_PRIVATE + "/batal"
AKSI_AJUKAN = "jadwal_private_ajukan:"
AKSI_BATAL = "jadwal_private_batal"
RUTE_POLA = RUTE_PRIVATE + "/pola"
RUTE_POLA_BATAL = RUTE_PRIVATE + "/pola/batal"
RUTE_OTOMATIS = RUTE_PRIVATE + "/otomatis"
AKSI_OTOMATIS = "jadwal_private_otomatis"
COPY_OTOMATIS_PENGANTAR = ("Pilih dua hari dan satu jam yang cocok. Jam yang tampil adalah jam guru yang masih kosong; "
                           "begitu Anda memilih, guru dipilihkan otomatis dan jadwal 8 pertemuan langsung terkunci.")
COPY_OTOMATIS_KOSONG = ("Belum ada jam guru yang kosong untuk paket ini. Hubungi admin, kami bantu atur jadwalnya "
                        "dalam 24 jam.")
COPY_OTOMATIS_ADMIN = "Jam yang cocok tidak ada? Atur jadwal dengan admin"
COPY_OTOMATIS_KUNCI = "Kunci jadwal ini"
COPY_HAMPIR = "hampir habis"
COPY_PENUH = "penuh"
AKSI_POLA = "jadwal_private_pola_ajukan"
AKSI_POLA_BATAL = "jadwal_private_pola_batal"
COPY_JUDUL = "Jadwal Private"
COPY_PENGANTAR = "Pilih satu waktu untuk anak. Tim memeriksa pilihan Ayah/Bunda sebelum jadwal dikunci."
COPY_MENUNGGU = "Waktu pilihanmu: {waktu} — menunggu persetujuan tim."
COPY_DITOLAK = "Pilihan sebelumnya tidak bisa dipakai. Silakan pilih waktu lain."
COPY_KOSONG = "Belum ada waktu yang dibuka. Tim akan menghubungimu."
COPY_AJUKAN = "Ajukan"
COPY_GANTI = "Ganti ke waktu ini"
COPY_BATAL = "Batalkan pilihan"
TokenUntuk = Callable[[str], str]


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "lg-ket") -> str:
    return f'<p class="{kelas}">{_e(teks)}</p>'


def _tombol(teks: str) -> str:
    return f'<button type="submit" class="ceria-tombol">{_e(teks)}</button>'


def _ritme() -> str:
    paket = katalog.ambil(dsr.PAKET)
    return f"{paket.pertemuan} pertemuan, 2x seminggu, {paket.menit} menit, Online"


def _waktu(mulai: str) -> str:
    """'Rabu, 25 November 2026 pukul 10.00 WIB'; hari dihitung dari tanggal WIB."""
    return f"{NAMA_HARI[jd.tanggal_wib(mulai).weekday()]}, {waktu_wib(mulai)}"


def _form_batal(token_untuk: TokenUntuk) -> str:
    return (f'<form method="post" action="{RUTE_BATAL}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_BATAL))}">'
            f"{_tombol(COPY_BATAL)}</form>")


def _form_ajukan(slot: SlotTerbuka, label: str, token_untuk: TokenUntuk) -> str:
    return (f'<form method="post" action="{RUTE_AJUKAN}">{_p(_waktu(slot.mulai))}'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_AJUKAN + str(slot.slot_id)))}">'
            f'<input type="hidden" name="slot" value="{_e(slot.slot_id)}">'
            f"{_tombol(label)}</form>")


def _menunggu(pengajuan: Optional[StatusPengajuan]) -> bool:
    return pengajuan is not None and pengajuan.status == dsr.STATUS_DIAJUKAN


def _kabar(pengajuan: Optional[StatusPengajuan], token_untuk: TokenUntuk) -> str:
    if _menunggu(pengajuan):
        return _p(COPY_MENUNGGU.format(waktu=_waktu(pengajuan.mulai)), "lg-kecil") + _form_batal(token_untuk)
    if pengajuan is not None and pengajuan.status in (dsr.STATUS_DITOLAK, "basi"):
        return _p(COPY_DITOLAK, "lg-kecil")
    return ""


def _daftar(pengajuan: Optional[StatusPengajuan], slot: Sequence[SlotTerbuka], token_untuk: TokenUntuk) -> str:
    if not slot:
        return _p(COPY_KOSONG, "lg-kecil")
    label = COPY_GANTI if _menunggu(pengajuan) else COPY_AJUKAN
    return "".join(_form_ajukan(s, label, token_untuk) for s in slot)


def kartu_private(pengajuan: Optional[StatusPengajuan], slot: Sequence[SlotTerbuka], token_untuk: TokenUntuk) -> str:
    """Kartu 'Jadwal Private' LAMA (pilih satu slot): tidak lagi dirender murid sejak pola 2 hari.

    Tindak lanjut (sesudah pola stabil di produksi): hapus kartu ini, rute `ajukan`/`batal` lama di
    jadwal_private_murid_http, dan `jadwal_private.ajukan`. Sampai itu, rute lama tetap menerima POST dan admin tetap
    bisa menyetujui pengajuan slot 'diajukan' yang sudah ada.
    """
    isi = (f"<h2>{_e(COPY_JUDUL)}</h2>{_p(_ritme())}{_p(COPY_PENGANTAR)}"
           f"{_kabar(pengajuan, token_untuk)}{_daftar(pengajuan, slot, token_untuk)}")
    return f'<section class="lg-kartu">{isi}</section>'


# --- kartu pola (2 hari + 1 jam, disetujui tim) ---------------------------------------------

COPY_POLA_PENGANTAR = "Pilih dua hari dan satu jam untuk anak. Tim memeriksa pilihan Ayah/Bunda sebelum jadwal dikunci."
COPY_POLA_MENUNGGU = "Pilihan Anda: {pola} — menunggu persetujuan tim."
COPY_POLA_DITOLAK = "Pilihan sebelumnya tidak bisa dipakai. Silakan pilih hari dan jam lain."
COPY_POLA_HARI = "Hari (pilih 2)"
COPY_POLA_JAM = "Jam"
COPY_POLA_AJUKAN = "Ajukan"
COPY_POLA_GANTI = "Ganti pilihan"
COPY_POLA_GANTI_PERINGATAN = "Mengajukan pilihan baru akan membatalkan pilihan sebelumnya."
COPY_LAMA_MENUNGGU = ("Pilihan waktu sebelumnya: {waktu} — menunggu persetujuan tim. "
                      "Memilih hari dan jam baru akan membatalkannya.")


def _form_batal_pola(token_untuk: TokenUntuk) -> str:
    return (f'<form method="post" action="{RUTE_POLA_BATAL}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_POLA_BATAL))}">'
            f"{_tombol(COPY_BATAL)}</form>")


def _kabar_lama(lama: Optional[StatusPengajuan], token_untuk: TokenUntuk) -> str:
    """Pengajuan slot lama yang masih menunggu (dari sebelum pola): tetap terlihat dan bisa dibatalkan."""
    if not _menunggu(lama):
        return ""
    return _p(COPY_LAMA_MENUNGGU.format(waktu=_waktu(lama.mulai)), "lg-kecil") + _form_batal(token_untuk)


def _kabar_pola(terakhir: Optional[Pola], token_untuk: TokenUntuk) -> str:
    if terakhir is None:
        return ""
    if terakhir.status == dsr.STATUS_DIAJUKAN:
        teks = teks_pola(terakhir.hari_a, terakhir.hari_b, terakhir.jam)
        return _p(COPY_POLA_MENUNGGU.format(pola=teks), "lg-kecil") + _form_batal_pola(token_untuk)
    if terakhir.status == dsr.STATUS_DITOLAK:
        return _p(COPY_POLA_DITOLAK, "lg-kecil")
    return ""


def _pilihan(nama: str, nilai: str, label: str, tipe: str, wajib: bool = False,
             terpilih: bool = False) -> str:
    atribut = " required" if wajib else ""
    centang = " checked" if terpilih else ""
    return (f'<label class="lg-pilihan"><input type="{tipe}" name="{nama}" value="{_e(nilai)}"{atribut}{centang}> '
            f"{_e(label)}</label>")


def _form_pola(token_untuk: TokenUntuk, terpilih: Optional[Pola] = None) -> str:
    """Form hari+jam; `terpilih` = pola yang sedang menunggu (dicentang awal supaya tidak terganti tanpa sadar)."""
    hari_terpilih = {terpilih.hari_a, terpilih.hari_b} if terpilih is not None else set()
    hari = "".join(_pilihan(f"hari_{nomor}", "1", NAMA_HARI[nomor], "checkbox", terpilih=nomor in hari_terpilih)
                   for nomor in sorted(dsr.HARI_BOLEH))
    jam = "".join(_pilihan("jam", waktu, waktu.replace(":", ".") + " WIB", "radio", wajib=True,
                           terpilih=terpilih is not None and waktu == terpilih.jam)
                  for waktu in dsr.JAM_BOLEH)
    return (f'<form method="post" action="{RUTE_POLA}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_POLA))}">'
            f'<fieldset class="lg-pilihan-grup"><legend>{_e(COPY_POLA_HARI)}</legend>{hari}</fieldset>'
            f'<fieldset class="lg-pilihan-grup"><legend>{_e(COPY_POLA_JAM)}</legend>{jam}</fieldset>'
            f"{_tombol(COPY_POLA_AJUKAN)}</form>")


def _form_ganti(token_untuk: TokenUntuk, terpilih: Pola) -> str:
    """Form ganti hanya terbuka lewat `<details>` native; tanpa JS, pilihan menunggu tetap dicentang."""
    return (f'<details class="lg-lain lg-ganti-st"><summary>{_e(COPY_POLA_GANTI)}</summary>'
            f'{_p(COPY_POLA_GANTI_PERINGATAN, "lg-kecil")}{_form_pola(token_untuk, terpilih)}</details>')


def _opsi_otomatis(p) -> str:
    """Radio satu pilihan; 'penuh' dicoret dan tidak bisa dipilih (server tetap menolak), 'hampir' diberi label."""
    tanda = ""
    atribut = ""
    if p.status == "penuh":
        tanda = f' <s>{_e(COPY_PENUH)}</s>'
        atribut = " disabled"
    elif p.status == "hampir":
        tanda = f' <strong>{_e(COPY_HAMPIR)}</strong>'
    teks = _e(p.label) + f' <span class="lg-kecil">(mulai {_e(_tanggal_pendek(p.mulai))})</span>'
    return (f'<label class="lg-pilihan"><input type="radio" name="pilihan" value="{_e(p.kode)}" required{atribut}> '
            f"{teks}{tanda}</label>")


def _tanggal_pendek(iso: str) -> str:
    bulan = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
    tahun, nomor_bulan, hari = (int(x) for x in iso.split("-"))
    return "%d %s" % (hari, bulan[nomor_bulan - 1])


def kartu_otomatis(pilihan: Sequence, token_untuk: TokenUntuk, tautan_admin: Optional[str]) -> str:
    """Kartu 'Jadwal Private' K-A: pilih 2 hari + jam dari slot guru kosong; guru dipilih sistem (tanpa nama guru)."""
    admin = (f'<p><a class="lg-tautan" href="{_e(tautan_admin)}" target="_blank" rel="noopener noreferrer">'
             f"{_e(COPY_OTOMATIS_ADMIN)}</a></p>") if tautan_admin else ""
    bisa = [p for p in pilihan if p.status != "penuh"]
    if not bisa:
        form = _p(COPY_OTOMATIS_KOSONG)
    else:
        opsi = "".join(_opsi_otomatis(p) for p in pilihan)
        form = (f'<form method="post" action="{RUTE_OTOMATIS}">'
                f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_OTOMATIS))}">'
                f'<fieldset class="lg-pilihan-grup"><legend>{_e(COPY_POLA_HARI)}</legend>{opsi}</fieldset>'
                f"{_tombol(COPY_OTOMATIS_KUNCI)}</form>")
    isi = (langkah.penanda_langkah(langkah.JADWAL)
           + f"<h2>{_e(COPY_JUDUL)}</h2>{_p(_ritme())}{_p(COPY_OTOMATIS_PENGANTAR)}{form}{admin}")
    return f'<section class="lg-kartu">{isi}</section>'


def kartu_pola(terakhir: Optional[Pola], token_untuk: TokenUntuk,
               lama: Optional[StatusPengajuan] = None) -> str:
    """Kartu 'Jadwal Private' pola: penanda Langkah 3, pengantar, kabar pilihan (pola dan slot lama), lalu form.

    Saat ada pola `diajukan`, form tidak tampil langsung: status + "Batalkan pilihan" + `<details>` "Ganti pilihan`
    (dicentang sesuai pilihan menunggu) supaya satu aksi satu entry point dan pilihan tidak terganti tanpa sadar.
    Tanpa pengajuan atau setelah ditolak, form tampil seperti biasa.
    """
    menunggu = terakhir is not None and terakhir.status == dsr.STATUS_DIAJUKAN
    form = _form_ganti(token_untuk, terakhir) if menunggu else _form_pola(token_untuk)
    isi = (langkah.penanda_langkah(langkah.JADWAL)
           + f"<h2>{_e(COPY_JUDUL)}</h2>{_p(_ritme())}{_p(COPY_POLA_PENGANTAR)}"
           f"{_kabar_lama(lama, token_untuk)}{_kabar_pola(terakhir, token_untuk)}{form}")
    return f'<section class="lg-kartu">{isi}</section>'
