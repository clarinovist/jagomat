"""Pengaturan les yang bisa diubah admin (/admin/kelas/pengaturan-les): sakelar fitur Ruang Anak les + angka aturan.

Tabel aditif append-only `pengaturan_les` di latihan.db (ikut backup DB belajar, schema.py tidak berubah): satu baris
per perubahan (kunci, nilai teks, waktu, admin); baris terbaru per kunci berlaku. Belum ada baris, berkas/tabel tidak
ada, atau nilai tersimpan tidak lolos validasi = nilai BAWAAN (gagal aman ke perilaku yang sudah diuji). Baca memakai
koneksi `mode=ro` + `query_only` per panggilan (tanpa cache), jadi perubahan admin berlaku di permintaan berikutnya.

Sakelar fitur di sini bekerja BERSAMA konstanta kode (`GURU_TUGAS_AKTIF` dsb.): fitur hidup hanya bila keduanya hidup.
Batas keamanan/privasi (ukuran/jenis foto, coretan, metadata) sengaja TIDAK ada di sini.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Dict, Mapping, Tuple

import bintang_guru as _bintang
import harga_aturan as _harga
import pesanan_dasar as _pesanan_dasar

_log = logging.getLogger(__name__)
TABEL = "pengaturan_les"
DDL = (
    "CREATE TABLE IF NOT EXISTS pengaturan_les (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    kunci TEXT NOT NULL CHECK(length(kunci) BETWEEN 1 AND 40),\n"
    "    nilai TEXT NOT NULL CHECK(length(nilai) BETWEEN 1 AND 60),\n"
    "    dibuat TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL CHECK(length(oleh) BETWEEN 1 AND 64)\n"
    ")"
)

BOOL, ANGKA, TEKS, RUPIAH = "bool", "angka", "teks", "rupiah"
# Bawaan aturan pengganti (P9-3): pengganti_cek memakai nilai ini sebagai JAM_INGAT / JAM_MENDADAK.
JAM_JAWAB_BAWAAN = 3
JAM_MENDADAK_BAWAAN = 24
KUNCI_HONOR_MINI_IZIN = "honor_mini_izin_dihitung"
KUNCI_HARGA_HARIAN = {"bulanan": "harga_harian_bulanan", "tahunan": "harga_harian_tahunan"}  # kode paket -> kunci
DIGIT_RUPIAH_MAKS = len(str(_harga.HARGA_MAKS))
# Bobot Bintang guru (KP-32): komponen -> kunci DEFINISI. Bukan `bintang_tiga_persen`/`bintang_dua_persen` (itu bintang tugas anak).
KUNCI_BOBOT_BINTANG = {k: "bobot_bintang_" + k for k in _bintang.KOMPONEN}
# kunci -> (jenis, bawaan, label, (min, maks) untuk angka / panjang untuk teks)
DEFINISI: Dict[str, Tuple[str, object, str, Tuple[int, int]]] = {
    "guru_tugas_aktif": (BOOL, True, "Ruang Anak les (tugas guru, Masuk kelas, lencana, Paket selesai)", (0, 1)),
    "cek_ulang_aktif": (BOOL, True, "Cek ulang gratis setelah paket + Laporan Perkembangan", (0, 1)),
    "wa_antrean_aktif": (BOOL, True, "Antrean Pesan WhatsApp untuk admin", (0, 1)),
    "jadwal_tetap_aktif": (BOOL, True, "Jadwal tetap guru + peta kapasitas (Ketersediaan guru)", (0, 1)),
    "izin_guru_aktif": (BOOL, False, "Izin guru + guru pengganti", (0, 1)),
    "private_otomatis_aktif": (BOOL, False, "Jadwal Private: orang tua pilih jam kosong, guru dipilih otomatis", (0, 1)),
    "profil_murid_guru_aktif": (BOOL, False, "Panel Guru: Murid saya + profil murid", (0, 1)),
    "laporan_lengkap_aktif": (BOOL, False, "Laporan Perkembangan lengkap + catatan guru akhir paket", (0, 1)),
    "panel_guru_aktif": (BOOL, False, "Panel Guru baru: beranda Halo, jadwal hari ini, Perlu kamu kerjakan, menu samping", (0, 1)),
    "pengganti_tawar_aktif": (BOOL, False, "Kelas pengganti v2: tawar-terima-konfirmasi + akses terbatas pengganti", (0, 1)),
    "honor_guru_aktif": (BOOL, False, "Modul honor guru: aturan admin, rekening, dan Riwayat & Honor Panel Guru", (0, 1)),
    KUNCI_HONOR_MINI_IZIN: (BOOL, False, "Anak Mini Class yang izin tetap dihitung honornya", (0, 1)),
    "notifikasi_guru_aktif": (BOOL, False, "Notifikasi Panel Guru, WA admin ke guru, dan serah terima murid pindahan", (0, 1)),
    "ulangi_soal_aktif": (BOOL, False, "Ulangi soal salah Latihan Harian (pelanggan Jagoan Plus)", (0, 1)),
    "xp_level_aktif": (BOOL, False, "XP dan Level anak dari jawaban benar Latihan Harian", (0, 1)),
    "lomba_unggah_aktif": (BOOL, False, "Lomba: unggah contoh soal (berkas privat admin)", (0, 1)),
    "lomba_fokus_aktif": (BOOL, False, "Lomba: Latihan Fokus (soal yang perlu diulang) untuk anak", (0, 1)),
    "ortu_bantu_ai_aktif": (BOOL, False,
                            "Halaman orang tua: tombol Bantu jelaskan dengan AI (menyalin pertanyaan, tanpa memanggil AI)",
                            (0, 1)),
    "izin_hari_minimal": (ANGKA, 2, "Izin guru paling lambat H-berapa", (1, 14)),
    "jam_jawab_pengganti": (ANGKA, JAM_JAWAB_BAWAAN, "Batas menjawab tawaran pengganti (jam)", (1, 24)),
    "jam_mendadak_pengganti": (ANGKA, JAM_MENDADAK_BAWAAN,
                               "Sesi mulai kurang dari ini: guru dihubungi manual dulu (jam)", (1, 72)),
    "bintang_tiga_persen": (ANGKA, 85, "Tiga bintang bila benar minimal (%)", (51, 100)),
    "bintang_dua_persen": (ANGKA, 60, "Dua bintang bila benar minimal (%)", (1, 99)),
    "menit_buka_kelas": (ANGKA, 10, "Tombol Masuk kelas aktif sebelum les (menit)", (0, 60)),
    "jendela_wa_hari": (ANGKA, 14, "Antrean WhatsApp memuat momen berapa hari terakhir", (1, 60)),
    "kuota_antrean_peta": (ANGKA, _pesanan_dasar.KUOTA_ORDER, "Kuota antrean pesanan Peta Kemampuan (order belum dibayar)",
                           (1, 999)),
    "harga_harian_bulanan": (RUPIAH, _harga.RUPIAH_HARIAN_AWAL["bulanan"], "Harga Latihan Harian per bulan (Rp)",
                             (_harga.HARGA_MIN, _harga.HARGA_MAKS)),
    "harga_harian_tahunan": (RUPIAH, _harga.RUPIAH_HARIAN_AWAL["tahunan"], "Harga Latihan Harian per tahun (Rp)",
                             (_harga.HARGA_MIN, _harga.HARGA_MAKS)),
    "bobot_bintang_hadir": (ANGKA, _bintang.BOBOT_BAWAAN["hadir"], "Bobot bintang guru: hadir sesuai jadwal (%)", (0, 100)),
    "bobot_bintang_izin": (ANGKA, _bintang.BOBOT_BAWAAN["izin"], "Bobot bintang guru: jarang izin dan ganti jadwal (%)",
                           (0, 100)),
    "bobot_bintang_keluhan": (ANGKA, _bintang.BOBOT_BAWAAN["keluhan"], "Bobot bintang guru: tanpa keluhan (%)", (0, 100)),
    "bobot_bintang_pengganti": (ANGKA, _bintang.BOBOT_BAWAAN["pengganti"], "Bobot bintang guru: mau jadi pengganti (%)",
                                (0, 100)),
    "bobot_bintang_lapor": (ANGKA, _bintang.BOBOT_BAWAAN["lapor"], "Bobot bintang guru: laporan sesi tepat waktu (%)",
                            (0, 100)),
    "bobot_bintang_lanjut": (ANGKA, _bintang.BOBOT_BAWAAN["lanjut"], "Bobot bintang guru: murid lanjut paket (%)", (0, 100)),
    "nama_lencana_rajin": (TEKS, "Jagoan Rajin", "Nama lencana hadir + tugas lengkap", (3, 40)),
    "nama_lencana_tepat": (TEKS, "Selalu Tepat Waktu", "Nama lencana tugas tepat waktu", (3, 40)),
}


# BOOL yang diatur sebagai pilihan Ya/Tidak di Aturan les, bukan sakelar fitur di halaman Sakelar.
KUNCI_PILIHAN_ATURAN = (KUNCI_HONOR_MINI_IZIN,)
KUNCI_SAKELAR_LES = tuple(
    kunci for kunci, data in DEFINISI.items() if data[0] == BOOL and kunci not in KUNCI_PILIHAN_ATURAN
)


class PengaturanTidakSah(ValueError):
    """Isian pengaturan ditolak; pesan tetap tanpa gema isian."""


def _path() -> Path:
    import database
    return Path(database.BAWAAN)


def ubah_nilai(kunci: str, teks) -> object:
    """Teks isian/tersimpan -> nilai bertipe sesuai DEFINISI, atau PengaturanTidakSah."""
    if kunci not in DEFINISI or type(teks) is not str:
        raise PengaturanTidakSah("Pengaturan tidak dikenal.")
    jenis, _bawaan, _label, batas = DEFINISI[kunci]
    bersih = teks.strip()
    if jenis == BOOL:
        if bersih not in ("0", "1"):
            raise PengaturanTidakSah("Nilai sakelar tidak sah.")
        return bersih == "1"
    if jenis == ANGKA:
        if not bersih.isascii() or not bersih.isdigit() or len(bersih) > 3 or not batas[0] <= int(bersih) <= batas[1]:
            raise PengaturanTidakSah("Angka di luar batas.")
        return int(bersih)
    if jenis == RUPIAH:
        if (not bersih.isascii() or not bersih.isdigit() or len(bersih) > DIGIT_RUPIAH_MAKS
                or not batas[0] <= int(bersih) <= batas[1] or int(bersih) % _harga.KELIPATAN != 0):
            raise PengaturanTidakSah("Harga di luar batas.")
        return int(bersih)
    if not batas[0] <= len(bersih) <= batas[1] or not bersih.isprintable() or any(c in bersih for c in "<>{}"):
        raise PengaturanTidakSah("Teks tidak sah.")
    return bersih


def ke_teks(nilai) -> str:
    if nilai is True:
        return "1"
    if nilai is False:
        return "0"
    return str(nilai)


def _tersimpan(kon) -> Dict[str, str]:
    if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is None:
        return {}
    return {k: v for k, v in kon.execute("SELECT p.kunci, p.nilai FROM pengaturan_les p JOIN (SELECT kunci, MAX(id) "
                                         "AS id FROM pengaturan_les GROUP BY kunci) t ON t.id = p.id")}


def _gabung(mentah: Mapping[str, str]) -> Dict[str, object]:
    hasil = {k: d[1] for k, d in DEFINISI.items()}
    for kunci, teks in mentah.items():
        if kunci in DEFINISI:
            try:
                hasil[kunci] = ubah_nilai(kunci, teks)
            except PengaturanTidakSah:
                _log.warning("pengaturan les tersimpan tidak sah, pakai bawaan: %s", kunci)
    if hasil["bintang_dua_persen"] >= hasil["bintang_tiga_persen"]:
        hasil["bintang_dua_persen"] = DEFINISI["bintang_dua_persen"][1]
        hasil["bintang_tiga_persen"] = DEFINISI["bintang_tiga_persen"][1]
    if not _bintang.bobot_sah(bobot_bintang(hasil)):
        _log.warning("bobot bintang guru tersimpan tidak berjumlah 100, pakai bawaan")
        for kunci in KUNCI_BOBOT_BINTANG.values():
            hasil[kunci] = DEFINISI[kunci][1]
    return hasil


def bobot_bintang(atur: Mapping[str, object]) -> Dict[str, int]:
    """{komponen: bobot} Bintang guru dari pengaturan berlaku (`semua()`)."""
    return {k: atur[kunci] for k, kunci in KUNCI_BOBOT_BINTANG.items()}


def revisi(kon=None) -> int:
    """Penanda keadaan pengaturan: id baris terbaru (0 bila belum ada). Berubah tiap ada penyimpanan.

    Dipakai halaman admin untuk menolak form usang (optimistic concurrency): form menyimpan revisi saat dibuka dan
    simpan hanya jika revisi saat ini masih sama, supaya penyimpanan lain di tab/admin lain tidak ditimpa diam-diam.
    Galat baca = RuntimeError (jangan menyimpan dari keadaan yang tidak terbaca).
    """
    def _baca(k):
        ada = k.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone()
        return 0 if ada is None else int(k.execute("SELECT COALESCE(MAX(id), 0) FROM pengaturan_les").fetchone()[0])

    if kon is not None:
        return _baca(kon)
    path = _path()
    if not path.exists():
        return 0
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as k:
            k.execute("PRAGMA query_only = ON")
            return _baca(k)
    except sqlite3.Error as galat:
        raise RuntimeError("revisi pengaturan les tidak terbaca") from galat


def semua(kon=None) -> Dict[str, object]:
    """Semua pengaturan berlaku. `kon` diberi = baca dari koneksi itu; selain itu buka latihan.db baca-saja."""
    if kon is not None:
        return _gabung(_tersimpan(kon))
    path = _path()
    if not path.exists():
        return _gabung({})
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as k:
            k.execute("PRAGMA query_only = ON")
            return _gabung(_tersimpan(k))
    except sqlite3.Error as galat:
        _log.warning("pengaturan les tidak terbaca, pakai bawaan: %s", type(galat).__name__)
        return _gabung({})


def waktu_harga_harian() -> Dict[str, str]:
    """Waktu (UTC naif) penyimpanan terakhir tiap harga harian (kunci -> dibuat) untuk kolom "Berlaku sejak".

    Hanya baca, tanpa menulis apa pun dan tanpa memakai cache. Kunci yang belum pernah disimpan tidak muncul
    (berarti harganya masih nilai bawaan). Galat baca = OSError supaya pemanggil bisa jujur, bukan menebak.
    """
    jalur = _path()
    if not jalur.exists():
        return {}
    try:
        with closing(sqlite3.connect(jalur.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as k:
            k.execute("PRAGMA query_only = ON")
            if k.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is None:
                return {}
            baris = k.execute(
                "SELECT p.kunci, p.dibuat FROM pengaturan_les p JOIN (SELECT kunci, MAX(id) AS id FROM pengaturan_les "
                "GROUP BY kunci) t ON t.id = p.id").fetchall()
    except sqlite3.Error as galat:
        raise OSError("waktu harga harian tidak terbaca") from galat
    kunci_harga = set(KUNCI_HARGA_HARIAN.values())
    return {kunci: dibuat for kunci, dibuat in baris if kunci in kunci_harga}


def harga_harian_ketat(path=None) -> Dict[str, int]:
    """Harga harian berlaku (kode paket -> rupiah) untuk penjaga pita nominal; galat baca = OSError.

    Berbeda dari `semua()` yang gagal-aman ke bawaan, penjaga NOMINAL lintas produk tidak boleh menebak: harga live
    yang berbeda dari bawaan bisa membuat pita beririsan lolos. Berkas tak ada = belum pernah ada nilai tersimpan,
    sehingga bawaan memang nilai yang berlaku (bukan tebakan).
    """
    jalur = _path() if path is None else Path(path)
    if not jalur.exists():
        atur = _gabung({})
    else:
        try:
            with closing(sqlite3.connect(jalur.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as k:
                k.execute("PRAGMA query_only = ON")
                atur = _gabung(_tersimpan(k))
        except sqlite3.Error as galat:
            raise OSError("harga harian tidak terbaca") from galat
    return {kode: int(atur[kunci]) for kode, kunci in KUNCI_HARGA_HARIAN.items()}


def nilai(kunci: str):
    return semua()[kunci]


def simpan(kon, isian: Mapping[str, str], oleh: str, kini: str) -> int:
    """Catat kunci yang NILAINYA BERUBAH (append-only); mengembalikan jumlah baris baru. Isian tak sah = tanpa tulis."""
    if set(isian) - set(DEFINISI):
        raise PengaturanTidakSah("Pengaturan tidak dikenal.")
    if type(oleh) is not str or not 1 <= len(oleh) <= 64:
        raise PengaturanTidakSah("Pelaku tidak sah.")
    baru = {k: ubah_nilai(k, v) for k, v in isian.items()}
    sekarang = semua(kon)
    calon = {**sekarang, **baru}
    if calon["bintang_dua_persen"] >= calon["bintang_tiga_persen"]:
        raise PengaturanTidakSah("Ambang dua bintang harus lebih kecil dari ambang tiga bintang.")
    if not _bintang.bobot_sah(bobot_bintang(calon)):
        raise PengaturanTidakSah("Jumlah bobot bintang guru harus tepat 100.")
    berubah = [k for k in DEFINISI if k in baru and baru[k] != sekarang[k]]
    if berubah:
        kon.execute(DDL)
    for k in berubah:
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES (?, ?, ?, ?)",
                    (k, ke_teks(baru[k]), kini, oleh))
    return len(berubah)
