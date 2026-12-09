"""CSS layar grup S2 Kelas & jadwal panel admin (ikut mockup 5 Des 2026).

Berkas terpisah per grup supaya pekerjaan per scope tidak bentrok di berkas style bersama.
Dipasang di `admin_style.GAYA_ADMIN` setelah `gaya_layar`.
"""


def gaya_kelas(T) -> str:
    """Nama kelompok Mini sebagai teks tebal (bukan kotak tombol) dan sel kursi yang boleh turun baris."""
    return f"""
.admin-kelompok-nama {{ border: 0; background: none; color: inherit; font-weight: 700; padding: 0; min-height: {T.TARGET_SENTUH}; }}
.admin-kelompok-nama:hover {{ background: none; color: inherit; text-decoration: underline; }}
.admin-tabel .admin-kelompok-nama {{ min-width: 0; justify-content: flex-start; }}
.admin-tabel td small.admin-kelompok-kecil {{ display: block; margin-top: 2px; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_META}; }}
.admin-kursi-sisa {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; max-width: 100%; min-width: 0; }}
.admin-kursi-sisa .admin-chip {{ min-height: 0; padding: 2px {T.SP_3}; }}
td.kap-g-isi {{ background: {T.ADMIN_AKSEN_LATAR}; font-weight: 700; }}
"""
