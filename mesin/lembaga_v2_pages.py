"""Halaman pemilik les `/lembaga` di shell Panel Guru v2 (P6 6b; mockup `panel-guru.html` layar "lembaga").

Hanya tampilan: data, form, rute POST, dan semua penegakan (maksimal 50, kepemilikan, sesi berjalan, 404 identik) tetap
dari `lembaga_pages`/`lembaga_http`/`lembaga_store`. Tabel dan form pindah memakai ulang fungsi `lembaga_pages` supaya satu
sumber. Dipakai hanya bila Panel Guru v2 hidup dan pemirsa guru (pemilik les); selain itu halaman lama. Hanya agregat: tanpa
jawaban, diagnosis, kunci, laporan, atau tautan ke halaman anak guru lain. Pesan dari kode tetap, bukan isian pengguna.
"""
from __future__ import annotations

import html
from typing import Callable, Optional, Sequence

import design_tokens as T
import guru_v2_shell as S
import lembaga_pages as hal
from lembaga_store import GuruRingkas

P = S.P
RUTE_DASAR = "/lembaga"
COPY_SUB = ("%d guru, %d anak. Halaman ini hanya menampilkan ringkasan; isi belajar anak tetap dilihat oleh gurunya sendiri. "
            "Menu ini hanya muncul untuk pemilik les.")
COPY_KOSONG = "Belum ada anak yang menunggu konfirmasi."
COPY_BANTU = "Anak yang masih punya sesi berjalan atau belum dikonfirmasi tidak bisa dipindah dulu."
COPY_BELUM_ADA = "Belum ada anak."

_GAYA = f"""<style>
.{P}lembaga .{P}galat {{ background: {T.LATAR_GALAT}; border-color: {T.BORDER_GALAT}; color: {T.TEKS_GALAT}; overflow-wrap: anywhere; }}
.{P}lembaga h3 {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.{P}lembaga .lembaga-guru-st {{ background: transparent; border: 0; padding: 0; overflow-x: auto; }}
.{P}lembaga .lembaga-tabel-st {{ width: 100%; border-collapse: collapse; }}
.{P}lembaga .lembaga-tabel-st thead th {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_TEKS_META};
  font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: {T.PG_SUBTLE}; text-align: left;
  padding: 8px; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; white-space: nowrap; }}
.{P}lembaga .lembaga-tabel-st tbody th, .{P}lembaga .lembaga-tabel-st td {{ padding: 10px 8px; text-align: left;
  border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; vertical-align: middle; }}
.{P}lembaga .lembaga-tabel-st tbody th {{ font-family: {T.FONT_HEADLINE}; }}
.{P}lembaga .lembaga-aksi-st .lembaga-meta-st {{ position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; }}
.{P}lembaga .lembaga-pindah-st {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: {T.SP_2} 0 0; }}
.{P}lembaga .lembaga-aksi-st .lembaga-pindah-st {{ margin: 0; flex-wrap: nowrap; }}
.{P}lembaga .lembaga-pindah-st select {{ min-height: {T.TARGET_SENTUH}; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: 12px; padding: 0 10px; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; font: inherit; }}
.{P}lembaga .lembaga-pindah-st button {{ min-height: {T.TARGET_SENTUH}; padding: 0 14px; border-radius: 12px;
  border: 1.5px solid {T.AKSEN_TEAL_TUA}; background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA};
  font-weight: 800; font-family: {T.FONT_HEADLINE}; cursor: pointer; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _kabar(kode_pesan: str, jumlah: int, ke: str) -> str:
    pesan = hal._teks_pesan(kode_pesan, jumlah, ke)
    if not pesan:
        return ""
    if kode_pesan in hal.KODE_BERHASIL:
        return S.kartu('<p role="status">✓ %s</p>' % _e(pesan))
    return '<section class="%sk %sgalat" role="alert"><p>%s</p></section>' % (P, P, _e(pesan))


def _kartu_guru(guru: GuruRingkas, semua: Sequence[str], pemilik: str, indeks: int) -> str:
    tujuan = [g for g in semua if g != guru.guru]
    chip = S.chip("pemilik les", "teal") if guru.guru == pemilik else S.chip("%d anak" % len(guru.anak), "netral")
    if not guru.anak:
        isi = '<p class="%ssub">%s</p>' % (P, _e(COPY_BELUM_ADA))
    else:
        menunggu = sum(a.menunggu_konfirmasi for a in guru.anak)
        isi = hal._isi_anak(guru, tujuan, indeks, hitung=True)
        if tujuan:
            isi += '<p class="%sbantu">%s</p>' % (P, _e(COPY_BANTU))
        if not menunggu:
            isi += '<p class="%ssub">%s</p>' % (P, _e(COPY_KOSONG))
    return S.kartu('<h3>%s %s</h3><div class="lembaga-guru-st">%s</div>' % (_e(guru.guru), chip, isi))


def halaman(lembaga, ringkas: Sequence[GuruRingkas], kode_pesan: str, bungkus: Callable[[str, str], Optional[bytes]],
            jumlah: int = 0, ke: str = "") -> Optional[bytes]:
    """Halaman Lembaga di shell v2; None = pembungkus tak bisa dipakai (pemanggil jatuh ke halaman lama)."""
    semua = [g.guru for g in ringkas if g.aktif]   # guru nonaktif bukan tujuan pindah
    jumlah_anak = sum(len(g.anak) for g in ringkas)
    kepala = (S.kembali("/guru", "Beranda")
              + '<header class="%sjudul-l"><span class="%skecil-label">Lembaga les</span><h1>%s</h1><p>%s</p></header>'
              % (P, P, _e(lembaga["nama"]), _e(COPY_SUB % (len(ringkas), jumlah_anak))))
    isi = (hal.GAYA + _GAYA + '<div class="%slembaga %slayar-g">' % (P, P) + kepala + _kabar(kode_pesan, jumlah, ke)
           + "".join(_kartu_guru(g, semua, lembaga["pemilik"], i) for i, g in enumerate(ringkas)) + "</div>")
    return bungkus("Lembaga", isi)
