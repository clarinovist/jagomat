"""Rute admin Unggah contoh soal Lomba (P7g-2): unggah, hapus, dan unduh berkas privat.

Gerbang tiap rute: sakelar `lomba_unggah_aktif` hidup DAN pengelola. Selain itu 404 identik (`h._tidak_ada`) tanpa
membaca body, tanpa menyentuh folder, dan tanpa membuat DB. Basic boleh unduh (baca), tidak boleh tulis (403).
Urutan POST unggah; tiap langkah yang gagal berhenti tanpa tulis, dan satu finally membersihkan semua sementara:
1 gerbang; 2 sesi berkuki dan asal sama (403); 3 Content-Type multipart dengan boundary (400);
4 Transfer-Encoding (400), Content-Length tunggal 1..batas (413), keduanya tanpa membaca body;
5 semafor tidak-blok (503); 6 folder dan sapu sementara; 7 body ke sementara (terpotong 400);
8 urai, token (403), isian (400); 9 salin dan validasi tiap berkas (400); 10 sidik ganda (409);
11 resmikan semua dan simpan satu transaksi (galat DB 503, berkas akhir dihapus); 12 PRG 303.
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
from pathlib import Path
from typing import Callable, List, Mapping, Optional, Sequence, Tuple

import admin_http as h
import admin_lomba_contoh_pages as pages
import admin_lomba_pages as halaman
import admin_security
import form_token
import lomba_contoh_bentuk as B
import lomba_contoh_berkas as berkas
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta
import lomba_contoh_status as status
import lomba_contoh_unggah as unggah
import pengaturan_les
import time

_log = logging.getLogger(__name__)

KUNCI_SAKELAR = "lomba_unggah_aktif"
SKRIP_UNGGAH = pages.SKRIP_UNGGAH  # disambung ke CSP lewat skrip_tambahan di _halaman_admin dan _kirim_privat
DOMAIN_TOKEN = b"admin-lomba-contoh-v1:"
AKSI_UNGGAH = "unggah"
KELAS_SAH = frozenset(pages.KELAS)
MAKS_SUMBER = 80
MAKS_FIELD_HAPUS = 4
MAKS_PANJANG_CL = 12
UMUR_SAPU_DETIK = 24 * 60 * 60
RUTE_TAB = "/admin/lomba?tab=bank"
POLA_JALUR_BERKAS = re.compile(r"/admin/lomba/contoh/([0-9a-f]{32})/(unduh|hapus)")
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_SESI = "Masuk melalui formulir untuk tindakan ini."
COPY_LINTAS = "Permintaan lintas situs ditolak."
COPY_FORMAT = "Format unggahan tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang tersimpan."
BYTE_PER_MB = 1024 * 1024
COPY_UKURAN = ("Ukuran unggahan melewati batas: maks. %d berkas, %d MB per berkas. Tidak ada yang tersimpan."
               % (B.MAKS_BERKAS_PER_KIRIM, B.BATAS_BERKAS // BYTE_PER_MB))
COPY_BERKAS_BANYAK = ("Satu kiriman maksimal %d berkas. Pilih ulang berkasnya, lalu kirim lagi. Tidak ada yang tersimpan."
                      % B.MAKS_BERKAS_PER_KIRIM)
COPY_FORMAT_LOMBA = ("Format lomba maksimal %d karakter dalam satu baris. Tidak ada yang tersimpan."
                     % B.MAKS_FORMAT_LOMBA)
COPY_TERPUTUS = "Unggahan terputus atau terlalu lama. Coba lagi dengan berkas yang sama."
COPY_BERKAS = "Berkas harus PDF, JPG, atau PNG, paling besar 20 MB."
COPY_ISIAN = "Isian unggahan tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang tersimpan."
COPY_SHA = "Berkas ini sudah pernah diunggah."
COPY_SIBUK = "Unggahan lain sedang diproses. Coba lagi sebentar."
COPY_LAYANAN = "Unggahan belum bisa diproses sekarang. Coba lagi sebentar. Tidak ada yang diubah."
COPY_NAMA_DRAF = "Nama bank sudah dipakai. Pilih bank itu atau beri nama lain. Tidak ada yang tersimpan."
COPY_BANK_BARU_SALAH = "Nama bank baru hanya diisi bila memilih Bank baru. Tidak ada yang tersimpan."
_BACAAN_KOSONG = {"berkas": None, "draf": (), "muatan": {}}


class _Tolak(Exception):
    """Galat yang sudah punya kode dan pesan ramah untuk klien."""

    def __init__(self, kode: int, pesan: str):
        super().__init__(pesan)
        self.kode = kode
        self.pesan = pesan


class _TidakAda(Exception):
    """Gerbang, id, atau berkas tidak dikenal: 404 identik."""


def _sakelar_hidup() -> bool:
    try:
        return pengaturan_les.nilai(KUNCI_SAKELAR) is True
    except (sqlite3.Error, OSError, ValueError, KeyError):
        _log.warning("sakelar unggah contoh lomba tidak terbaca; dianggap mati")
        return False


def _gerbang(penangan):
    """Principal pengelola bila sakelar hidup; None = 404 identik. Tidak pernah membaca body."""
    if not _sakelar_hidup():
        return None
    return h._principal_admin(penangan)


def _aksi_hapus(berkas_id: str) -> str:
    return "hapus:" + berkas_id


def _token(principal, sesi: str, aksi: str) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=aksi)


def _pastikan_token(principal, sesi: str, token, aksi: str) -> None:
    if not form_token.token_sah(principal, sesi, token, domain=DOMAIN_TOKEN, aksi=aksi):
        raise _Tolak(403, COPY_TOKEN)


def _sesi(penangan, principal) -> str:
    """Sesi berkuki untuk tulis; Basic = 403 tanpa efek."""
    try:
        return h._wajib_cookie(penangan, principal)
    except PermissionError:
        raise _Tolak(403, COPY_SESI) from None


def _pastikan_asal(penangan) -> None:
    try:
        admin_security._asal_sama(penangan.headers)
    except PermissionError:
        raise _Tolak(403, COPY_LINTAS) from None


def _boundary(penangan) -> str:
    headers = penangan.headers
    if len(headers.get_all("Content-Type", [])) != 1:
        raise _Tolak(400, COPY_FORMAT)
    boundary = unggah.boundary_dari(headers.get("Content-Type"))
    if boundary is None:
        raise _Tolak(400, COPY_FORMAT)
    return boundary


def _panjang_tubuh(penangan) -> int:
    """Content-Length tepat satu dan 1..batas; Transfer-Encoding ditolak. Tanpa membaca body."""
    headers = penangan.headers
    if headers.get("Transfer-Encoding"):
        raise _Tolak(400, COPY_FORMAT)
    nilai = headers.get_all("Content-Length", [])
    if len(nilai) != 1:
        raise _Tolak(413, COPY_UKURAN)
    teks = nilai[0].strip()
    if not teks.isascii() or not teks.isdigit() or len(teks) > MAKS_PANJANG_CL:
        raise _Tolak(413, COPY_UKURAN)
    panjang = int(teks)
    if not 1 <= panjang <= unggah.batas_tubuh():
        raise _Tolak(413, COPY_UKURAN)
    return panjang


def _tulis_tubuh(penangan, panjang: int, folder: Path, sementara: List[Path]) -> Path:
    fd, tubuh = berkas.buat_sementara(folder)
    sementara.append(tubuh)
    try:
        unggah.tulis_tubuh(penangan.rfile, panjang, fd, soket=penangan.connection)
    finally:
        os.close(fd)
    return tubuh


def _periksa_isian(form: unggah.UnggahForm) -> dict:
    sumber = form.sumber.strip()
    if form.kelas not in KELAS_SAH:
        raise _Tolak(400, COPY_ISIAN)
    if not sumber or len(sumber) > MAKS_SUMBER or not sumber.isprintable():
        raise _Tolak(400, COPY_ISIAN)
    bank, draf = _bank_unggahan(form.bank, form.bank_baru)
    format_lomba = _format_lomba(form.format_lomba)
    return {"sumber": sumber, "kelas": form.kelas, "bank": bank, "draf": draf,
            "format_lomba": format_lomba, "format_beda": int(format_lomba is not None)}


def _format_lomba(mentah: Optional[str]) -> Optional[str]:
    """Teks "Format lomba" opsional: kosong = None; selain itu 1..MAKS_FORMAT_LOMBA karakter yang bisa dicetak."""
    teks = (mentah or "").strip()
    if not teks:
        return None
    if len(teks) > B.MAKS_FORMAT_LOMBA or not teks.isprintable():
        raise _Tolak(400, COPY_FORMAT_LOMBA)
    return teks


def _bank_unggahan(bank: str, bank_baru: Optional[str]) -> Tuple[str, Optional[Tuple[str, str]]]:
    """Bank tujuan berkas: kode, bank draf yang ada, atau bank draf baru (id, nama) bila bank = baru."""
    nama = (bank_baru or "").strip()
    if bank == pages.KODE_BANK_BARU:
        draf_id = peta.id_draf_baru()
        return draf_id, (draf_id, peta.bersihkan_nama_draf(nama))
    if nama:
        raise _Tolak(400, COPY_BANK_BARU_SALAH)
    if not peta.bank_tujuan_sah(bank):
        raise _Tolak(400, COPY_ISIAN)
    return bank, None


def _salin_semua(mm, form: unggah.UnggahForm, folder: Path, sementara: List[Path]) -> list:
    salinan = []
    for bagian in form.berkas:
        try:
            hasil = unggah.salin_berkas(mm, bagian.awal, bagian.akhir, folder)
        except berkas.BerkasTidakSah:
            raise _Tolak(400, COPY_BERKAS) from None
        sementara.append(hasil.sementara)
        salinan.append((bagian.nama_tampil, hasil))
    return salinan


def _pastikan_sha_unik(salinan: list) -> None:
    sidik = [hasil.sha256 for _nama, hasil in salinan]
    if len(set(sidik)) != len(sidik) or dasar.sha_ada(sidik):
        raise _Tolak(409, COPY_SHA)


def _baris_db(nama: str, nama_tampil: bytes, hasil, isian: dict, oleh: str, kini: int) -> dict:
    return {
        "id": nama, "nama_tampil": unggah.bersihkan_nama_tampil(nama_tampil), "mime": hasil.mime,
        "ukuran": hasil.ukuran, "sha256": hasil.sha256, "sumber": isian["sumber"],
        "kelas_sasaran": isian["kelas"], "bank_tujuan": isian["bank"], "format_beda": isian["format_beda"], "format_lomba": isian["format_lomba"],
        "diunggah": dasar.iso_dari_detik(kini), "oleh": oleh,
    }


def _draf_dari(isian: dict, oleh: str, kini: int) -> Optional[dict]:
    if isian["draf"] is None:
        return None
    draf_id, nama = isian["draf"]
    return peta.draf_dict(draf_id, nama, oleh, kini)


def _simpan(salinan: list, folder: Path, isian: dict, oleh: str, kini: int) -> None:
    """Resmikan semua berkas lalu tulis satu transaksi; galat di tengah menghapus berkas akhir yang sudah jadi."""
    akhir: List[str] = []
    try:
        baris = []
        for nama_tampil, hasil in salinan:
            nama = berkas.resmikan(hasil.sementara, folder)
            akhir.append(nama)
            baris.append(_baris_db(nama, nama_tampil, hasil, isian, oleh, kini))
        dasar.simpan_banyak(baris, draf_baru=_draf_dari(isian, oleh, kini))
    except BaseException:
        for nama in akhir:
            berkas.hapus(nama, folder)
        raise


def _proses_unggah(penangan, principal, sesi: str, folder: Path, boundary: str, panjang: int,
                   sementara: List[Path]) -> None:
    try:
        tubuh = _tulis_tubuh(penangan, panjang, folder, sementara)
    except unggah.TubuhTerpotong:
        raise _Tolak(400, COPY_TERPUTUS) from None
    with unggah.mmap_baca(tubuh) as mm:
        form = _urai(mm, boundary)
        _pastikan_token(principal, sesi, form.token, AKSI_UNGGAH)
        isian = _periksa_isian(form)
        salinan = _salin_semua(mm, form, folder, sementara)
    _pastikan_sha_unik(salinan)
    try:
        _simpan(salinan, folder, isian, principal.pengguna, int(time.time()))
    except dasar.SudahAda:
        raise _Tolak(409, COPY_SHA) from None
    except dasar.NamaDrafDipakai:
        raise _Tolak(400, COPY_NAMA_DRAF) from None


def _urai(mm, boundary: str) -> unggah.UnggahForm:
    try:
        return unggah.urai(mm, boundary)
    except unggah.BerkasTerlaluBanyak:
        raise _Tolak(400, COPY_BERKAS_BANYAK) from None
    except unggah.UnggahTidakSah:
        raise _Tolak(400, COPY_FORMAT) from None


def _unggah(penangan, principal) -> None:
    sesi = _sesi(penangan, principal)
    _pastikan_asal(penangan)
    boundary = _boundary(penangan)
    panjang = _panjang_tubuh(penangan)
    if not unggah.kunci_tidak_blok():
        raise _Tolak(503, COPY_SIBUK)
    sementara: List[Path] = []
    try:
        folder = berkas.pastikan_folder()
        berkas.sapu_sementara(folder, UMUR_SAPU_DETIK)
        _proses_unggah(penangan, principal, sesi, folder, boundary, panjang, sementara)
    finally:
        for jalur in sementara:
            jalur.unlink(missing_ok=True)
        unggah.lepas_kunci()
    h._redirect(penangan, RUTE_TAB + "&hasil=unggah")


def _hapus(penangan, principal, berkas_id: str) -> None:
    sesi = _sesi(penangan, principal)
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD_HAPUS)
    _pastikan_token(principal, sesi, data.get("token"), _aksi_hapus(berkas_id))
    if dasar.ambil(berkas_id) is None:
        raise _TidakAda()
    folder = berkas.pastikan_folder()
    berkas.hapus(berkas_id, folder)
    dasar.tandai_hapus(berkas_id, principal.pengguna, "admin", int(time.time()))
    h._redirect(penangan, RUTE_TAB + "&hasil=hapus")


def _kirim_berkas(penangan, baris: dict, arsip) -> None:
    penangan.send_response(200)
    penangan.send_header("Content-Type", baris["mime"])
    penangan.send_header("Content-Length", str(baris["ukuran"]))
    penangan.send_header("Content-Disposition", 'attachment; filename="contoh-%s.%s"' % (
        baris["id"][:8], berkas.EKSTENSI[baris["mime"]]))
    penangan.send_header("X-Content-Type-Options", "nosniff")
    penangan.send_header("Cache-Control", "no-store, private")
    penangan.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
    penangan.send_header("Cross-Origin-Resource-Policy", "same-origin")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.end_headers()
    try:
        while True:
            potongan = arsip.read(B.POTONGAN_BACA)
            if not potongan:
                break
            penangan.wfile.write(potongan)
    except OSError:
        # Header sudah terkirim: jangan tulis halaman galat ke aliran yang sama. Klien putus/baca gagal = log saja.
        _log.warning("unduh contoh lomba terhenti setelah header terkirim")


def _unduh(penangan, berkas_id: str) -> None:
    baris = dasar.ambil(berkas_id)
    if baris is None:
        raise _TidakAda()
    try:
        arsip = berkas.buka_baca(berkas_id)
    except FileNotFoundError:
        raise _TidakAda() from None
    with arsip:
        _kirim_berkas(penangan, baris, arsip)


def _pecah(jalur: str, akhiran: str) -> Optional[str]:
    cocok = POLA_JALUR_BERKAS.fullmatch(jalur)
    if cocok is None or cocok.group(2) != akhiran:
        return None
    return cocok.group(1)


def _jalankan(penangan, principal, aksi: Callable[[], None]) -> None:
    try:
        aksi()
    except _Tolak as galat:
        h._galat(penangan, galat.kode, galat.pesan)
    except (_TidakAda, peta.BerkasTidakAda):
        h._tidak_ada(penangan)
    except peta.PetaTolak as galat:
        h._galat(penangan, 400, str(galat))
    except PermissionError:
        h._galat(penangan, 403, COPY_TOKEN)
    except ValueError:
        h._galat(penangan, 400, COPY_ISIAN)
    except (sqlite3.Error, OSError, berkas.BerkasContohError):
        _log.warning("unggah contoh lomba gagal diproses")
        h._galat(penangan, 503, COPY_LAYANAN)


def tangani_get(penangan, jalur: str) -> bool:
    """GET unduh berkas. False untuk jalur di luar rute ini; gerbang tertutup = 404 identik."""
    berkas_id = _pecah(jalur, "unduh")
    if berkas_id is None:
        import admin_lomba_contoh_detail_http as detail  # lokal: modul detail mengimpor modul ini
        return detail.tangani_get(penangan, jalur)
    principal = _gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _jalankan(penangan, principal, lambda: _unduh(penangan, berkas_id))
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST unggah (`/unggah`) dan hapus (`/<id>/hapus`). False untuk jalur di luar rute ini."""
    if jalur == pages.RUTE_UNGGAH:
        aksi = _unggah
    else:
        berkas_id = _pecah(jalur, "hapus")
        if berkas_id is None:
            import admin_lomba_contoh_detail_http as detail
            return detail.tangani_post(penangan, jalur)

        def aksi(penangan, principal):
            return _hapus(penangan, principal, berkas_id)
    principal = _gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _jalankan(penangan, principal, lambda: aksi(penangan, principal))
    return True


def isi_tab_bank(penangan, principal, hasil: Optional[str], ringkasan: Sequence[Mapping],
                 pemakaian: Mapping[str, int]) -> str:
    """Tab Bank soal: bank kode dan bank draf, kartu unggah, dan tabel berkas. Sakelar mati = tanpa unggah, draf, atau DB."""
    if not _sakelar_hidup():
        return halaman.halaman_bank(ringkasan, pemakaian)
    token_unggah, token_hapus = _tokens(penangan, principal)
    bacaan = _bacaan_tab()
    tambahan = pages.bagian_unggah(bacaan["berkas"], token_unggah, token_hapus, hasil, draf=bacaan["draf"],
                                   status_per_berkas=_status_per_berkas(bacaan))
    return halaman.halaman_bank(ringkasan, pemakaian, tambahan, baris_draf=pages.baris_draf(_pasangan_draf(bacaan)),
                                catatan=_catatan_kode(bacaan, ringkasan))


def _bacaan_tab() -> dict:
    """Berkas, bank draf, dan peta; galat DB = log, lalu tab tetap 200 tanpa tambahan."""
    try:
        return {"berkas": dasar.daftar(), "draf": dasar.daftar_draf(), "muatan": peta.muatan()}
    except (sqlite3.Error, OSError):
        _log.warning("data bank contoh lomba tidak terbaca; tab Bank soal tanpa tambahan")
        return dict(_BACAAN_KOSONG)


def _status_per_berkas(bacaan: Mapping) -> dict:
    return {b["id"]: status.status_berkas(bacaan["muatan"].get(b["id"], status.PETA_KOSONG))
            for b in (bacaan["berkas"] or ())}


def _angka_bank(bank_id: str, bacaan: Mapping) -> dict:
    daftar = [bacaan["muatan"].get(b["id"], status.PETA_KOSONG)
              for b in (bacaan["berkas"] or ()) if b["bank_tujuan"] == bank_id]
    return status.ringkas_bank(daftar)


def _pasangan_draf(bacaan: Mapping) -> list:
    return [(draf, _angka_bank(draf["id"], bacaan)) for draf in bacaan["draf"]]


def _catatan_kode(bacaan: Mapping, ringkasan: Sequence[Mapping]) -> dict:
    """Catatan per bank kode: jenis baru yang sudah disetujui Pemilik tetapi belum dibuat."""
    disetujui = {r["id"]: _angka_bank(r["id"], bacaan)["disetujui"] for r in ringkasan}
    return {kode: "%d disetujui untuk dibuat" % n for kode, n in disetujui.items() if n}


def _tokens(penangan, principal) -> Tuple[Optional[str], Optional[Callable[[str], str]]]:
    if principal.metode != "cookie":
        return None, None
    sesi = h._wajib_cookie(penangan, principal)
    return _token(principal, sesi, AKSI_UNGGAH), (lambda berkas_id: _token(principal, sesi, _aksi_hapus(berkas_id)))
