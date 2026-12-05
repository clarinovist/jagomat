"""CSS layar grup S4 Konten panel admin (ikut mockup 5 Des 2026).

Berkas terpisah per grup supaya pekerjaan per scope tidak bentrok di berkas style bersama.
Dipasang di `admin_style.GAYA_ADMIN` setelah `gaya_layar`.
"""


def gaya_konten(T) -> str:
    return f"""\
/* Konten (S4): chip "nanti" untuk kurikulum yang belum dinyalakan (mockup: tombol nonaktif). */
.admin-chip-nanti {{ color: {T.ADMIN_NETRAL_TEKS}; background: transparent; border: 1px dashed {T.ADMIN_NETRAL_TEKS}; }}
/* Templat pesan: editor di kolom Aksi jadi dua kolom (teks kiri, pratinjau kanan); satu kolom di HP. */
.admin-templat-kolom {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
@media (max-width: 40rem) {{
  .admin-templat-kolom {{ grid-template-columns: minmax(0, 1fr); }}
}}
/* Cetakan baru: isian kiri, pratinjau 3 soal kanan (mockup); satu kolom di HP. */
.kur-cetakan-dua {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
@media (max-width: 40rem) {{
  .kur-cetakan-dua {{ grid-template-columns: minmax(0, 1fr); }}
}}
/* Form baru sebelum pratinjau langsung punya pembaruan pertama: isian tetap satu kolom (JS menghapus kelas ini). */
.kur-cetakan-satu {{ grid-template-columns: minmax(0, 1fr); }}
"""
