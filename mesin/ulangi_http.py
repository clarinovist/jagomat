"""Rute HTTP murid "Ulangi soal salah" (`/murid/latihan-harian/ulangi...`; Fase E, keputusan Pemilik 30 Nov 2026, P2).

Dipanggil dari `harian_http` sesudah sakelar `LATIHAN_HARIAN`: sakelar itu mati = jalurnya 404 identik dengan jalur
murid tak dikenal. Bagian ini sendiri permanen hidup (sakelar adminnya dipensiunkan 15 Des 2026).

- GET  `/ulangi`                     303 ke layar awal Latihan Harian (halaman awal sendiri dihapus, P5 5b)
- POST `/ulangi/mulai`               form `mulai` dari kartu di layar awal; buat/lanjutkan sesi -> 303 ke soal (non-pelanggan: 303 ke awal, tanpa tulis)
- GET  `/ulangi/sesi/<id>?no=<n>`    soal ke-n, layar sesi Latihan Harian (tanpa kunci bila belum dijawab)
- POST `/ulangi/sesi/<id>/jawab`     form `no`, `pilihan`; jawab sekali -> 303 ke soal yang sama
- GET  `/ulangi/sesi/<id>/ringkasan` hasil putaran, layar ringkasan Latihan Harian

Palang: `siswa_id` HANYA dari sesi server; id sesi dari URL selalu dipasangkan dengan `siswa_id` itu. Sesi anak lain,
id tak ada/bukan angka, nomor di luar giliran = 404 byte-identik tanpa efek. Hanya pelanggan Latihan Harian
(`akses_harian` tanpa batas: langganan atau murid les) yang bisa mulai/mengerjakan; selain itu 303 ke awal tanpa tulis.
"""
from __future__ import annotations

import time
import urllib.parse
from typing import Optional

import akses_harian
import database
import harian_latihan_store as hs
import harian_pages as P
import harian_waktu
import ulangi_pages as U
import ulangi_salah as us

ULANGI_AKTIF = True
KOLOM_MULAI = frozenset({"mulai"})
KOLOM_JAWAB = frozenset({"no", "pilihan"})
_GET_AWAL, _GET_SESI, _GET_RINGKASAN, _POST_MULAI, _POST_JAWAB = "awal", "sesi", "ringkasan", "mulai", "jawab"


def aktif() -> bool:
    """Gerbang rilis: konstanta kode, dibaca saat dipanggil. Pemanggil tetap memeriksa `LATIHAN_HARIAN` lebih dulu."""
    return ULANGI_AKTIF is True


def kenali(jalur: str, method: str) -> Optional[tuple]:
    bagian = jalur.split("/")
    if bagian[:4] != ["", "murid", "latihan-harian", "ulangi"]:
        return None
    sisa = bagian[4:]
    if method == "GET":
        if sisa == []:
            return _GET_AWAL, None
        if len(sisa) == 2 and sisa[0] == "sesi":
            return _GET_SESI, sisa[1]
        if len(sisa) == 3 and sisa[0] == "sesi" and sisa[2] == "ringkasan":
            return _GET_RINGKASAN, sisa[1]
        return None
    if sisa == ["mulai"]:
        return _POST_MULAI, None
    if len(sisa) == 3 and sisa[0] == "sesi" and sisa[2] == "jawab":
        return _POST_JAWAB, sisa[1]
    return None


def _sekarang() -> int:
    return int(time.time())


def langganan(kon, siswa_id: int) -> bool:
    return akses_harian.akses(kon, siswa_id, harian_waktu.kini_baku(_sekarang())).tanpa_batas


def jalankan_get(penangan, kon, siswa_id: int, rute: tuple, jalur_penuh: str, H) -> None:
    """`H` = modul `harian_http` (pembantu 404/alihkan/angka yang sama, supaya 404 byte-identik)."""
    nama, id_mentah = rute
    plus = langganan(kon, siswa_id)
    if nama == _GET_AWAL:
        return H._alihkan(penangan, U.P.ALAMAT_AWAL)
    if not plus:
        return H._alihkan(penangan, P.ALAMAT_AWAL)
    sesi = us.ambil_sesi(kon, siswa_id, H._angka(H._POLA_ID, id_mentah))
    if nama == _GET_RINGKASAN:
        hasil = us.ringkasan(kon, siswa_id, sesi.id)
        if hasil is None:
            return H._alihkan(penangan, U.alamat_sesi(sesi.id, sesi.nomor_berikut))
        sisa = us.jumlah_menunggu(kon, siswa_id, _sekarang())
        return penangan._kirim_privat(P.halaman_ringkasan(hs.RingkasanSesi("", hasil[1], hasil[0]), judul=U.COPY_JUDUL,
                                                          kalimat_ulangi=U.kalimat_sisa(sisa)))
    nomor = H._nomor_dari_query(jalur_penuh)
    if nomor is None:
        if not sesi.berjalan:
            return H._alihkan(penangan, U.alamat_ringkasan(sesi.id))
        nomor = sesi.nomor_berikut
    soal, umpan = us.muat_soal(kon, siswa_id, sesi.id, nomor)
    penangan._kirim_privat(P.halaman_soal(sesi.id, "", soal, umpan, sesi.terjawab, rute=U.RUTE))


def post_mulai(penangan, kon, siswa_id: int, H) -> str:
    """Tujuan 303. Non-pelanggan atau antrean kosong = kembali ke awal tanpa menulis."""
    if not langganan(kon, siswa_id):
        return P.ALAMAT_AWAL
    hasil = us.mulai(kon, siswa_id, _sekarang())
    if hasil is None:
        return P.ALAMAT_AWAL
    sesi, _baru = hasil
    return U.alamat_sesi(sesi.id, sesi.nomor_berikut)


def post_jawab(penangan, kon, siswa_id: int, sesi_id: int, isian, H) -> str:
    if not langganan(kon, siswa_id):
        return P.ALAMAT_AWAL
    nomor = H._angka(H._POLA_NOMOR, isian["no"])
    us.jawab(kon, siswa_id, sesi_id, nomor, isian["pilihan"], _sekarang())
    return U.alamat_sesi(sesi_id, nomor)


def kartu_layar_awal(kon, siswa_id: int) -> str:
    """Kartu "Ulangi soal salah" untuk layar awal Latihan Harian; "" bila sakelar mati atau tidak ada isi. Hanya membaca."""
    if not aktif():
        return ""
    return U.kartu_layar_awal(us.jumlah_menunggu(kon, siswa_id, _sekarang()), us.sesi_berjalan(kon, siswa_id),
                              langganan(kon, siswa_id))
