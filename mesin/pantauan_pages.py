"""Renderer kartu pantauan di `/admin/laporan`: corong keluarga dan hasil Cek per materi. Baca-saja, tanpa JavaScript.

Memakai pola `admin-tabel-kartu`; semua teks sel di-escape. Angka yang tidak bisa dipastikan tampil "—", bukan 0.
"""
from __future__ import annotations

import html

import admin_labels as L
import admin_pola
import design_tokens as T
import pantauan_corong as baca
from daftar_ortu_pages import PILIHAN_TUJUAN

RUTE = "/admin/laporan"
JUDUL_CORONG = "Corong keluarga"
JUDUL_SUMBER = "Per sumber tautan (30 hari)"
JUDUL_TUJUAN = "Per tujuan (30 hari)"
JUDUL_MATERI = "Hasil Cek per materi"
CATATAN_CORONG = ("Hanya akun orang tua (sejak 24 Des 2026), menurut tanggal daftar; akun yang dihapus ikut hilang. "
                  "Kembali = ada kegiatan anak setelah hari daftar, termasuk Cek pertama.")
CATATAN_SUMBER = ("Kunjungan adalah hitungan kunjungan halaman, bukan orang. Sumber hanya terbaca dari tautan bertanda, "
                  "misalnya ?dari=ig; tautan tanpa tanda masuk Langsung.")
GAYA_CATATAN = "margin:0;padding:%s %s" % (T.SP_3, T.SP_4)
BATAS_ANAK_SEDIKIT = 5
CATATAN_SEDIKIT = "Data masih sedikit"
TIDAK_ADA = "—"
LABEL_SUMBER = {"langsung": "Langsung", "ig": "Instagram", "tiktok": "TikTok", "yt": "YouTube", "wa": "WhatsApp",
                "google": "Google", "guru": "Guru", "lain": "Lain", "iklan": "Iklan Meta", None: "Tidak tercatat"}
LABEL_TUJUAN = {**dict(PILIHAN_TUJUAN), None: "Belum diisi"}
TAHAP = (("Daftar", "daftar"), ("Mulai cek", "mulai"), ("Selesai cek", "selesai"), ("Kembali", "kembali"),
         ("Bayar", "bayar"))
GAYA_HALAMAN = "display:grid;gap:%s;margin-top:%s" % (T.SP_5, T.SP_5)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _nilai(angka) -> str:
    return TIDAK_ADA if angka is None else str(angka)


def _sel(label: str, nilai: str, angka: bool) -> str:
    return '<td%s data-l="%s">%s</td>' % (" data-angka" if angka else "", _e(label), _e(nilai))


def _tabel(judul: str, kolom: tuple, baris: list, catatan: str = "") -> str:
    """`kolom` = ((label, angka?), ...); `baris` = daftar isi sel mentah seurutan kolom."""
    kepala = "".join('<th scope="col"%s>%s</th>' % (" data-angka" if angka else "", _e(label))
                     for label, angka in kolom)
    isi = "".join("<tr>%s</tr>" % "".join(_sel(k[0], nilai, k[1]) for k, nilai in zip(kolom, satu))
                  for satu in baris)
    bawah = '<p class="admin-meta" style="%s">%s</p>' % (GAYA_CATATAN, _e(catatan)) if catatan else ""
    return (
        '<section class="admin-kartu admin-kartu-tabel" aria-label="%s">'
        '<div class="admin-kartu-kepala"><h2>%s</h2></div>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        "%s</section>" % (_e(judul), _e(judul), _e(judul), kepala, isi, bawah))


def _tahap(angka: baca.Angka) -> list:
    return [_nilai(getattr(angka, nama)) for _label, nama in TAHAP]


def _kolom_tahap() -> tuple:
    return tuple((label, True) for label, _nama in TAHAP)


def _tabel_corong(corong: baca.Corong) -> str:
    kolom = (("Tahap", False),) + tuple(("%d hari" % hari, True) for hari, _angka in corong.per_hari)
    baris = [[label] + [_nilai(getattr(angka, nama)) for _hari, angka in corong.per_hari] for label, nama in TAHAP]
    return _tabel(JUDUL_CORONG, kolom, baris, CATATAN_CORONG)


def _tabel_sumber(corong: baca.Corong) -> str:
    kolom = ((("Sumber", False), ("Kunjungan depan", True), ("Kunjungan daftar", True), ("Halaman TKA", True),
              ("Mulai tryout", True), ("Selesai tryout", True)) + _kolom_tahap())
    baris = [[LABEL_SUMBER[b.kunci], _nilai(b.landing), _nilai(b.daftar_halaman), _nilai(b.tka),
              _nilai(b.tryout_mulai), _nilai(b.tryout_selesai)] + _tahap(b.angka)
             for b in corong.per_sumber]
    return _tabel(JUDUL_SUMBER, kolom, baris, CATATAN_SUMBER)


def _tabel_tujuan(corong: baca.Corong) -> str:
    baris = [[LABEL_TUJUAN[b.kunci]] + _tahap(b.angka) for b in corong.per_tujuan]
    return _tabel(JUDUL_TUJUAN, (("Tujuan", False),) + _kolom_tahap(), baris)


def kartu_perjalanan(kartu: baca.Kartu) -> str:
    if kartu.galat:
        return admin_pola.galat_kartu("Corong keluarga tidak bisa dimuat", kartu.galat, RUTE)
    if kartu.isi.kosong:
        return admin_pola.kosong(
            "Belum ada data perjalanan",
            "Angka muncul setelah ada kunjungan halaman atau pendaftaran orang tua dalam 30 hari terakhir.")
    return _tabel_corong(kartu.isi) + _tabel_sumber(kartu.isi) + _tabel_tujuan(kartu.isi)


def _baris_materi(b: baca.BarisMateri) -> list:
    tahun, bulan = int(b.bulan[:4]), int(b.bulan[5:])
    persen = "%d%%" % round(100 * b.benar / b.total) if b.total else TIDAK_ADA
    return ["%s %d" % (L.BULAN_PENUH[bulan - 1], tahun), str(b.kelas) if b.kelas else "Tidak diketahui", b.materi,
            str(b.anak), persen, CATATAN_SEDIKIT if b.anak < BATAS_ANAK_SEDIKIT else ""]


def kartu_materi(kartu: baca.Kartu) -> str:
    if kartu.galat:
        return admin_pola.galat_kartu("Hasil Cek per materi tidak bisa dimuat", kartu.galat, RUTE)
    if not kartu.isi:
        return admin_pola.kosong(
            "Belum ada hasil Cek", "Rekap per materi bulan ini dan bulan lalu muncul setelah cek yang selesai dicatat.")
    kolom = (("Bulan", False), ("Kelas", False), ("Materi", False), ("Anak", True), ("Persen benar", True),
             ("Catatan", False))
    return _tabel(JUDUL_MATERI, kolom, [_baris_materi(b) for b in kartu.isi])


def bagian(corong: baca.Kartu, materi: baca.Kartu) -> str:
    """Semua kartu pantauan dalam satu kolom di bawah kartu uang."""
    return '<div style="%s">%s%s</div>' % (GAYA_HALAMAN, kartu_perjalanan(corong), kartu_materi(materi))
