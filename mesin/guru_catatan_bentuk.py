"""Bentuk DB catatan sesi dan tugas per pertemuan guru (`guru-catatan.db`): konstanta saja, TANPA impor.

Dipisah seperti `guru_pertemuan_bentuk` supaya validator skema backup operasional cukup membawa berkas kecil ini,
tanpa menarik `auth`, `topics`, atau modul aplikasi lain.
"""
NAMA_BERKAS = "guru-catatan.db"
VERSI_SKEMA = 1
TABEL_SKEMA = ("catatan_sesi", "tugas_pertemuan")
# Antrean periksa (D2a): batas komentar per soal. Tabel `tinjauan_tugas` tambahan dipasang lazy (lihat dasar).
MAKS_KOMENTAR_TINJAU = 500
