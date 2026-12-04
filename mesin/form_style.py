"""Gaya kontrol form bersama yang harus konsisten di semua permukaan."""

import design_tokens as T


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
