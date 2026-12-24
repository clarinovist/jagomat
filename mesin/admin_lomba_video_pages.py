"""Halaman admin "Video cara mengerjakan" (Admin > Lomba > Video, keputusan Pemilik 17 Des 2026, Tahap 2): murni, tanpa I/O.

Daftar: satu tab per bank soal (`contest_bank.daftar_bank()`), ringkasan "N dari M ada", tabel Jenis soal | Video | Dipakai
juga di | aksi. Form satu jenis: link video (YouTube atau video.jagomat.id), "Pakai di" (kotak centang: jenis ini, selalu
ikut, dan jenis serumpun di bank lain), Simpan, "Coba putar dulu" (pemutar yang sama dengan anak, tanpa simpan), dan "Hapus video" (form terpisah ber-konfirmasi).
Semua nilai dinamis di-escape; tidak ada warna hex di sini (kelas admin saja); pemutar memakai `lomba_video_pemutar`.
Daftar juga punya kotak cari lintas bank (pencocokan di `admin_lomba_video_cari`); tiap baris menyebut nomor dan judul video
dari `lomba_video_daftar` bila jenisnya terdaftar.

Aturan SERUMPUN (deterministik dari data yang ada, hanya antar-bank): dua jenis serumpun bila (a) keluarga SASMO sama lintas
kelas (`sasmo_p<kelas>_<nama>`, nama sama), (b) pasangan OSN pilihan ganda dan isian (`osn_x` dan `osn_x_isian`), atau
(c) nama jenis untuk anak (`contest_belajar.nama_jenis`) sama setelah casefold. Jenis serumpun hanya DITAWARKAN di form
(tidak tercentang bawaan, kecuali yang sudah memakai video yang sama); yang tidak dicentang tidak diubah.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import admin_lomba_pages as halaman
import contest_bank as BANK
import contest_belajar as B
import contest_core as C
import lomba_video
import lomba_video_daftar
import lomba_video_pemutar as LVP
from admin_komponen import e
from admin_pola import chip

RUTE = halaman.RUTE + "/video-soal"
KUNCI_BANK, KUNCI_HASIL, KUNCI_CARI = "bank", "hasil", "cari"
KUNCI_TOKEN, KUNCI_LINK, KUNCI_AKSI, KUNCI_PAKAI = "token", "link", "aksi", "pakai"
AKSI_SIMPAN, AKSI_COBA, AKSI_HAPUS = "simpan", "coba", "hapus"
HASIL_TERSIMPAN, HASIL_DIHAPUS = "tersimpan", "dihapus"
COPY_HASIL = {
    HASIL_TERSIMPAN: "Video tersimpan. Tombol Tonton caranya muncul di jenis soal yang dipilih.",
    HASIL_DIHAPUS: "Video dicabut. Tombol Tonton caranya hilang dari jenis soal itu.",
}
KODE_HASIL = frozenset(COPY_HASIL)
JUDUL = "Video cara mengerjakan"
COPY_KETERANGAN = ("Tempel link YouTube atau video.jagomat.id per jenis soal. Anak dan orang tua melihat tombol Tonton caranya "
                   "hanya di jenis yang punya video. Video baru dimuat setelah tombol ditekan.")
COPY_LINK = "Link video"
COPY_PLACEHOLDER = "https://youtu.be/... atau https://video.jagomat.id/..."
COPY_LINK_KET = "YouTube (video biasa atau Shorts) atau video.jagomat.id/041-v01.mp4. Yang disimpan hanya ID videonya."
COPY_PAKAI_DI = "Pakai di"
COPY_PAKAI_KET = "Jenis ini selalu ikut. Jenis lain yang tidak dicentang tidak diubah."
COPY_JENIS_INI = "jenis soal ini"
TOMBOL_SIMPAN, TOMBOL_COBA, TOMBOL_HAPUS = "Simpan", "Coba putar dulu", "Hapus video"
COPY_COBA_OK = "Link sah. Tekan tombol di bawah untuk mencoba memutar. Belum disimpan."
COPY_TOMBOL_COBA = "Putar contoh"
COPY_TOMBOL_SAAT_INI = "Putar video saat ini"
COPY_ADA, COPY_BELUM = "Ada video", "Belum ada"
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah video."
COPY_KEMBALI = "Kembali ke daftar video"
COPY_CARI_LABEL, COPY_TOMBOL_CARI = "Cari jenis soal", "Cari"
COPY_CARI_PLACEHOLDER = "Nomor, judul video, atau kode jenis"
COPY_HAPUS_CARI = "Hapus pencarian"
COPY_HASIL_CARI = "%d jenis soal untuk “%s”"
COPY_CARI_KOSONG = "Tidak ada jenis soal untuk “%s”; coba cari dengan nomor videonya, misalnya 36."
MAKS_PANJANG_LINK_FORM = 200
MAKS_PANJANG_CARI = 80          # cukup untuk judul YouTube terpanjang; kueri lebih panjang dipotong
_ID_SASMO = re.compile(r"sasmo_p[0-9]_(.+)")
_AKHIRAN_ISIAN = "_isian"
_NAMA_PENDEK_TETAP = {C.BANK_LEVEL_1: "Lomba Level 1", C.BANK_LEVEL_2: "Lomba Level 2",
                      BANK.BANK_OSN_K: "OSN-K", BANK.BANK_OSN_P: "OSN-P"}
MAKS_DAFTAR_PEMAKAI = 3


@dataclass(frozen=True)
class Jenis:
    template_id: str
    bank_id: str
    nama: str          # nama jenis untuk anak (`contest_belajar.nama_jenis`)
    topik: str


def nama_bank_pendek(bank_id: str) -> str:
    """"SASMO kelas 2", "OSN-K", "Lomba Level 1": nama ringkas untuk tab dan keterangan; selain itu nama bank lengkap."""
    if bank_id in _NAMA_PENDEK_TETAP:
        return _NAMA_PENDEK_TETAP[bank_id]
    if bank_id in BANK.BANK_SASMO_PROGRAM:
        return "SASMO kelas " + bank_id[-1]
    return BANK.daftar_bank().get(bank_id, bank_id)


def semua_jenis() -> Tuple[Jenis, ...]:
    """Semua jenis soal semua bank yang bisa dipilih admin, per bank urut topik lalu tingkat lalu nama (`urut_jenis`)."""
    hasil = []
    for bank_id in BANK.daftar_bank():
        for template in B.urut_jenis(BANK.pool(bank_id)):
            hasil.append(Jenis(template.id, bank_id, B.nama_jenis(template.id), C.LABEL_TOPIK.get(template.topik, "")))
    return tuple(hasil)


def kunci_serumpun(template_id: str) -> str:
    """Kunci keluarga: SASMO sama lintas kelas, pasangan OSN pilihan ganda/isian; selain itu id jenis itu sendiri."""
    sasmo = _ID_SASMO.fullmatch(template_id)
    if sasmo is not None:
        return "sasmo:" + sasmo.group(1)
    if template_id.startswith("osn_"):
        return "osn:" + (template_id[:-len(_AKHIRAN_ISIAN)] if template_id.endswith(_AKHIRAN_ISIAN) else template_id)
    return "id:" + template_id


def kerabat(jenis: Jenis, semua: Sequence[Jenis]) -> Tuple[Jenis, ...]:
    """Jenis di BANK LAIN yang serumpun dengan `jenis` (lihat aturan di docstring modul); urutan mengikuti `semua`."""
    kunci, nama = kunci_serumpun(jenis.template_id), jenis.nama.casefold()
    return tuple(j for j in semua if j.bank_id != jenis.bank_id
                 and (kunci_serumpun(j.template_id) == kunci or j.nama.casefold() == nama))


def jenis_bank(semua: Sequence[Jenis], bank_id: str) -> Tuple[Jenis, ...]:
    return tuple(j for j in semua if j.bank_id == bank_id)


def ringkasan(jenis: Sequence[Jenis], peta: Mapping[str, str]) -> Tuple[int, int]:
    """(banyak jenis yang punya video, banyak jenis)."""
    return sum(1 for j in jenis if peta.get(j.template_id)), len(jenis)


def pemakai_sama(jenis: Jenis, semua: Sequence[Jenis], peta: Mapping[str, str]) -> Tuple[Jenis, ...]:
    """Jenis LAIN (bank mana pun) yang memakai video yang sama persis dengan `jenis`; kosong bila jenis ini tanpa video."""
    video = peta.get(jenis.template_id)
    if not video:
        return ()
    return tuple(j for j in semua if j.template_id != jenis.template_id and peta.get(j.template_id) == video)


def kandidat_pakai(jenis: Jenis, semua: Sequence[Jenis]) -> frozenset:
    """Id template yang boleh dicentang di "Pakai di" untuk `jenis`: serumpun di bank lain (jenis ini selalu ikut)."""
    return frozenset(j.template_id for j in kerabat(jenis, semua))


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in KODE_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _tab_bank(aktif: Optional[str]) -> str:
    tab = "".join('<a class="admin-tab" href="%s?%s=%s"%s>%s</a>'
                  % (RUTE, KUNCI_BANK, e(bank_id), ' aria-current="page"' if bank_id == aktif else "",
                     e(nama_bank_pendek(bank_id)))
                  for bank_id in BANK.daftar_bank())
    return '<div class="admin-tab-baris" role="group" aria-label="Bank soal">%s</div>' % tab


def _teks_pemakai(pemakai: Sequence[Jenis]) -> str:
    """"SASMO kelas 3, OSN-K" (nama bank unik, urut kemunculan) atau "—"; lebih dari tiga bank = "+N"."""
    bank = list(dict.fromkeys(nama_bank_pendek(j.bank_id) for j in pemakai))
    if not bank:
        return "—"
    sisa = len(bank) - MAKS_DAFTAR_PEMAKAI
    return e(", ".join(bank[:MAKS_DAFTAR_PEMAKAI]) + (" +%d" % sisa if sisa > 0 else ""))


def label_video(template_id: str) -> str:
    """"Video 36 · Sepeda dan becak" menurut daftar video; kosong bila jenis ini belum terdaftar."""
    video = lomba_video_daftar.video_untuk(template_id)
    return "" if video is None else "Video %d · %s" % (video.nomor, video.judul)


def _keterangan(j: Jenis, sebut_bank: bool) -> str:
    """Baris kecil di bawah nama jenis: video (bila ada), lalu topik; hasil cari juga menyebut bank."""
    topik = " · ".join(t for t in (nama_bank_pendek(j.bank_id) if sebut_bank else "", j.topik) if t)
    return "".join('<br><small class="admin-meta">%s</small>' % e(t) for t in (label_video(j.template_id), topik) if t)


def _baris(j: Jenis, semua: Sequence[Jenis], peta: Mapping[str, str], sebut_bank: bool) -> str:
    ada = bool(peta.get(j.template_id))
    return ('<tr><td data-l="Jenis soal"><b>%s</b>%s</td>'
            '<td data-l="Video">%s</td><td data-l="Dipakai juga di">%s</td>'
            '<td data-l="Aksi"><a class="admin-tautan" href="%s/%s">%s</a></td></tr>'
            % (e(j.nama), _keterangan(j, sebut_bank), chip(COPY_ADA, "baik") if ada else chip(COPY_BELUM),
               _teks_pemakai(pemakai_sama(j, semua, peta)), RUTE, e(j.template_id), "Ubah" if ada else "Tempel link"))


def _tabel(jenis: Sequence[Jenis], semua: Sequence[Jenis], peta: Mapping[str, str], sebut_bank: bool = False) -> str:
    return ('<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu"><thead><tr><th>Jenis soal</th>'
            '<th>Video</th><th>Dipakai juga di</th><th></th></tr></thead><tbody>%s</tbody></table></div>'
            % "".join(_baris(j, semua, peta, sebut_bank) for j in jenis))


def _form_cari(bank_id: str, kueri: str) -> str:
    return ('<form method="get" action="%s" class="admin-form-cari"><label style="margin:0">%s<input type="search" name="%s" value="%s" '
            'maxlength="%d" placeholder="%s" autocomplete="off"></label>%s'
            '<button class="admin-tombol" type="submit">%s</button></form>'
            % (RUTE, e(COPY_CARI_LABEL), KUNCI_CARI, e(kueri), MAKS_PANJANG_CARI, e(COPY_CARI_PLACEHOLDER),
               _hidden(KUNCI_BANK, bank_id), e(COPY_TOMBOL_CARI)))


def _isi_bank(bank_id: str, semua: Sequence[Jenis], peta: Mapping[str, str]) -> str:
    """Ringkasan "N dari M ada" dan tabel bank aktif."""
    jenis = jenis_bank(semua, bank_id)
    ada, total = ringkasan(jenis, peta)
    return ('<p class="admin-meta"><strong>%d dari %d ada</strong> · %s</p>%s'
            % (ada, total, e(nama_bank_pendek(bank_id)), _tabel(jenis, semua, peta)))


def _isi_cari(bank_id: str, semua: Sequence[Jenis], peta: Mapping[str, str], kueri: str,
              temuan: Sequence[Jenis]) -> str:
    """Jumlah hasil dan tabel lintas bank; tanpa hasil = satu kalimat, tanpa tabel kosong."""
    hapus = '<a class="admin-tautan admin-tautan-kecil" href="%s?%s=%s">%s</a>' % (RUTE, KUNCI_BANK, e(bank_id), e(COPY_HAPUS_CARI))
    if not temuan:
        return '<p class="admin-meta">%s</p><p class="admin-meta">%s</p>' % (e(COPY_CARI_KOSONG % kueri), hapus)
    return ('<p class="admin-meta"><strong>%s</strong> %s</p>%s'
            % (e(COPY_HASIL_CARI % (len(temuan), kueri)), hapus, _tabel(temuan, semua, peta, sebut_bank=True)))


def halaman_daftar(bank_id: str, semua: Sequence[Jenis], peta: Mapping[str, str], hasil: Optional[str] = None, *,
                   kueri: str = "", temuan: Optional[Sequence[Jenis]] = None) -> str:
    """Tab Video. `temuan` None = daftar bank aktif; selain itu hasil pencarian `kueri` (boleh kosong)."""
    if temuan is None:
        tab, isi = _tab_bank(bank_id), _isi_bank(bank_id, semua, peta)
    else:
        tab, isi = _tab_bank(None), _isi_cari(bank_id, semua, peta, kueri, temuan)
    return (halaman.tab_lomba(halaman.TAB_VIDEO) + _umpan_balik(hasil)
            + '<section class="admin-kartu" id="video"><h2>%s</h2><p class="admin-meta">%s</p>%s%s%s</section>'
            % (e(JUDUL), e(COPY_KETERANGAN), _form_cari(bank_id, kueri), tab, isi))


def _centang(j: Jenis, terpilih: frozenset) -> str:
    return ('<label><input type="checkbox" name="%s" value="%s"%s> %s · %s</label>'
            % (KUNCI_PAKAI, e(j.template_id), " checked" if j.template_id in terpilih else "",
               e(nama_bank_pendek(j.bank_id)), e(j.nama)))


def _fieldset_pakai(jenis: Jenis, kerabat_jenis: Sequence[Jenis], terpilih: frozenset) -> str:
    ini = ('<label><input type="checkbox" checked disabled> %s · %s (%s)</label>'
           % (e(nama_bank_pendek(jenis.bank_id)), e(jenis.nama), e(COPY_JENIS_INI)))
    lain = "".join(_centang(j, terpilih) for j in kerabat_jenis)
    return ('<fieldset class="admin-pakai"><legend>%s</legend>%s%s<small class="admin-meta">%s</small></fieldset>'
            % (e(COPY_PAKAI_DI), ini, lain, e(COPY_PAKAI_KET)))


def _form_simpan(jenis: Jenis, kerabat_jenis: Sequence[Jenis], token: str, link: str, terpilih: frozenset) -> str:
    return ('<form method="post" action="%s/%s" class="admin-form-bagian admin-form-pendek">%s'
            '<label>%s<input type="text" name="%s" value="%s" maxlength="%d" placeholder="%s" inputmode="url" '
            'autocomplete="off" spellcheck="false"><small class="admin-meta">%s</small></label>%s'
            '<div class="admin-form-baris"><button class="admin-tombol" type="submit" name="%s" value="%s">%s</button>'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit" name="%s" value="%s">%s</button></div></form>'
            % (RUTE, e(jenis.template_id), _hidden(KUNCI_TOKEN, token), e(COPY_LINK), KUNCI_LINK, e(link),
               MAKS_PANJANG_LINK_FORM, e(COPY_PLACEHOLDER), e(COPY_LINK_KET),
               _fieldset_pakai(jenis, kerabat_jenis, terpilih),
               KUNCI_AKSI, AKSI_SIMPAN, e(TOMBOL_SIMPAN), KUNCI_AKSI, AKSI_COBA, e(TOMBOL_COBA)))


def teks_konfirmasi_hapus(jumlah: int) -> str:
    """Kalimat confirm() yang menyebut akibatnya persis; `jumlah` = banyak jenis soal yang kehilangan video."""
    return ("Hapus video dari %d jenis soal (jenis ini dan yang memakai video yang sama)? Tombol Tonton caranya hilang "
            "untuk anak dan orang tua. Video aslinya di YouTube atau video.jagomat.id tidak terhapus." % jumlah)


def _form_hapus(jenis: Jenis, token: str, jumlah: int) -> str:
    return ('<form method="post" action="%s/%s" data-konfirmasi="%s">%s%s'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit">%s</button></form>'
            % (RUTE, e(jenis.template_id), e(teks_konfirmasi_hapus(jumlah)), _hidden(KUNCI_TOKEN, token),
               _hidden(KUNCI_AKSI, AKSI_HAPUS), e(TOMBOL_HAPUS)))


def halaman_form(jenis: Jenis, semua: Sequence[Jenis], peta: Mapping[str, str], tokens: Optional[Mapping[str, str]], *,
                 link: str = "", terpilih: Optional[frozenset] = None, pesan: str = "", hasil: Optional[str] = None,
                 contoh_id: str = "") -> str:
    """Form satu jenis. `tokens` None = tampilan baca-saja. `terpilih` = id kerabat yang tercentang (bawaan: yang sudah
    memakai video yang sama). `contoh_id` = ID hasil "Coba putar dulu" (belum disimpan). `pesan` = galat isian."""
    kerabat_jenis = kerabat(jenis, semua)
    sekarang = peta.get(jenis.template_id, "")
    if terpilih is None:
        terpilih = frozenset(j.template_id for j in kerabat_jenis if sekarang and peta.get(j.template_id) == sekarang)
    nilai_link = link or lomba_video.tautan(sekarang)
    meta = [nama_bank_pendek(jenis.bank_id), jenis.topik]
    video = label_video(jenis.template_id)
    bagian = [halaman.galat_isian(pesan) if pesan else "", _umpan_balik(hasil),
              '<p class="admin-meta">%s</p>' % e(" · ".join(meta + [video] if video else meta))]
    if tokens is None:
        bagian.append('<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">%s</p></section>'
                      % (e(jenis.nama), e(COPY_TANPA_SESI)))
    else:
        pratinjau = ('<p class="admin-meta" role="status">%s</p>%s' % (e(COPY_COBA_OK), LVP.tombol(contoh_id, COPY_TOMBOL_COBA))
                     if contoh_id else "")
        saat_ini = LVP.tombol(sekarang, COPY_TOMBOL_SAAT_INI) if sekarang and not contoh_id else ""
        bagian.append('<section class="admin-kartu" id="form-video"><h2>%s</h2>%s%s%s</section>'
                      % (e(jenis.nama), _form_simpan(jenis, kerabat_jenis, tokens[AKSI_SIMPAN], nilai_link, terpilih),
                         pratinjau, saat_ini))
        if sekarang:
            jumlah = 1 + len(pemakai_sama(jenis, semua, peta))
            bagian.append('<section class="admin-kartu" id="hapus-video">%s</section>'
                          % _form_hapus(jenis, tokens[AKSI_HAPUS], jumlah))
    bagian.append('<p class="admin-meta"><a class="admin-tautan" href="%s?%s=%s">%s</a></p>'
                  % (RUTE, KUNCI_BANK, e(jenis.bank_id), e(COPY_KEMBALI)))
    gaya = LVP.blok_gaya() if LVP.ada_tombol("".join(bagian)) else ""
    return halaman.tab_lomba(halaman.TAB_VIDEO) + "".join(bagian) + gaya
