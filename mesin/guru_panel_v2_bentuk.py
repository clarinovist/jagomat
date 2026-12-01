"""Bentuk DB notifikasi Panel Guru v2, penanda WA admin ke guru, dan serah terima murid (`guru-panel-v2.db`): konstanta saja, TANPA impor.

Dipisah seperti `tautan_ortu_bentuk` supaya validator skema backup operasional (yang jalan di host dengan subset
modul `mesin/`) cukup membawa berkas kecil ini. Sumber skema tetap `guru_notifikasi_dasar`; tes
`test_backup_bentuk_panel_guru.py` memastikan konstanta ini sama dengan DB yang dibuat modul itu.
"""
NAMA_BERKAS = "guru-panel-v2.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ('notifikasi_guru_baca', 'wa_guru_terkirim', 'serah_terima_murid')
