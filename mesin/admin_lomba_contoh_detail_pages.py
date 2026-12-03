"""Renderer halaman detail pemetaan contoh soal Lomba (P7g-3b): murni, tanpa JavaScript dan tanpa warna hex.

Basic (tanpa cookie) menerima `tokens` None: tabel dan angka tampil, form tidak. Semua nilai dinamis di-escape `e`.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple

import admin_lomba_contoh_pages as pages
import contest_bank as BANK
import lomba_contoh_bentuk as B
import lomba_contoh_status as status
from admin_komponen import e
from admin_pola import tanggal_wib

RUTE_TAB = "/admin/lomba?tab=bank"
HASIL_DETAIL = {
    "pemetaan": "Pemetaan tersimpan.",
    "kirim": "Terkirim ke Pemilik.",
    "putusan": "Putusan tersimpan.",
}
LABEL_STATUS = {"ada": "Ada", "varian": "Varian", "baru": "Baru", "luar": "Di luar"}
PENJELASAN_STATUS = {
    "ada": "sudah ada jenis yang mirip",
    "varian": "mirip, perlu varian",
    "baru": "perlu jenis baru",
    "luar": "di luar Jagomat",
}
LABEL_PUTUSAN = {"buat": "Buat", "tidak": "Tidak"}
PUTUSAN_TIDAK = "tidak"
LABEL_TOMBOL_TIDAK = "Tidak dibuat"
KELAS_TOMBOL_BUAT = "admin-tombol"
KELAS_TOMBOL_TIDAK = "admin-tombol admin-tombol-sekunder admin-tombol-kecil"
BARIS_TAMPIL_FORM = 5
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk memetakan atau mengirim ke Pemilik."
COPY_KOSONG = "Belum ada baris pemetaan."
COPY_PEMETAAN = ("Isi nomor yang baru atau yang diubah; nomor yang sudah ada akan diganti. "
                 "Baris kosong diabaikan. Jenis Jagomat wajib untuk Ada dan Varian, kosong untuk Baru dan Di luar.")
COPY_KIRIM = "Hanya jenis baru dan varian yang belum terkirim. Tidak ada notifikasi otomatis."
PILIHAN_TOPIK = [("", "Pilih topik")] + list(BANK.LABEL_TOPIK_BANK.items())
PILIHAN_STATUS = [("", "Pilih status")] + [(k, "%s — %s" % (LABEL_STATUS[k], PENJELASAN_STATUS[k])) for k in B.STATUS_PETA]


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in HASIL_DETAIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(HASIL_DETAIL[hasil])


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _opsi(terpilih: str, pilihan: Sequence[Tuple[str, str]]) -> str:
    return "".join('<option value="%s"%s>%s</option>' % (
        e(kode), " selected" if kode == terpilih else "", e(label)) for kode, label in pilihan)


def _ringkasan_teks(hitung: Mapping[str, int]) -> str:
    return " · ".join("%d %s" % (hitung[kode], PENJELASAN_STATUS[kode]) for kode in B.STATUS_PETA)


def _format_teks(berkas: Mapping) -> str:
    if berkas.get("format_lomba"):
        return berkas["format_lomba"]
    return pages.COPY_FORMAT_BEDA if berkas["format_beda"] else "Format standar"


def _info(berkas: Mapping, nama_bank: str, status_teks: str) -> str:
    baris = (
        ("Sumber", berkas["sumber"]),
        ("Kelas", pages.KELAS.get(berkas["kelas_sasaran"], berkas["kelas_sasaran"])),
        ("Bank tujuan", nama_bank),
        ("Format", _format_teks(berkas)),
        ("Diunggah", tanggal_wib(berkas["diunggah"])),
        ("Berkas", "%s · %s" % (pages.JENIS.get(berkas["mime"], "?"), pages.ukuran_teks(berkas["ukuran"]))),
        ("Status", status_teks),
    )
    isi = "".join("<dt>%s</dt><dd>%s</dd>" % (e(label), e(nilai)) for label, nilai in baris)
    return ('<section class="admin-kartu" id="info"><h2>%s</h2><dl class="admin-meta">%s</dl>'
            '<p><a class="admin-tautan" href="%s/%s/unduh">Unduh</a></p></section>'
            % (e(berkas["nama_tampil"]), isi, pages.RUTE, e(berkas["id"])))


def _label_tombol(baris: Mapping) -> str:
    awalan = "Buat varian soal" if baris["status"] == "varian" else "Buat jenis soal"
    return "%s %d" % (awalan, baris["nomor"])


def _form_putusan(berkas_id: str, nomor: int, token: str, nilai: str, kelas: str, label: str) -> str:
    """Satu formulir putusan untuk satu nomor: POST ke /putusan dengan isian putusan_N = nilai (token sama untuk semua)."""
    return ('<form method="post" action="%s/%s/putusan">%s%s<button class="%s" type="submit">%s</button></form>'
            % (pages.RUTE, e(berkas_id), _hidden("token", token), _hidden("putusan_%d" % nomor, nilai), kelas, e(label)))


def _tombol_putusan(berkas_id: str, baris: Mapping, token: str) -> str:
    """Buat dan Tidak dibuat untuk satu baris: dua formulir terpisah, aksi dan token sama, beda nilai putusan."""
    buat = _form_putusan(berkas_id, baris["nomor"], token, status.PUTUSAN_BUAT, KELAS_TOMBOL_BUAT, _label_tombol(baris))
    tidak = _form_putusan(berkas_id, baris["nomor"], token, PUTUSAN_TIDAK, KELAS_TOMBOL_TIDAK, LABEL_TOMBOL_TIDAK)
    return buat + tidak


def _sel_putusan(baris: Mapping, peta: Mapping, berkas_id: str, token: Optional[str]) -> str:
    if baris["status"] == "luar":
        return "Dilewati"
    if not status.perlu_keputusan(baris):
        return "—"
    if not status.terkirim(baris, peta["maks"]):
        return "Belum dikirim"
    terpilih = peta["putusan"].get(baris["id"])
    if terpilih:
        return e(LABEL_PUTUSAN.get(terpilih, terpilih))
    if token is None:
        return "Belum diputus"
    return _tombol_putusan(berkas_id, baris, token)


def _baris_tabel(baris: Mapping, peta: Mapping, berkas_id: str, token: Optional[str]) -> str:
    return ('<tr><td data-l="No" data-angka>%d</td><td data-l="Ringkasan">%s</td><td data-l="Topik">%s</td>'
            '<td data-l="Status">%s</td><td data-l="Jenis Jagomat">%s</td><td data-l="Buat?">%s</td></tr>'
            % (baris["nomor"], e(baris["ringkas"]), e(BANK.LABEL_TOPIK_BANK.get(baris["topik"], "—")),
               e(LABEL_STATUS[baris["status"]]), e(baris["jenis_id"] or "—"),
               _sel_putusan(baris, peta, berkas_id, token)))


def _tabel_pemetaan(berkas_id: str, peta: Mapping, tokens: Optional[Mapping]) -> str:
    if not peta["berlaku"]:
        return '<p class="admin-meta">%s</p>' % e(COPY_KOSONG)
    token = None if tokens is None else tokens["putusan"]
    baris = "".join(_baris_tabel(b, peta, berkas_id, token) for b in peta["berlaku"])
    return ('<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu"><thead><tr>'
            '<th data-angka>No</th><th>Ringkasan</th><th>Topik</th><th>Status</th><th>Jenis Jagomat</th>'
            '<th>Buat?</th></tr></thead><tbody>%s</tbody></table></div>' % baris)


def _form_kirim(berkas_id: str, token: str, peta: Mapping) -> str:
    belum = status.belum_terkirim(peta)
    jumlah_baru = sum(1 for b in belum if b["status"] == "baru")
    return ('<form method="post" action="%s/%s/kirim" class="admin-kartu" id="kirim">%s<p class="admin-meta">%s</p>'
            '<button class="admin-tombol" type="submit">Kirim ke Pemilik (%d jenis baru, %d varian)</button></form>'
            % (pages.RUTE, e(berkas_id), _hidden("token", token), e(COPY_KIRIM), jumlah_baru,
               len(belum) - jumlah_baru))


def _baris_isian(indeks: int, jenis: Sequence[Tuple[str, str]]) -> str:
    return ('<tr><td data-l="No"><input type="number" name="nomor_%d" min="1" max="%d" inputmode="numeric" '
            'aria-label="Nomor contoh"></td>'
            '<td data-l="Ringkasan"><input type="text" name="ringkas_%d" maxlength="%d" aria-label="Ringkasan"></td>'
            '<td data-l="Topik"><select name="topik_%d" aria-label="Topik">%s</select></td>'
            '<td data-l="Status"><select name="status_%d" aria-label="Status">%s</select></td>'
            '<td data-l="Jenis Jagomat"><select name="jenis_%d" aria-label="Jenis Jagomat">%s</select></td></tr>'
            % (indeks, B.MAKS_NOMOR_PETA, indeks, B.MAKS_RINGKAS_PETA, indeks, _opsi("", PILIHAN_TOPIK),
               indeks, _opsi("", PILIHAN_STATUS), indeks, _opsi("", [("", "Pilih jenis")] + list(jenis))))


def _form_pemetaan(berkas_id: str, token: str, jenis: Sequence[Tuple[str, str]]) -> str:
    baris = "".join(_baris_isian(i, jenis) for i in range(BARIS_TAMPIL_FORM))
    return ('<form method="post" action="%s/%s/pemetaan" class="admin-kartu" id="pemetaan"><h2>Tambah atau ubah pemetaan</h2>'
            '<p class="admin-meta">%s</p>%s<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu">'
            '<thead><tr><th>No</th><th>Ringkasan</th><th>Topik</th><th>Status</th><th>Jenis Jagomat</th></tr></thead>'
            '<tbody>%s</tbody></table></div><button class="admin-tombol" type="submit">Simpan pemetaan</button></form>'
            % (pages.RUTE, e(berkas_id), e(COPY_PEMETAAN), _hidden("token", token), baris))


def _bagian_form(berkas_id: str, peta: Mapping, tokens: Optional[Mapping],
                 jenis: Sequence[Tuple[str, str]]) -> str:
    if tokens is None:
        return '<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI)
    kirim = _form_kirim(berkas_id, tokens["kirim"], peta) if status.belum_terkirim(peta) else ""
    return kirim + _form_pemetaan(berkas_id, tokens["pemetaan"], jenis)


def halaman(*, berkas: Mapping, peta: Mapping, nama_bank: str, tokens: Optional[Mapping],
            hasil: Optional[str], jenis: Sequence[Tuple[str, str]]) -> str:
    """Isi halaman detail (tanpa bingkai admin): info berkas, ringkasan, tabel pemetaan, dan form."""
    berkas_id = berkas["id"]
    status_teks = status.status_berkas(peta)
    return (
        '<p><a class="admin-tautan" href="%s">Kembali ke Bank soal</a></p>' % RUTE_TAB
        + _umpan_balik(hasil)
        + _info(berkas, nama_bank, status_teks)
        + '<section class="admin-kartu" id="ringkasan"><h2>Hasil pemetaan</h2>'
          '<p class="admin-meta">%s · %s</p><p>%s</p></section>'
          % (e(berkas["nama_tampil"]), e(status_teks), e(_ringkasan_teks(status.hitung_status(peta))))
        + '<section class="admin-kartu" id="berlaku"><h2>Pemetaan berlaku</h2>%s</section>'
          % _tabel_pemetaan(berkas_id, peta, tokens)
        + _bagian_form(berkas_id, peta, tokens, jenis)
    )
