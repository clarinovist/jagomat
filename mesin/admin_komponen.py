"""Komponen markup bersama panel admin; murni, tanpa I/O dan tanpa JavaScript."""
from __future__ import annotations

import html
import re
from typing import Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import admin_labels as L


def e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


COPY_AKAN_DIMATIKAN = (
    "Akan dimatikan (keputusan Pemilik 20 Nov 2026). Layanan ini tidak dipakai di alur yang berjalan sekarang. "
    "Langkah pematian ada di rencana; jangan membuat pengaturan baru di sini."
)


def kartu_akan_dimatikan() -> str:
    """Kartu pemberitahuan di atas halaman layanan yang dijadwalkan mati (plan matikan-kpi-dan-ai, Fase 1)."""
    return '<p class="admin-kartu admin-catatan" role="note">%s</p>' % e(COPY_AKAN_DIMATIKAN)


def opsi(nilai: str, label: str, kini: str) -> str:
    return '<option value="%s"%s>%s</option>' % (
        e(nilai), ' selected' if nilai == kini else "", e(label)
    )




def hidden_filter(filter_data: Mapping[str, str]) -> str:
    return "".join(
        '<input type="hidden" name="%s" value="%s">' % (e(kunci), e(nilai))
        for kunci, nilai in filter_data.items()
        if nilai
    )




def _kontrol_pager(label: str, target: int, *, aktif: bool, section: str, filter_data: Mapping[str, str],
                  via_post: bool, csrf: str, selalu_tampil: bool) -> str:
    """Satu tombol pager; di ujung (tidak ada halaman) tampil nonaktif bila `selalu_tampil`, selain itu dilewati."""
    if not aktif:
        return ('<span class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" aria-disabled="true">%s</span>'
                % e(label)) if selalu_tampil else ""
    if via_post:
        return (
            '<form method="post" action="/admin">'
            '<input type="hidden" name="mode" value="cari"><input type="hidden" name="section" value="%s">%s'
            '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="halaman" value="%d">'
            '<button type="submit">%s</button></form>'
            % (e(section), hidden_filter(filter_data), e(csrf), target, e(label))
        )
    query = {"section": section, "halaman": target}
    query.update({k: v for k, v in filter_data.items() if v})
    kelas = "admin-tombol admin-tombol-sekunder admin-tombol-kecil" if selalu_tampil else "admin-tautan"
    return '<a class="%s" href="/admin?%s">%s</a>' % (kelas, e(urlencode(query)), e(label))


def pager(
    *,
    section: str,
    halaman: int,
    jumlah_halaman: int,
    total: int,
    filter_data: Mapping[str, str],
    via_post: bool,
    csrf: str = "",
    selalu_tampil: bool = False,
    satuan: str = "hasil",
) -> str:
    """Pager daftar. `selalu_tampil` (mockup anak): kedua tombol tampil, yang di ujung nonaktif; `satuan` untuk kaki."""
    if jumlah_halaman <= 1:
        return '<p class="admin-meta">%d %s.</p>' % (total, e(satuan))
    sebelum, sesudah = ("‹ Sebelumnya", "Berikutnya ›") if selalu_tampil else ("Sebelumnya", "Berikutnya")
    kontrol = [
        _kontrol_pager(label, target, aktif=1 <= target <= jumlah_halaman, section=section,
                       filter_data=filter_data, via_post=via_post, csrf=csrf, selalu_tampil=selalu_tampil)
        for target, label in ((halaman - 1, sebelum), (halaman + 1, sesudah))
    ]
    return (
        '<div class="admin-pager"><span>Halaman %d dari %d · %d %s</span><div class="admin-aksi-baca">%s</div></div>'
        % (halaman, jumlah_halaman, total, e(satuan), "".join(kontrol))
    )


def badge_status(status: Sequence[str]) -> str:
    if not status:
        return '<span class="admin-badge">Normal</span>'
    return "".join(
        '<span class="admin-badge%s">%s</span>'
        % (' bien' if kode in ('succeeded', 'ok', 'completed', 'selesai') else ' perhatian', e(L.label_status(kode)))
        for kode in status
    )




def badge_aktif(aktif: bool, teks_aktif: str = "Aktif", teks_mati: str = "Mati") -> str:
    """Penanda status besar untuk kartu pengaturan: hijau bila aktif, netral bila mati."""
    return '<span class="admin-badge admin-status-besar%s">%s</span>' % (
        " bien" if aktif else "", e(teks_aktif if aktif else teks_mati))


def lipat_aksi(ringkasan: str, kelas_ringkasan: str, isi: str) -> str:
    """Tindakan terlipat: `isi` (biasanya form sandi) baru tampil setelah <details> dibuka."""
    return ('<details class="admin-aksi-ubah"><summary class="%s">%s</summary>%s</details>'
            % (e(kelas_ringkasan), e(ringkasan), isi))


TEKS_TUTUP_UBAH = "Sembunyikan"


def teks_meta(teks: str) -> str:
    """Keterangan kecil di baris kartu; teks di-escape."""
    return '<p class="admin-meta">%s</p>' % e(teks)


def baris_aksi(judul: str, keterangan_html: str, label: str, isi_html: str) -> str:
    """Satu baris kartu bergaya sakelar: judul dan keterangan di kiri, tombol ubah terlipat di kanan.

    `keterangan_html` sudah HTML (pakai teks_meta). `isi_html` kosong berarti baca-saja: baris tanpa <details>."""
    aksi = ""
    if isi_html:
        aksi = (
            '<details class="admin-baris-ubah"><summary class="admin-antrean-cta">'
            '<span class="admin-ubah-tutup">%s</span><span class="admin-ubah-buka">%s</span></summary>%s</details>'
            % (e(label), TEKS_TUTUP_UBAH, isi_html)
        )
    return (
        '<li class="admin-sakelar-baris"><div class="admin-sakelar-isi"><strong>%s</strong>%s</div>%s</li>'
        % (e(judul), keterangan_html, aksi)
    )


def kartu_baris(id_: str, judul: str, badge_html: str, baris_html: str, *, isi_atas: str = "",
                judul_id: str = "", judul_depan: str = "") -> str:
    """Kartu bergaya baris (mockup sakelar): kepala judul dan badge, blok isi opsional, lalu daftar baris.

    `judul` di-escape; `judul_depan` (HTML, mis. titik status) ditaruh sebelum judul di dalam h2.
    `baris_html` kosong berarti tanpa daftar baris."""
    atribut_judul = ' id="%s"' % e(judul_id) if judul_id else ""
    aria = ' aria-labelledby="%s"' % e(judul_id) if judul_id else ""
    isi = '<div class="admin-kartu-baris-isi">%s</div>' % isi_atas if isi_atas else ""
    daftar = '<ul class="admin-sakelar-daftar" aria-label="%s">%s</ul>' % (e(judul), baris_html) if baris_html else ""
    return (
        '<section class="admin-kartu admin-kartu-baris" id="%s"%s><div class="admin-sakelar-kepala">'
        '<h2%s>%s%s</h2>%s</div>%s%s</section>'
        % (e(id_), aria, atribut_judul, judul_depan, e(judul), badge_html, isi, daftar)
    )


def waktu(nilai: Optional[str]) -> str:
    return e(L.tanggal(nilai))


TANDA_CARI = re.compile(r"<!--kepala-cari-->(.*?)<!--/kepala-cari-->", re.S)


def kepala_cari(isi: str) -> str:
    """Tandai blok pencarian agar ``halaman_admin`` memindahkannya ke baris judul."""
    return "<!--kepala-cari-->%s<!--/kepala-cari-->" % isi


def pisah_kepala_cari(isi: str) -> Tuple[str, str]:
    """Kembalikan (isi tanpa blok pencarian, blok pencarian atau string kosong)."""
    cocok = TANDA_CARI.search(isi)
    if cocok is None:
        return isi, ""
    return isi[:cocok.start()] + isi[cocok.end():], cocok.group(1)
