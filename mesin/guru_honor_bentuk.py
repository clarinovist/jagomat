"""Bentuk DB honor guru (aturan persen, rekening, status bayar) (`guru-honor.db`): konstanta saja, TANPA impor.

Dipisah seperti `tautan_ortu_bentuk` supaya validator skema backup operasional (yang jalan di host dengan subset
modul `mesin/`) cukup membawa berkas kecil ini. Sumber skema tetap `guru_honor_dasar`; tes
`test_backup_bentuk_panel_guru.py` memastikan konstanta ini sama dengan DB yang dibuat modul itu.
"""
NAMA_BERKAS = "guru-honor.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ('honor_aturan', 'honor_rekening', 'honor_bayar')
