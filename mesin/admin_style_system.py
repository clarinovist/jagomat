"""CSS layar grup S5 Sistem panel admin (ikut mockup 5 Des 2026): grafik batang Laporan.

Bagian dari `admin_style.GAYA_ADMIN` (urutan gabungan di sana). Nilai visual lewat token `T` dan variabel tema
`--admin-*`; tinggi batang bukan di sini: server menulisnya sebagai `style="height:NN%"` dari data bulan.
"""


def gaya_sistem(T) -> str:
    GAYA_SISTEM = f"""\
/* Grafik batang pemasukan Laporan (admin-grafik): HTML/CSS murni, tanpa pustaka; teks dan angka ada di tabel. */
.admin-grafik {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: {T.SP_2}; align-items: end; padding: {T.SP_4}; border-bottom: 1px solid var(--admin-border); }}
.admin-grafik-kolom {{ display: grid; gap: {T.SP_1}; justify-items: center; min-width: 0; }}
.admin-grafik-ruang {{ display: flex; align-items: flex-end; justify-content: center; width: 100%; height: 9rem; }}
.admin-grafik-batang {{ display: block; width: 100%; max-width: 3rem; border-radius: {T.RADIUS_SEDANG} {T.RADIUS_SEDANG} 0 0; background: var(--admin-aksen); }}
.admin-grafik-label {{ color: var(--admin-redup); font-size: {T.UKURAN_TEKS_META}; text-align: center; overflow-wrap: anywhere; }}
"""
    return GAYA_SISTEM
