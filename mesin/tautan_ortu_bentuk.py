"""Bentuk DB tautan orang tua (`tautan-ortu.db`): konstanta saja, TANPA impor.

Dipisah seperti `jadwal_private_bentuk` supaya validator skema backup operasional (yang jalan di host dengan subset
modul `mesin/`) cukup membawa berkas kecil ini, tanpa menarik `tautan_ortu_token` (kunci) atau modul aplikasi lain.
Kunci server `TAUTAN_ORTU_KUNCI` TIDAK ikut backup DB dan harus disimpan terpisah; kunci hilang atau diganti berarti
semua tautan orang tua mati.
"""
NAMA_BERKAS = "tautan-ortu.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ("tautan_ortu",)
