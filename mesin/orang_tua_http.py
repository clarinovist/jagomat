"""Rute halaman orang tua di akun murid: `GET /murid/orang-tua` dan tiga POST PIN tirai.

Dijawab di permukaan murid (sebelum `_lolos_sandi`, dipanggil `student_http`). Aturan yang ditegakkan di sini:

- Gerbang: semua rute hanya hidup bila sakelar DAFTAR_AKUN_ANAK aktif. Mati -> fungsi ini mengembalikan False
  dan pemanggil memperlakukan jalur seperti rute murid tak dikenal (tanpa efek, tanpa jejak).
- `siswa_id` HANYA dari sesi (`students.siswa_dari_akun`); query/form tidak pernah dibaca untuk itu.
- Tirai terbuka disimpan di `tirai_orang_tua` (memori, terikat token sesi + akun + anak, 30 menit) dan hanya bisa
  dibuka untuk sesi cookie: Basic tidak punya token sesi sehingga tidak pernah membuka tirai.
- Laju PIN: `laju_masuk` dengan ruang tersendiri per (anak, IP); blokir diperiksa SEBELUM PBKDF2.
- CSRF: pola murid yang ada (cookie SameSite=Lax + `_asal_sama_post` di dispatcher untuk semua `/murid/`).
- Atur/ganti/hapus PIN hanya saat tirai terbuka atau anak belum punya PIN; hapus wajib centang konfirmasi.
- Kontak orang tua tidak pernah dibaca atau dirender.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import sqlite3
import time
import urllib.parse
from typing import Optional

import admin_store
import admin_store_core
import bantu_ai_sakelar
import daftar_anak_gate
import database
import harga
import kelas_masa
import kelas_store
import laju_masuk
import lomba_video
import lomba_video_pemutar as LVP
import orang_tua_bantu_ai as BA
import orang_tua_data
import orang_tua_guru
import orang_tua_kartu_les_baca as kartu_les_baca
import lomba_paket_murid_http
import orang_tua_kartu_lomba as kartu_lomba
import orang_tua_pages as halaman
import paket_belajar_gate
import paket_belajar_katalog as katalog
import pesanan_alur as alur
import pin_orang_tua_store as pin_store
import tirai_orang_tua as tirai
from orang_tua_style import RUTE
from peta_browser import SKRIP_CETAK
from support_pages import halaman_pesan_murid

_log = logging.getLogger(__name__)
RUTE_POST = (halaman.RUTE_PIN, halaman.RUTE_ATUR, halaman.RUTE_HAPUS)
LAPORAN_LENGKAP_AKTIF = True  # gerbang rilis: permanen hidup (sakelar adminnya dipensiunkan 15 Des 2026)
RUTE_PETA = halaman.RUTE_PETA
RUTE_PETA_PDF = halaman.RUTE_PETA + "/pdf"
RUANG_LAJU = "pin-orang-tua"
BATAS_FORM = 1024
BATAS_KOLOM_FORM = 8
KODE_PIN_SALAH = 200
KODE_DIBLOKIR = 429
KODE_PERLU_BUKA = 403
KODE_ISIAN_TIDAK_SAH = 400
KODE_TIDAK_ADA = 404


@dataclass(frozen=True)
class _Konteks:
    id_akun: str
    siswa_id: int
    token: Optional[str]  # token cookie sesi; None untuk Basic (tidak bisa membuka tirai)
    principal: Optional[object] = None  # principal sesi; dipakai kartu kode anak (form token)

    def terbuka(self) -> bool:
        return self.token is not None and tirai.terbuka(self.token, self.id_akun, self.siswa_id)

    def buka(self) -> None:
        if self.token is not None:
            tirai.buka(self.token, self.id_akun, self.siswa_id)

    def tutup(self) -> None:
        if self.token is not None:
            tirai.tutup(self.token, self.id_akun, self.siswa_id)


def tersedia() -> bool:
    """Gerbang tunggal: sakelar DAFTAR_AKUN_ANAK hidup (dipakai juga beranda murid)."""
    return daftar_anak_gate.aktif()


def _konteks(penangan, principal, siswa_id: int) -> _Konteks:
    token = penangan._ambil_token() if principal.metode == "cookie" else None
    return _Konteks(principal.id_akun, siswa_id, token or None, principal)


def _kunci_laju(penangan, siswa_id: int) -> tuple:
    ip = laju_masuk.ip_klien(penangan.headers, penangan.client_address)
    return (f"pin:{siswa_id}", f"{RUANG_LAJU}:{ip}")


def _kirim(penangan, isi: bytes, kode: int = 200) -> None:
    penangan._kirim_privat(isi, kode, skrip_sandi=True, skrip_cetak=SKRIP_CETAK.encode() in isi)


def _alihkan(penangan, tujuan: str) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _tujuan(kode_kabar: str = "") -> str:
    return RUTE + ("?" + urllib.parse.urlencode({"pesan": kode_kabar}) if kode_kabar else "")


def _kode_kabar(jalur_penuh: str) -> str:
    kueri = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    nilai = (kueri.get("pesan") or [""])[0]
    return nilai if nilai in halaman.KABAR else ""


def _tampilkan(penangan, kon, ctx: _Konteks, *, kabar: str = "", galat: str = "", kode: int = 200) -> None:
    """Form PIN bila anak punya PIN dan tirai tertutup (tanpa membaca isi); selain itu isi halaman."""
    ada_pin = pin_store.ada_pin(kon, ctx.siswa_id)
    if ada_pin and not ctx.terbuka():
        _kirim(penangan, halaman.halaman_pin(), kode)
        return
    # Kartu "Kode anak untuk guru" tidak lagi tampil (keputusan Pemilik 1 Des 2026, maintenance #2); kode dibuat admin.
    # Akun orang tua punya PIN sendiri, jadi blok PIN tirai lama tidak ditampilkan di ruangnya (None).
    if getattr(penangan, "ruang_anak", None) is not None:
        ada_pin = None
    isi = isi_halaman(kon, ctx, ada_pin=ada_pin, kabar=kabar, galat=galat, token_pesan=_token_pesan(penangan, ctx),
                      kartu_beli_lomba=lomba_paket_murid_http.kartu(kon, penangan, ctx.principal, ctx.siswa_id))
    _kirim(penangan, isi, kode)


def _token_pesan(penangan, ctx: _Konteks) -> Optional[str]:
    """Token tombol "Buka Peta Kemampuan" (form POST langsung ke pesan); None = tombol tetap tautan GET. Tanpa efek."""
    import pesanan_http
    try:
        return pesanan_http.token_pesan_murid(penangan, ctx.principal)
    except pesanan_http._GALAT_ALUR as galat:
        _log.warning("token pesan Peta dilewati: %s", type(galat).__name__)
        return None


BLOK_PIN_TANPA_SESI = halaman._blok_pin(False, False)  # blok PIN yang disisipkan halaman_isi bila ada_pin=False


def konteks_tautan(id_akun: str, siswa_id: int) -> _Konteks:
    """Konteks tanpa sesi untuk halaman tautan orang tua: tanpa token, jadi tirai tidak pernah terbuka."""
    return _Konteks(id_akun, siswa_id, None)


def isi_halaman(kon, ctx: _Konteks, *, ada_pin: Optional[bool], kabar: str = "", galat: str = "", kartu_kode: str = "",
                baca_saja: bool = False, token_pesan: Optional[str] = None, kartu_beli_lomba: str = "") -> bytes:
    """Isi halaman orang tua untuk satu anak. Dipakai halaman murid (`_tampilkan`) dan halaman tautan tanpa login.

    `baca_saja=True` hanya dipakai jalur tautan: tidak ada penulisan di DB utama maupun ledger. "Pilihan lain" di sana
    hanya tautan WhatsApp admin (tanpa rute tulis); penanda "Dibuka dari akun" hanya di akun murid.
    `ada_pin=None` = dibuka dari akun orang tua: tanpa penanda itu dan tanpa blok PIN tirai.
    `token_pesan` hanya dari sesi akun murid (`_tampilkan`); jalur tautan tidak mengirimnya, jadi tidak ada form pesan.
    `kartu_beli_lomba` (pilih Paket Lomba atau tagihannya) juga hanya dari akun murid.
    """
    data = orang_tua_data.kumpulkan(kon, ctx.id_akun, ctx.siswa_id, baca_saja=baca_saja)
    tautan = paket_belajar_gate.aktif()
    les = _les_anak(ctx) if tautan else None
    tagihan = _tagihan_paket(ctx) if tautan else ()
    return halaman.halaman_isi(data, ada_pin, kabar=kabar, galat=galat, tautan_paket=tautan,
                               masa_paket=_masa_paket(ctx) if tautan else (),
                               tagihan_paket=tagihan,
                               pindah=_pindah_anak(ctx, tagihan) if tautan else None,
                               kartu_kode=kartu_kode, guru=_guru_anak(kon, ctx),
                               harga_kelas=_harga_kelas() if tautan else {},
                               les=les, selesai=_selesai_anak(kon, ctx, les, baca_saja),
                               belum_pilih=_belum_ditempatkan(ctx) if tautan else None,
                               catatan=_catatan_anak(ctx) if tautan else None,
                               pilihan_lain=True,
                               perkembangan=_perkembangan(kon, ctx, baca_saja),
                               riwayat=_riwayat_bayar(kon, ctx, data),
                               nomor_wa=_nomor_wa() if (les is not None or baca_saja) else "",
                               sertakan_peta=baca_saja, baca_saja=baca_saja,
                               dibuka_dari_akun=not baca_saja and ada_pin is not None,
                               token_pesan=None if baca_saja else token_pesan,
                               kartu_lomba_html=kartu_beli_lomba + _kartu_lomba(kon, ctx, baca_saja,
                                                                                kelas=getattr(data, "kelas", None)))


def laporan_lengkap_aktif() -> bool:
    """Riwayat skor, aspek, perilaku, catatan guru di laporan (Fase 7). Konstanta kode, dibaca saat dipanggil."""
    return LAPORAN_LENGKAP_AKTIF is True


def _perkembangan(kon, ctx: _Konteks, baca_saja: bool) -> Optional[dict]:
    """Data Laporan Perkembangan (Fase 2) bila gerbang cek ulang hidup. Jalur tautan (baca_saja) tidak menilai/menulis."""
    import cek_ulang
    import cek_ulang_aturan
    if not cek_ulang_aturan.aktif():
        return None
    try:
        if not baca_saja:
            cek_ulang.selesaikan_jika_siap(kon, ctx.siswa_id)
        data = cek_ulang.laporan(kon, ctx.siswa_id)
        if data is not None:
            import laporan_perkembangan_materi
            data = {**data, "per_materi": laporan_perkembangan_materi.per_materi(
                kon, ctx.siswa_id, data, ada_paket_berikut=bool(_tagihan_paket(ctx)))}
        if data is not None and laporan_lengkap_aktif():
            import laporan_perkembangan_data
            data = {**data, "lengkap": laporan_perkembangan_data.lengkap(kon, ctx.siswa_id)}
        return data
    except (sqlite3.Error, ValueError) as galat:
        _log.warning("laporan perkembangan dilewati: %s", type(galat).__name__)
        return None


def _selesai_anak(kon, ctx: _Konteks, les, baca_saja: bool) -> Optional[dict]:
    """Isi kartu Paket selesai (mockup 28 Nov): hadir, materi dari jurnal 8 sesi, catatan akhir guru, tautan cek ulang.

    Hanya baca (tanpa lencana/tulis). Tautan cek ulang hanya di akun murid (bukan jalur tautan) dan hanya bila syarat
    cek ulang terpenuhi. Galat baca = None (kartu selesai tampil seperti sebelumnya).
    """
    if les is None or not les.selesai:
        return None
    import perjalanan_les_kartu as pk
    try:
        paket = pk.paket_anak(ctx.id_akun, ctx.siswa_id, alur.waktu_sekarang())
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError) as galat:
        _log.warning("paket selesai dilewati: %s", type(galat).__name__)
        return None
    if paket is None:
        return None
    titik = paket["titik"]
    hasil = {"hadir": sum(1 for t in titik if t.get("hadir") == "hadir"), "total": len(titik),
             "materi": list(dict.fromkeys(t["topik"] for t in titik if t.get("topik"))),
             "catatan_guru": None, "cek_ulang": None}
    try:
        import catatan_akhir_paket
        akhir = catatan_akhir_paket.terbaru(paket["order_id"])
        hasil["catatan_guru"] = akhir["teks"] if akhir else None
    except Exception as galat:  # noqa: BLE001 - tanpa catatan guru saja
        _log.warning("catatan akhir paket dilewati: %s", type(galat).__name__)
    if not baca_saja:
        import cek_ulang_http
        hasil["cek_ulang"] = cek_ulang_http.href_untuk(kon, ctx.id_akun, ctx.siswa_id)
    return hasil


def _riwayat_bayar(kon, ctx: _Konteks, data) -> list:
    """Pembayaran lunas milik (akun, anak) ini untuk kartu Riwayat pembayaran (baca-saja)."""
    import pesanan_pages
    import riwayat_pembayaran
    return riwayat_pembayaran.kumpulkan(kon, ctx.id_akun, ctx.siswa_id,
                                        data.status_pesanan == pesanan_pages.STATUS_SUDAH_DIBAYAR)


def _nomor_wa() -> str:
    """URL wa.me admin dari Pengaturan dukungan; belum diatur atau galat = "" (tombol pindah tidak tampil)."""
    import support_settings
    dukungan = support_settings.baca_publik()
    return "" if dukungan is None else dukungan.whatsapp_url


def _les_anak(ctx: _Konteks):
    """Kartu les dari jadwal anak (baca-saja, anak dari sesi/token). Galat baca = None (tanpa kartu)."""
    return kartu_les_baca.baca(ctx.id_akun, ctx.siswa_id, alur.waktu_sekarang())


def _belum_ditempatkan(ctx: _Konteks) -> tuple:
    """Kode semua paket lunas yang belum berpenempatan (F4: tombol pilih kelompok/jadwal). Galat baca = () (tanpa tombol)."""
    return kartu_les_baca.baca_semua_belum_ditempatkan(ctx.id_akun, ctx.siswa_id, alur.waktu_sekarang())


def _catatan_anak(ctx: _Konteks):
    """Catatan les terkirim terbaru untuk anak ini (baca-saja). Galat catatan = None (tanpa kartu)."""
    return kartu_les_baca.baca_catatan(ctx.siswa_id)


def _bantu_ai_aktif(kon) -> bool:
    """Sakelar `ortu_bantu_ai_aktif`; pembacaan bersama dengan hasil Latihan Lomba ada di `bantu_ai_sakelar`."""
    return bantu_ai_sakelar.aktif(kon)


def _kartu_lomba(kon, ctx: _Konteks, baca_saja: bool, kelas: Optional[int] = None) -> str:
    """Kartu Persiapan lomba dan bagian Hasil lomba, untuk akun murid dan jalur tautan (`baca_saja`, tanpa tulis).

    Pemanggil sudah menjalankan gerbang PIN tirai sebelum isi halaman dibentuk; gerbang sakelar ada di kartu itu sendiri.
    Tombol salin pertanyaan ikut hanya bila `ortu_bantu_ai_aktif` hidup; skripnya ditambahkan sekali setelah kedua bagian.
    Sakelar mati: `kartu` dipanggil seperti sebelumnya, tanpa argumen tambahan.
    Tombol "Tonton caranya" TIDAK bergantung pada sakelar itu: gerbangnya ada-tidaknya video untuk jenis soal (peta dibaca
    sekali, hanya SELECT, juga di jalur tautan); gaya dan skripnya ditambahkan hanya bila ada tombol sungguhan.
    """
    kini = kartu_lomba.waktu_kini()
    tambahan = {"kelas": kelas, "bantu_ai": True} if _bantu_ai_aktif(kon) else {}
    video = lomba_video.peta(kon)
    if video:
        tambahan = {**tambahan, "video": video}
    kartu = kartu_lomba.kartu(kon, ctx.siswa_id, kini, baca_saja=baca_saja, **tambahan)
    skrip = BA.SKRIP_BANTU_AI if BA.AWAL_TOMBOL in kartu else ""
    if LVP.ada_tombol(kartu):
        skrip = LVP.blok_gaya() + LVP.SKRIP_VIDEO + skrip
    return kartu + kartu_lomba.kartu_hasil(kon, ctx.siswa_id, baca_saja=baca_saja) + skrip


def _guru_anak(kon, ctx: _Konteks) -> Optional[dict]:
    """Blok kehadiran dan tugas dari Guru. Hanya dipanggil setelah gerbang tirai (`_tampilkan`); galat tak terduga = tanpa blok."""
    kini = alur.waktu_sekarang()
    try:
        return orang_tua_guru.kumpulkan_guru(kon, ctx.id_akun, ctx.siswa_id, kini, orang_tua_guru.hari_ini_wib(kini))
    except Exception as galat:  # blok tambahan: galat apa pun tidak boleh menjatuhkan halaman orang tua
        _log.warning("blok guru di halaman orang tua dilewati: %s", type(galat).__name__)
        return None


def _pindah_anak(ctx: _Konteks, tagihan: tuple):
    """Banner pindah paket (4e-4): paket terbaru beda jenis dari paket sebelumnya. Galat DB = tanpa banner."""
    if not tagihan:
        return None
    try:
        with kelas_store.buka(admin_store.BAWAAN) as kon_kelas:
            return kelas_masa.pindah_paket(kon_kelas, ctx.id_akun, ctx.siswa_id, tagihan)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError):
        return None


def _tagihan_paket(ctx: _Konteks) -> tuple:
    """Tagihan paket belajar anak yang belum dibayar (baca-saja). Galat DB (belum dipasang, rusak) = tanpa banner."""
    try:
        with kelas_store.buka(admin_store.BAWAAN) as kon_kelas:
            return kelas_masa.tagihan_tampil(kon_kelas, ctx.id_akun, ctx.siswa_id, alur.waktu_sekarang())
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError):
        return ()


def _masa_paket(ctx: _Konteks) -> tuple:
    """Masa paket anak dari DB kelas (baca-saja, anak dari sesi). Galat DB (belum dipasang, rusak) = tanpa banner."""
    try:
        with kelas_store.buka(admin_store.BAWAAN) as kon_kelas:
            return kelas_masa.masa_paket_anak(kon_kelas, ctx.id_akun, ctx.siswa_id, alur.waktu_sekarang())
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError):
        return ()


KODE_KELAS = (katalog.KODE_PRIVATE, katalog.KODE_MINI)


def _harga_kelas() -> dict:
    """Harga aktif Private dan Mini untuk pilihan kelas (baca-saja, pola funnel_http). Galat baca = None per produk."""
    try:
        with admin_store.buka_baca(admin_store.BAWAAN) as kon:
            return {kode: harga.harga_aktif(kon, kode) for kode in KODE_KELAS}
    except (admin_store_core.StoreBelumSiap, OSError, RuntimeError, ValueError, sqlite3.Error) as galat:
        _log.warning("harga kelas halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return {kode: None for kode in KODE_KELAS}


def tangani_get(penangan, kon, siswa_id: int) -> bool:
    """GET `/murid/orang-tua` untuk murid yang sudah sah dan terhubung; False bila gerbang mati."""
    if not tersedia():
        return False
    principal = penangan._principal()
    if principal is None:
        return False
    ctx = _konteks(penangan, principal, siswa_id)
    _tampilkan(penangan, kon, ctx, kabar=_kode_kabar(penangan.path))
    return True


def _tampilkan_peta(penangan, kon, ctx: _Konteks) -> None:
    """Form PIN bila anak punya PIN dan tirai tertutup (tanpa membaca peta); selain itu halaman laporan Peta."""
    if pin_store.ada_pin(kon, ctx.siswa_id) and not ctx.terbuka():
        _kirim(penangan, halaman.halaman_pin())
        return
    data = orang_tua_data.kumpulkan(kon, ctx.id_akun, ctx.siswa_id)
    _kirim(penangan, halaman.halaman_peta(data, nomor_wa=_nomor_wa() if data.peta is not None else ""))


def tangani_get_peta(penangan, kon, siswa_id: int) -> bool:
    """GET `/murid/orang-tua/peta` untuk murid yang sudah sah dan terhubung; False bila gerbang mati."""
    principal = penangan._principal() if tersedia() else None
    if principal is None:
        return False
    _tampilkan_peta(penangan, kon, _konteks(penangan, principal, siswa_id))
    return True


def _kirim_pdf(penangan, isi: bytes) -> None:
    """PDF privat: unduhan langsung, tanpa header/footer browser dan tanpa cache."""
    import peta_pdf

    penangan.send_response(200)
    penangan.send_header("Content-Type", "application/pdf")
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.send_header("Content-Disposition", f'attachment; filename="{peta_pdf.NAMA_BERKAS}"')
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("X-Content-Type-Options", "nosniff")
    penangan.send_header("Content-Security-Policy", "default-src 'none'; base-uri 'none'; frame-ancestors 'none'")
    penangan.end_headers()
    penangan.wfile.write(isi)


def _pdf_tidak_tersedia(penangan, kode: int, judul: str, pesan: str) -> None:
    penangan._kirim(halaman_pesan_murid(judul, f"<h1>{judul}</h1><p>{pesan}</p>"), kode)


def tangani_get_pdf(penangan, kon, siswa_id: int) -> bool:
    """GET `/murid/orang-tua/peta/pdf`: unduh PDF dengan gerbang, tirai, dan kepemilikan yang sama.

    Tidak menulis DB; `siswa_id` hanya dari sesi pemanggil. Tirai tertutup = 403 + formulir PIN,
    bukan PDF. Laporan belum ada = 404 murid.
    """
    import peta_pdf

    principal = penangan._principal() if tersedia() else None
    if principal is None:
        return False
    ctx = _konteks(penangan, principal, siswa_id)
    if pin_store.ada_pin(kon, ctx.siswa_id) and not ctx.terbuka():
        _kirim(penangan, halaman.halaman_pin(), KODE_PERLU_BUKA)
        return True
    data = orang_tua_data.kumpulkan(kon, ctx.id_akun, ctx.siswa_id)
    if data.peta is None:
        _pdf_tidak_tersedia(penangan, KODE_TIDAK_ADA, "Laporan belum tersedia",
                            "Peta Kemampuan belum terbit untuk anak ini.")
        return True
    try:
        isi = peta_pdf.pdf_laporan(data.peta)
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        _log.warning("PDF Peta gagal dibuat untuk siswa %s", siswa_id)
        _pdf_tidak_tersedia(penangan, 503, "Laporan belum bisa diunduh", "Coba lagi beberapa saat.")
        return True
    _kirim_pdf(penangan, isi)
    return True


def _baca_form(penangan) -> Optional[dict]:
    """Form urlencoded kecil dengan kunci tunggal; None bila tidak sah. Kunci tak dikenal tidak pernah dibaca."""
    from kontak_http import _baca_form as baca
    return baca(penangan)


def _tolak_masuk(penangan) -> None:
    penangan._kirim(halaman_pesan_murid("Perlu masuk", "<h1>Halaman murid</h1>"), 401)


def _siswa_sesi(kon, principal) -> Optional[int]:
    import students
    return students.siswa_dari_akun(kon, principal.pengguna)


def _buka_dengan_pin(penangan, kon, ctx: _Konteks, data: dict) -> None:
    if not pin_store.ada_pin(kon, ctx.siswa_id):
        _alihkan(penangan, _tujuan())
        return
    kunci = _kunci_laju(penangan, ctx.siswa_id)
    if laju_masuk.sedang_diblokir(*kunci):
        _kirim(penangan, halaman.halaman_pin(halaman.COPY_PIN_DIBLOKIR), KODE_DIBLOKIR)
        return
    if not pin_store.periksa_pin(kon, ctx.siswa_id, data.get("pin")):
        laju_masuk.catat_gagal(*kunci)
        _kirim(penangan, halaman.halaman_pin(halaman.COPY_PIN_SALAH), KODE_PIN_SALAH)
        return
    laju_masuk.catat_berhasil(*kunci)
    ctx.buka()
    _alihkan(penangan, _tujuan())


def _boleh_ubah(kon, ctx: _Konteks) -> bool:
    return not pin_store.ada_pin(kon, ctx.siswa_id) or ctx.terbuka()


def _atur_pin(penangan, kon, ctx: _Konteks, data: dict) -> bool:
    """Pasang/ganti PIN; True bila berhasil (respons sudah dikirim bila gagal)."""
    if not _boleh_ubah(kon, ctx):
        _kirim(penangan, halaman.halaman_pin(halaman.COPY_PIN_PERLU_BUKA), KODE_PERLU_BUKA)
        return False
    pin, ulang = data.get("pin"), data.get("pin_ulang")
    if not pin_store.pin_sah(pin) or pin != ulang:
        _tampilkan(penangan, kon, ctx, galat=halaman.COPY_PIN_TIDAK_SAH, kode=KODE_ISIAN_TIDAK_SAH)
        return False
    pin_store.simpan(kon, ctx.siswa_id, pin, int(time.time()))
    return True


def _hapus_pin(penangan, kon, ctx: _Konteks, data: dict) -> bool:
    if not pin_store.ada_pin(kon, ctx.siswa_id):
        _alihkan(penangan, _tujuan())
        return False
    if not ctx.terbuka():
        _kirim(penangan, halaman.halaman_pin(halaman.COPY_PIN_PERLU_BUKA), KODE_PERLU_BUKA)
        return False
    if data.get("konfirmasi") != "1":
        _tampilkan(penangan, kon, ctx, galat=halaman.COPY_KONFIRMASI_WAJIB, kode=KODE_ISIAN_TIDAK_SAH)
        return False
    pin_store.hapus(kon, ctx.siswa_id)
    return True


def _ubah_dalam_transaksi(penangan, ctx: _Konteks, jalur: str, data: dict) -> Optional[str]:
    """Jalankan atur/hapus di satu transaksi tulis; kode kabar bila berhasil, None bila respons sudah dikirim."""
    aksi = _atur_pin if jalur == halaman.RUTE_ATUR else _hapus_pin
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        if not aksi(penangan, kon, ctx, data):
            return None
    return "pin-dipasang" if jalur == halaman.RUTE_ATUR else "pin-dihapus"


def tangani_post(penangan, jalur: str) -> bool:
    """POST PIN tirai; False bila jalur bukan milik modul atau gerbang mati (jatuh ke perilaku rute tak dikenal)."""
    if jalur not in RUTE_POST or not tersedia():
        return False
    principal = penangan._principal()
    if principal is None or principal.peran != "murid":
        _tolak_masuk(penangan)
        return True
    data = _baca_form(penangan)
    if data is None:
        penangan._tolak_isian()
        return True
    with database.buka() as kon:
        siswa_id = _siswa_sesi(kon, principal)
        if siswa_id is None:
            penangan._kirim(halaman_pesan_murid("404", "<h1>Halaman tidak ada</h1>"), KODE_TIDAK_ADA)
            return True
        ctx = _konteks(penangan, principal, siswa_id)
        if jalur == halaman.RUTE_PIN:
            _buka_dengan_pin(penangan, kon, ctx, data)
            return True
    kabar = _ubah_dalam_transaksi(penangan, ctx, jalur, data)
    if kabar is None:
        return True
    if jalur == halaman.RUTE_ATUR:
        ctx.buka()
    else:
        ctx.tutup()
    import tirai_tautan
    tirai_tautan.tutup_siswa(ctx.siswa_id)  # PIN diganti/dihapus: tirai tautan /ortu/<token> lama tidak berlaku lagi
    _alihkan(penangan, _tujuan(kabar))
    return True
