"""Gaya admin per layar yang ikut mockup (penempatan, kurikulum, lomba, ketersediaan, dst.).

Bagian dari `admin_style.GAYA_ADMIN`; urutan gabungan ditentukan di sana. Fungsi
menerima namespace token `T` sebagai argumen (bukan impor) supaya test yang
mengevaluasi ulang `GAYA_ADMIN` dengan token ditukar tetap menjangkau aturan ini.
Nama lokal `GAYA_LAYAR` sengaja diawali GAYA agar tetap ikut pemindaian warna literal.
"""


def gaya_layar(T):
    GAYA_LAYAR = f"""\
/* Penempatan murid (pen-): banner, kartu cari, antrean Perlu admin, log, dan aturan kode. */
.pen-tutup {{ display: none; }}
.pen-manual[open] .pen-buka {{ display: none; }}
.pen-manual[open] .pen-tutup {{ display: inline; }}
.pen-pilihan {{ display: flex; gap: 10px; align-items: flex-start; margin: 6px 0; }}
.pen-calon {{ border: 0; padding: 0; margin: 0; }}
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

/* Aturan, Riwayat ikut mockup */
.aturan-les .aturan-isian input[type=number]:not([type=hidden]):not([type=checkbox]):not([type=radio]) {{ width: 110px; max-width: 100%; margin-top: 0; }}
.aturan-les .aturan-isian input[type=text]:not([type=hidden]):not([type=checkbox]):not([type=radio]) {{ width: 260px; max-width: 100%; margin-top: 0; }}
.aturan-isian {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.aturan-satuan {{ font-size: {T.UKURAN_TEKS_LABEL}; color: var(--admin-redup); }}
.aturan-pil {{ margin: 0; padding: 0; border: 0; min-width: 0; }}
.aturan-pil-pilihan {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_3}; }}
.aturan-pil-pilihan label {{ display: inline-flex; align-items: center; gap: {T.SP_1}; }}
.aturan-kaki {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: {T.SP_3}; margin-top: {T.SP_4}; }}
.aturan-catatan {{ margin: {T.SP_4} 0 0; }}

/* Topik & Templat ikut mockup */
.admin-templat-edit[open] {{ min-width: min(30rem, 85vw); }}
.admin-templat-simpan {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2} {T.SP_4}; }}
.admin-templat-simpan .admin-meta {{ margin: 0; }}
.admin-topik-tabel td[data-l="Kelas"] {{ white-space: nowrap; }}

/* Chip status di tabel & angka grup Hari ini ikut mockup */
.admin-tabel td span.admin-chip {{ min-height: 0; padding: {T.ADMIN_PADDING_CHIP_STATUS}; border: 0; font-size: {T.UKURAN_TEKS_META}; white-space: nowrap; }}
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
/* Keterangan Isian di Latihan ikut radio tercentang (admin_lomba_pages); nilai 0-3 = contest_paket.ISIAN_LATIHAN_RENTANG.
   Tanpa :has, kalimat nilai tersimpan (-awal) tetap tampil. */
.lomba-isian-ket {{ display: none; }}
.lomba-isian-ket-awal {{ display: inline; }}
.lomba-isian-pilih:has(input:checked) .lomba-isian-ket-awal {{ display: none; }}
.lomba-isian-pilih:has(input[value="0"]:checked) .lomba-isian-ket-0,
.lomba-isian-pilih:has(input[value="1"]:checked) .lomba-isian-ket-1,
.lomba-isian-pilih:has(input[value="2"]:checked) .lomba-isian-ket-2,
.lomba-isian-pilih:has(input[value="3"]:checked) .lomba-isian-ket-3 {{ display: inline; }}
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
.kap-pilih-guru-form {{ display: flex; flex-wrap: wrap; align-items: flex-end; gap: {T.SP_2}; }}
.kap-pilih-guru-form > label {{ align-self: center; font-weight: 700; }}
.kap-pilih-guru-form input[type=search], .kap-pilih-guru-form select {{ min-height: {T.ADMIN_TINGGI_INPUT}; margin-top: 0; padding: {T.SP_2} {T.SP_3}; border: 1px solid {T.ADMIN_BORDER_KUAT}; border-radius: {T.RADIUS_SEDANG}; background: {T.ADMIN_PERMUKAAN}; color: {T.ADMIN_TEKS}; }}
.kap-pilih-guru-cari {{ width: 12rem; max-width: 100%; }}
.kap-pilih-guru-form select {{ min-width: 14rem; max-width: 100%; }}
.kap-aksi details .admin-form-pendek {{ max-width: none; width: 100%; }}
.kap-peta th, .kap-peta td {{ padding: {T.SP_1}; }}
.kap-peta th small {{ font-weight: 400; }}
"""
    return GAYA_LAYAR
