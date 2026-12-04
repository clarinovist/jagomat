"""Panel privat memakai fondasi Jagomat bersama; tema scoped, tanpa aset eksternal."""
import design_tokens as T
from form_style import GAYA_PIL, GAYA_SELECT

GAYA_ADMIN = f"""
{GAYA_SELECT}{GAYA_PIL}
:root {{
  color-scheme: light;
  --admin-latar: {T.ADMIN_LATAR_CERAH};
  --admin-permukaan: {T.ADMIN_PERMUKAAN_CERAH};
  --admin-border: {T.ADMIN_BORDER_CERAH};
  --admin-border-kuat: {T.ADMIN_BORDER_KUAT_CERAH};
  --admin-border-pil: {T.ADMIN_BORDER_PIL_CERAH};
  --admin-pemisah: {T.ADMIN_PEMISAH_CERAH};
  --admin-teks: {T.ADMIN_TEKS_CERAH};
  --admin-redup: {T.ADMIN_REDUP_CERAH};
  --admin-chevron-select: {T.TEKS_VARIAN};
  --admin-aksen: {T.ADMIN_AKSEN_CERAH};
  --admin-aksen-teks: {T.ADMIN_AKSEN_TEKS_CERAH};
  --admin-aksen-latar: {T.ADMIN_AKSEN_LATAR_CERAH};
  --admin-aksen-border: {T.ADMIN_AKSEN_BORDER_CERAH};
  --admin-baik-latar: {T.ADMIN_BAIK_LATAR_CERAH};
  --admin-baik-teks: {T.ADMIN_BAIK_TEKS_CERAH};
  --admin-perhatian-latar: {T.ADMIN_PERHATIAN_LATAR_CERAH};
  --admin-perhatian-teks: {T.ADMIN_PERHATIAN_TEKS_CERAH};
  --admin-banner-latar: {T.ADMIN_BANNER_LATAR_CERAH};
  --admin-banner-border: {T.ADMIN_BANNER_BORDER_CERAH};
  --admin-banner-teks: {T.ADMIN_BANNER_TEKS_CERAH};
  --admin-bahaya-latar: {T.ADMIN_BAHAYA_LATAR_CERAH};
  --admin-bahaya-border: {T.ADMIN_BAHAYA_BORDER_CERAH};
  --admin-bahaya-teks: {T.ADMIN_BAHAYA_TEKS_CERAH};
  --admin-bahaya-tombol: {T.ADMIN_BAHAYA_TOMBOL_CERAH};
  --admin-netral-latar: {T.ADMIN_NETRAL_LATAR_CERAH};
  --admin-netral-teks: {T.ADMIN_NETRAL_TEKS_CERAH};
  --admin-hover: {T.ADMIN_HOVER_CERAH};
  --admin-nav-hover: {T.ADMIN_NAV_HOVER_CERAH};
  --admin-urgen-titik: {T.ADMIN_URGEN_TITIK_CERAH};
  --admin-urgen-teks: {T.ADMIN_URGEN_TEKS_CERAH};
  --admin-aksen-perhatian: {T.ADMIN_AKSEN_PERHATIAN_CERAH};
  --admin-baik-titik: {T.ADMIN_BAIK_TITIK_CERAH};
  --admin-netral-titik: {T.ADMIN_NETRAL_TITIK_CERAH};
}}
@media screen and (prefers-color-scheme: dark) {{
  :root {{
    color-scheme: dark;
    --admin-latar: {T.ADMIN_LATAR_GELAP};
    --admin-permukaan: {T.ADMIN_PERMUKAAN_GELAP};
    --admin-border: {T.ADMIN_BORDER_GELAP};
    --admin-border-kuat: {T.ADMIN_BORDER_KUAT_GELAP};
    --admin-border-pil: {T.ADMIN_BORDER_PIL_GELAP};
    --admin-pemisah: {T.ADMIN_PEMISAH_GELAP};
    --admin-teks: {T.ADMIN_TEKS_GELAP};
    --admin-redup: {T.ADMIN_REDUP_GELAP};
    --admin-chevron-select: {T.ADMIN_REDUP_GELAP};
    --admin-aksen: {T.ADMIN_AKSEN_GELAP};
    --admin-aksen-teks: {T.ADMIN_AKSEN_TEKS_GELAP};
    --admin-aksen-latar: {T.ADMIN_AKSEN_LATAR_GELAP};
    --admin-aksen-border: {T.ADMIN_AKSEN_BORDER_GELAP};
    --admin-baik-latar: {T.ADMIN_BAIK_LATAR_GELAP};
    --admin-baik-teks: {T.ADMIN_BAIK_TEKS_GELAP};
    --admin-perhatian-latar: {T.ADMIN_PERHATIAN_LATAR_GELAP};
    --admin-perhatian-teks: {T.ADMIN_PERHATIAN_TEKS_GELAP};
    --admin-banner-latar: {T.ADMIN_BANNER_LATAR_GELAP};
    --admin-banner-border: {T.ADMIN_BANNER_BORDER_GELAP};
    --admin-banner-teks: {T.ADMIN_BANNER_TEKS_GELAP};
    --admin-bahaya-latar: {T.ADMIN_BAHAYA_LATAR_GELAP};
    --admin-bahaya-border: {T.ADMIN_BAHAYA_BORDER_GELAP};
    --admin-bahaya-teks: {T.ADMIN_BAHAYA_TEKS_GELAP};
    --admin-bahaya-tombol: {T.ADMIN_BAHAYA_TOMBOL_GELAP};
    --admin-netral-latar: {T.ADMIN_NETRAL_LATAR_GELAP};
    --admin-netral-teks: {T.ADMIN_NETRAL_TEKS_GELAP};
    --admin-hover: {T.ADMIN_HOVER_GELAP};
    --admin-nav-hover: {T.ADMIN_NAV_HOVER_GELAP};
    --admin-urgen-titik: {T.ADMIN_URGEN_TITIK_GELAP};
    --admin-urgen-teks: {T.ADMIN_URGEN_TEKS_GELAP};
    --admin-aksen-perhatian: {T.ADMIN_AKSEN_PERHATIAN_GELAP};
    --admin-baik-titik: {T.ADMIN_BAIK_TITIK_GELAP};
    --admin-netral-titik: {T.ADMIN_NETRAL_TITIK_GELAP};
  }}
}}
body.admin-readonly[data-tema="terang"] {{
  color-scheme: light;
  --admin-latar: {T.ADMIN_LATAR_CERAH};
  --admin-permukaan: {T.ADMIN_PERMUKAAN_CERAH};
  --admin-border: {T.ADMIN_BORDER_CERAH};
  --admin-border-kuat: {T.ADMIN_BORDER_KUAT_CERAH};
  --admin-border-pil: {T.ADMIN_BORDER_PIL_CERAH};
  --admin-pemisah: {T.ADMIN_PEMISAH_CERAH};
  --admin-teks: {T.ADMIN_TEKS_CERAH};
  --admin-redup: {T.ADMIN_REDUP_CERAH};
  --admin-chevron-select: {T.TEKS_VARIAN};
  --admin-aksen: {T.ADMIN_AKSEN_CERAH};
  --admin-aksen-teks: {T.ADMIN_AKSEN_TEKS_CERAH};
  --admin-aksen-latar: {T.ADMIN_AKSEN_LATAR_CERAH};
  --admin-aksen-border: {T.ADMIN_AKSEN_BORDER_CERAH};
  --admin-baik-latar: {T.ADMIN_BAIK_LATAR_CERAH};
  --admin-baik-teks: {T.ADMIN_BAIK_TEKS_CERAH};
  --admin-perhatian-latar: {T.ADMIN_PERHATIAN_LATAR_CERAH};
  --admin-perhatian-teks: {T.ADMIN_PERHATIAN_TEKS_CERAH};
  --admin-banner-latar: {T.ADMIN_BANNER_LATAR_CERAH};
  --admin-banner-border: {T.ADMIN_BANNER_BORDER_CERAH};
  --admin-banner-teks: {T.ADMIN_BANNER_TEKS_CERAH};
  --admin-bahaya-latar: {T.ADMIN_BAHAYA_LATAR_CERAH};
  --admin-bahaya-border: {T.ADMIN_BAHAYA_BORDER_CERAH};
  --admin-bahaya-teks: {T.ADMIN_BAHAYA_TEKS_CERAH};
  --admin-bahaya-tombol: {T.ADMIN_BAHAYA_TOMBOL_CERAH};
  --admin-netral-latar: {T.ADMIN_NETRAL_LATAR_CERAH};
  --admin-netral-teks: {T.ADMIN_NETRAL_TEKS_CERAH};
  --admin-hover: {T.ADMIN_HOVER_CERAH};
  --admin-nav-hover: {T.ADMIN_NAV_HOVER_CERAH};
  --admin-urgen-titik: {T.ADMIN_URGEN_TITIK_CERAH};
  --admin-urgen-teks: {T.ADMIN_URGEN_TEKS_CERAH};
  --admin-aksen-perhatian: {T.ADMIN_AKSEN_PERHATIAN_CERAH};
  --admin-baik-titik: {T.ADMIN_BAIK_TITIK_CERAH};
  --admin-netral-titik: {T.ADMIN_NETRAL_TITIK_CERAH};
}}
body.admin-readonly[data-tema="gelap"] {{
  color-scheme: dark;
  --admin-latar: {T.ADMIN_LATAR_GELAP};
  --admin-permukaan: {T.ADMIN_PERMUKAAN_GELAP};
  --admin-border: {T.ADMIN_BORDER_GELAP};
  --admin-border-kuat: {T.ADMIN_BORDER_KUAT_GELAP};
  --admin-border-pil: {T.ADMIN_BORDER_PIL_GELAP};
  --admin-pemisah: {T.ADMIN_PEMISAH_GELAP};
  --admin-teks: {T.ADMIN_TEKS_GELAP};
  --admin-redup: {T.ADMIN_REDUP_GELAP};
  --admin-chevron-select: {T.ADMIN_REDUP_GELAP};
  --admin-aksen: {T.ADMIN_AKSEN_GELAP};
  --admin-aksen-teks: {T.ADMIN_AKSEN_TEKS_GELAP};
  --admin-aksen-latar: {T.ADMIN_AKSEN_LATAR_GELAP};
  --admin-aksen-border: {T.ADMIN_AKSEN_BORDER_GELAP};
  --admin-baik-latar: {T.ADMIN_BAIK_LATAR_GELAP};
  --admin-baik-teks: {T.ADMIN_BAIK_TEKS_GELAP};
  --admin-perhatian-latar: {T.ADMIN_PERHATIAN_LATAR_GELAP};
  --admin-perhatian-teks: {T.ADMIN_PERHATIAN_TEKS_GELAP};
  --admin-banner-latar: {T.ADMIN_BANNER_LATAR_GELAP};
  --admin-banner-border: {T.ADMIN_BANNER_BORDER_GELAP};
  --admin-banner-teks: {T.ADMIN_BANNER_TEKS_GELAP};
  --admin-bahaya-latar: {T.ADMIN_BAHAYA_LATAR_GELAP};
  --admin-bahaya-border: {T.ADMIN_BAHAYA_BORDER_GELAP};
  --admin-bahaya-teks: {T.ADMIN_BAHAYA_TEKS_GELAP};
  --admin-bahaya-tombol: {T.ADMIN_BAHAYA_TOMBOL_GELAP};
  --admin-netral-latar: {T.ADMIN_NETRAL_LATAR_GELAP};
  --admin-netral-teks: {T.ADMIN_NETRAL_TEKS_GELAP};
  --admin-hover: {T.ADMIN_HOVER_GELAP};
  --admin-nav-hover: {T.ADMIN_NAV_HOVER_GELAP};
  --admin-urgen-titik: {T.ADMIN_URGEN_TITIK_GELAP};
  --admin-urgen-teks: {T.ADMIN_URGEN_TEKS_GELAP};
  --admin-aksen-perhatian: {T.ADMIN_AKSEN_PERHATIAN_GELAP};
  --admin-baik-titik: {T.ADMIN_BAIK_TITIK_GELAP};
  --admin-netral-titik: {T.ADMIN_NETRAL_TITIK_GELAP};
}}
/* Warna dasar dropdown (form_style) mengikuti tema admin terang/gelap. */
select {{
  --select-latar: var(--admin-permukaan);
  --select-teks: var(--admin-teks);
  --select-garis: var(--admin-border-kuat);
  --select-garis-kuat: var(--admin-teks);
  --select-fokus: var(--admin-aksen);
}}
.pil-grup {{
  --pil-latar: var(--admin-permukaan);
  --pil-teks: var(--admin-teks);
  --pil-teks-redup: var(--admin-redup);
  --pil-garis: var(--admin-border-kuat);
  --pil-garis-kuat: var(--admin-teks);
  --pil-aktif-latar: var(--admin-aksen);
  --pil-aktif-garis: var(--admin-aksen);
  --pil-aktif-teks: var(--admin-permukaan);
  --pil-kartu-aktif-latar: var(--admin-aksen-latar);
}}
select:not([multiple]):not([size]) {{
  background-image:
    linear-gradient(45deg, transparent 50%, var(--admin-chevron-select) 50%),
    linear-gradient(135deg, var(--admin-chevron-select) 50%, transparent 50%) !important;
}}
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
.admin-nav-daftar {{ gap: {T.SP_4}; }}
.admin-nav-label {{ margin: 0; padding: 0 {T.SP_3} {T.SP_2}; line-height: normal; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; }}
.admin-menu a {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; color: {T.ADMIN_TEKS}; text-decoration: none; font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 500; }}
.admin-menu a svg {{ flex: none; color: {T.ADMIN_REDUP}; }}
.admin-menu a[aria-current="page"] svg {{ color: {T.ADMIN_AKSEN_TEKS}; }}
.admin-nav-label-menu {{ flex: 1; min-width: 0; }}
.admin-nav-badge {{ background: {T.ADMIN_AKSEN_PERHATIAN}; color: {T.ADMIN_PERMUKAAN}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; line-height: 1.25; border-radius: {T.RADIUS_PIL}; padding: 2px {T.SP_2}; }}
.admin-nav-titik {{ width: 8px; height: 8px; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_AKSEN_PERHATIAN}; flex: none; }}
.admin-nav-tanda {{ flex: none; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; }}
.admin-menu a[aria-current="page"] .admin-nav-tanda {{ color: inherit; }}
.admin-nav-lainnya > details > summary {{ display: flex; align-items: center; gap: {T.SP_2}; min-height: {T.TARGET_SENTUH}; padding-bottom: 0; list-style: none; }}
.admin-nav-lainnya > details > summary::-webkit-details-marker {{ display: none; }}
.admin-nav-lainnya > details[open] > summary .admin-panah {{ transform: rotate(180deg); }}
.admin-sr {{ position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }}
.admin-menu a:hover {{ background: {T.ADMIN_NAV_HOVER}; }}
.admin-menu a[aria-current="page"] {{ color: {T.ADMIN_AKSEN_TEKS}; background: {T.ADMIN_AKSEN_LATAR}; font-weight: 600; }}
.admin-utama {{ min-width: 0; width: 100%; max-width: 100rem; margin: 0 auto; padding: {T.SP_5} {T.SP_6} {T.SP_7}; }}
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
.admin-kepala h1 {{ margin: 0 0 {T.SP_1}; line-height: 1.2; font-size: {T.UKURAN_JUDUL_DEWASA}; font-weight: 700; letter-spacing: -.01em; }}
.admin-sub {{ margin: 0; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-utama main {{ min-width: 0; overflow-wrap: anywhere; }}
.admin-kartu, .admin-stat {{ background: {T.ADMIN_PERMUKAAN}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_5}; min-width: 0; }}
.admin-kartu {{ margin-bottom: {T.SP_5}; }}
.admin-kartu h2 {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; margin: 0 0 {T.SP_4}; }}
.admin-kartu h3 {{ font-size: {T.UKURAN_BADAN_LAYAR}; margin: 0 0 {T.SP_3}; }}
.admin-meta, .admin-sub, .sub {{ color: {T.ADMIN_REDUP}; }}
.admin-meta, .admin-footer, .admin-kartu small {{ font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-footer {{ margin-top: {T.SP_5}; padding-top: {T.SP_4}; border-top: 1px solid {T.ADMIN_BORDER}; color: {T.ADMIN_REDUP}; }}
.admin-catatan, .admin-banner {{ background: {T.ADMIN_BANNER_LATAR}; border-color: {T.ADMIN_BANNER_BORDER}; color: {T.ADMIN_BANNER_TEKS}; }}
.admin-galat, .pesan.galat {{ background: {T.ADMIN_BAHAYA_LATAR}; border: 1px solid {T.ADMIN_BAHAYA_BORDER}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.pesan {{ padding: {T.SP_4} {T.SP_5}; border: 1px solid {T.ADMIN_AKSEN_BORDER}; background: {T.ADMIN_AKSEN_LATAR}; border-radius: {T.RADIUS_KARTU}; margin-bottom: {T.SP_5}; }}
.admin-tombol, .admin-tautan, .admin-chip, .admin-antrean-cta, .admin-pager button {{ min-height: {T.TINGGI_KONTROL}; display: inline-flex; align-items: center; justify-content: center; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; text-decoration: none; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; cursor: pointer; }}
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
.admin-chip-baris, .admin-aksi-baca, .riset-aksi-atas {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: {T.SP_4} 0; }}
.admin-chip {{ min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4}; border-radius: {T.RADIUS_PIL}; border-color: {T.ADMIN_BORDER_PIL}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_REDUP}; }}
.admin-chip:hover {{ border-color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.admin-chip[aria-current="true"] {{ padding: 0 calc({T.SP_4} - 1px); border: 2px solid {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 700; }}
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
.admin-pratinjau {{ padding: {T.SP_5}; border: 1px dashed {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_HOVER}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-pendaftaran .admin-seksi-kepala h2 {{ display: inline-flex; align-items: center; gap: {T.SP_3}; }}
.admin-pendaftaran details {{ margin-top: {T.SP_4}; }}
.admin-pendaftaran summary {{ cursor: pointer; font-weight: 600; min-height: {T.TARGET_SENTUH}; }}
.admin-kepala-aksi .admin-form-cari {{ flex: 0 1 360px; min-width: 240px; flex-wrap: nowrap; gap: {T.SP_3}; align-items: center; }}
.admin-kepala-aksi .admin-form-cari > label.admin-cari {{ display: block; flex: 1 1 auto; min-width: 0; margin: 0; }}
.admin-kepala-aksi > .admin-grup-cari {{ flex: 0 1 auto; flex-wrap: nowrap; max-width: 100%; }}
.admin-grup-cari .admin-tombol {{ white-space: nowrap; }}
.admin-grup-cari {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: center; }}
.admin-cari input {{ display: block; width: 100%; min-height: {T.TINGGI_KONTROL}; padding: {T.SP_2} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
.admin-filter-lanjutan {{ margin: 0 0 {T.SP_4}; }}
.admin-filter-lanjutan > div {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 240px)); gap: {T.SP_4}; align-items: end; padding: {T.SP_1} 0 {T.SP_2}; }}
.admin-filter-lanjutan label {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-filter-lanjutan button {{ min-height: {T.TINGGI_KONTROL}; }}
.admin-filter-lanjutan select {{ display: block; width: 100%; min-height: {T.TINGGI_KONTROL}; margin-top: {T.SP_2}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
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
.admin-kartu.admin-kosong-kartu {{ display: flex; flex-direction: column; align-items: center; gap: {T.SP_2}; padding: {T.SP_6} {T.SP_5}; text-align: center; }}
.admin-kosong-kartu h2, .admin-kosong-kartu p {{ margin: 0; }}
.admin-kosong-kartu p {{ max-width: 34rem; color: {T.ADMIN_REDUP}; line-height: 1.6; }}
.admin-tab-baris {{ display: flex; flex-wrap: wrap; column-gap: {T.SP_5}; margin-bottom: {T.SP_4}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-tab {{ display: inline-flex; align-items: center; flex: none; min-height: {T.TINGGI_KONTROL}; padding: 0; border-bottom: 3px solid transparent; color: {T.ADMIN_REDUP}; font-weight: 600; text-decoration: none; }}
.admin-tab:hover {{ color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.admin-tab[aria-current="page"] {{ color: {T.ADMIN_AKSEN}; border-bottom-color: {T.ADMIN_AKSEN}; font-weight: 700; }}
.admin-jejak {{ margin: 0 0 {T.SP_4}; }}
.admin-jejak a {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; color: {T.ADMIN_AKSEN}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; text-decoration: none; }}
.admin-jejak a:hover {{ text-decoration: underline; }}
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
.admin-cnt {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; line-height: 1.25; background: {T.ADMIN_NAV_HOVER}; color: {T.ADMIN_NETRAL_TEKS}; border-radius: {T.RADIUS_PIL}; padding: 2px {T.SP_2}; }}
.admin-chip[aria-current="true"] .admin-cnt {{ background: {T.ADMIN_PERMUKAAN}; }}
.admin-kartu.admin-kartu-tabel {{ padding: 0; overflow: hidden; }}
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
.admin-tombol-kecil {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; }}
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
.admin-badge {{ display: inline-flex; align-items: center; gap: {T.SP_2}; padding: 3px {T.SP_3}; margin: 2px {T.SP_1} 2px 0; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_NETRAL_TEKS}; background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-badge::before {{ content: '•'; }}
.admin-badge.perhatian {{ color: {T.ADMIN_PERHATIAN_TEKS}; background: {T.ADMIN_PERHATIAN_LATAR}; }}
.admin-badge.batal {{ color: {T.ADMIN_BAHAYA_TEKS}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-badge.bien {{ color: {T.ADMIN_BAIK_TEKS}; background: {T.ADMIN_BAIK_LATAR}; }}
.admin-sel-teks {{ display: flex; flex-direction: column; min-width: 0; }}
.admin-sel-sub {{ display: block; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 400; color: {T.ADMIN_REDUP}; }}
.admin-tautan-kecil {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; font-weight: 500; }}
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
.admin-kartu input:not([type=hidden]):not([type=checkbox]):not([type=radio]), .admin-kartu select, .admin-kartu textarea, .admin-filtre-periode input, .admin-filter-riwayat input:not([type=hidden]), .admin-filter-riwayat select {{ display: block; width: 100%; min-height: {T.TINGGI_KONTROL}; margin-top: {T.SP_2}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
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
/* Grid ketuk jadwal tetap (Fase 4b): sel = tombol aria-pressed, warna mengikuti tema admin. */
.admin-kartu .jt-grid {{ display: flex; flex-direction: column; gap: {T.SP_2}; overflow-x: auto; margin: {T.SP_3} 0; }}
.admin-kartu .jt-grid[hidden] {{ display: none; }}
.admin-kartu .jt-meta-st {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: var(--admin-redup); }}
.admin-kartu .jt-grid-tabel {{ border-collapse: separate; border-spacing: 3px; width: 100%; max-width: 40rem; min-width: 300px; table-layout: fixed; }}
.admin-kartu .jt-grid-tabel caption {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
.admin-kartu .jt-grid-tabel th {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: var(--admin-redup); text-align: center; padding: 2px; }}
.admin-kartu .jt-grid-tabel tbody th {{ text-align: right; padding-right: {T.SP_2}; width: 3.5rem; font-variant-numeric: tabular-nums; }}
.admin-kartu .jt-grid-tabel thead td {{ width: 3.5rem; }}
.admin-kartu .jt-grid-tabel abbr {{ text-decoration: none; }}
.admin-kartu .jt-grid-tabel td {{ padding: 0; }}
.admin-kartu .jt-sel {{ display: block; width: 100%; min-height: 32px; margin: 0; padding: 0; border-radius: {T.RADIUS_KECIL}; cursor: pointer;
  background: var(--admin-netral-latar); border: 1px dashed var(--admin-border-kuat); touch-action: manipulation; }}
.admin-kartu .jt-sel[aria-pressed="true"] {{ background: var(--admin-aksen); border: 1px solid var(--admin-aksen); }}
.admin-kartu .jt-sel:hover:not(:disabled) {{ border-style: solid; border-color: var(--admin-aksen); }}
.admin-kartu .jt-sel:disabled {{ cursor: not-allowed; opacity: .55; }}
.admin-kartu .jt-grid-ringkas {{ margin: 0; font-weight: 600; }}
.admin-kartu .jt-grid-galat {{ margin: 0; padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; background: var(--admin-bahaya-latar); color: var(--admin-bahaya-teks); }}
.admin-kartu .jt-atur-menit > summary {{ min-height: {T.TARGET_SENTUH}; display: flex; align-items: center; font-weight: 600; color: var(--admin-aksen-teks); }}
.admin-kartu button[type=submit]:disabled {{ opacity: .55; cursor: not-allowed; }}
@media (forced-colors: active) {{ .admin-kartu .jt-sel[aria-pressed="true"] {{ background: Highlight; }} }}
.admin-kartu .pil-grup > legend {{ padding: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
/* K5b: alasan refund tulis sendiri hanya tampil saat "Lainnya" dipilih (tanpa :has() = selalu tampil). */
.admin-kartu form:has(input[name="catatan_kode"]) .refund-teks {{ display: none; }}
.admin-kartu form:has(input[name="catatan_kode"][value="lainnya"]:checked) .refund-teks {{ display: block; margin: 0 0 {T.SP_3}; }}
.admin-kartu .pil-grup label.pil, .admin-kartu .pil-grup label.kartu-radio {{ display: flex; margin: 0; padding: 0; min-height: 0; background: none; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-kartu button:not(.tombol-mata) {{ min-height: {T.TINGGI_KONTROL}; }}
.admin-kartu form + form, .admin-form-tindakan form + form {{ margin-top: {T.SP_5}; }}
.admin-form-baris, .admin-aksi-sesi-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: center; }}
.admin-form-baris input:not([type=hidden]), .admin-kartu .admin-form-baris input:not([type=hidden]):not([type=checkbox]):not([type=radio]) {{ width: auto; margin-top: 0; }}
.admin-kartu .admin-aksi-sesi-baris form + form, .admin-kartu .admin-form-baris + .admin-form-baris {{ margin-top: 0; }}
summary {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_3} 0; font-weight: 600; }}
.kolom-sandi {{ display: block; position: relative; min-width: 0; }}
.kolom-sandi > input {{ padding-right: 52px !important; }}
.tombol-mata {{ position: absolute; right: 3px; top: 50%; transform: translateY(-50%); width: {T.TARGET_SENTUH}; height: {T.TARGET_SENTUH}; padding: 0; display: grid; place-items: center; border: 0; border-radius: {T.RADIUS_SEDANG}; background: transparent; color: {T.ADMIN_REDUP}; }}
.admin-tabel-wrap {{ overflow-x: auto; max-width: 100%; }}
.admin-geser {{ display: none; margin: 0; padding: {T.SP_2} {T.SP_5}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-tabel-wrap:focus-visible {{ outline-offset: -3px; }}
.admin-tabel a:focus-visible {{ outline-offset: -3px; }}
.admin-tabel {{ width: 100%; border-collapse: collapse; min-width: 42rem; }}
.admin-tabel th, .admin-tabel td {{ overflow-wrap: normal; word-break: normal; padding: {T.SP_4} {T.SP_4}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; text-align: left; vertical-align: top; }}
.admin-tabel th {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_REDUP}; background: {T.ADMIN_LATAR}; white-space: nowrap; }}
.admin-tabel tbody tr:hover {{ background: {T.ADMIN_HOVER}; }}
.admin-tabel td[data-angka], .admin-tabel th[data-angka] {{ text-align: right; font-variant-numeric: tabular-nums; }}
.admin-tabel a {{ display: inline-flex; min-height: {T.TARGET_SENTUH}; min-width: {T.TARGET_SENTUH}; align-items: center; }}
.admin-kosong {{ color: {T.ADMIN_REDUP}; padding: {T.SP_5}; text-align: center; }}
.admin-pager {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: {T.SP_3}; margin-top: {T.SP_5}; }}
.admin-pager form {{ margin: 0; }}
.admin-rincian {{ display: grid; grid-template-columns: 11rem minmax(0,1fr); gap: {T.SP_2} {T.SP_4}; }}
.admin-rincian dt {{ font-weight: 600; color: {T.ADMIN_REDUP}; }}
.admin-rincian dd {{ margin: 0; overflow-wrap: anywhere; }}
.admin-grid-stat {{ display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: {T.SP_4}; margin-bottom: {T.SP_5}; }}
.admin-grid-stat.admin-belajar-stat {{ grid-template-columns: repeat(3,minmax(0,1fr)); }}
.admin-belajar-stat .admin-stat {{ display: flex; flex-direction: column; gap: {T.SP_2}; align-items: flex-start; }}
.admin-belajar-stat .admin-stat h3 {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-belajar-stat .admin-stat > div {{ display: flex; flex-direction: column; gap: 2px; }}
.admin-hari-daftar {{ list-style: none; margin: {T.SP_3} 0; padding: 0; display: flex; gap: {T.SP_3}; flex-wrap: wrap; }}
.admin-hari {{ display: flex; flex-direction: column; align-items: center; gap: {T.SP_1}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-hari-kotak {{ width: 28px; height: 28px; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_NAV_HOVER}; border: 1px solid {T.ADMIN_BORDER}; }}
.admin-hari-aktif .admin-hari-kotak {{ background: {T.ADMIN_AKSEN}; border-color: {T.ADMIN_AKSEN}; }}
.kap-nav {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_3} {T.SP_5}; }}
.kap-peta td {{ text-align: center; padding: {T.SP_1}; min-width: 2.75rem; }}
.kap-peta td a {{ display: block; min-height: {T.TARGET_SENTUH}; line-height: {T.TARGET_SENTUH}; font-weight: 700; text-decoration: none; color: inherit; }}
.kap-lega {{ background: {T.ADMIN_BAIK_LATAR}; color: {T.ADMIN_BAIK_TEKS}; }}
.kap-tipis {{ background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; }}
.kap-penuh {{ background: {T.ADMIN_BAHAYA_LATAR}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.kap-cukup {{ background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; }}
.kap-banyak {{ background: {T.ADMIN_AKSEN}; color: {T.ADMIN_PERMUKAAN}; }}
.kap-luar {{ color: {T.ADMIN_REDUP}; background: repeating-linear-gradient(135deg, {T.ADMIN_NETRAL_LATAR} 0 4px, transparent 4px 8px); }}
.kap-pilih {{ outline: 3px solid currentColor; outline-offset: -3px; }}
.kap-ajuan {{ border-top: 1px solid {T.BORDER_HALUS}; padding-top: {T.SP_3}; margin-top: {T.SP_3}; }}
.kap-ajuan p {{ margin: 0 0 {T.SP_2}; }}
.kap-aksi {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin-bottom: {T.SP_2}; }}
.kap-aksi form, .kap-aksi button, .admin-kartu .kap-aksi form + form {{ margin: 0; }}
.kap-aksi button[disabled] {{ opacity: .5; cursor: not-allowed; }}
.kap-legenda {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.kap-legenda span {{ padding: 0 {T.SP_2}; border-radius: {T.RADIUS_KARTU}; }}
.kap-sorotan {{ margin: {T.SP_3} 0 0; padding: {T.SP_3} {T.SP_4}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; }}
.kap-daftar {{ list-style: none; margin: 0; padding: 0; }}
.kap-daftar li {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_2}; padding: {T.SP_2} 0; }}
.kap-daftar li + li {{ border-top: 1px solid {T.ADMIN_BORDER}; }}
.kap-daftar small {{ display: block; color: {T.ADMIN_REDUP}; }}
.kap-judul-kecil {{ margin: {T.SP_4} 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_REDUP}; }}
.kap-blok {{ margin-top: {T.SP_4}; }}
.kap-beban {{ display: inline-flex; align-items: center; gap: {T.SP_2}; white-space: nowrap; }}
.kap-meter {{ -webkit-appearance: none; appearance: none; width: 6rem; height: .6rem; }}
.kap-meter::-webkit-meter-bar {{ background: {T.ADMIN_NETRAL_LATAR}; border: 0; border-radius: {T.RADIUS_PIL}; }}
.kap-meter::-webkit-meter-optimum-value {{ background: {T.ADMIN_BAIK_TITIK}; }}
.kap-meter::-moz-meter-bar {{ background: {T.ADMIN_BAIK_TITIK}; }}
.kap-tanda {{ display: inline-block; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; white-space: nowrap; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; }}
.kap-kelas {{ display: flex; flex-wrap: wrap; align-items: flex-end; gap: {T.SP_2}; max-width: none; }}
.admin-kartu .kap-kelas label {{ display: grid; gap: 2px; margin: 0; }}
.kap-kelas select {{ width: auto; min-width: 4rem; }}
.kap-kelas button, .kap-ubah {{ white-space: nowrap; }}
.kap-pilih-guru {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.kap-pilih-guru-butir {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_PIL}; text-decoration: none; color: inherit; background: {T.ADMIN_PERMUKAAN}; }}
.kap-pilih-guru-butir[aria-current="true"] {{ border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 700; }}
.admin-tabel.admin-grid-ketersediaan {{ min-width: 0; table-layout: fixed; }}
.admin-grid-ketersediaan th, .admin-grid-ketersediaan td {{ padding: {T.SP_1}; text-align: center; border: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-grid-ketersediaan th[scope="row"] {{ width: 3.6rem; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; white-space: nowrap; }}
.admin-grid-ketersediaan thead th {{ background: {T.ADMIN_LATAR}; }}
.admin-grid-sel {{ display: flex; align-items: center; justify-content: center; min-height: {T.TARGET_SENTUH}; cursor: pointer; }}
/* Grid 30 menit dirapatkan (F13): label 44 px + padding kartu dulu membuat satu baris ±78 px.
   Kini satu baris ±30 px (td tanpa padding, label tanpa margin), checkbox tetap 24 px supaya nyaman disentuh. Markup dan form tidak berubah. */
.admin-kartu .admin-grid-ketersediaan label.admin-grid-sel {{ min-height: 1.75rem; padding: 0; background: none; border-radius: 0; }}
.admin-grid-sel input {{ width: 1.5rem; height: 1.5rem; margin: 0; accent-color: {T.ADMIN_AKSEN}; }}
/* Ketersediaan ikut mockup (2 Des): judul kartu sejajar isi, grid 30 menit rapat dan berwarna, peta di kolom kanan. */
.kap-kartu > .admin-kartu-kepala {{ padding: 0 0 {T.SP_4}; }}
.kap-pilih-guru-utama {{ margin-bottom: {T.SP_4}; }}
.kap-ringkas {{ margin: 0 0 {T.SP_4}; }}
.kap-kolom {{ display: flex; flex-direction: column; gap: {T.SP_5}; min-width: 0; }}
.kap-kolom > .admin-kartu {{ margin-bottom: 0; }}
.admin-tabel.kap-peta {{ min-width: 0; }}
.admin-kartu fieldset.kap-pil {{ margin: {T.SP_3} 0 0; }}
.admin-kartu .kap-pil .pil > input {{ width: 100%; height: 100%; margin: 0; }}
.admin-kartu .admin-grid-ketersediaan th, .admin-kartu .admin-grid-ketersediaan td {{ padding: 0; }}
.admin-kartu .admin-grid-ketersediaan td label.admin-grid-sel {{ margin: 0; }}
.admin-kartu .admin-grid-ketersediaan td:has(input[name="sel"]:checked) {{ background: {T.ADMIN_AKSEN}; }}
.admin-kartu .admin-grid-ketersediaan td:has(input[name="sel"]:checked) input {{ accent-color: {T.ADMIN_PERMUKAAN}; }}
.admin-kartu .admin-grid-ketersediaan td.admin-grid-terisi {{ background-color: {T.ADMIN_AKSEN_LATAR}; background-image: repeating-linear-gradient(45deg, transparent 0 4px, {T.ADMIN_AKSEN_BORDER} 4px 6px); }}
.kap-legenda .kap-g-tidak::before, .kap-legenda .kap-g-bisa::before, .kap-legenda .kap-g-isi::before {{ content: ""; display: inline-block; width: .9rem; height: .9rem; margin-right: {T.SP_2}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KECIL}; vertical-align: -2px; }}
.kap-legenda .kap-g-tidak::before {{ background: {T.ADMIN_PERMUKAAN}; }}
.kap-legenda .kap-g-bisa::before {{ background: {T.ADMIN_AKSEN}; border-color: {T.ADMIN_AKSEN}; }}
.kap-legenda .kap-g-isi::before {{ background-color: {T.ADMIN_AKSEN_LATAR}; background-image: repeating-linear-gradient(45deg, transparent 0 4px, {T.ADMIN_AKSEN_BORDER} 4px 6px); border-color: {T.ADMIN_AKSEN_BORDER}; }}
.kap-lipat {{ margin: {T.SP_5} 0 0; }}
.kap-lipat > summary {{ min-height: {T.TARGET_SENTUH}; display: flex; align-items: center; font-weight: 600; color: {T.ADMIN_AKSEN_TEKS}; cursor: pointer; }}
.admin-stat h2 {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; margin: 0 0 {T.SP_2}; color: {T.ADMIN_REDUP}; }}
.admin-stat > div {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: {T.SP_2}; }}
.admin-stat strong {{ font-size: {T.UKURAN_ANGKA_DEWASA}; line-height: 1.2; font-variant-numeric: tabular-nums; }}
.admin-stat span {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-ringkasan {{ display: flex; flex-direction: column; gap: {T.SP_5}; }}
.admin-ringkasan > .admin-kartu {{ margin-bottom: 0; }}
.admin-hari-ini {{ display: flex; flex-direction: column; gap: {T.SP_5}; }}
.admin-hari-angka {{ display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: {T.SP_4}; }}
.admin-hari-angka .admin-stat {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_2}; }}
.admin-hari-angka .admin-stat > div {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_1}; }}
.admin-hari-angka .admin-stat .admin-tautan {{ align-self: flex-start; }}
.admin-umur.admin-umur-telat {{ color: {T.ADMIN_URGEN_TEKS}; font-weight: 700; }}
/* Kotak masuk dan Harga & rekening ikut mockup (4 Des 2026); aturan di sini hanya untuk kelas baru di dua layar itu. */
.admin-cari-kotak {{ flex-wrap: nowrap; align-items: flex-end; gap: {T.SP_3}; margin: 0 0 {T.SP_4}; }}
.admin-cari-kotak > label {{ flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; }}
.admin-cari-kotak > label input {{ width: 100%; min-height: {T.TINGGI_KONTROL}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; font: inherit; }}
.admin-cari-kotak > .admin-tombol {{ flex: none; }}
.admin-chip-baris {{ align-items: center; }}
.admin-chip-baris > .admin-chip-judul {{ flex: 0 0 {T.LEBAR_LABEL_CHIP}; }}
.admin-masuk-tabel .admin-chip, .admin-rekening-baris .admin-chip {{ min-height: 0; border-color: transparent; }}
.admin-ubah-harga > summary, .admin-rekening-ubah > summary {{ list-style: none; }}
.admin-ubah-harga > summary::-webkit-details-marker, .admin-rekening-ubah > summary::-webkit-details-marker {{ display: none; }}
.admin-rekening-baris {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_3} {T.SP_4}; }}
.admin-rekening-judul {{ flex: 1 1 14rem; min-width: 0; }}
.admin-rekening-judul h2 {{ margin: 0; }}
.admin-rekening-baris > .admin-rekening-meta {{ flex: 1 1 100%; margin: 0; }}
.admin-rekening-ubah {{ margin-left: auto; }}
.admin-rekening-ubah[open] {{ flex: 1 1 100%; margin-left: 0; }}
.admin-kartu.admin-prioritas {{ padding: 0; background: {T.ADMIN_PERMUKAAN}; overflow: hidden; }}
.admin-prioritas-kepala, .admin-seksi-kepala {{ display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: {T.SP_2}; }}
.admin-prioritas-kepala {{ padding: {T.SP_5} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-kartu.admin-prioritas h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-seksi-kepala h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-prioritas-ket {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-alis {{ margin: 0 0 {T.SP_1}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-antrean {{ list-style: none; margin: 0; padding: 0; }}
.admin-antrean-item {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_4}; padding: {T.SP_4} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-antrean-item:hover {{ background: {T.ADMIN_HOVER}; }}
.admin-urgensi {{ flex: 0 0 96px; display: inline-flex; align-items: center; gap: {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_REDUP}; }}
.admin-urgensi-mendesak {{ color: {T.ADMIN_URGEN_TEKS}; }}
.admin-urgensi-penting {{ color: {T.ADMIN_PERHATIAN_TEKS}; }}
.admin-titik {{ width: 8px; height: 8px; flex: none; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_NETRAL_TITIK}; }}
.admin-urgensi-mendesak .admin-titik {{ background: {T.ADMIN_URGEN_TITIK}; }}
.admin-urgensi-penting .admin-titik {{ background: {T.ADMIN_AKSEN_PERHATIAN}; }}
.admin-antrean-isi {{ flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: {T.SP_1}; }}
.admin-prioritas .admin-antrean-item h3 {{ margin: 0; font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 600; }}
.admin-antrean-isi p {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-ref {{ font-family: ui-monospace, Menlo, monospace; font-size: {T.UKURAN_TEKS_LABEL}; background: {T.ADMIN_NETRAL_LATAR}; border-radius: {T.RADIUS_KECIL}; padding: 2px {T.SP_2}; }}
.admin-umur {{ flex: 0 0 auto; min-width: 84px; white-space: nowrap; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-umur-mendesak {{ color: {T.ADMIN_URGEN_TEKS}; font-weight: 600; }}
.admin-antrean-sisa {{ padding: {T.SP_4} {T.SP_5}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-antrean-catatan, .admin-antrean-kosong {{ margin: 0; padding: {T.SP_4} {T.SP_5}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-antrean-tinjau {{ border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-antrean-tinjau > summary {{ padding: {T.SP_3} {T.SP_5}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-digit-unik {{ background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; border-radius: {T.RADIUS_KECIL}; padding: 0; }}
.admin-form-tolak {{ margin-top: {T.SP_5}; }}
.admin-form-tolak summary {{ color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-order-rincian {{ margin: 0; }}
.admin-order-rincian > div {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: {T.SP_3}; padding: {T.SP_3} 0; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-order-rincian > div:last-child {{ border-bottom: 0; }}
.admin-order-rincian dt {{ color: {T.ADMIN_REDUP}; }}
.admin-order-rincian dd {{ margin: 0; text-align: right; }}
.admin-perjalanan {{ list-style: none; margin: 0 0 {T.SP_4}; padding: 0; }}
.admin-perjalanan li {{ display: flex; align-items: flex-start; gap: {T.SP_4}; padding: {T.SP_3} 0; }}
.admin-perjalanan .admin-titik {{ margin-top: {T.SP_2}; }}
.admin-perjalanan .admin-langkah-merah strong {{ color: {T.ADMIN_URGEN_TEKS}; }}
.admin-perjalanan .admin-langkah-abu strong {{ color: {T.ADMIN_REDUP}; }}
.admin-remah {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: 0 0 {T.SP_3}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-kartu.admin-lipat {{ padding: 0 {T.SP_5}; }}
.admin-lipat > summary {{ min-height: {T.TARGET_SENTUH}; display: flex; align-items: center; font-weight: 700; cursor: pointer; }}
.admin-lipat-isi {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_4}; padding-bottom: {T.SP_5}; max-width: {T.LEBAR_KONTEN}; }}
.admin-lipat-isi p {{ margin: 0; }}
.admin-lipat-isi form {{ width: 100%; }}
.admin-tombol.admin-bahaya-garis {{ background: {T.ADMIN_PERMUKAAN}; border: 2px solid {T.ADMIN_BAHAYA_TOMBOL}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-tombol.admin-bahaya-garis:hover {{ background: {T.ADMIN_BAHAYA_LATAR}; border-color: {T.ADMIN_BAHAYA_TOMBOL}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-layanan {{ display: flex; flex-direction: column; gap: {T.SP_4}; }}
.admin-layanan dl {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(200px,1fr)); gap: {T.SP_4}; margin: 0; }}
.admin-layanan-kartu {{ min-width: 0; display: flex; flex-direction: column; gap: {T.SP_2}; padding: {T.SP_4} {T.SP_5}; background: {T.ADMIN_PERMUKAAN}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-layanan dt {{ color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-layanan dd {{ margin: 0; display: inline-flex; align-items: center; gap: {T.SP_2}; font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 700; }}
.admin-layanan dd .admin-titik {{ width: 10px; height: 10px; }}
.admin-layanan-baik .admin-titik {{ background: {T.ADMIN_BAIK_TITIK}; }}
.admin-layanan-perhatian {{ background: {T.ADMIN_BANNER_LATAR}; border-color: {T.ADMIN_BANNER_BORDER}; }}
.admin-layanan-perhatian dt {{ color: {T.ADMIN_PERHATIAN_TEKS}; }}
.admin-layanan-perhatian dd {{ color: {T.ADMIN_BANNER_TEKS}; }}
.admin-layanan-perhatian .admin-titik {{ background: {T.ADMIN_AKSEN_PERHATIAN}; }}
.admin-layanan-cta {{ display: inline-flex; min-height: {T.TARGET_SENTUH}; align-items: center; font-weight: 600; align-self: flex-start; }}
.admin-pendukung {{ display: flex; flex-wrap: wrap; gap: {T.SP_5}; align-items: flex-start; }}
.admin-pendukung > .admin-kartu {{ margin-bottom: 0; }}
.admin-dua-kolom {{ display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: {T.SP_5}; align-items: start; }}
.admin-angka-kartu {{ flex: 1 1 370px; display: flex; flex-direction: column; gap: {T.SP_4}; }}
.admin-angka-kartu h2 {{ margin: 0; }}
.admin-angka-kartu p {{ margin: 0; line-height: 1.5; }}
.admin-angka-daftar {{ margin: 0; display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: {T.SP_4} {T.SP_4}; }}
.admin-angka-daftar dt {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-angka-daftar dd {{ margin: 2px 0 0; font-size: {T.UKURAN_ANGKA_DEWASA}; font-weight: 700; font-variant-numeric: tabular-nums; }}
.admin-kartu.admin-aktivitas {{ flex: 2 1 402px; padding: 0; overflow: hidden; }}
.admin-aktivitas .admin-seksi-kepala {{ padding: {T.SP_5} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-aktivitas li {{ padding: {T.SP_4} {T.SP_5}; }}
.admin-aktivitas li + li {{ border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-aktivitas-baris {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; }}
.admin-aktivitas-baris:hover {{ background: {T.ADMIN_HOVER}; }}
.admin-aktivitas a {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; min-width: {T.TARGET_SENTUH}; text-decoration: none; }}
.admin-aktivitas-judul-baris {{ display: flex; flex-wrap: wrap; align-items: center; column-gap: {T.SP_2}; }}
.admin-aktivitas a:hover {{ text-decoration: underline; }}
.admin-aktivitas-isi {{ flex: 1 1 220px; min-width: 0; display: flex; flex-direction: column; gap: 2px; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.admin-aktivitas-isi .admin-meta {{ font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-aktivitas-waktu {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-pil {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; background: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_NETRAL_TEKS}; border-radius: {T.RADIUS_PIL}; padding: 3px {T.SP_3}; }}
.admin-pil-batal {{ background: {T.ADMIN_BAHAYA_LATAR}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-aktivitas ul, .admin-login-detail ul {{ list-style: none; padding: 0; margin: 0; }}
.admin-aktivitas-judul {{ font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 600; }}
.admin-aktivitas-ikon {{ display: none; }}
.admin-cepat nav {{ display: grid; grid-template-columns: 1fr 1fr; gap: {T.SP_3}; }}
.admin-cepat a {{ display: grid; gap: {T.SP_2}; padding: {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_SEDANG}; }}
.admin-login-detail span {{ display: block; color: {T.ADMIN_REDUP}; }}
.admin-grid-kpi {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,250px),1fr)); gap: {T.SP_5}; margin-top: {T.SP_5}; }}
.admin-kpi-carte header {{ display: flex; justify-content: space-between; gap: {T.SP_2}; align-items: start; }}
.admin-kpi-carte header h2 {{ margin-bottom: {T.SP_2}; }}
.admin-info {{ display: inline-block; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: normal; }}
.admin-info summary {{ min-width: {T.TARGET_SENTUH}; display: grid; place-items: center; }}
.admin-info p {{ max-width: 22rem; }}
.admin-angka {{ font-size: {T.UKURAN_ANGKA_DEWASA}; font-variant-numeric: tabular-nums; }}
.admin-kpi-biaya {{ grid-column: 1 / -1; }}
.admin-bilah {{ height: 12px; margin: {T.SP_4} 0; border-radius: {T.RADIUS_PIL}; background: {T.ADMIN_NETRAL_LATAR}; position: relative; }}
.admin-bilah span {{ display: block; height: 100%; border-radius: inherit; background: {T.ADMIN_AKSEN}; }}
.admin-bilah i {{ position: absolute; top: -3px; height: 18px; width: 2px; background: {T.ADMIN_TEKS}; }}
.admin-stepper {{ display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: {T.SP_3}; padding: 0; list-style: none; }}
.admin-stepper li {{ padding: {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.admin-stepper [aria-current="step"] {{ border: 2px solid {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; font-weight: 600; }}
.admin-id {{ overflow-wrap: anywhere; user-select: all; }}
.admin-bukti-gambar {{ display: block; max-width: 100%; height: auto; }}
.admin-tabel .admin-bukti-gambar {{ max-height: 8rem; width: auto; }}
.admin-bukti-utama-gambar {{ display: block; width: 100%; max-width: 36rem; max-height: 75vh; height: auto; object-fit: contain; margin: {T.SP_3} 0; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERMUKAAN}; }}
/* Tata letak verifikasi bukti (F3): satu kolom di HP, dua kolom dengan keputusan sticky di desktop (tanpa JS). */
.admin-verif {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: {T.SP_5}; align-items: start; }}
.admin-verif > .admin-kartu {{ margin-bottom: 0; }}
.admin-kepala-bukti {{ margin: 0 0 {T.SP_4}; }}
.admin-kepala-bukti h2 {{ margin: 0 0 {T.SP_1}; }}
.admin-kepala-bukti .admin-meta {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: 0; }}
.admin-tab-bukti {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0 0 {T.SP_3}; }}
.admin-tab-bukti .admin-tab {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_PIL}; color: {T.ADMIN_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; text-decoration: none; }}
.admin-tab-bukti .admin-tab[aria-current="true"] {{ border-color: {T.ADMIN_AKSEN_BORDER}; background: {T.ADMIN_AKSEN_LATAR}; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 700; }}
.admin-catatan-tolak {{ margin: 0 0 {T.SP_3}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BAHAYA_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_BAHAYA_LATAR}; color: {T.ADMIN_BAHAYA_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-nominal-besar {{ margin: 0 0 {T.SP_3}; font-size: {T.UKURAN_ANGKA_DEWASA}; font-weight: 800; font-variant-numeric: tabular-nums; }}
.admin-hasil-bukti {{ margin: 0 0 {T.SP_3}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-hasil-baik {{ background: {T.ADMIN_BAIK_LATAR}; border-color: {T.ADMIN_AKSEN_BORDER}; color: {T.ADMIN_BAIK_TEKS}; }}
.admin-hasil-bahaya {{ background: {T.ADMIN_BAHAYA_LATAR}; border-color: {T.ADMIN_BAHAYA_BORDER}; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-cek-nominal {{ display: flex; align-items: flex-start; gap: {T.SP_2}; margin: 0 0 {T.SP_3}; padding: {T.SP_3} {T.SP_4}; border: 1px solid {T.ADMIN_PERHATIAN_TEKS}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; font-weight: 600; }}
.admin-cek-nominal input {{ flex: none; width: 20px; height: 20px; min-height: 0; margin: 2px 0 0; }}
.admin-keputusan-bukti .admin-tombol, .admin-keputusan-bukti .admin-form-tolak {{ margin-bottom: {T.SP_3}; }}
.admin-bukti-kosong h2, .admin-keputusan-bukti h2 {{ margin: 0 0 {T.SP_2}; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.riset-grid-form {{ display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: {T.SP_4}; }}
.admin-dua-kolom .riset-grid-form {{ grid-template-columns: 1fr; }}
.riset-aksi-atas form {{ margin: 0; }}
.admin-kepala-aksi {{ display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: {T.SP_4}; }}
.admin-kepala-aksi > div:first-child {{ flex: 1 1 22rem; min-width: 0; }}
.admin-aksi-header {{ flex: 0 1 auto; max-width: 100%; }}
.admin-aksi-header .riset-aksi-atas {{ margin: 0; justify-content: flex-end; }}
.riset-stat .admin-stat > div {{ flex-direction: column; align-items: flex-start; gap: 2px; }}
.riset-mulai form {{ display: flex; flex-direction: column; gap: {T.SP_4}; }}
.riset-mulai > summary {{ display: flex; align-items: center; min-height: {T.TARGET_SENTUH}; cursor: pointer; color: {T.ADMIN_AKSEN}; font-weight: 600; }}
.riset-mulai[open] > summary {{ margin-bottom: {T.SP_3}; }}
.riset-mulai > h2 {{ margin-top: 0; }}
.riset-mulai label {{ margin: 0; font-weight: 600; }}
.riset-mulai .admin-catatan {{ margin: 0 0 {T.SP_4}; padding: {T.SP_4} {T.SP_4}; font-size: {T.UKURAN_TEKS_LABEL}; line-height: 1.5; }}
.admin-kartu fieldset.riset-persetujuan {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin: 0; padding: 0; border: 0; }}
.riset-persetujuan legend {{ padding: 0 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-kartu .riset-persetujuan label:has(input[type=checkbox]) {{ display: flex; align-items: flex-start; gap: {T.SP_2}; min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} 0; background: none; font-weight: 400; }}
.admin-kartu .riset-persetujuan input[type=checkbox] {{ flex: none; margin: 1px 0 0; }}
.riset-kepala-filter {{ align-items: flex-end; }}
.riset-filter {{ display: flex; flex-wrap: nowrap; align-items: flex-end; gap: {T.SP_3}; }}
.admin-form-cari.riset-filter > label {{ flex: 0 1 180px; margin: 0; font-weight: 600; }}
.riset-filter .admin-tombol {{ flex: none; }}
.riset-kosong {{ display: flex; flex-direction: column; align-items: center; gap: {T.SP_2}; margin: 0; padding: {T.SP_7} {T.SP_5}; text-align: center; }}
.riset-kosong span {{ max-width: 380px; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_BADAN_LAYAR}; line-height: 1.6; }}
.riset-prompt {{ max-width: 50rem; font-size: {T.UKURAN_BAGIAN_DEWASA}; font-weight: 600; }}
.riset-kode-baris {{ display: grid; grid-template-columns: 8rem 9rem minmax(0,1fr); gap: {T.SP_2}; align-items: center; }}
.riset-tombol, .riset-aksi-form {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: end; margin-top: {T.SP_4}; }}
.riset-aksi-form form {{ flex: 1 1 15rem; }}
.riset-daftar-pertanyaan, .riset-daftar-sesi {{ list-style: none; margin: 0; padding: 0; }}
.riset-daftar-pertanyaan li, .riset-sesi {{ padding: {T.SP_4}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.riset-daftar-pertanyaan li, .riset-daftar-pertanyaan li > div, .riset-sesi-kepala {{ display: flex; justify-content: space-between; align-items: start; gap: {T.SP_3}; }}
.riset-daftar-pertanyaan > li {{ flex-wrap: wrap; }}
.riset-daftar-pertanyaan > li > div {{ flex: 1 1 12rem; min-width: 0; }}
.riset-daftar-pertanyaan > li > a {{ flex: none; }}
.riset-daftar-pertanyaan p {{ margin: {T.SP_2} 0; }}
.riset-daftar-pertanyaan > li > div > div {{ flex: 1; min-width: 0; }}
.riset-daftar-sesi + .admin-pager {{ padding: 0 {T.SP_5} {T.SP_5}; }}
.riset-sesi {{ display: block; text-decoration: none; }}
.riset-sesi-meta {{ display: block; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.riset-nomor {{ min-width: 28px; font-weight: 600; }}
.riset-matriks {{ min-width: 80rem; }}
.riset-matriks q {{ display: block; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.riset-grid-ringkas {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,16rem),1fr)); gap: {T.SP_4}; }}
.sensor-tabel {{ min-width: 50rem; }}
/* Pola bersama P0: zona bahaya, keadaan kosong, chip status, dan tabel kartu di HP. */
.admin-zona-bahaya {{ border: 1px solid {T.ADMIN_BAHAYA_BORDER}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-zona-bahaya h2 {{ margin-top: 0; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-kosong-langkah {{ border-style: dashed; }}
.admin-kosong-langkah h2 {{ margin: 0; }}
.admin-chip {{ display: inline-flex; align-items: center; padding: 2px {T.SP_3}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-chip-netral {{ color: {T.ADMIN_NETRAL_TEKS}; background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-chip-baik {{ color: {T.ADMIN_BAIK_TEKS}; background: {T.ADMIN_BAIK_LATAR}; }}
.admin-chip-perhatian {{ color: {T.ADMIN_PERHATIAN_TEKS}; background: {T.ADMIN_PERHATIAN_LATAR}; }}
.admin-chip-bahaya {{ color: {T.ADMIN_BAHAYA_TEKS}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-tabel.admin-tabel-kartu {{ min-width: 0; }}
.admin-tabel .admin-tabel-area th {{ padding: {T.SP_3} {T.SP_4}; background: {T.ADMIN_NAV_HOVER}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; text-align: left; }}
.admin-tabel .admin-tabel-area th .admin-meta {{ margin-left: {T.SP_2}; font-weight: 500; }}
.admin-tabel td.aksi form {{ margin: 0; }}
.admin-jenis-riwayat {{ align-items: center; }}
/* Kotak kursi kelompok Mini: terisi/kapasitas terlihat tanpa JavaScript, angka tetap terbaca. */
.admin-kursi-baris {{ display: inline-flex; gap: 3px; margin-right: {T.SP_2}; vertical-align: middle; }}
.admin-kursi {{ width: 12px; height: 12px; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_KECIL}; background: {T.ADMIN_PERMUKAAN}; }}
.admin-kursi-isi {{ border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN}; }}
.admin-kursi-angka {{ font-variant-numeric: tabular-nums; }}
/* Sakelar geser: dekoratif untuk status, dan kontrol centang di form area (tanpa JavaScript). */
.admin-saklar {{ display: inline-flex; align-items: center; width: 28px; height: 16px; margin-left: {T.SP_2}; padding: 1px; border-radius: {T.RADIUS_PIL}; border: 1px solid {T.ADMIN_BORDER_KUAT}; background: {T.ADMIN_NETRAL_LATAR}; vertical-align: middle; }}
.admin-saklar-tuas {{ width: 12px; height: 12px; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_NETRAL_TITIK}; }}
.admin-saklar.admin-saklar-hidup {{ justify-content: flex-end; border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN}; }}
.admin-saklar.admin-saklar-hidup .admin-saklar-tuas {{ background: {T.ADMIN_PERMUKAAN}; }}
/* Centang form area: kotak asli disembunyikan secara visual, bukan dari pembaca layar/fokus. */
.admin-saklar-label {{ position: relative; display: inline-flex; align-items: center; cursor: pointer; }}
.admin-saklar-label input {{ position: absolute; width: 1px; height: 1px; margin: 0; opacity: 0; }}
.admin-saklar-label input:focus-visible ~ .admin-saklar {{ outline: 2px solid {T.ADMIN_AKSEN}; outline-offset: 2px; }}
.admin-saklar-label input:checked ~ .admin-saklar {{ justify-content: flex-end; border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN}; }}
.admin-saklar-label input:checked ~ .admin-saklar .admin-saklar-tuas {{ background: {T.ADMIN_PERMUKAAN}; }}
.admin-area-simpan {{ display: grid; gap: {T.SP_2}; margin-top: {T.SP_3}; padding-top: {T.SP_3}; border-top: 1px solid {T.ADMIN_BORDER}; }}
.admin-area-simpan label {{ display: grid; gap: {T.SP_1}; justify-items: start; }}
.admin-area-simpan .admin-tombol {{ justify-self: start; }}
.admin-daftar-area {{ display: grid; gap: {T.SP_4}; }}
.admin-sakelar-ket {{ margin: 0; }}
.admin-sakelar-ket > summary {{ display: inline; min-height: 0; padding: 0; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 500; cursor: pointer; color: {T.ADMIN_REDUP}; }}
/* Sakelar per area (mockup Admin baru): kartu per area, satu baris per sakelar, teks Hidup/Mati dan saklar di kanan. */
.admin-kartu.admin-sakelar-area, .admin-kartu.admin-kesiapan {{ padding: 0; overflow: hidden; }}
.admin-sakelar-kepala, .admin-kesiapan-kepala {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_4} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-sakelar-kepala h2, .admin-kesiapan-kepala h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-sakelar-daftar, .admin-kesiapan-daftar {{ list-style: none; margin: 0; padding: 0; }}
.admin-sakelar-baris, .admin-kesiapan-baris {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3} {T.SP_5}; padding: {T.SP_4} {T.SP_5}; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-sakelar-daftar > li:first-child, .admin-kesiapan-daftar > li:first-child {{ border-top: 0; }}
.admin-sakelar-isi, .admin-kesiapan-isi {{ flex: 1 1 16rem; min-width: 0; }}
.admin-sakelar-isi > strong, .admin-kesiapan-isi > strong {{ display: block; }}
.admin-sakelar-aksi {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: {T.SP_3}; margin-left: auto; }}
.admin-sakelar-status, .admin-sakelar-teks {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: {T.ADMIN_REDUP}; }}
.admin-sakelar-teks-hidup {{ display: none; }}
.admin-saklar-label input:checked ~ .admin-sakelar-teks-mati {{ display: none; }}
.admin-saklar-label input:checked ~ .admin-sakelar-teks-hidup {{ display: inline; }}
.admin-sakelar-aksi .admin-saklar {{ width: 48px; height: 28px; margin-left: 0; padding: 3px; }}
.admin-sakelar-aksi .admin-saklar-tuas {{ width: 20px; height: 20px; }}
.admin-kartu .admin-sakelar-aksi > .admin-saklar-label {{ display: inline-flex; align-items: center; gap: {T.SP_2}; min-height: 0; margin: 0; padding: 0; background: none; border-radius: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-sakelar-simpan {{ display: grid; gap: {T.SP_2}; padding: {T.SP_4} {T.SP_5}; border-top: 1px solid {T.ADMIN_BORDER}; }}
.admin-sakelar-simpan label {{ display: grid; gap: {T.SP_1}; justify-items: start; }}
.admin-sakelar-simpan-aksi {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_3}; }}
.admin-kesiapan .admin-kaki-garis {{ margin: 0; padding: {T.SP_4} {T.SP_5}; border-top: 1px solid {T.ADMIN_BORDER}; }}
.admin-kesiapan-aksi {{ flex: none; }}
.admin-kesiapan-syarat {{ margin-left: auto; }}
.admin-kesiapan-syarat > summary {{ list-style: none; cursor: pointer; }}
.admin-kesiapan-syarat > summary::-webkit-details-marker {{ display: none; }}
.admin-kesiapan-syarat[open] {{ flex: 1 1 100%; margin-left: 0; }}
.admin-pri {{ flex: none; width: 7rem; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; color: {T.ADMIN_REDUP}; }}
.admin-pri.perhatian {{ color: {T.ADMIN_PERHATIAN_TEKS}; }}
.admin-catatan-baris {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: {T.SP_2}; margin: 0 0 {T.SP_3}; }}
.admin-catatan-baris:last-child {{ margin-bottom: 0; }}
.admin-catatan-baris p {{ flex: 1 1 16rem; min-width: 0; margin: 0; }}
@media (max-width: 40rem) {{
  .admin-tabel.admin-tabel-kartu tbody tr.admin-tabel-area {{ margin-bottom: {T.SP_2}; padding: {T.SP_2} 0; border: 0; background: none; }}
  .admin-tabel.admin-tabel-kartu tbody tr.admin-tabel-area th {{ display: block; padding: 0; }}
  .admin-tabel.admin-tabel-kartu thead {{ display: none; }}
  .admin-tabel.admin-tabel-kartu, .admin-tabel.admin-tabel-kartu tbody, .admin-tabel.admin-tabel-kartu tr, .admin-tabel.admin-tabel-kartu td {{ display: block; width: 100%; }}
  .admin-tabel.admin-tabel-kartu tbody tr {{ margin-bottom: {T.SP_3}; padding: {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KARTU}; background: {T.ADMIN_PERMUKAAN}; }}
  .admin-tabel.admin-tabel-kartu tbody tr:hover {{ background: {T.ADMIN_PERMUKAAN}; }}
  .admin-tabel.admin-tabel-kartu td {{ padding: {T.SP_2} 0; border: 0; }}
  .admin-tabel.admin-tabel-kartu td::before {{ content: attr(data-l); display: block; margin-bottom: {T.SP_1}; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
  .admin-tabel.admin-tabel-kartu td[data-l=""]::before {{ content: none; }}
  .admin-tabel.admin-tabel-kartu td[data-angka] {{ text-align: left; }}
}}
@media (min-width: 56.25rem) {{
  .admin-verif {{ grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); }}
  .admin-keputusan-bukti {{ position: sticky; top: {T.SP_5}; }}
}}
@media (max-width: 70rem) {{
  .admin-utama {{ padding-left: {T.SP_5}; padding-right: {T.SP_5}; }}
  .admin-grid-stat, .admin-grid-stat.admin-belajar-stat {{ grid-template-columns: repeat(2,minmax(0,1fr)); }}
  .admin-dua-kolom, .admin-dua-kolom.admin-kolom-2-1 {{ grid-template-columns: 1fr; }}
}}
@media (max-width: 51.25rem) {{
  .admin-geser {{ display: block; }}
  .admin-layout {{ display: block; }}
  .admin-sidebar {{ display: none; }}
  .admin-brand-mobile {{ display: flex; grid-column: 1; grid-row: 1; gap: {T.SP_2}; min-height: {T.TARGET_SENTUH}; padding: 0; }}
  .admin-topbar {{ display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); align-items: start; }}
  .admin-nav-mobile {{ display: block; grid-column: 1 / -1; grid-row: 2; position: relative; min-width: 0; max-width: 100%; }}
  .menu-pengguna {{ grid-column: 2; grid-row: 1; max-width: 100%; margin-left: auto; }}
  .menu-pengguna > summary {{ max-width: 100%; }}
  .admin-nav-mobile > summary {{ flex-wrap: wrap; }}
  .admin-nav-mobile .admin-nav-daftar {{ grid-template-columns: 1fr 1fr; }}
  .admin-nav-utama, .admin-nav-lainnya {{ grid-column: 1 / -1; }}
}}
@media (max-width: 32rem) {{
  .admin-utama {{ padding: {T.SP_4}; }}
  .admin-kartu {{ padding: {T.SP_5}; }}
  .admin-kepala {{ margin: {T.SP_5} 0; }}
  .admin-nav-mobile > summary {{ display: flex; flex-wrap: wrap; }}
  .admin-nav-mobile .admin-nav-daftar, .admin-rincian, .riset-grid-form {{ grid-template-columns: 1fr; }}
  .admin-kartu.admin-kartu-tabel {{ padding: 0; }}
  .riset-filter {{ flex-wrap: wrap; }}
  .admin-kartu-kepala, .admin-kartu-catatan {{ padding-left: {T.SP_5}; padding-right: {T.SP_5}; }}
  .admin-kartu-kaki {{ padding: 0 {T.SP_5} {T.SP_5}; }}
  .admin-kepala-aksi .admin-form-cari, .admin-kepala-aksi > .admin-grup-cari {{ flex-basis: 100%; }}
  .admin-kepala-aksi > .admin-grup-cari {{ flex-wrap: wrap; }}
  .admin-rincian dd {{ margin-bottom: {T.SP_3}; }}
  .admin-antrean-item, .admin-prioritas-kepala, .admin-aktivitas .admin-seksi-kepala, .admin-aktivitas li {{ padding-left: {T.SP_5}; padding-right: {T.SP_5}; }}
  .admin-grid-stat {{ gap: {T.SP_3}; }}
  .admin-hari-angka {{ grid-template-columns: 1fr; gap: {T.SP_3}; }}
  .admin-stat {{ padding: {T.SP_4}; }}
  .admin-stepper {{ grid-template-columns: 1fr 1fr; }}
  .riset-kode-baris {{ grid-template-columns: 1fr 1fr; }}
  .riset-kode-baris span {{ grid-column: 1 / -1; }}
  .riset-aksi-atas {{ display: grid; }}
  .riset-aksi-atas .admin-tautan {{ width: 100%; }}
}}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ scroll-behavior: auto; animation: none; transition: none; }} }}
@media (forced-colors: active) {{ select:not([multiple]):not([size]) {{ background-image: none !important; }} }}
@media print {{
  body.admin-readonly[data-tema] {{
    color-scheme: light;
    --admin-latar: {T.ADMIN_LATAR_CERAH};
    --admin-permukaan: {T.ADMIN_PERMUKAAN_CERAH};
    --admin-border: {T.ADMIN_BORDER_CERAH};
    --admin-border-kuat: {T.ADMIN_BORDER_KUAT_CERAH};
    --admin-border-pil: {T.ADMIN_BORDER_PIL_CERAH};
    --admin-pemisah: {T.ADMIN_PEMISAH_CERAH};
    --admin-teks: {T.ADMIN_TEKS_CERAH};
    --admin-redup: {T.ADMIN_REDUP_CERAH};
    --admin-chevron-select: {T.TEKS_VARIAN};
    --admin-aksen: {T.ADMIN_AKSEN_CERAH};
    --admin-aksen-teks: {T.ADMIN_AKSEN_TEKS_CERAH};
    --admin-aksen-latar: {T.ADMIN_AKSEN_LATAR_CERAH};
    --admin-aksen-border: {T.ADMIN_AKSEN_BORDER_CERAH};
    --admin-baik-latar: {T.ADMIN_BAIK_LATAR_CERAH};
    --admin-baik-teks: {T.ADMIN_BAIK_TEKS_CERAH};
    --admin-perhatian-latar: {T.ADMIN_PERHATIAN_LATAR_CERAH};
    --admin-perhatian-teks: {T.ADMIN_PERHATIAN_TEKS_CERAH};
    --admin-banner-latar: {T.ADMIN_BANNER_LATAR_CERAH};
    --admin-banner-border: {T.ADMIN_BANNER_BORDER_CERAH};
    --admin-banner-teks: {T.ADMIN_BANNER_TEKS_CERAH};
    --admin-bahaya-latar: {T.ADMIN_BAHAYA_LATAR_CERAH};
    --admin-bahaya-border: {T.ADMIN_BAHAYA_BORDER_CERAH};
    --admin-bahaya-teks: {T.ADMIN_BAHAYA_TEKS_CERAH};
    --admin-bahaya-tombol: {T.ADMIN_BAHAYA_TOMBOL_CERAH};
    --admin-netral-latar: {T.ADMIN_NETRAL_LATAR_CERAH};
    --admin-netral-teks: {T.ADMIN_NETRAL_TEKS_CERAH};
    --admin-hover: {T.ADMIN_HOVER_CERAH};
    --admin-nav-hover: {T.ADMIN_NAV_HOVER_CERAH};
    --admin-urgen-titik: {T.ADMIN_URGEN_TITIK_CERAH};
    --admin-urgen-teks: {T.ADMIN_URGEN_TEKS_CERAH};
    --admin-aksen-perhatian: {T.ADMIN_AKSEN_PERHATIAN_CERAH};
    --admin-baik-titik: {T.ADMIN_BAIK_TITIK_CERAH};
    --admin-netral-titik: {T.ADMIN_NETRAL_TITIK_CERAH};
  }}
  .admin-sidebar, .admin-topbar, .admin-form-cari, .admin-pager, .admin-tab-baris, .kur-layar {{ display: none; }}
  .admin-layout {{ display: block; }}
}}
/* Penempatan murid (pen-): banner, kartu cari, antrean Perlu admin, log, dan aturan kode. */
.pen-banner {{ display: flex; gap: {T.SP_3}; padding: {T.SP_4}; margin: 0 0 {T.SP_4}; border: 1px solid var(--admin-banner-border); border-radius: {T.RADIUS_KARTU}; background: var(--admin-banner-latar); color: var(--admin-banner-teks); }}
.pen-banner p {{ margin: 0; }}
.pen-banner {{ align-items: flex-start; border-color: {T.TEKS_JUDUL}; background: {T.TEKS_JUDUL}; color: {T.TEKS_DI_NAVY}; }}
.pen-banner b {{ color: {T.TEKS_PUTIH}; }}
.pen-banner-ikon {{ flex: none; margin-top: 2px; color: {T.AKSEN_MURID_AMBER}; }}
.pen-dua {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
.pen-kartu {{ min-width: 0; }}
.pen-contoh, .pen-pilihan-baris, .pen-dipakai, .pen-tab, .pen-aksi, .pen-kode-contoh {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.pen-chip {{ display: inline-flex; align-items: center; padding: 2px {T.SP_3}; border: 1px solid var(--admin-border-kuat); border-radius: {T.RADIUS_PIL}; background: var(--admin-permukaan); color: var(--admin-teks); text-decoration: none; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pen-pilihan-penuh {{ color: var(--admin-redup); text-decoration: line-through; }}
.pen-kode {{ display: inline-block; padding: 2px {T.SP_2}; border-radius: {T.RADIUS_KECIL}; background: var(--admin-aksen-latar); color: var(--admin-aksen-teks); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 700; letter-spacing: .04em; white-space: nowrap; }}
.pen-kode-kosong {{ background: var(--admin-netral-latar); color: var(--admin-netral-teks); }}
.pen-murid-daftar {{ display: grid; gap: {T.SP_3}; margin-top: {T.SP_3}; }}
.pen-murid, .pen-kasus {{ display: grid; gap: {T.SP_3}; padding: {T.SP_4}; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU}; background: var(--admin-permukaan); }}
.pen-kasus + .pen-kasus {{ margin-top: {T.SP_3}; }}
.pen-murid-kepala, .pen-kasus-kepala {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.pen-murid-kepala h3, .pen-kasus-kepala h3 {{ margin: 0; }}
.pen-murid-kepala p, .pen-kasus-kepala .admin-meta {{ margin: 0; }}
.pen-petak-baris {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_2}; }}
.pen-petak {{ display: grid; gap: 2px; min-width: 0; padding: {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; background: var(--admin-netral-latar); }}
.pen-petak-judul {{ color: var(--admin-redup); font-size: {T.UKURAN_TEKS_META}; text-transform: uppercase; letter-spacing: .04em; }}
.pen-riwayat {{ margin: 0; padding-left: {T.SP_4}; color: var(--admin-redup); font-size: {T.UKURAN_TEKS_LABEL}; }}
.pen-jenis, .pen-oleh {{ display: inline-block; padding: 2px {T.SP_2}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_META}; font-weight: 700; }}
.pen-jenis-penuh {{ background: var(--admin-perhatian-latar); color: var(--admin-perhatian-teks); }}
.pen-jenis-belum, .pen-oleh-admin {{ background: var(--admin-netral-latar); color: var(--admin-netral-teks); }}
.pen-jenis-usul {{ background: var(--admin-aksen-latar); color: var(--admin-aksen-teks); }}
.pen-oleh-otomatis {{ background: var(--admin-baik-latar); color: var(--admin-baik-teks); }}
.pen-langkah {{ display: grid; gap: {T.SP_3}; margin: 0; padding: 0; list-style: none; }}
.pen-langkah li {{ display: grid; grid-template-columns: auto minmax(0, 1fr); gap: {T.SP_3}; }}
.pen-langkah-no {{ display: grid; place-items: center; width: 28px; height: 28px; border-radius: {T.RADIUS_BULAT}; background: var(--admin-aksen-latar); color: var(--admin-aksen-teks); font-weight: 700; }}
.pen-langkah p {{ margin: 0 0 {T.SP_2}; }}
.pen-poin {{ padding-left: {T.SP_5}; }}
@media (max-width: 51.25rem) {{ .pen-dua {{ grid-template-columns: minmax(0, 1fr); }} }}
@media (max-width: 32rem) {{ .pen-petak-baris {{ grid-template-columns: minmax(0, 1fr); }} .admin-grid-stat.admin-belajar-stat {{ grid-template-columns: minmax(0, 1fr); }} }}
/* Kurikulum ikut mockup */
.kur-tab-baris {{ display: flex; flex-wrap: wrap; gap: 0 {T.SP_2}; margin: {T.SP_4} 0; border-bottom: {T.TEBAL_GARIS} solid {T.ADMIN_BORDER}; }}
.kur-tab {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border-bottom: 3px solid transparent; color: {T.ADMIN_REDUP}; font-weight: 600; text-decoration: none; }}
.kur-tab:hover {{ color: {T.ADMIN_AKSEN}; text-decoration: none; }}
.kur-tab[aria-selected="true"] {{ border-bottom-color: {T.ADMIN_AKSEN}; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 700; }}
.kur-pil {{ display: inline-flex; align-items: center; padding: 3px {T.SP_3}; border-radius: {T.RADIUS_PIL}; background: {T.ADMIN_NETRAL_LATAR}; color: {T.ADMIN_NETRAL_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; white-space: nowrap; }}
.kur-pil strong {{ font-weight: 600; }}
.kur-pil-ada {{ background: {T.ADMIN_BAIK_LATAR}; color: {T.ADMIN_BAIK_TEKS}; }}
.kur-pil-sebagian {{ background: {T.ADMIN_PERHATIAN_LATAR}; color: {T.ADMIN_PERHATIAN_TEKS}; }}
.kur-tabel th:nth-child(2) {{ text-align: right; }}
.kur-rincian {{ margin-top: {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.kur-rincian-isi p {{ margin: 0 0 {T.SP_1}; }}
.kur-rincian > summary, .kur-keterangan > summary {{ display: flex; align-items: center; min-height: {T.TARGET_SENTUH}; cursor: pointer; color: {T.ADMIN_AKSEN_TEKS}; font-weight: 600; }}
.kur-aksi {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.kur-aksi > .admin-meta {{ flex: 1 1 100%; margin: 0; }}
.kur-cp > summary {{ list-style: none; }}
.kur-cp > summary::-webkit-details-marker {{ display: none; }}
.kur-cp[open] {{ order: 1; flex: 1 1 100%; }}
.kur-cp .kurikulum-daftar {{ margin-top: {T.SP_3}; }}
.kur-keterangan {{ margin: {T.SP_4} 0 {T.SP_5}; font-size: {T.UKURAN_TEKS_LABEL}; }}
/* Penempatan ikut mockup */
.pen-stat-kisi {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_4}; margin: 0 0 {T.SP_4}; }}
.pen-stat {{ display: grid; gap: {T.SP_1}; align-content: start; padding: {T.SP_5}; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU_BESAR}; background: var(--admin-permukaan); }}
.pen-stat h2 {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: var(--admin-teks); }}
.pen-stat strong {{ font-size: {T.UKURAN_ANGKA_DEWASA}; line-height: 1.2; color: var(--admin-teks); }}
.pen-stat span {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: var(--admin-redup); }}
.pen-kartu-kepala {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: center; justify-content: space-between; }}
.pen-kartu-kepala h2 {{ margin: 0; }}
.pen-kartu > .pen-kasus {{ display: flex; flex-wrap: wrap; gap: {T.SP_3} {T.SP_4}; align-items: flex-start; margin: 0; padding: {T.SP_4} 0; border: 0; border-top: 1px solid var(--admin-pemisah); border-radius: 0; background: transparent; }}
.pen-kasus-info {{ display: grid; gap: {T.SP_1}; flex: 1 1 16rem; min-width: 0; }}
.pen-manual {{ flex: none; margin-left: auto; }}
.pen-manual[open] {{ flex: 1 1 100%; }}
.pen-manual > summary {{ display: flex; width: max-content; margin-left: auto; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border: 1px solid var(--admin-aksen-border); border-radius: {T.RADIUS_SEDANG}; background: var(--admin-permukaan); color: var(--admin-aksen-teks); font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; cursor: pointer; list-style: none; }}
.pen-manual > summary::-webkit-details-marker {{ display: none; }}
.pen-manual-isi {{ margin-top: {T.SP_3}; padding: {T.SP_4}; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU}; }}
.pen-kasus .admin-form-pendek {{ width: 100%; max-width: none; }}
.pen-kasus .pil-grup {{ width: 100%; }}
.pen-kasus .pil-daftar {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr)); gap: {T.SP_2}; }}
.pen-aksi-lain {{ flex: 1 1 100%; }}
.pen-aksi-lain > form {{ flex: 1 1 100%; }}
.pen-kaki {{ display: grid; gap: {T.SP_2}; margin-top: {T.SP_4}; padding-top: {T.SP_4}; border-top: 1px solid var(--admin-pemisah); }}
.pen-kaki p, .pen-kosong p {{ margin: 0; }}
.pen-kaki .admin-tombol {{ justify-self: start; }}
.pen-kosong {{ display: grid; gap: {T.SP_1}; padding: {T.SP_4} 0; }}
.pen-lipat > summary {{ cursor: pointer; color: var(--admin-teks); font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; list-style: none; }}
.pen-lipat > summary::-webkit-details-marker {{ display: none; }}
.pen-lipat-isi {{ margin-top: {T.SP_4}; }}
@media (max-width: 40rem) {{ .pen-stat-kisi {{ grid-template-columns: minmax(0, 1fr); }} }}

/* Anak & Guru ikut mockup */
.anak-cari {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; align-items: flex-end; margin: 0; }}
.anak-cari > label.admin-cari {{ flex: 1 1 280px; min-width: 0; margin: 0; }}
.anak-cari > label.admin-cari > span {{ display: block; margin-bottom: {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.anak-cari > .admin-tombol {{ flex: none; }}
.anak-kaki {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3} {T.SP_4}; padding: {T.SP_4} {T.SP_5}; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.anak-kaki > .admin-meta, .anak-kaki > .admin-pager {{ margin: 0; }}
.anak-kaki .admin-aksi-baca {{ margin: 0; }}
.anak-pilih-aksi {{ margin: 0; }}
.admin-sel-sub.anak-tautan-belum {{ color: var(--admin-aksen-perhatian); font-weight: 700; white-space: nowrap; }}
.admin-kartu-kaki .admin-tautan-teks {{ text-decoration: underline; text-underline-offset: 3px; }}

/* Aturan, Riset, Riwayat ikut mockup */
.riset-daftar > .admin-kartu-kepala > .admin-chip-baris {{ margin: 0; }}
.riset-daftar > .admin-kartu-kaki {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3} {T.SP_4}; padding-top: {T.SP_4}; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.riset-ekspor {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.riset-ekspor form {{ margin: 0; }}
.riset-ekspor form + form {{ margin-top: 0; }}
.riset-form-mulai:not(:target) {{ display: none; }}
.riset-form-mulai:target {{ margin-bottom: {T.SP_4}; }}
.aturan-les .aturan-isian input[type=number]:not([type=hidden]):not([type=checkbox]):not([type=radio]) {{ width: 110px; max-width: 100%; margin-top: 0; }}
.aturan-les .aturan-isian input[type=text]:not([type=hidden]):not([type=checkbox]):not([type=radio]) {{ width: 260px; max-width: 100%; margin-top: 0; }}
.aturan-isian {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.aturan-satuan {{ font-size: {T.UKURAN_TEKS_LABEL}; color: var(--admin-redup); }}
.aturan-kaki {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: {T.SP_3}; margin-top: {T.SP_4}; }}
.aturan-catatan {{ margin: {T.SP_4} 0 0; }}

/* Topik & Templat ikut mockup */
.admin-topik-kelas[open], .admin-templat-edit[open] {{ min-width: min(30rem, 85vw); }}
.admin-topik-blok {{ display: grid; gap: {T.SP_1}; padding: {T.SP_3} 0; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-topik-blok > p {{ margin: 0; }}
.admin-templat-simpan {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; }}
.admin-templat-simpan .admin-meta {{ margin: 0; }}
.admin-topik-tabel td[data-l="Kelas"], .admin-topik-kelas > summary {{ white-space: nowrap; }}

/* Chip status di tabel & angka grup Hari ini ikut mockup */
.admin-tabel td span.admin-chip {{ min-height: 0; padding: 2px {T.SP_3}; border: 0; font-size: {T.UKURAN_TEKS_LABEL}; white-space: nowrap; }}
.admin-prioritas-jumlah {{ font-weight: 400; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; }}

/* Lembaga, Lomba, Profil ikut mockup (4 Des 2026) */
.admin-lembaga-buat[hidden], .admin-profil-baru[hidden] {{ display: none; }}
.admin-catatan-garis {{ margin: {T.SP_4} 0; padding: {T.SP_3} {T.SP_4}; border: 1px dashed {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; }}
.admin-lembaga-riwayat > summary {{ display: flex; align-items: center; min-height: {T.TINGGI_KONTROL}; cursor: pointer; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-lembaga-baris-form {{ display: flex; flex-wrap: wrap; align-items: flex-end; gap: {T.SP_3} {T.SP_4}; }}
.admin-lembaga-baris-form > label {{ flex: 1 1 14rem; }}
.admin-lembaga-baris-form > .admin-meta {{ flex: 1 1 100%; margin: 0; }}
.admin-lembaga-baris-form > .admin-tombol {{ flex: none; }}
.admin-lomba-tabel .admin-chip {{ min-height: 0; border-color: transparent; }}
.admin-profil-baris {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_3} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-profil-baris:last-child {{ border-bottom: 0; }}
.admin-profil-urut {{ flex: none; min-width: 2.5rem; color: {T.ADMIN_REDUP}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.admin-profil-isi {{ flex: 1 1 14rem; min-width: 0; display: flex; flex-direction: column; gap: {T.SP_1}; }}
.admin-profil-baris > .admin-aksi-ubah[open] {{ flex: 1 1 100%; }}
.admin-profil-kendali {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.admin-profil-status {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ADMIN_REDUP}; }}
.admin-togel-lipat {{ max-width: 100%; }}
.admin-togel-lipat[open] {{ flex: 1 1 100%; }}
.admin-togel-lipat > summary {{ list-style: none; }}
.admin-togel-lipat > summary::-webkit-details-marker {{ display: none; }}
.admin-togel {{ position: relative; display: inline-flex; align-items: center; box-sizing: border-box; width: calc({T.TARGET_SENTUH} + {T.SP_3}); min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_1}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_PIL}; background: {T.ADMIN_PERMUKAAN}; cursor: pointer; }}
.admin-togel-bulat {{ display: block; width: {T.SP_5}; height: {T.SP_5}; border-radius: {T.RADIUS_BULAT}; background: {T.ADMIN_REDUP}; }}
.admin-togel[aria-checked="true"] {{ justify-content: flex-end; border-color: {T.ADMIN_AKSEN}; background: {T.ADMIN_AKSEN_LATAR}; }}
.admin-togel[aria-checked="true"] .admin-togel-bulat {{ background: {T.ADMIN_AKSEN}; }}
.admin-togel:focus-visible {{ outline: 2px solid {T.ADMIN_AKSEN}; outline-offset: 2px; }}

/* Ketersediaan, Kurikulum, dan Penempatan ikut mockup (4 Des 2026). Blok ini berdiri sendiri di akhir GAYA_ADMIN. */
/* Jadwal tetap: checkbox jadi sel kotak berbingkai; tercentang = teal penuh, terisi = pola garis. Markup dan skrip tidak berubah. */
.admin-kartu .admin-grid-ketersediaan input[type=checkbox] {{ -webkit-appearance: none; appearance: none; width: 100%; height: 1.5rem; min-height: 1.5rem; margin: 0; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_KECIL}; background: {T.ADMIN_PERMUKAAN}; cursor: pointer; }}
.admin-kartu .admin-grid-ketersediaan input[type=checkbox]:disabled {{ cursor: default; }}
.admin-kartu .admin-grid-ketersediaan input[type=checkbox]:checked {{ background: {T.ADMIN_AKSEN}; border-color: {T.ADMIN_AKSEN}; }}
@media (forced-colors: active) {{ .admin-kartu .admin-grid-ketersediaan input[type=checkbox]:checked {{ background: Highlight; }} }}
.admin-kartu .admin-grid-ketersediaan td.admin-grid-terisi input[type=checkbox] {{ background: transparent; border-color: {T.ADMIN_AKSEN_BORDER}; }}
.admin-kartu .admin-grid-ketersediaan input[type=checkbox]:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.ADMIN_AKSEN}; outline-offset: -3px; }}
/* Kartu antrean keputusan ikut mockup: chip jumlah amber di kanan kepala; tiap baris = label prioritas, judul dan subjudul, aksi di kanan. */
.admin-kartu-kepala > .kap-tanda {{ margin-left: auto; background: color-mix(in srgb, {T.ADMIN_AKSEN_PERHATIAN} 22%, {T.ADMIN_PERMUKAAN}); color: {T.ADMIN_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; }}
.kap-daftar .kap-antre {{ display: grid; grid-template-columns: 8.5rem minmax(0, 1fr) auto; align-items: center; gap: {T.SP_2} {T.SP_4}; min-width: 0; }}
.kap-antre > .kap-tanda {{ justify-self: start; padding: 0; background: none; font-weight: 700; }}
.kap-antre > .kap-usulan, .kap-antre > .kap-tinjau {{ color: {T.ADMIN_AKSEN_PERHATIAN}; }}
.kap-antre > .kap-izin {{ color: {T.ADMIN_BAHAYA_TEKS}; }}
.kap-antre > .kap-selesai {{ color: {T.ADMIN_REDUP}; }}
.kap-antre > .kap-aksi {{ margin: 0; justify-content: flex-end; flex-wrap: wrap; min-width: 0; }}
.kap-antre > .kap-aksi .admin-tombol, .kap-antre > .kap-aksi .admin-tombol-sekunder {{ padding: 0 {T.SP_3}; }}
.kap-daftar .kap-antre:has(details) {{ grid-template-columns: 8.5rem minmax(0, 1fr); }}
.kap-daftar .kap-antre:has(details) > .kap-aksi {{ grid-column: 2; justify-content: flex-start; }}
@media (max-width: 40rem) {{ .kap-daftar .kap-antre, .kap-daftar .kap-antre:has(details) {{ grid-template-columns: minmax(0, 1fr); }} .kap-daftar .kap-antre:has(details) > .kap-aksi {{ grid-column: 1; }} }}
/* Ketersediaan guru ikut mockup (5 Des 2026): Cari jam kosong dengan pil kecil sebaris dan tombol kecil, kepala peta dengan chip mode sebaris, navigasi pekan sebagai tombol kecil, dan form pengganti selebar kartu. Blok ini berdiri sendiri di akhir GAYA_ADMIN; pil bersama (form_style) dan .admin-form-pendek global tidak diubah. */
.kap-cari > .admin-meta {{ margin: 0 0 {T.SP_3}; }}
.kap-cari fieldset.pil-grup {{ display: flow-root; margin: {T.SP_2} 0 0; }}
.kap-cari fieldset.pil-grup > legend {{ float: left; width: 6.5rem; margin: {T.SP_2} 0 0; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; }}
.kap-cari .pil-daftar {{ display: flex; flex-wrap: wrap; gap: {T.SP_1} {T.SP_2}; }}
.kap-cari .pil-isi {{ padding: 0 {T.SP_3}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; }}
.kap-cari .kap-daftar li {{ padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER}; border-radius: {T.RADIUS_SEDANG}; }}
.kap-cari .kap-daftar li + li {{ margin-top: {T.SP_2}; }}
.kap-cari > .admin-form-pendek > .admin-tombol {{ margin-top: {T.SP_3}; }}
.kap-kepala > .kap-pilih-guru {{ margin-left: auto; }}
.kap-kartu > .kap-pilih-guru {{ margin-bottom: {T.SP_3}; }}
.kap-pilih-guru > span {{ align-self: center; min-width: 3.25rem; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; }}
.kap-nav {{ gap: {T.SP_2} {T.SP_3}; }}
.kap-nav .admin-tautan {{ min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; }}
.kap-legenda {{ gap: {T.SP_3}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.kap-daftar .kap-antre:has(details) > .kap-aksi {{ grid-column: 1 / -1; }}
.kap-aksi > details {{ flex: 1 1 100%; min-width: 0; }}
.kap-aksi details > summary {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border: 1px solid {T.ADMIN_AKSEN}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_AKSEN}; color: {T.ADMIN_PERMUKAAN}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; list-style: none; }}
.kap-aksi details > summary::-webkit-details-marker {{ display: none; }}
.kap-aksi details .admin-form-pendek {{ max-width: none; width: 100%; }}
.kap-peta th, .kap-peta td {{ padding: {T.SP_1}; }}
.kap-peta th small {{ font-weight: 400; }}
"""
