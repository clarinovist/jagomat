"""Render layar guru "Ketersediaan saya" (`/guru/jadwal-tetap`): murni render, tanpa DB, HTTP, atau berkas.

View-model (`halaman_tetap`): `tidak_terbaca` (True = hanya pesan aman, tanpa data dan tanpa formulir), `aktif` (tuple
blok yang berlaku minggu ini atau None), `terjadwal` ((tanggal mulai, blok) perubahan disetujui yang belum berlaku, atau
None), `menunggu` (tuple blok atau None), `menunggu_mulai` (date atau None), `ditolak` (bool), `pilihan` (isian awal
formulir), `opsi_mulai` (tuple date Senin), `mulai_terpilih` (date atau None), `token` (None = tanpa formulir),
`tersimpan` (bool). `bagian`: HTML siap pakai {pekan, izin, pengajuan, gaya} dari `guru_ketersediaan_pages`.

Tanpa id akun, id usulan, atau data anak di HTML. Semua nilai di-escape. Tanpa JS: formulir dibuka lewat `<details>`.
Formulir memuat `KUNCI_FORM` (28 select, tiap select punya opsi kosong "tidak ada") ditambah select `mulai`.
"""
from __future__ import annotations

import html
from datetime import date
from typing import Mapping, Optional, Sequence

import design_tokens as T
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_selisih as selisih
from teacher_shell import _halaman_stitch

RUTE = "/guru/jadwal-tetap"
RUTE_JADWAL = "/guru/jadwal"
KUNCI_MULAI = "mulai"
KELAS_BUNGKUS = "jadwal-tetap-guru-st"
COPY_ALIS = "RUANG GURU"
COPY_JUDUL = "Ketersediaan saya"
COPY_PENGANTAR = ("Jadwal tetap ini disepakati bersama admin saat wawancara. "
                  "Jam kosong otomatis ditawarkan ke orang tua.")
COPY_KARTU_TETAP = "Jadwal tetap"
COPY_TOMBOL_UBAH = "Ajukan perubahan jadwal tetap"
COPY_BANTU_UBAH = ("Perubahan berlaku setelah disetujui admin. "
                   "Jam yang sudah dipakai murid dipindahkan admin dulu.")
COPY_MULAI = "Mulai berlaku (Senin)"
COPY_BELUM_ADA = "Belum ada jadwal tetap."
COPY_AKTIF_KOSONG = "Jadwal tetap dikosongkan: tidak ada jam mengajar tetap."
COPY_MENUNGGU = "Menunggu penetapan admin"
COPY_USULAN_KOSONG = "Usulan ini kosong: tidak ada jam mengajar."
COPY_DITOLAK = "Usulan terakhir ditolak admin."
COPY_TIDAK_TERBACA = "Jadwal tetap belum bisa dibaca sekarang. Muat ulang halaman nanti."
COPY_TERSIMPAN = "Usulan jadwal sudah diterima."
COPY_FORM_PETUNJUK = ("Isi seluruh jadwal mingguan yang Anda inginkan. Jam dalam kelipatan 30 menit, minimal "
                      "60 menit. Kosongkan blok yang tidak dipakai.")
COPY_TIDAK_ADA = "tidak ada"
COPY_TOMBOL = "Kirim ke admin"
COPY_KEMBALI = "Kembali ke Jadwal saya"

GAYA = f"""<style>
.jt-st {{ display: grid; gap: {T.SP_4}; }}
.jt-st h1 {{ margin: 0 0 {T.SP_2}; }}
.jt-alis-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; letter-spacing: .04em; margin: 0; }}
.jt-meta-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; margin: 0; }}
.jt-kartu-st {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.jt-kartu-st h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.jt-daftar-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.jt-form-st {{ display: grid; gap: {T.SP_3}; margin: 0; }}
.jt-hari-st {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL};
  padding: {T.SP_3}; display: grid; gap: {T.SP_2}; margin: 0; }}
.jt-hari-st legend {{ font-weight: 600; padding: 0 {T.SP_2}; }}
.jt-blok-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.jt-form-st label {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.jt-form-st select {{ padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.BORDER_INTERAKTIF};
  border-radius: {T.RADIUS_KECIL}; font: inherit; max-width: 100%; }}
.jt-tombol-st {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; border: 0;
  border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3} {T.SP_5}; font: inherit; font-weight: 600;
  cursor: pointer; justify-self: start; }}
.jt-tautan-st {{ color: {T.AKSEN_TEAL_TUA}; }}
.jt-ubah-st > summary {{ list-style: none; cursor: pointer; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA};
  color: {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_KECIL}; padding: {T.SP_2} {T.SP_4}; font-weight: 600;
  text-align: center; }}
.jt-ubah-st > summary::-webkit-details-marker {{ display: none; }}
.jt-ubah-st[open] > summary {{ margin-bottom: {T.SP_3}; }}
.jt-st :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _nama_hari(hari: int) -> str:
    return aturan.NAMA_HARI[hari - 1]


def _nama_field(hari: int, slot: str, ujung: str) -> str:
    """Nama field formulir. Harus sama dengan `aturan.KUNCI_FORM`; tes formulir menjaga kontrak ini."""
    return f"h{hari}{slot}_{ujung}"


def label_blok(blok: tuple) -> str:
    """Satu blok sebagai teks, misalnya 'Senin 08.00-10.00 WIB'."""
    hari, mulai, selesai = blok
    return f"{_nama_hari(hari)} {aturan.label_menit(mulai)}-{aturan.label_menit(selesai)} WIB"


def _daftar_blok(blok: Sequence[tuple]) -> str:
    return '<ul class="jt-daftar-st">' + "".join(f"<li>{_e(label_blok(b))}</li>" for b in blok) + "</ul>"


def _isi_aktif(aktif) -> str:
    """None = belum pernah ada jadwal; tuple kosong = jadwal aktif yang sengaja dikosongkan (nol blok)."""
    if aktif is None:
        return _p(COPY_BELUM_ADA, "jt-meta-st")
    if not aktif:
        return _p(COPY_AKTIF_KOSONG, "jt-meta-st")
    return _daftar_blok(aktif)


def _isi_terjadwal(terjadwal) -> str:
    if terjadwal is None:
        return ""
    mulai, blok = terjadwal
    judul = _p(f"Mulai {selisih.tanggal_pendek(mulai)} (sudah disetujui):", "jt-meta-st")
    return judul + (_daftar_blok(blok) if blok else _p(COPY_AKTIF_KOSONG, "jt-meta-st"))


def _isi_status(menunggu, menunggu_mulai, ditolak: bool) -> str:
    if menunggu is not None:
        kapan = f" · mulai {selisih.tanggal_pendek(menunggu_mulai)}" if menunggu_mulai else ""
        return _p(COPY_MENUNGGU + kapan, "jt-meta-st") + (_p(COPY_USULAN_KOSONG, "jt-meta-st") if not menunggu else "")
    if ditolak:
        return _p(COPY_DITOLAK, "jt-meta-st")
    return ""


def _opsi(menit: int, terpilih: Optional[int]) -> str:
    tanda = " selected" if menit == terpilih else ""
    return f'<option value="{menit}"{tanda}>{aturan.label_menit(menit)}</option>'


def _select(nama: str, label: str, opsi: Sequence[int], terpilih: Optional[int]) -> str:
    isi = [f'<option value="">{COPY_TIDAK_ADA}</option>'] + [_opsi(menit, terpilih) for menit in opsi]
    return (f'<label for="{nama}">{_e(label)}</label>'
            f'<select id="{nama}" name="{nama}">{"".join(isi)}</select>')


def _blok_form(hari: int, nomor: int, slot: str, blok: Optional[tuple]) -> str:
    mulai, selesai = (None, None) if blok is None else (blok[1], blok[2])
    awal = f"{_nama_hari(hari)} blok {nomor}"
    return ('<div class="jt-blok-st">'
            + _select(_nama_field(hari, slot, "m"), f"{awal} mulai", aturan.opsi_mulai(), mulai)
            + _select(_nama_field(hari, slot, "s"), f"{awal} selesai", aturan.opsi_selesai(), selesai)
            + "</div>")


def _hari_form(hari: int, pilihan: Sequence[tuple]) -> str:
    """Satu hari: dua blok. Blok pertama mengisi slot `a`, blok kedua slot `b`, sesuai urutan kanonik."""
    blok_hari = [blok for blok in pilihan if blok[0] == hari]
    per_slot = dict(zip(aturan.SLOT_FORM, blok_hari))
    blok_html = "".join(
        _blok_form(hari, nomor, slot, per_slot.get(slot))
        for nomor, slot in enumerate(aturan.SLOT_FORM, start=1)
    )
    return f'<fieldset class="jt-hari-st"><legend>{_e(_nama_hari(hari))}</legend>{blok_html}</fieldset>'


def _select_mulai(opsi: Sequence[date], terpilih: Optional[date]) -> str:
    pilih = terpilih if terpilih in opsi else (opsi[0] if opsi else None)
    isi = "".join(f'<option value="{t.isoformat()}"{" selected" if t == pilih else ""}>'
                  f'{_e(aturan.NAMA_HARI[t.weekday()])}, {_e(selisih.tanggal_pendek(t))} {t.year}</option>'
                  for t in opsi)
    return (f'<label for="{KUNCI_MULAI}">{_e(COPY_MULAI)}</label>'
            f'<select id="{KUNCI_MULAI}" name="{KUNCI_MULAI}" required>{isi}</select>')


def _form_ubah(tampilan: dict) -> str:
    if tampilan["token"] is None:
        return ""
    hari_html = "".join(_hari_form(hari, tampilan["pilihan"]) for hari in range(aturan.HARI_MIN, aturan.HARI_MAKS + 1))
    terbuka = " open" if tampilan.get("buka_form") else ""
    return (f'<details class="jt-ubah-st"{terbuka}><summary>{_e(COPY_TOMBOL_UBAH)}</summary>'
            f'<form class="jt-form-st" method="post" action="{RUTE}">'
            f'<input type="hidden" name="token" value="{_e(tampilan["token"])}">'
            f'{_select_mulai(tampilan["opsi_mulai"], tampilan.get("mulai_terpilih"))}'
            f"{_p(COPY_FORM_PETUNJUK, 'jt-meta-st')}{hari_html}"
            f'<button class="jt-tombol-st" type="submit">{_e(COPY_TOMBOL)}</button></form></details>')


def _kartu_tetap(tampilan: dict) -> str:
    return ('<section class="jt-kartu-st" aria-labelledby="h-tetap">'
            f'<h2 id="h-tetap">{_e(COPY_KARTU_TETAP)}</h2>'
            f'{_isi_aktif(tampilan["aktif"])}{_isi_terjadwal(tampilan.get("terjadwal"))}'
            f'{_isi_status(tampilan["menunggu"], tampilan.get("menunggu_mulai"), tampilan["ditolak"])}'
            f'{_form_ubah(tampilan)}{_p(COPY_BANTU_UBAH, "jt-meta-st")}</section>')


def _kabar_tersimpan(tersimpan: bool) -> str:
    if not tersimpan:
        return ""
    return f'<p class="jt-meta-st" role="status">{_e(COPY_TERSIMPAN)}</p>'


def _isi_utama(tampilan: dict, bagian: Mapping[str, str]) -> str:
    if tampilan["tidak_terbaca"]:
        kanan = ('<section class="jt-kartu-st" aria-label="Galat baca">'
                 f"{_p(COPY_TIDAK_TERBACA, 'jt-meta-st')}</section>")
    else:
        kanan = _kartu_tetap(tampilan)
    kolom = kanan + bagian.get("izin", "") + bagian.get("pengajuan", "")
    return f'<div class="kt-dua">{bagian.get("pekan", "")}<div class="kt-kolom">{kolom}</div></div>'


def halaman_tetap(ident, tampilan: dict, bagian: Optional[Mapping[str, str]] = None, menu_html: str = "") -> bytes:
    """Ketersediaan minggu, jadwal tetap + form perubahan, izin, dan pengajuan (lihat docstring modul)."""
    bagian = bagian or {}
    isi = ('<main aria-labelledby="judul-jadwal-tetap" class="jt-st">'
           f'<header><p class="jt-alis-st">{_e(COPY_ALIS)}</p>'
           f'<h1 id="judul-jadwal-tetap">{_e(COPY_JUDUL)}</h1>'
           f"<p>{_e(COPY_PENGANTAR)}</p></header>"
           f"{_kabar_tersimpan(tampilan['tersimpan'])}"
           f"{_isi_utama(tampilan, bagian)}"
           f'<p><a class="jt-tautan-st" href="{RUTE_JADWAL}">{_e(COPY_KEMBALI)}</a></p></main>')
    if menu_html:
        isi = f'<div class="pg-tata">{menu_html}{isi}</div>'
    return _halaman_stitch(COPY_JUDUL, GAYA + bagian.get("gaya", "") + isi, ident=ident, kelas_bungkus=KELAS_BUNGKUS,
                           privat=True)
