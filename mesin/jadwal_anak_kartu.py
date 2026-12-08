"""Kartu "Sesi berikutnya" di beranda anak (`/murid`): waktu WIB, durasi, nama login guru; tanpa tautan atau id.

Gerbang sakelar `paket_belajar_gate.aktif()`. Baca-saja: DB admin lewat `jadwal_store.buka` (mode ro) dan daftar akun
lewat `auth.muat_akun` (hanya nama login guru aktif). Galat baca = tanpa kartu (fail-silent, log tanpa data), supaya
beranda tidak pernah rusak karena fitur tambahan ini.
"""
from __future__ import annotations

import html
import logging
import sqlite3
from typing import Optional, Tuple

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
_IKON_KAMERA = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3"/></svg>'
)


def _tombol_masuk(masuk, ada_tautan: bool) -> str:
    """Tombol Masuk kelas. Href hanya ke rute server; tautan meeting tidak pernah ada di HTML anak."""
    import les_anak_teks as teks
    import masuk_kelas

    if masuk is None:
        return ""
    if masuk.status != masuk_kelas.STATUS_BUKA:
        return (f'<span class="la-masuk mati" aria-disabled="true">{_IKON_KAMERA}{TEKS_MASUK}</span>'
                f'<span class="la-les-ket">Bisa ditekan mulai '
                f'{html.escape(teks.hari_jam_ringkas_wib(masuk.buka_pada))}</span>')
    if not ada_tautan:
        return f'<p class="la-ajak">{TEKS_TANPA_TAUTAN}</p>'
    return (f'<a class="la-masuk aktif" href="{RUTE_MASUK}">{_IKON_KAMERA}{TEKS_MASUK}</a>'
            f'<span class="la-les-ket">{TEKS_SIAPKAN}</span>')


def kartu_les_html(sesi: dict, nama_guru: Optional[str], *, masuk=None, ada_tautan: bool = False,
                   sekarang: Optional[str] = None) -> str:
    """Varian "Les berikutnya" (gerbang tugas guru menyala): kartu teal penuh, judul relatif WIB, pertemuan ke-N
    dari 8, sapaan guru (dan kelompok + teman untuk Mini), serta tombol Masuk kelas selebar kartu.
    """
    import domain_clock
    import les_anak_style
    import les_anak_teks as teks
    import masuk_kelas

    hari_ini = teks.tanggal_wib(sekarang) if sekarang else domain_clock.hari_wib()
    judul = teks.judul_les_wib(sesi["mulai"], hari_ini)
    sapaan = html.escape(teks.sapaan_guru(nama_guru))
    kelompok = (sesi.get("kelompok") or "").strip()
    if kelompok:
        anggota = int(sesi.get("anggota") or 0)
        ekor = f" dan {anggota} teman" if anggota > 0 else ""
        baris_guru = f"Pertemuan {int(sesi['ke'])} dari {pertemuan.PERTEMUAN_KE_MAKS} · {html.escape(kelompok)} · {sapaan}{ekor}"
    else:
        baris_guru = f"Pertemuan {int(sesi['ke'])} dari {pertemuan.PERTEMUAN_KE_MAKS} · bersama {sapaan}"
    pita = (f'<span class="la-les-hitung">Mulai {int(masuk.menit_lagi)} menit lagi</span>'
            if masuk is not None and masuk.status == masuk_kelas.STATUS_BUKA and ada_tautan and masuk.menit_lagi
            else "")
    berlangsung = f'<p class="la-les-meta"><b>{TEKS_BERLANGSUNG}</b></p>' if sesi["berlangsung"] else ""
    return (f'<style>{les_anak_style.GAYA_KARTU}</style>'
            f'<section class="la-les" aria-labelledby="{ID_JUDUL}">'
            f'<h2 id="{ID_JUDUL}" class="la-les-alis">{JUDUL_LES}</h2>'
            f'{pita}'
            f'<p class="la-les-judul">{html.escape(judul)}</p>'
            f'<p class="la-les-meta">{baris_guru}</p>'
            f'{berlangsung}{_tombol_masuk(masuk, ada_tautan)}</section>')


def _kartu_les_dari_db(kon, akun_id: str, siswa_id: int, sesi: dict, kini: str) -> Tuple[str, bool]:
    import masuk_kelas
    masuk = masuk_kelas.keadaan(sesi["mulai"], sesi["menit"], kini, masuk_kelas.menit_buka())
    buka = masuk.status == masuk_kelas.STATUS_BUKA
    ada = buka and masuk_kelas.tujuan(kon, akun_id, siswa_id, kini) is not None
    return kartu_les_html(sesi, _nama_guru(sesi["guru_id"]), masuk=masuk, ada_tautan=ada, sekarang=kini), buka


JUDUL_TUNGGU_PENEMPATAN = "Jadwal les sedang disiapkan"
JUDUL_TUNGGU_JADWAL = "Jadwal pertemuan sedang disusun"
JUDUL_SELESAI = "Paket lesmu sudah selesai"
TEKS_SETELAH_JADWAL = "Tombol Masuk kelas muncul di sini setelah jadwalnya siap."
TEKS_SETELAH_SUSUN = "Tombol Masuk kelas muncul di sini setelah jadwalnya ada."
ALIS_PRIVATE = "Les privat"
ALIS_MINI = "Mini Class"
LABEL_SELESAI = "paket selesai"


def _mini(kode_paket: str) -> bool:
    import paket_belajar_katalog as katalog
    return kode_paket == katalog.KODE_MINI


def _jenis_topbar(kode_paket: str) -> str:
    import paket_belajar_katalog as katalog
    return katalog.ambil(kode_paket).nama


def _judul_tunggu(keadaan: str) -> str:
    # dibaca saat dipanggil: konstanta `baca` belum ada saat impor melingkar (paket_guru_baca -> kelas_alur_baca -> modul ini)
    if keadaan == baca.KEADAAN_TUNGGU_PENEMPATAN:
        return JUDUL_TUNGGU_PENEMPATAN
    return JUDUL_TUNGGU_JADWAL if keadaan == baca.KEADAAN_TUNGGU_JADWAL else JUDUL_SELESAI


def _meta_tunggu(keadaan: str, mini: bool, sapaan: str) -> str:
    if keadaan == baca.KEADAAN_TUNGGU_PENEMPATAN:
        cari = "kelompok dan jadwal les" if mini else "guru dan jam les"
        return f"Admin Jagomat sedang mencarikan {cari} untukmu. {TEKS_SETELAH_JADWAL}"
    if keadaan == baca.KEADAAN_TUNGGU_JADWAL:
        susun = "jadwal kelompokmu" if mini else "jadwal pertemuanmu"
        return f"{sapaan} sedang menyusun {susun}. {TEKS_SETELAH_SUSUN}"
    maks = pertemuan.PERTEMUAN_KE_MAKS
    return f"{maks} dari {maks} pertemuan selesai. Mau lanjut les? Minta Ayah/Bunda memperpanjang paketnya."


def kartu_tunggu_html(keadaan: dict, nama_guru: Optional[str]) -> str:
    """Kartu pengganti "Les berikutnya" saat tanpa sesi mendatang (mockup ruang-anak 5b/5c/5d, 8 Des 2026).

    Tanpa tombol: Masuk kelas belum/tidak ada, dan tautan layar Paket selesai tetap satu-satunya di kartu Perjalanan les
    (`perjalanan_les_kartu`, pembaca paket yang sama dengan rutenya). Hanya sapaan guru, tanpa id/lokasi/tautan meeting.
    """
    import les_anak_style
    import les_anak_teks as teks

    jenis = keadaan["keadaan"]
    mini = _mini(keadaan["paket"])
    sapaan = teks.sapaan_guru(nama_guru)
    alis = ALIS_MINI if mini else ALIS_PRIVATE
    if jenis != baca.KEADAAN_TUNGGU_PENEMPATAN:
        alis = f"{alis} · bersama {sapaan}"
    return (f'<style>{les_anak_style.GAYA_KARTU}</style>'
            f'<section class="la-les" aria-labelledby="{ID_JUDUL}">'
            f'<h2 id="{ID_JUDUL}" class="la-les-alis">{html.escape(alis)}</h2>'
            f'<p class="la-les-judul">{html.escape(_judul_tunggu(jenis))}</p>'
            f'<p class="la-les-meta">{html.escape(_meta_tunggu(jenis, mini, sapaan))}</p></section>')


def _kartu_tunggu_dari_db(kon, akun_id: str, siswa_id: int, kini: str) -> str:
    keadaan = baca.keadaan_tanpa_sesi(kon, akun_id, siswa_id, kini)
    if keadaan is None:
        return ""
    nama = _nama_guru(keadaan["guru_id"]) if keadaan["guru_id"] else None
    return kartu_tunggu_html(keadaan, nama)


def _kartu_dari_db(akun_id: str, siswa_id: int, kini: str) -> Tuple[str, bool]:
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        sesi = baca.sesi_berikutnya_murid(kon, akun_id, siswa_id, kini)
        if sesi is None:
            return _kartu_tunggu_dari_db(kon, akun_id, siswa_id, kini), False
        if guru_tugas_aturan.guru_tugas_aktif():
            return _kartu_les_dari_db(kon, akun_id, siswa_id, sesi, kini)
    return kartu_html(sesi, _nama_guru(sesi["guru_id"])), False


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


def info_paket_topbar(akun_id, siswa_id, *, sekarang=None) -> str:
    """'Private · Kak X' atau 'Mini Class · Kak X' untuk topbar beranda les; "" bila galat.

    Tanpa sesi mendatang (mockup 5b/5d): menunggu penempatan = jenis paket saja; paket selesai = 'Private · paket selesai'.
    """
    if akun_id is None or not paket_belajar_gate.aktif():
        return ""
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        import les_anak_teks as teks
        import paket_guru_baca
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            keadaan = baca.keadaan_tanpa_sesi(kon, akun_id, siswa_id, kini)
            if keadaan is not None and keadaan["keadaan"] == baca.KEADAAN_TUNGGU_PENEMPATAN:
                return _jenis_topbar(keadaan["paket"])
            if keadaan is not None and keadaan["keadaan"] == baca.KEADAAN_SELESAI:
                return f"{_jenis_topbar(keadaan['paket'])} · {LABEL_SELESAI}"
            penempatan = baca.penempatan_terbaru(kon, akun_id, siswa_id, kini)
            if penempatan is None:
                return ""
            ringkas = paket_guru_baca.ringkas_penempatan(kon, penempatan["order_id"])
            jenis = "Mini Class" if (ringkas.get("kelompok") or "").strip() else "Private"
            return f"{jenis} · {teks.sapaan_guru(_nama_guru(penempatan['guru_id']))}"
    except GALAT_BACA as galat:
        _log.warning("info paket topbar dilewati: %s", type(galat).__name__)
        return ""


def kartu_beranda_dan_buka(akun_id, siswa_id, *, sekarang=None) -> Tuple[str, bool]:
    """(HTML kartu sesi berikutnya, True bila kelas sedang dalam jendela Masuk kelas). Tanpa memanggil jam dua kali."""
    if akun_id is None or not paket_belajar_gate.aktif():
        return "", False
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        return _kartu_dari_db(akun_id, siswa_id, kini)
    except GALAT_BACA as galat:
        _log.warning("kartu sesi anak dilewati: %s", type(galat).__name__)
        return "", False


def kartu_beranda_untuk(akun_id, siswa_id, *, sekarang=None) -> str:
    """Kartu "Sesi berikutnya" untuk beranda anak; "" (tanpa kartu) bila sakelar mati, akun tidak ada, atau galat baca."""
    return kartu_beranda_dan_buka(akun_id, siswa_id, sekarang=sekarang)[0]
