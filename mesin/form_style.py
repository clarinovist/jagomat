"""Gaya kontrol form bersama yang harus konsisten di semua permukaan."""

import design_tokens as T


GAYA_PIL = f"""
/* Pil dan kartu radio (kontrol_pil). Radio native menutupi seluruh label
   (tak terlihat) sehingga klik, keyboard, dan pesan required tetap bawaan
   browser; tampilan ada di span saudara. Warna lewat variabel agar bingkai
   bertema bisa menggantinya. */
.pil-grup {{ border: 0; margin: 0 0 {T.SP_3}; padding: 0; min-width: 0; }}
.pil-grup > legend {{ padding: 0; margin-bottom: {T.SP_2}; font-weight: 600; }}
.sr-only-pil {{ position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; }}
.pil-daftar {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.kartu-radio-daftar {{ display: grid; gap: {T.SP_2};
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr)); }}
.pil, .kartu-radio {{ position: relative; display: flex; margin: 0; }}
.pil > input, .kartu-radio > input {{ position: absolute; inset: 0; width: 100%;
  height: 100%; margin: 0; opacity: 0; cursor: pointer; }}
.pil-isi, .kartu-radio-isi {{ box-sizing: border-box; min-height: {T.TARGET_SENTUH};
  border: {T.TEBAL_GARIS} solid var(--pil-garis, {T.BORDER_KONTROL});
  background-color: var(--pil-latar, {T.LATAR_KARTU});
  color: var(--pil-teks, {T.TEKS_JUDUL}); }}
.pil-isi {{ display: inline-flex; flex-wrap: wrap; align-items: center; gap: {T.SP_1} {T.SP_2};
  padding: {T.SP_2} {T.SP_4}; border-radius: {T.RADIUS_PIL}; }}
.kartu-radio-isi {{ display: flex; flex-direction: column; gap: {T.SP_1}; width: 100%;
  padding: {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; }}
.kartu-radio-judul {{ font-weight: 600; }}
/* Chip utuh satu baris; bila tidak muat ia turun ke bawah label, bukan terpotong per huruf (temuan uji 16 Des 2026). */
.pil-tanda {{ flex: none; white-space: nowrap; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL};
  background-color: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; font-size: .8em; font-weight: 600; }}
.kartu-radio-isi small {{ color: var(--pil-teks-redup, {T.TEKS_VARIAN}); }}
.pil > input:hover:not(:disabled) + .pil-isi,
.kartu-radio > input:hover:not(:disabled) + .kartu-radio-isi {{
  border-color: var(--pil-garis-kuat, {T.TEKS_JUDUL}); }}
.pil > input:checked + .pil-isi,
.kartu-radio > input:checked + .kartu-radio-isi {{
  border-color: var(--pil-aktif-garis, {T.AKSEN_TEAL_TUA});
  box-shadow: inset 0 0 0 1px var(--pil-aktif-garis, {T.AKSEN_TEAL_TUA}); }}
.pil > input:checked + .pil-isi {{
  background-color: var(--pil-aktif-latar, {T.AKSEN_TEAL_TUA});
  color: var(--pil-aktif-teks, {T.LATAR_KARTU}); }}
.kartu-radio > input:checked + .kartu-radio-isi {{
  background-color: var(--pil-kartu-aktif-latar, {T.LATAR_UBIN_MINT}); }}
.pil > input:focus-visible + .pil-isi,
.kartu-radio > input:focus-visible + .kartu-radio-isi {{
  outline: {T.TEBAL_FOKUS} solid var(--select-fokus, {T.FOKUS_AKSEN}); outline-offset: 2px; }}
.pil > input:disabled, .kartu-radio > input:disabled {{ cursor: not-allowed; }}
.pil > input:disabled + .pil-isi,
.kartu-radio > input:disabled + .kartu-radio-isi {{ opacity: .6; }}
@media (forced-colors: active) {{
  .pil > input:checked + .pil-isi,
  .kartu-radio > input:checked + .kartu-radio-isi {{ border: 3px solid Highlight; }}
}}
"""


GAYA_SELECT = f"""
/* Chevron select digambar dengan CSS agar posisi konsisten antarbrowser.
   Kontrol tetap <select> native; hanya indikator visual bawaannya diganti. */
select:not([multiple]):not([size]) {{
  -webkit-appearance: none !important;
  appearance: none !important;
  padding-inline-end: {T.SP_7} !important;
  background-image:
    linear-gradient(45deg, transparent 50%, {T.TEKS_VARIAN} 50%),
    linear-gradient(135deg, {T.TEKS_VARIAN} 50%, transparent 50%) !important;
  background-position:
    right {T.SP_5} center,
    right {T.SP_4} center !important;
  background-size: {T.SP_2} {T.SP_2}, {T.SP_2} {T.SP_2} !important;
  background-repeat: no-repeat !important;
}}

/* Mode kontras paksa perlu indikator native karena background image dapat
   dihilangkan sistem operasi. */
/* Wujud dasar dropdown: tinggi sentuh, garis lembut, sudut membulat, fokus jelas.
   Dibungkus :where() (specificity 0) supaya gaya lokal yang sudah rapi tetap
   menang. Warna lewat variabel agar bingkai bertema (admin gelap) bisa
   menggantinya. background-color, bukan shorthand: chevron = background-image. */
:where(select:not([multiple]):not([size])) {{
  box-sizing: border-box;
  min-height: {T.TARGET_SENTUH};
  max-width: 100%;
  padding-block: {T.SP_2};
  padding-inline-start: {T.SP_3};
  border: {T.TEBAL_GARIS} solid var(--select-garis, {T.BORDER_KONTROL});
  border-radius: {T.RADIUS_SEDANG};
  background-color: var(--select-latar, {T.LATAR_KARTU});
  color: var(--select-teks, {T.TEKS_JUDUL});
  font-family: inherit;
  font-size: 1rem;
  line-height: 1.3;
  cursor: pointer;
}}
:where(select:not([multiple]):not([size])):hover:not(:disabled) {{
  border-color: var(--select-garis-kuat, {T.TEKS_JUDUL});
}}
:where(select:not([multiple]):not([size])):focus-visible {{
  outline: {T.TEBAL_FOKUS} solid var(--select-fokus, {T.FOKUS_AKSEN});
  outline-offset: 2px;
}}
:where(select:not([multiple]):not([size])):disabled {{
  opacity: .6;
  cursor: not-allowed;
}}

@media (forced-colors: active) {{
  select:not([multiple]):not([size]) {{
    -webkit-appearance: menulist !important;
    appearance: auto !important;
    padding-inline-end: {T.SP_3} !important;
    background-image: none !important;
  }}
}}
"""
