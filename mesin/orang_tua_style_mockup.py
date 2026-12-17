"""CSS halaman orang tua yang mengikuti mockup Ruang Kerja (30 Nov 2026): sapaan, kartu les gelap, paket bersegmen,
catatan, tugas, Latihan Harian, urutan belajar, dan kartu tagihan berwarna per keadaan. Hanya token desain, tanpa JS.

Dimuat SETELAH GAYA_ORTU supaya menimpa gaya kartu lama. Kelas baru berakhiran `-st`; id dan teks yang dipakai tes
tidak diubah.
"""
from __future__ import annotations

import design_tokens as T

GAYA_ORTU_MOCKUP = f"""
/* Kartu umum: krem hangat, sudut besar, jarak rapat seperti mockup. */
.ortu-kartu-st {{ gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; border-color: {T.ANAK_BORDER}; border-width: 1px;
  border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-kartu-st h2 {{ font-size: 1.05rem; line-height: 1.3; }}
.ortu-kartu-st > .ceria-lencana {{ justify-self: start; }}
.ortu-kepala-k-st {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_2}; }}
.ortu-kepala-k-st > h2 {{ margin: 0; }}
.ortu-kecil-st {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}

/* Lencana status jadi chip berlatar, bukan kotak putih bergaris. */
.ceria-lencana {{ padding: 3px {T.SP_3}; border-color: transparent; font-size: {T.UKURAN_TEKS_META}; }}
.ceria-lencana-kuning {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; border-color: transparent; }}
.ceria-lencana-hijau {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; border-color: transparent; }}
.ceria-lencana-koral {{ background: {T.LATAR_UBIN_KORAL}; color: {T.TEKS_GALAT}; border-color: transparent; }}
.ceria-lencana-netral {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; border-color: transparent; margin-left: {T.SP_2}; }}
.ortu-chip-st {{ display: inline-block; white-space: nowrap; padding: 3px {T.SP_3}; border-radius: {T.RADIUS_PIL};
  font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.ortu-chip-hijau-st {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.ortu-chip-biru-st {{ background: {T.ANAK_INFO_LATAR}; color: {T.ANAK_INFO_TEKS}; }}
.ortu-chip-amber-st {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.ortu-chip-koral-st {{ background: {T.LATAR_UBIN_KORAL}; color: {T.TEKS_GALAT}; }}

/* Sapaan: maskot di kiri, teks di pita teal muda (bukan hero teal gelap). */
.ortu-sapa-st {{ display: grid; grid-template-columns: 64px 1fr; gap: {T.SP_3}; align-items: center;
  padding: {T.SP_2} {T.SP_3}; background: {T.ANAK_AKSEN_LATAR}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-sapa-maskot-st {{ width: 64px; height: auto; display: block; }}
.ortu-sapa-st .ceria-hero {{ display: block; padding: 0; background: none; box-shadow: none; border-radius: 0; color: {T.TEKS_JUDUL}; }}
.ortu-sapa-st .ceria-simbol, .ortu-sapa-st .ceria-konfeti {{ display: none; }}
.ortu-sapa-st .ceria-hero :is(h1, h2, h3) {{ color: {T.TEKS_JUDUL}; }}
.ortu-sapa-st .ceria-hero > p {{ color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_LABEL}; line-height: 1.4; margin: 0; }}
.ortu-sapa-st .ceria-alis-hero {{ display: none; }}
.ortu-sapa-st .ortu-judul-hero-st {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.ortu-sapa-st .ortu-kode-murid-st {{ margin: {T.SP_1} 0 0; }}

/* Kartu les gelap (navy) dengan label amber. */
.ortu-les-st {{ background: {T.TEKS_JUDUL}; border-color: {T.TEKS_JUDUL}; color: {T.TEKS_DI_NAVY}; gap: {T.SP_1}; }}
.ortu-les-st h2 {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em; text-transform: uppercase;
  color: {T.AKSEN_MURID_AMBER}; }}
.ortu-les-st p {{ color: {T.TEKS_DI_NAVY}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.ortu-les-baris-st {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_2}; margin: 0; }}
.ortu-les-baris-st b {{ font: 800 1.1rem/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.ortu-les-st .ortu-chip-st {{ background: {T.LATAR_BENING_PUTIH}; color: {T.TEKS_PUTIH}; }}

/* Paket: kepala + chip, titik sesi bersegmen, baris ringkas. */
.ortu-titik-sesi-st {{ display: grid; gap: 4px; grid-auto-flow: column; grid-auto-columns: 1fr; }}
.ortu-titik-sesi-st span {{ height: 8px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR}; }}
.ortu-titik-sesi-st .ortu-isi-st {{ background: {T.AKSEN_MURID_UTAMA}; }}
.ortu-baris-st {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: {T.SP_1} {T.SP_3}; }}
.ortu-baris-st p {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.ortu-baris-st b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}

/* Pilihan lain: baris tautan, bukan tombol bergaris. */
.ortu-pilihan-st {{ display: grid; gap: 0; }}
.ortu-pilihan-st > p {{ margin: 0 0 {T.SP_1}; font-size: {T.UKURAN_TEKS_META}; font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; color: {T.TEKS_VARIAN}; }}
.ortu-pilihan-st a.ortu-tombol-st {{ justify-content: space-between; min-height: {T.TARGET_SENTUH}; padding: 0; border: 0;
  border-top: 1px solid {T.ANAK_BORDER}; border-radius: 0; background: none; color: {T.TEKS_JUDUL};
  font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; }}
.ortu-pilihan-st a.ortu-tombol-st::after {{ content: "\\2192"; color: {T.ANAK_HEADER_META}; }}
.ortu-pilihan-st a.ortu-tombol-st:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}

/* Paket Lomba (mockup U2/U3): satu pil per paket, yang terpilih bergaris teal, satu tombol bayar. */
.ortu-paket-lomba form {{ display: grid; gap: {T.SP_3}; margin: 0; }}
.ortu-pilih-lomba {{ display: grid; gap: {T.SP_2}; min-width: 0; margin: 0; padding: 0; border: 0; }}
.ortu-pil-lomba {{ position: relative; display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3};
  min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_4}; box-sizing: border-box; cursor: pointer; border: 2px solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU}; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; font: 700 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; }}
.ortu-pil-lomba input {{ position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; }}
.ortu-pil-lomba span {{ min-width: 0; overflow-wrap: anywhere; }}
.ortu-pil-lomba small {{ display: block; font: 400 {T.UKURAN_TEKS_META}/1.4 {T.FONT_BODY}; color: {T.TEKS_VARIAN}; }}
.ortu-pil-lomba b {{ white-space: nowrap; font-variant-numeric: tabular-nums; }}
.ortu-pil-lomba:has(input:checked) {{ border-color: {T.ANAK_AKSEN}; background: {T.ANAK_AKSEN_LATAR}; }}
.ortu-pil-lomba:has(input:focus-visible) {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}

/* Catatan les: kutipan bergaris teal; Mini memakai dua kotak. */
.ortu-catatan-isi-st {{ margin: 0; padding: 2px 0 2px {T.SP_3}; border-left: 3px solid {T.AKSEN_MURID_UTAMA};
  color: {T.TEKS_JUDUL}; overflow-wrap: anywhere; }}
.ortu-kotak-st {{ margin: 0; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU};
  background: {T.ANAK_LATAR_KARTU_HALUS}; color: {T.TEKS_JUDUL}; overflow-wrap: anywhere; }}
.ortu-catatan-isi-st + p, .ortu-kotak-st ~ p:last-child {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.ortu-kotak-anak-st {{ background: {T.ANAK_AKSEN_LATAR}; border-color: transparent; }}

/* Daftar bergaris: tugas, kehadiran. Status menjadi chip di kanan. */
.ortu-daftar-st {{ list-style: none; margin: 0; padding: 0; }}
.ortu-daftar-st li {{ display: grid; grid-template-columns: 1fr auto; gap: 2px {T.SP_2}; align-items: center;
  padding: {T.SP_2} 0; border-top: 1px solid {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.ortu-daftar-st li:first-child {{ border-top: 0; }}
.ortu-daftar-st li > b {{ grid-column: 1; color: {T.TEKS_JUDUL}; }}
.ortu-daftar-st li > p {{ grid-column: 1; margin: 0; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
/* Kartu Persiapan lomba (mockup V3): kepala + chip, batang beruas, dua ubin angka, chip topik, baris Sering salah. */
.ortu-latihan-st {{ display: flex; align-items: center; gap: {T.SP_3}; margin: 0; }}
.ortu-latihan-st > .ortu-titik-sesi-st, .ortu-latihan-st > .ortu-batang-st {{ flex: 1; min-width: 0; }}
.ortu-latihan-st > b {{ flex: none; white-space: nowrap; font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-batang-st {{ height: 8px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR}; overflow: hidden; }}
.ortu-batang-st > span {{ display: block; height: 100%; border-radius: {T.RADIUS_PIL}; background: {T.AKSEN_MURID_UTAMA}; }}
.ortu-nilai-st {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(7rem, 1fr)); gap: {T.SP_2}; }}
.ortu-nilai-ubin-st {{ display: grid; gap: {T.SP_1}; padding: {T.SP_2} {T.SP_3}; background: {T.ANAK_LATAR_KARTU_HALUS};
  border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.ortu-nilai-label-st {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.ortu-nilai-angka-st {{ font: 800 {T.UKURAN_ANGKA_DEWASA}/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}
.ortu-nilai-angka-st small {{ margin-left: 2px; font: 700 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.ortu-perlu-st {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: 0; }}

/* Baris jenis Sering salah: label + topik di kiri, titik di kanan; baris itu sendiri membuka contoh (summary) bila ada. */
.ortu-daftar-st li > .ortu-contoh, .ortu-daftar-st li > .ortu-baris-jenis-st {{ grid-column: 1 / -1; }}
.ortu-baris-jenis-st {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; }}
.ortu-baris-jenis-st::after {{ content: ""; flex: none; width: .5rem; height: .5rem; margin-inline: {T.SP_1}; }}
.ortu-jenis-st {{ flex: 1; min-width: 0; font-weight: 700; color: {T.TEKS_JUDUL}; overflow-wrap: anywhere; }}
.ortu-jenis-st small {{ display: block; font-weight: 400; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.ortu-titik-st {{ display: inline-flex; flex: none; gap: 4px; }}
.ortu-titik-st > span {{ box-sizing: border-box; width: 10px; height: 10px; border-radius: {T.RADIUS_BULAT};
  border: 2px solid {T.ANAK_BORDER_PIL}; }}
.ortu-titik-st > .ortu-titik-salah-st {{ background: {T.AKSEN_KORAL_TUA}; border-color: {T.AKSEN_KORAL_TUA}; }}
.ortu-salah-teks-st {{ flex: none; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; white-space: nowrap; }}
.ortu-contoh > summary {{ cursor: pointer; list-style: none; }}
.ortu-contoh > summary::-webkit-details-marker {{ display: none; }}
.ortu-contoh > summary::after {{ border-right: 2px solid {T.AKSEN_TEAL_TUA}; border-bottom: 2px solid {T.AKSEN_TEAL_TUA};
  transform: rotate(45deg); }}
.ortu-contoh[open] > summary::after {{ transform: rotate(-135deg); }}
.ortu-contoh > summary:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; border-radius: {T.RADIUS_KECIL}; }}
@media (prefers-reduced-motion: no-preference) {{
  .ortu-contoh > summary::after {{ transition: transform .15s ease-out; }}
}}
/* Panel krem hanya membungkus isi contoh, bukan baris ringkasannya. */
.ortu-contoh-isi {{ display: grid; gap: {T.SP_2}; margin-bottom: {T.SP_2}; padding: {T.SP_3}; background: {T.LATAR_CATATAN};
  border: 1px solid {T.BORDER_CATATAN}; border-radius: {T.RADIUS_SEDANG}; }}
/* Tombol tautan Latihan Fokus di bawah daftar Sering salah: selebar kartu, memakai gaya .ortu-tombol-st. */
.ortu-kartu-st a.ortu-fokus-mulai {{ display: flex; width: 100%; margin-top: {T.SP_3}; }}
.ortu-contoh-isi > p {{ margin: 0; }}
.ortu-contoh ol {{ margin: 0; padding-left: 1.4em; }}
.ortu-contoh ol li {{ display: list-item; border: 0; padding: 2px 0; }}
/* Tombol "Bantu jelaskan dengan AI" di bawah jawaban contoh; tampil hanya setelah skripnya jalan. */
.ortu-contoh .ortu-ai-tombol {{ display: flex; align-items: center; justify-content: center; gap: {T.SP_2}; width: 100%;
  margin-top: {T.SP_2}; cursor: pointer; }}
.ortu-contoh .ortu-ai-tombol[hidden], .ortu-ai-lanjut[hidden] {{ display: none; }}
.ortu-ai-tombol svg {{ flex: none; }}
/* Panel kabar: skrip membuka hidden-nya sejak awal supaya wadah kabar (role=status) sudah dikenal pembaca layar
   sebelum diisi. Selama belum ada kabar (data-buka belum dipasang) panel tidak terlihat dan tidak memakan tempat. */
.ortu-ai-lanjut:not([data-buka]) {{ position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden;
  clip: rect(0, 0, 0, 0); }}
.ortu-ai-lanjut:not([data-buka]) .ortu-ai-cat {{ display: none; }}
.ortu-ai-lanjut[data-buka] {{ display: grid; gap: {T.SP_2}; margin-top: {T.SP_2}; padding: {T.SP_2} {T.SP_3};
  background: {T.LATAR_KARTU}; border-radius: {T.RADIUS_SEDANG}; }}
.ortu-ai-ok {{ margin: 0; font-weight: 700; color: {T.ANAK_BAIK_TEKS}; }}
.ortu-ai-lanjut[data-buka] .ortu-ai-ok::before {{ content: "\\2713  "; }}
.ortu-ai-ok[data-gagal] {{ color: {T.ANAK_PERHATIAN_TEKS}; }}
.ortu-ai-lanjut[data-buka] .ortu-ai-ok[data-gagal]::before {{ content: ""; }}
.ortu-ai-lanjut textarea {{ width: 100%; min-height: 7rem; resize: vertical; font: inherit; font-size: {T.UKURAN_BADAN_LAYAR};
  padding: {T.SP_2}; border: 1px solid {T.BORDER_CATATAN}; border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU};
  color: inherit; box-sizing: border-box; }}
.ortu-daftar-st li > span > small {{ display: block; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.ortu-daftar-tugas-st li > p:last-child, .ortu-daftar-hadir-st li > b + p {{ grid-column: 2; grid-row: 1 / span 2; align-self: center; justify-self: end;
  padding: 3px {T.SP_3}; border-radius: {T.RADIUS_PIL}; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE};
  background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; text-align: center; max-width: 11rem; }}
.ortu-daftar-tugas-st li.ortu-ok-st > p:last-child, .ortu-daftar-hadir-st li.ortu-ok-st > b + p {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.ortu-daftar-tugas-st li.ortu-belum-st > p:last-child, .ortu-daftar-hadir-st li.ortu-belum-st > b + p {{ background: {T.LATAR_UBIN_KORAL}; color: {T.TEKS_GALAT}; }}

/* Latihan Harian (mockup V1/V2, 17 Des 2026): tujuh hari bercentang, cincin persen tepat, dua angka besar. */
.ortu-hari-st {{ display: flex; gap: {T.SP_2}; }}
.ortu-hari-st > span {{ flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: center; gap: {T.SP_1};
  font-size: {T.UKURAN_TEKS_META}; font-weight: 600; color: {T.TEKS_VARIAN}; }}
.ortu-hari-st i {{ display: grid; place-items: center; box-sizing: border-box; width: 1.6rem; height: 1.6rem;
  border-radius: {T.RADIUS_BULAT}; border: 2px solid {T.ANAK_BORDER_PIL}; }}
.ortu-hari-st .ortu-hari-isi-st i {{ background: {T.AKSEN_MURID_UTAMA}; border-color: {T.AKSEN_MURID_UTAMA}; }}
.ortu-hari-st svg {{ width: .9rem; height: .9rem; fill: none; stroke: {T.TEKS_PUTIH}; stroke-width: 2.2;
  stroke-linecap: round; stroke-linejoin: round; }}
.ortu-rentang-st {{ text-align: center; }}
.ortu-ringkas-st {{ display: flex; align-items: center; justify-content: space-around; gap: {T.SP_3}; }}
.ortu-cincin-st {{ flex: none; width: 68px; height: 68px; }}
.ortu-cincin-jalur, .ortu-cincin-busur {{ fill: none; stroke-width: 7; }}
.ortu-cincin-jalur {{ stroke: {T.ANAK_NETRAL_LATAR}; }}
.ortu-cincin-busur {{ stroke: {T.AKSEN_MURID_UTAMA}; stroke-linecap: round; }}
.ortu-cincin-teks {{ font: 800 1rem {T.FONT_HEADLINE}; fill: {T.TEKS_JUDUL}; }}
.ortu-cincin-sub {{ font: 600 {T.UKURAN_TEKS_META} {T.FONT_BODY}; fill: {T.TEKS_VARIAN}; }}
.ortu-angka-st {{ display: flex; flex-direction: column; gap: 2px; margin: 0; text-align: center;
  font-size: {T.UKURAN_TEKS_META}; line-height: 1.25; color: {T.TEKS_VARIAN}; }}
.ortu-angka-st b {{ font: 800 {T.UKURAN_ANGKA_DEWASA}/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}

/* Kartu sambutan cek kemampuan (keadaan kosong, K4): pita teal muda, satu CTA utama. */
.ortu-sambutan-st {{ justify-items: center; gap: {T.SP_2}; padding: {T.SP_4}; text-align: center;
  background: {T.ANAK_AKSEN_LATAR}; border: 0; }}
.ortu-sambutan-st h2 {{ margin: 0; }}
.ortu-sambutan-st p {{ margin: 0; max-width: 32rem; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.ortu-sambutan-st a.ortu-tombol-st {{ justify-self: stretch; width: 100%; }}

/* Ajakan "tanpa batas" yang digabung ke kartu Latihan Harian (K4) tetap gaya aksi, bukan tautan biru bawaan. */
.ortu-kartu-st .ortu-langgan-aksi-st {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH};
  color: {T.AKSEN_TEAL_TUA}; font-weight: 700; text-decoration: none; }}
.ortu-kartu-st .ortu-langgan-aksi-st:hover {{ text-decoration: underline; }}

/* Urutan belajar: nomor bulat + chip. */
.ortu-urut-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.ortu-urut-st li {{ display: grid; grid-template-columns: 24px 1fr auto; gap: {T.SP_2}; align-items: center;
  font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_JUDUL}; }}
.ortu-urut-st .ortu-nomor-st {{ display: grid; place-items: center; width: 22px; height: 22px; border-radius: {T.RADIUS_BULAT};
  font: 800 {T.UKURAN_TEKS_META}/1 {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.ortu-urut-st li:first-child {{ font-weight: 700; }}
.ortu-urut-st li:first-child .ortu-nomor-st {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.ortu-tautan-panah-st {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH};
  font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; text-decoration: none; }}
.ortu-tautan-panah-st:hover {{ text-decoration: underline; }}

/* Kartu tagihan: warna per keadaan seperti mockup (krem, biru, merah muda, hijau). */
.ortu-tagihan-st {{ gap: {T.SP_3}; }}
.ortu-tagihan-kartu-st {{ gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; background: {T.LATAR_CATATAN};
  border: 1px solid {T.BORDER_CATATAN}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-tagihan-kartu-st[data-keadaan="periksa"] {{ background: {T.ANAK_INFO_LATAR}; border-color: {T.BORDER_INTERAKTIF}; }}
.ortu-tagihan-kartu-st[data-keadaan="tolak"] {{ background: {T.LATAR_GALAT}; border-color: {T.BORDER_GALAT}; }}
.ortu-tagihan-kartu-st[data-keadaan="tolak"] .ceria-lencana-koral {{ background: {T.LATAR_KARTU}; border-color: {T.BORDER_GALAT}; }}
.ortu-tagihan-kartu-st[data-keadaan="lunas"] .ceria-lencana-hijau {{ background: {T.LATAR_KARTU}; border-color: {T.BORDER_TERSIMPAN}; }}
.ortu-tagihan-kartu-st[data-keadaan="lunas"] {{ background: {T.ANAK_BAIK_LATAR}; border-color: {T.BORDER_TERSIMPAN}; }}
.ortu-tagihan-kepala-st h2 {{ font: 800 1.05rem/1.3 {T.FONT_HEADLINE}; }}
.ortu-tagihan-nominal-st {{ font: 800 1.6rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}
.ortu-tagihan-kartu-st[data-keadaan="periksa"] .ortu-tagihan-nominal-st,
.ortu-tagihan-kartu-st[data-keadaan="lunas"] .ortu-tagihan-nominal-st {{ font-size: 1.2rem; color: {T.TEKS_VARIAN}; }}
a.ortu-tombol-koral-st {{ background: {T.AKSEN_KORAL_TUA}; box-shadow: {T.BAYANGAN_TIMBUL_GELAP}; }}
a.ortu-tombol-koral-st:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
"""
