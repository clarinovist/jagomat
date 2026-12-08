"""CSS layar grup S1 Pembayaran panel admin (ikut mockup 5 Des 2026).

Berkas terpisah per grup supaya pekerjaan per scope tidak bentrok di berkas style bersama.
Dipasang di `admin_style.GAYA_ADMIN` setelah `gaya_layar`.
"""


def gaya_pembayaran(T) -> str:
    return f"""
.admin-cnt-perhatian {{ background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; }}
.admin-ubah-baris:not(:target):not(.admin-ubah-baris-terbuka) {{ display: none !important; }}
tr:not(:has(+ .admin-ubah-baris:target)) .admin-harga-tutup, tr:has(+ .admin-ubah-baris:target) .admin-harga-ubah {{ display: none; }}
.admin-ubah-baris > td {{ padding-top: {T.SP_3}; padding-bottom: {T.SP_3}; }}
"""
