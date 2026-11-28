"""Lembar ganti ke Mini Class, jeda, atau berhenti lewat admin (C2 g): pilihan GET, pesan terisi, tautan WhatsApp.

Naik paket tetap di aplikasi; turun paket, jeda, dan berhenti lewat admin supaya admin tahu konteksnya. Pesan
hanya memuat nama anak, nama paket, tujuan, alasan (kode dikenal), dan penanda "Kode" (id anak, bukan token).
Tanpa token tautan, tanpa nomor orang tua, tanpa data lain. Nomor admin dari `support_settings` (dipanggil saja).
"""
from __future__ import annotations

import html
import urllib.parse
from typing import Optional

import kelas_pages
import orang_tua_kartu_les_baca as baca
import orang_tua_style
import paket_belajar_katalog as katalog

RUTE_GANTI = "/murid/paket/ganti"
TUJUAN_MINI = "mini"
TUJUAN_JEDA = "jeda"
TUJUAN_SAH = {TUJUAN_MINI: "ingin ganti ke Mini Class", TUJUAN_JEDA: "ingin jeda atau berhenti dulu"}
ALASAN_SAH = {"biaya": "Biaya", "jadwal": "Jadwal tidak cocok", "teman": "Ingin belajar bareng teman",
              "lainnya": "Lainnya"}
JUDUL = "Ganti paket lewat admin"
COPY_PENGANTAR = ("Naik paket bisa langsung di aplikasi. Untuk turun paket, jeda, atau berhenti, pesan admin "
                  "lewat WhatsApp sudah terisi supaya admin tahu konteksnya.")
COPY_TANPA_PAKET = "Belum ada paket aktif untuk dipindah atau dijeda."
COPY_PILIH_ALASAN = "Alasannya (boleh dilewati)"
COPY_LEWATI = "Lewati"
COPY_PRATINJAU = "Pesan yang akan terkirim"
COPY_KIRIM = "Lanjut ke WhatsApp admin"
COPY_HUBUNGI_TIM = "Nomor WhatsApp admin belum tersedia. Hubungi tim lewat aplikasi."
COPY_TERKUNCI = "Halaman ini terkunci PIN. Minta Ayah/Bunda membuka Halaman Ayah/Bunda dulu."
COPY_KEMBALI = "Kembali ke halaman Ayah/Bunda"
LABEL_TUJUAN = {TUJUAN_MINI: "Ganti ke Mini Class", TUJUAN_JEDA: "Jeda atau berhenti"}
RUTE = orang_tua_style.RUTE


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def pilih_tujuan(nilai) -> Optional[str]:
    return nilai if nilai in TUJUAN_SAH else None


def pilih_alasan(nilai) -> Optional[str]:
    return ALASAN_SAH.get(nilai)


def tautan(tujuan: str, alasan: Optional[str] = None) -> str:
    kueri = {"tujuan": tujuan}
    if alasan is not None:
        kueri["alasan"] = alasan
    return RUTE_GANTI + "?" + urllib.parse.urlencode(kueri)


def pilih_dari_kueri(jalur_penuh: str) -> tuple:
    """(tujuan, alasan) yang sah dari kueri; nilai asing dibuang (None), tanpa galat."""
    kueri = urllib.parse.parse_qs(urllib.parse.urlsplit(jalur_penuh or "").query)
    tujuan = pilih_tujuan((kueri.get("tujuan") or [""])[0])
    alasan_kode = (kueri.get("alasan") or [""])[0]
    alasan = pilih_alasan(alasan_kode) if tujuan else None
    return tujuan, alasan


def pesan_admin(nama_anak: str, paket_nama: str, tujuan: str, alasan: Optional[str], kode: str) -> str:
    bagian = [f"Halo admin Jagomat, saya Ayah/Bunda {nama_anak} (paket {paket_nama}).",
              f"Saya {TUJUAN_SAH[tujuan]}."]
    if alasan:
        bagian.append(f"Alasan: {alasan}.")
    bagian.append(f"Kode: {kode}")
    return " ".join(bagian)


def tautan_wa(nomor_url: str, pesan: str) -> str:
    return f"{nomor_url}?text={urllib.parse.quote(pesan, safe='')}"


def _tautan_pilih(tujuan: str) -> str:
    return f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(tautan(tujuan))}">{_e(LABEL_TUJUAN[tujuan])}</a>'


def _pilihan_tujuan(les: baca.Les) -> str:
    tujuan = [TUJUAN_MINI] if les.paket_kode == katalog.KODE_PRIVATE else []
    tujuan.append(TUJUAN_JEDA)
    return "".join(_tautan_pilih(t) for t in tujuan)


def _pilihan_alasan(tujuan: str) -> str:
    tautan_alasan = [f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" '
                     f'href="{_e(tautan(tujuan, kode))}">{_e(label)}</a>' for kode, label in ALASAN_SAH.items()]
    tautan_alasan.append(f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(tautan(tujuan))}">'
                         f'{_e(COPY_LEWATI)}</a>')
    return f"<p>{_e(COPY_PILIH_ALASAN)}</p>" + "".join(tautan_alasan)


def _pratinjau(nama_anak, les, tujuan, alasan, kode, nomor_url) -> str:
    pesan = pesan_admin(nama_anak, les.paket_nama, tujuan, alasan, kode)
    tombol = (f'<a class="ortu-tombol-st" href="{_e(tautan_wa(nomor_url, pesan))}">{_e(COPY_KIRIM)}</a>'
              if nomor_url else f"<p>{_e(COPY_HUBUNGI_TIM)}</p>")
    return f"<p>{_e(COPY_PRATINJAU)}</p><blockquote>{_e(pesan)}</blockquote>{tombol}"


def _isi(nama_anak, les, tujuan, alasan, kode, nomor_url) -> str:
    if les is None:
        return f"<p>{_e(COPY_TANPA_PAKET)}</p>"
    tujuan_tampil = _pilihan_tujuan(les)
    if tujuan is None:
        return tujuan_tampil
    return tujuan_tampil + _pilihan_alasan(tujuan) + _pratinjau(nama_anak, les, tujuan, alasan, kode, nomor_url)


def _bungkus(isi: str) -> bytes:
    """`isi` masuk ke kerangka paket murid (`kelas_pages.bungkus_alur` sudah memasang judul halaman)."""
    badan = (f"<h2>{_e(JUDUL)}</h2><p>{_e(COPY_PENGANTAR)}</p>{isi}"
             f'<p class="lg-kembali"><a href="{_e(RUTE)}">{_e(COPY_KEMBALI)}</a></p>')
    return kelas_pages.bungkus_alur(badan)


def halaman(nama_anak: str, les, tujuan, alasan, kode: str, nomor_url) -> bytes:
    """Lembar ganti. `les` None = tanpa paket aktif; `nomor_url` None = tanpa tombol WhatsApp (ajak hubungi tim)."""
    return _bungkus(_isi(nama_anak, les, tujuan, alasan, kode, nomor_url))


def halaman_terkunci() -> bytes:
    """Tirai PIN tertutup: tanpa data anak, tanpa tautan WhatsApp."""
    return _bungkus(f"<p>{_e(COPY_TERKUNCI)}</p>")
