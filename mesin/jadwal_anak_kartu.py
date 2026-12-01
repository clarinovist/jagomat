"""Kartu "Sesi berikutnya" di beranda anak (`/murid`): waktu WIB, durasi, nama login guru; tanpa tautan atau id.

Gerbang sakelar `paket_belajar_gate.aktif()`. Baca-saja: DB admin lewat `jadwal_store.buka` (mode ro) dan daftar akun
lewat `auth.muat_akun` (hanya nama login guru aktif). Galat baca = tanpa kartu (fail-silent, log tanpa data), supaya
beranda tidak pernah rusak karena fitur tambahan ini.
"""
from __future__ import annotations

import html
import logging
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import auth
import guru_pertemuan_aturan as pertemuan
import guru_tugas_aturan
import jadwal_anak_baca as baca
import jadwal_store
import paket_belajar_gate
import pesanan_alur
from pesanan_transfer_pages import waktu_wib

_log = logging.getLogger(__name__)
GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
PERAN_GURU = "guru"
JUDUL = "Sesi berikutnya"
TEKS_BERLANGSUNG = "Sedang berlangsung"
ID_JUDUL = "judul-jadwal-anak"


def _nama_guru(guru_id: str) -> Optional[str]:
    """Nama login guru aktif (peran guru, tidak dinonaktifkan) atau None; id guru tidak pernah dikembalikan."""
    for akun in auth.muat_akun():
        # Elemen yang bukan dict (berkas sandi rusak) dilewati, bukan galat: beranda tetap 200.
        if not isinstance(akun, dict):
            continue
        if akun.get("id_akun") == guru_id and akun.get("peran") == PERAN_GURU and not akun.get("dinonaktifkan"):
            return akun.get("pengguna")
    return None


def nama_guru(guru_id: str) -> Optional[str]:
    """Antarmuka publik `_nama_guru` untuk modul lain: nama login guru aktif atau None."""
    return _nama_guru(guru_id)


def _baris_kelompok(sesi: dict) -> str:
    """Baris "Kelompok X · N teman" untuk Mini; "" untuk Private/tanpa nama. Hanya nama kelompok dan angka teman."""
    nama = (sesi.get("kelompok") or "").strip()
    if not nama:
        return ""
    anggota = int(sesi.get("anggota") or 0)
    ekor = f" · {anggota} teman" if anggota > 0 else ""
    return f"<p>Kelompok {html.escape(nama)}{ekor}</p>"


def kartu_html(sesi: dict, nama_guru: Optional[str]) -> str:
    """Kartu satu sesi: waktu WIB, durasi, baris guru bila ada, dan penanda berlangsung. Semua teks di-escape."""
    baris = [f"<p>{html.escape(waktu_wib(sesi['mulai']))}</p>", f"<p>Durasi: {sesi['menit']} menit</p>"]
    if nama_guru is not None:
        baris.append(f"<p>Guru: {html.escape(nama_guru)}</p>")
    kelompok = _baris_kelompok(sesi)
    if kelompok:
        baris.append(kelompok)
    if sesi["berlangsung"]:
        baris.append(f"<p><b>{TEKS_BERLANGSUNG}</b></p>")
    return (f'<section class="murid-latihan-lain-st" aria-labelledby="{ID_JUDUL}" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{ID_JUDUL}">{JUDUL}</h2></div>'
            f'<div class="st-kartu">{"".join(baris)}</div></section>')


JUDUL_LES = "Les berikutnya"


RUTE_MASUK = "/murid/kelas/masuk"
TEKS_MASUK = "Masuk kelas"
TEKS_SIAPKAN = "Lewat Zoom atau Google Meet. Siapkan kertas dan pensil, ya."
TEKS_TANPA_TAUTAN = "Tautan kelas belum disiapkan. Kabari Ayah/Bunda supaya menghubungi admin Jagomat."


def _tombol_masuk(masuk, ada_tautan: bool) -> str:
    """Tombol Masuk kelas. Href hanya ke rute server; tautan meeting tidak pernah ada di HTML anak."""
    import les_anak_teks as teks
    import masuk_kelas

    if masuk is None:
        return ""
    if masuk.status != masuk_kelas.STATUS_BUKA:
        return (f'<span class="la-tombol mati" aria-disabled="true">{TEKS_MASUK}</span>'
                f'<p class="la-redup">Bisa ditekan mulai {html.escape(teks.hari_jam_wib(masuk.buka_pada))}</p>')
    if not ada_tautan:
        return f'<p class="la-ajak">{TEKS_TANPA_TAUTAN}</p>'
    lagi = f'<p class="la-alis"><span>Mulai {int(masuk.menit_lagi)} menit lagi</span></p>' if masuk.menit_lagi else ""
    return (f'{lagi}<a class="la-tombol" href="{RUTE_MASUK}">{TEKS_MASUK}</a>'
            f'<p class="la-redup">{TEKS_SIAPKAN}</p>')


def kartu_les_html(sesi: dict, nama_guru: Optional[str], *, masuk=None, ada_tautan: bool = False) -> str:
    """Varian "Les berikutnya" (gerbang tugas guru menyala): hari + jam WIB, pertemuan ke-N dari 8, sapaan guru,
    dan tombol Masuk kelas (aktif hanya dalam jendela waktu; tautan meeting hanya lewat redirect server).
    """
    import les_anak_style
    import les_anak_teks as teks

    waktu = teks.hari_jam_wib(sesi["mulai"])
    baris = [f'<p class="la-judul">{html.escape(waktu)}</p>',
             f'<p>Pertemuan {int(sesi["ke"])} dari {pertemuan.PERTEMUAN_KE_MAKS} · bersama '
             f'{html.escape(teks.sapaan_guru(nama_guru))}</p>']
    kelompok = _baris_kelompok(sesi)
    if kelompok:
        baris.append(kelompok)
    baris.append(f'<p class="la-redup">Durasi {int(sesi["menit"])} menit</p>')
    if sesi["berlangsung"]:
        baris.append(f"<p><b>{TEKS_BERLANGSUNG}</b></p>")
    baris.append(_tombol_masuk(masuk, ada_tautan))
    return (f'<style>{les_anak_style.GAYA_KARTU}</style>'
            f'<section class="murid-latihan-lain-st" aria-labelledby="{ID_JUDUL}" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{ID_JUDUL}">{JUDUL_LES}</h2></div>'
            f'<div class="st-kartu la-kartu">{"".join(baris)}</div></section>')


def _kartu_les_dari_db(kon, akun_id: str, siswa_id: int, sesi: dict, kini: str) -> str:
    import masuk_kelas
    masuk = masuk_kelas.keadaan(sesi["mulai"], sesi["menit"], kini, masuk_kelas.menit_buka())
    ada = masuk.status == masuk_kelas.STATUS_BUKA and masuk_kelas.tujuan(kon, akun_id, siswa_id, kini) is not None
    return kartu_les_html(sesi, _nama_guru(sesi["guru_id"]), masuk=masuk, ada_tautan=ada)


def _kartu_dari_db(akun_id: str, siswa_id: int, kini: str) -> str:
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        sesi = baca.sesi_berikutnya_murid(kon, akun_id, siswa_id, kini)
        if sesi is None:
            return ""
        if guru_tugas_aturan.guru_tugas_aktif():
            return _kartu_les_dari_db(kon, akun_id, siswa_id, sesi, kini)
    return kartu_html(sesi, _nama_guru(sesi["guru_id"]))


def ada_paket_aktif(akun_id, siswa_id, *, sekarang=None) -> bool:
    """True bila anak punya penempatan paket AKTIF (walau sesi berikutnya belum/ sudah habis). Gagal baca = False."""
    if akun_id is None or not paket_belajar_gate.aktif():
        return False
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return baca.ada_order_aktif(kon, akun_id, siswa_id, kini)
    except GALAT_BACA as galat:
        _log.warning("status paket anak tidak terbaca: %s", type(galat).__name__)
        return False


def kartu_beranda_untuk(akun_id, siswa_id, *, sekarang=None) -> str:
    """Kartu "Sesi berikutnya" untuk beranda anak; "" (tanpa kartu) bila sakelar mati, akun tidak ada, atau galat baca."""
    if akun_id is None or not paket_belajar_gate.aktif():
        return ""
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        return _kartu_dari_db(akun_id, siswa_id, kini)
    except GALAT_BACA as galat:
        _log.warning("kartu sesi anak dilewati: %s", type(galat).__name__)
        return ""
