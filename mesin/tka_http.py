"""Rute GET Tryout TKA kelas 6: `/tka`, tryout, kunci, halaman bahan, dan berkas PDF.

Dipanggil sebelum palang guru. Selama `tka_soal.terbuka()` False, atau untuk jalur yang tidak dikenal, mengembalikan
False sehingga responsnya sama persis dengan rute tak dikenal. Tidak ada POST. Satu-satunya data keluarga ialah nama
anak milik orang tua itu sendiri di halaman bahan, dibaca oleh `akun_ortu_http`.
Jawaban anak tidak pernah dikirim ke server; kunci hanya lewat `/tka/kunci/<n>`.

Akses: `/tka` dan tryout 1 publik; tryout 2-3, bahan, dan berkas butuh identitas (peran apa pun). Sesi orang tua tidak
pernah menampilkan tryout: dialihkan ke bahan, lalu masuk mode anak lewat `akun_ortu_http`.
Meta Pixel hanya di `/tka` (lewat `funnel_http`, untuk anonim dari `?dari=iklan`).
"""
from __future__ import annotations

import json
import re
import urllib.parse
from typing import Optional

import auth
import funnel_http
import pantauan_asal
import pantauan_kunjungan
import tka_asal
import tka_bahan
import tka_soal

JALUR = "/tka"
JALUR_BAHAN = "/tka/bahan"
HALAMAN_LANDING = "tka"
HALAMAN_TRYOUT = "tka_tryout"
HALAMAN_SELESAI = "tka_selesai"
TRYOUT_PUBLIK = 1  # satu-satunya yang tanpa daftar, dan yang dihitung di pantauan

_POLA_TRYOUT = re.compile(r"/tka/tryout/([123])")
_POLA_KUNCI = re.compile(r"/tka/kunci/([123])")
_POLA_BERKAS = re.compile(r"/tka/berkas/([a-z-]+)\.pdf")


def _anonim(penangan) -> bool:
    return penangan._identitas() is None


def _orang_tua(penangan) -> bool:
    identitas = penangan._identitas()
    return identitas is not None and identitas[1] == auth.PERAN_ORANG_TUA


def _alihkan(penangan, tujuan: str) -> bool:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
    return True


def _ke_daftar(penangan) -> bool:
    sumber = pantauan_asal.sumber_dari_jalur(penangan.path)
    tambahan = "" if sumber == pantauan_asal.SUMBER_BAWAAN else "&%s=%s" % (pantauan_asal.PARAMETER, sumber)
    return _alihkan(penangan, tka_asal.tandai("/daftar") + tambahan)


def _kirim_isi(penangan, isi: bytes, header: tuple) -> bool:
    penangan.send_response(200)
    for nama, nilai in header + (("Content-Length", str(len(isi))), ("X-Content-Type-Options", "nosniff")):
        penangan.send_header(nama, nilai)
    penangan.end_headers()
    penangan.wfile.write(isi)
    return True


def _landing(penangan) -> bool:
    import tka_landing_pages

    isi = tka_landing_pages.halaman(funnel_http._dukungan(), funnel_http._harga_kelas_aktif())
    funnel_http._kirim_funnel(penangan, isi, halaman_depan=True)
    pantauan_kunjungan.catat(penangan, HALAMAN_LANDING)
    return True


def _tryout(penangan, nomor: int) -> bool:
    if nomor != TRYOUT_PUBLIK and _anonim(penangan):
        return _ke_daftar(penangan)
    if _orang_tua(penangan):  # anak tidak boleh memegang HP dengan sesi orang tua: pilih anak dulu, lalu mode anak
        return _alihkan(penangan, JALUR_BAHAN)
    import tka_tryout_pages

    isi = tka_tryout_pages.halaman(
        nomor, tka_soal.publik(nomor), sidik=tka_soal.sidik(nomor),
        sumber=pantauan_asal.sumber_dari_jalur(penangan.path), contoh=tka_soal.contoh(nomor),
        punya_akun=not _anonim(penangan))
    funnel_http._kirim_funnel(penangan, isi)
    if nomor == TRYOUT_PUBLIK:
        pantauan_kunjungan.catat(penangan, HALAMAN_TRYOUT)
    return True


def _muat_ulang(jalur: str) -> bool:
    """Peramban meminta kunci lagi untuk hasil yang sudah selesai (`ulang=1`)."""
    return urllib.parse.parse_qs(urllib.parse.urlparse(jalur).query).get("ulang") == ["1"]


def _kunci(penangan, nomor: int) -> bool:
    if nomor != TRYOUT_PUBLIK and _anonim(penangan):
        return _ke_daftar(penangan)
    isi = json.dumps(tka_soal.kunci(nomor), ensure_ascii=False).encode("utf-8")
    _kirim_isi(penangan, isi, (("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")))
    if nomor == TRYOUT_PUBLIK and not _muat_ulang(penangan.path):
        pantauan_kunjungan.catat(penangan, HALAMAN_SELESAI)
    return True


def _bahan(penangan) -> bool:
    identitas = penangan._identitas()
    if identitas is None:
        return _alihkan(penangan, "/masuk")
    import akun_ortu_http
    import tka_bahan_pages
    import tka_tawaran

    anak = akun_ortu_http.anak_untuk_tryout(penangan)
    tersedia = frozenset(kode for kode in tka_bahan.BERKAS if tka_bahan.ada(kode))
    isi = tka_bahan_pages.halaman(
        identitas[1], tersedia, tka_soal.pratinjau(), anak=anak,
        mode_anak=akun_ortu_http.mode_anak_aktif(penangan), tawaran=tka_tawaran.untuk(anak),
        sidik={nomor: tka_soal.sidik(nomor) for nomor in tka_soal.NOMOR_TRYOUT})
    penangan._kirim_privat(isi)
    return True


def _berkas(penangan, kode: str) -> bool:
    """False (= 404 rute tak dikenal) untuk kode di luar allowlist atau berkas yang belum ada."""
    if kode not in tka_bahan.BERKAS:
        return False
    if _anonim(penangan):
        return _alihkan(penangan, "/masuk")
    isi = tka_bahan.baca(kode)
    if isi is None:
        return False
    return _kirim_isi(penangan, isi, (
        ("Content-Type", "application/pdf"),
        ("Content-Disposition", 'inline; filename="%s.pdf"' % kode),
        ("Cache-Control", "private, no-store"),
    ))


_RUTE_TETAP = {JALUR: _landing, JALUR_BAHAN: _bahan}
_RUTE_POLA = (
    (_POLA_TRYOUT, _tryout, int),
    (_POLA_KUNCI, _kunci, int),
    (_POLA_BERKAS, _berkas, str),
)


def _cocokkan(jalur: str) -> Optional[tuple]:
    """(penangani, argumen tambahan) untuk jalur di bawah `/tka`; None bila tidak dikenal."""
    if jalur in _RUTE_TETAP:
        return _RUTE_TETAP[jalur], ()
    for pola, proses, ubah in _RUTE_POLA:
        cocok = pola.fullmatch(jalur)
        if cocok is not None:
            return proses, (ubah(cocok.group(1)),)
    return None


def tangani_get(penangan, jalur: str) -> bool:
    """False bila bukan rute TKA, tidak dikenal, atau TKA masih tertutup."""
    if jalur != JALUR and not jalur.startswith(JALUR + "/"):
        return False
    if not tka_soal.terbuka():
        return False
    cocok = _cocokkan(jalur)
    if cocok is None:
        return False
    proses, argumen = cocok
    return proses(penangan, *argumen)
