"""Bentuk DB tawaran guru pengganti dan catatan persiapan sesi (`guru-pengganti.db`): konstanta saja, TANPA impor.

Dipisah seperti `tautan_ortu_bentuk` supaya validator skema backup operasional (yang jalan di host dengan subset
modul `mesin/`) cukup membawa berkas kecil ini. Sumber skema tetap `guru_pengganti_tawar`; tes
`test_backup_bentuk_panel_guru.py` memastikan konstanta ini sama dengan DB yang dibuat modul itu.
"""
NAMA_BERKAS = "guru-pengganti.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ('pengganti_tawaran', 'sesi_persiapan')
