"""Layar editor Peta Kemampuan di shell Panel Guru v2 (P6 6d, KP-13; mockup `panel-guru.html` layar "peta").

Hanya tampilan, memakai data dan aturan yang sama dengan `peta_laporan_guru_pages`/`peta_laporan_guru_http` (form, nama
field, rute POST, dan semua penegakan tetap di server). Dipakai hanya bila `guru_kembali.profil_v2` memberi tujuan kembali
(guru, Panel Guru v2 hidup); selain itu halaman lama (v1) yang dirender. Semua nilai dinamis di-escape; warna token `T.*`.
Penghitung karakter memakai `guru_panel_v2_browser.SKRIP_HITUNG_KARAKTER` (JS bebas; tanpa JS angka awal dari server tetap tampil).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Callable, Optional

import cek_gratis_skor
import design_tokens as T
import guru_v2_shell as S
import peta_laporan_guru_pages as hal

P = S.P
ID_HITUNG = "pk-hit"
AMBANG_KUAT = 60  # persen benar per materi: di bawahnya amber (perlu dilatih)
COPY_SUB = "Peta sudah dibayar orang tua. Satu laporan per anak."
COPY_BELUM = "Belum dibuat"
COPY_BANTU_BUAT = ("Draf membekukan ringkasan cek ini. Data per materi disimpan 30 hari; "
                   "setelah itu laporan tidak bisa dibuat.")
COPY_BANTU_CATATAN = ("Teks biasa, tanpa nomor telepon, tautan, atau email. "
                      "Simpan catatan dulu sebelum menerbitkan.")
COPY_LIHAT_ORTU = "Buka laporan seperti dilihat orang tua"
ID_PRATINJAU = "pratinjau-ortu"

_GAYA = f"""<style>
.{P}peta textarea {{ width: 100%; min-height: 9rem; box-sizing: border-box; font: inherit; padding: {T.SP_3};
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU}; color: {T.TEKS_UTAMA}; }}
.{P}peta textarea:focus-visible {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.{P}peta .{P}galat {{ background: {T.LATAR_GALAT}; border-color: {T.BORDER_GALAT}; color: {T.TEKS_GALAT}; }}
.{P}peta .{P}terbit-k {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin-top: {T.SP_4}; padding-top: {T.SP_3};
  border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.{P}peta label.{P}cek-k {{ display: flex; gap: {T.SP_2}; align-items: flex-start; font-weight: 400; }}
.{P}peta .{P}atur-a summary {{ cursor: pointer; font-weight: 700; margin-top: {T.SP_3}; }}
.{P}peta ul.{P}status {{ margin: 0; padding-left: {T.SP_5}; }}
</style>"""


@dataclass(frozen=True)
class Tampilan:
    """Pembungkus shell v2 dari `guru_kembali.bungkus_v2` dan URL profil murid (jejak "← Murid")."""

    bungkus: Callable[[str, str], Optional[bytes]]
    profil: str


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _chip_status(laporan) -> str:
    if laporan is None:
        return S.chip(COPY_BELUM, "netral")
    if laporan["diterbitkan"]:
        return S.chip("Diterbitkan %s" % laporan["diterbitkan"][:10], "hijau")
    return S.chip("Draf", "amber")


def _kepala(siswa, tampilan: Tampilan, laporan, galat: str = "") -> str:
    nama = "Peta Kemampuan · %s" % siswa["nama"]
    kabar = ('<section class="%sk %sgalat" role="alert"><p>%s</p></section>' % (P, P, _e(galat))) if galat else ""
    return S.kembali(tampilan.profil, "Murid") + S.judul(nama, COPY_SUB, kanan=_chip_status(laporan)) + kabar


def _tanggal_cek(cek) -> str:
    try:
        return cek_gratis_skor.waktu_baku(cek["selesai_pada"]).date().isoformat()
    except (ValueError, TypeError, AttributeError):
        return "-"


def _persen(benar: int, total: int) -> int:
    return round(100 * benar / total) if total > 0 else 0


def _bar_materi(per_materi) -> str:
    def baris(m) -> str:
        persen = _persen(int(m["benar"]), int(m["total"]))
        warna = T.AKSEN_TEAL_TUA if persen >= AMBANG_KUAT else T.AKSEN_MURID_AMBER
        return ('<div class="%sbar-m"><span>%s</span><div class="%sbar"><i style="width:%d%%;background:%s"></i></div>'
                '<span class="%sn">%d%%<small> %d/%d</small></span></div>'
                % (P, _e(m["materi"]), P, persen, warna, P, persen, int(m["benar"]), int(m["total"])))
    return "".join(baris(m) for m in per_materi)


def _kartu_status(purna: dict, laporan, cek) -> str:
    butir = hal.baris_status(purna, laporan, cek)
    if not butir:
        return ""
    return S.kartu('<h3>Status laporan</h3><ul class="%sstatus">%s</ul>' % (P, "".join(butir)))


def _kartu_cek(cek, sid: int, bisa_buat: bool) -> str:
    """Keadaan "belum dibuat": hasil cek per materi dan tombol Buat draf (bila bahan ada dan Guru yang melihat)."""
    if cek is None:
        return S.kartu('<p>%s</p>' % _e(hal.PESAN_TIDAK_TERBACA))
    if cek["bahan"] == "dihapus":
        return S.kartu('<p>%s</p>' % _e(hal.PESAN_RETENSI))
    if cek["bahan"] != "ada":
        return S.kartu('<p>%s</p>' % _e(hal.PESAN_BELUM_DINILAI))
    kelas = "Kelas %d · " % int(cek["kelas"]) if cek["kelas"] else ""
    chip = S.chip("%sCek %s · %d soal" % (kelas, _tanggal_cek(cek), int(cek["jumlah_soal"])), "netral")
    skor = '<p class="%ssub">Skor %d dari 100 · %s</p>' % (P, int(cek["skor"]), _e(cek["kategori"]))
    buat = ""
    if bisa_buat:
        buat = ('<form method="post" action="%s/buat"><div class="%sbaris-aksi" style="justify-content:flex-start">'
                '<button class="%st %st-koral" type="submit">Buat draf laporan</button></div></form>'
                '<p class="%sbantu">%s</p>' % (hal.RUTE_DASAR % sid, P, P, P, P, _e(COPY_BANTU_BUAT)))
    return S.kartu('<h3>Hasil cek %s</h3>%s%s%s' % (chip, skor, _bar_materi(cek["per_materi"]), buat))


def _kartu_draf(sid: int, laporan, catatan_kiriman) -> str:
    dasar = hal.RUTE_DASAR % sid
    isi_catatan = laporan["catatan"] if catatan_kiriman is None else catatan_kiriman
    awal = len(isi_catatan)
    catatan = (
        '<h3>Catatan untuk orang tua %s</h3>'
        '<form method="post" action="%s/catatan">'
        '<label class="%slbl" for="catatan">Catatan untuk orang tua (teks ini dibaca orang tua)</label>'
        '<textarea id="catatan" name="catatan" maxlength="%d" data-hitung-karakter="%s">%s</textarea>'
        '<p class="%sbantu"><span id="%s">%d</span>/%d karakter · %s</p>'
        '<p class="%sbantu">%s</p>'
        '<div class="%sbaris-aksi" style="justify-content:flex-start"><button class="%st %st-teal %st-kecil" type="submit">'
        'Simpan catatan</button></div></form>'
        % (S.chip("Draf", "amber"), dasar, P, hal.BATAS_CATATAN, ID_HITUNG, _e(isi_catatan), P, ID_HITUNG, awal,
           hal.BATAS_CATATAN, _e(COPY_BANTU_CATATAN), P, _e(hal.PETUNJUK_CATATAN), P, P, P, P))
    terbit = (
        '<div class="%sterbit-k"><h4>Terbitkan</h4>'
        '<p class="%sbantu">Yang diterbitkan adalah catatan yang sudah disimpan.</p>'
        '<form method="post" action="%s/terbitkan">'
        '<label class="%scek-k"><input type="checkbox" name="konfirmasi" value="1" required> %s</label>'
        '<div class="%sbaris-aksi" style="justify-content:flex-start"><button class="%st %st-koral %st-kecil" type="submit">'
        'Terbitkan laporan</button></div></form></div>'
        % (P, P, dasar, P, _e(hal.KONFIRMASI_TERBIT), P, P, P, P))
    hapus = (
        '<details class="%satur-a"><summary>Hapus draf</summary>'
        '<form method="post" action="%s/hapus">'
        '<label class="%scek-k"><input type="checkbox" name="konfirmasi" value="1" required> %s</label>'
        '<div class="%sbaris-aksi" style="justify-content:flex-start"><button class="%st %st-garis %st-kecil" type="submit">'
        'Hapus draf</button></div></form></details>'
        % (P, dasar, P, _e(hal.KONFIRMASI_HAPUS), P, P, P, P))
    return S.kartu(catatan + terbit + hapus)


def _kartu_pratinjau(laporan) -> str:
    isi = hal.pratinjau(laporan["isi"], laporan["catatan"], laporan["diterbitkan"])
    return S.kartu('<h3 id="%s">Pratinjau (sama dengan yang dilihat orang tua)</h3>%s' % (ID_PRATINJAU, isi))


def _kartu_terbit(laporan) -> str:
    return S.kartu(
        '<p class="%ssub">Laporan sudah terbit dan tidak bisa diubah. Orang tua melihatnya di halaman orang tua '
        'dengan tanda "%s".</p><div class="%sbaris-aksi" style="justify-content:flex-start">'
        '<a class="%st %st-garis %st-kecil" href="#%s">%s</a></div>'
        % (P, _e(hal.LABEL_TINJAU), P, P, P, P, ID_PRATINJAU, _e(COPY_LIHAT_ORTU)))


def _hanya_lihat() -> str:
    return '<p class="%ssub">Admin hanya dapat melihat. Laporan dibuat dan diterbitkan oleh Guru.</p>' % P


def _bungkus(tampilan: Tampilan, siswa, isi: str) -> Optional[bytes]:
    # `peta-guru`: gaya pratinjau (tabel, meter, kotak putus-putus) bersama halaman lama.
    badan = hal.GAYA + _GAYA + '<div class="%speta %slayar-g peta-guru">%s</div>' % (P, P, isi)
    return tampilan.bungkus("Peta Kemampuan · %s" % siswa["nama"], badan)


def halaman_peta(tampilan: Tampilan, siswa, *, purna: dict, laporan, cek, hanya_lihat: bool = False,
                 galat: str = "", catatan_kiriman=None) -> Optional[bytes]:
    """Halaman Peta satu anak di shell v2; None = pembungkus tak bisa dipakai (pemanggil jatuh ke halaman lama)."""
    sid = int(siswa["id"])
    isi = _kepala(siswa, tampilan, laporan, galat)
    if laporan is None:
        isi += _kartu_status(purna, laporan, cek) + _kartu_cek(cek, sid, bisa_buat=not hanya_lihat)
        if hanya_lihat:
            isi += _hanya_lihat()
    else:
        isi += _kartu_status(purna, laporan, cek) + _kartu_pratinjau(laporan)
        if laporan["diterbitkan"]:
            isi += _kartu_terbit(laporan)
        elif hanya_lihat:
            isi += _hanya_lihat()
        else:
            isi += _kartu_draf(sid, laporan, catatan_kiriman)
    return _bungkus(tampilan, siswa, isi)


def halaman_info(tampilan: Tampilan, siswa, status: str) -> Optional[bytes]:
    pesan = hal.PESAN_INFO.get(status, hal.PESAN_INFO_LAIN)
    return _bungkus(tampilan, siswa, _kepala(siswa, tampilan, None) + S.kartu("<p>%s</p>" % _e(pesan)))


def halaman_belum_bisa(tampilan: Tampilan, siswa) -> Optional[bytes]:
    return _bungkus(tampilan, siswa, _kepala(siswa, tampilan, None) + S.kartu(
        "<p>Halaman ini belum bisa dibuka. Coba lagi sebentar lagi.</p>"))
