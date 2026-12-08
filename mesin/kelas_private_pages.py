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
from kelas_pilih_komponen import COPY_INFO_PILIH, info_hijau, kotak_admin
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
COPY_OTOMATIS_JUDUL = "Pilih jadwal private"
COPY_OTOMATIS_SUB = "%d sesi per bulan, 2× seminggu dengan guru yang sama."
COPY_OTOMATIS_KOSONG = "Belum ada jam guru yang kosong untuk paket ini."
# Keadaan kosong (8 Des 2026, usulan disetujui Pemilik): kotak admin tanpa "Jam yang kamu mau penuh?" karena tak ada jam.
COPY_KOSONG_ADMIN_JUDUL = "Atur jadwal dengan admin"
COPY_KOSONG_ADMIN_KALIMAT = "Kami bantu atur jadwal atau carikan guru lain dalam 24 jam."
COPY_KOSONG_ADMIN_TAUTAN = "Hubungi admin"
COPY_OTOMATIS_ADMIN = "Atur jadwal dengan admin"
COPY_OTOMATIS_KUNCI = "Kunci jadwal"
COPY_OTOMATIS_META = "Jadwal masih bisa diubah lewat WhatsApp sebelum sesi pertama."
COPY_OTOMATIS_ADMIN_JUDUL = "Jam yang kamu mau penuh?"
COPY_OTOMATIS_ADMIN_KALIMAT = "Admin bantu atur jadwal atau carikan guru lain."
COPY_SARAN = "Saran jadwal untuk %s"
COPY_PILIH_SENDIRI = "Atau pilih sendiri · hari (pilih 2)"
COPY_JAM = "Jam"
COPY_SLOT_AWAL = "Hanya jam yang masih ada gurunya yang ditampilkan untuk %s & %s. Guru dipilihkan sistem setelah jadwal dikunci."
COPY_FOKUS_MATERI = "Materi awal: %s."
COPY_FOKUS_SUMBER = "Diambil dari urutan belajar di Peta Kemampuan %s."
COPY_HAMPIR = "hampir habis"
COPY_TERSEDIA = "tersedia"
SARAN_MAKS = 3
JAM_SARAN_MENIT = 17 * 60  # saran diurutkan dari jam terdekat 17.00
SINGKAT_HARI = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
_RANK_STATUS = {"ada": 0, "hampir": 1}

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


def _menit(jam: str) -> int:
    jam_, menit = jam.split(":")
    return int(jam_) * 60 + int(menit)


def _kunci_saran(pilihan) -> tuple:
    """Urutan saran: status 'ada' dulu, lalu jam terdekat 17.00, lalu tanggal mulai paling awal, lalu jam (tetap)."""
    return (_RANK_STATUS.get(pilihan.status, len(_RANK_STATUS)), abs(_menit(pilihan.jam) - JAM_SARAN_MENIT),
            pilihan.mulai, pilihan.jam)


def _saran(bisa: Sequence) -> list:
    """Hingga `SARAN_MAKS` pasangan hari; tiap pasangan diwakili jam terbaiknya (urutan pasangan = urutan kuncinya)."""
    terpilih, sudah = [], set()
    for pilihan in sorted(bisa, key=_kunci_saran):
        pasangan = (pilihan.hari_a, pilihan.hari_b)
        if pasangan not in sudah:
            sudah.add(pasangan)
            terpilih.append(pilihan)
        if len(terpilih) == SARAN_MAKS:
            break
    return terpilih


def _nama_pasangan(pilihan) -> str:
    return f"{NAMA_HARI[pilihan.hari_a]} & {NAMA_HARI[pilihan.hari_b]}"


def _jam_pendek(jam: str) -> str:
    return jam.replace(":", ".")


def _tombol_saran(pilihan, aktif: bool) -> str:
    """Saran: dua hari, jam, dan keadaan kursi (teks). `data-kode` dibaca skrip; tombol ini tanpa `name` (tidak dikirim)."""
    tanda = COPY_HAMPIR if pilihan.status == "hampir" else COPY_TERSEDIA
    pressed = "true" if aktif else "false"
    return (f'<button type="button" data-kode="{_e(pilihan.kode)}" aria-pressed="{pressed}">'
            f"{_e(_nama_pasangan(pilihan))} · {_e(_jam_pendek(pilihan.jam))}<small>{_e(tanda)}</small></button>")


def _chip_hari(bisa: Sequence, pasangan: tuple) -> str:
    """Tombol hari Sen..Sab (pilih 2); hari tanpa pilihan tersedia = disabled. `data-nama` dipakai skrip untuk teks."""
    hari_bisa = {h for p in bisa for h in (p.hari_a, p.hari_b)}
    chip = []
    for nomor in sorted(dsr.HARI_BOLEH):
        pressed = "true" if nomor in pasangan else "false"
        nonaktif = "" if nomor in hari_bisa else " disabled"
        chip.append(f'<button type="button" class="lg-chip" data-hari="{nomor}" data-nama="{_e(NAMA_HARI[nomor])}" '
                    f'aria-pressed="{pressed}"{nonaktif}>{_e(SINGKAT_HARI[nomor])}</button>')
    return "".join(chip)


def _chip_jam(bisa: Sequence, pasangan: tuple, kode_awal: str) -> str:
    """Jam dari semua pilihan tersedia; chip di luar pasangan terpilih diberi `hidden` (skrip yang menampilkannya)."""
    chip = []
    for pilihan in sorted(bisa, key=lambda p: (p.jam, p.hari_a, p.hari_b)):
        sembunyi = "" if (pilihan.hari_a, pilihan.hari_b) == pasangan else " hidden"
        pressed = "true" if pilihan.kode == kode_awal else "false"
        tanda = f'<span class="lg-chip-sisa">{_e(COPY_HAMPIR)}</span>' if pilihan.status == "hampir" else ""
        chip.append(f'<button type="button" class="lg-chip" data-kode="{_e(pilihan.kode)}" '
                    f'data-pasangan="{pilihan.hari_a}-{pilihan.hari_b}" aria-pressed="{pressed}"{sembunyi}>'
                    f"{_e(_jam_pendek(pilihan.jam))}{tanda}</button>")
    return "".join(chip)


def _fokus(materi_awal: Optional[str], nama_anak: str) -> str:
    if not materi_awal:
        return ""
    return (f'<p class="lg-fokus"><b>{_e(COPY_FOKUS_MATERI % materi_awal)}</b> '
            f"{_e(COPY_FOKUS_SUMBER % (nama_anak or 'anak'))}</p>")


def _form_jadwal(bisa: Sequence, token_untuk: TokenUntuk, nama_anak: str, materi_awal: Optional[str],
                 tautan_admin: Optional[str]) -> str:
    """Form kunci jadwal: saran, pilih hari dan jam, fokus materi, kotak admin, lalu tombol kunci. Nilai awal = saran pertama."""
    saran = _saran(bisa)
    awal = saran[0]
    pasangan = (awal.hari_a, awal.hari_b)
    tombol = "".join(_tombol_saran(p, p is awal) for p in saran)
    ket = COPY_SLOT_AWAL % (NAMA_HARI[awal.hari_a], NAMA_HARI[awal.hari_b])
    admin = kotak_admin(COPY_OTOMATIS_ADMIN_JUDUL, COPY_OTOMATIS_ADMIN_KALIMAT, tautan_admin, COPY_OTOMATIS_ADMIN)
    return (f'<form method="post" action="{RUTE_OTOMATIS}" class="lg-jp">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_OTOMATIS))}">'
            f'<input type="hidden" name="pilihan" value="{_e(awal.kode)}">'
            f'<p class="lg-label">{_e(COPY_SARAN % (nama_anak or "anak"))}</p><div class="lg-saran">{tombol}</div>'
            f'<p class="lg-label">{_e(COPY_PILIH_SENDIRI)}</p>'
            f'<div class="lg-chips" data-peran="hari">{_chip_hari(bisa, pasangan)}</div>'
            f'<p class="lg-label">{_e(COPY_JAM)}</p>'
            f'<div class="lg-chips" data-peran="jam">{_chip_jam(bisa, pasangan, awal.kode)}</div>'
            f'<p class="lg-slot-ket">{_e(ket)}</p>{_fokus(materi_awal, nama_anak)}{admin}'
            f'<div class="lg-dorong">{_tombol(COPY_OTOMATIS_KUNCI)}{_p(COPY_OTOMATIS_META, "lg-meta")}</div></form>')


def kartu_otomatis(pilihan: Sequence, token_untuk: TokenUntuk, tautan_admin: Optional[str], *,
                   nama_anak: str = "", materi_awal: Optional[str] = None) -> str:
    """Kartu 'Jadwal Private' K-A (mockup 8 Des 2026): saran, pilih hari dan jam, fokus materi, lalu kunci.

    Pilihan 'penuh' disembunyikan (bukan dicoret). Tanpa pilihan tersedia: kabar dan kotak admin, tanpa form.
    Tanpa nama guru dan id slot; semua nilai dinamis di-escape.
    """
    bisa = [p for p in pilihan if p.status != "penuh"]
    kepala = (langkah.penanda_langkah(langkah.JADWAL) + info_hijau(COPY_INFO_PILIH)
              + f"<h2>{_e(COPY_OTOMATIS_JUDUL)}</h2>" + _p(COPY_OTOMATIS_SUB % katalog.ambil(dsr.PAKET).pertemuan, "lg-kecil"))
    if not bisa:
        admin = kotak_admin(COPY_KOSONG_ADMIN_JUDUL, COPY_KOSONG_ADMIN_KALIMAT, tautan_admin, COPY_KOSONG_ADMIN_TAUTAN)
        return f'<section class="lg-kartu">{kepala}{_p(COPY_OTOMATIS_KOSONG)}{admin}</section>'
    return f'<section class="lg-kartu">{kepala}{_form_jadwal(bisa, token_untuk, nama_anak, materi_awal, tautan_admin)}</section>'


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
