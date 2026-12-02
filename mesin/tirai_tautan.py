"""Tirai PIN untuk halaman orang tua lewat tautan tanpa login `/ortu/<token>` (plan 2 Des 2026 tahap 2).

Dua bagian, keduanya tanpa tulisan basis data:

1. Token form PIN (CSRF): `<menit>.<hmac>` dengan kunci server tautan (`tautan_ortu_token.kunci_server`), domain
   `ortu-pin-form|`, terikat sha256 token tautan, siswa_id, dan menit pembuatan; sah `UMUR_FORM_DETIK` (15 menit).
   Token form biasa (`form_token`) tidak bisa dipakai karena terikat sesi login, sedangkan jalur ini tanpa sesi.
2. Penanda tirai terbuka: peta memori proses (Lock) berkunci sha256 nilai cookie acak -> (sha256 token tautan,
   siswa_id, habis). Cookie `ortu_tirai` HttpOnly, SameSite=Strict, Path=/ortu/<token> (Secure bila HTTPS, sama dengan
   cookie sesi). Cookie tautan A tidak membuka tautan B (sidik token beda) atau anak lain. Umur tetap 30 menit sejak
   PIN benar; restart proses menutup semua (fail-closed). Nilai cookie dan token tautan mentah tidak disimpan.

Tidak memakai `tirai_orang_tua` dengan id_akun palsu: kunci di sana terikat sesi login. PIN tirai bukan batas keamanan
data (keputusan pemilik 23 Nov 2026).
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time

import tautan_ortu_token as tok

NAMA_COOKIE = "ortu_tirai"
UMUR_TIRAI_DETIK = 30 * 60
UMUR_FORM_DETIK = 15 * 60
DETIK_PER_MENIT = 60
BATAS_ENTRI = 4096
PANJANG_NILAI_BYTE = 32
DOMAIN_FORM = b"ortu-pin-form|"

_jam = time.time  # titik suntik tes
_KUNCI = threading.Lock()
_TERBUKA: dict = {}


def _sidik(teks: str) -> str:
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def _kini(sekarang) -> float:
    return _jam() if sekarang is None else sekarang


def _teks_sah(nilai) -> bool:
    return type(nilai) is str and nilai != "" and nilai.isascii() and len(nilai) <= 256


# --- token form PIN ---------------------------------------------------------------------------------

def _mac_form(kunci: bytes, bearer: str, siswa_id: int, menit: int) -> str:
    pesan = DOMAIN_FORM + ("%s|%d|%d" % (_sidik(bearer), siswa_id, menit)).encode("ascii")
    return hmac.new(kunci, pesan, hashlib.sha256).hexdigest()


def buat_token_form(bearer: str, siswa_id: int, sekarang=None) -> str:
    """Token form PIN untuk tautan dan anak ini; melempar `KunciTidakAda` bila kunci server tidak ada."""
    menit = int(_kini(sekarang)) // DETIK_PER_MENIT
    return "%d.%s" % (menit, _mac_form(tok.kunci_server(), bearer, siswa_id, menit))


def token_form_sah(token, bearer: str, siswa_id: int, sekarang=None) -> bool:
    """True bila token dibuat untuk tautan + anak ini dalam `UMUR_FORM_DETIK` terakhir (bukan dari masa depan)."""
    if not _teks_sah(token) or token.count(".") != 1:
        return False
    menit_teks, mac = token.split(".", 1)
    if not menit_teks.isdigit() or len(menit_teks) > 12:
        return False
    menit = int(menit_teks)
    kini_menit = int(_kini(sekarang)) // DETIK_PER_MENIT
    if menit > kini_menit or (kini_menit - menit) * DETIK_PER_MENIT > UMUR_FORM_DETIK:
        return False
    try:
        harapan = _mac_form(tok.kunci_server(), bearer, siswa_id, menit)
    except tok.KunciTidakAda:
        return False
    return hmac.compare_digest(harapan, mac)


# --- penanda tirai terbuka --------------------------------------------------------------------------

def _pangkas(kini: float) -> None:
    """Jaga plafon; pemanggil memegang `_KUNCI`."""
    if len(_TERBUKA) <= BATAS_ENTRI:
        return
    for kunci in [k for k, v in _TERBUKA.items() if v[2] <= kini]:
        del _TERBUKA[kunci]
    while len(_TERBUKA) > BATAS_ENTRI:
        del _TERBUKA[min(_TERBUKA, key=lambda k: _TERBUKA[k][2])]


def buka(bearer: str, siswa_id: int, sekarang=None) -> str:
    """Buka tirai tautan ini untuk anak ini; kembalikan nilai cookie acak baru (hanya untuk header Set-Cookie)."""
    if not _teks_sah(bearer):
        raise ValueError("token tautan wajib")
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("siswa_id tidak sah")
    nilai = secrets.token_hex(PANJANG_NILAI_BYTE)
    kini = _kini(sekarang)
    with _KUNCI:
        _TERBUKA[_sidik(nilai)] = (_sidik(bearer), siswa_id, kini + UMUR_TIRAI_DETIK)
        _pangkas(kini)
    return nilai


def terbuka(nilai_cookie, bearer: str, siswa_id: int, sekarang=None) -> bool:
    """True hanya bila cookie ini dibuka untuk tautan DAN anak ini dan belum kedaluwarsa."""
    if not _teks_sah(nilai_cookie) or not _teks_sah(bearer) or type(siswa_id) is not int:
        return False
    kunci = _sidik(nilai_cookie)
    kini = _kini(sekarang)
    with _KUNCI:
        entri = _TERBUKA.get(kunci)
        if entri is None:
            return False
        if entri[2] <= kini:
            del _TERBUKA[kunci]
            return False
        return hmac.compare_digest(entri[0], _sidik(bearer)) and entri[1] == siswa_id


def tutup_siswa(siswa_id) -> None:
    """Tutup semua tirai tautan anak ini (admin menghapus PIN)."""
    if type(siswa_id) is not int:
        return
    with _KUNCI:
        for kunci in [k for k, v in _TERBUKA.items() if v[1] == siswa_id]:
            del _TERBUKA[kunci]


def header_cookie(nilai: str, jalur: str, https: bool) -> str:
    """Nilai header Set-Cookie: path terbatas ke tautan ini, HttpOnly, SameSite=Strict, umur = umur tirai."""
    bagian = ["%s=%s" % (NAMA_COOKIE, nilai), "Path=%s" % jalur, "Max-Age=%d" % UMUR_TIRAI_DETIK,
              "HttpOnly", "SameSite=Strict"]
    if https:
        bagian.append("Secure")
    return "; ".join(bagian)


def baca_cookie(headers):
    """Nilai cookie `ortu_tirai` dari header Cookie, atau None (rusak/ganda dianggap tidak ada)."""
    import http.cookies
    mentah = headers.get("Cookie", "") if headers is not None else ""
    if not mentah or mentah.count(NAMA_COOKIE + "=") != 1:
        return None
    try:
        kue = http.cookies.SimpleCookie()
        kue.load(mentah)
    except http.cookies.CookieError:
        return None
    morsel = kue.get(NAMA_COOKIE)
    return None if morsel is None else morsel.value


def _reset() -> None:  # khusus test
    with _KUNCI:
        _TERBUKA.clear()
