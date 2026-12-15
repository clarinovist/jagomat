"""Render halaman admin "periksa bukti" Paket Lomba (mockup U4), memakai tata letak verifikasi bersama. Tanpa I/O."""
from __future__ import annotations

import datetime
from typing import Mapping, Optional, Tuple

import admin_verifikasi_pages as vp
import alasan_tolak
import lomba_paket_dasar as dasar
import schema_lomba_paket as sk
from admin_komponen import e
from contest_format import tanggal_panjang

RUTE = "/admin/bukti-lomba"
RUTE_VERIFIKASI = RUTE + "/verifikasi"
RUTE_BUKTI = RUTE + "/bukti"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_TOLAK = RUTE + "/tolak"
RUTE_KOTAK_MASUK = "/admin/pesanan?jenis=lomba"
AKSI_SETUJUI = "setujui_paket_lomba"
AKSI_TOLAK = "tolak_paket_lomba"
SECTION = "pesanan"
JUDUL = "Periksa bukti Paket Lomba"
SUBJUDUL = "Cocokkan nominal dengan mutasi rekening, lalu setujui atau tolak."
HASIL_SETUJU = "verifikasi_setuju"
HASIL_TOLAK = "verifikasi_tolak"
COPY_KONFIRMASI_SETUJUI = "Setujui transfer ini? Mode Lomba anak langsung aktif dan keputusan tidak dapat dibatalkan."
COPY_KONFIRMASI_SETUJUI_TUTUP = ("Setujui transfer ini? Lombanya sudah lewat atau tidak aktif, jadi Mode Lomba TIDAK menyala. "
                                 "Keputusan tidak dapat dibatalkan.")
COPY_KONFIRMASI_TOLAK = "Tolak bukti ini? Orang tua melihat alasannya dan dapat mengunggah ulang selama waktu bayar terbuka."
COPY_GALAT_KONFLIK = ("Tagihan ini sudah diputuskan, tidak menunggu verifikasi, atau ada bukti baru. "
                      "Buka ulang halamannya; tidak ada yang diubah.")
COPY_AKTIF = "Jika disetujui, Mode Lomba aktif sampai %s."
COPY_AKTIF_TANPA_TANGGAL = "Jika disetujui, Mode Lomba aktif sampai event diarsipkan."
COPY_TUTUP = "Lomba ini sudah lewat atau tidak aktif. Uang tetap bisa disetujui, tetapi Mode Lomba tidak menyala."
COPY_STATUS = {dasar.STATUS_LUNAS: "Disetujui", dasar.STATUS_MENUNGGU: "Menunggu verifikasi",
               dasar.STATUS_DITOLAK: "Ditolak (menunggu unggah ulang)", dasar.STATUS_KEDALUWARSA: "Kedaluwarsa",
               dasar.STATUS_BELUM_BAYAR: "Menunggu pembayaran", dasar.STATUS_DIREFUND: "Dana dikembalikan"}
Token = Tuple[str, str]


def _hidden(token: Token) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(token[0]), e(token[1])))


def _form_setujui(token: Token, sandi: str, akan_aktif: bool) -> str:
    konfirmasi = COPY_KONFIRMASI_SETUJUI if akan_aktif else COPY_KONFIRMASI_SETUJUI_TUTUP
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s%s%s'
            '<button class="admin-tombol" type="submit">Setujui transfer</button>%s</form>'
            % (RUTE_SETUJUI, e(konfirmasi), _hidden(token), sandi, vp.cek_nominal(), vp._bantu_setujui()))


def _form_tolak(token: Token, sandi: str) -> str:
    return ('<div class="admin-form-tolak"><button class="admin-tombol admin-tombol-sekunder" type="button" '
            'data-buka-tolak aria-expanded="false">%s</button><form method="post" action="%s" data-konfirmasi="%s" hidden>'
            '%s%s%s<button class="admin-tombol admin-bahaya" type="submit">Tolak bukti</button></form></div>'
            % (e(vp.COPY_RINGKAS_TOLAK), RUTE_TOLAK, e(COPY_KONFIRMASI_TOLAK), _hidden(token), alasan_tolak.field_html(),
               sandi))


def _mode_lomba(detail: Mapping) -> str:
    """Akibat persetujuan: aktif sampai kapan, atau tidak menyala; kosong bila sudah diputuskan setuju."""
    if detail["status"] in (dasar.STATUS_LUNAS, dasar.STATUS_DIREFUND):
        return ""
    if not detail["akan_aktif"]:
        return COPY_TUTUP
    if detail["tanggal"] is None:
        return COPY_AKTIF_TANPA_TANGGAL
    return COPY_AKTIF % tanggal_panjang(datetime.date.fromisoformat(detail["tanggal"]))


def _bukti_tampil(detail: Mapping) -> tuple:
    return tuple(vp.BuktiTampil(str(b["id"]), b["diunggah"], b["mime"], b["ukuran"], b["keadaan"],
                                "" if b["keadaan"] == "dihapus" else "%s?id=%d" % (RUTE_BUKTI, b["id"]))
                 for b in detail["bukti"])


def nama_paket(detail: Mapping) -> str:
    """"Persiapan OSN-K · 8 pertemuan" atau "… · upgrade les Private"."""
    isi = "upgrade les Private" if detail["jenis"] == sk.JENIS_UPGRADE else "%d pertemuan" % detail["pertemuan"]
    return "%s · %s · %s" % (detail["event"], detail["paket"], isi)


def halaman_detail(detail: Mapping, forms: Optional[Mapping], *, anak: str, sandi: str, baca_saja: bool, kembar: bool,
                   sekarang: float, bukti_id: Optional[str], lanjut, berkas_rusak: bool) -> str:
    isian = forms is not None
    putusan = {dasar.STATUS_LUNAS: False, dasar.STATUS_DITOLAK: True}.get(detail["status"])
    catatan = ('<p><span class="admin-badge">%s</span></p><p class="admin-meta">%s</p>'
               % (e(COPY_STATUS[detail["status"]]), e(_mode_lomba(detail))))
    isi = vp.tata_letak(
        _bukti_tampil(detail), order_id=detail["order_id"], rute_verifikasi=RUTE_VERIFIKASI, nominal=detail["nominal"],
        ringkasan_html="", anak=anak, jenis_paket=nama_paket(detail), terpilih=bukti_id, sekarang=sekarang,
        form_setujui=_form_setujui(forms["setujui"], sandi, detail["akan_aktif"]) if isian else "",
        form_tolak=_form_tolak(forms["tolak"], sandi) if isian else "", hasil_html=vp.kartu_hasil(putusan),
        catatan_nominal_html=catatan, alasan_tolak=vp.tolak_terakhir(detail["keputusan"]), lanjut=lanjut,
        berkas_rusak=berkas_rusak)
    dihapus = any(b["keadaan"] == "dihapus" for b in detail["bukti"])
    return (vp.spanduk_nominal_kembar(kembar) + isi
            + '<p class="admin-aksi-baca"><a class="admin-tautan" href="%s">%s</a></p>'
            % (e(RUTE_KOTAK_MASUK), e(vp.COPY_KEMBALI_DAFTAR))
            + ('<p class="admin-meta">%s</p>' % e(vp.COPY_BUKTI_DIHAPUS) if dihapus else "")
            + ('<p class="admin-meta">%s</p>' % e(vp.COPY_TANPA_SESI) if baca_saja else "") + vp._riwayat(detail["keputusan"]))
