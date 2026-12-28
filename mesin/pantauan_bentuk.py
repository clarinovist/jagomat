"""Bentuk DB pantauan perjalanan pengguna (`pantauan.db`): konstanta saja, TANPA impor.

Dipisah dari `pantauan_dasar` supaya validator skema backup operasional (yang jalan di host dengan subset modul
`mesin/`) cukup membawa berkas kecil ini, tanpa menarik modul aplikasi lain.
"""
NAMA_BERKAS = "pantauan.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ("materi_tercatat", "materi_cek", "mulai_cek", "asal_daftar", "kunjungan")
