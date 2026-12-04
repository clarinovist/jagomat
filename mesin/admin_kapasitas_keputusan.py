"""Render kartu "Perlu keputusan" halaman Ketersediaan (P9-3, KP-27): satu antrean, hanya saat tawar pengganti hidup. Murni render.

View-model dari `admin_kapasitas_http`: `menunggu` (izin menunggu: guru, tanggal, alasan, tok_setuju, tok_tolak), `ubah`
(usulan jadwal tetap, dict `admin_kapasitas_ringkas.ringkas_ubah`; hanya tautan Tinjau), `sesi` (sesi terdampak izin:
tambahan `admin_kapasitas_tawar.data_sesi` + guru_izin, waktu, jenis, status_teks, calon [(id, nama)], token_ganti,
token_ulang), `jumlah`. Teks dari data selalu di-escape; tanpa nomor WhatsApp dan tanpa nama anak.
"""
from __future__ import annotations

import html
from typing import Mapping

import admin_verifikasi_pages as vp
from pengganti_cek import JAM_INGAT, MENIT_INGAT

RUTE = "/admin/jadwal/kapasitas"
RUTE_TETAP = "/admin/jadwal/tetap"
COPY_TAWAR = ("Guru menerima dulu, baru sesi terjadwal dan orang tua dikabari (pesan masuk antrean Pesan WhatsApp). "
              "Guru menjawab dari Panel Guru; tawaran yang belum dijawab setelah %d jam diingatkan di Hari ini." % JAM_INGAT)
COPY_MENDADAK = "Sesi kurang dari 24 jam lagi: tidak sempat menunggu jawaban di aplikasi."
COPY_SETUJU = "Saya sudah menelepon atau chat guru ini, dan guru sudah setuju mengajar"
COPY_TANPA_SETUJU = "Tanpa persetujuan guru, pengganti tidak bisa ditetapkan."
COPY_TANPA_CALON = "Tidak ada guru kosong yang cocok di jam ini."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def form(token, nama_aksi: str, isi: str, tombol: str, sekunder: bool = False) -> str:
    """Form native; `?aksi=` hanya memilih penangan, keabsahan tetap dari tinjauan bertanda tangan dengan nama sama."""
    if token is None:
        return ""
    kelas = "admin-tombol admin-tombol-sekunder" if sekunder else "admin-tombol"
    return ('<form method="post" action="%s?aksi=%s" class="admin-form-pendek">%s%s<button class="%s" type="submit">%s'
            '</button></form>' % (RUTE, nama_aksi, vp._hidden(token["csrf"], token["tinjauan"]), isi, kelas, _e(tombol)))


def _baris(prioritas: str, label: str, judul: str, sub: str, aksi_html: str) -> str:
    return ('<li class="kap-antre"><span class="kap-tanda kap-%s">● %s</span><span><strong>%s</strong>'
            '<small>%s</small></span><div class="kap-aksi">%s</div></li>' % (
                prioritas, _e(label), _e(judul), _e(sub), aksi_html))


def _baris_ubah(b: Mapping) -> str:
    sub = "%s%s" % ("mulai %s · " % b["mulai"] if b.get("mulai") else "", b["selisih"])
    tinjau = '<a class="admin-tautan" href="%s/%s">Tinjau</a>' % (RUTE_TETAP, _e(b["guru"]))
    return _baris("usulan", "Usulan", "%s · ubah jadwal tetap" % b["nama"], sub, tinjau)


def _baris_menunggu(i: Mapping) -> str:
    aksi_html = (form(i["tok_setuju"], "izin_putus", "", "Setujui")
                 + form(i["tok_tolak"], "izin_putus", "", "Tolak", sekunder=True))
    return _baris("izin", "Izin", "%s · %s" % (i["guru"], i["tanggal"]), "Alasan: %s · belum sah sampai disetujui" % i["alasan"],
                  aksi_html)


def _radio_calon(calon) -> str:
    return "".join('<label class="pilihan"><input type="radio" name="guru_id" value="%s"%s required><span>%s</span></label>'
                   % (_e(gid), " checked" if n == 0 else "", _e(nama)) for n, (gid, nama) in enumerate(calon))


def _form_tetapkan(s: Mapping, radio: str) -> str:
    """Jalur sesi <24 jam: kotak "guru sudah setuju" wajib; server tetap menghitung ulang jamnya sendiri."""
    isi = (radio + '<label class="pilihan"><input type="checkbox" name="guru_setuju" value="1" required><span>%s</span></label>'
           % _e(COPY_SETUJU))
    return '<p class="admin-meta">%s</p>%s<p class="admin-meta">%s</p>' % (
        _e(COPY_MENDADAK), form(s["token_ganti"], "izin_pengganti", isi, "Tetapkan pengganti"), _e(COPY_TANPA_SETUJU))


def _bagian_cari(s: Mapping) -> str:
    calon = s["calon"]
    if not calon:
        return '<p class="admin-meta">%s</p>' % _e(COPY_TANPA_CALON)
    radio = _radio_calon(calon)
    isi = form(s["token_tawar"], "izin_tawar", radio, "Tawarkan ke guru")
    if s["mendadak"]:
        isi += _form_tetapkan(s, radio)
    return '<details><summary>Cari pengganti</summary>%s</details>' % isi


def _status_tawaran(t: Mapping) -> str:
    if t["diterima"]:
        return "%s menerima, tetapi belum bisa dijadwalkan otomatis: periksa lalu Konfirmasi, atau Batalkan" % t["guru_nama"]
    teks = "Ditawarkan ke %s · %d jam lalu, menunggu jawaban" % (t["guru_nama"], t["menit"] // 60)
    return teks + (" · lewat %d jam, tawarkan ke guru lain" % JAM_INGAT if t["menit"] >= MENIT_INGAT else "")


def _baris_sesi(s: Mapping) -> str:
    judul = "%s · %s · %s" % (s["guru_izin"], s["waktu"], s["jenis"])
    if not s["perlu"]:
        return _baris("selesai", "Izin", judul, s["status_teks"], '<span class="kap-tanda">Sudah ditangani</span>')
    t = s["tawaran"]
    sub = [_status_tawaran(t)] if t else ["Izin disetujui, belum ada pengganti"]
    sub += ["%s menolak tawaran sebelumnya. Pilih guru lain." % nama for nama in s["ditolak"]]
    aksi_html = ""
    if t:
        aksi_html += form(t["token_konfirmasi"], "tawar_konfirmasi", "", "Konfirmasi") if t["diterima"] else ""
        aksi_html += form(t["token_batal"], "tawar_batal", "", "Batalkan", sekunder=True)
    aksi_html += _bagian_cari(s) + form(s["token_ulang"], "izin_jadwal_ulang", "", "Jadwal ulang dengan orang tua", sekunder=True)
    penting = "izin" if not t or t["menit"] >= MENIT_INGAT else "tinjau"
    return _baris(penting, "Izin", judul, " · ".join(sub), aksi_html)


def kartu(view: Mapping) -> str:
    """Kartu tunggal: usulan jadwal tetap, izin menunggu, lalu sesi terdampak izin (cari/tawar pengganti).
    Tanpa baris tidak ada kartu sama sekali, sesuai mockup yang hanya menampilkan kartu saat ada keputusan."""
    baris = ("".join(_baris_ubah(b) for b in view["ubah"]) + "".join(_baris_menunggu(i) for i in view["menunggu"])
             + "".join(_baris_sesi(s) for s in view["sesi"]))
    if not baris:
        return ""
    return ('<section class="admin-kartu kap-kartu" aria-labelledby="h-keputusan"><div class="admin-kartu-kepala">'
            '<h2 id="h-keputusan">Perlu keputusan</h2><span class="kap-tanda">%d</span></div>'
            '<ul class="kap-daftar kap-antrean">%s</ul><p class="admin-meta">%s</p></section>'
            % (view["jumlah"], baris, _e(COPY_TAWAR)))
