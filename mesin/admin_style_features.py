"""Gaya admin: blok fitur (jadwal, verifikasi, pola bersama, sakelar), responsif, dan cetak.

Bagian dari `admin_style.GAYA_ADMIN`; urutan gabungan ditentukan di sana. Fungsi
menerima namespace token `T` sebagai argumen (bukan impor) supaya test yang
mengevaluasi ulang `GAYA_ADMIN` dengan token ditukar tetap menjangkau aturan ini.
Nama lokal `GAYA_FITUR` sengaja diawali GAYA agar tetap ikut pemindaian warna literal.
"""


def gaya_fitur(T):
    GAYA_FITUR = f"""\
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
.admin-kartu button:not(.tombol-mata):not(.admin-tombol-kecil) {{ min-height: {T.ADMIN_TINGGI_TOMBOL}; }}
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
.admin-antrean.admin-guru-terbaik {{ display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: {T.SP_4}; margin: 0; padding: 0; list-style: none; }}
.admin-antrean.admin-guru-terbaik > li:first-child {{ background: {T.ADMIN_AKSEN_LATAR}; border-color: {T.ADMIN_AKSEN_BORDER}; }}
@media (max-width: 40rem) {{ .admin-antrean.admin-guru-terbaik {{ grid-template-columns: minmax(0,1fr); }} }}
.admin-batang-grafik {{ display: flex; align-items: flex-end; gap: {T.SP_2}; height: 8rem; margin: 0; padding: 0; list-style: none; }}
.admin-batang {{ flex: 1 1 0; display: flex; align-items: flex-end; height: 100%; margin: 0; min-width: 0; }}
.admin-batang-isi {{ display: block; width: 100%; min-height: 2px; background: {T.ADMIN_AKSEN_BORDER}; border-radius: {T.RADIUS_KECIL} {T.RADIUS_KECIL} 0 0; }}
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
.admin-cari-kotak > label input {{ width: 100%; min-height: {T.ADMIN_TINGGI_INPUT}; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; font: inherit; }}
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
.admin-rekening-ubah:not([open]) .admin-label-terbuka, .admin-rekening-ubah[open] .admin-label-tertutup {{ display: none; }}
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
.admin-kepala-aksi {{ display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: {T.SP_4}; }}
.admin-kepala-aksi > div:first-child {{ flex: 1 1 22rem; min-width: 0; }}
.admin-aksi-header {{ flex: 0 1 auto; max-width: 100%; }}
.sensor-tabel {{ min-width: 50rem; }}
/* Pola bersama P0: zona bahaya, keadaan kosong, chip status, dan tabel kartu di HP. */
.admin-zona-bahaya {{ border: 1px solid {T.ADMIN_BAHAYA_BORDER}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-zona-bahaya h2 {{ margin-top: 0; color: {T.ADMIN_BAHAYA_TEKS}; }}
.admin-kosong-langkah {{ border-style: dashed; }}
.admin-kosong-langkah h2 {{ margin: 0; }}
.admin-chip-netral, .admin-chip-baik, .admin-chip-perhatian, .admin-chip-bahaya, .admin-chip-nanti {{ min-height: 0; padding: {T.ADMIN_PADDING_CHIP_STATUS}; border-color: transparent; border-radius: {T.ADMIN_SUDUT_CHIP_STATUS}; font-size: {T.UKURAN_TEKS_META}; font-weight: 700; }}
.admin-chip-netral {{ color: {T.ADMIN_NETRAL_TEKS}; background: {T.ADMIN_NETRAL_LATAR}; }}
.admin-chip-baik {{ color: {T.ADMIN_BAIK_TEKS}; background: {T.ADMIN_BAIK_LATAR}; }}
.admin-chip-perhatian {{ color: {T.ADMIN_PERHATIAN_TEKS}; background: {T.ADMIN_PERHATIAN_LATAR}; }}
.admin-chip-bahaya {{ color: {T.ADMIN_BAHAYA_TEKS}; background: {T.ADMIN_BAHAYA_LATAR}; }}
.admin-chip-biru, .admin-chip-teal {{ min-height: 0; padding: {T.ADMIN_PADDING_CHIP_STATUS}; border-color: transparent; border-radius: {T.ADMIN_SUDUT_CHIP_STATUS}; font-size: {T.UKURAN_TEKS_META}; font-weight: 700; }}
.admin-chip-biru {{ color: {T.ADMIN_BIRU_TEKS}; background: {T.ADMIN_BIRU_LATAR}; }}
.admin-chip-teal {{ color: {T.ADMIN_AKSEN_TEKS}; background: {T.ADMIN_AKSEN_LATAR}; }}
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
.admin-sakelar-info {{ position: relative; display: inline-grid; place-items: center; box-sizing: border-box; width: {T.TARGET_SENTUH}; height: {T.TARGET_SENTUH}; min-height: 0; margin: calc((26px - {T.TARGET_SENTUH}) / 2); padding: 0; border: 0; border-radius: {T.RADIUS_BULAT}; background: none; color: var(--admin-redup); vertical-align: middle; cursor: pointer; }}
.admin-sakelar-info > span {{ display: grid; place-items: center; box-sizing: border-box; width: {T.UKURAN_INFO}; height: {T.UKURAN_INFO}; border: 1px solid currentColor; border-radius: {T.RADIUS_BULAT}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; line-height: 1; }}
.admin-sakelar-info[aria-expanded="true"] {{ color: var(--admin-aksen-teks); }}
.admin-sakelar-info:hover {{ color: var(--admin-teks); }}
.admin-sakelar-info:focus-visible {{ outline: none; }}
.admin-sakelar-info:focus-visible > span {{ outline: 2px solid var(--admin-aksen); outline-offset: 2px; }}
/* Sakelar per area (mockup Admin baru): kartu per area, satu baris per sakelar, teks Hidup/Mati dan saklar di kanan. */
.admin-kartu.admin-sakelar-area {{ padding: 0; overflow: visible; }}
.admin-kartu.admin-kesiapan {{ padding: 0; overflow: hidden; }}
.admin-kesiapan-kepala {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_2} {T.SP_4}; padding: {T.SP_4} {T.SP_5}; border-bottom: 1px solid {T.ADMIN_BORDER}; }}
.admin-sakelar-area > summary {{ list-style: none; }}
.admin-sakelar-area > summary::-webkit-details-marker {{ display: none; }}
.admin-sakelar-kepala {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; min-height: {T.TARGET_SENTUH}; padding: {T.SP_4} {T.SP_5}; cursor: pointer; }}
.admin-sakelar-kepala::before {{ content: "▸"; color: var(--admin-redup); }}
.admin-sakelar-area[open] > .admin-sakelar-kepala::before {{ content: "▾"; }}
.admin-sakelar-area[open] > .admin-sakelar-kepala {{ border-bottom: 1px solid var(--admin-border); }}
.admin-sakelar-kepala .admin-badge {{ margin-left: auto; }}
.admin-sakelar-ubah {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; color: var(--admin-aksen-teks); }}
.admin-sakelar-kepala h2, .admin-kesiapan-kepala h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-sakelar-kepala h2 {{ flex: 1 1 auto; }}
.admin-sakelar-daftar, .admin-kesiapan-daftar {{ list-style: none; margin: 0; padding: 0; }}
.admin-sakelar-baris, .admin-kesiapan-baris {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3} {T.SP_5}; padding: {T.SP_4} {T.SP_5}; border-top: 1px solid {T.ADMIN_PEMISAH}; }}
.admin-sakelar-daftar > li:first-child, .admin-kesiapan-daftar > li:first-child {{ border-top: 0; }}
.admin-sakelar-isi, .admin-kesiapan-isi {{ flex: 1 1 16rem; min-width: 0; }}
.admin-kesiapan-isi > strong {{ display: block; }}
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
.admin-sakelar-anak {{ padding-left: {T.SP_7}; }}
.admin-sakelar-daftar > .admin-sakelar-baris {{ flex-wrap: nowrap; }}
.admin-sakelar-daftar .admin-sakelar-isi {{ flex: 1 1 auto; overflow-wrap: break-word; }}
.admin-sakelar-daftar > .admin-sakelar-baris {{ position: relative; }}
.admin-sakelar-daftar .admin-sakelar-aksi {{ flex: none; }}
@media (max-width: 32rem) {{ .admin-sakelar-daftar .admin-saklar-label input ~ .admin-sakelar-teks {{ display: none; }} }}
/* Kolom kanan dibatasi supaya kalimat syarat di baris terkunci turun ke bawah, bukan menghimpit nama jadi satu huruf per baris. */
.admin-sakelar-area .admin-sakelar-aksi {{ max-width: 22rem; }}
/* HP: penjelasan tombol "i" selebar kartu di bawah nama dan saklarnya, tidak terjepit di kolom nama. */
@media (max-width: 32rem) {{ .admin-sakelar-area .admin-sakelar-aksi {{ max-width: 10rem; }} .admin-sakelar-area .admin-sakelar-baris {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; row-gap: 0; }} .admin-sakelar-area .admin-sakelar-isi {{ display: contents; }} .admin-sakelar-area .admin-sakelar-ket {{ grid-row: 2; grid-column: 1 / -1; }} }}
/* Baris terkunci di HP: status dan alasannya turun ke bawah teks supaya kalimat dampak tidak terjepit. */
.admin-sakelar-terkunci {{ display: flex; flex-direction: column; align-items: flex-end; gap: {T.SP_1}; }}
@media (max-width: 32rem) {{ .admin-sakelar-area .admin-sakelar-aksi:has(> .admin-sakelar-terkunci, > .admin-meta) {{ grid-row: 3; grid-column: 1 / -1; justify-content: flex-start; max-width: none; margin: {T.SP_3} 0 0; }} .admin-sakelar-terkunci {{ align-items: flex-start; }} }}
.admin-sakelar-anak-tanda {{ display: inline-block; width: {T.SP_5}; margin-left: -{T.SP_5}; color: var(--admin-redup); }}
.admin-sakelar-dampak {{ max-width: 44rem; margin: {T.SP_1} 0 0; }}
.admin-sakelar-dampak b {{ font-weight: 500; }}
.admin-sakelar-ket > p {{ margin: 0; }}
.admin-sakelar-ket > p + p {{ margin-top: {T.SP_2}; }}
.admin-sakelar-berubah {{ background: var(--admin-hover); }}
.admin-sakelar-filter {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: 0 0 {T.SP_3}; }}
.admin-sakelar-pil {{ min-height: {T.ADMIN_TINGGI_CHIP}; padding: {T.ADMIN_PADDING_CHIP}; border: 1px solid var(--admin-border-kuat); border-radius: {T.ADMIN_SUDUT_CHIP}; background: var(--admin-permukaan); color: var(--admin-teks); font: inherit; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; cursor: pointer; }}
.admin-sakelar-pil[aria-pressed="true"] {{ border: 2px solid var(--admin-aksen-border); background: var(--admin-aksen-latar); color: var(--admin-aksen-teks); }}
.admin-sakelar-cari {{ display: flex; align-items: center; gap: {T.SP_2}; flex: 1 1 14rem; max-width: 22rem; margin-left: auto; }}
.admin-sakelar-cari > .admin-cari {{ flex: 1 1 auto; min-width: 0; margin: 0; }}
.admin-sakelar-cari input::-webkit-search-cancel-button {{ display: none; }}
@media (max-width: 32rem) {{ .admin-sakelar-cari {{ flex-basis: 100%; max-width: none; }} }}
.admin-sakelar-bar {{ position: sticky; bottom: {T.SP_3}; z-index: 20; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3}; margin: {T.SP_4} 0 0; padding: {T.SP_3} {T.SP_5}; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU}; background: var(--admin-bilah-latar); color: var(--admin-bilah-teks); box-shadow: {T.BAYANGAN_MENU}; }}
.admin-sakelar-bar-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.admin-sakelar-tinjau {{ box-sizing: border-box; width: min(32rem, calc(100vw - {T.SP_6})); max-height: calc(100vh - {T.SP_6}); margin: auto; padding: {T.SP_5}; overflow: auto; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU}; background: var(--admin-permukaan); color: var(--admin-teks); box-shadow: {T.BAYANGAN_MENU}; }}
.admin-sakelar-tinjau h2 {{ margin: 0 0 {T.SP_3}; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-sakelar-tinjau-daftar {{ margin: 0 0 {T.SP_4}; padding-left: {T.SP_5}; }}
.admin-sakelar-tinjau-daftar .admin-meta {{ display: block; }}
.admin-sakelar-tinjau .admin-sakelar-simpan {{ padding: {T.SP_4} 0 0; border: 0; border-radius: 0; background: none; box-shadow: none; }}
.admin-sakelar-tinjau .admin-sakelar-simpan-aksi > .admin-tautan {{ display: none; }}
.admin-sakelar-tinjau [data-kembali] {{ margin-top: {T.SP_3}; }}
/* Pop-up akses sekali tampil (sandi awal/baru guru, 15 Des 2026): bingkai sama dengan tinjauan sakelar. */
.admin-dialog-akses {{ box-sizing: border-box; width: min(32rem, calc(100vw - {T.SP_6})); max-height: calc(100vh - {T.SP_6}); margin: auto; padding: {T.SP_5}; overflow: auto; border: 1px solid var(--admin-border); border-radius: {T.RADIUS_KARTU}; background: var(--admin-permukaan); color: var(--admin-teks); box-shadow: {T.BAYANGAN_MENU}; }}
.admin-dialog-akses:not([open]) {{ display: none; }}
.admin-dialog-akses h2 {{ margin: 0 0 {T.SP_3}; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.admin-dialog-akses .admin-rincian {{ grid-template-columns: 8rem minmax(0,1fr); align-items: center; margin: {T.SP_4} 0 0; }}
.admin-akses-sandi {{ width: 100%; box-sizing: border-box; font-family: {T.FONT_MONO}; }}
.admin-tab-sakelar {{ display: flex; flex-wrap: wrap; gap: {T.SP_5}; margin: 0 0 {T.SP_4}; border-bottom: 1px solid var(--admin-border); }}
.admin-sakelar-tab {{ min-height: {T.TARGET_SENTUH}; margin-bottom: -1px; padding: 0; border: 0; border-bottom: 3px solid transparent; background: none; color: var(--admin-redup); font: inherit; font-weight: 600; cursor: pointer; }}
.admin-sakelar-tab:hover {{ color: var(--admin-teks); }}
.admin-sakelar-tab[aria-selected="true"] {{ border-bottom-color: var(--admin-aksen); color: var(--admin-aksen-teks); }}
.admin-sakelar-tab:focus-visible {{ outline: 2px solid var(--admin-aksen); outline-offset: 2px; }}
.admin-sakelar-baris[hidden], .admin-sakelar-pil[hidden], .admin-sakelar-area[hidden], .admin-sakelar-bar[hidden], .admin-tab-sakelar[hidden] {{ display: none; }}
/* Kartu bergaya baris (mockup sakelar): kepala judul+badge, baris judul+keterangan, tombol ubah terlipat di kanan. */
.admin-kartu.admin-kartu-baris {{ padding: 0; overflow: hidden; }}
.admin-kartu-baris-isi {{ padding: {T.SP_4} {T.SP_5}; }}
.admin-kartu-baris-isi > p {{ margin: 0 0 {T.SP_3}; }}
.admin-kartu-baris-isi > :last-child {{ margin-bottom: 0; }}
.admin-baris-ubah {{ margin-left: auto; }}
.admin-baris-ubah > summary {{ list-style: none; cursor: pointer; }}
.admin-baris-ubah > summary::-webkit-details-marker {{ display: none; }}
.admin-baris-ubah[open] {{ flex: 1 1 100%; margin-left: 0; }}
.admin-sakelar-daftar > .admin-sakelar-baris:has(> .admin-baris-ubah[open]) {{ flex-wrap: wrap; }}
.pil-stepper .kartu-radio-daftar {{ grid-template-columns: minmax(0, 1fr); max-width: {T.LEBAR_KONTEN}; }}
.admin-baris-ubah[open] > :not(summary) {{ margin-top: {T.SP_3}; }}
.admin-baris-ubah[open] > form {{ display: grid; gap: {T.SP_3}; justify-items: start; }}
.admin-ubah-buka {{ display: none; }}
.admin-baris-ubah[open] .admin-ubah-tutup {{ display: none; }}
.admin-baris-ubah[open] .admin-ubah-buka {{ display: inline; }}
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
  .admin-utama {{ padding: {T.ADMIN_PADDING_ISI_HP}; }}
  .admin-kartu {{ padding: {T.ADMIN_ISI_KARTU_HP}; }}
  .admin-kartu.admin-kosong-kartu {{ padding: {T.ADMIN_PADDING_KOSONG_HP}; }}
  .admin-kepala h1 {{ font-size: {T.ADMIN_JUDUL_HALAMAN_HP}; }}
  .admin-kepala {{ margin: {T.SP_5} 0; }}
  .admin-nav-mobile > summary {{ display: flex; flex-wrap: wrap; }}
  .admin-nav-mobile .admin-nav-daftar, .admin-rincian {{ grid-template-columns: 1fr; }}
  .admin-kartu.admin-kartu-tabel {{ padding: 0; }}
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
    --admin-gelembung-latar: {T.ADMIN_GELEMBUNG_LATAR_CERAH};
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
/* P6b kelas & jadwal: baris antrean (.antre) dan gelembung pesan ikut mockup. */
.admin-kartu .antre {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: {T.SP_3}; padding: {T.SP_3} {T.SP_2}; border-top: 1px solid {T.ADMIN_BORDER}; }}
.admin-kartu-kepala + .antre, .admin-kartu .antre:first-child {{ border-top: 0; }}
.admin-kartu .antre .t {{ flex: 1 1 14rem; min-width: 0; }}
.admin-kartu .antre-aksi {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.admin-kartu .antre-pesan {{ width: 100%; }}
.admin-kartu .antre-pesan summary {{ cursor: pointer; display: inline-flex; }}
.antre-pesan:not([open]) .admin-label-terbuka, .antre-pesan[open] .admin-label-tertutup {{ display: none; }}
.admin-kartu .antre-aksi:has(.antre-pesan[open]) {{ flex: 1 1 100%; }}
.admin-kartu .gelembung, .admin-pratinjau .gelembung {{ margin-top: {T.SP_2}; padding: {T.SP_3}; border-radius: {T.ADMIN_GELEMBUNG_RADIUS}; background: {T.ADMIN_GELEMBUNG_LATAR}; color: {T.ADMIN_TEKS}; white-space: pre-wrap; overflow-wrap: anywhere; font-size: {T.UKURAN_TEKS_LABEL}; }}
.admin-bintang-angka {{ color: {T.ADMIN_AKSEN_PERHATIAN_CERAH}; font-weight: 700; }}
.admin-antre-tertahan {{ margin: 0; color: {T.ADMIN_AKSEN_PERHATIAN_CERAH}; font-weight: 700; font-size: {T.UKURAN_TEKS_LABEL}; }}
"""
    return GAYA_FITUR
