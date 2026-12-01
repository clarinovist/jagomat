"""Bentuk DB tugas guru (`guru-tugas.db`): konstanta saja, TANPA impor.

Dipisah dari `guru_tugas_dasar` supaya validator skema backup operasional (yang jalan di host dengan subset modul
`mesin/`) cukup membawa berkas kecil ini, tanpa menarik `auth`, `topics`, atau modul aplikasi lain.
"""
NAMA_BERKAS = "guru-tugas.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ("tugas_guru",)
# Tabel aditif (tanpa menaikkan VERSI_SKEMA): asal tugas `peta`/`bank`. Dibuat pada tulis pertama versi kode yang
# mengenalnya; berkas lama tanpa tabel ini tetap sah, jadi TIDAK masuk TABEL_SKEMA (syarat validator backup).
TABEL_TAMBAHAN = ("tugas_sumber",)
