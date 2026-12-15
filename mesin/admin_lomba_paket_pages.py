"""Renderer Paket Lomba di halaman event admin (mockup Lomba U1): kartu tabel paket dan form satu paket. Murni, tanpa I/O."""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import admin_lomba_pages as event_ui
import harga_aturan
import schema_lomba_paket as sk
from admin_komponen import e
from admin_pola import chip
from pesanan_transfer_pages import rupiah

F_NAMA, F_PERTEMUAN, F_HARGA, F_UPGRADE, F_STATUS = "nama", "pertemuan", "harga", "harga_upgrade", "status"
LABEL_STATUS = {sk.STATUS_AKTIF: "Dijual", sk.STATUS_ARSIP: "Tidak dijual"}
COPY_KOSONG = "Belum ada paket. Orang tua belum bisa membeli lomba ini."
COPY_UPGRADE = "Dibayar anak yang sedang les Private. Sisa pertemuannya dipakai untuk lomba."
COPY_HARGA = "Kelipatan Rp1.000, tulis angka saja."
COPY_ARSIP = "Event arsip hanya bisa dibaca."
COPY_LAMA = "Tagihan yang sudah terbit tetap memakai harga lama."
COPY_HASIL = {"paket_dibuat": "Paket ditambahkan.", "paket_tersimpan": "Paket tersimpan."}
TOMBOL_TAMBAH = "+ Tambah paket"


def rute(id_event: str, akhiran: str) -> str:
    return "%s/%s/paket/%s" % (event_ui.RUTE, id_event, akhiran)


def _baris(paket, boleh_ubah: bool) -> str:
    nama = "<b>%s</b>" % e(paket.nama)
    if boleh_ubah:
        nama = '<a class="admin-tautan" href="%s">%s</a>' % (e(rute(paket.event_id, str(paket.id))), nama)
    if not paket.aktif:
        nama += " " + chip(LABEL_STATUS[sk.STATUS_ARSIP], "netral")
    return ('<tr><td data-l="Paket">%s</td><td data-l="Pertemuan" data-angka>%d</td>'
            '<td data-l="Harga" data-angka>%s</td><td data-l="Upgrade" data-angka>%s</td></tr>'
            % (nama, paket.pertemuan, e(rupiah(paket.harga)), e(rupiah(paket.harga_upgrade))))


def kartu(id_event: str, paket: Sequence, *, boleh_ubah: bool) -> str:
    """Kartu "Paket" di halaman event. Event arsip atau tampilan tanpa sesi: tabel tanpa tautan ubah dan tambah."""
    isi = ('<div class="admin-tabel-wrap admin-lomba-tabel"><table class="admin-tabel admin-tabel-kartu"><thead><tr><th>Paket</th>'
           '<th data-angka>Pertemuan</th><th data-angka>Harga</th><th data-angka>Upgrade</th></tr></thead>'
           '<tbody>%s</tbody></table></div>' % "".join(_baris(p, boleh_ubah) for p in paket)
           if paket else '<p class="admin-meta">%s</p>' % e(COPY_KOSONG))
    tambah = ('<p><a class="admin-tombol admin-tombol-sekunder" href="%s">%s</a></p>'
              % (e(rute(id_event, "baru")), e(TOMBOL_TAMBAH)) if boleh_ubah else "")
    return '<section class="admin-kartu" id="paket"><h2>Paket</h2>%s%s</section>' % (isi, tambah)


def nilai_kosong() -> dict:
    return {F_NAMA: "", F_PERTEMUAN: "8", F_HARGA: "", F_UPGRADE: "", F_STATUS: sk.STATUS_AKTIF}


def nilai_dari(paket) -> dict:
    return {F_NAMA: paket.nama, F_PERTEMUAN: str(paket.pertemuan), F_HARGA: str(paket.harga),
            F_UPGRADE: str(paket.harga_upgrade), F_STATUS: paket.status}


def _angka(label: str, nama: str, nilai: str, digit: int, keterangan: str = "") -> str:
    kecil = '<small class="admin-meta">%s</small>' % e(keterangan) if keterangan else ""
    return ('<label>%s<input type="text" name="%s" value="%s" inputmode="numeric" pattern="[0-9]{1,%d}" required>%s'
            '</label>' % (e(label), nama, e(nilai), digit, kecil))


def _pilih_status(nilai: str) -> str:
    opsi = "".join('<option value="%s"%s>%s</option>' % (s, " selected" if s == nilai else "", e(LABEL_STATUS[s]))
                   for s in sk.STATUS_SAH)
    return '<label>Status<select name="%s">%s</select></label>' % (F_STATUS, opsi)


def halaman_form(event: Mapping, nilai: Mapping, token: str, aksi: str, *, baru: bool, pesan: str = "") -> str:
    digit = len(str(harga_aturan.HARGA_MAKS))
    bidang = "".join((
        '<label>Nama paket<input type="text" name="%s" value="%s" maxlength="%d" required></label>'
        % (F_NAMA, e(nilai[F_NAMA]), sk.NAMA_MAKS),
        _angka("Jumlah pertemuan (%d sampai %d)" % (sk.PERTEMUAN_MIN, sk.PERTEMUAN_MAKS), F_PERTEMUAN,
               nilai[F_PERTEMUAN], 2),
        _angka("Harga (Rp)", F_HARGA, nilai[F_HARGA], digit, COPY_HARGA),
        _angka("Harga upgrade (Rp)", F_UPGRADE, nilai[F_UPGRADE], digit, COPY_UPGRADE),
        "" if baru else _pilih_status(nilai[F_STATUS]),
        "" if baru else '<p class="admin-meta">%s</p>' % e(COPY_LAMA),
    ))
    return ('%s<section class="admin-kartu" id="paket-form"><h2>%s</h2><p class="admin-meta">%s</p>'
            '<form method="post" action="%s" class="admin-form-bagian admin-form-pendek">'
            '<input type="hidden" name="token" value="%s">%s'
            '<button class="admin-tombol" type="submit">%s</button></form></section>'
            '<p class="admin-meta"><a class="admin-tautan" href="%s/%s#paket">Kembali ke event</a></p>'
            % (event_ui.galat_isian(pesan) if pesan else "", "Paket baru" if baru else "Ubah paket", e(event["nama"]),
               e(aksi), e(token), bidang, "Tambah paket" if baru else "Simpan perubahan", event_ui.RUTE, e(event["id"])))


def umpan_balik(hasil: Optional[str]) -> str:
    return ('<p class="admin-kartu admin-catatan" role="status">%s</p>' % e(COPY_HASIL[hasil])
            if hasil in COPY_HASIL else "")
