"""Bentuk DB email orang tua (`surel-ortu.db`): konstanta saja, TANPA impor.

Dipisah dari `surel_ortu_dasar` supaya validator skema backup operasional (yang jalan di host dengan subset modul
`mesin/`) cukup membawa berkas kecil ini, pola `pantauan_bentuk`.
"""
NAMA_BERKAS = "surel-ortu.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ("alamat", "kiriman")
