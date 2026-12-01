"""Renderer HTML murni halaman admin "Topik Cek Kemampuan" (tanpa JS, tanpa tulis langsung).

Semua isi diturunkan dari `cek_gratis_skor` (topik per kelas, jumlah soal),
`topik_awam`/`kurikulum_override` (label yang dilihat orang tua) dan registri `topics`
(nama resmi, id template); tidak ada topik, nama, atau angka yang ditulis tangan di sini.
Id dan nama resmi ada di "Rincian teknis" per kelas.

Satu-satunya yang bisa diubah admin di halaman ini adalah label untuk orang tua: form
label yang sama dengan halaman `/admin/kurikulum/label` (csrf, tinjauan, label, sandi
admin), disisipkan inline `<details>` per baris. Tanpa JavaScript, hanya satu baris
terbuka: GET `?ubah=<topik_id>` membuka baris itu dan menampilkan formnya; baris lain
hanya menampilkan tautan.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple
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
LABEL_AKTIF = "Aktif"
LABEL_BELUM_TERSEDIA = "Belum tersedia"
COPY_KEPALA = (
    "Topik soal cek gratis per kelas. Topik diubah lewat rilis; label yang dilihat orang tua "
    "bisa diubah di sini."
)
COPY_TAUTAN_KURIKULUM = "Kurikulum per kelas dan detail CP ada di Kurikulum."
COPY_CATATAN = (
    "Yang bisa diubah admin hanya label yang dilihat orang tua. Soal, jumlah soal, dan topik per "
    "kelas diubah lewat rilis."
)
COPY_LABEL_BARIS = "Label untuk orang tua"
COPY_BANTUAN = (
    "Tulis label baru, 1-%d karakter. Label tidak boleh sama dengan label topik lain "
    "(huruf besar-kecil dianggap sama) atau dengan nama resmi sebuah topik." % MAKS_LABEL
)

TokenLabel = Tuple[str, str]


def topik_kelas(kelas: int) -> tuple:
    """Id topik cek untuk satu kelas; kelas 1–2 memakai satu topik dasar."""
    if kelas in KELAS_DASAR:
        return (skor.TOPIK_DASAR,)
    return skor.topik_untuk_kelas(kelas)


def soal_per_topik(kelas: int) -> str:
    """Soal per topik: JUMLAH_SOAL dibagi jumlah topik ('5', atau rentang 'a–b' bila tak habis)."""
    jumlah_topik = len(topik_kelas(kelas))
    bagi, sisa = divmod(skor.JUMLAH_SOAL, jumlah_topik)
    return str(bagi) if sisa == 0 else "%d–%d" % (bagi, bagi + 1)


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


def status_kelas(kelas: int, dasar_aktif: bool) -> tuple:
    """(label, kelas CSS pil); hanya kelas 1–2 (materi dasar) yang bergantung pada sakelar."""
    if kelas in KELAS_DASAR and not dasar_aktif:
        return LABEL_BELUM_TERSEDIA, "perhatian"
    return LABEL_AKTIF, "bien"


def url_ubah(topik_id: str) -> str:
    """URL halaman ini dengan satu baris label terbuka (`?ubah=<topik_id>`), tanpa JavaScript."""
    return "%s?%s" % (RUTE, urlencode({KUNCI_UBAH: topik_id}))


def url_ubah_penuh(topik_id: str) -> str:
    """URL halaman ubah label penuh (dipakai sesi baca-saja tanpa token form)."""
    return "%s?%s" % (RUTE_LABEL, urlencode({"topik": topik_id}))


def _pil_status(kelas: int, dasar_aktif: bool) -> str:
    label, gaya = status_kelas(kelas, dasar_aktif)
    return '<span class="admin-badge %s">%s</span>' % (gaya, e(label))


def _ringkasan_kelas(kelas: int, dasar_aktif: bool) -> str:
    return (
        '<li class="admin-topik-ringkas"><strong>Kelas %d</strong>'
        '<span class="admin-meta">%d topik</span>%s</li>'
        % (kelas, len(topik_kelas(kelas)), _pil_status(kelas, dasar_aktif))
    )


def _sumber_label(item: Optional[ItemLabel]) -> str:
    if item is None:
        return ""
    if item.sumber != SUMBER_ADMIN:
        return "Sumber: bawaan kode."
    return "Sumber: diubah admin, revisi %d." % item.revisi


def _form_label(topik_id: str, item: ItemLabel, token: TokenLabel) -> str:
    csrf, tinjauan = token
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label>%s<input type="text" name="label" value="%s" maxlength="%d" required autocomplete="off"></label>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required '
        'autocomplete="current-password"></label>'
        '<p class="admin-meta">%s %s</p>'
        '<button class="admin-tombol" type="submit">Simpan label</button>'
        '<a class="admin-tautan" href="%s">Tutup</a></form>'
    ) % (
        RUTE_LABEL, e(csrf), e(tinjauan), e(COPY_LABEL_BARIS), e(item.efektif), MAKS_LABEL,
        e(COPY_BANTUAN), e(_sumber_label(item)), RUTE,
    )


def _aksi_label(topik_id: str, item: Optional[ItemLabel], ubah: Optional[str],
                token: Optional[TokenLabel], boleh_ubah: bool) -> str:
    """Tautan "Ubah label" per baris; baris terpilih membuka `<details open>` berisi form label."""
    terbuka = ubah == topik_id and item is not None and token is not None
    if terbuka:
        return (
            '<details class="admin-aksi-ubah admin-topik-label" id="label-%s" open>'
            '<summary class="admin-tombol admin-tombol-sekunder admin-tombol-kecil">Ubah label</summary>'
            '%s</details>' % (e(topik_id), _form_label(topik_id, item, token))
        )
    if boleh_ubah:
        # Topik yang sama bisa muncul di beberapa kelas; tautan menuju form yang terbuka di
        # kemunculan pertama supaya hanya satu baris terbuka.
        href = "%s#label-%s" % (url_ubah(topik_id), topik_id)
    else:
        href = url_ubah_penuh(topik_id)
    return '<a class="admin-tautan admin-tautan-kecil" href="%s">Ubah label</a>' % e(href)


def _item_topik(topik_id: str, kelas: int, item: Optional[ItemLabel], ubah: Optional[str],
                token: Optional[TokenLabel], boleh_ubah: bool) -> str:
    sumber = _sumber_label(item)
    return (
        '<li class="admin-topik-item"><div class="admin-topik-baris">'
        '<span class="admin-topik-nama"><span class="admin-meta">%s</span><strong>%s</strong></span>'
        '<span class="admin-badge">%s soal</span>%s%s</div></li>'
    ) % (
        e(COPY_LABEL_BARIS), e(nama_ramah(topik_id)), e(soal_per_topik(kelas)),
        ('<span class="admin-meta">%s</span>' % e(sumber)) if sumber else "",
        _aksi_label(topik_id, item, ubah, token, boleh_ubah),
    )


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


def _kartu_kelas(kelas: int, dasar_aktif: bool, label: Mapping[str, ItemLabel],
                 ubah: Optional[str], token: Optional[TokenLabel], boleh_ubah: bool) -> str:
    topik = topik_kelas(kelas)
    return (
        '<section class="admin-kartu admin-topik-kelas"><div class="admin-topik-kepala">'
        '<h3>Kelas %d</h3>%s</div><ul class="admin-topik-daftar">%s</ul>'
        '<details class="admin-lipat-kecil"><summary>Rincian teknis</summary><ul>%s</ul>'
        '<p class="admin-meta">%s</p></details></section>'
    ) % (
        kelas, _pil_status(kelas, dasar_aktif),
        "".join(_item_topik(t, kelas, label.get(t), ubah, token, boleh_ubah) for t in topik),
        "".join(_rincian_topik(t, kelas) for t in topik),
        e(CATATAN_TEKNIS),
    )


CATATAN_TEKNIS = (
    "Contoh jenis soal diambil dari susunan lembar topik di level kelas itu "
    "(maksimal %d per topik); cek sungguhan memilih soal dari topik tersebut. "
    "Nama jenis soal ditampilkan sebagai id template. Nama resmi paket topik dan id topik "
    "dipakai di lembar soal dan penilaian guru." % MAKS_CONTOH_PER_TOPIK
)


def halaman(dasar_aktif: bool, *, kelas: Optional[Sequence[int]] = None,
            label: Optional[Mapping[str, ItemLabel]] = None, ubah: Optional[str] = None,
            token_label: Optional[TokenLabel] = None, boleh_ubah: bool = False) -> str:
    """Isi halaman. ``ubah`` = id topik yang baris labelnya terbuka (hanya baris pertama).

    Satu topik bisa dipakai beberapa kelas; form hanya dibuka di kemunculan pertama supaya
    hanya satu baris yang terbuka. ``token_label`` = (csrf, tinjauan) untuk baris itu.
    """
    daftar_kelas = tuple(kelas or KELAS_CEK)
    peta_label = label or {}
    kartu, sisa = [], ubah
    for k in daftar_kelas:
        aktif = sisa if sisa is not None and sisa in topik_kelas(k) else None
        kartu.append(_kartu_kelas(k, dasar_aktif, peta_label, aktif, token_label, boleh_ubah))
        if aktif is not None:
            sisa = None
    return (
        '<p class="admin-meta"><a class="admin-tautan admin-tautan-kecil" href="%s">Buka Kurikulum</a> %s</p>'
        '<section class="admin-kartu"><h2>Ringkasan per kelas</h2>'
        '<p class="admin-meta">%d soal per cek, pilihan ganda.</p>'
        '<ul class="admin-topik-ringkasan" aria-label="Ringkasan topik per kelas">%s</ul></section>'
        '<h2 class="admin-topik-judul">Topik per kelas</h2>%s'
        '<section class="admin-kartu admin-catatan"><p class="admin-meta">%s</p></section>'
    ) % (
        RUTE_KURIKULUM, e(COPY_TAUTAN_KURIKULUM),
        skor.JUMLAH_SOAL,
        "".join(_ringkasan_kelas(k, dasar_aktif) for k in daftar_kelas),
        "".join(kartu),
        e(COPY_CATATAN),
    )
