"""Tombol dan pemutar video "Tonton caranya" (keputusan Pemilik 17 Des 2026, Tahap 2): markup, skrip, dan gaya bersama
untuk hasil anak, Belajar jenis soal, halaman orang tua, dan "Coba putar" di admin.

Markup awal hanya tombol `hidden` dan wadah kosong `hidden`: tanpa iframe, tanpa URL YouTube, tanpa thumbnail, jadi
tidak ada permintaan ke YouTube/Google sebelum tombol ditekan. `SKRIP_VIDEO` membuka tombol, dan SAAT DITEKAN membuat
iframe `youtube-nocookie.com/embed/<id>` di wadah rasio 9:16, dengan "Tutup" (membuang iframe, fokus kembali ke tombol)
dan tautan "Buka di YouTube". Hanya satu pemutar terbuka sekaligus. Tanpa JavaScript atau bila CSP menolak skrip, tombol
tetap tersembunyi (tidak ada tombol mati). Skrip tidak memakai jaringan sendiri (tanpa fetch/XHR), penyimpanan, atau cookie.

ID video hanya dari `lomba_video` (11 karakter `[A-Za-z0-9_-]`), divalidasi di server dan sekali lagi di skrip. `referrerpolicy`
iframe = `strict-origin-when-cross-origin`: YouTube hanya menerima asal situs, bukan alamat bertoken (halaman membawa
`Referrer-Policy: no-referrer`; atribut iframe menimpanya untuk permintaan embed saja).

`AWAL_TOMBOL_VIDEO` penanda markup sungguhan: `web.py` menambah `frame-src` HANYA bila penanda ini ada di isi respons.
`SKRIP_VIDEO` satu blok `<script>` polos tanpa atribut (hash CSP otomatis di `web.csp_tautan`, terdaftar di
`web._kirim_privat`); `ISI_SKRIP_VIDEO` = isinya saja, untuk digabung ke skrip berhash halaman admin.
"""
from __future__ import annotations

import html
import json

import design_tokens as T
from lomba_video import id_sah

HOST_PEMUTAR = "https://www.youtube-nocookie.com"
AWALAN_EMBED = HOST_PEMUTAR + "/embed/"
AWALAN_TONTON = "https://www.youtube.com/watch?v="
KEBIJAKAN_REFERRER = "strict-origin-when-cross-origin"
IZIN_PEMUTAR = "encrypted-media; picture-in-picture; fullscreen"
COPY_TOMBOL = "Tonton caranya"
COPY_TUTUP = "Tutup"
COPY_BUKA_YOUTUBE = "Buka di YouTube"
COPY_JUDUL_PEMUTAR = "Video cara mengerjakan"
# Awal markup tombol: penanda markup sungguhan (teks soal/DB selalu di-escape, jadi tidak bisa menirunya).
AWAL_TOMBOL_VIDEO = '<button type="button" class="lv-tombol" hidden data-video-id="'
IKON = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
        'd="M8 5v14l11-7z"/></svg>')


def tombol(video_id, label: str = COPY_TOMBOL) -> str:
    """Tombol `hidden` + wadah pemutar kosong `hidden`; "" bila ID video kosong atau tidak sah."""
    if not id_sah(video_id):
        return ""
    return (f'{AWAL_TOMBOL_VIDEO}{video_id}">{IKON}<span>{html.escape(label)}</span></button>'
            '<div class="lv-wadah" hidden></div>')


def ada_tombol(isi) -> bool:
    """True bila `isi` (str atau bytes) memuat markup tombol sungguhan."""
    penanda = AWAL_TOMBOL_VIDEO.encode() if isinstance(isi, bytes) else AWAL_TOMBOL_VIDEO
    return penanda in isi


GAYA_VIDEO = f"""
.lv-tombol {{ display: flex; align-items: center; justify-content: center; gap: {T.SP_2}; width: 100%; box-sizing: border-box;
  min-height: {T.TARGET_SENTUH}; margin-top: {T.SP_3}; padding: {T.SP_2} {T.SP_3}; cursor: pointer; font: inherit; font-weight: 700;
  color: {T.TEKS_PUTIH}; background: {T.AKSEN_TEAL_TUA}; border: 2px solid {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_SEDANG}; }}
.lv-tombol:hover {{ background: {T.AKSEN_TEAL_HOVER}; border-color: {T.AKSEN_TEAL_HOVER}; }}
.lv-tombol[hidden], .lv-wadah[hidden] {{ display: none; }}
.lv-tombol svg {{ flex: none; }}
/* Batas lebar di wadah, bukan di bingkai: padding-top persen dihitung dari lebar induk. */
.lv-wadah {{ width: 100%; max-width: 20rem; margin: {T.SP_3} auto 0; }}
.lv-bingkai {{ position: relative; width: 100%; height: 0; padding-top: 177.78%;
  background: {T.TEKS_UTAMA}; border-radius: {T.RADIUS_SEDANG}; overflow: hidden; }}
.lv-bingkai iframe {{ position: absolute; top: 0; left: 0; width: 100%; height: 100%; border: 0; }}
.lv-aksi {{ display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: {T.SP_3};
  margin-top: {T.SP_2}; }}
.lv-tutup {{ min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_4}; cursor: pointer; font: inherit; font-weight: 700;
  color: {T.AKSEN_TEAL_TUA}; background: {T.LATAR_KARTU}; border: 2px solid {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_SEDANG}; }}
.lv-tutup:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.lv-yt {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; font-weight: 700;
  color: inherit; }}
"""


def blok_gaya() -> str:
    """`<style>` inline untuk halaman yang tidak punya tempat gaya tambahan; hanya dipasang bila ada tombol sungguhan."""
    return f"<style>{GAYA_VIDEO}</style>"


# Skrip ini tidak punya tes peramban di repo (CI tanpa peramban). Bila diubah, uji ulang di peramban dengan CSP asli:
# tombol muncul, iframe dibuat HANYA setelah ditekan dengan src youtube-nocookie yang benar, Tutup membuang iframe dan
# mengembalikan fokus, membuka video lain menutup yang lama, tanpa pelanggaran CSP di konsol.
ISI_SKRIP_VIDEO = """(function () {
'use strict';
var POLA_ID = /^[A-Za-z0-9_-]{11}$/;
var AWALAN_EMBED = %(embed)s, AWALAN_TONTON = %(tonton)s, JUDUL = %(judul)s, LABEL_TUTUP = %(tutup)s, LABEL_YT = %(youtube)s;
var terbuka = null;
function tutup(fokus) {
  if (!terbuka) return;
  var sekarang = terbuka;
  terbuka = null;
  sekarang.wadah.textContent = '';
  sekarang.wadah.hidden = true;
  sekarang.tombol.hidden = false;
  sekarang.tombol.setAttribute('aria-expanded', 'false');
  if (fokus) sekarang.tombol.focus();
}
function bangunPemutar(id) {
  var bingkai = document.createElement('div'), pemutar = document.createElement('iframe');
  bingkai.className = 'lv-bingkai';
  pemutar.setAttribute('title', JUDUL);
  pemutar.setAttribute('allow', %(izin)s);
  pemutar.setAttribute('allowfullscreen', '');
  pemutar.setAttribute('referrerpolicy', %(referrer)s);
  pemutar.setAttribute('loading', 'eager');
  pemutar.setAttribute('src', AWALAN_EMBED + id + '?rel=0&playsinline=1');
  bingkai.appendChild(pemutar);
  return bingkai;
}
function bangunAksi(id) {
  var aksi = document.createElement('div'), tombolTutup = document.createElement('button'), tautan = document.createElement('a');
  aksi.className = 'lv-aksi';
  tombolTutup.type = 'button'; tombolTutup.className = 'lv-tutup'; tombolTutup.textContent = LABEL_TUTUP;
  tombolTutup.addEventListener('click', function () { tutup(true); });
  tautan.className = 'lv-yt'; tautan.textContent = LABEL_YT;
  tautan.setAttribute('href', AWALAN_TONTON + id);
  tautan.setAttribute('target', '_blank'); tautan.setAttribute('rel', 'noopener noreferrer');
  aksi.appendChild(tombolTutup); aksi.appendChild(tautan);
  return aksi;
}
function buka(tombol) {
  var id = tombol.getAttribute('data-video-id') || '', wadah = tombol.nextElementSibling;
  if (!POLA_ID.test(id) || !wadah || !wadah.classList.contains('lv-wadah')) return;
  tutup(false);
  wadah.textContent = '';
  wadah.appendChild(bangunPemutar(id));
  wadah.appendChild(bangunAksi(id));
  wadah.hidden = false;
  tombol.hidden = true;
  tombol.setAttribute('aria-expanded', 'true');
  terbuka = { tombol: tombol, wadah: wadah };
  wadah.querySelector('.lv-tutup').focus();
}
Array.prototype.forEach.call(document.querySelectorAll('button[data-video-id]'), function (tombol) {
  if (!POLA_ID.test(tombol.getAttribute('data-video-id') || '')) return;
  tombol.hidden = false;
  tombol.setAttribute('aria-expanded', 'false');
  tombol.addEventListener('click', function () { buka(tombol); });
});
})();""" % {"embed": json.dumps(AWALAN_EMBED), "tonton": json.dumps(AWALAN_TONTON),
            "judul": json.dumps(COPY_JUDUL_PEMUTAR, ensure_ascii=False), "tutup": json.dumps(COPY_TUTUP, ensure_ascii=False),
            "youtube": json.dumps(COPY_BUKA_YOUTUBE, ensure_ascii=False), "izin": json.dumps(IZIN_PEMUTAR),
            "referrer": json.dumps(KEBIJAKAN_REFERRER)}
# Satu blok polos tanpa atribut supaya hash CSP-nya sama di `web._kirim_privat` dan `web.csp_tautan`.
SKRIP_VIDEO = "<script>" + ISI_SKRIP_VIDEO + "</script>"
