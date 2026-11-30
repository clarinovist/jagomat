"""Render kartu les halaman orang tua (C2): Les berikutnya, Paket, Paket selesai, dan Catatan les terakhir.

Murni render dari `orang_tua_kartu_les_baca.Les` dan dict catatan. Tanpa DB, tanpa form, tanpa tombol: hanya `<a>`
ke rute berlogin yang sudah ada (`/murid/paket/pilih`) atau ke lembar ganti admin (`orang_tua_ganti_pages`).
Semua nilai dinamis di-escape. Catatan ditulis sebagai "Guru" (tanpa nama guru).
"""
from __future__ import annotations

import html
from datetime import datetime

import format_tanggal
import kelas_pages
import orang_tua_ganti_pages as ganti
import orang_tua_kartu_les_baca as baca
import paket_belajar_katalog as katalog
import playful_components as C

RUTE_PILIH = kelas_pages.RUTE_PILIH
JUDUL_BERIKUTNYA = "Les berikutnya"
JUDUL_CATATAN = "Catatan les terakhir"
LABEL_LANJUT = "Lanjut ke paket berikutnya"
LABEL_GANTI_MINI = "Ganti ke Mini Class dengan admin"
LABEL_JEDA = "Jeda atau berhenti dulu dengan admin"
COPY_PILIHAN = "Pilihan lain"
COPY_LUNAS = "Lunas"
COPY_BERLANGSUNG = "Sedang berlangsung"
COPY_GURU = "Guru"
COPY_ANGKA_CEK_ULANG = "Angka pastinya terlihat setelah cek ulang."
JUDUL_CEK_ULANG = "Cek kemampuan ulang"
COPY_CEK_ULANG = "Ajak anak mengerjakan cek lagi. Hasilnya dibandingkan langsung dengan cek pertama."
LABEL_CEK_ULANG = "Mulai cek ulang"
MODE_TAMPIL = {katalog.MODE_ONLINE: "Online", katalog.MODE_OFFLINE: "Tatap muka"}
PEMISAH = " · "


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _kartu(id_: str, isi: str) -> str:
    return f'<section class="ortu-kartu-st" id="{id_}">{isi}</section>'


def _hari_tanggal(waktu: datetime) -> str:
    tanggal = f"{waktu.day} {format_tanggal.BULAN_PENDEK[waktu.month - 1]}"
    return f"{baca.NAMA_HARI[waktu.weekday()]}, {tanggal}"


def _tautan_ganti(tujuan: str, label: str) -> str:
    return f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(ganti.tautan(tujuan))}">{_e(label)}</a>'


def _pilihan_lain(paket_kode: str) -> str:
    """Dua pilihan lewat admin; Ganti ke Mini Class hanya untuk Private (Mini tidak punya tujuan itu)."""
    tautan = [_tautan_ganti(ganti.TUJUAN_MINI, LABEL_GANTI_MINI)] if paket_kode == katalog.KODE_PRIVATE else []
    tautan.append(_tautan_ganti(ganti.TUJUAN_JEDA, LABEL_JEDA))
    return f'<div class="ortu-pilihan-st"><p>{_e(COPY_PILIHAN)}</p>{"".join(tautan)}</div>'


def kartu_les_berikutnya(les: baca.Les) -> str:
    sesi = les.berikutnya
    waktu = baca.wib(sesi["mulai"])
    mode = MODE_TAMPIL.get(les.mode, "")
    isi = [f"<h2>{_e(JUDUL_BERIKUTNYA)}</h2>",
           f"<p><b>{_e(_hari_tanggal(waktu))}{_e(PEMISAH)}{waktu:%H.%M}</b>{' ' + _e(mode) if mode else ''}</p>",
           f"<p>Sesi {_e(sesi['ke'])} dari {_e(les.total)}</p>"]
    if sesi["berlangsung"]:
        isi.append(f"<p><b>{_e(COPY_BERLANGSUNG)}</b></p>")
    return _kartu("ortu-les-berikutnya", "".join(isi))


def kartu_paket(les: baca.Les, *, pilihan_lain: bool) -> str:
    isi = [f"<h2>Paket {_e(les.paket_nama)}</h2>", C.lencana(COPY_LUNAS, "hijau"),
           f"<p>{_e(les.sesi_selesai)} dari {_e(les.total)} sesi selesai</p>"]
    if les.jadwal_rutin:
        isi.append(f"<p>{_e(les.jadwal_rutin)}</p>")
    if les.kelompok:
        isi.append(f"<p>Kelompok {_e(les.kelompok)}</p>")
    if pilihan_lain:
        isi.append(_pilihan_lain(les.paket_kode))
    return _kartu("ortu-paket-les", "".join(isi))


def _perubahan(selesai: dict, nama_anak: str) -> str:
    """Bagian "Perubahan <anak> selama N sesi" dari fakta paket: hadir, materi jurnal guru, catatan akhir guru.

    Penilaian per materi (Belum dikuasai -> Sudah lancar) di mockup belum punya sumber data, jadi tidak dikarang;
    angkanya datang dari cek ulang.
    """
    anak = nama_anak or "anak"
    isi = [f"<h3>Perubahan {_e(anak)} selama {_e(selesai['total'])} sesi</h3>",
           f"<p>Hadir {_e(selesai['hadir'])} dari {_e(selesai['total'])} sesi.</p>"]
    if selesai["materi"]:
        isi.append("<p>Materi yang dilatih bersama guru:</p><ul>%s</ul>"
                   % "".join(f"<li>{_e(m)}</li>" for m in selesai["materi"]))
    if selesai["catatan_guru"]:
        isi.append(f'<p class="ortu-catatan-guru-st">{_e(selesai["catatan_guru"])}</p><p>{_e(COPY_GURU)}</p>')
    isi.append(f"<p>{_e(COPY_ANGKA_CEK_ULANG)}</p>")
    return '<div class="ortu-perubahan-st">' + "".join(isi) + "</div>"


def _cek_ulang(href) -> str:
    if not href:
        return ""
    return (f'<div class="ortu-cek-ulang-st"><h3>{_e(JUDUL_CEK_ULANG)}</h3><p>{_e(COPY_CEK_ULANG)}</p>'
            f'<a class="ortu-tombol-st" href="{_e(href)}">{_e(LABEL_CEK_ULANG)}</a></div>')


def kartu_selesai(les: baca.Les, nama_anak: str, *, pilihan_lain: bool, selesai=None) -> str:
    """Layar paket selesai (8 dari 8): perubahan selama paket (bila terbaca), ajakan cek ulang, lanjut, pilihan lain."""
    isi = [f"<h2>Paket {_e(les.paket_nama)} selesai</h2>",
           f"<p>Selamat, Ayah/Bunda. {_e(nama_anak or 'Anak')} menyelesaikan {_e(les.total)} sesi.</p>"]
    if selesai:
        isi.append(_perubahan(selesai, nama_anak) + _cek_ulang(selesai.get("cek_ulang")))
    isi.append(f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(RUTE_PILIH)}">{_e(LABEL_LANJUT)}</a>'
               if selesai and selesai.get("cek_ulang") else
               f'<a class="ortu-tombol-st" href="{_e(RUTE_PILIH)}">{_e(LABEL_LANJUT)}</a>')
    if pilihan_lain:
        isi.append(_pilihan_lain(les.paket_kode))
    return _kartu("ortu-paket-selesai", "".join(isi))


def kartu_catatan(catatan: dict, nama_anak: str) -> str:
    """Catatan terkirim terbaru. Mini: materi kelompok + catatan khusus anak ini. Teks guru di-escape."""
    waktu = baca.wib(catatan["mulai"])
    isi = [f"<h2>{_e(JUDUL_CATATAN)}</h2>", f"<p>Sesi {_e(catatan['ke'])} · {_e(_hari_tanggal(waktu))}</p>"]
    if catatan["catatan_kelompok"] is not None:
        isi.append(f"<p>Materi kelompok: {_e(catatan['catatan_kelompok'])}</p>")
        if catatan["catatan"]:
            isi.append(f"<p>Catatan untuk {_e(nama_anak or 'anak')}: {_e(catatan['catatan'])}</p>")
    else:
        if catatan["materi"]:
            isi.append(f"<p>Materi: {_e('; '.join(catatan['materi']))}</p>")
        if catatan["catatan"]:
            isi.append(f"<p>{_e(catatan['catatan'])}</p>")
    isi.append(f"<p>{_e(COPY_GURU)}</p>")
    return _kartu("ortu-catatan-les", "".join(isi))


def _bagian_paket(les: baca.Les, nama_anak: str, pilihan_lain: bool, selesai=None) -> str:
    if les.selesai:
        return kartu_selesai(les, nama_anak, pilihan_lain=pilihan_lain, selesai=selesai)
    berikutnya = kartu_les_berikutnya(les) if les.berikutnya else ""
    return berikutnya + kartu_paket(les, pilihan_lain=pilihan_lain)


def blok(les, catatan, nama_anak: str, *, pilihan_lain: bool, selesai=None) -> str:
    """Seluruh kartu les untuk satu anak; "" bila tidak ada les dan tidak ada catatan."""
    bagian_les = "" if les is None else _bagian_paket(les, nama_anak, pilihan_lain, selesai)
    bagian_catatan = "" if catatan is None else kartu_catatan(catatan, nama_anak)
    return bagian_les + bagian_catatan
