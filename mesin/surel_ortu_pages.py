"""Halaman email orang tua dan halaman tautan dari email. Murni render, tanpa DB.

Alamat hanya pernah tampil samar dan tidak pernah diisikan balik ke form. Halaman tautan (publik) tidak memuat alamat,
nama, atau data akun apa pun.
"""
from __future__ import annotations

from akun_ortu_pages import (GALAT_LAJU, RUTE_BERANDA, RUTE_EMAIL, _ATRIBUT_SANDI, _dokumen, _e, _galat, _medan,
                             _sapa, _tombol)
from surel_ortu_dasar import STATUS_AKTIF, STATUS_MENUNGGU

AKSI_ULANG, AKSI_BERHENTI = "ulang", "berhenti"
TAUTAN_KONFIRMASI, TAUTAN_BERHENTI = "konfirmasi", "berhenti"
RUTE_LUPA_SANDI = "/lupa-sandi"
PESAN_TIDAK_SAH = "Alamat email belum sah. Periksa lagi penulisannya."
PESAN_BATAS = "Email konfirmasi belum bisa dikirim lagi hari ini. Coba lagi besok."
_ATRIBUT_EMAIL = 'autocomplete="email" autocapitalize="none" spellcheck="false" maxlength="254"'
_JUDUL = "Email untuk kabar"

_TAUTAN = {
    TAUTAN_KONFIRMASI: ("Konfirmasi email", "Tekan tombol di bawah untuk mulai menerima kabar lewat email.",
                        "Konfirmasi email"),
    TAUTAN_BERHENTI: ("Berhenti menerima kabar", "Tekan tombol di bawah untuk menghentikan kabar lewat email.",
                      "Berhenti menerima kabar"),
}
_SELESAI = {
    TAUTAN_KONFIRMASI: ("merayakan", "Email sudah dikonfirmasi",
                        "Kabar dari Jagomat akan dikirim ke email ini."),
    TAUTAN_BERHENTI: ("menyapa", "Kabar lewat email sudah dihentikan",
                      "Kami tidak akan mengirim kabar lagi ke email ini."),
}


def _medan_email(label: str) -> str:
    """Padanan `akun_ortu_pages._medan` untuk type=email (yang itu khusus sandi)."""
    return (f'<div class="masuk-field-st"><label for="aot-email">{_e(label)}</label>'
            f'<input type="email" id="aot-email" name="email" {_ATRIBUT_EMAIL} required></div>')


def _form(aksi_url: str, isi: str, kelas: str = "aot-form") -> str:
    return f'<form method="post" action="{_e(aksi_url)}" class="{kelas}">{isi}</form>'


def _form_alamat(label: str, tombol: str, varian: str) -> str:
    sandi = _medan("sandi", "Sandi akun", _ATRIBUT_SANDI)
    return _form(RUTE_EMAIL, _medan_email(label) + sandi + _tombol(tombol, varian), "ortu-kartu-st")


def _form_aksi(aksi: str, tombol: str, varian: str) -> str:
    return _form(RUTE_EMAIL, f'<input type="hidden" name="aksi" value="{aksi}">' + _tombol(tombol, varian))


def _isi_belum() -> str:
    return (_sapa("menulis", _JUDUL, "Tagihan, masa paket, dan jadwal les dikirim ke email Ayah/Bunda.")
            + _form_alamat("Alamat email", "Simpan email", "koral"))


def _sub_menunggu(samar: str, dibatasi: bool, ada_konfirmasi: bool) -> str:
    """Hanya menyuruh menekan tautan bila emailnya memang antre atau terkirim."""
    tersimpan = f"Alamat {samar} sudah tersimpan."
    if dibatasi:
        return tersimpan
    if not ada_konfirmasi:
        return tersimpan + " Tekan Kirim ulang untuk mendapat email konfirmasi."
    return f"Tekan tautan konfirmasi di email {samar}. Tautannya berlaku 3 hari."


def _isi_menunggu(samar: str, dibatasi: bool, ada_konfirmasi: bool) -> str:
    judul = "Cek email Ayah/Bunda" if ada_konfirmasi and not dibatasi else "Email belum dikonfirmasi"
    return (_sapa("menunggu", judul, _sub_menunggu(samar, dibatasi, ada_konfirmasi))
            + _form_aksi(AKSI_ULANG, "Kirim ulang", "koral")
            + _form_alamat("Ganti alamat email", "Ganti email", "garis"))


def _isi_aktif(samar: str) -> str:
    return (_sapa("membaca", "Email aktif", f"Kabar Jagomat dikirim ke {samar}.")
            + _form_alamat("Ganti alamat email", "Ganti email", "koral")
            + _form_aksi(AKSI_BERHENTI, "Berhenti menerima kabar", "garis"))


def _isi_berhenti(samar: str) -> str:
    return (_sapa("menyapa", "Kabar email berhenti", f"Alamat {samar} tidak lagi menerima kabar.")
            + _form_aksi(AKSI_ULANG, "Aktifkan lagi", "koral")
            + _form_alamat("Pakai alamat lain", "Simpan email", "garis"))


def halaman_email(status, samar: str = "", *, galat: str = "", dibatasi: bool = False,
                  ada_konfirmasi: bool = True) -> bytes:
    """`status` None = belum punya alamat."""
    if status is None:
        isi = _isi_belum()
    elif status == STATUS_MENUNGGU:
        isi = _isi_menunggu(samar, dibatasi, ada_konfirmasi)
    elif status == STATUS_AKTIF:
        isi = _isi_aktif(samar)
    else:
        isi = _isi_berhenti(samar)
    kembali = f'<a class="aot-polos" href="{RUTE_BERANDA}">Kembali ke halaman orang tua</a>'
    pesan = _galat(PESAN_BATAS if dibatasi else galat)
    return _dokumen(_JUDUL, pesan + isi + kembali)


def halaman_gagal_simpan() -> bytes:
    return _dokumen(_JUDUL, _sapa("bingung", "Belum tersimpan", "Coba lagi sebentar lagi.")
                    + f'<a class="aot-polos" href="{RUTE_BERANDA}">Kembali ke halaman orang tua</a>')


# ── Halaman tautan dari email (publik) ──────────────────────────────────


def halaman_tautan(aksi: str, jalur: str) -> bytes:
    """Hanya tombol; yang mengubah keadaan adalah POST-nya (pemindai tautan hanya melakukan GET)."""
    judul, sub, tombol = _TAUTAN[aksi]
    return _dokumen(judul, _sapa("menunjuk", judul, sub) + _form(jalur, _tombol(tombol)))


def halaman_selesai(aksi: str) -> bytes:
    pose, judul, sub = _SELESAI[aksi]
    return _dokumen(judul, _sapa(pose, judul, sub))


def halaman_tidak_berlaku() -> bytes:
    judul = "Tautan ini sudah tidak berlaku"
    return _dokumen(judul, _sapa("mencari", judul, "Buka halaman orang tua untuk mengatur email."))


# ── Lupa sandi (publik) ─────────────────────────────────────────────────


def _tautan_polos(tujuan: str, teks: str) -> str:
    return f'<a class="aot-polos" href="{_e(tujuan)}">{_e(teks)}</a>'


def halaman_minta_terkirim() -> bytes:
    """Sama persis untuk nomor apa pun: tidak boleh mengungkap ada tidaknya akun atau email."""
    judul = "Cek email Ayah/Bunda"
    sub = ("Kalau nomor itu punya akun dan emailnya sudah dikonfirmasi, tautan untuk membuat sandi baru sedang "
           "dikirim. Tautannya berlaku 1 jam.")
    lanjut = '<p class="aot-petunjuk">Belum masuk dalam 10 menit? Cek folder Spam, atau chat admin.</p>'
    return _dokumen(judul, _sapa("menunggu", judul, sub) + lanjut + _tautan_polos(RUTE_LUPA_SANDI, "Cara chat admin")
                    + _tautan_polos("/masuk", "Kembali ke halaman masuk"))


def halaman_nomor_tidak_sah() -> bytes:
    judul = "Nomor belum sah"
    return _dokumen(judul, _sapa("bingung", judul, "Nomor WhatsApp belum sah. Periksa lagi penulisannya.")
                    + _tautan_polos(RUTE_LUPA_SANDI, "Coba lagi"))


def halaman_sandi_mati() -> bytes:
    """Pengiriman email belum terpasang."""
    judul = "Belum bisa lewat email"
    return _dokumen(judul, _sapa("bingung", judul, "Chat admin untuk membuat sandi baru.")
                    + _tautan_polos(RUTE_LUPA_SANDI, "Cara chat admin"))


def halaman_sandi_baru(jalur: str, galat: str = "") -> bytes:
    """Form sandi baru; tidak pernah diisikan balik."""
    judul = "Buat sandi baru"
    atribut = 'autocomplete="new-password" minlength="8"'
    isian = (_medan("sandi_baru", "Sandi baru (minimal 8 karakter)", atribut)
             + _medan("sandi_ulang", "Ulangi sandi baru", atribut) + _tombol("Simpan sandi baru"))
    sub = "Sesudah diganti, semua perangkat yang sedang masuk akan keluar."
    return _dokumen(judul, _sapa("gembok", judul, sub) + _galat(galat) + _form(jalur, isian, "ortu-kartu-st"))


def halaman_sandi_selesai() -> bytes:
    judul = "Sandi sudah diganti"
    sub = "Masuk lagi dengan nomor WhatsApp dan sandi baru. Perangkat lain sudah dikeluarkan."
    masuk = '<a class="ortu-tombol-st ortu-tombol-koral-st" href="/masuk">Masuk</a>'
    return _dokumen(judul, _sapa("merayakan", judul, sub) + masuk)


def halaman_sandi_tidak_berlaku() -> bytes:
    judul = "Tautan ini sudah tidak berlaku"
    return _dokumen(judul, _sapa("mencari", judul, "Minta tautan baru dari halaman Lupa sandi.")
                    + _tautan_polos(RUTE_LUPA_SANDI, "Minta tautan lagi"))


def halaman_terlalu_sering() -> bytes:
    judul, sub = GALAT_LAJU
    return _dokumen(judul, _sapa("gembok", judul, sub))


def halaman_coba_lagi() -> bytes:
    judul = "Belum berhasil"
    return _dokumen(judul, _sapa("bingung", judul, "Coba lagi sebentar lagi."))
