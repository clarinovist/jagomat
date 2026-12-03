"""Catatan guru akhir paket (Fase 7, K-F): `GET`/`POST /guru/catatan-akhir/<order_id>` + daftar "perlu diisi".

Identitas HANYA dari sesi (principal peran guru). Bukan guru, sakelar `laporan_lengkap_aktif` mati, id cacat, order
bukan murid guru ini (`guru_murid_baca.murid_milik`), atau paket belum selesai = 404 byte-identik rute tak dikenal tanpa
tulis. POST: laju, form persis {token, teks}, token terikat order (403), teks 1..600 (400). Sukses = PRG 303 ke
`/guru/jadwal` (v1) atau beranda `/guru` saat Panel Guru v2 hidup (P8a). Catatan append-only; menulis lagi = versi baru (yang terbaru tampil di Laporan Perkembangan). Pratinjau Laporan Perkembangan di layar ini baca saja.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
import urllib.parse
from contextlib import closing
from pathlib import Path
from typing import List, Optional

import admin_store
import admin_store_core
import catatan_akhir_paket as cap
import form_token
import guru_catatan_dasar
import guru_jadwal_http as jadwal_http
import guru_murid_baca as murid_baca
import guru_pertemuan_ortu as ortu
import jadwal_store as js
import lembaga_http
import lencana_les
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan
from teacher_shell import _halaman_stitch

_log = logging.getLogger(__name__)
PREFIX = "/guru/catatan-akhir/"
DOMAIN_TOKEN = b"guru-catatan-akhir-v1:"
_POLA_ID = re.compile(r"kor_[0-9a-f]{32}")
BATAS_FORM = 4096
_GALAT = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError, guru_catatan_dasar.GalatCatatanSesi)


def aktif() -> bool:
    import orang_tua_http
    return orang_tua_http.laporan_lengkap_aktif()


def _titik(kon, murid: dict, kini: str) -> list:
    return ortu.perjalanan_untuk_anak(kon, murid["akun_id"], int(murid["siswa_id"]), kini)


def _selesai(kon, murid: dict, kini: str) -> bool:
    return _paket_selesai(_titik(kon, murid, kini), kini)


def _paket_selesai(titik: list, kini: str) -> bool:
    return bool(titik) and lencana_les.paket_selesai(titik, kini)


def perlu_diisi(guru_id: str, kini: str) -> List[dict]:
    """Murid guru ini yang paketnya selesai tetapi belum punya catatan akhir paket (untuk halaman jadwal guru)."""
    if not aktif():
        return []
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            selesai = [m for m in murid_baca.murid_saya(kon, guru_id, kini) if _selesai(kon, m, kini)]
        ada = cap.sudah_ada(m["order_id"] for m in selesai)
        nama = murid_baca.nama_dan_kode(m["siswa_id"] for m in selesai)
    except _GALAT as galat:
        _log.warning("catatan akhir paket tertunda tidak terbaca: %s", type(galat).__name__)
        return []
    return [{"order_id": m["order_id"], "nama": nama.get(m["siswa_id"], {}).get("nama", "Anak")}
            for m in selesai if not ada.get(m["order_id"])]


def bagian_jadwal(guru_id: str, kini: str) -> str:
    """Kartu "Perlu kamu kerjakan: catatan akhir paket" untuk halaman jadwal guru; '' bila tidak ada."""
    daftar = perlu_diisi(guru_id, kini)
    if not daftar:
        return ""
    butir = "".join('<li><a class="jadwal-tautan-st" href="%s%s">Tulis catatan akhir paket %s</a></li>'
                    % (PREFIX, html.escape(m["order_id"]), html.escape(m["nama"])) for m in daftar)
    return ('<section class="jadwal-kartu-st" aria-label="Perlu kamu kerjakan"><h2>Perlu kamu kerjakan</h2>'
            '<p>Paket les murid ini sudah selesai. Catatan Anda tampil di Laporan Perkembangan orang tua.</p>'
            '<ul>%s</ul></section>' % butir)


def _muat(principal, jalur: str, kini: str) -> Optional[dict]:
    order_id = jalur[len(PREFIX):]
    if _POLA_ID.fullmatch(order_id) is None:
        return None
    with js.buka(admin_store.BAWAAN) as kon:
        murid = murid_baca.murid_milik(kon, principal.id_akun, order_id, kini)
        if murid is None:
            return None
        titik = _titik(kon, murid, kini)
        if not _paket_selesai(titik, kini):
            return None
    return {**murid, "titik": titik}


def _token(principal, penangan, order_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=order_id)


def _tujuan_kembali() -> tuple:
    """(href, label) kembali: beranda Panel Guru v2 bila hidup (P8a), selain itu "Setelah sesi" v1 seperti semula."""
    import guru_panel_http
    if guru_panel_http.aktif():
        return "/guru", "Kembali ke beranda"
    return "/guru/jadwal", "Kembali ke jadwal"


def _order_cek_terbaru(kon, siswa_id: int) -> Optional[str]:
    """order_id cek ulang berskor terbaru anak ini (baris yang sama dengan `cek_ulang.laporan`); None bila belum ada."""
    import cek_ulang
    if not cek_ulang.ada(kon):
        return None
    baris = kon.execute("SELECT order_id FROM cek_ulang WHERE siswa_id = ? AND skor IS NOT NULL ORDER BY id DESC LIMIT 1",
                        (siswa_id,)).fetchone()
    return None if baris is None else baris[0]


def _laporan_baca(kon, siswa_id: int, order_id: str) -> Optional[dict]:
    """Laporan Perkembangan seperti jalur tautan orang tua (`orang_tua_http._perkembangan`), tanpa `selesaikan_jika_siap`.

    Hanya laporan paket INI: cek ulang berskor terbaru harus milik `order_id` catatan akhir ini. Laporan paket lain
    (mis. paket sebelumnya dengan guru lain) tidak ditampilkan ke guru paket ini.
    """
    import cek_ulang
    import laporan_perkembangan_materi as lpm
    if _order_cek_terbaru(kon, siswa_id) != order_id:
        return None
    data = cek_ulang.laporan(kon, siswa_id)
    if data is None:
        return None
    return {**data, "per_materi": lpm.per_materi(kon, siswa_id, data, ada_paket_berikut=False)}


def _perkembangan(siswa_id: int, order_id: str) -> Optional[dict]:
    """Pratinjau guru: baca saja dari DB belajar (`mode=ro`). Gerbang mati, DB belum ada, atau galat baca = None."""
    import cek_ulang_aturan
    import database
    import laporan_perkembangan_data as lpd
    import orang_tua_http
    if not cek_ulang_aturan.aktif() or not Path(database.BAWAAN).exists():
        return None
    try:
        with closing(murid_baca._belajar_ro()) as kon:
            data = _laporan_baca(kon, siswa_id, order_id)
            if data is not None and orang_tua_http.laporan_lengkap_aktif():
                data = {**data, "lengkap": lpd.lengkap(kon, siswa_id)}
            return data
    except (sqlite3.Error, ValueError) as galat:
        _log.warning("pratinjau laporan perkembangan dilewati: %s", type(galat).__name__)
        return None


def _halaman_v2(principal, penangan, murid: dict, nama: str, lama: Optional[dict]) -> bytes:
    import guru_catatan_akhir_pages as ui
    import guru_panel_http as panel_http
    from guru_panel_pages import tanggal_pendek
    selesai = [t for t in murid["titik"] if t.get("sudah_mulai")]
    data = {"nama": nama, "mini": bool(murid.get("kelompok_id")), "titik": murid["titik"],
            "tanggal_akhir": tanggal_pendek(selesai[-1]["mulai"]) if selesai else "",
            "aksi": PREFIX + murid["order_id"], "token": _token(principal, penangan, murid["order_id"]),
            "maks": cap.MAKS, "teks": lama["teks"] if lama else "",
            "perkembangan": _perkembangan(int(murid["siswa_id"]), murid["order_id"])}
    gerbang = panel_http._gerbang(principal)
    gerbang["lembaga"] = panel_http._pemilik_lembaga(principal)
    cat, periksa = panel_http._lencana(principal, gerbang)
    return ui.halaman(data, menu=panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
                      nama_guru=panel_http._nama_guru(principal), wa=panel_http._wa_guru(principal) or "")


def _halaman(principal, penangan, murid: dict) -> bytes:
    lama = cap.terbaru(murid["order_id"])
    nama = murid_baca.nama_dan_kode([murid["siswa_id"]]).get(int(murid["siswa_id"]), {}).get("nama", "Anak")
    import guru_panel_http
    if guru_panel_http.aktif():
        return _halaman_v2(principal, penangan, murid, nama, lama)
    isi = ('<main class="jt-st"><h1>Catatan akhir paket: %s</h1><p>Tulis satu catatan ringkas untuk orang tua: kemajuan, '
           'kebiasaan belajar, dan saran berikutnya. Tanpa nomor telepon atau data pribadi. Maks. %d karakter.</p>'
           '<form method="post" action="%s%s"><input type="hidden" name="token" value="%s">'
           '<label>Catatan<textarea name="teks" maxlength="%d" rows="6" required>%s</textarea></label>'
           '<button type="submit">Simpan catatan</button></form><p><a href="%s">%s</a></p></main>'
           % (html.escape(nama), cap.MAKS, PREFIX, html.escape(murid["order_id"]),
              html.escape(_token(principal, penangan, murid["order_id"])), cap.MAKS,
              html.escape(lama["teks"]) if lama else "", *_tujuan_kembali()))
    return _halaman_stitch("Catatan akhir paket", isi, ident=jadwal_http._ident(principal), privat=True)


def _form(penangan) -> Optional[dict]:
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None or penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True,
                                         strict_parsing=bool(tubuh), max_num_fields=3)
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(v) != 1 for v in pasangan.values()):
        return None
    return {k: v[0] for k, v in pasangan.items()}


def _tolak(penangan, kode: int, teks: str) -> None:
    judul = "Catatan belum bisa disimpan"
    penangan._kirim_privat(halaman_pesan(judul, "<h1>%s</h1><p>%s</p>" % (judul, html.escape(teks))), kode)


def tangani_get(penangan, jalur: str) -> bool:
    if not jalur.startswith(PREFIX):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        murid = _muat(principal, jalur, jadwal_http._kini())
        if murid is None:
            lembaga_http._tidak_ada(penangan)
            return True
        penangan._kirim_privat(_halaman(principal, penangan, murid))
    except _GALAT as galat:
        _log.warning("catatan akhir paket tidak terbaca: %s", type(galat).__name__)
        lembaga_http._tidak_ada(penangan)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    if not jalur.startswith(PREFIX):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    kini = jadwal_http._kini()
    try:
        murid = _muat(principal, jalur, kini)
    except _GALAT:
        murid = None
    if murid is None:
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        _tolak(penangan, 429, "Coba lagi sebentar.") if galat.status == 429 else penangan._tolak_isian(galat.status)
        return True
    data = _form(penangan)
    if data is None or set(data) != {"token", "teks"}:
        penangan._tolak_isian()
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"], domain=DOMAIN_TOKEN,
                                aksi=murid["order_id"]):
        penangan._tolak_isian(403)
        return True
    try:
        cap.simpan(murid["order_id"], int(murid["siswa_id"]), principal.id_akun, data["teks"], kini)
    except ValueError as galat:
        return _tolak(penangan, 400, str(galat)) or True
    except guru_catatan_dasar.GalatCatatanSesi:
        return _tolak(penangan, 503, "Coba lagi sebentar.") or True
    lembaga_http._alihkan(penangan, _tujuan_kembali()[0])
    return True
