"""Gaya admin: kerangka halaman dan komponen inti (sidebar, kartu, tombol, form, tabel).

Bagian dari `admin_style.GAYA_ADMIN`; urutan gabungan ditentukan di sana. Fungsi
menerima namespace token `T` sebagai argumen (bukan impor) supaya test yang
mengevaluasi ulang `GAYA_ADMIN` dengan token ditukar tetap menjangkau aturan ini.
Nama lokal `GAYA_KOMPONEN` sengaja diawali GAYA agar tetap ikut pemindaian warna literal.
"""


def gaya_komponen(T):
    tautan_jejak = (f"display: inline; min-height: 0; padding: 0; border: 0; border-radius: 0; background: none; "
                    f"font: inherit; color: {T.ADMIN_AKSEN_TEKS}; text-decoration: underline; text-underline-offset: .2em;")
    GAYA_KOMPONEN = f"""\
* {{ box-sizing: border-box; }}
html {{ -webkit-text-size-adjust: 100%; }}
body.admin-readonly {{ margin: 0; background: {T.ADMIN_LATAR}; color: {T.ADMIN_TEKS}; font-family: {T.FONT_BODY}; font-size: {T.UKURAN_BADAN_LAYAR}; line-height: {T.LINE_HEIGHT}; }}
a {{ color: {T.ADMIN_AKSEN}; text-underline-offset: .2em; }}
a:hover {{ text-decoration: underline; }}
button, input, select, textarea {{ font: inherit; }}
input, select, textarea {{ font-size: {T.UKURAN_BADAN_LAYAR}; }}
button, summary {{ cursor: pointer; }}
:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.ADMIN_AKSEN}; outline-offset: 2px; }}
.admin-lompat {{ position: absolute; left: 16px; top: -10rem; z-index: 30; padding: {T.SP_3} {T.SP_4}; background: {T.ADMIN_AKSEN_TEKS}; color: {T.ADMIN_PERMUKAAN}; border-radius: {T.RADIUS_SEDANG}; }}
.admin-lompat:focus {{ top: 16px; }}
.admin-bungkus {{ width: 100%; min-height: 100vh; }}
.admin-layout {{ display: grid; grid-template-columns: {T.ADMIN_SIDEBAR} minmax(0,1fr); min-height: 100vh; }}
.admin-sidebar {{ position: sticky; top: 0; height: 100vh; overflow-y: auto; padding: {T.SP_5} {T.SP_4}; background: {T.ADMIN_PERMUKAAN}; border-right: 1px solid {T.ADMIN_BORDER}; }}
.admin-brand {{ display: flex; gap: {T.SP_3}; align-items: center; padding: 0 {T.SP_1} {T.SP_5}; line-height: normal; color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.admin-brand strong {{ display: block; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-brand small {{ display: block; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-brand-mobile {{ display: none; }}
.admin-nav-daftar, .admin-nav-pilihan, .admin-nav-anak {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }}
.admin-nav-daftar {{ gap: {T.ADMIN_JARAK_GRUP_MENU}; }}
.admin-nav-label {{ margin: 0; padding: {T.ADMIN_PADDING_LABEL_GRUP}; line-height: normal; color: {T.ADMIN_REDUP}; font-size: {T.ADMIN_TEKS_GRUP_MENU}; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }}
.admin-menu a {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; padding: {T.ADMIN_PADDING_BUTIR_MENU}; border-radius: {T.RADIUS_SEDANG}; color: {T.ADMIN_TEKS}; text-decoration: none; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; }}
.admin-menu a svg {{ flex: none; color: {T.ADMIN_REDUP}; }}
.admin-menu a[aria-current="page"] svg {{ color: {T.ADMIN_AKSEN_TEKS}; }}
.admin-nav-label-menu {{ flex: 1; min-width: 0; }}
.admin-nav-badge {{ display: inline-flex; align-items: center; justify-content: center; min-width: {T.ADMIN_TINGGI_LENCANA}; height: {T.ADMIN_TINGGI_LENCANA}; margin-left: auto; padding: {T.ADMIN_PADDING_LENCANA}; background: {T.ADMIN_AKSEN_PERHATIAN}; color: {T.ADMIN_PERMUKAAN}; font-size: {T.UKURAN_TEKS_META}; font-weight: 700; line-height: 1; border-radius: {T.ADMIN_SUDUT_LENCANA}; }}
.admin-nav-titik {{ width: 8px; height: 8px; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_AKSEN_PERHATIAN}; flex: none; }}
.admin-nav-tanda {{ flex: none; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; }}
.admin-menu a[aria-current="page"] .admin-nav-tanda {{ color: inherit; }}
.admin-nav-lainnya > details > summary {{ display: flex; align-items: center; gap: {T.SP_2}; min-height: {T.TARGET_SENTUH}; padding-bottom: 0; list-style: none; }}
.admin-nav-lainnya > details > summary::-webkit-details-marker {{ display: none; }}
.admin-nav-lainnya > details[open] > summary .admin-panah {{ transform: rotate(180deg); }}
.admin-sr {{ position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }}
.admin-menu a:hover {{ background: {T.ADMIN_NAV_HOVER}; }}
.admin-menu a[aria-current="page"] {{ color: {T.ADMIN_AKSEN_TEKS}; background: {T.ADMIN_AKSEN_LATAR}; font-weight: 700; }}
.admin-utama {{ min-width: 0; width: 100%; max-width: {T.ADMIN_LEBAR_ISI}; margin: 0 auto; padding: {T.ADMIN_PADDING_ISI}; }}
.admin-topbar {{ display: flex; justify-content: flex-end; align-items: center; gap: {T.SP_3}; margin-bottom: {T.SP_4}; }}
.menu-pengguna {{ position: relative; min-width: 0; }}
.menu-pengguna summary {{ list-style: none; display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; overflow-wrap: anywhere; }}
.menu-pengguna summary::-webkit-details-marker {{ display: none; }}
.menu-pengguna summary:hover, .menu-pengguna[open] > summary {{ background: {T.ADMIN_NAV_HOVER}; }}
.admin-identitas {{ display: flex; flex-direction: column; min-width: 0; line-height: 1.3; }}
.admin-peran {{ color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; }}
.admin-nama {{ color: {T.ADMIN_TEKS}; font-weight: 600; }}
.admin-panah {{ flex: none; margin-left: auto; color: {T.ADMIN_REDUP}; }}
.menu-pengguna[open] .admin-panah {{ transform: rotate(180deg); }}
.menu-pengguna .menu-isi {{ position: absolute; right: 0; z-index: 20; width: min(260px, calc(100vw - 32px)); margin-top: {T.SP_2}; padding: {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; background: {T.ADMIN_PERMUKAAN}; border-radius: {T.RADIUS_KARTU}; box-shadow: {T.BAYANGAN_MENU}; }}
.menu-isi a, .menu-isi > form:not(.admin-tema) button {{ display: flex; align-items: center; justify-content: center; min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; width: 100%; border: 1px solid {T.ADMIN_AKSEN}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_AKSEN}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; text-decoration: none; cursor: pointer; }}
.menu-isi a:hover, .menu-isi > form:not(.admin-tema) button:hover {{ background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; text-decoration: none; }}
.menu-isi > form:not(.admin-tema) {{ margin-top: {T.SP_2}; }}
.admin-tema {{ padding: {T.SP_1} 0 {T.SP_3}; margin-bottom: {T.SP_2}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-tema > span {{ display: block; margin: 0 0 {T.SP_2}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-tema-pilihan {{ display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: {T.SP_1}; padding: {T.SP_1}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_PIL}; background: {T.ADMIN_PERMUKAAN}; }}
.menu-isi .admin-tema-pilihan button {{ min-height: {T.TARGET_SENTUH}; width: 100%; padding: {T.SP_2} {T.SP_1}; border: 0; border-radius: {T.RADIUS_PIL}; background: transparent; color: {T.ADMIN_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; cursor: pointer; }}
.menu-isi .admin-tema-pilihan button:hover {{ background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; }}
.menu-isi .admin-tema-pilihan button[aria-pressed="true"] {{ background: {T.ADMIN_AKSEN}; color: {T.ADMIN_PERMUKAAN}; }}
.admin-nav-mobile {{ display: none; }}
.admin-nav-mobile > summary {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; }}
.admin-nav-mobile > summary {{ display: flex; align-items: center; gap: {T.SP_2}; }}
.admin-nav-mobile > summary span:not(.admin-nav-badge):not(.admin-sr) {{ color: {T.ADMIN_REDUP}; }}
.admin-nav-mobile > summary .admin-nav-badge {{ margin-left: auto; }}
.admin-nav-mobile > nav {{ position: absolute; left: 0; z-index: 10; width: min(28rem, calc(100vw - 32px)); margin-top: {T.SP_2}; padding: {T.SP_5}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERMUKAAN}; max-height: calc(100vh - 8rem); max-height: calc(100dvh - 8rem); overflow-y: auto; overscroll-behavior: contain; }}
.admin-kepala {{ margin-bottom: {T.SP_5}; }}
.admin-utama h1, .admin-utama h2, .admin-utama h3 {{ font-family: {T.FONT_HEADLINE}; line-height: 1.3; color: {T.ADMIN_TEKS}; }}
.admin-kepala h1 {{ margin: 0 0 {T.SP_1}; line-height: 1.2; font-size: {T.ADMIN_JUDUL_HALAMAN}; font-weight: 800; letter-spacing: -.01em; }}
.admin-sub {{ margin: 0; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-utama main {{ min-width: 0; overflow-wrap: anywhere; }}
.admin-kartu, .admin-stat {{ background: {T.ADMIN_PERMUKAAN}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.ADMIN_SUDUT_KARTU}; padding: {T.ADMIN_ISI_KARTU}; min-width: 0; }}
.admin-kartu {{ margin-bottom: {T.ADMIN_JARAK_BLOK}; }}
.admin-kartu h2 {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; margin: 0 0 {T.SP_4}; }}
.admin-kartu h3 {{ font-size: {T.UKURAN_BADAN_LAYAR}; margin: 0 0 {T.SP_3}; }}
.admin-meta, .admin-sub, .sub {{ color: {T.ADMIN_REDUP}; }}
.admin-meta, .admin-footer, .admin-kartu small {{ font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-footer {{ margin-top: {T.SP_5}; padding-top: {T.SP_4}; border-top: 1px solid {T.ADMIN_BORDER}; color: {T.ADMIN_REDUP}; }}
.admin-catatan, .admin-banner {{ background: {T.ADMIN_BANNER_LATAR}; border-color: {T.ADMIN_BANNER_BORDER}; color: {T.ADMIN_BANNER_TEKS}; }}
.admin-galat, .pesan.galat {{ background: {T.ADMIN_BAHAYA_LATAR}; border: 1px solid {T.ADMIN_BAHAYA_BORDER}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.pesan {{ padding: {T.SP_4} {T.SP_5}; border: 1px solid {T.ADMIN_AKSEN_BORDER}; background: {T.ADMIN_AKSEN_LATAR}; border-radius: {T.RADIUS_KARTU}; margin-bottom: {T.SP_5}; }}
.admin-tombol, .admin-tautan, .admin-antrean-cta, .admin-pager button {{ min-height: {T.ADMIN_TINGGI_TOMBOL}; display: inline-flex; align-items: center; justify-content: center; gap: {T.SP_2}; padding: {T.ADMIN_PADDING_TOMBOL}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.ADMIN_SUDUT_TOMBOL}; text-decoration: none; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; cursor: pointer; }}
.admin-tombol {{ background: {T.ADMIN_AKSEN}; border-color: {T.ADMIN_AKSEN}; color: {T.ADMIN_PERMUKAAN}; }}
.admin-tombol:hover {{ background: {T.ADMIN_AKSEN_TEKS}; color: {T.ADMIN_PERMUKAAN}; text-decoration: none; }}
.admin-tautan, .admin-tombol-sekunder, .admin-antrean-cta, .admin-pager button {{ background: {T.ADMIN_PERMUKAAN}; border-color: {T.ADMIN_AKSEN}; color: {T.ADMIN_AKSEN}; }}
.admin-tautan:hover, .admin-tombol-sekunder:hover, .admin-antrean-cta:hover, .admin-pager button:hover {{ background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; text-decoration: none; }}
.admin-bahaya {{ background: {T.ADMIN_BAHAYA_TOMBOL}; border-color: {T.ADMIN_BAHAYA_TOMBOL}; color: {T.ADMIN_PERMUKAAN}; }}
.admin-tautan.admin-bahaya:hover, .admin-tombol.admin-bahaya:hover {{ background: {T.ADMIN_BAHAYA_TEKS}; border-color: {T.ADMIN_BAHAYA_TEKS}; color: {T.ADMIN_PERMUKAAN}; }}
button:disabled, button:disabled:hover {{ background: {T.ADMIN_NETRAL_LATAR}; border-color: {T.ADMIN_BORDER}; color: {T.ADMIN_REDUP}; cursor: not-allowed; }}
.admin-kartu input[readonly]:not([type=hidden]):not([type=checkbox]):not([type=radio]), .admin-kartu textarea[readonly] {{ background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-kartu input:disabled:not([type=hidden]):not([type=checkbox]):not([type=radio]), .admin-kartu select:disabled, .admin-kartu textarea:disabled {{ background-color: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_REDUP}; cursor: not-allowed; }}
.admin-zona-bahaya {{ padding: {T.SP_4}; border: 1px solid {T.ADMIN_BAHAYA_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-zona-bahaya label {{ color: {T.ADMIN_BAHAYA_TEKS}; }}
/* Zona bahaya profil satu bar (mockup .zona): judul dan keterangan kiri, sandi dan tombol kanan. */
.admin-zona-bahaya.admin-zona-bar {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_4}; padding: 22px 28px; border-radius: {T.ADMIN_SUDUT_KARTU}; }}
.admin-zona-teks {{ flex: 1 1 16rem; min-width: 0; }}
.admin-zona-teks h2 {{ margin: 0; }}
.admin-zona-teks .admin-meta {{ margin: {T.SP_2} 0 0; }}
.admin-zona-bar .admin-form-bagian {{ flex-direction: row; flex-wrap: wrap; align-items: flex-end; gap: {T.SP_3}; margin: 0; }}
.admin-chip-baris, .admin-aksi-baca {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: {T.SP_4} 0; }}
.admin-chip {{ display: inline-flex; align-items: center; gap: {T.SP_2}; min-height: {T.ADMIN_TINGGI_CHIP}; padding: {T.ADMIN_PADDING_CHIP}; border: 1px solid {T.ADMIN_BORDER_PIL}; border-radius: {T.ADMIN_SUDUT_CHIP}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; text-decoration: none; cursor: pointer; }}
.admin-chip:hover {{ border-color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.admin-chip[aria-current="true"] {{ border: 2px solid {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 700; }}
.admin-kartu.admin-status-baris {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_3} {T.SP_5}; padding: {T.SP_5} {T.SP_5}; }}
.admin-status-baris h2 {{ display: inline-flex; align-items: center; gap: {T.SP_3}; margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-titik-status {{ width: 12px; height: 12px; flex: none; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_BAIK_TITIK}; }}
.admin-titik-status.admin-titik-netral {{ background: {T.ADMIN_NETRAL_TITIK}; }}
.admin-dua-kolom.admin-kolom-2-1 {{ grid-template-columns: minmax(0,2fr) minmax(0,1fr); }}
.admin-form-bagian {{ display: flex; flex-direction: column; gap: {T.SP_5}; }}
.admin-form-bagian label {{ margin: 0; }}
.admin-kartu label.admin-cek:has(input[type=checkbox]) {{ display: flex; align-items: flex-start; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; padding: 0; background: none; }}
.admin-cek input[type=checkbox] {{ margin: 2px 0 0; flex: none; }}
.admin-cek > span {{ display: flex; flex-direction: column; gap: 2px; }}
.admin-bagian {{ display: flex; flex-direction: column; gap: {T.SP_3}; padding-top: {T.SP_5}; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-kartu label:has(input[name="reauth"]) {{ max-width: {T.LEBAR_KONTEN}; }}
.admin-form-pendek {{ max-width: {T.LEBAR_KONTEN}; }}
.admin-form-dua {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
@media (max-width: 51.25rem) {{ .admin-form-dua {{ grid-template-columns: minmax(0, 1fr); }} }}
.admin-pratinjau {{ padding: {T.SP_5}; border: 1px dashed {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_HOVER}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-kepala-aksi .admin-form-cari {{ flex: 0 1 360px; min-width: 240px; flex-wrap: nowrap; gap: {T.SP_3}; align-items: center; }}
.admin-kepala-aksi .admin-form-cari > label.admin-cari {{ display: block; flex: 1 1 auto; min-width: 0; margin: 0; }}
.admin-kepala-aksi > .admin-grup-cari {{ flex: 0 1 auto; flex-wrap: nowrap; max-width: 100%; }}
.admin-grup-cari .admin-tombol {{ white-space: nowrap; }}
.admin-grup-cari {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: center; }}
.admin-cari input {{ display: block; width: 100%; min-height: {T.ADMIN_TINGGI_INPUT}; padding: {T.SP_2} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
.admin-filter-lanjutan {{ margin: 0 0 {T.SP_4}; }}
.admin-filter-lanjutan > div {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 240px)); gap: {T.SP_4}; align-items: end; padding: {T.SP_1} 0 {T.SP_2}; }}
.admin-filter-lanjutan label {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-filter-lanjutan button {{ min-height: {T.ADMIN_TINGGI_TOMBOL}; }}
.admin-filter-lanjutan select {{ display: block; width: 100%; min-height: {T.ADMIN_TINGGI_INPUT}; margin-top: {T.SP_2}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
.admin-kpi-hero {{ display: flex; flex-direction: column; gap: {T.SP_5}; }}
.admin-kpi-hero-kepala {{ display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: {T.SP_2}; }}
.admin-kpi-hero-kepala h2 {{ margin: 0; }}
.admin-kpi-hero-kepala .admin-meta {{ margin-left: auto; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-kpi-hero-angka {{ display: flex; flex-wrap: wrap; align-items: flex-end; gap: {T.SP_5} {T.SP_6}; }}
.admin-kpi-hero-angka > div {{ display: flex; flex-direction: column; gap: 2px; }}
.admin-kpi-hero-angka strong {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-kpi-hero-angka .admin-angka {{ font-size: {T.UKURAN_ANGKA_DEWASA}; line-height: 1.1; }}
.admin-kpi-hero .admin-bilah {{ margin: 0; background: {T.ADMIN_NAV_HOVER}; }}
.admin-bilah-skala {{ display: flex; justify-content: space-between; margin-top: -12px; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-kartu.admin-kosong-kartu {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.ADMIN_JARAK_KOSONG}; padding: {T.ADMIN_PADDING_KOSONG}; text-align: left; }}
.admin-kosong-maskot {{ display: flex; align-items: center; justify-content: center; flex: none; width: 72px; height: 72px; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN}; }}
.admin-kartu.admin-galat-kartu {{ border-color: {T.ADMIN_BAHAYA_BORDER}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-galat-kartu .admin-kosong-maskot {{ background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-galat-kartu h2 {{ color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-kosong-isi {{ display: flex; flex-direction: column; gap: {T.SP_2}; flex: 1 1 16rem; min-width: 0; }}
.admin-kosong-isi .admin-aksi-baca {{ margin-top: {T.SP_2}; }}
.admin-kosong-kartu h2, .admin-kosong-kartu p {{ margin: 0; }}
.admin-kosong-kartu p {{ max-width: 34rem; color: {T.ADMIN_REDUP}; line-height: 1.6; }}
.admin-tab[aria-selected="true"] {{ color: {T.ADMIN_AKSEN}; border-bottom-color: {T.ADMIN_AKSEN}; font-weight: 700; }}
.admin-tab-baris {{ display: flex; flex-wrap: wrap; column-gap: {T.SP_5}; margin-bottom: {T.SP_4}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-tab {{ display: inline-flex; align-items: center; flex: none; min-height: {T.TINGGI_KONTROL}; padding: 0; border-bottom: 3px solid transparent; color: {T.ADMIN_REDUP}; font-weight: 600; text-decoration: none; }}
.admin-tab:hover {{ color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.admin-tab[aria-current="page"] {{ color: {T.ADMIN_AKSEN}; border-bottom-color: {T.ADMIN_AKSEN}; font-weight: 700; }}
.admin-jejak, .admin-remah {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.ADMIN_JARAK_JEJAK}; margin: 0 0 {T.SP_3}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-jejak a {{ {tautan_jejak} }}
.admin-remah a {{ {tautan_jejak} }}
.admin-jejak a:hover, .admin-remah a:hover {{ background: none; color: {T.ADMIN_AKSEN_TEKS}; text-decoration: underline; }}
.admin-kartu.admin-filter-riwayat {{ padding: {T.SP_5} {T.SP_5}; margin-bottom: {T.SP_4}; }}
.admin-filter-riwayat {{ margin-bottom: {T.SP_4}; }}
.admin-filter-riwayat > label {{ margin: 0; flex: 0 1 11rem; }}
.admin-kartu.admin-filter-riwayat > label {{ margin: 0; flex: 1 1 11rem; }}
.admin-kartu.admin-filter-riwayat > label:first-of-type {{ flex-basis: 11rem; }}
.admin-rentang-cepat {{ flex: 1 1 100%; margin: 0; }}
.admin-hari {{ padding: 0 {T.SP_5}; }}
.admin-hari h3 {{ margin: 0; padding: {T.SP_4} 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; color: {T.ADMIN_REDUP}; }}
.admin-entri-daftar {{ list-style: none; margin: 0; padding: 0; }}
.admin-entri {{ padding: {T.SP_3} 0; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-entri-baris {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; }}
.admin-entri-jam {{ flex: none; min-width: 3.5rem; color: {T.ADMIN_REDUP}; font-variant-numeric: tabular-nums; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-entri-kalimat {{ flex: 1 1 16rem; min-width: 0; }}
.admin-daftar-status {{ list-style: none; margin: 0; padding: 0; }}
.kurikulum-daftar {{ list-style: none; margin: 0 0 {T.SP_4}; padding: 0; }}
.kurikulum-daftar li {{ padding: {T.SP_3} 0; border-bottom: 1px solid {T.ADMIN_PEMISAH}; overflow-wrap: anywhere; }}
/* Baris cetakan satu baris seperti .antre (mockup): judul kiri, chip dan Periksa sebaris kanan. */
.kurikulum-daftar li.admin-baris-cetakan {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3}; }}
.kurikulum-daftar li.admin-baris-cetakan > div:first-child {{ flex: 1 1 14rem; min-width: 0; }}
.kurikulum-daftar li.admin-baris-cetakan .admin-aksi-baca {{ margin: 0; }}
.kurikulum-kepala {{ margin: 0 0 {T.SP_2}; font-weight: 600; }}
.admin-baris-status {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_4} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; font-weight: 600; }}
.admin-baris-status.perhatian {{ background: {T.ADMIN_BANNER_LATAR}; color: {T.ADMIN_BANNER_TEKS}; }}
.admin-kaki-garis {{ padding-top: {T.SP_4}; border-top: 1px solid {T.ADMIN_BORDER}; }}
.admin-kaki-garis p {{ margin: 0 0 {T.SP_2}; }}
.admin-seksi-kepala p {{ margin: 0; }}
.admin-seksi-kepala {{ margin-bottom: {T.SP_4}; }}
.admin-tahap {{ display: flex; flex-direction: column; gap: {T.SP_1}; }}
.admin-tahap-aktif .admin-meta {{ color: {T.ADMIN_AKSEN_TEKS}; font-weight: 600; }}
.admin-tahap-hint {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-kelompok {{ margin: 0 0 {T.SP_6}; }}
.admin-kelompok-judul {{ margin: 0 0 {T.SP_4}; font-size: {T.UKURAN_JUDUL_DEWASA}; }}
.admin-fitur-kepala {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_2} {T.SP_4}; margin: 0 0 {T.SP_3}; }}
.admin-kartu .admin-fitur-kepala h2, .admin-kartu .admin-fitur-kepala h3 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-badge.admin-status-besar {{ margin: 0; padding: {T.SP_2} {T.SP_4}; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-kartu-fitur > p {{ margin: 0 0 {T.SP_4}; }}
.admin-aksi-ubah {{ margin: {T.SP_3} 0; }}
.admin-aksi-ubah > summary {{ list-style: none; width: fit-content; max-width: 100%; }}
.admin-aksi-ubah > summary::-webkit-details-marker {{ display: none; }}
.admin-aksi-ubah[open] > summary {{ margin-bottom: {T.SP_4}; }}
.admin-tombol.admin-bahaya-garis {{ background: {T.ADMIN_PERMUKAAN}; border-color: {T.ADMIN_BAHAYA_TOMBOL}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-tombol.admin-bahaya-garis:hover {{ background: {T.ADMIN_BAHAYA_LATAR}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-detail-teknis {{ margin-top: {T.SP_3}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-detail-teknis > summary {{ display: flex; align-items: center; min-height: {T.TARGET_SENTUH}; cursor: pointer; }}
.admin-detail-teknis p {{ margin: 0 0 {T.SP_2}; }}
.admin-tautan-teks {{ color: {T.ADMIN_AKSEN}; font-weight: 600; }}
.admin-ringkasan-daftar {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,19rem),1fr)); gap: {T.SP_3}; }}
.admin-ringkasan-item {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-ringkasan-item {{ flex-wrap: wrap; }}
.admin-ringkasan-item a {{ display: inline-flex; align-items: center; flex: 1 1 9rem; min-height: {T.TARGET_SENTUH}; }}
.admin-ringkasan-item .admin-badge {{ flex: none; white-space: nowrap; }}
.admin-langkah {{ list-style: none; margin: {T.SP_4} 0 0; padding: 0; counter-reset: langkah; display: flex; flex-direction: column; gap: {T.SP_3}; }}
.admin-langkah-item {{ counter-increment: langkah; display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-langkah-item::before {{ content: counter(langkah); flex: none; width: 2rem; height: 2rem; display: grid; place-items: center; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_NETRAL_TEKS}; font-weight: 700; }}
.admin-langkah-item.selesai::before {{ background: {T.ADMIN_BAIK_LATAR}; color: {T.ADMIN_BAIK_TEKS}; }}
.admin-langkah-item.belum::before {{ background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; }}
.admin-langkah-isi {{ flex: 1 1 14rem; min-width: 0; display: flex; flex-direction: column; gap: {T.SP_1}; }}
.admin-kesehatan > summary {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; min-height: {T.TARGET_SENTUH}; cursor: pointer; }}
.admin-kartu.admin-kesehatan > summary h2 {{ margin: 0; }}
.admin-prasyarat {{ margin: {T.SP_4} 0; }}
.admin-prasyarat > summary {{ display: flex; align-items: center; min-height: {T.TARGET_SENTUH}; font-weight: 600; cursor: pointer; }}
.admin-prasyarat .admin-baris-status {{ padding: {T.SP_3} {T.SP_4}; }}
.admin-ai-grid {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12.5rem),1fr)); gap: {T.SP_3}; margin-bottom: {T.SP_4}; }}
.admin-ai-tile {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_2}; padding: {T.SP_4} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-ai-tile strong {{ font-size: {T.UKURAN_ANGKA_DEWASA}; }}
form[action="/admin/layanan/dukungan"] {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,15rem),1fr)); gap: {T.SP_1} {T.SP_4}; align-items: start; }}
form[action="/admin/layanan/dukungan"] > p, form[action="/admin/layanan/dukungan"] > label:has(input[type=checkbox]), form[action="/admin/layanan/dukungan"] > label[for="dukungan-wa"], form[action="/admin/layanan/dukungan"] > label[for="dukungan-reauth"], form[action="/admin/layanan/dukungan"] > button {{ grid-column: 1 / -1; }}
form[action="/admin/layanan/dukungan"] > button, form[action="/admin/layanan/pembayaran"] > button {{ justify-self: start; }}
form[action="/admin/layanan/pembayaran"], form[action="/admin/layanan/dukungan"] {{ max-width: {T.LEBAR_KONTEN}; padding-top: {T.SP_4}; border-top: 1px solid {T.ADMIN_PEMISAH}; margin-top: {T.SP_4}; }}
.admin-cnt {{ font-size: {T.UKURAN_TEKS_META}; font-weight: 700; line-height: 1.25; background: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_NETRAL_TEKS}; border-radius: {T.ADMIN_SUDUT_CACAH}; padding: {T.ADMIN_PADDING_CACAH}; }}
.admin-chip[aria-current="true"] .admin-cnt {{ background: {T.ADMIN_PERMUKAAN}; }}
.admin-kartu.admin-kartu-tabel {{ padding: 0; overflow: hidden; }}
.admin-bukti-kosong {{ margin: 0; padding: {T.SP_4} {T.SP_5}; }}
.admin-kartu-kepala {{ display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: {T.SP_2}; padding: {T.SP_4} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-kartu-kepala h2 {{ margin: 0; }}
.admin-kartu-catatan {{ margin: 0; padding: {T.SP_3} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-kartu-kaki {{ padding: 0 {T.SP_5} {T.SP_5}; }}
.admin-kartu-kaki .admin-meta {{ margin: {T.SP_4} 0 0; }}
.admin-kartu-tabel .admin-tabel th, .admin-kartu-tabel .admin-tabel td {{ vertical-align: middle; }}
.admin-kartu-tabel .kur-tabel {{ min-width: 46rem; }}
.admin-kartu-tabel .kur-tabel td {{ vertical-align: top; }}
.kur-soal-daftar {{ list-style: none; margin: 0 0 {T.SP_4}; padding: 0; }}
.kur-soal-daftar > li {{ padding: {T.SP_4} 0; border-bottom: 1px solid {T.ADMIN_PEMISAH}; overflow-wrap: anywhere; }}
.kur-soal .teks, .kur-soal .tanya {{ display: block; }}
.kur-soal .tanya {{ margin-top: {T.SP_2}; font-weight: 600; }}
.kur-soal svg {{ max-width: 100%; height: auto; }}
.kur-kunci {{ margin: {T.SP_3} 0 0; }}
.kur-aksi-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_4}; align-items: center; margin: {T.SP_3} 0; }}
.admin-lembaga-lepas {{ padding-bottom: {T.SP_4}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-tombol-kecil {{ min-height: {T.ADMIN_TINGGI_TOMBOL_KECIL}; padding: {T.ADMIN_PADDING_TOMBOL_KECIL}; font-size: {T.UKURAN_TEKS_CATATAN}; font-weight: 700; border-radius: {T.ADMIN_SUDUT_TOMBOL_KECIL}; }}
.admin-zona-berkas {{ display: grid; justify-items: center; gap: {T.SP_2}; padding: {T.SP_5} {T.SP_4}; border: 2px dashed {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; text-align: center; cursor: pointer; }}
.admin-zona-berkas input[type="file"] {{ max-width: 100%; font: inherit; }}
.admin-zona-berkas:focus-within {{ outline: 2px solid {T.ADMIN_AKSEN}; outline-offset: 2px; }}
.admin-zona-berkas.admin-zona-aktif {{ border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; }}
.admin-pihak {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_3} 0; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-pihak:last-child {{ border-bottom: 0; padding-bottom: 0; }}
.admin-pihak-peran {{ flex: none; min-width: 6rem; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-pihak-isi {{ flex: 1 1 12rem; min-width: 0; display: flex; flex-direction: column; gap: 2px; }}
.admin-lembaga .admin-bagian, .admin-profil .admin-bagian {{ margin: 0; padding-left: {T.SP_5}; padding-right: {T.SP_5}; }}
.admin-lembaga > .admin-bagian:last-child, .admin-profil > .admin-bagian:last-child {{ padding-bottom: {T.SP_5}; }}
.admin-ringkas {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12.5rem),1fr)); gap: {T.SP_3}; margin-bottom: {T.SP_4}; }}
.admin-ringkas-kartu {{ display: flex; flex-direction: column; gap: 2px; padding: {T.SP_4} {T.SP_5}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERMUKAAN}; }}
.admin-ringkas-kartu strong {{ font-size: {T.UKURAN_ANGKA_DEWASA}; line-height: 1.1; }}
.admin-ringkas-kartu span {{ color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-heat {{ text-align: center; min-width: 3.25rem; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; font-variant-numeric: tabular-nums; }}
.admin-heat-0 {{ color: {T.ADMIN_REDUP}; background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-heat-1 {{ color: {T.ADMIN_AKSEN_TEKS}; background: {T.ADMIN_AKSEN_LATAR}; }}
.admin-heat-2 {{ color: {T.ADMIN_TEKS}; background: color-mix(in srgb, {T.ADMIN_AKSEN} 40%, {T.ADMIN_PERMUKAAN}); }}
.admin-heat-3 {{ color: {T.ADMIN_PERMUKAAN}; background: {T.ADMIN_AKSEN}; }}
.admin-heat-kepala, .admin-heat-total {{ text-align: center; font-variant-numeric: tabular-nums; }}
.admin-heat-tabel td.admin-heat {{ border-left: 2px solid {T.ADMIN_PERMUKAAN}; border-right: 2px solid {T.ADMIN_PERMUKAAN}; }}
.admin-heat-legenda {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.admin-heat-legenda .admin-heat {{ display: inline-block; padding: 2px {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; }}
.admin-pakai-rincian {{ margin-top: {T.SP_4}; }}
.admin-pakai-rincian .admin-tabel-wrap {{ margin: {T.SP_3} 0 {T.SP_4}; }}
.admin-sel-nama {{ display: flex; align-items: center; gap: {T.SP_3}; font-weight: 600; }}
.admin-avatar {{ display: inline-flex; align-items: center; justify-content: center; flex: none; width: 36px; height: 36px; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_NAV_HOVER}; color: {T.ADMIN_NETRAL_TEKS}; font-weight: 700; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-redup {{ color: {T.ADMIN_REDUP}; }}
.admin-badge {{ display: inline-flex; align-items: center; gap: {T.SP_2}; padding: 3px {T.SP_3}; margin: 2px {T.SP_1} 2px 0; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_META}; font-weight: 600; color: {T.ADMIN_NETRAL_TEKS}; background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-badge::before {{ content: '•'; }}
.admin-badge.perhatian {{ color: {T.ADMIN_PERHATIAN_TEKS}; background: {T.ADMIN_PERHATIAN_LATAR}; }}
.admin-badge.batal {{ color: {T.ADMIN_BAHAYA_TEKS}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-badge.bien {{ color: {T.ADMIN_BAIK_TEKS}; background: {T.ADMIN_BAIK_LATAR}; }}
.admin-sel-teks {{ display: flex; flex-direction: column; min-width: 0; }}
.admin-sel-sub {{ display: block; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 400; color: {T.ADMIN_REDUP}; }}
.admin-tautan-kecil {{ min-height: {T.ADMIN_TINGGI_TOMBOL_KECIL}; padding: {T.ADMIN_PADDING_TOMBOL_KECIL}; font-size: {T.UKURAN_TEKS_CATATAN}; font-weight: 700; border-radius: {T.ADMIN_SUDUT_TOMBOL_KECIL}; }}
.admin-wa-samar {{ white-space: nowrap; }}
.admin-banner-info {{ margin: 0 0 {T.SP_4}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_NETRAL_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-lipat-kecil {{ margin: 0 0 {T.SP_4}; }}
.admin-lipat-kecil > summary {{ display: flex; align-items: center; min-height: {T.TARGET_SENTUH}; cursor: pointer; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_REDUP}; }}
.admin-rincian-daftar {{ display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: {T.SP_1} {T.SP_4}; margin: 0 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-rincian-daftar dt {{ color: {T.ADMIN_REDUP}; }}
.admin-rincian-daftar dd {{ margin: 0; min-width: 0; overflow-wrap: anywhere; }}
.admin-form-cari, .admin-filtre-periode {{ display: flex; flex-wrap: wrap; gap: {T.SP_4}; align-items: end; }}
.admin-form-cari > label {{ flex: 1 1 160px; }}
.admin-form-cari > label:first-of-type {{ flex-basis: 260px; }}
.admin-kartu label, .admin-filtre-periode label, .admin-filter-riwayat label {{ display: block; margin: {T.SP_3} 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-kartu input:not([type=hidden]):not([type=checkbox]):not([type=radio]), .admin-kartu select, .admin-kartu textarea, .admin-filtre-periode input, .admin-filter-riwayat input:not([type=hidden]), .admin-filter-riwayat select {{ display: block; width: 100%; min-height: {T.ADMIN_TINGGI_INPUT}; margin-top: {T.SP_2}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
.admin-kartu textarea {{ resize: vertical; min-height: 7rem; }}
.admin-kartu fieldset {{ min-width: 0; margin: {T.SP_4} 0; padding: {T.SP_4} {T.SP_5}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-kartu legend {{ padding: 0 {T.SP_2}; font-weight: 600; }}
.admin-kartu fieldset.admin-galat {{ border-color: {T.ADMIN_BAHAYA_BORDER}; }}
.admin-ai-status {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(200px,1fr)); gap: {T.SP_4}; margin: 0 0 {T.SP_4}; }}
.admin-ai-status dt {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-ai-status dd {{ margin: {T.SP_2} 0 0; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-ai-pagu {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,14rem),1fr)); gap: {T.SP_4}; }}
.admin-ai-pagu label {{ margin: 0; }}
.admin-ai-grup {{ margin: 0 0 {T.SP_5}; }}
.admin-kartu fieldset.admin-henti {{ background: {T.ADMIN_PERMUKAAN}; border-color: {T.ADMIN_BAHAYA_BORDER}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-henti legend {{ color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-kartu .admin-henti label:has(input[type=checkbox]) {{ background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-ai-tabel .admin-tabel td[data-angka], .admin-ai-tabel .admin-tabel code {{ white-space: nowrap; }}
.admin-ai-tabel .admin-badge {{ min-width: 12rem; border-radius: {T.RADIUS_KARTU}; }}
.admin-ai-simpan {{ display: flex; flex-wrap: wrap; gap: {T.SP_4}; align-items: flex-end; }}
.admin-ai-simpan > label {{ flex: 0 1 320px; margin: 0; }}
::placeholder {{ color: {T.ADMIN_REDUP}; opacity: 1; }}
.admin-kartu input[type=checkbox], .admin-kartu input[type=radio] {{ width: 20px; height: 20px; vertical-align: middle; margin-right: {T.SP_2}; accent-color: {T.ADMIN_AKSEN}; }}
.admin-kartu label:has(input[type=checkbox]), .admin-kartu label:has(input[type=radio]) {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_3} {T.SP_3}; background: {T.ADMIN_NETRAL_LATAR}; border-radius: {T.RADIUS_SEDANG}; }}
.admin-kartu fieldset.pil-grup {{ margin: {T.SP_3} 0; padding: 0; border: 0; border-radius: 0; }}
"""
    return GAYA_KOMPONEN
