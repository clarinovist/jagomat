"""P3 tahap 3c: POST `/guru/anak/<sid>/sesi` untuk tab "Latihan & Diagnosis" Panel Guru v2.

Satu-satunya tulis baru di tab ini. Sesi dibuat lewat layanan lama yang sama (`teacher_pages.buat_sesi_seed_baru`
dan `database.buat_sesi_diagnostik`). Urutan gerbang: guru -> sakelar v2 -> id ASCII -> laju -> isian -> `guru_akses`
(404 identik) -> token (403) -> `kembali` allow-list -> aturan isian (400 tanpa efek) -> tulis dalam transaksi.
Prefiks ini bukan `/sesi/`, jadi cek asal `_asal_sama_post` tetap berlaku.
"""
from __future__ import annotations

import logging
import random
import re
import sqlite3
from contextlib import closing
from typing import Tuple

import admin_store
import database
import form_token
import guru_akses
import guru_diagnosis_baca as diag
import guru_jadwal_http as jadwal_http
import guru_murid_baca as baca
import guru_murid_http
import guru_sesi_aturan as aturan
import jadwal_store as js
import kontak_http
import lembaga_http
import question_context
import sensor_http
import teacher_pages
import topics
from learning_cycle_http import GalatForm, _batasi_laju

_log = logging.getLogger(__name__)
DOMAIN = b"guru-sesi-v2:"
SEED_MAKS = 9_999_999
_POLA_JALUR = re.compile(r"/guru/anak/([^/]+)/sesi")
_POLA_SID = re.compile(r"[1-9][0-9]{0,9}")
_POLA_ORDER = re.compile(r"/guru/murid/(kor_[0-9a-f]{32})")
_MODE_LAYANAN = {aturan.JENIS_CAMPURAN: "diagnostik", aturan.JENIS_CEPAT: "drill"}
_GALAT_BACA = (sqlite3.Error, OSError, ValueError)


def _aksi(siswa_id: int) -> str:
    return "sesi:%d" % siswa_id


def buat_token(principal, penangan, siswa_id: int) -> str:
    """Token form untuk tab Latihan & Diagnosis anak ini, terikat ke akun, sesi, dan aksi `sesi:<sid>`."""
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN, aksi=_aksi(siswa_id))


def tangani_post(penangan, jalur: str) -> bool:
    cocok = _POLA_JALUR.fullmatch(jalur)
    if cocok is None:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _v2_hidup() or not _POLA_SID.fullmatch(cocok.group(1)):
        lembaga_http._tidak_ada(penangan)
        return True
    siswa_id = int(cocok.group(1))
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return True
    isian = _baca_isian(penangan)
    if isian is None:
        penangan._tolak_isian()
        return True
    if not _boleh(principal, siswa_id):
        lembaga_http._tidak_ada(penangan)
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), isian["token"],
                                domain=DOMAIN, aksi=_aksi(siswa_id)):
        penangan._tolak_isian(403)
        return True
    tujuan = _tujuan_kembali(principal, siswa_id, isian["kembali"])
    try:
        rencana = aturan.rencana_dari_isian(isian, _tingkat_anak(siswa_id))
        sesi_id, level_pakai = _buat_sesi(siswa_id, rencana)
    except ValueError:
        penangan._tolak_isian()
        return True
    sensor_http.sesi(sesi_id, "disiapkan", pengguna=principal.pengguna, peran=principal.peran)
    pesan = _kunci_pesan(rencana.cara, rencana.level, level_pakai)
    lembaga_http._alihkan(penangan, _lokasi_setelah_buat(tujuan, rencana.cara, sesi_id, pesan))
    return True


def _v2_hidup() -> bool:
    import guru_panel_http
    return guru_murid_http.aktif() and guru_panel_http.aktif()


def _baca_isian(penangan):
    """Isian urlencoded dengan field tepat; None bila bentuknya tidak sah (wajib hilang, asing, atau terlalu besar)."""
    isian = kontak_http._baca_form(penangan)
    if isian is None:
        return None
    kunci = set(isian)
    if not aturan.FIELD_WAJIB <= kunci or not kunci <= aturan.FIELD_WAJIB | aturan.FIELD_OPSIONAL:
        return None
    return isian


def _boleh(principal, siswa_id: int) -> bool:
    try:
        with closing(baca._belajar_ro()) as kon_b:
            return guru_akses.boleh_siswa(kon_b, principal, siswa_id)
    except _GALAT_BACA as galat:
        _log.warning("guard sesi v2 tidak terbaca: %s", type(galat).__name__)
        return False


def _tujuan_kembali(principal, siswa_id: int, teks: str) -> str:
    """Hanya `/guru/anak/<sid>` atau `/guru/murid/kor_<hex>` milik anak ini; selain itu kembali ke profil anak."""
    bawaan = "/guru/anak/%d" % siswa_id
    if teks == bawaan:
        return bawaan
    cocok = _POLA_ORDER.fullmatch(teks)
    if cocok is None or not _order_milik_anak(principal, cocok.group(1), siswa_id):
        return bawaan
    return teks


def _order_milik_anak(principal, order_id: str, siswa_id: int) -> bool:
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            murid = baca.murid_milik(kon, principal.id_akun, order_id, jadwal_http._kini())
    except _GALAT_BACA:
        return False
    return murid is not None and int(murid["siswa_id"]) == siswa_id


def _level_dipakai(rencana: aturan.Rencana) -> str:
    """Level sesi Latihan: pilihan bila materi mendukungnya, selain itu profil terdekat yang didukung materi.

    profil_otomatis hanya menerima tingkat siswa (P3..P6) sebagai acuan; untuk P2 ia memakai P3, sehingga pilihan
    yang didukung materi dipakai langsung di sini.
    """
    if rencana.level in topics.ambil(rencana.topik).komposisi:
        return rencana.level
    return question_context.profil_otomatis([rencana.topik], rencana.level)


def _buat_sesi(siswa_id: int, rencana: aturan.Rencana) -> Tuple[int, str]:
    """Tulis satu sesi dalam satu transaksi; ValueError dari layanan = isian tidak bisa dipakai.

    Mengembalikan id sesi dan level yang benar-benar dipakai. Diagnostik baku memakai level pilihan; materi lain
    memakai profil terdekat yang didukung materinya, dengan level pilihan sebagai acuan.
    """
    with database.buka() as kon:
        if not kon.in_transaction:
            kon.execute("BEGIN IMMEDIATE")
        if rencana.jenis == aturan.JENIS_DIAGNOSTIK:
            sesi_id = database.buat_sesi_diagnostik(
                kon, siswa_id, seed=random.randint(1, SEED_MAKS), level=rencana.level)
            return sesi_id, rencana.level
        level = _level_dipakai(rencana)
        question_context.pastikan_materi_dibuka([rencana.topik])
        sesi_id = teacher_pages.buat_sesi_seed_baru(
            kon, siswa_id, level=level, topik=rencana.topik, mode=_MODE_LAYANAN[rencana.jenis],
            timer_mode="sesi" if rencana.durasi_menit else "tanpa",
            durasi_menit=rencana.durasi_menit or aturan.DURASI_TANPA_TIMER, timer_auto=0,
            jumlah_soal=rencana.jumlah, format_jawaban=aturan.FORMAT_BAWAAN,
        )
        return sesi_id, level


def _tingkat_anak(siswa_id: int) -> str:
    """Tingkat anak dari pembaca RO; dibaca setelah guard lolos. ValueError bila anak tidak ada."""
    with closing(baca._belajar_ro()) as kon_b:
        tingkat = diag.tingkat_anak(kon_b, siswa_id)
    if not tingkat:
        raise ValueError("anak tidak ditemukan")
    return tingkat


def _lokasi_setelah_buat(tujuan: str, cara: str, sesi_id: int, pesan: str) -> str:
    if cara == aturan.CARA_CETAK:
        return "/lembar/%d" % sesi_id
    if cara == aturan.CARA_TAUTAN:
        return "%s?tab=diagnosis&pesan=%s&sorot=%d#sesi-%d" % (tujuan, pesan, sesi_id, sesi_id)
    return "%s?tab=diagnosis&pesan=%s&sorot=%d" % (tujuan, pesan, sesi_id)


def _kunci_pesan(cara: str, level_pilihan: str, level_pakai: str) -> str:
    """Kunci PESAN untuk redirect; kunci level terdekat dibentuk dari level yang dipakai server, bukan dari klien."""
    dasar = "sesi-dibuat-tautan" if cara == aturan.CARA_TAUTAN else "sesi-dibuat"
    if level_pakai == level_pilihan:
        return dasar
    return "%s-kelas-%s" % (dasar, level_pakai[1:])
