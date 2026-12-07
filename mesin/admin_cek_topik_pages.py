"""Renderer HTML murni halaman admin "Topik Cek Kemampuan" (tanpa JS, tanpa DB, tanpa tulis langsung).

Tampilan mengikuti mockup "Admin Jagomat baru" (`L.topik`): SATU tabel dengan SATU baris per kelas.
Semua isi diturunkan dari `cek_gratis_skor` (topik per kelas), `topik_awam`/`kurikulum_override` (label yang dilihat
orang tua) dan registri `topics` (nama resmi, id template); tidak ada topik, nama, atau angka yang ditulis
tangan di sini. Jumlah soal per kelas dikirim pemanggil (`jumlah`) karena sakelar blueprint dibaca dari DB;
tanpa `jumlah`, dipakai bawaan `cek_gratis_skor.JUMLAH_SOAL`.

Satu-satunya yang bisa diubah admin di halaman ini adalah label untuk orang tua. "Ubah label" per kelas membuka
`<details>` berisi tautan "Ubah label" per topik kelas itu. `?ubah=<topik_id>` membuka form label topik itu
(form yang sama dengan `/admin/kurikulum/label`) di kelas pertama yang memuat topik itu, tanpa JavaScript.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple
from urllib.parse import urlencode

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
KOLOM_ANGKA = "Soal"
KEPALA_TABEL = ("Kelas", "Topik", COPY_LABEL_BARIS, KOLOM_ANGKA, "Aksi")
CATATAN_TEKNIS = (
    "Contoh jenis soal diambil dari susunan lembar topik di level kelas itu "
    "(maksimal %d per topik); cek sungguhan memilih soal dari topik tersebut. "
    "Nama jenis soal ditampilkan sebagai id template. Nama resmi paket topik dan id topik "
    "dipakai di lembar soal dan penilaian guru." % MAKS_CONTOH_PER_TOPIK
)
_TOMBOL_UBAH = '<summary class="admin-tombol admin-tombol-sekunder admin-tombol-kecil">Ubah label</summary>'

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


def url_ubah(topik_id: str) -> str:
    """URL halaman ini dengan satu baris label terbuka (`?ubah=<topik_id>`), tanpa JavaScript."""
    return "%s?%s" % (RUTE, urlencode({KUNCI_UBAH: topik_id}))


def url_ubah_penuh(topik_id: str) -> str:
    """URL halaman ubah label penuh (dipakai sesi baca-saja tanpa token form)."""
    return "%s?%s" % (RUTE_LABEL, urlencode({"topik": topik_id}))


def _sel_kelas(kelas: int, dasar_aktif: bool) -> str:
    """Kolom Kelas; kelas dasar yang belum tersedia (sakelar materi dasar mati) diberi teks redup kecil."""
    if kelas in KELAS_DASAR and not dasar_aktif:
        return '%s <span class="admin-meta">%s</span>' % (e("Kelas %d" % kelas), e(LABEL_BELUM_TERSEDIA))
    return e("Kelas %d" % kelas)


def _label_efektif(label: Mapping[str, ItemLabel], topik_id: str) -> str:
    item = label.get(topik_id)
    return "—" if item is None else item.efektif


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


def _tautan_ubah(topik_id: str, boleh_ubah: bool) -> str:
    """Tautan "Ubah label" per topik: sesi bertoken membuka form di halaman ini, sesi baca-saja ke halaman penuh."""
    if boleh_ubah:
        href = "%s#label-%s" % (url_ubah(topik_id), topik_id)
    else:
        href = url_ubah_penuh(topik_id)
    return '<a class="admin-tautan admin-tautan-kecil" href="%s">Ubah label</a>' % e(href)


def _blok_topik(topik_id: str, item: Optional[ItemLabel], terbuka: bool, token: Optional[TokenLabel],
                boleh_ubah: bool) -> str:
    """Satu topik di dalam "Ubah label" kelasnya: nama ramah, sumber label, lalu form (bila terbuka) atau tautan."""
    buka_form = terbuka and item is not None and token is not None
    isi = _form_label(item, token) if buka_form else _tautan_ubah(topik_id, boleh_ubah)
    id_blok = ' id="label-%s"' % e(topik_id) if buka_form else ""
    return ('<div class="admin-topik-blok"%s><p><strong>%s</strong> <span class="admin-meta">%s</span></p>%s</div>'
            % (id_blok, e(nama_ramah(topik_id)), e(_sumber_label(item)), isi))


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
    """Rincian teknis kelas: id dan nama resmi tiap topik serta contoh jenis soal, terlipat."""
    isi = "".join(_rincian_topik(t, kelas) for t in topik_kelas(kelas))
    return ('<details class="admin-lipat-kecil"><summary>Rincian teknis</summary><ul>%s</ul>'
            '<p class="admin-meta">%s</p></details>' % (isi, e(CATATAN_TEKNIS)))


def _aksi_kelas(kelas: int, label: Mapping[str, ItemLabel], ubah: Optional[str], token: Optional[TokenLabel],
                boleh_ubah: bool) -> str:
    """Kolom Aksi: "Ubah label" membuka <details> berisi satu blok per topik kelas itu, lalu rincian teknis."""
    buka = " open" if ubah is not None else ""
    blok = "".join(_blok_topik(t, label.get(t), t == ubah, token, boleh_ubah) for t in topik_kelas(kelas))
    return ('<details class="admin-aksi-ubah admin-topik-kelas"%s>%s%s%s</details>'
            % (buka, _TOMBOL_UBAH, blok, _rincian_kelas(kelas)))


def _baris_kelas(kelas: int, dasar_aktif: bool, jumlah: Optional[Mapping[int, int]],
                 label: Mapping[str, ItemLabel], ubah: Optional[str], token: Optional[TokenLabel],
                 boleh_ubah: bool) -> str:
    """Satu baris per kelas: Kelas | Topik (dipisah " · ") | Label (dipisah ", ") | Soal (rata kanan) | Aksi."""
    topik = topik_kelas(kelas)
    sel = (
        (_sel_kelas(kelas, dasar_aktif), ""),
        (e(" · ".join(nama_ramah(t) for t in topik)), ""),
        (e(", ".join(_label_efektif(label, t) for t in topik)), ""),
        (e(str(jumlah_soal(kelas, jumlah))), ' data-angka=""'),
        (_aksi_kelas(kelas, label, ubah, token, boleh_ubah), ""),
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


def _kelas_pertama_memuat(daftar_kelas: tuple, ubah: Optional[str]) -> Optional[int]:
    """Kelas pertama yang memuat topik `ubah`: hanya di sana form labelnya dibuka (id `label-<topik>` unik)."""
    if ubah is None:
        return None
    return next((k for k in daftar_kelas if ubah in topik_kelas(k)), None)


def _catatan() -> str:
    return ('<p class="admin-meta">%s %s <a class="admin-tautan admin-tautan-kecil" href="%s">Buka Kurikulum</a></p>'
            % (e(COPY_CATATAN), e(COPY_TAUTAN_KURIKULUM), RUTE_KURIKULUM))


def halaman(dasar_aktif: bool, *, kelas=None, label=None, ubah=None, token_label=None, boleh_ubah=False,
            jumlah: Optional[Mapping[int, int]] = None) -> str:
    """Isi halaman: SATU tabel, SATU baris per kelas (mockup `L.topik`), plus satu baris catatan kecil.

    `ubah` = topik yang form labelnya dibuka; `token_label` = (csrf, tinjauan) untuk form itu.
    """
    daftar_kelas = tuple(kelas or KELAS_CEK)
    peta_label = label or {}
    kelas_buka = _kelas_pertama_memuat(daftar_kelas, ubah)
    baris = "".join(
        _baris_kelas(k, dasar_aktif, jumlah, peta_label, ubah if k == kelas_buka else None,
                     token_label, boleh_ubah)
        for k in daftar_kelas
    )
    return _tabel(baris) + _catatan()
