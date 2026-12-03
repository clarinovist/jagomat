"""Bentuk penyimpanan contoh soal Lomba (P7g-2): konstanta saja, TANPA impor.

Dipisah dari `lomba_contoh_dasar` supaya validator dan modul lain bisa membaca bentuk tanpa menarik kode aplikasi.
Berkas contoh TIDAK ikut bundle cadangan (keputusan d0 3 Des 2026, Q3). Folder dan DB baru bersifat aditif.
"""
NAMA_BERKAS = "lomba-contoh.db"
ENV_DB = "LOMBA_CONTOH_DB"
BERKAS_BAWAAN = "/data/lomba-contoh.db"
VERSI_SKEMA = 3  # v3 (P7g-3b): + pemetaan/kiriman/putusan/bank_draf (aditif di atas v2); kolom format_lomba aditif (ALTER idempoten di lomba_contoh_dasar)
VERSI_BERKAS_MIN = 2  # v2 (P7g-3a, main 7043b215): contoh_berkas/contoh_hapus sudah bentuk akhir, boleh dibaca
VERSI_TULIS_DITERIMA = (0, 2, VERSI_SKEMA)  # 0 = berkas baru/kosong; 2 dinaikkan ke 3 secara aditif; v1 (UNIQUE sha256) ditolak
TABEL_SKEMA = ("contoh_berkas", "contoh_hapus")
ENV_FOLDER = "OSN_DIREKTORI_CONTOH_LOMBA"
NAMA_FOLDER = "contoh-lomba"
BATAS_BERKAS = 20 * 1024 * 1024
MAKS_BERKAS_PER_KIRIM = 5
POTONGAN_BACA = 64 * 1024
PESAN_TOLAK_UBAH = "contoh soal lomba bersifat append-only"
# Pemetaan contoh soal (P7g-3b). Daftar di sini = sumber tunggal untuk CHECK SQL dan validasi peta.
MAKS_NOMOR_PETA = 200
MAKS_RINGKAS_PETA = 160
MAKS_JENIS_ID = 64
MAKS_BARIS_FORM = 30  # baris pemetaan yang diterima server (indeks 0..29); form merender lebih sedikit
TOPIK_PETA = ("bilangan", "operasi", "pengukuran", "bangun")  # = kunci contest_bank.LABEL_TOPIK_BANK (diuji)
STATUS_PETA = ("ada", "varian", "baru", "luar")
STATUS_DENGAN_JENIS = ("ada", "varian")  # wajib jenis_id dari katalog
STATUS_TANPA_JENIS = ("baru", "luar")  # jenis_id wajib kosong
STATUS_PERLU_KEPUTUSAN = ("baru", "varian")  # dikirim ke Pemilik dan diberi putusan
PUTUSAN_PETA = ("buat", "tidak")
AWALAN_DRAF = "draf_"
PANJANG_HEX_DRAF = 12
MAKS_NAMA_DRAF = 80
MAKS_FORMAT_LOMBA = 80  # teks "Format lomba" opsional; CHECK skema, maxlength form, dan galat HTTP memakai angka ini
