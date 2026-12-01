"""Aturan harga admin (konstanta dan nominal turunan), tanpa DB dan tanpa jaringan.

Modul daun: dipakai bersama `schema_harga` (batas CHECK) dan `harga`/`harga_validasi` (aturan domain),
supaya batas rentang dan kelipatan hanya didefinisikan sekali. Namanya sengaja tanpa kata schema/store/
migrat/database.

Keputusan Pemilik (25 Nov 2026): Private disimpan per BULAN (Rp640.000; per pertemuan 1/8 hanya informasi),
Mini Rp300.000 per bulan (8 pertemuan), Peta Rp49.000 hanya-baca. Rentang yang boleh disimpan admin:
Rp10.000..Rp9.000.000, kelipatan Rp1.000. Harga Latihan Harian TIDAK di tabel harga_*: disimpan di Pengaturan les (`harga_harian_*`, latihan.db) dan divalidasi memakai aturan ini.
"""
from types import MappingProxyType

import pesanan_dasar as d
import schema_transfer as st

PERTEMUAN_PER_BULAN = 8
# Target keputusan Pemilik: Mini boleh masuk sampai pertemuan ke-3 mulai, sisa minimal 5 pertemuan.
# Belum sama dengan jadwal_store.TUTUP_SETELAH_PERTEMUAN_MULAI (= 2 saat ini, sisa minimal 6); jangan diubah
# di sini tanpa menyelaraskan jadwal_store, dan tidak ada tes drift untuk konstanta ini.
SISA_PERTEMUAN_MIN = 5
HARGA_MIN = 10_000
HARGA_MAKS = 9_000_000
KELIPATAN = 1_000
BATAS_OLEH = 100
KODE_PRODUK = ("private", "mini", "peta")
# Harga awal Latihan Harian (kode paket -> rupiah): bawaan Pengaturan les `harga_harian_*` dan nilai `harian_langganan_dasar.PAKET`.
# Keputusan Pemilik 30 Nov 2026: harga harian boleh diubah admin (Pengaturan les), harga yang sudah terbit di order tidak berubah.
RUPIAH_HARIAN_AWAL = MappingProxyType({"bulanan": 39_000, "tahunan": 299_000})
ALLOW_UBAH = ("private", "mini")

BATAS_RASIO = 2  # harga baru di luar [lama / BATAS_RASIO, lama * BATAS_RASIO] butuh centang konfirmasi

KODE_MIN = st.KODE_MIN
KODE_MAKS = st.KODE_MAKS
BATAS_RUPIAH = st.BATAS_RUPIAH
RUPIAH_DEPOSIT = d.RUPIAH_PAKET  # sama dengan paket_belajar_katalog.RUPIAH_DEPOSIT (dijaga tes drift)


def selisih_besar(lama, baru, batas=BATAS_RASIO) -> bool:
    """True bila `baru` lebih dari `batas` kali atau kurang dari 1/`batas` harga `lama`.

    Dipakai penjaga salah ketik nol: lonjakan sebesar ini ditolak kecuali admin mencentang konfirmasi
    (`yakin`). Tepat `batas` kali dan tepat separuh (untuk batas 2) TIDAK dianggap besar. Harga pembanding
    yang bukan bilangan bulat positif = ValueError, supaya pemanggil tidak menebak.
    """
    if type(lama) is not int or type(baru) is not int or type(batas) is not int or lama <= 0 or batas < 1:
        raise ValueError("harga pembanding harus bilangan bulat positif")
    return baru > lama * batas or baru * batas < lama


def nominal_proporsional(harga_bulanan, sisa):
    """Nominal untuk `sisa` pertemuan dari harga satu bulan, dibulatkan ke rupiah terdekat (setengah naik).

    Aritmetika bilangan bulat: (harga * sisa + 4) // 8 untuk 8 pertemuan. Menolak sisa di luar
    [SISA_PERTEMUAN_MIN, PERTEMUAN_PER_BULAN].
    """
    if type(sisa) is not int or not SISA_PERTEMUAN_MIN <= sisa <= PERTEMUAN_PER_BULAN:
        raise ValueError("sisa pertemuan harus bilangan bulat %d sampai %d" % (SISA_PERTEMUAN_MIN, PERTEMUAN_PER_BULAN))
    return (harga_bulanan * sisa + PERTEMUAN_PER_BULAN // 2) // PERTEMUAN_PER_BULAN
