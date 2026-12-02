"""Bentuk penyimpanan contoh soal Lomba (P7g-2): konstanta saja, TANPA impor.

Dipisah dari `lomba_contoh_dasar` supaya validator dan modul lain bisa membaca bentuk tanpa menarik kode aplikasi.
Berkas contoh TIDAK ikut bundle cadangan (keputusan d0 3 Des 2026, Q3). Folder dan DB baru bersifat aditif.
"""
NAMA_BERKAS = "lomba-contoh.db"
ENV_DB = "LOMBA_CONTOH_DB"
BERKAS_BAWAAN = "/data/lomba-contoh.db"
VERSI_SKEMA = 2  # v2 (P7g-3): sidik unik hanya untuk berkas aktif; v1 (UNIQUE sha256) ditolak untuk tulis
TABEL_SKEMA = ("contoh_berkas", "contoh_hapus")
ENV_FOLDER = "OSN_DIREKTORI_CONTOH_LOMBA"
NAMA_FOLDER = "contoh-lomba"
BATAS_BERKAS = 20 * 1024 * 1024
MAKS_BERKAS_PER_KIRIM = 5
POTONGAN_BACA = 64 * 1024
