"""Lembar ganti ke Mini Class, jeda, atau berhenti lewat admin (C2 g): pilihan GET, pesan terisi, tautan WhatsApp.

Naik paket tetap di aplikasi; turun paket, jeda, dan berhenti lewat admin supaya admin tahu konteksnya. Pesan
hanya memuat nama anak, nama paket, tujuan, alasan (kode dikenal). Tanpa ID anak atau penanda internal apa pun.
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
COPY_BICARAKAN = "Yang bisa dibicarakan"
COPY_BATAL = "Batal"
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


def pesan_admin(nama_anak: str, paket_nama: str, tujuan: str, alasan: Optional[str]) -> str:
    bagian = [f"Halo admin Jagomat, saya Ayah/Bunda {nama_anak} (paket {paket_nama}).",
              f"Saya {TUJUAN_SAH[tujuan]}."]
    if alasan:
        bagian.append(f"Alasan: {alasan}.")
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


def _form_catat(token: str, tujuan: str, alasan: Optional[str]) -> str:
    """K-E: tombol kirim mencatat permintaan dulu (server), lalu membuka WhatsApp admin lewat 303."""
    kode_alasan = next((k for k, v in ALASAN_SAH.items() if v == alasan), "")
    return (f'<form method="post" action="{RUTE_GANTI}"><input type="hidden" name="token" value="{_e(token)}">'
            f'<input type="hidden" name="tujuan" value="{_e(tujuan)}">'
            f'<input type="hidden" name="alasan" value="{_e(kode_alasan)}">'
            f'<button class="ortu-tombol-st" type="submit">{_e(COPY_KIRIM)}</button></form>')


def _pratinjau(nama_anak, les, tujuan, alasan, nomor_url, token=None) -> str:
    pesan = pesan_admin(nama_anak, les.paket_nama, tujuan, alasan)
    if token is not None:
        tombol = _form_catat(token, tujuan, alasan)
    else:
        tombol = (f'<a class="ortu-tombol-st" href="{_e(tautan_wa(nomor_url, pesan))}">{_e(COPY_KIRIM)}</a>'
                  if nomor_url else f"<p>{_e(COPY_HUBUNGI_TIM)}</p>")
    return f"<p>{_e(COPY_PRATINJAU)}</p><blockquote>{_e(pesan)}</blockquote>{tombol}"


COPY_DIPROSES = "Permintaan Anda sedang diproses admin"
COPY_DITAHAN = ("Tagihan paket berikutnya: Ditahan. Tagihan baru belum bisa dibuat atau dibayar sampai admin selesai "
                "memproses; admin akan menghubungi Anda lewat WhatsApp.")


def kartu_diproses(permintaan) -> str:
    """Status permintaan terbuka (K-E): Diproses + tagihan berikut Ditahan. Tanpa id atau data lain."""
    if permintaan is None:
        return ""
    return (f'<section class="lg-kartu ortu-diproses-st"><h2>{_e(permintaan.label)}: Diproses</h2>'
            f"<p>{_e(COPY_DIPROSES)} (sejak {_e(waktu_singkat(permintaan.dibuat))}).</p>"
            f"<p><strong>{_e(COPY_DITAHAN)}</strong></p></section>")


def waktu_singkat(baku: str) -> str:
    from pesanan_transfer_pages import waktu_wib
    return waktu_wib(baku)


def _isi(nama_anak, les, tujuan, alasan, nomor_url, token=None, permintaan=None) -> str:
    if permintaan is not None:
        return kartu_diproses(permintaan)
    if les is None:
        return f"<p>{_e(COPY_TANPA_PAKET)}</p>"
    tujuan_tampil = _pilihan_tujuan(les)
    if tujuan is None:
        return tujuan_tampil
    return tujuan_tampil + _pilihan_alasan(tujuan) + _pratinjau(nama_anak, les, tujuan, alasan, nomor_url, token)


def _bicarakan() -> str:
    """Topik yang bisa dibicarakan dengan admin (label alasan yang sudah ada; tanpa data baru)."""
    butir = "".join(f"<li>{_e(label)}</li>" for label in ALASAN_SAH.values())
    return f'<h3>{_e(COPY_BICARAKAN)}</h3><ul>{butir}</ul>'


def _bungkus(isi: str) -> bytes:
    """`isi` masuk ke kerangka paket murid (`kelas_pages.bungkus_alur` sudah memasang judul halaman)."""
    badan = (f"<h2>{_e(JUDUL)}</h2><p>{_e(COPY_PENGANTAR)}</p>{_bicarakan()}{isi}"
             f'<p class="lg-kembali"><a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(RUTE)}">'
             f'{_e(COPY_BATAL)}</a></p>')
    return kelas_pages.bungkus_alur(badan)


def halaman(nama_anak: str, les, tujuan, alasan, nomor_url, *, token=None, permintaan=None) -> bytes:
    """Lembar ganti. `les` None = tanpa paket aktif; `nomor_url` None = tanpa tombol WhatsApp (ajak hubungi tim).
    `token` diisi (sakelar K-E hidup) = tombol kirim berupa form POST yang mencatat permintaan; `permintaan` terbuka =
    hanya status Diproses/Ditahan."""
    return _bungkus(_isi(nama_anak, les, tujuan, alasan, nomor_url, token, permintaan))


def halaman_terkunci() -> bytes:
    """Tirai PIN tertutup: tanpa data anak, tanpa tautan WhatsApp."""
    return _bungkus(f"<p>{_e(COPY_TERKUNCI)}</p>")
