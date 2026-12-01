"""Bentuk DB jurnal sunting kontak WA guru (append-only, tanpa nomor mentah) (`guru-kontak-jurnal.db`): konstanta saja, TANPA impor.

Dipisah seperti `tautan_ortu_bentuk` supaya validator skema backup operasional (yang jalan di host dengan subset
modul `mesin/`) cukup membawa berkas kecil ini. Sumber skema tetap `guru_kontak_jurnal`; tes
`test_backup_bentuk_panel_guru.py` memastikan konstanta ini sama dengan DB yang dibuat modul itu.
"""
NAMA_BERKAS = "guru-kontak-jurnal.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ('guru_kontak_jurnal',)
