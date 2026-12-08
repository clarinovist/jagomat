"""Renderer HTML murni halaman admin "Topik Cek Kemampuan" (tanpa JavaScript, tanpa DB, tanpa tulis langsung).

Tampilan mengikuti mockup "Admin Jagomat baru" (`L.topik`): SATU tabel dengan SATU baris per kelas.
Semua isi diturunkan dari `cek_gratis_skor` (topik per kelas), `topik_awam`/`kurikulum_override` (label yang dilihat
orang tua) dan registri `topics` (nama resmi, id template); tidak ada topik, nama, atau angka yang ditulis
tangan di sini. Jumlah soal per kelas dikirim pemanggil (`jumlah`) karena sakelar blueprint dibaca dari DB;
tanpa `jumlah`, dipakai bawaan `cek_gratis_skor.JUMLAH_SOAL`.

Satu-satunya yang bisa diubah admin di halaman ini adalah label untuk orang tua. "Ubah label" per kelas membuka
form label untuk SETIAP topik kelas itu di sel Label (per topik, bukan label gabungan). `?ubah=<kelas>` membuka
baris itu tanpa JavaScript. Rincian teknis per kelas ada di lipatan di bawah tabel.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple
from urllib.parse import urlencode

import admin_pola
import cek_gratis_skor as skor
import topics
import topik_awam
from admin_komponen import e
from kurikulum_override import MAKS_LABEL, SUMBER_ADMIN, ItemLabel

RUTE = "/admin/cek-topik"
RUTE_KURIKULUM = "/admin/kurikulum"
RUTE_LABEL = "/admin/kurikulum/label"
KUNCI_UBAH = "ubah"
KELAS_CEK = (1, 2, 3, 4, 5, 6)
KELAS_DASAR = (1, 2)
MAKS_CONTOH_PER_TOPIK = 4
LABEL_BELUM_TERSEDIA = "Belum tersedia"
LABEL_UBAH = "Ubah label"
COPY_KEPALA = (
    "Topik soal cek gratis per kelas (15–20 soal). Topik diubah lewat rilis; label yang dilihat orang tua "
    "bisa diubah di sini."
)
COPY_CATATAN = (
    "Yang bisa diubah admin hanya label yang dilihat orang tua. Soal, jumlah soal, dan topik per "
    "kelas diubah lewat rilis."
)
COPY_TAUTAN_KURIKULUM = "Kurikulum per kelas dan detail CP ada di halaman Kurikulum."
COPY_LABEL_BARIS = "Label untuk orang tua"
COPY_BANTUAN = (
    "Tulis label baru, 1-%d karakter. Label tidak boleh sama dengan label topik lain "
    "(huruf besar-kecil dianggap sama) atau dengan nama resmi sebuah topik." % MAKS_LABEL
)
COPY_GALAT = "Data topik belum bisa dibaca dari server ini. Tidak ada yang diubah."
KOLOM_ANGKA = "Soal"
KEPALA_TABEL = ("Kelas", "Topik", COPY_LABEL_BARIS, KOLOM_ANGKA, "Aksi")
CATATAN_TEKNIS = (
    "Contoh jenis soal diambil dari susunan lembar topik di level kelas itu "
    "(maksimal %d per topik); cek sungguhan memilih soal dari topik tersebut. "
    "Nama jenis soal ditampilkan sebagai id template. Nama resmi paket topik dan id topik "
    "dipakai di lembar soal dan penilaian guru." % MAKS_CONTOH_PER_TOPIK
)

TokenLabel = Tuple[str, str]


def topik_kelas(kelas: int) -> tuple:
    """Id topik cek untuk satu kelas; kelas 1–2 memakai satu topik dasar."""
    if kelas in KELAS_DASAR:
        return (skor.TOPIK_DASAR,)
    return skor.topik_untuk_kelas(kelas)


def jumlah_soal(kelas: int, jumlah: Optional[Mapping[int, int]]) -> int:
    """Jumlah soal cek satu kelas: dari `jumlah` (sudah memperhitungkan sakelar), selain itu bawaan."""
    if jumlah is None:
        return skor.JUMLAH_SOAL
    return jumlah.get(kelas, skor.JUMLAH_SOAL)


def contoh_template(topik_id: str, kelas: int) -> tuple:
    """Template unik (urutan komposisi) milik topik di level `P{kelas}`; kosong bila level tak ada."""
    level = "P%d" % kelas
    paket = topics.ambil(topik_id)
    writer = paket.writer_efektif()
    sumber = paket.komposisi if writer is None else writer
    if level not in sumber:
        return ()
    unik = tuple(dict.fromkeys(sumber[level]))
    return unik[:MAKS_CONTOH_PER_TOPIK]


def nama_ramah(topik_id: str) -> str:
    """Nama untuk pembaca awam dari `topik_awam`; bila tak ada, nama resmi registri, lalu id."""
    try:
        return topik_awam.nama(topik_id)
    except KeyError:
        pass
    try:
        return topics.ambil(topik_id).nama
    except KeyError:
        return topik_id


def url_ubah(kelas: int) -> str:
    """URL halaman ini dengan baris satu kelas terbuka (`?ubah=<kelas>`), tanpa JavaScript."""
    return "%s?%s" % (RUTE, urlencode({KUNCI_UBAH: kelas}))


def url_ubah_penuh(topik_id: str) -> str:
    """URL halaman ubah label penuh (dipakai sesi baca-saja tanpa token form)."""
    return "%s?%s" % (RUTE_LABEL, urlencode({"topik": topik_id}))


def _sel_kelas(kelas: int, dasar_aktif: bool) -> str:
    """Kolom Kelas; kelas dasar yang belum tersedia (sakelar materi dasar mati) diberi teks redup kecil."""
    if kelas in KELAS_DASAR and not dasar_aktif:
        return '%s <span class="admin-meta">%s</span>' % (e("Kelas %d" % kelas), e(LABEL_BELUM_TERSEDIA))
    return e("Kelas %d" % kelas)


def _sumber_label(item: Optional[ItemLabel]) -> str:
    if item is None:
        return "belum ada label."
    if item.sumber != SUMBER_ADMIN:
        return "Sumber: bawaan kode."
    return "Sumber: diubah admin, revisi %d." % item.revisi


def _form_label(item: ItemLabel, token: TokenLabel) -> str:
    csrf, tinjauan = token
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label>%s<input type="text" name="label" value="%s" maxlength="%d" required autocomplete="off"></label>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required '
        'autocomplete="current-password"></label>'
        '<p class="admin-meta">%s</p>'
        '<button class="admin-tombol" type="submit">Simpan label</button>'
        '<a class="admin-tautan" href="%s">Tutup</a></form>'
    ) % (
        RUTE_LABEL, e(csrf), e(tinjauan), e(COPY_LABEL_BARIS), e(item.efektif), MAKS_LABEL,
        e(COPY_BANTUAN), RUTE,
    )


def _sel_label(topik_id: str, item: Optional[ItemLabel], token: Optional[TokenLabel]) -> str:
    """Sel Label untuk satu topik: label dan sumbernya; bila baris kelasnya terbuka, form label topik itu."""
    if token is not None and item is not None:
        return ('<div class="admin-topik-blok"><p><strong>%s</strong></p>%s</div>'
                % (e(nama_ramah(topik_id)), _form_label(item, token)))
    teks = "—" if item is None else item.efektif
    return ('<div class="admin-topik-blok">%s<br><span class="admin-meta">%s</span></div>'
            % (e(teks), e(_sumber_label(item))))


def _aksi_kelas(kelas: int, terbuka: bool, boleh_ubah: bool) -> str:
    """Tombol kecil "Ubah label" per kelas (mockup); baris yang sedang terbuka tidak menampilkannya."""
    if terbuka:
        return ""
    alamat = url_ubah(kelas) if boleh_ubah else url_ubah_penuh(topik_kelas(kelas)[0])
    return admin_pola.tombol_baris(LABEL_UBAH, alamat)


def _baris_kelas(kelas: int, dasar_aktif: bool, jumlah: Optional[Mapping[int, int]],
                 label: Mapping[str, ItemLabel], token_kelas: Mapping[str, TokenLabel], boleh_ubah: bool) -> str:
    """Satu baris per kelas: Kelas | Topik (dipisah " · ") | Label per topik | Soal (rata kanan) | Aksi."""
    topik = topik_kelas(kelas)
    sel = (
        (_sel_kelas(kelas, dasar_aktif), ""),
        (e(" · ".join(nama_ramah(t) for t in topik)), ""),
        ("".join(_sel_label(t, label.get(t), token_kelas.get(t)) for t in topik), ""),
        (e(str(jumlah_soal(kelas, jumlah))), ' data-angka=""'),
        (_aksi_kelas(kelas, bool(token_kelas), boleh_ubah), ""),
    )
    return "<tr>%s</tr>" % "".join(
        '<td data-l="%s"%s>%s</td>' % (e(kolom), atribut, isi) for kolom, (isi, atribut) in zip(KEPALA_TABEL, sel))


def _kepala_tabel() -> str:
    return "".join(
        '<th scope="col"%s>%s</th>' % (' data-angka=""' if kolom == KOLOM_ANGKA else "", e(kolom))
        for kolom in KEPALA_TABEL)


def _tabel(baris: str) -> str:
    return ('<section class="admin-kartu admin-kartu-tabel admin-topik-tabel">'
            '<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Topik per kelas">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            '</div></section>' % (_kepala_tabel(), baris))


def _rincian_topik(topik_id: str, kelas: int) -> str:
    try:
        resmi = topics.ambil(topik_id).nama
        contoh = contoh_template(topik_id, kelas)
    except KeyError:
        return '<li><strong>%s</strong> <span class="admin-meta">(tidak terdaftar)</span></li>' % e(topik_id)
    jenis = ", ".join("<code>%s</code>" % e(t) for t in contoh) or "—"
    return (
        '<li><strong>%s</strong> <span class="admin-meta"><code>%s</code></span>'
        '<br><span class="admin-meta">Contoh jenis soal: %s</span></li>'
    ) % (e(resmi), e(topik_id), jenis)


def _rincian_kelas(kelas: int) -> str:
    """Rincian teknis satu kelas (mockup): id dan nama resmi tiap topik serta contoh jenis soal, terlipat."""
    isi = "".join(_rincian_topik(t, kelas) for t in topik_kelas(kelas))
    return ('<details class="admin-lipat-kecil"><summary>Rincian teknis · Kelas %d</summary><ul>%s</ul>'
            '<p class="admin-meta">%s</p></details>' % (kelas, isi, e(CATATAN_TEKNIS)))


def _catatan() -> str:
    return ('<p class="admin-meta">%s %s <a class="admin-tautan admin-tautan-kecil" href="%s">Buka Kurikulum</a></p>'
            % (e(COPY_CATATAN), e(COPY_TAUTAN_KURIKULUM), RUTE_KURIKULUM))


def _token_kelas(kelas: int, ubah: Optional[int], token_label: Optional[Mapping[str, TokenLabel]]) -> dict:
    """Token form label untuk topik kelas yang dibuka; kelas lain, atau sesi baca-saja, tidak punya form."""
    if ubah != kelas or not token_label:
        return {}
    return {t: token_label[t] for t in topik_kelas(kelas) if t in token_label}


def galat_halaman() -> str:
    """Isi saat data topik tak terbaca: kartu galat dengan tombol Coba lagi (mockup `galatKartu`)."""
    return admin_pola.galat_kartu("Topik tidak bisa dimuat", COPY_GALAT)


def halaman(dasar_aktif: bool, *, kelas=None, label=None, ubah: Optional[int] = None,
            token_label: Optional[Mapping[str, TokenLabel]] = None, boleh_ubah=False,
            jumlah: Optional[Mapping[int, int]] = None) -> str:
    """Isi halaman: SATU tabel, SATU baris per kelas (mockup `L.topik`), rincian teknis terlipat, dan catatan.

    `ubah` = kelas yang baris labelnya dibuka; `token_label` = {topik_id: (csrf, tinjauan)} untuk form tiap topik.
    """
    daftar_kelas = tuple(kelas or KELAS_CEK)
    peta_label = label or {}
    baris = "".join(
        _baris_kelas(k, dasar_aktif, jumlah, peta_label, _token_kelas(k, ubah, token_label), boleh_ubah)
        for k in daftar_kelas
    )
    rincian = "".join(_rincian_kelas(k) for k in daftar_kelas)
    return _tabel(baris) + rincian + _catatan()
