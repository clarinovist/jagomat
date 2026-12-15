"""Gaya bersama Panel Guru v2 — potret mockup 1 Des 2026, satu kali untuk semua halaman.

Semua nilai warna/ukuran bersumber dari `design_tokens as T`; awalan `v2-` menjaga
kelas mockup tidak bertabrakan dengan stylesheet lama. Dipakai lewat
`teacher_shell.halaman_guru_v2` oleh seluruh rute guru v2.
"""
from __future__ import annotations

import design_tokens as T

P = "v2-"

GAYA = f"""<style>
/* Kerangka: sidebar desktop, bilah bawah HP. */
.{P}bingkai {{ container: app / inline-size; max-width: 84rem; margin: {T.SP_5} auto {T.SP_8}; }}
.{P}app {{ display: grid; grid-template-columns: 14.75rem minmax(0, 1fr); min-height: 56rem;
  background: {T.LATAR_MURID}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 20px;
  overflow: hidden; box-shadow: {T.PG_BAYANGAN_BINGKAI}; }}
.{P}app > * {{ min-width: 0; }}
.{P}samping {{ background: {T.LATAR_KARTU}; border-right: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  padding: {T.SP_5} {T.SP_3}; display: flex; flex-direction: column; gap: {T.SP_1}; }}
.{P}merek {{ display: flex; align-items: center; gap: {T.SP_2}; padding: 0 {T.SP_2} {T.SP_4};
  font: 800 1.1rem {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}merek small {{ display: block; font: 600 .72rem {T.FONT_BODY}; color: {T.PG_SUBTLE}; }}
.{P}menu {{ display: flex; flex-direction: column; gap: 2px; }}
.{P}menu a, .{P}menu button, .{P}lainnya-tombol {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH};
  padding: 0 {T.SP_3}; border-radius: 10px; border: 0; background: transparent;
  font: 600 .92rem {T.FONT_BODY}; color: {T.TEKS_JUDUL}; cursor: pointer; text-align: left;
  text-decoration: none; width: 100%; }}
.{P}menu svg, .{P}menu .{P}ik {{ flex: none; color: {T.PG_SUBTLE}; }}
.{P}menu a[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.{P}menu a[aria-current="page"] .{P}ik {{ color: {T.AKSEN_TEAL_TUA}; }}
.{P}menu .{P}lbl-hp {{ display: none; }}
.{P}lainnya-hp {{ display: none; }}
.{P}lainnya-tombol {{ list-style: none; }}
.{P}lainnya-tombol::-webkit-details-marker {{ display: none; }}
.{P}badge {{ margin-left: auto; min-width: 22px; height: 22px; padding: 0 7px; border-radius: {T.RADIUS_PIL};
  font: 700 .72rem {T.FONT_HEADLINE}; display: inline-flex; align-items: center; justify-content: center;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}profil-g {{ margin-top: auto; display: grid; grid-template-columns: 40px 1fr; gap: 10px;
  align-items: center; padding: {T.SP_3} {T.SP_2} 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.{P}keluar-g {{ margin: 0; }}
.{P}keluar-t {{ display: flex; align-items: center; gap: {T.SP_3}; width: 100%; min-height: {T.TARGET_SENTUH};
  margin-top: {T.SP_2}; padding: 0 {T.SP_3}; border: 0; border-radius: 10px; background: transparent;
  font: 600 {T.UKURAN_TEKS_LABEL} {T.FONT_BODY}; color: {T.TEKS_VARIAN}; cursor: pointer; text-align: left; }}
.{P}keluar-t:hover {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.{P}keluar-t .{P}ik {{ flex: none; }}
.{P}av {{ width: 40px; height: 40px; border-radius: {T.RADIUS_BULAT}; display: grid; place-items: center;
  background: {T.ANAK_HEADER_AVATAR_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 1rem {T.FONT_HEADLINE}; flex: none; }}
.{P}av.amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
a.{P}profil-g {{ color: inherit; text-decoration: none; }}
a.{P}profil-g:hover b {{ color: {T.AKSEN_TEAL_TUA}; }}
.{P}profil-g b {{ display: block; font: 800 .9rem {T.FONT_HEADLINE}; }}
.{P}profil-g small {{ font-size: .76rem; color: {T.PG_SUBTLE}; }}
.{P}bilah-hp {{ display: none; }}
.{P}isi {{ padding: {T.SP_4} {T.SP_6} {T.SP_8}; min-width: 0; display: flex; flex-direction: column; gap: {T.SP_4}; }}
.{P}isi > * {{ min-width: 0; }}
.{P}layar-g {{ display: flex; flex-direction: column; gap: {T.SP_4}; }}
.{P}judul-l h1, .{P}judul-l h2 {{ font-size: 1.5rem; font-weight: 800; letter-spacing: -.01em; }}
.{P}judul-l p {{ color: {T.TEKS_VARIAN}; font-size: .92rem; margin: 2px 0 0; }}
.{P}judul-baris {{ display: flex; justify-content: space-between; align-items: flex-end; gap: {T.SP_3}; flex-wrap: wrap; }}
.{P}kembali-l {{ align-self: flex-start; display: inline-flex; align-items: center; gap: {T.SP_2};
  font: 800 .84rem {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; text-decoration: none;
  background: none; border: 0; cursor: pointer; min-height: 36px; padding: 0; }}
.{P}k {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 18px; padding: {T.SP_4} {T.SP_4}; min-width: 0; }}
.{P}k > h3, .{P}k > h2 {{ font-size: 1.05rem; font-weight: 800; margin: 0 0 {T.SP_2}; display: flex;
  align-items: center; justify-content: space-between; gap: {T.SP_2}; flex-wrap: wrap; }}
.{P}grid2 {{ display: grid; grid-template-columns: 1.3fr 1fr; gap: {T.SP_4}; align-items: start; }}
.{P}grid2 > * {{ min-width: 0; }}
.{P}kolom {{ display: flex; flex-direction: column; gap: {T.SP_4}; min-width: 0; }}
.{P}chip {{ display: inline-flex; align-items: center; gap: {T.SP_1}; font: 700 .74rem {T.FONT_HEADLINE};
  padding: 3px 10px; border-radius: {T.RADIUS_PIL}; white-space: nowrap; }}
.{P}c-hijau {{ background: {T.ANAK_BAIK_LATAR}; color: {T.TEKS_TERSIMPAN}; }}
.{P}c-amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}c-koral {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.{P}c-biru {{ background: {T.BAYAR_CHIP_BIRU_LATAR}; color: {T.BAYAR_CHIP_BIRU_TEKS}; }}
.{P}c-netral {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_TEKS_REDUP}; }}
.{P}c-teal {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}c-navy {{ background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}t {{ white-space: nowrap; display: inline-flex; align-items: center; justify-content: center; gap: {T.SP_2};
  min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4}; border-radius: 12px; border: 0;
  font: 800 .9rem {T.FONT_HEADLINE}; cursor: pointer; text-decoration: none; }}
.{P}t-koral {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; box-shadow: 0 3px 0 {T.PG_KORAL_TEPI}; }}
.{P}t-koral:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
.{P}t-teal {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}t-garis {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: 1.5px solid {T.AKSEN_TEAL_TUA}; }}
.{P}t-amber {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; box-shadow: 0 3px 0 {T.PG_AMBER_TEPI}; }}
.{P}t-kecil {{ min-height: 36px; padding: 0 {T.SP_3}; font-size: .8rem; }}
.{P}t:disabled {{ opacity: .45; cursor: not-allowed; box-shadow: none; }}
.{P}lebar {{ width: 100%; }}
.{P}sub {{ font-size: .84rem; color: {T.TEKS_VARIAN}; }}
.{P}kecil-label {{ font: 700 .72rem {T.FONT_HEADLINE}; letter-spacing: .06em; text-transform: uppercase;
  color: {T.PG_SUBTLE}; }}
.{P}kode {{ font: 700 .76rem {T.FONT_MONO}; background: {T.ANAK_NETRAL_LATAR}; color: {T.TEKS_JUDUL};
  padding: 2px 6px; border-radius: 6px; white-space: nowrap; }}
.{P}lnk {{ font: 800 .82rem {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; text-decoration: none;
  background: none; border: 0; cursor: pointer; min-height: 36px; padding: 0 {T.SP_1}; }}
.{P}lnk-nama {{ font: 800 .9rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; background: none; border: 0;
  padding: 0; cursor: pointer; text-align: left; text-decoration: underline;
  text-decoration-color: {T.ANAK_BORDER}; text-underline-offset: 3px; }}
.{P}lnk-nama:hover {{ color: {T.AKSEN_TEAL_TUA}; text-decoration-color: {T.AKSEN_TEAL_TUA}; }}

/* Bilah atas: cari + lonceng. */
.{P}atas-isi {{ display: flex; align-items: center; gap: 10px; }}
.{P}cari-g {{ position: relative; flex: 1; max-width: 440px; }}
.{P}cari-g input {{ width: 100%; min-height: 42px; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 12px; padding: 0 {T.SP_3} 0 38px; font: 600 .9rem {T.FONT_BODY};
  color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; }}
.{P}cari-g input::placeholder {{ color: {T.PG_PLACEHOLDER}; font-weight: 400; }}
.{P}cari-g svg {{ position: absolute; left: 12px; top: 12px; color: {T.PG_SUBTLE}; }}
.{P}hasil-cari {{ position: absolute; left: 0; right: 0; top: 46px; z-index: 20; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 14px; box-shadow: {T.PG_BAYANGAN_CARI};
  padding: {T.SP_1}; list-style: none; margin: 0; max-height: 320px; overflow: auto; }}
.{P}hasil-cari li button {{ display: grid; grid-template-columns: 32px 1fr auto; gap: 10px; align-items: center;
  width: 100%; text-align: left; background: none; border: 0; border-radius: 10px; padding: {T.SP_2};
  cursor: pointer; font: inherit; color: inherit; }}
.{P}hasil-cari li button:hover, .{P}hasil-cari li button:focus-visible {{ background: {T.ANAK_AKSEN_LATAR}; }}
.{P}hasil-cari .{P}av {{ width: 32px; height: 32px; font-size: .8rem; }}
.{P}hasil-cari b {{ display: block; font: 800 .88rem {T.FONT_HEADLINE}; }}
.{P}hasil-cari small {{ font-size: .74rem; color: {T.PG_SUBTLE}; }}
.{P}hasil-cari .{P}kosong {{ padding: 10px; font-size: .84rem; color: {T.PG_SUBTLE}; }}
.{P}lonceng {{ position: relative; margin-left: auto; width: 42px; height: 42px; border-radius: 12px;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU}; display: grid;
  place-items: center; cursor: pointer; color: {T.TEKS_JUDUL}; text-decoration: none; }}
.{P}lonceng .{P}badge {{ position: absolute; top: -6px; right: -6px; margin: 0; min-width: 20px; height: 20px;
  font-size: .66rem; padding: 0 5px; }}
.{P}sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
/* Hasil cari disuntik skrip berhash existing (class tetap `pg-cari-item`). */
.pg-cari-item {{ display: grid; grid-template-columns: 32px 1fr auto; gap: 10px; align-items: center;
  width: 100%; text-align: left; background: none; border: 0; border-radius: 10px; padding: {T.SP_2};
  cursor: pointer; font: inherit; color: inherit; text-decoration: none; }}
.pg-cari-item:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.pg-cari-item strong {{ display: block; font: 800 .88rem {T.FONT_HEADLINE}; }}
.pg-cari-item span {{ font-size: .74rem; color: {T.PG_SUBTLE}; }}

/* Beranda. */
.{P}ring5 {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }}
.{P}ring5 button, .{P}ring5 div {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 16px; padding: {T.SP_3} {T.SP_3}; text-align: left; font: inherit; color: inherit; cursor: pointer; }}
.{P}ring5 b {{ display: block; font: 800 1.5rem {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}ring5 span {{ font-size: .78rem; color: {T.TEKS_VARIAN}; }}
.{P}ring5 .{P}aksen {{ border-color: {T.AKSEN_MURID_AMBER}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.{P}jadwal {{ display: flex; flex-direction: column; gap: 10px; }}
.{P}sesi {{ display: grid; grid-template-columns: 64px 1fr auto; gap: {T.SP_3}; align-items: center;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 16px; padding: {T.SP_3} {T.SP_3};
  background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.{P}sesi.kini {{ border: 2px solid {T.AKSEN_MURID_AMBER}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.{P}jam {{ text-align: center; font: 800 1.15rem {T.FONT_HEADLINE}; line-height: 1.1; }}
.{P}jam small {{ display: block; font: 600 .7rem {T.FONT_BODY}; color: {T.PG_SUBTLE}; }}
.{P}sesi b {{ display: block; font: 800 .98rem {T.FONT_HEADLINE}; }}
.{P}sesi .{P}sub {{ display: block; }}
.{P}sesi .{P}aksi {{ display: flex; flex-direction: column; gap: {T.SP_2}; align-items: stretch; }}
.{P}tindak {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }}
.{P}tindak li {{ display: grid; grid-template-columns: 32px 1fr auto; gap: 10px; align-items: center;
  padding: 10px 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.{P}tindak li:first-child {{ border-top: 0; }}
.{P}tindak .{P}ik-ubin {{ width: 32px; height: 32px; border-radius: 10px; display: grid; place-items: center; }}
.{P}ik-koral {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.{P}ik-teal {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}ik-amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}tindak b {{ display: block; font: 700 .9rem {T.FONT_HEADLINE}; }}
.{P}tindak small {{ font-size: .78rem; color: {T.PG_SUBTLE}; }}
.{P}ganti-k {{ border: 2px dashed {T.AKSEN_MURID_AMBER}; background: {T.ANAK_PERHATIAN_LATAR};
  border-radius: 16px; padding: {T.SP_3}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}ganti-k.ok {{ border-style: solid; border-color: {T.PG_HIJAU_BORDER}; background: {T.ANAK_BAIK_LATAR}; }}
.{P}ganti-k.tolak {{ border-style: solid; border-color: {T.ANAK_BORDER}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.{P}ganti-k .{P}atas {{ display: flex; justify-content: space-between; gap: {T.SP_2};
  align-items: flex-start; flex-wrap: wrap; }}
.{P}ganti-k b {{ font-family: {T.FONT_HEADLINE}; }}
.{P}ganti-k dl {{ display: grid; grid-template-columns: auto 1fr; gap: 3px 12px; margin: 0; font-size: .84rem; }}
.{P}ganti-k dt {{ color: {T.PG_SUBTLE}; }}
.{P}ganti-k dd {{ margin: 0; font-weight: 600; }}
.{P}ganti-k .{P}aksi {{ display: flex; gap: {T.SP_2}; flex-wrap: wrap; }}
.{P}alur-st {{ display: flex; gap: {T.SP_1}; flex-wrap: wrap; font: 700 .7rem {T.FONT_HEADLINE};
  color: {T.PG_SUBTLE}; }}
.{P}alur-st span {{ padding: 2px 8px; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.{P}alur-st span.on {{ background: {T.TEKS_JUDUL}; border-color: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}notif {{ list-style: none; margin: 0; padding: 0; }}
.{P}notif li {{ display: grid; grid-template-columns: 10px 1fr; gap: 10px; padding: 9px 0;
  border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; font-size: .86rem; }}
.{P}notif li:first-child {{ border-top: 0; }}
.{P}notif li i {{ width: 8px; height: 8px; border-radius: {T.RADIUS_BULAT}; background: {T.AKSEN_KORAL_TUA};
  margin-top: 7px; }}
.{P}notif li.lama i {{ background: {T.ANAK_NETRAL_LATAR}; }}
.{P}notif small {{ display: block; font-size: .74rem; color: {T.PG_SUBTLE}; }}
.{P}ubin {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
.{P}ubin div {{ background: {T.ANAK_LATAR_KARTU_HALUS}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 14px; padding: 10px 12px; }}
.{P}ubin b {{ display: block; font: 800 1.4rem {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}ubin span {{ font-size: .76rem; color: {T.TEKS_VARIAN}; }}

/* Saring & tabel. */
.{P}alat {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.{P}fchip {{ display: inline-flex; align-items: center; min-height: 36px; padding: 0 12px; border-radius: {T.RADIUS_PIL};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU};
  font: 700 .8rem {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; cursor: pointer; text-decoration: none; }}
.{P}fchip[aria-pressed="true"] {{ background: {T.TEKS_JUDUL}; border-color: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}fchip .{P}n {{ opacity: .7; margin-left: {T.SP_1}; }}
select.pilih, input.isian {{ min-height: 38px; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 10px; padding: 0 10px; font: 600 .84rem {T.FONT_BODY}; color: {T.TEKS_JUDUL};
  background: {T.LATAR_KARTU}; }}
.{P}tabel-wrap {{ overflow-x: auto; }}
table.{P}tb {{ width: 100%; border-collapse: collapse; font-size: .86rem; min-width: 820px; }}
table.{P}tb th {{ font: 700 .72rem {T.FONT_HEADLINE}; letter-spacing: .04em; text-transform: uppercase;
  color: {T.PG_SUBTLE}; text-align: left; padding: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  white-space: nowrap; }}
table.{P}tb th button {{ font: inherit; color: inherit; background: none; border: 0; cursor: pointer;
  padding: 0; letter-spacing: inherit; text-transform: inherit; }}
table.{P}tb td {{ padding: 10px 8px; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; vertical-align: middle; }}
table.{P}tb td small {{ display: block; font-size: .74rem; color: {T.PG_SUBTLE}; }}
table.{P}tb tr.sorot td {{ background: {T.ANAK_PERHATIAN_LATAR}; }}
.{P}nm {{ display: flex; align-items: center; gap: {T.SP_2}; }}
.{P}nm .{P}av {{ width: 32px; height: 32px; font-size: .8rem; }}
.{P}mbar {{ display: flex; align-items: center; gap: {T.SP_2}; font: 700 .8rem {T.FONT_HEADLINE};
  font-variant-numeric: tabular-nums; }}
.{P}mbar span {{ flex: 1; height: 8px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR};
  overflow: hidden; min-width: 60px; }}
.{P}mbar span i {{ display: block; height: 100%; background: {T.AKSEN_MURID_UTAMA}; }}
.{P}paging {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
  margin-top: {T.SP_3}; font-size: .82rem; color: {T.PG_SUBTLE}; }}
.{P}paging .{P}tombol {{ display: flex; gap: {T.SP_1}; }}
.{P}paging button {{ min-width: 34px; min-height: 34px; border-radius: 9px;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU};
  font: 700 .8rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; cursor: pointer; }}
.{P}paging button[aria-current="page"] {{ background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH};
  border-color: {T.TEKS_JUDUL}; }}
.{P}paging button:disabled {{ opacity: .4; cursor: default; }}

/* Jadwal mengajar. */
.{P}kal-atas {{ display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; align-items: center; }}
.{P}nav-mg {{ display: flex; align-items: center; gap: {T.SP_1}; font: 800 .95rem {T.FONT_HEADLINE}; }}
.{P}nav-mg > a:not(.{P}fchip) {{ width: 36px; height: 36px; border-radius: 10px; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  background: {T.LATAR_KARTU}; display: inline-grid; place-items: center; text-decoration: none;
  font: 800 1rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}nav-mg > a:not(.{P}fchip):hover {{ border-color: {T.AKSEN_TEAL_TUA}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}nav-mg button {{ width: 36px; height: 36px; border-radius: 10px; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  background: {T.LATAR_KARTU}; cursor: pointer; font: 800 1rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}nav-mg button:disabled {{ opacity: .35; cursor: default; }}
.{P}grid-kal {{ display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: {T.SP_4}; align-items: start; }}
.{P}grid-kal.{P}tunggal {{ grid-template-columns: minmax(0, 1fr); }}
.{P}kal {{ display: grid; grid-template-columns: 52px repeat(7, minmax(0, 1fr)); gap: 3px; font-size: .74rem; }}
.{P}kal .{P}hd {{ font: 700 .74rem {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; text-align: center;
  padding: {T.SP_1} 2px; border-radius: 8px; }}
.{P}kal .{P}hd b {{ display: block; font-size: 1rem; color: {T.TEKS_JUDUL}; }}
.{P}kal .{P}hd.ini {{ background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}kal .{P}hd.ini b {{ color: {T.TEKS_PUTIH}; }}
.{P}kal .{P}jm {{ font: 700 .72rem {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; text-align: right;
  padding: {T.SP_1} {T.SP_1} 0 0; font-variant-numeric: tabular-nums; }}
.{P}kal .{P}sel {{ min-height: 44px; border-radius: 8px; background: {T.PG_SEL_KALENDER}; }}
.{P}kal .{P}putus {{ grid-column: 1/-1; text-align: center; font-size: .7rem; color: {T.PG_SUBTLE};
  padding: 2px 0; border-top: {T.TEBAL_GARIS} dashed {T.ANAK_BORDER};
  border-bottom: {T.TEBAL_GARIS} dashed {T.ANAK_BORDER}; }}
.{P}blok {{ width: 100%; height: 100%; min-height: 44px; border-radius: 8px; border: 0; padding: {T.SP_1} {T.SP_1};
  text-align: left; font: 700 .72rem/1.2 {T.FONT_HEADLINE}; cursor: pointer; overflow: hidden;
  display: flex; flex-direction: column; justify-content: center; text-decoration: none; }}
.{P}blok small {{ font: 600 .64rem {T.FONT_BODY}; opacity: .85; white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }}
.{P}blok span {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.{P}b-private {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}b-mini {{ background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}b-ganti {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; }}
.{P}b-ganti.tawar {{ background: {T.LATAR_KARTU}; border: 2px dashed {T.AKSEN_MURID_AMBER}; }}
.{P}b-ulang {{ background: {T.BAYAR_CHIP_BIRU_LATAR}; color: {T.BAYAR_CHIP_BIRU_TEKS};
  border: 2px solid {T.PG_BIRU_BORDER}; }}
.{P}b-batal {{ background: repeating-linear-gradient(135deg, {T.ANAK_ABU_HANGAT} 0 5px, {T.LATAR_KARTU} 5px 10px);
  color: {T.PG_SUBTLE}; text-decoration: line-through; }}
/* Sudah lewat: lapisan terang di atas latar (inset shadow di bawah konten), bukan opacity, agar label
   "Laporan belum" tetap terang. */
.{P}blok.selesai {{ box-shadow: inset 0 0 0 100vmax color-mix(in srgb, {T.LATAR_KARTU} 50%, transparent); }}
.{P}blok.selesai > span, .{P}blok.selesai > small {{ opacity: .8; }}
.{P}blok.kini {{ box-shadow: 0 0 0 3px {T.AKSEN_MURID_AMBER}; }}
.{P}blok.lapor::after {{ content: "Laporan belum"; display: block; font: 700 .6rem {T.FONT_HEADLINE};
  color: {T.TEKS_PUTIH}; background: {T.AKSEN_KORAL_TUA}; border-radius: 4px; padding: 0 4px;
  margin-top: 2px; align-self: flex-start; }}
.{P}blok[aria-pressed="true"] {{ outline: 3px solid {T.AKSEN_KORAL_TUA}; outline-offset: 1px; }}
.{P}leg-k {{ display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: .76rem; color: {T.TEKS_VARIAN}; margin-top: 10px; }}
.{P}leg-k span {{ display: inline-flex; align-items: center; gap: {T.SP_1}; }}
.{P}leg-k i {{ width: 14px; height: 14px; border-radius: 4px; display: inline-block; }}
.{P}leg-k i.{P}selesai {{ background: {T.TEKS_JUDUL};
  box-shadow: inset 0 0 0 100vmax color-mix(in srgb, {T.LATAR_KARTU} 50%, transparent); }}
.{P}agenda {{ display: none; flex-direction: column; gap: {T.SP_2}; }}
.{P}hari-pil {{ display: flex; gap: {T.SP_1}; overflow-x: auto; padding-bottom: {T.SP_1}; }}
.{P}hari-pil button {{ min-width: 46px; min-height: 52px; border-radius: 12px;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU};
  font: 700 .72rem {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; cursor: pointer;
  display: flex; flex-direction: column; align-items: center; justify-content: center; }}
.{P}hari-pil button b {{ font-size: 1rem; color: {T.TEKS_JUDUL}; }}
.{P}hari-pil button[aria-pressed="true"] {{ background: {T.TEKS_JUDUL}; border-color: {T.TEKS_JUDUL};
  color: {T.TEKS_PUTIH}; }}
.{P}hari-pil button[aria-pressed="true"] b {{ color: {T.TEKS_PUTIH}; }}
.{P}ag-item {{ display: grid; grid-template-columns: 52px 1fr; gap: 10px; align-items: stretch; }}
.{P}ag-item .{P}jm2 {{ font: 800 .9rem {T.FONT_HEADLINE}; padding-top: 10px; text-align: right; }}
.{P}ag-item .{P}blok {{ min-height: 52px; font-size: .82rem; }}
.{P}ag-item .{P}blok small {{ font-size: .72rem; }}
.{P}bulan {{ display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: {T.SP_1}; }}
.{P}bulan .{P}hd {{ font: 700 .72rem {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; text-align: center; padding: {T.SP_1}; }}
.{P}bulan a {{ text-decoration: none; min-height: 72px; border-radius: 10px; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  background: {T.LATAR_KARTU}; text-align: left; padding: {T.SP_1}; cursor: pointer; font: inherit;
  color: inherit; display: flex; flex-direction: column; gap: 3px; }}
.{P}bulan a b {{ font: 800 .86rem {T.FONT_HEADLINE}; }}
.{P}bulan a small {{ font-size: .7rem; color: {T.PG_SUBTLE}; }}
.{P}bulan a.ini {{ border: 2px solid {T.TEKS_JUDUL}; }}
.{P}bulan a .{P}libur {{ color: {T.AKSEN_KORAL_TUA}; font-weight: 700; }}
.{P}bulan a.kosong {{ background: transparent; border-style: dashed; }}
.{P}bulan .{P}titik {{ display: flex; gap: 3px; flex-wrap: wrap; }}
.{P}bulan .{P}titik i {{ width: 8px; height: 8px; border-radius: {T.RADIUS_BULAT}; }}
.{P}detail-s {{ position: sticky; top: 12px; display: flex; flex-direction: column; gap: 10px; }}
.{P}detail-s dl {{ display: grid; grid-template-columns: auto 1fr; gap: 5px 12px; margin: 0; font-size: .84rem; }}
.{P}detail-s dt {{ color: {T.PG_SUBTLE}; }}
.{P}detail-s dd {{ margin: 0; font-weight: 600; text-align: right; }}
.{P}detail-s .{P}blokinfo {{ background: {T.ANAK_LATAR_KARTU_HALUS}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 12px; padding: 10px 12px; font-size: .84rem; }}
.{P}detail-s .{P}blokinfo b {{ font-family: {T.FONT_HEADLINE}; }}
.{P}terbatas {{ display: flex; gap: {T.SP_2}; align-items: flex-start; background: {T.ANAK_PERHATIAN_LATAR};
  border: {T.TEBAL_GARIS} solid {T.LAPORAN_V3_HERO_TEPI}; border-radius: 12px; padding: 10px 12px;
  font-size: .8rem; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}terbatas b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}

/* Murid private & profil. */
.{P}kepala-m {{ display: grid; grid-template-columns: 56px 1fr auto; gap: {T.SP_3}; align-items: center; }}
.{P}kepala-m .{P}av {{ width: 56px; height: 56px; font-size: 1.3rem; }}
.{P}kepala-m h2 {{ font-size: 1.4rem; display: flex; gap: {T.SP_2}; align-items: center; flex-wrap: wrap; }}
.{P}kepala-m .{P}aksi {{ display: flex; gap: {T.SP_2}; flex-wrap: wrap; }}
.{P}ring4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
.{P}ring4 div {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 14px; padding: 10px 12px; }}
.{P}ring4 b {{ display: block; font: 800 1.25rem {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}ring4 span {{ font-size: .76rem; color: {T.TEKS_VARIAN}; }}
.{P}tab-bar {{ display: flex; gap: {T.SP_1}; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; overflow-x: auto; }}
.{P}tab-bar a, .{P}tab-bar button {{ min-height: {T.TARGET_SENTUH}; padding: 0 14px; border: 0; background: none;
  font: 700 .88rem {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; cursor: pointer; white-space: nowrap;
  text-decoration: none; border-bottom: 3px solid transparent; }}
.{P}tab-bar a[aria-current="page"], .{P}tab-bar button[aria-selected="true"] {{ color: {T.AKSEN_TEAL_TUA};
  border-bottom-color: {T.AKSEN_TEAL_TUA}; }}
.{P}bar-m {{ display: grid; grid-template-columns: minmax(110px, 1fr) 2fr 70px; gap: 10px; align-items: center;
  padding: 7px 0; font-size: .88rem; }}
.{P}bar-m .{P}bar {{ height: 10px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR};
  overflow: hidden; position: relative; }}
.{P}bar-m .{P}bar i {{ display: block; height: 100%; border-radius: {T.RADIUS_PIL}; }}
.{P}bar-m .{P}bar u {{ position: absolute; top: -2px; bottom: -2px; width: 2px; background: {T.TEKS_JUDUL}; opacity: .5; }}
.{P}bar-m .{P}n {{ font: 800 .8rem {T.FONT_HEADLINE}; text-align: right; font-variant-numeric: tabular-nums; }}
.{P}bar-m .{P}n small {{ font-weight: 600; color: {T.PG_SUBTLE}; }}
.{P}chip-list {{ display: flex; flex-wrap: wrap; gap: {T.SP_1}; }}
.{P}titik8 {{ display: grid; grid-template-columns: repeat(8, 1fr); gap: {T.SP_1}; text-align: center; }}
.{P}titik8 div {{ display: flex; flex-direction: column; align-items: center; gap: 3px;
  font: 700 .68rem {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; }}
.{P}titik8 .{P}o {{ width: 28px; height: 28px; border-radius: {T.RADIUS_BULAT}; display: grid; place-items: center;
  font: 800 .72rem {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_TEKS_REDUP}; }}
.{P}titik8 .h .{P}o {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}titik8 .a .{P}o {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.{P}titik8 .k2 .{P}o {{ background: {T.LATAR_KARTU}; border: 2px dashed {T.AKSEN_TEAL_TUA};
  color: {T.AKSEN_TEAL_TUA}; }}
.{P}riw {{ list-style: none; margin: 0; padding: 0; }}
.{P}riw li {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2};
  padding: {T.SP_2} 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; font-size: .88rem; }}
.{P}riw li:first-child {{ border-top: 0; }}
.{P}riw small {{ display: block; font-size: .74rem; color: {T.PG_SUBTLE}; }}
.{P}saklar {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH}; }}
.{P}saklar b {{ display: block; font: 700 .9rem {T.FONT_HEADLINE}; }}
.{P}saklar small {{ font-size: .78rem; color: {T.PG_SUBTLE}; }}
.{P}sw {{ position: relative; width: 48px; height: 28px; border-radius: {T.RADIUS_PIL}; border: 0;
  background: {T.ANAK_NETRAL_LATAR}; cursor: pointer; flex: none; }}
.{P}sw::after {{ content: ""; position: absolute; top: 3px; left: 3px; width: 22px; height: 22px;
  border-radius: {T.RADIUS_BULAT}; background: {T.LATAR_KARTU}; box-shadow: {T.BAYANGAN_NOMOR};
  transition: left .15s; }}
.{P}sw[aria-checked="true"] {{ background: {T.AKSEN_TEAL_TUA}; }}
.{P}sw[aria-checked="true"]::after {{ left: 23px; }}
.{P}urut {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}urut li {{ display: grid; grid-template-columns: 26px 1fr auto; gap: 10px; align-items: center; font-size: .9rem; }}
.{P}urut .{P}n {{ width: 24px; height: 24px; border-radius: {T.RADIUS_BULAT}; display: grid; place-items: center;
  font: 800 .72rem {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_TEKS_REDUP}; }}
.{P}urut li.aktif .{P}n {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}urut li.aktif {{ font-weight: 700; }}
.{P}data-p {{ display: grid; grid-template-columns: minmax(130px, auto) 1fr; gap: {T.SP_2} {T.SP_4};
  margin: 0; font-size: .88rem; }}
.{P}data-p dt {{ color: {T.PG_SUBTLE}; }}
.{P}data-p dd {{ margin: 0; font-weight: 600; }}
.{P}handover {{ border: 1.5px solid {T.AKSEN_TEAL_TUA}; background: {T.ANAK_AKSEN_LATAR};
  border-radius: 16px; padding: {T.SP_3} {T.SP_4}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}handover h3 {{ font-size: 1rem; display: flex; gap: {T.SP_2}; align-items: center; flex-wrap: wrap; }}
.{P}handover dl {{ display: grid; grid-template-columns: minmax(120px, auto) 1fr; gap: 6px 14px;
  margin: 0; font-size: .86rem; }}
.{P}handover dt {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.{P}handover dd {{ margin: 0; }}
.{P}kunci-i {{ display: flex; gap: {T.SP_2}; align-items: flex-start; font-size: .8rem; color: {T.PG_SUBTLE}; }}

/* Laporan sesi. */
.{P}form-sesi {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
.{P}lbl {{ display: block; font: 800 .9rem {T.FONT_HEADLINE}; margin-bottom: {T.SP_1}; }}
.{P}pil-grup {{ display: flex; flex-wrap: wrap; gap: {T.SP_1}; }}
.{P}pil {{ min-height: {T.TARGET_SENTUH}; padding: 0 14px; border-radius: 12px;
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; background: {T.LATAR_KARTU};
  font: 700 .86rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; cursor: pointer; }}
.{P}pil[aria-pressed="true"] {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA};
  color: {T.TEKS_PUTIH}; }}
.{P}pil.izin[aria-pressed="true"] {{ background: {T.AKSEN_MURID_AMBER};
  border-color: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; }}
.{P}pil.absen[aria-pressed="true"] {{ background: {T.AKSEN_KORAL_TUA}; border-color: {T.AKSEN_KORAL_TUA}; }}
.{P}pil[disabled] {{ opacity: .55; cursor: not-allowed; }}
.{P}pil-r {{ display: inline-flex; align-items: center; position: relative; }}
.{P}pil-r input {{ position: absolute; opacity: 0; width: 1px; height: 1px; }}
.{P}pil-r:has(input:checked) {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}form-t .{P}pil-r {{ display: inline-flex; flex-direction: row; font: 700 .86rem {T.FONT_HEADLINE}; }}
.{P}form-t .{P}pil-r input {{ position: absolute; opacity: 0; width: 1px; height: 1px; min-height: 0; padding: 0; }}
.{P}pil-r:focus-within {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.{P}form-t .{P}pil-r:has(input:checked) small {{ color: {T.TEKS_PUTIH}; }}
.{P}chip-bungkus {{ white-space: normal; }}
.{P}catatan {{ width: 100%; min-height: 96px; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 12px; padding: 10px 12px; font: 400 .92rem/1.5 {T.FONT_BODY};
  color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; resize: vertical; }}
.{P}bantu {{ font-size: .76rem; color: {T.PG_SUBTLE}; margin-top: {T.SP_1}; }}
.{P}bantu a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.{P}set-soal {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}set {{ display: grid; grid-template-columns: 20px 1fr auto; gap: 10px; align-items: center; text-align: left;
  width: 100%; background: {T.LATAR_KARTU}; border: 1.5px solid {T.ANAK_BORDER}; border-radius: 14px;
  padding: 10px 12px; font: inherit; color: inherit; cursor: pointer; }}
.{P}set .{P}bulat {{ width: 18px; height: 18px; border-radius: {T.RADIUS_BULAT};
  border: 2px solid {T.BORDER_KONTROL}; }}
.{P}set[aria-pressed="true"] {{ border: 2px solid {T.AKSEN_TEAL_TUA}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.{P}set[aria-pressed="true"] .{P}bulat {{ border: 5px solid {T.AKSEN_TEAL_TUA}; }}
.{P}set b {{ display: block; font: 800 .9rem {T.FONT_HEADLINE}; }}
.{P}set small {{ font-size: .76rem; color: {T.TEKS_VARIAN}; }}
.{P}pratinjau-ortu {{ background: {T.ANAK_LATAR_KARTU_HALUS}; border: {T.TEBAL_GARIS} dashed {T.BORDER_KONTROL};
  border-radius: 14px; padding: {T.SP_3}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}pratinjau-ortu blockquote {{ margin: 0; border-left: 3px solid {T.AKSEN_MURID_UTAMA};
  padding-left: 10px; font-size: .88rem; }}
.{P}baris-aksi {{ display: flex; flex-wrap: wrap; gap: 10px; justify-content: flex-end; }}
table.{P}tb.{P}tb-sesi {{ min-width: 0; }}
table.{P}tb.{P}murid-hp {{ min-width: 760px; }}
table.{P}tb.{P}tugas-hp {{ min-width: 760px; }}
table.{P}tb th a {{ color: inherit; text-decoration: none; }}
table.{P}tb th a[aria-sort], table.{P}tb th a:hover {{ color: {T.AKSEN_TEAL_TUA}; }}
.{P}pratinjau {{ margin-top: {T.SP_3}; padding: {T.SP_3}; border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.{P}pratinjau-blok ol {{ padding-left: {T.SP_4}; margin: {T.SP_2} 0; }}
.{P}soal-pratinjau {{ padding: {T.SP_2} 0; border-bottom: 1px solid {T.ANAK_BORDER}; }}
.{P}soal-pratinjau .{P}kunci {{ margin: {T.SP_1} 0 0; color: {T.AKSEN_TEAL_TUA}; }}
.{P}perkembangan {{ list-style: none; padding: 0; margin: 0 0 {T.SP_2}; }}
.{P}perkembangan li {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; padding: {T.SP_1} 0; border-bottom: 1px solid {T.ANAK_BORDER}; }}
.{P}aksi-sesi {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; margin-top: {T.SP_2}; }}
.{P}aksi-sesi .{P}bagi {{ display: inline; margin: 0; }}
.{P}aksi-sesi details {{ display: inline-block; }}
.{P}aksi-sesi summary {{ list-style: none; cursor: pointer; }}
.{P}aksi-sesi summary::-webkit-details-marker {{ display: none; }}
.{P}laci-isi {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_2}; margin-top: {T.SP_2}; }}
.{P}laci-isi p {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; }}
.{P}skor {{ font: 800 .9rem {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}berlaku, .{P}bukti {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.{P}antre {{ list-style: none; margin: 0; padding: 0; }}
.{P}antre li {{ display: grid; grid-template-columns: 36px 1fr auto; gap: 10px; align-items: center;
  padding: 9px 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; font-size: .86rem; }}
.{P}antre li:first-child {{ border-top: 0; }}
.{P}antre li > p:only-child, .{P}tindak li > p:only-child {{ grid-column: 1 / -1; margin: 0; }}
.{P}antre .{P}av {{ width: 36px; height: 36px; font-size: .85rem; }}
.{P}antre li.aktif {{ background: {T.ANAK_AKSEN_LATAR}; margin: 0 -10px; padding: 9px 10px;
  border-radius: 12px; border-top-color: transparent; }}
.{P}antre small {{ display: block; font-size: .74rem; color: {T.PG_SUBTLE}; }}
.{P}antre li.{P}tanpa-av {{ grid-template-columns: 1fr auto; }}
.{P}kepala-m.{P}tanpa-av {{ grid-template-columns: 1fr auto; }}

/* Form laporan pertemuan (markup v1 guru_pertemuan_pages) di shell v2. */
.{P}form-sesi form {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}form-sesi label:not(.pertemuan-pilihan-st):not(.pil) {{ display: block; font-weight: 800; font-family: {T.FONT_HEADLINE};
  margin-top: {T.SP_2}; }}
.{P}form-sesi select, .{P}form-sesi textarea {{ width: 100%; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 12px; padding: 10px 12px; font: inherit; color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; }}
.{P}form-sesi select {{ min-height: {T.TARGET_SENTUH}; }}
.{P}form-sesi textarea {{ min-height: 84px; resize: vertical; line-height: 1.5; }}
.{P}form-sesi .pertemuan-meta-st, .{P}pratinjau-ortu .pertemuan-meta-st {{ margin: 0; font-size: {T.UKURAN_TEKS_META}; color: {T.PG_SUBTLE}; }}
.{P}form-sesi fieldset {{ margin: {T.SP_2} 0 0; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 14px;
  padding: 12px 14px; display: flex; flex-direction: column; gap: {T.SP_2}; min-width: 0; }}
.{P}form-sesi legend {{ padding: 0 6px; font-weight: 800; font-family: {T.FONT_HEADLINE}; }}
.{P}form-sesi .pertemuan-status-st, .{P}form-sesi .pil-daftar {{ display: flex; flex-wrap: wrap; gap: {T.SP_1}; }}
.{P}form-sesi .pertemuan-topik-st {{ border: 0; padding: 0; }}
.{P}form-sesi .pertemuan-topik-st > legend {{ padding: 0; margin-bottom: {T.SP_1}; }}
.{P}form-sesi .pertemuan-pilihan-st, .{P}form-sesi label.pil {{ position: relative; display: inline-flex; align-items: center;
  min-height: {T.TARGET_SENTUH}; padding: 0 14px; border-radius: 12px; cursor: pointer;
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; background: {T.LATAR_KARTU}; font-weight: 700;
  font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}form-sesi .pertemuan-pilihan-st input, .{P}form-sesi label.pil input {{ position: absolute; opacity: 0; width: 1px; height: 1px; }}
.{P}form-sesi .pertemuan-pilihan-st:has(input:checked), .{P}form-sesi label.pil:has(input:checked) {{ background: {T.AKSEN_TEAL_TUA};
  border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}form-sesi .pertemuan-pilihan-st:has(input[value="izin"]:checked) {{ background: {T.AKSEN_MURID_AMBER};
  border-color: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; }}
.{P}form-sesi .pertemuan-pilihan-st:has(input[value="tidak_hadir"]:checked) {{ background: {T.AKSEN_KORAL_TUA};
  border-color: {T.AKSEN_KORAL_TUA}; }}
.{P}form-sesi label.pil > input + .pil-isi {{ padding: 0; min-height: 0; border: 0; box-shadow: none; outline: 0;
  background: none; color: inherit; }}
.{P}form-sesi .pertemuan-pilihan-st:focus-within, .{P}form-sesi label.pil:focus-within {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.{P}form-sesi .pertemuan-tugas-st {{ margin-top: {T.SP_2}; padding-top: {T.SP_3};
  border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.{P}form-sesi .pertemuan-tugas-judul-st {{ margin: 0; }}
.{P}form-sesi .pertemuan-tautan-st {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.{P}form-sesi .pertemuan-aksi-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin-top: {T.SP_2}; }}
.{P}form-sesi .pertemuan-aksi-st button {{ min-height: {T.TARGET_SENTUH}; padding: 0 18px; border-radius: 12px;
  font-weight: 800; font-family: {T.FONT_HEADLINE}; cursor: pointer; border: 1.5px solid {T.AKSEN_TEAL_TUA}; }}
.{P}form-sesi .pertemuan-tombol-lunak-st {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}form-sesi .pertemuan-tombol-st {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}

/* Periksa tugas. */
.{P}soal-list, .{P}soal-list form {{ display: flex; flex-direction: column; gap: 10px; }}
.{P}soal {{ display: grid; grid-template-columns: 34px 1fr 150px; gap: {T.SP_3}; align-items: start;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 16px; padding: {T.SP_3}; background: {T.LATAR_KARTU}; }}
.{P}soal.salah {{ border-color: {T.LAPORAN_V3_BATANG_SALAH}; background: {T.PG_SOAL_SALAH_LATAR}; }}
.{P}no-s {{ width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  font: 800 .9rem {T.FONT_HEADLINE}; background: {T.ANAK_BAIK_LATAR}; color: {T.TEKS_TERSIMPAN}; }}
.{P}soal.salah .{P}no-s {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.{P}soal .{P}tanya {{ font: 700 .92rem {T.FONT_HEADLINE}; }}
.{P}jwb {{ display: flex; flex-wrap: wrap; gap: {T.SP_1}; align-items: center; margin-top: {T.SP_1};
  font-size: .84rem; color: {T.TEKS_VARIAN}; }}
.{P}jwb code {{ font: 700 .86rem {T.FONT_MONO}; background: {T.LATAR_MURID}; padding: 1px 6px;
  border-radius: 6px; color: {T.TEKS_JUDUL}; }}
.{P}coretan {{ margin: 0; overflow: hidden; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 12px;
  background: {T.ANAK_LATAR_KARTU_HALUS}; height: 96px; display: grid; place-items: center; position: relative; }}
.{P}coretan.kertas {{ background: repeating-linear-gradient({T.LATAR_KARTU} 0 11px, {T.PG_KERTAS_CORET} 11px 12px); }}
.{P}coretan small {{ position: absolute; left: 6px; bottom: 4px; font: 700 .64rem {T.FONT_HEADLINE};
  color: {T.PG_SUBTLE}; background: {T.LATAR_BENING_PUTIH}; padding: 0 4px; border-radius: 4px; }}
.{P}coretan.kosong {{ color: {T.PG_SUBTLE}; font-size: .74rem; }}
.{P}coretan a {{ position: absolute; inset: 0; }}
.{P}coretan img {{ display: block; width: 100%; height: 100%; object-fit: contain; }}
.{P}foto-kertas {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: {T.SP_3}; }}
.{P}cek-bahas {{ display: flex; align-items: center; gap: {T.SP_2}; margin-top: {T.SP_2};
  font: 700 .82rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; min-height: 36px; cursor: pointer; }}
.{P}cek-bahas input {{ width: 20px; height: 20px; accent-color: {T.AKSEN_TEAL_TUA}; }}
.{P}kom {{ margin-top: {T.SP_1}; width: 100%; min-height: 40px; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 10px; padding: 8px 10px; font: 400 .84rem {T.FONT_BODY}; background: {T.LATAR_KARTU}; }}
.{P}ring-periksa {{ display: grid; grid-template-columns: auto 1fr; gap: {T.SP_3}; align-items: center; }}
.{P}skor-b {{ font: 800 2rem {T.FONT_HEADLINE}; }}

/* Buat tugas. */
.{P}form-t {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 14px; }}
.{P}form-t label, .{P}form-t .{P}f {{ display: flex; flex-direction: column; gap: {T.SP_1};
  font: 800 .84rem {T.FONT_HEADLINE}; }}
.{P}form-t select, .{P}form-t input {{ min-height: 42px; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 10px; padding: 0 10px; font: 600 .88rem {T.FONT_BODY}; color: {T.TEKS_JUDUL};
  background: {T.LATAR_KARTU}; width: 100%; }}
.{P}form-t .{P}penuh {{ grid-column: 1/-1; }}
.{P}form-t small {{ font: 400 .74rem {T.FONT_BODY}; color: {T.PG_SUBTLE}; }}
.{P}prev {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: {T.SP_2};
  counter-reset: s; }}
.{P}prev li {{ display: grid; grid-template-columns: 28px 1fr auto; gap: 10px; align-items: center;
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 12px; padding: 8px 10px;
  background: {T.LATAR_KARTU}; font-size: .88rem; counter-increment: s; }}
.{P}prev li::before {{ content: counter(s); width: 26px; height: 26px; border-radius: 8px; display: grid;
  place-items: center; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA};
  font: 800 .78rem {T.FONT_HEADLINE}; }}
.{P}prev li small {{ display: block; font-size: .72rem; color: {T.PG_SUBTLE}; }}

/* Mini Class & detail kelompok. */
.{P}kartu-kel {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr)); gap: 14px; }}
.{P}kel-k {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 18px;
  padding: {T.SP_4}; display: flex; flex-direction: column; gap: 10px; text-align: left; font: inherit;
  color: inherit; cursor: pointer; text-decoration: none; }}
.{P}kel-k:hover {{ border-color: {T.AKSEN_TEAL_TUA}; }}
.{P}kel-k .{P}atas {{ display: flex; justify-content: space-between; gap: {T.SP_2}; align-items: flex-start; }}
.{P}kel-k h3 {{ font-size: 1.05rem; }}
.{P}kel-k dl {{ display: grid; grid-template-columns: auto 1fr; gap: {T.SP_1} 12px; margin: 0; font-size: .84rem; }}
.{P}kel-k dt {{ color: {T.PG_SUBTLE}; }}
.{P}kel-k dd {{ margin: 0; font-weight: 600; text-align: right; }}
.{P}kursi {{ display: flex; gap: {T.SP_1}; }}
.{P}kursi i {{ width: 18px; height: 18px; border-radius: {T.RADIUS_BULAT}; background: {T.AKSEN_MURID_UTAMA}; }}
.{P}kursi i.kos {{ background: {T.LATAR_KARTU}; border: 2px dashed {T.BORDER_KONTROL}; }}
.{P}hadir4 {{ display: flex; gap: {T.SP_1}; }}
.{P}hadir4 i {{ width: 16px; height: 16px; border-radius: {T.RADIUS_BULAT};
  background: {T.AKSEN_MURID_UTAMA}; display: inline-block; }}
.{P}hadir4 i.a {{ background: {T.LAPORAN_V3_KORAL_MUDA}; border: 2px solid {T.LAPORAN_V3_BATANG_SALAH}; }}
.{P}hadir4 i.p {{ background: {T.AKSEN_MURID_AMBER}; }}
.{P}hadir4 i.nanti {{ background: {T.LATAR_KARTU}; border: 2px dashed {T.AKSEN_TEAL_TUA}; }}
.{P}saran {{ display: grid; grid-template-columns: 36px 1fr; gap: 10px; align-items: start;
  background: {T.ANAK_PERHATIAN_LATAR}; border: 1px solid {T.LAPORAN_V3_HERO_TEPI}; border-radius: 14px;
  padding: {T.SP_3}; font-size: .86rem; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}saran b {{ display: block; font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}saran .{P}t {{ margin-top: {T.SP_2}; }}
.{P}info-kel {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
.{P}info-kel div {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 14px; padding: 10px 12px; font-size: .84rem; }}
.{P}info-kel span {{ display: block; font: 700 .7rem {T.FONT_HEADLINE}; letter-spacing: .05em;
  text-transform: uppercase; color: {T.PG_SUBTLE}; }}
.{P}info-kel b {{ font-family: {T.FONT_HEADLINE}; }}

/* Ketersediaan. */
.{P}mgrid-wrap {{ overflow-x: auto; }}
table.{P}mgrid {{ border-collapse: separate; border-spacing: 3px; width: 100%; min-width: 340px; table-layout: fixed; }}
.{P}mgrid th {{ font: 700 .72rem {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; text-align: center; padding: 2px; }}
.{P}mgrid th.j {{ text-align: right; padding-right: {T.SP_1}; width: 44px; font-variant-numeric: tabular-nums; }}
.{P}mgrid td {{ height: 30px; border-radius: 6px; font: 700 .62rem/1.1 {T.FONT_HEADLINE}; text-align: center;
  padding: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.{P}m-luar {{ background: {T.ANAK_ABU_HANGAT}; }}
.{P}m-kosong {{ background: {T.ANAK_AKSEN_LATAR}; border: {T.TEBAL_GARIS} dashed {T.BORDER_TERSIMPAN}; }}
.{P}m-isi {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.{P}leg-g {{ display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: .76rem; color: {T.TEKS_VARIAN}; margin-top: 10px; }}
.{P}leg-g span {{ display: inline-flex; align-items: center; gap: {T.SP_1}; }}
.{P}leg-g i {{ width: 14px; height: 14px; border-radius: 4px; display: inline-block; }}
.{P}ajuan-g {{ border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 14px; padding: {T.SP_3};
  background: {T.ANAK_LATAR_KARTU_HALUS}; display: flex; flex-direction: column; gap: {T.SP_1}; font-size: .86rem; }}
.{P}ajuan-g + .{P}ajuan-g {{ margin-top: 10px; }}
.{P}ajuan-g b {{ font-family: {T.FONT_HEADLINE}; }}
.{P}form-izin {{ display: flex; flex-direction: column; gap: 10px; }}
.{P}form-izin select, .{P}form-izin textarea, .{P}form-izin input[type="date"] {{ min-height: {T.TARGET_SENTUH};
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; border-radius: 12px; padding: 0 10px;
  font: 600 .9rem {T.FONT_BODY}; color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; width: 100%; }}
.{P}form-atur {{ display: flex; flex-direction: column; gap: 10px; }}
.{P}form-atur .hl-isian {{ display: flex; flex-direction: column; gap: {T.SP_1}; font-weight: 700; }}
.{P}form-atur select, .{P}form-atur input[type="text"], .{P}form-atur input[inputmode] {{ min-height: {T.TARGET_SENTUH};
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; border-radius: 12px; padding: 0 10px;
  font: 600 .9rem {T.FONT_BODY}; color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; width: 100%; }}
.{P}form-atur .{P}fs {{ border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; border-radius: 12px; padding: 8px 12px; }}
.{P}form-atur button {{ align-self: flex-start; }}
.{P}dampak-g {{ background: {T.ANAK_PERHATIAN_LATAR}; border: 1px solid {T.LAPORAN_V3_HERO_TEPI};
  border-radius: 12px; padding: 10px 12px; font-size: .84rem; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}dampak-g b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}m-izin {{ background: {T.LATAR_REVIEW}; box-shadow: inset 0 0 0 1px {T.BORDER_CATATAN}; }}
.{P}mgrid th small {{ display: block; font-weight: 600; color: {T.PG_SUBTLE}; }}
.{P}nav-m {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; margin: 0 0 {T.SP_2}; }}
.{P}riw-tetap b {{ font: 700 {T.UKURAN_TEKS_LABEL} {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}ajuan-g .{P}riw {{ margin-top: {T.SP_1}; }}
.{P}kartu-tetap .{P}ajuan-g, .{P}kabar {{ margin-top: {T.SP_3}; }}
.{P}form-izin textarea {{ min-height: 72px; padding: 10px; resize: vertical; }}
.{P}form-izin .{P}lbl, .{P}form-izin .{P}bantu {{ margin: 0; }}
.{P}aksi-ajuan {{ margin-top: {T.SP_1}; }}
/* Formulir perubahan jadwal tetap: markup v1 (`guru_jadwal_tetap_pages._form_ubah`), field identik. */
.{P}ubah-tetap {{ margin-top: {T.SP_3}; }}
.{P}ubah-tetap details > summary {{ list-style: none; cursor: pointer; display: flex; align-items: center;
  justify-content: center; min-height: {T.TARGET_SENTUH}; border-radius: 12px; border: 1.5px solid {T.AKSEN_TEAL_TUA};
  color: {T.AKSEN_TEAL_TUA}; background: {T.LATAR_KARTU}; font: 800 .9rem {T.FONT_HEADLINE}; text-align: center; }}
.{P}ubah-tetap details > summary::-webkit-details-marker {{ display: none; }}
.{P}ubah-tetap details[open] > summary {{ margin-bottom: {T.SP_3}; }}
.{P}ubah-tetap form {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin: 0; }}
.{P}ubah-tetap form > label {{ font: 800 .9rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}ubah-tetap fieldset {{ border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: 12px; margin: 0;
  padding: {T.SP_2} {T.SP_3} {T.SP_3}; display: grid; gap: {T.SP_2}; counter-reset: blok; min-width: 0; }}
.{P}ubah-tetap legend {{ font: 800 {T.UKURAN_TEKS_LABEL} {T.FONT_HEADLINE}; padding: 0 {T.SP_1}; }}
.{P}ubah-tetap .jt-blok-st {{ display: grid; grid-template-columns: 3.25rem minmax(0, 1fr) minmax(0, 1fr);
  gap: {T.SP_2}; align-items: center; counter-increment: blok; }}
.{P}ubah-tetap .jt-blok-st::before {{ content: "Blok " counter(blok); font: 700 {T.UKURAN_TEKS_META} {T.FONT_HEADLINE}; color: {T.PG_SUBTLE}; }}
.{P}ubah-tetap .jt-blok-st label {{ position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; }}
.{P}ubah-tetap select {{ min-height: {T.TARGET_SENTUH}; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 10px; padding: 0 8px; font: 600 {T.UKURAN_TEKS_LABEL} {T.FONT_BODY}; color: {T.TEKS_JUDUL};
  background: {T.LATAR_KARTU}; width: 100%; min-width: 0; }}
.{P}ubah-tetap .jt-meta-st {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.PG_SUBTLE}; margin: 0; }}
.{P}ubah-tetap .jt-tombol-st {{ min-height: {T.TARGET_SENTUH}; border: 0; border-radius: 12px; cursor: pointer;
  background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font: 800 .9rem {T.FONT_HEADLINE}; width: 100%; }}
.{P}ubah-tetap :focus-visible, .{P}form-izin :focus-visible {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
/* Grid ketuk jadwal tetap (K1): sel = tombol aria-pressed; warna sama dengan grid ketersediaan. */
.{P}ubah-tetap .jt-grid {{ display: flex; flex-direction: column; gap: {T.SP_2}; overflow-x: auto; }}
.{P}ubah-tetap .jt-grid[hidden] {{ display: none; }}
.{P}ubah-tetap .jt-grid-tabel {{ border-collapse: separate; border-spacing: 3px; width: 100%; min-width: 300px; table-layout: fixed; }}
.{P}ubah-tetap .jt-grid-tabel th {{ font: 700 {T.UKURAN_TEKS_META} {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; text-align: center; padding: 2px; }}
.{P}ubah-tetap .jt-grid-tabel tbody th {{ text-align: right; padding-right: {T.SP_1}; width: 44px; font-variant-numeric: tabular-nums; }}
.{P}ubah-tetap .jt-grid-tabel thead td {{ width: 44px; }}
.{P}ubah-tetap .jt-grid-tabel abbr {{ text-decoration: none; }}
.{P}ubah-tetap .jt-grid-tabel td {{ padding: 0; }}
.{P}ubah-tetap .jt-sel {{ display: block; width: 100%; min-height: 36px; border-radius: 6px; cursor: pointer; padding: 0;
  background: {T.ANAK_AKSEN_LATAR}; border: {T.TEBAL_GARIS} dashed {T.BORDER_TERSIMPAN}; touch-action: manipulation; }}
.{P}ubah-tetap .jt-sel[aria-pressed="true"] {{ background: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA}; }}
.{P}ubah-tetap .jt-sel:hover:not(:disabled) {{ border-style: solid; border-color: {T.AKSEN_TEAL_TUA}; }}
.{P}ubah-tetap .jt-sel:disabled {{ cursor: not-allowed; opacity: .55; }}
.{P}ubah-tetap .jt-grid-ringkas {{ margin: 0; font: 700 {T.UKURAN_TEKS_LABEL} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}ubah-tetap .jt-grid-galat {{ margin: 0; padding: {T.SP_2} {T.SP_3}; border-radius: 10px; background: {T.LATAR_GALAT};
  color: {T.AKSEN_KORAL_TUA}; font-size: {T.UKURAN_TEKS_CATATAN}; }}
.{P}ubah-tetap .jt-sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
.{P}ubah-tetap .jt-tombol-st:disabled {{ opacity: .55; cursor: not-allowed; }}
.{P}ubah-tetap .jt-atur-menit {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
@media (forced-colors: active) {{ .{P}ubah-tetap .jt-sel[aria-pressed="true"] {{ background: Highlight; }} }}

/* Honor. */
.{P}ring-h {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
.{P}ring-h div {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 16px; padding: {T.SP_3} {T.SP_3}; }}
.{P}ring-h div.utama {{ background: {T.TEKS_JUDUL}; border-color: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.{P}ring-h div.utama span {{ color: {T.TEKS_DI_NAVY_REDUP}; }}
.{P}ring-h b {{ display: block; font: 800 1.45rem {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; }}
.{P}ring-h span {{ font-size: .78rem; color: {T.TEKS_VARIAN}; }}
.{P}aturan-h {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: {T.SP_2};
  font-size: .86rem; }}
.{P}aturan-h li {{ display: grid; grid-template-columns: 22px 1fr; gap: {T.SP_2}; }}
.{P}aturan-h li::before {{ content: ""; width: 8px; height: 8px; border-radius: {T.RADIUS_BULAT};
  background: {T.AKSEN_MURID_UTAMA}; margin-top: 7px; }}
.{P}aturan-h li.x::before {{ background: {T.AKSEN_KORAL_TUA}; }}
.{P}aturan-h b {{ font-family: {T.FONT_HEADLINE}; }}
.{P}rumus {{ display: grid; grid-template-columns: 1fr auto; gap: {T.SP_1} 12px; font-size: .86rem;
  border-top: {T.TEBAL_GARIS} dashed {T.ANAK_BORDER}; padding-top: 10px; margin-top: 10px; }}
.{P}rumus b {{ font-family: {T.FONT_HEADLINE}; text-align: right; font-variant-numeric: tabular-nums; }}
.{P}rumus .{P}tot {{ font: 800 1rem {T.FONT_HEADLINE}; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  padding-top: {T.SP_1}; }}
.{P}angka-r {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
table.{P}tb td.angka-r b {{ font-family: {T.FONT_HEADLINE}; }}
td.nol {{ color: {T.PG_SUBTLE}; }}
.{P}asumsi {{ background: {T.ANAK_PERHATIAN_LATAR}; border: 1px solid {T.LAPORAN_V3_HERO_TEPI};
  border-radius: 12px; padding: 10px 12px; font-size: .8rem; color: {T.ANAK_PERHATIAN_TEKS}; }}
.{P}asumsi b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}

/* HP: sidebar jadi bilah bawah, kisi jadi agenda per hari. */
@container app (max-width: 44rem) {{
  .{P}app {{ grid-template-columns: 1fr; min-height: 0; padding-bottom: 72px; position: relative; }}
  .{P}samping {{ position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; flex-direction: row;
    padding: {T.SP_1} 2px calc({T.SP_1} + env(safe-area-inset-bottom, 0px)); border-right: 0;
    border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; gap: 0; }}
  .{P}samping .{P}merek, .{P}samping .{P}profil-g, .{P}samping > .{P}keluar-g {{ display: none; }}
  .{P}lainnya-isi .{P}keluar-g .{P}lainnya-k {{ width: 100%; color: {T.TEKS_GALAT}; }}
  .{P}menu {{ flex-direction: row; width: 100%; justify-content: space-around; }}
  .{P}menu a, .{P}menu button, .{P}lainnya-tombol {{ flex-direction: column; gap: 2px; min-height: 54px; padding: {T.SP_1} 1px;
    font-size: .62rem; justify-content: center; text-align: center; flex: 1; border-radius: 12px;
    position: relative; }}
  .{P}menu .{P}lbl-d {{ display: none; }}
  .{P}menu .{P}lbl-hp {{ display: block; }}
  .{P}menu a.{P}hp-lainnya {{ display: none; }}
  .{P}lainnya-hp {{ display: block; flex: 1; }}
  .{P}lainnya-tombol.aktif {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
  .{P}menu .{P}lainnya-k {{ flex: none; flex-direction: row; justify-content: flex-start; gap: {T.SP_2};
    min-height: {T.TARGET_SENTUH}; padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
    border-radius: 10px; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_TEKS_LABEL};
    font-weight: 600; text-align: left; position: static; }}
  .{P}menu .{P}lainnya-k[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
  .{P}menu .{P}lainnya-k small {{ display: block; font-size: {T.UKURAN_TEKS_META}; font-weight: 400; color: {T.PG_SUBTLE}; }}
  .{P}lainnya-hp[open] > .{P}lainnya-isi {{ position: absolute; left: 0; right: 0; bottom: 100%; z-index: 1;
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; padding: {T.SP_3};
    max-height: 60vh; overflow-y: auto; background: {T.LATAR_KARTU}; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
  .{P}badge {{ position: absolute; top: 2px; right: calc(50% - 20px); min-width: 18px; height: 18px;
    font-size: .62rem; padding: 0 5px; margin: 0; }}
  .{P}bilah-hp {{ display: flex; align-items: center; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4};
    background: {T.LATAR_KARTU}; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
  .{P}bilah-hp .{P}merek {{ padding: 0; font-size: 1rem; }}
  .{P}bilah-hp .{P}av {{ width: 44px; height: 44px; min-width: 44px; min-height: 44px; font-size: .85rem; margin-left: auto;
    text-decoration: none; }}
  .{P}isi {{ padding: {T.SP_3} {T.SP_3} {T.SP_6}; gap: {T.SP_3}; }}
  .{P}judul-l h1, .{P}judul-l h2 {{ font-size: 1.25rem; }}
  .{P}grid2, .{P}grid-kal {{ grid-template-columns: 1fr; }}
  .{P}k {{ padding: {T.SP_3}; }}
  .{P}ring5 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; }}
  .{P}ring5 > :last-child {{ grid-column: 1/-1; }}
  .{P}ring5 b {{ font-size: 1.25rem; }}
  .{P}ring4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; }}
  .{P}info-kel {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; }}
  .{P}sesi {{ grid-template-columns: 52px 1fr; row-gap: 10px; }}
  .{P}sesi .{P}aksi {{ grid-column: 1/-1; flex-direction: row; flex-wrap: wrap; min-width: 0; }}
  .{P}sesi .{P}aksi .{P}t {{ flex: 1 1 100%; white-space: normal; text-align: center; }}
  .{P}lnk-nama, .{P}tanya, .{P}sub {{ overflow-wrap: anywhere; }}
  .{P}atas-isi .{P}cari-g {{ max-width: none; }}
  .{P}ring5, .{P}ring4, .{P}info-kel {{ min-width: 0; }}
  .{P}isi, .{P}bingkai {{ overflow-x: hidden; }}
  .{P}tindak li > div, .{P}antre li > div, .{P}sesi > div {{ min-width: 0; }}
  .{P}tindak small, .{P}antre small {{ overflow-wrap: anywhere; }}
  .{P}lnk {{ white-space: normal; }}
  .{P}ubin {{ grid-template-columns: repeat(3, 1fr); gap: {T.SP_1}; }}
  .{P}ubin b {{ font-size: 1.15rem; }}
  .{P}kepala-m {{ grid-template-columns: 48px 1fr; }}
  .{P}kepala-m .{P}av {{ width: 48px; height: 48px; }}
  .{P}kepala-m .{P}aksi {{ grid-column: 1/-1; }}
  .{P}kepala-m .{P}aksi .{P}t {{ flex: 1; }}
  .{P}soal {{ grid-template-columns: 30px 1fr; }}
  .{P}soal .{P}coretan {{ grid-column: 1/-1; }}
  .{P}coretan.kertas {{ height: 160px; }}
  .{P}titik8 .{P}o {{ width: 24px; height: 24px; }}
  .{P}baris-aksi .{P}t {{ flex: 1; }}
  .{P}kal {{ display: none; }}
  .{P}agenda {{ display: flex; }}
  .{P}detail-s {{ position: static; }}
  .{P}form-t {{ grid-template-columns: 1fr; }}
  .{P}data-p, .{P}handover dl {{ grid-template-columns: 1fr; gap: 2px; }}
  .{P}data-p dd, .{P}handover dd {{ margin-bottom: {T.SP_2}; }}
  .{P}bar-m {{ grid-template-columns: 100px 1fr 60px; }}
  .{P}lonceng {{ width: 40px; height: 40px; }}
  .{P}ring-h {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; }}
  .{P}ring-h b {{ font-size: 1.15rem; }}
  table.{P}tb.{P}ringkas-hp {{ min-width: 0; }}
  table.{P}tb.{P}murid-hp {{ min-width: 0; }}
  table.{P}tb.{P}murid-hp th:nth-child(n+3):nth-child(-n+6),
  table.{P}tb.{P}murid-hp td:nth-child(n+3):nth-child(-n+6) {{ display: none; }}
  table.{P}tb.{P}tugas-hp {{ min-width: 0; }}
  table.{P}tb.{P}tugas-hp .{P}av, table.{P}tb.{P}tugas-hp td:first-child .{P}chip {{ display: none; }}
  table.{P}tb.{P}tugas-hp th, table.{P}tb.{P}tugas-hp td {{ padding-left: 4px; padding-right: 4px; }}
  table.{P}tb.{P}tugas-hp th:nth-child(3), table.{P}tb.{P}tugas-hp td:nth-child(3),
  table.{P}tb.{P}tugas-hp th:nth-child(4), table.{P}tb.{P}tugas-hp td:nth-child(4),
  table.{P}tb.{P}tugas-hp th:nth-child(6), table.{P}tb.{P}tugas-hp td:nth-child(6) {{ display: none; }}
  table.{P}tb.{P}ringkas-hp th:nth-child(1), table.{P}tb.{P}ringkas-hp td:nth-child(1),
  table.{P}tb.{P}ringkas-hp th:nth-child(4), table.{P}tb.{P}ringkas-hp td:nth-child(4),
  table.{P}tb.{P}ringkas-hp th:nth-child(5), table.{P}tb.{P}ringkas-hp td:nth-child(5),
  table.{P}tb.{P}ringkas-hp th:nth-child(6), table.{P}tb.{P}ringkas-hp td:nth-child(6),
  table.{P}tb.{P}ringkas-hp th:nth-child(8), table.{P}tb.{P}ringkas-hp td:nth-child(8) {{ display: none; }}
}}
body.st .bungkus-st.shell-guru-st.panel-guru-v2-st {{ max-width: 84rem; padding-inline: 0; padding-top: {T.SP_2}; }}
@media (max-width: 44rem) {{
  .{P}bingkai {{ margin: 0; max-width: none; }}
}}
</style>"""


def kelas(nama: str) -> str:
    """Nama kelas mockup dengan awalan `v2-`, dipakai semua renderer."""
    return P + nama
