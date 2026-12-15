"""Pembuat sesi cek PG berurutan tetap (blueprint 20 soal), tanpa mengubah berkas ber-hash.

Meniru `session_store.buat_sesi_gabungan` untuk format pilihan ganda, dengan satu beda: komposisi
paket ad-hoc diganti urutan blueprint (`cek_materi.urutan_template`), sehingga dua puluh template
berbeda tampil persis berurutan (generator hanya mengacak bila ada template berulang dan hanya
memotong bila `jumlah_soal` diberikan). Kolom `sesi.topik` memakai id `gabungan:` asli dari topik
pemilik supaya semua pembaca lama (`topics.dari_sesi`, laporan, halaman guru) tetap bekerja.
Hanya dipanggil `cek_gratis` di transaksi pemanggil (SAVEPOINT lokal, tanpa commit).
"""
from __future__ import annotations

import dataclasses

import cek_materi
import topics

FORMAT = "pilihan_ganda"
_SAVEPOINT = "cek_sesi_blueprint"


# Syarat parameter khusus cek PG (keputusan Pemilik 29 Nov 2026, kelas 6 opsi b): lingkaran hanya
# jari-jari kelipatan 7 sampai 42 cm, jadi π = 22/7 dan kunci bulat. Parameter tetap dibuat sampler
# topik pemilik (penanda versi katalog ikut), hanya undian yang tidak memenuhi syarat diulang.
#
# Soal pembuka (tingkat 1) memakai angka lebih ringan (keputusan Pemilik 15 Des 2026): perkalian
# nomor 1 kelas 3 dan 4, serta pecahan nomor 2 kelas 2 tanpa bentuk dua langkah ("sisa"). Kunci
# `(template, level)` berlaku untuk kelas itu saja dan menang atas kunci template polos.
MAKS_KALI_PEMBUKA = {"P3": (25, 6), "P4": (40, 9)}


def _kali_pembuka(level):
    maks_a, maks_b = MAKS_KALI_PEMBUKA[level]
    return lambda p: p["a"] <= maks_a and p["b"] <= maks_b


SYARAT_PARAMETER = {
    "lingkaran_keliling_luas": lambda p: p["r"] % 7 == 0 and p["r"] <= 42,
    ("perkalian_dasar", "P3"): _kali_pembuka("P3"),
    ("perkalian_dasar", "P4"): _kali_pembuka("P4"),
    ("pecahan_setengah", "P2"): lambda p: p["varian"] != "sisa",
}
BATAS_UNDI_SYARAT = 2000


def _parameter_bersyarat(parameter_untuk):
    def parameter(template_id, rng, level):
        syarat = SYARAT_PARAMETER.get((template_id, level)) or SYARAT_PARAMETER.get(template_id)
        for _ in range(BATAS_UNDI_SYARAT if syarat else 1):
            hasil = parameter_untuk(template_id, rng, level)
            if syarat is None or syarat(hasil):
                return hasil
        raise ValueError(f"parameter {template_id} untuk cek tidak ditemukan")
    return parameter


def paket_blueprint(kelas: int):
    """Paket ad-hoc: gabungan topik pemilik dengan komposisi = urutan blueprint kelas ini."""
    level = cek_materi.LEVEL_KELAS[kelas]
    dasar = topics.gabungan(list(cek_materi.pemilik_topik(kelas)))
    urutan = cek_materi.urutan_template(kelas)
    return dataclasses.replace(dasar, komposisi={level: urutan}, komposisi_writer=None,
                               profil={level: {}},
                               parameter_untuk=_parameter_bersyarat(dasar.parameter_untuk)), dasar.id, level


def _bervariasi(soal):
    """Soal yang sama dengan kalimat/nama bervariasi untuk snapshot cek baru (parameter, kunci, malrule tetap)."""
    import variasi_kalimat

    teks = variasi_kalimat.untuk_snapshot_baru(soal)
    return soal if teks is None else dataclasses.replace(soal, teks=teks)


def buat_sesi(kon, siswa_id: int, kelas: int, seed: int) -> int:
    """Buat sesi PG 20 soal berurutan blueprint; mengembalikan sesi_id. Gagal = tidak ada yang tertulis."""
    import choice_store
    import database
    from choice_generation import buat_lembar_pilihan
    from question_context import pastikan_materi_dibuka

    paket, id_topik, level = paket_blueprint(kelas)
    pastikan_materi_dibuka(list(cek_materi.pemilik_topik(kelas)))
    choice_store.validasi_format(FORMAT)
    lembar = buat_lembar_pilihan(seed, level=level, topik=paket)
    if tuple(s.template_id for s in lembar.soal) != cek_materi.urutan_template(kelas):
        raise ValueError("Cek gagal disusun; coba lagi nanti.")
    kon.execute("SAVEPOINT " + _SAVEPOINT)
    try:
        cur = kon.execute(
            """INSERT INTO sesi (siswa_id, seed, topik, level, mode,
                                 timer_mode, durasi_menit, timer_auto, format_jawaban)
               VALUES (?, ?, ?, ?, 'drill', 'tanpa', 15, 0, ?)""",
            (siswa_id, seed, id_topik, lembar.level, FORMAT),
        )
        sesi_id = int(cur.lastrowid)
        for nomor, soal in enumerate(lembar.soal, start=1):
            database._simpan_butir_sesi(kon, sesi_id, nomor, _bervariasi(soal))
        choice_store.lengkapi_sesi(kon, siswa_id, sesi_id, lembar)
    except Exception:
        kon.execute("ROLLBACK TO " + _SAVEPOINT)
        kon.execute("RELEASE " + _SAVEPOINT)
        raise
    kon.execute("RELEASE " + _SAVEPOINT)
    return sesi_id
