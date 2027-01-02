"""Rute akun orang tua: beranda, PIN, mulai mode anak, dan kembali dari mode anak.

Tambah anak, login anak, dan ganti sandi ada di `akun_ortu_kelola_http`; dispatcher di sini memanggilnya.

Aturan aksesnya milik `akun_ortu_layanan`; modul ini hanya mengurai permintaan dan memetakan hasilnya ke respons.
Yang ditegakkan di lapisan rute:

- Rute orang tua hanya untuk peran `orang_tua` yang masuk lewat kuki; Basic auth tidak dilayani.
- `/orang-tua/kunci` hanya untuk sesi kuki murid; PIN hanya berlaku pada sesi bertanda mode anak.
- Peran lain dan anak bukan milik akun dijawab 404 yang sama dengan rute tak dikenal, tanpa efek.
- PIN dan sandi tidak pernah dipantulkan atau dicatat. Semua respons `no-store`.
"""
from __future__ import annotations

import functools
import logging
import re
import time
import urllib.parse
from typing import Optional

import akun_ortu_layanan as layanan
import akun_ortu_pages as halaman
import akun_ortu_ruang
import akun_ortu_store as ortu
import akun_siap_pages
import auth
import database
import laju_masuk
import meta_pixel
import nama_akun
import pantauan_asal
import pin_orang_tua_store
import sessions
import students
import support_settings
import surel_ortu_alamat
import tka_asal
import tka_bahan_pages
import tka_mapel
import tka_soal
from support_pages import halaman_pesan, isi_isian_ditolak
from surel_ortu_dasar import STATUS_BERHENTI, STATUS_MENUNGGU, GalatSurelOrtu

_log = logging.getLogger(__name__)

AJAKAN_ISI_EMAIL = "Isi email"
AJAKAN_CEK_KONFIRMASI = "Cek konfirmasi"
BATAS_TUBUH = 2048
BATAS_KOLOM = 8
RUANG_LAJU_GANTI_PIN = "pin-ortu:"  # satu keranjang tebakan sandi akun: ganti PIN, login anak, ganti sandi
AKSI_MULAI = "mulai"
TUJUAN_MULAI = "/murid"  # bawaan sesudah serah terima ke mode anak
PESAN_ULANGAN = "Ulangan PIN belum sama."
PESAN_PERLU_SANDI = "Isi sandi akun Ayah/Bunda untuk mengganti PIN."
PESAN_SANDI_SALAH = "Sandi belum cocok. PIN belum diganti."
PESAN_LAJU = "Terlalu banyak percobaan. Coba lagi 15 menit lagi."

_POLA_MULAI = re.compile(r"/orang-tua/anak/([^/]+)/mulai")
_AWALAN_ANAK = halaman.RUTE_BERANDA + "/anak/"
_POLA_ID = re.compile(r"[1-9][0-9]{0,17}")


# ── Dipakai juga permukaan murid ─────────────────────────────────────────


def akun_internal(pengguna: str) -> bool:
    """Akun murid bernama acak: namanya tidak boleh tampil ke anak."""
    return nama_akun.murid_internal(pengguna)


def nama_tampil(kon, pengguna: str, siswa_id: int) -> str:
    """Nama login apa adanya; untuk akun internal, nama panggilan anak dari tabel siswa."""
    if not akun_internal(pengguna):
        return pengguna
    baris = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return akun_siap_pages.nama_sapaan(None if baris is None else baris[0])


def mode_anak_aktif(penangan) -> bool:
    """Sesi kuki ini dibuka orang tua lewat "Mulai belajar"."""
    return sessions.asal_mode_anak(penangan._ambil_token()) is not None


# ── Peran dan respons ────────────────────────────────────────────────────


def _ortu(principal) -> bool:
    peran_cocok = principal.peran == auth.PERAN_ORANG_TUA
    lewat_kuki = principal.metode == "cookie"
    return peran_cocok and lewat_kuki


def _murid_kuki(principal) -> bool:
    return principal.peran == "murid" and principal.metode == "cookie"


def _kini() -> int:
    return int(time.time())


def _kirim(penangan, isi: bytes, kode: int = 200) -> None:
    penangan._kirim_privat(isi, kode, skrip_sandi=True)


def _alihkan(penangan, tujuan: str, token: Optional[str] = None) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    if token is not None:
        penangan.send_header("Set-Cookie", penangan._set_cookie(token))
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _tidak_ada_get(penangan) -> None:
    _kirim(penangan, halaman_pesan("404", "<h1>Halaman tidak ada</h1>"), 404)


def tidak_ada_post(penangan) -> None:
    _kirim(penangan, halaman_pesan("404", "<h1>Tidak ada</h1>"), 404)


def ke_layar_kunci(penangan) -> None:
    """Halaman orang tua dibuka dari sesi anak yang punya wali."""
    _alihkan(penangan, halaman.RUTE_KUNCI)


def _tolak_isian(penangan) -> None:
    judul, isi = isi_isian_ditolak(400, penangan._beranda_saya())
    _kirim(penangan, halaman_pesan(judul, isi), 400)


def _baca_form(penangan, batas: int = BATAS_TUBUH) -> Optional[dict]:
    """Form urlencoded kecil berkunci tunggal; None bila tidak sah."""
    tubuh = penangan._baca_tubuh(batas)
    if tubuh is None or penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        pasangan = urllib.parse.parse_qs(
            tubuh.decode("utf-8", "strict"), keep_blank_values=True,
            strict_parsing=bool(tubuh), max_num_fields=BATAS_KOLOM,
        )
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(nilai) != 1 for nilai in pasangan.values()):
        return None
    return {kunci: nilai[0] for kunci, nilai in pasangan.items()}


# ── GET ──────────────────────────────────────────────────────────────────


def _bukan_ortu_get(penangan, principal) -> None:
    """Anak dalam mode anak diantar ke layar kunci; peran lain 404."""
    if _murid_kuki(principal) and mode_anak_aktif(penangan):
        return _alihkan(penangan, halaman.RUTE_KUNCI)
    _tidak_ada_get(penangan)


def _url_dukungan() -> str:
    dukungan = support_settings.baca_publik()
    return "" if dukungan is None else dukungan.whatsapp_url


def _bahan_tka_untuk(anak, dari_tka: bool = False) -> bool:
    """Halaman TKA sudah dibuka DAN keluarga datang dari tryout TKA atau ada anak kelas 6."""
    return (dari_tka or any(a.kelas_sekolah == tka_soal.KELAS_TKA for a in anak)) and tka_soal.terbuka()


def _kuki_tka(penangan) -> bool:
    """Peramban ini dipakai mendaftar dari tryout TKA; hanya memilih tautan yang ditampilkan."""
    return tka_asal.dari_kuki(penangan.headers.get("Cookie", ""))


def anak_untuk_tryout(penangan) -> tuple:
    """Anak milik orang tua yang sedang masuk, untuk tombol tryout TKA: yang kelas 6, atau semua bila tidak ada.

    `()` untuk peran lain. Hanya memilih tombol; kepemilikan diperiksa lagi oleh `_post_mulai`.
    """
    principal = penangan._principal()
    if principal is None or not _ortu(principal):
        return ()
    with database.buka() as kon:
        anak = layanan.daftar_anak(kon, principal.id_akun)
    return tuple(a for a in anak if a.kelas_sekolah == tka_soal.KELAS_TKA) or anak


def punya_saudara(penangan) -> bool:
    """True bila sesi murid ini milik anak yang walinya punya lebih dari satu anak (HP mungkin dipakai bergantian)."""
    principal = penangan._principal()
    if principal is None or principal.peran != "murid":
        return False
    with database.buka() as kon:
        siswa_id = students.siswa_dari_akun(kon, principal.pengguna)
        wali = None if siswa_id is None else ortu.wali_dari(kon, siswa_id)
        return wali is not None and len(ortu.anak_dari(kon, wali)) > 1


def _ajakan_email(id_akun: str) -> str:
    """Tulisan tombol ajakan email; "" bila sudah aktif atau tidak terbaca (beranda tidak boleh ikut gagal)."""
    try:
        baris = surel_ortu_alamat.ambil(id_akun)
    except (GalatSurelOrtu, ValueError) as galat:
        _log.warning("status email orang tua tidak terbaca: %s", type(galat).__name__)
        return ""
    if baris is None or baris.status == STATUS_BERHENTI:
        return AJAKAN_ISI_EMAIL
    return AJAKAN_CEK_KONFIRMASI if baris.status == STATUS_MENUNGGU else ""


def _get_beranda(penangan, principal) -> None:
    if not _ortu(principal):
        return _bukan_ortu_get(penangan, principal)
    with database.buka() as kon:
        ada_pin = ortu.ada_pin(kon, principal.id_akun)
        anak = layanan.daftar_anak(kon, principal.id_akun) if ada_pin else ()
    if not ada_pin:
        return _alihkan(penangan, halaman.RUTE_PIN)
    _kirim(penangan, halaman.halaman_beranda(anak, "" if anak else _url_dukungan(),
                                              _bahan_tka_untuk(anak, _kuki_tka(penangan)),
                                              _ajakan_email(principal.id_akun)))


def _halaman_pin(principal, galat: str = "", dari_tka: bool = False) -> bytes:
    """Form ganti bila PIN sudah ada; selain itu form buat PIN pertama."""
    with database.buka() as kon:
        if ortu.ada_pin(kon, principal.id_akun):
            return halaman.halaman_ganti_pin(galat)
        anak = layanan.daftar_anak(kon, principal.id_akun)
    nama = akun_siap_pages.nama_sapaan(anak[0].nama) if len(anak) == 1 else None
    return halaman.halaman_pin_baru(nama, galat, _bahan_tka_untuk(anak, dari_tka), dari_tka)


def _get_pin(penangan, principal) -> None:
    if not _ortu(principal):
        return _bukan_ortu_get(penangan, principal)
    dari_tka = tka_asal.dari_jalur(penangan.path) or _kuki_tka(penangan)
    _kirim(penangan, _halaman_pin(principal, dari_tka=dari_tka))


def _kirim_selesai_daftar(penangan, isi: bytes) -> None:
    """Satu-satunya halaman akun yang memuat Meta: CSP berhash, dan `connect-src` tanpa 'self'."""
    import web

    penangan.send_response(200)
    penangan.send_header("Content-Type", "text/html; charset=utf-8")
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.send_header("X-Robots-Tag", "noindex, nofollow")
    penangan.send_header("X-Frame-Options", "DENY")
    penangan.send_header("Content-Security-Policy",
                         meta_pixel.longgarkan_csp(web.csp_tautan(isi), koneksi_sendiri=False))
    penangan.end_headers()
    penangan.wfile.write(isi)


def _get_selesai_daftar(penangan, principal) -> None:
    """Halaman antara sesudah daftar dari iklan; aksesnya sama dengan `/orang-tua/pin`.

    Pixel hanya untuk akun yang tercatat datang dari iklan; tidak tercatat = tidak dihitung.
    """
    if not _ortu(principal):
        return _bukan_ortu_get(penangan, principal)
    sumber = pantauan_asal.sumber_akun(principal.id_akun)
    pixel = meta_pixel.id_pixel() if sumber == meta_pixel.SUMBER_IKLAN else None
    dari_tka = tka_asal.dari_jalur(penangan.path)
    if pixel is None:
        return _alihkan(penangan, halaman.rute_pin(dari_tka))
    with database.buka() as kon:
        sudah_punya_pin = ortu.ada_pin(kon, principal.id_akun)
    if sudah_punya_pin:
        return _alihkan(penangan, halaman.RUTE_BERANDA)
    _kirim_selesai_daftar(penangan, halaman.halaman_selesai_daftar(meta_pixel.skrip_daftar(pixel), dari_tka))


def _keadaan_kunci(token: Optional[str]) -> tuple:
    """(konteks mode anak atau None, hitungan PIN salah beruntun)."""
    with database.buka() as kon:
        konteks = layanan.konteks_kunci(kon, token)
        if konteks is None:
            return None, 0
        baris = kon.execute("SELECT gagal_beruntun FROM ortu_pin WHERE id_akun = ?", (konteks.id_ortu,)).fetchone()
    return konteks, 0 if baris is None else baris[0]


def _get_kunci(penangan, principal) -> None:
    if _ortu(principal):
        return _alihkan(penangan, halaman.RUTE_BERANDA)
    if not _murid_kuki(principal):
        return _tidak_ada_get(penangan)
    konteks, gagal = _keadaan_kunci(penangan._ambil_token())
    if konteks is not None:
        return _kirim(penangan, halaman.halaman_kunci(
            terkunci=gagal >= ortu.BATAS_GAGAL_PIN, sandi_diganti=not konteks.pin_berlaku))
    if mode_anak_aktif(penangan):
        return _kirim(penangan, halaman.halaman_tidak_berlaku())
    _kirim(penangan, halaman.halaman_kunci_biasa())


# ── POST: PIN ────────────────────────────────────────────────────────────


def _isian_pin_sah(data: dict, sudah_ada: bool) -> bool:
    """Kolom yang boleh: sandi hanya saat mengganti; aksi mulai dan penanda TKA hanya saat membuat."""
    wajib = {"pin", "pin_ulang"}
    tambahan = {"sandi"} if sudah_ada else {"aksi", tka_asal.PARAMETER}
    return (wajib <= set(data) <= wajib | tambahan and data.get("aksi", AKSI_MULAI) == AKSI_MULAI
            and tka_asal.isian_sah(data))


def _form_buat_basi(data: Optional[dict], sudah_ada: bool) -> bool:
    """Form "Buat PIN" (tanpa kolom sandi) yang dikirim sesudah PIN ada, misalnya lewat tombol kembali.

    Form ganti PIN selalu membawa kolom sandi, walau kosong, jadi tidak terkena.
    """
    return sudah_ada and data is not None and _isian_pin_sah(data, False)


def _galat_pin(data: dict, sudah_ada: bool) -> str:
    if not pin_orang_tua_store.pin_sah(data["pin"]):
        return pin_orang_tua_store.PESAN_PIN_TIDAK_SAH
    if data["pin"] != data["pin_ulang"]:
        return PESAN_ULANGAN
    return PESAN_PERLU_SANDI if sudah_ada and not data.get("sandi") else ""


def _kunci_laju(penangan, principal) -> tuple:
    return RUANG_LAJU_GANTI_PIN + principal.id_akun, laju_masuk.ip_klien(penangan.headers, penangan.client_address)


def _simpan_pin(penangan, principal, data: dict) -> bool:
    """False bila sandi ditolak; tebakan sandi yang salah dihitung."""
    kunci = _kunci_laju(penangan, principal)
    try:
        with database.buka() as kon:
            layanan.atur_pin(kon, principal, data["pin"], data.get("sandi"), _kini())
    except layanan.SandiPerlu:
        if data.get("sandi"):
            laju_masuk.catat_gagal(*kunci)
        return False
    if data.get("sandi"):  # PIN pertama tidak memeriksa sandi, jadi tidak mereset hitungan
        laju_masuk.catat_berhasil(*kunci)
    return True


def _masuk_mode_anak(penangan, principal, token: str, tujuan: str = TUJUAN_MULAI) -> None:
    """Catat aktivitas kontak di sini juga: kembali dengan PIN membuat orang tua bisa tidak pernah login ulang."""
    import auth_http
    auth_http.catat_aktivitas(principal)
    _alihkan(penangan, tujuan, token)


def _mulai_satu_anak(penangan, principal, dari_tka: bool) -> None:
    """Sesudah PIN pertama: langsung mode anak bila tepat satu anak, selain itu ke beranda.

    Bila TKA dibuka dan ada anak kelas 6 atau datang dari tryout TKA: ke halaman bahan TKA, sesi tetap orang tua.
    """
    with database.buka() as kon:
        anak = layanan.daftar_anak(kon, principal.id_akun)
        ke_bahan = _bahan_tka_untuk(anak, dari_tka)
        token = (layanan.mulai_mode_anak(kon, principal, penangan._ambil_token(), anak[0].siswa_id)
                 if len(anak) == 1 and not ke_bahan else None)
    if ke_bahan:
        return _alihkan(penangan, halaman.RUTE_BAHAN_TKA)
    if token is None:
        return _alihkan(penangan, halaman.RUTE_BERANDA)
    _masuk_mode_anak(penangan, principal, token)


def _post_pin(penangan, principal) -> None:
    if not _ortu(principal):
        return tidak_ada_post(penangan)
    data = _baca_form(penangan)
    with database.buka() as kon:
        sudah_ada = ortu.ada_pin(kon, principal.id_akun)
    if _form_buat_basi(data, sudah_ada):  # tidak menjalankan aksi apa pun: PIN, sesi, dan hitungan laju tetap
        return _alihkan(penangan, halaman.RUTE_BERANDA)
    if data is None or not _isian_pin_sah(data, sudah_ada):
        return _tolak_isian(penangan)
    galat = _galat_pin(data, sudah_ada)
    dari_tka = tka_asal.dari_form(data)
    if galat:
        return _kirim(penangan, _halaman_pin(principal, galat, dari_tka), 400)
    if sudah_ada and laju_masuk.sedang_diblokir(*_kunci_laju(penangan, principal)):
        return _kirim(penangan, _halaman_pin(principal, PESAN_LAJU), 429)
    if not _simpan_pin(penangan, principal, data):
        return _kirim(penangan, _halaman_pin(principal, PESAN_SANDI_SALAH))
    if data.get("aksi") == AKSI_MULAI:
        return _mulai_satu_anak(penangan, principal, dari_tka)
    _alihkan(penangan, halaman.RUTE_BERANDA)


# ── POST: mulai dan kembali ──────────────────────────────────────────────


def _tujuan_mulai(data: Optional[dict]) -> Optional[str]:
    """Alamat sesudah serah terima, hanya dari daftar tetap (tidak pernah dari permintaan); None = isian tidak sah."""
    if data == {}:
        return TUJUAN_MULAI
    if data is None or set(data) != {"ke"}:
        return None
    if data["ke"] in tka_bahan_pages.TUJUAN_TRYOUT:
        return tka_bahan_pages.TUJUAN_TRYOUT[data["ke"]] if tka_soal.terbuka() else None
    if data["ke"] in tka_bahan_pages.TUJUAN_BINDO:
        tayang = tka_soal.terbuka() and tka_mapel.BAHASA_INDONESIA.terbuka()
        return tka_bahan_pages.TUJUAN_BINDO[data["ke"]] if tayang else None
    return akun_ortu_ruang.TUJUAN_ANAK.get(data["ke"])


def _post_mulai(penangan, principal, id_teks: str) -> None:
    if not _ortu(principal):
        return tidak_ada_post(penangan)
    tujuan = _tujuan_mulai(_baca_form(penangan))
    if tujuan is None:
        return _tolak_isian(penangan)
    if _POLA_ID.fullmatch(id_teks) is None:
        return tidak_ada_post(penangan)
    try:
        with database.buka() as kon:
            token = layanan.mulai_mode_anak(kon, principal, penangan._ambil_token(), int(id_teks))
    except layanan.PinBelumAda:
        return _alihkan(penangan, halaman.RUTE_PIN)
    if token is None:
        return tidak_ada_post(penangan)
    _masuk_mode_anak(penangan, principal, token, tujuan)


def _kembali(penangan, data: dict) -> layanan.HasilKembali:
    token = penangan._ambil_token()
    if "pin" in data:
        return layanan.kembali_dengan_pin(token, data["pin"], _kini())
    ip = laju_masuk.ip_klien(penangan.headers, penangan.client_address)
    return layanan.kembali_dengan_sandi(token, data["sandi"], ip, _kini())


def _galat_kunci(status: str, sisa: int) -> Optional[tuple]:
    """Banner untuk status gagal; PIN terkunci sudah punya banner sendiri di halaman."""
    if status == layanan.PIN_SALAH:
        return halaman.galat_pin_salah(sisa)
    return {layanan.SANDI_SALAH: halaman.GALAT_SANDI, layanan.LAJU_PENUH: halaman.GALAT_LAJU}.get(status)


def _kirim_gagal_kunci(penangan, status: str) -> None:
    konteks, gagal = _keadaan_kunci(penangan._ambil_token())
    if status == layanan.TIDAK_BERLAKU or konteks is None:
        return _kirim(penangan, halaman.halaman_tidak_berlaku())
    isi = halaman.halaman_kunci(
        galat=_galat_kunci(status, ortu.BATAS_GAGAL_PIN - gagal),
        terkunci=gagal >= ortu.BATAS_GAGAL_PIN, sandi_diganti=not konteks.pin_berlaku,
        buka_sandi=status in (layanan.SANDI_SALAH, layanan.LAJU_PENUH),
    )
    _kirim(penangan, isi, 429 if status == layanan.LAJU_PENUH else 200)


def _post_kunci(penangan, principal) -> None:
    if _ortu(principal):
        return _alihkan(penangan, halaman.RUTE_BERANDA)
    if not _murid_kuki(principal):
        return tidak_ada_post(penangan)
    data = _baca_form(penangan)
    if data is None or set(data) not in ({"pin"}, {"sandi"}):
        return _tolak_isian(penangan)
    hasil = _kembali(penangan, data)
    if hasil.status == layanan.BERHASIL:
        return _alihkan(penangan, halaman.RUTE_BERANDA, hasil.token)
    _kirim_gagal_kunci(penangan, hasil.status)


def _anak_tidak_ada_post(penangan, _principal) -> None:
    tidak_ada_post(penangan)


# ── Dispatch ─────────────────────────────────────────────────────────────


_RUTE_GET = {
    halaman.RUTE_BERANDA: _get_beranda, halaman.RUTE_PIN: _get_pin, halaman.RUTE_KUNCI: _get_kunci,
    halaman.RUTE_SELESAI_DAFTAR: _get_selesai_daftar,
}
_RUTE_POST = {halaman.RUTE_PIN: _post_pin, halaman.RUTE_KUNCI: _post_kunci}


def _jalankan(penangan, proses) -> bool:
    principal = penangan._principal()
    if principal is None:
        _alihkan(penangan, "/masuk")
    else:
        proses(penangan, principal)
    return True


def tangani_get(penangan, jalur: str) -> bool:
    """Jalur anak yang sampai di sini tidak lolos `akun_ortu_ruang.siapkan`: bukan miliknya atau di luar ruang."""
    import akun_ortu_kelola_http as kelola  # modul itu memakai pembantu di sini
    proses = _RUTE_GET.get(jalur) or kelola.rute_get(jalur)
    if proses is None and jalur.startswith(_AWALAN_ANAK):
        proses = _bukan_ortu_get
    return False if proses is None else _jalankan(penangan, proses)


def tangani_post(penangan, jalur: str) -> bool:
    """Dipanggil sesudah cek asal-sama dispatcher."""
    import akun_ortu_kelola_http as kelola
    proses = _RUTE_POST.get(jalur) or kelola.rute_post(jalur)
    cocok = _POLA_MULAI.fullmatch(jalur)
    if cocok is not None:
        proses = functools.partial(_post_mulai, id_teks=cocok.group(1))
    elif proses is None and jalur.startswith(_AWALAN_ANAK):
        proses = _anak_tidak_ada_post
    return False if proses is None else _jalankan(penangan, proses)
