"""Pola markup bersama panel admin baru (P0): zona bahaya, keadaan kosong, chip, tanggal, dan ID pendek.

Semua fungsi murni: input -> ``str`` HTML, tanpa I/O, tanpa JavaScript, dan tanpa
membaca store. Teks dari pemanggil selalu di-escape; ``isi_html``/``aksi_html``
sengaja diperlakukan sebagai potongan HTML yang sudah aman (dibangun modul lain
lewat helper escape yang sama).

Tabel kartu di HP cukup memakai kelas CSS ``admin-tabel-kartu``: setiap ``<td>``
wajib punya ``data-l`` berisi label kolom, lalu ``admin_style`` mengubah baris
tabel menjadi kartu pada layar <= 640 px. Tidak ada fungsi render khusus untuk
pola itu.
"""
from __future__ import annotations

import html

import admin_labels as L

NADA_CHIP = ("netral", "baik", "perhatian", "bahaya")
KELAS_TABEL_KARTU = "admin-tabel-kartu"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def zona_bahaya(judul: str, isi_html: str) -> str:
    """Kotak merah terpisah untuk aksi yang tidak bisa dibatalkan (pola layar 49/50)."""
    return (
        '<section class="admin-kartu admin-zona-bahaya" aria-label="%s">'
        '<h2>%s</h2>%s</section>' % (_e(judul), _e(judul), isi_html or "")
    )


def kosong(judul: str, kalimat: str, aksi_html: str = "") -> str:
    """Keadaan kosong dengan langkah berikutnya, bukan tabel kosong tanpa petunjuk."""
    aksi = ('<div class="admin-aksi-baca">%s</div>' % aksi_html) if aksi_html else ""
    return (
        '<section class="admin-kartu admin-kosong-kartu admin-kosong-langkah">'
        '<h2>%s</h2><p>%s</p>%s</section>' % (_e(judul), _e(kalimat), aksi)
    )


def galat(judul: str, kalimat: str) -> str:
    """Kotak galat baca: menyebut apa yang gagal tanpa menyamar sebagai daftar kosong (role=alert)."""
    return (
        '<section class="admin-kartu admin-catatan" role="alert">'
        '<h2>%s</h2><p>%s</p></section>' % (_e(judul), _e(kalimat))
    )


def chip(label: str, nada: str = "netral") -> str:
    """Chip status kecil; nada asing jatuh ke netral agar tidak menambah warna liar."""
    nada = nada if nada in NADA_CHIP else "netral"
    return '<span class="admin-chip admin-chip-%s">%s</span>' % (nada, _e(label))


def tanggal_wib(dt_atau_iso) -> str:
    """Tanggal manusiawi WIB: "1 Des 2026, 21.42 WIB" atau "—" bila tidak sah.

    Mengikuti konvensi modul admin lain (``admin_labels.waktu``): nilai naif
    dianggap WIB, bukan UTC; nilai berzona dikonversi ke Asia/Jakarta.
    """
    return L.tanggal(dt_atau_iso)


def jejak(butir) -> str:
    """Jejak halaman (breadcrumb) di atas judul; `butir` = urutan ``(label, alamat)``.

    Alamat ``None``/kosong = butir terakhir (teks biasa, bukan tautan). Semua label dan alamat di-escape;
    pemisah "›" hanya hiasan (``aria-hidden``) supaya pembaca layar tidak mengejanya.
    """
    bagian = []
    for label, alamat in butir:
        if alamat:
            bagian.append('<a class="admin-tautan" href="%s">%s</a>' % (_e(alamat), _e(label)))
        else:
            bagian.append('<span>%s</span>' % _e(label))
    return ('<nav class="admin-remah" aria-label="Jejak halaman">%s</nav>'
            % ' <span aria-hidden="true">\u203a</span> '.join(bagian))


def id_pendek(teks, n: int = 8) -> str:
    """Potong ID untuk daftar; teks penuh tetap ada di atribut ``title``."""
    penuh = "" if teks is None else str(teks)
    if not penuh:
        return "—"
    try:
        batas = max(1, int(n))
    except (TypeError, ValueError):
        batas = 8
    pendek = penuh if len(penuh) <= batas else penuh[:batas] + "…"
    return '<code class="admin-id" title="%s">%s</code>' % (_e(penuh), _e(pendek))
