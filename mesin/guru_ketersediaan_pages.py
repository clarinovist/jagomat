"""Render bagian "Ketersediaan saya" (tampilan pekan) dan "Izin & pengajuan saya" di halaman guru Jadwal tetap.

Murni render (Fase 1/2 sisa mockup). View: `pekan` = list (tanggal, [(mulai, selesai, status)]) dari
`kapasitas.ruas_hari`; `izin` = None (sakelar mati) atau {daftar, token_ajukan, token_batal {id: token},
hari_minimal, tanggal_min}. Tanpa nama anak atau id akun. Form native tanpa JS. Semua nilai di-escape.
"""
from __future__ import annotations

import html
from datetime import date
from typing import Mapping, Optional, Sequence

import guru_jadwal_tetap_aturan as aturan

RUTE_IZIN = "/guru/izin"
RUTE_IZIN_BATAL = "/guru/izin/batal"
LABEL_STATUS = {"terisi": "Terisi", "kosong": "Kosong, ditawarkan", "izin": "Izin", "luar": "Di luar jadwal"}
LABEL_IZIN = {"menunggu": "Menunggu admin", "disetujui": "Disetujui", "ditolak": "Ditolak", "dibatalkan": "Dibatalkan"}
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
GAYA = """<style>
.kt-hari{margin:0 0 .75rem}.kt-hari h3{margin:.25rem 0;font-size:1rem}
.kt-ruas{display:flex;flex-wrap:wrap;gap:.375rem;list-style:none;margin:0;padding:0}
.kt-ruas li{padding:.25rem .625rem;border-radius:999px;border:1px solid currentColor;font-size:.875rem}
.kt-terisi{font-weight:700}.kt-kosong{opacity:.85}.kt-izin,.kt-luar{font-style:italic}
.kt-form label{display:block;margin:.5rem 0}.kt-form textarea{width:100%;min-height:4.5rem}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _tgl(tanggal: date) -> str:
    return "%s, %d %s" % (aturan.NAMA_HARI[tanggal.weekday()], tanggal.day, _BULAN[tanggal.month - 1])


def _ruas(item) -> str:
    mulai, selesai, status = item
    return '<li class="kt-%s">%s&ndash;%s %s</li>' % (
        _e(status), aturan.label_menit(mulai), aturan.label_menit(selesai), _e(LABEL_STATUS.get(status, status)))


def bagian_pekan(pekan: Sequence) -> str:
    hari = "".join('<div class="kt-hari"><h3>%s</h3><ul class="kt-ruas">%s</ul></div>'
                   % (_e(_tgl(tanggal)), "".join(_ruas(r) for r in ruas)) for tanggal, ruas in pekan if ruas)
    if not hari:
        hari = '<p class="jt-meta-st">Belum ada jam tetap yang disetujui untuk pekan ini.</p>'
    return ('<section class="jt-kartu-st" aria-label="Ketersediaan saya"><h2>Ketersediaan saya pekan ini</h2>'
            '<p class="jt-meta-st">Jam kosong di dalam jadwal tetap ditawarkan ke orang tua dan admin. Sesi di luar '
            'jadwal tetap ditandai.</p>%s</section>' % hari)


def _form_batal(token: str) -> str:
    return ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<button class="jt-tombol-st" type="submit">Batalkan</button></form>' % (RUTE_IZIN_BATAL, _e(token)))


def _baris_izin(izin, token_batal: Mapping) -> str:
    aksi = _form_batal(token_batal[izin.id]) if izin.id in token_batal else ""
    return "<li><strong>%s</strong> &middot; %s &middot; %s%s</li>" % (
        _e(_tgl(date.fromisoformat(izin.tanggal))), _e(LABEL_IZIN.get(izin.status, izin.status)), _e(izin.alasan), aksi)


def bagian_izin(izin: Optional[Mapping]) -> str:
    if izin is None:
        return ""
    daftar = "".join(_baris_izin(i, izin["token_batal"]) for i in izin["daftar"])
    daftar = "<ul>%s</ul>" % daftar if daftar else '<p class="jt-meta-st">Belum ada pengajuan.</p>'
    form = ""
    if izin["token_ajukan"] is not None:
        form = ('<form class="kt-form" method="post" action="%s"><input type="hidden" name="token" value="%s">'
                '<label>Tanggal izin<input type="date" name="tanggal" min="%s" required></label>'
                '<label>Alasan singkat (maks. 200 karakter, tanpa nama murid)<textarea name="alasan" maxlength="200" '
                'required></textarea></label><button class="jt-tombol-st" type="submit">Ajukan izin</button></form>'
                % (RUTE_IZIN, _e(izin["token_ajukan"]), _e(izin["tanggal_min"])))
    return ('<section class="jt-kartu-st" aria-label="Izin"><h2>Ajukan izin</h2><p class="jt-meta-st">Izin seharian, '
            'paling lambat H-%d. Admin memilih guru pengganti untuk sesi Anda di hari itu dan mengabari orang tua.</p>'
            '%s<h3>Pengajuan saya</h3>%s</section>' % (int(izin["hari_minimal"]), form, daftar))
