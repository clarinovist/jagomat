"""Gaya PDF Peta Kemampuan (F6): warna dari design_tokens, ukuran huruf, dan kisi halaman cetak 8 mm (K8).

Semua warna berupa nilai token (heks) dan dikonversi di peta_pdf_gambar; tidak ada heks baru di modul ini.
Status materi memakai kunci dari peta_v3_aturan supaya warnanya sama dengan kelas CSS laporan web.
"""
import design_tokens as T
import peta_v3_aturan as aturan
from peta_pdf_gambar import LEBAR_HALAMAN, SPASI, TINGGI_HALAMAN
from peta_pdf_ttf import JUDUL  # noqa: F401 (gaya huruf judul untuk parameter tebal)

MARGIN = 22.68  # 8 mm di setiap sisi
LEBAR_ISI = LEBAR_HALAMAN - 2 * MARGIN
BATAS_BAWAH = TINGGI_HALAMAN - MARGIN
JARAK_BLOK = 10.0
JARAK_KOLOM = 12.0
PAD_KARTU = 9.0
JARI_KARTU = 9.0
JARI_PIL = 6.0
TEBAL_TEPI = 0.8
TEBAL_GARIS = 1.0

UKURAN_JUDUL = 20.0
UKURAN_H3 = 11.0
UKURAN_ISI = 9.0
UKURAN_KECIL = 8.0
UKURAN_KALIMAT_HERO = 12.5
SPASI_BARIS = SPASI
MASKOT_PT = 72.0  # 96 px dengan rasio 0.75 pt per px
LOGO_PT = 30.0  # badge 40 px

TEKS_JUDUL = T.TEKS_JUDUL
TEKS_ISI = T.TEKS_VARIAN
TEKS_PUTIH = T.TEKS_PUTIH
KARTU = T.LATAR_KARTU
TEPI_KARTU = T.ANAK_BORDER
TEPI_HALUS = T.LAPORAN_GRID_BAR
AKSEN_LOGO = T.AKSEN_MURID_UTAMA
AKSEN_SOROT = T.AKSEN_TEAL_TUA

STATUS_WARNA = {
    aturan.STATUS_DIKUASAI: {"titik": T.LAPORAN_V3_HIJAU, "tepi": T.LAPORAN_V3_HIJAU,
                             "latar": T.ANAK_BAIK_LATAR, "tanda": T.LAPORAN_V3_HIJAU},
    aturan.STATUS_PERLU: {"titik": T.AKSEN_MURID_AMBER, "tepi": T.AKSEN_MURID_AMBER,
                          "latar": T.ANAK_PERHATIAN_LATAR, "tanda": T.AKSEN_MURID_AMBER},
    aturan.STATUS_BELUM: {"titik": T.AKSEN_MURID_KORAL, "tepi": T.AKSEN_MURID_KORAL,
                          "latar": T.LAPORAN_V3_KORAL_MUDA, "tanda": T.AKSEN_KORAL_TUA},
}
BATANG_WARNA = {
    "benar": T.LAPORAN_V3_HIJAU,
    "salah": T.LAPORAN_V3_BATANG_SALAH,
    "cepat": T.LAPORAN_V3_BATANG_CEPAT,
    "abu": T.LAPORAN_V3_BATANG_ABU,
}
RATA_WARNA = T.LAPORAN_V3_RATA
JENIS_WARNA = {
    "konsep": T.LAPORAN_V3_JENIS_KONSEP,
    "langkah": T.LAPORAN_V3_JENIS_LANGKAH,
    "teliti": T.LAPORAN_V3_JENIS_TELITI,
    "cepat": T.LAPORAN_V3_BATANG_CEPAT,
}
NADA_WARNA = {aturan.NADA_BAIK: T.LAPORAN_V3_HIJAU, aturan.NADA_PERHATIAN: T.AKSEN_AMBER_TUA}
NADA_LATAR = {aturan.NADA_BAIK: T.ANAK_BAIK_LATAR, aturan.NADA_PERHATIAN: T.ANAK_PERHATIAN_LATAR}
HERO_ATAS = T.LAPORAN_V3_HERO_ATAS
HERO_TEPI = T.LAPORAN_V3_HERO_TEPI
DONAT_JALUR = T.ANAK_NETRAL_LATAR
DONAT_ISI = T.AKSEN_MURID_UTAMA
UBIN_LATAR = T.ANAK_NETRAL_LATAR
PENUTUP_SOROT_LATAR = T.AKSEN_MURID_AMBER
