"""Halaman orang tua tanpa login: `GET/POST /ortu/<token>` (satu tautan tetap per anak, dibuat dan dikirim sistem).

Isi = halaman orang tua yang sama dengan menu Orang tua di akun murid (`orang_tua_http.isi_halaman`), tanpa blok
PIN dan tanpa form (tombol aksi uang/akun hanya ada di akun murid), dengan pemberitahuan "Halaman ini khusus orang
tua <nama>". Jalur ini hanya membaca basis data (`baca_saja`), tanpa penulisan apa pun. Satu-satunya tombol di jalur
ini adalah tombol salin pertanyaan (`type="button"`, tanpa form dan tanpa tulis) di contoh "Sering salah" bila sakelar
`ortu_bantu_ai_aktif` hidup.

PIN tirai (plan 2 Des 2026 tahap 2): bila anak punya PIN, GET tanpa tirai terbuka hanya mendapat form PIN tanpa data
anak. POST ke path yang SAMA (sub-path dihitung token gagal) memeriksa: token tautan (sama dengan GET), asal sama
(`web._asal_sama_post` sebelum dispatcher), token form `tirai_tautan` (CSRF, 15 menit, terikat tautan + anak),
laju PIN yang SAMA dengan akun anak (`orang_tua_http._kunci_laju`: per anak + IP, 5 gagal / 15 menit, diblokir tanpa
PBKDF2), lalu PIN. Benar -> 303 ke GET yang sama dengan cookie `ortu_tirai` (HttpOnly, SameSite=Strict, Path tautan
ini) yang dicocokkan ke store memori `tirai_tautan` (30 menit). Salah -> form + pesan generik. Anak tanpa PIN: POST
langsung 303 tanpa efek. Admin menghapus PIN menutup tirai tautan anak itu.

Urutan: gerbang, lalu jalur harus kanonis (path mentah sama dengan jalur; `/ortu/<token>/` dan `;x` ditolak
walau dispatcher membuangnya), lalu MAC diperiksa TANPA menyentuh basis data, baru pencarian handle. Hanya token
yang gagal yang dihitung per IP dan dapat 429; token sah tidak pernah kena 429. Semua kegagalan token dijawab 404
dengan isi identik dengan rute tak dikenal. Tidak ada sesi login dan tidak ada kueri tulis.
"""

from __future__ import annotations

import html
import logging
import re
import sqlite3
import urllib.parse
from typing import Optional

import auth
import daftar_anak_gate
import database
import guru_status
import ip_klien
import laju_masuk
import orang_tua_http
import orang_tua_pages
import pin_orang_tua_store as pin_store
import students
import support_pages
import tautan_ortu_dasar as dasar
import tautan_ortu_laju as laju
import tautan_ortu_token as tok
import tirai_tautan

_log = logging.getLogger(__name__)
AWALAN = "/ortu/"
BLOK_PIN = orang_tua_http.BLOK_PIN_TANPA_SESI
JANGKAR_MAIN = "<main id=utama class=murid-kanvas-st>"
POLA_FORM = re.compile(r"<form\b[^>]*>.*?</form\s*>", re.IGNORECASE | re.DOTALL)
SISA_FORM = re.compile(r"</?form\b", re.IGNORECASE)
GALAT_TIDAK_DIHITUNG = (tok.KunciTidakAda, sqlite3.Error, OSError)
HALAMAN_TIDAK_ADA = support_pages.halaman_pesan("404", "<h1>Halaman tidak ada</h1>")  # sama dengan rute tak dikenal
HALAMAN_LAJU = support_pages.halaman_pesan("429", "<h1>Coba lagi beberapa menit lagi</h1>")
COPY_FORM_KEDALUWARSA = "Form sudah kedaluwarsa. Masukkan PIN lagi, ya."
KODE_FORM_TIDAK_SAH = 403


def _milik_modul(jalur: str) -> bool:
    """Hanya jalur dengan sisa tidak kosong setelah `/ortu/`. `/ortu` dan `/ortu/` tetap milik alias lama."""
    return jalur.startswith(AWALAN) and len(jalur) > len(AWALAN)


def _kanonis(penangan, jalur: str) -> bool:
    """Path mentah harus sama persis dengan jalur yang diterima; tidak bergantung pada rstrip dispatcher."""
    mentah = urllib.parse.urlsplit(getattr(penangan, "path", "") or "").path
    return mentah == jalur


def _tidak_ada(penangan) -> None:
    penangan._kirim_tautan(HALAMAN_TIDAK_ADA, 404)


def _ip(penangan) -> str:
    return ip_klien.ip_klien(penangan.headers, penangan.client_address)


def halaman_dikunci(nama: str) -> bytes:
    """Pengganti halaman untuk anak yang punya PIN tirai: tanpa data, hanya arahan ke menu di aplikasi."""
    badan = ("<h1>Halaman ini dikunci PIN</h1><p>Khusus orang tua " + html.escape(nama)
             + ". Buka lewat menu Orang tua di aplikasi Jagomat setelah masuk.</p>")
    return support_pages.halaman_pesan("Halaman dikunci", badan)


def _pemberitahuan(nama: str) -> str:
    return ('<div class="funnel-alur-st"><p>Halaman ini khusus orang tua ' + html.escape(nama)
            + '. Mohon tidak dibagikan ke grup.</p></div>')


def _bersihkan(teks: str, nama: str) -> Optional[str]:
    """Buang blok PIN (tepat satu kali) dan semua form, lalu sisipkan pemberitahuan di jangkar.

    None (gagal tertutup) bila jangkar atau blok PIN tidak tepat, atau bila masih ada `<form`/`</form` yang tak
    tertutup setelah pembuangan. Form di luar blok PIN (kelas, Latihan Harian) hanya dibuang, tidak menggagalkan.
    """
    if teks.count(BLOK_PIN) != 1 or teks.count(JANGKAR_MAIN) != 1:
        return None
    tanpa_form = POLA_FORM.sub("", teks.replace(BLOK_PIN, "", 1))
    if SISA_FORM.search(tanpa_form):
        return None
    return tanpa_form.replace(JANGKAR_MAIN, JANGKAR_MAIN + _pemberitahuan(nama), 1)


def _siswa_akun(akun: dict) -> Optional[int]:
    try:
        return int(akun.get("siswa_id"))
    except (TypeError, ValueError):
        return None


def _akun_murid_aktif(akun: dict, siswa_id: int) -> bool:
    id_akun = akun.get("id_akun")
    return (
        akun.get("peran") == "murid"
        and _siswa_akun(akun) == siswa_id
        and akun.get("dinonaktifkan") is not True
        and not guru_status.nonaktif_admin(akun)
        and isinstance(id_akun, str) and bool(id_akun)
    )


def _id_akun_murid(kon, siswa_id: int) -> Optional[str]:
    """id akun murid aktif yang terikat ke anak ini, atau None. Nama login dari `students`, lalu akunnya."""
    pengguna = students.akun_murid_dari_siswa(kon, siswa_id)
    if pengguna is None:
        return None
    akun = auth.cari_akun(pengguna)
    if akun is None or not _akun_murid_aktif(akun, siswa_id):
        return None
    return akun["id_akun"]


def _nama_anak(kon, siswa_id: int) -> str:
    baris = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return "" if baris is None else baris["nama"]


def form_pin(jalur: str, siswa_id: int, galat: str = "") -> bytes:
    """Form PIN tautan: tanpa data anak; action = jalur tautan ini, token form terikat tautan + anak."""
    bearer = jalur[len(AWALAN):]
    return orang_tua_pages.halaman_pin(galat, aksi=jalur, token_form=tirai_tautan.buat_token_form(bearer, siswa_id),
                              kembali=False)


def _tirai_terbuka(penangan, jalur: str, siswa_id: int) -> bool:
    nilai = tirai_tautan.baca_cookie(getattr(penangan, "headers", None))
    return tirai_tautan.terbuka(nilai, jalur[len(AWALAN):], siswa_id)


def _halaman_anak(siswa_id: int, penangan=None, jalur: str = "") -> Optional[bytes]:
    """Halaman untuk anak ini (baca saja), atau None bila akun murid aktifnya tidak ada.

    Anak ber-PIN: form PIN, kecuali cookie tirai tautan ini terbuka untuk anak ini.
    """
    with database.buka() as kon:
        id_akun = _id_akun_murid(kon, siswa_id)
        if id_akun is None:
            return None
        nama = _nama_anak(kon, siswa_id)
        if pin_store.ada_pin(kon, siswa_id) and not (penangan is not None and _tirai_terbuka(penangan, jalur, siswa_id)):
            return form_pin(jalur, siswa_id) if penangan is not None else halaman_dikunci(nama)
        ctx = orang_tua_http.konteks_tautan(id_akun, siswa_id)
        teks = orang_tua_http.isi_halaman(kon, ctx, ada_pin=False, baca_saja=True).decode("utf-8")
    hasil = _bersihkan(teks, nama)
    return None if hasil is None else hasil.encode("utf-8")


def _halaman_untuk(siswa_id: int, penangan=None, jalur: str = "") -> Optional[bytes]:
    """Galat apa pun menjawab 404 tanpa isi; hanya jenis galat yang dicatat, tanpa token dan tanpa data."""
    try:
        return _halaman_anak(siswa_id, penangan, jalur)
    except Exception as galat:  # tautan publik: kegagalan tidak boleh membocorkan isi atau token
        _log.warning("halaman tautan orang tua gagal: %s", type(galat).__name__)
        return None


def _siswa_dari_jalur(penangan, jalur: str) -> Optional[int]:
    """Anak pemilik token, atau None bila token gagal (bentuk, bukan kanonis, MAC, atau tak ada/dicabut)."""
    if not _kanonis(penangan, jalur):
        return None
    token = jalur[len(AWALAN):]
    if not dasar.mac_token_sah(token):
        return None
    return dasar.siswa_dari_token(token)


def _tolak_gagal(penangan, ip: str) -> bool:
    """Token gagal: IP yang sudah diblokir dapat 429 tanpa menambah hitungan; selain itu dihitung lalu 404."""
    if laju.diblokir(ip):
        penangan._kirim_tautan(HALAMAN_LAJU, 429)
    else:
        laju.catat_gagal(ip)
        _tidak_ada(penangan)
    return True


def tangani_get(penangan, jalur: str) -> bool:
    """GET `/ortu/<token>` tanpa login. False bila jalur bukan milik modul ini (termasuk `/ortu` dan `/ortu/`)."""
    if not _milik_modul(jalur):
        return False
    if not daftar_anak_gate.aktif():
        _tidak_ada(penangan)
        return True
    try:
        siswa_id = _siswa_dari_jalur(penangan, jalur)
    except GALAT_TIDAK_DIHITUNG as galat:  # kunci atau basis data rusak: 404 tanpa dihitung sebagai token gagal
        _log.warning("tautan orang tua tidak bisa diperiksa: %s", type(galat).__name__)
        _tidak_ada(penangan)
        return True
    if siswa_id is None:
        return _tolak_gagal(penangan, _ip(penangan))
    isi = _halaman_untuk(siswa_id, penangan, jalur)
    if isi is None:
        _tidak_ada(penangan)
        return True
    penangan._kirim_tautan(isi, 200)
    return True


def _siswa_atau_tolak(penangan, jalur: str) -> Optional[int]:
    """Anak pemilik token, atau None setelah respons penolakan (404/429) dikirim."""
    if not daftar_anak_gate.aktif():
        _tidak_ada(penangan)
        return None
    try:
        siswa_id = _siswa_dari_jalur(penangan, jalur)
    except GALAT_TIDAK_DIHITUNG as galat:
        _log.warning("tautan orang tua tidak bisa diperiksa: %s", type(galat).__name__)
        _tidak_ada(penangan)
        return None
    if siswa_id is None:
        _tolak_gagal(penangan, _ip(penangan))
    return siswa_id


def _alihkan(penangan, jalur: str, cookie: Optional[str] = None) -> None:
    """303 ke GET tautan yang sama; header privat sama dengan respons tautan."""
    penangan.send_response(303)
    penangan.send_header("Location", jalur)
    if cookie is not None:
        penangan.send_header("Set-Cookie", cookie)
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.send_header("X-Robots-Tag", "noindex, nofollow")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _https(penangan) -> bool:
    cek = getattr(penangan, "_di_https", None)
    return bool(cek()) if callable(cek) else False


def _proses_pin(penangan, jalur: str, siswa_id: int, data: dict) -> None:
    """Gerbang PIN berurutan; tanpa tulisan basis data. Respons selalu dikirim di sini."""
    with database.buka() as kon:
        if _id_akun_murid(kon, siswa_id) is None:
            _tidak_ada(penangan)
            return
        if not pin_store.ada_pin(kon, siswa_id):
            _alihkan(penangan, jalur)
            return
        bearer = jalur[len(AWALAN):]
        if not tirai_tautan.token_form_sah(data.get("token"), bearer, siswa_id):
            penangan._kirim_tautan(form_pin(jalur, siswa_id, COPY_FORM_KEDALUWARSA), KODE_FORM_TIDAK_SAH)
            return
        kunci = orang_tua_http._kunci_laju(penangan, siswa_id)
        if laju_masuk.sedang_diblokir(*kunci):
            penangan._kirim_tautan(form_pin(jalur, siswa_id, orang_tua_pages.COPY_PIN_DIBLOKIR),
                                   orang_tua_http.KODE_DIBLOKIR)
            return
        if not pin_store.periksa_pin(kon, siswa_id, data.get("pin")):
            laju_masuk.catat_gagal(*kunci)
            penangan._kirim_tautan(form_pin(jalur, siswa_id, orang_tua_pages.COPY_PIN_SALAH),
                                   orang_tua_http.KODE_PIN_SALAH)
            return
    laju_masuk.catat_berhasil(*kunci)
    nilai = tirai_tautan.buka(bearer, siswa_id)
    _alihkan(penangan, jalur, tirai_tautan.header_cookie(nilai, jalur, _https(penangan)))


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/ortu/<token>` (PIN tirai). False bila jalur bukan milik modul ini. Asal sama sudah dicek dispatcher."""
    if not _milik_modul(jalur):
        return False
    siswa_id = _siswa_atau_tolak(penangan, jalur)
    if siswa_id is None:
        return True
    from kontak_http import _baca_form
    data = _baca_form(penangan)
    if data is None:
        _tidak_ada(penangan)
        return True
    try:
        _proses_pin(penangan, jalur, siswa_id, data)
    except Exception as galat:  # tautan publik: kegagalan tidak boleh membocorkan isi atau token
        _log.warning("PIN tautan orang tua gagal: %s", type(galat).__name__)
        if not getattr(penangan, "_sudah_menjawab", False):
            _tidak_ada(penangan)
    return True
