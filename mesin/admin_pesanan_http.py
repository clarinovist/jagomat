"""Rute admin `/admin/pesanan` (Kotak masuk), `/admin/pesanan/tagihan` (detail tagihan), dan `/admin/pesanan/order`.

Satu permukaan kecil di bawah `/admin/`: sudah dijawab `admin_http` sebelum palang guru, jadi
anonim, murid, dan guru menerima 404 yang sama dengan rute admin tak dikenal (`h._tidak_ada`)
SEBELUM ledger dibaca. Aturan yang ditegakkan di sini:

- Hanya peran admin (`h._principal_admin`). Aksi memakai pola uang yang sama dengan panel
  langganan: `h._token_final` (CSRF + tinjauan bertanda tangan terikat aksi dan sesi + sandi ulang)
  dan wajib sesi berkuki.
- `order_id` hanya dari tinjauan bertanda tangan (`target_id`), bukan field form. Form periksa harus
  kosong dan form refund hanya `catatan_kode` (+ `keterangan` alasan tulis sendiri, `nominal` opsional, dan
  `transfer_balik` = centang wajib); field lain (termasuk `akun_id`) = 400. Nominal tidak sah, centang kosong, atau
  tabel nominal belum terpasang untuk refund sebagian = galat sebelum tulisan.
  `keterangan` (K5b): wajib dan divalidasi (`pesanan_refund_alasan`) bila kode `lainnya`; kosong diabaikan untuk kode lain,
  berisi + kode lain = 400. Teks tidak sah = 400 dengan copy khusus; tabel alasan belum terpasang = 503.
- Periksa: `akun_id` dibaca dari ledger di server, bukan dari form; hanya bila gerbang pembayaran terbuka
  (`pesanan_http._runtime_bila_terbuka`); tertutup = pesan jujur tanpa panggilan provider dan tanpa efek.
- Refund: hanya CATATAN (`pesanan.catat_refund`), tanpa panggilan API refund dan tidak dibatasi gerbang.
  `catatan_kode` divalidasi enum di sini; galat domain tak terduga = 503 (bukan 400). `operasi_id`
  deterministik per order (idempoten, satu catatan per order); `dicatat_oleh` = id akun admin sesi.
- Voucher (V3, domain `purna`): `/admin/pesanan/voucher` (aksi `catat_voucher_pakai`, form hanya `catatan_kode`
  dari `schema_purna.CATATAN_PAKAI`, `operasi_id` deterministik per order). Pola, token, galat, dan PRG sama dengan refund;
  skema purna belum terpasang = PesananKonflik dari domain = 409. Refund sesudah voucher dipakai ditolak domain, bukan
  hanya disembunyikan. Aksi admin "catat laporan terbit" DIHAPUS (D1-2, 24 Nov 2026): laporan ditulis dan diterbitkan Guru
  (`peta_laporan_guru_http`), dan `/admin/pesanan/terbit` kini rute tak dikenal (404 identik).
- Jejak: catatan refund itu sendiri (pelaku, kode, waktu; tabel append-only). Aksi periksa tidak
  menulis jurnal admin (kontrak jurnal `operasi_admin` tidak diubah); efeknya tercatat sebagai pengamatan ledger.
- Tidak ada `str(galat)` di respons; PRG: pengalihan 303 ke Detail order (`/admin/pesanan/order?id=&hasil=`)
  dengan kode hasil dari enum tetap. `order_id` di pengalihan berasal dari tinjauan bertanda tangan.
- Daftar tanpa form tindakan: form periksa dan refund hanya ada di Detail order (token per aksi dibuat di sana,
  hanya untuk sesi berkuki). Detail order: admin saja, id divalidasi persis, order tak ada = 404 identik rute tak dikenal.
- Sejak F2 `/admin/pesanan` adalah **Kotak masuk**: satu daftar semua pembayaran (Peta Kemampuan, Latihan Harian,
  Paket Belajar) dari `admin_pembayaran_semua.baca` + `lengkapi_anak_akun`, disaring `?jenis=` dan `?status=`, diurutkan
  (menunggu verifikasi terlama dulu), dipotong `?hal=` 25 baris. Kunci `?status=` lama (`menunggu`, `belum_bayar`,
  `dibayar`, `ditolak`) tetap diterima supaya tautan lama tidak putus; `?halaman=` lama juga masih dibaca.
  Hanya render + kueri baca: tombol "Periksa" menuju halaman verifikasi jenis yang sudah ada, tombol lain ke
  `/admin/pesanan/tagihan?kode=` (kerangka Detail tagihan untuk ketiga jenis, baca-saja).
- Pencarian Kotak masuk (nama anak atau kode tagihan) lewat POST `/admin/pesanan` dengan token CSRF admin, pola
  Anak & orang tua; hasil dirender langsung. Kata kunci tidak pernah masuk URL (T4c-0).
- Tidak ada kontak orang tua di halaman ini: pembaca hanya mengisi `nama_anak`/`akun`, tanpa nomor WhatsApp.
"""
from __future__ import annotations

import hashlib
import logging
import re
import sqlite3

import admin_http as h
import admin_labels as L
import admin_pembayaran_pages as masuk_ui
import admin_pembayaran_semua as bayar_semua
import admin_pesanan_detail_pages as dui
import admin_pesanan_pages as ui
import admin_pola
import admin_rekening_http
import admin_security
import admin_store
import admin_tagihan_baca as tagihan_baca
import admin_tagihan_browser as tagihan_browser
import admin_tagihan_pages as tagihan_ui
import admin_verifikasi_http
import auth
import cek_ringkasan_admin
import database
import harian_langganan_dasar as hd
import harian_refund
import kelas_dasar as kd
import kelas_rincian
import kelas_store
import lomba_paket_dasar as ld
import lomba_paket_putusan
import nama_akun as nama_akun_mod
import pengembalian_kelas
import pesanan
import pesanan_admin_transfer
import pesanan_dasar as pd
import pesanan_alur as alur
import pesanan_http
import pesanan_midtrans
import pesanan_rekening
import pesanan_admin_order
import pesanan_refund_alasan as refund_alasan
import pesanan_refund_nominal as refund_nominal
import pesanan_status as st
import purna
from admin_komponen import e as _e
from admin_pesanan_aksi import periksa_order
from schema_pesanan import CATATAN_REFUND
from schema_purna import CATATAN_PAKAI
import schema_refund_nominal

RUTE = ui.RUTE
RUTE_PERIKSA = ui.RUTE_PERIKSA
RUTE_REFUND = ui.RUTE_REFUND
RUTE_VOUCHER = ui.RUTE_VOUCHER
RUTE_ORDER = ui.RUTE_ORDER
RUTE_TAGIHAN = bayar_semua.RUTE_TAGIHAN
RUTE_ANAK = "/admin?section=siswa"  # detail anak admin (tab Ringkasan)
AKSI_PERIKSA = "periksa_pesanan"
AKSI_REFUND = "catat_refund_pesanan"
AKSI_VOUCHER = "catat_voucher_pakai"
AKSI_RUTE = {RUTE_PERIKSA: AKSI_PERIKSA, RUTE_REFUND: AKSI_REFUND, RUTE_VOUCHER: AKSI_VOUCHER}
_AKSI_UI = {ui.AKSI_PERIKSA: AKSI_PERIKSA, ui.AKSI_REFUND: AKSI_REFUND, ui.AKSI_VOUCHER: AKSI_VOUCHER}
MAKS_HALAMAN = 100000
# Kotak masuk: `q` lama di GET diterima lalu diabaikan (tautan lama tidak 404); kata kunci hanya lewat POST.
KUNCI_QUERY_KOTAK = frozenset(("hal", "halaman", "hasil", "status", "jenis", "q"))
KUNCI_POST_KOTAK = frozenset(("q", "jenis", "status", "hal"))
PANJANG_CARI = 60  # sama dengan maxlength isian cari
_POLA_ORDER = re.compile(r"ord_[0-9a-f]{32}")
_POLA_REFUND = re.compile(r"(?:ord|hor|kor|lor)_[0-9a-f]{32}")  # Peta, Latihan Harian, Paket Belajar, Paket Lomba
_PANJANG_OPERASI = 32
_GALAT_BACA = (admin_store.StoreBelumSiap, pesanan.PesananError, sqlite3.Error, OSError)
# Galat baca kartu data cek (DB belajar): kartu menampilkan "tidak terbaca", halaman tetap utuh. ValueError/LookupError
# mencakup ringkasan tersimpan yang rusak dan id yang tak sah; hanya NAMA tipe yang dicatat di log.
_GALAT_CEK = (admin_store.StoreBelumSiap, pesanan.PesananError, sqlite3.Error, OSError, ValueError, LookupError)
_log = logging.getLogger(__name__)


def _admin(penangan):
    return h._principal_admin(penangan)


def _runtime_periksa(penangan):
    """Runtime pembayaran hanya bila ketiga syarat gerbang terpenuhi; selain itu None."""
    return pesanan_http._runtime_bila_terbuka(penangan)


# --- GET -------------------------------------------------------------------

def _saring_kotak(query) -> tuple:
    """(halaman, hasil, status, jenis) dari query Kotak masuk; nilai di luar allow-list = ValueError.

    `status` bawaan = "menunggu" (Menunggu verifikasi); kunci lama (`menunggu`, `belum_bayar`, `dibayar`, `ditolak`)
    sengaja dipertahankan supaya tautan lama tetap menunjuk filter yang sama. `?halaman=` lama tetap dibaca.
    """
    halaman = h._angka(query.get("hal", query.get("halaman")), 1)
    hasil, jenis = query.get("hasil"), query.get("jenis")
    saring = query.get("status", bayar_semua.STATUS_BAWAAN)
    if halaman > MAKS_HALAMAN or (hasil is not None and hasil not in masuk_ui.KODE_HASIL):
        raise ValueError("query tidak sah")
    if saring not in bayar_semua.KODE_STATUS:
        raise ValueError("query tidak sah")
    if jenis is not None and jenis not in bayar_semua.KODE_JENIS:
        raise ValueError("query tidak sah")
    return halaman, hasil, saring, jenis


def _halaman_query(penangan):
    """(halaman, hasil, status, jenis) dari query GET Kotak masuk. `?q=` diterima lalu diabaikan."""
    return _saring_kotak(h._query(penangan, diizinkan=KUNCI_QUERY_KOTAK))


def _kata_cari(query) -> str:
    """Kata kunci pencarian dari POST, dipotong ke panjang isian."""
    return (query.get("q") or "").strip()[:PANJANG_CARI]


def _saring_cari(baris, q: str):
    """Saring daftar yang sudah dibaca dengan `q` (nama anak atau kode tagihan); tanpa kueri baru.

    Nama anak diisi dulu untuk baris yang sudah dibaca (satu bacaan siswa), lalu dicocokkan tanpa peduli
    besar-kecil huruf. Kode tagihan dicocokkan utuh atau sebagai potongan.
    """
    if not q:
        return baris
    kunci = q.lower()
    kaya = bayar_semua.lengkapi_anak_akun(baris, auth.BERKAS_SANDI)
    return tuple(b for b in kaya
                 if kunci in (b.nama_anak or "").lower() or kunci in (b.order_id or "").lower())


def _query_tagihan(penangan) -> dict:
    """Query Detail tagihan: `kode` (bentuk tak dikenal = 404 lewat `periksa_kode`), `tab` (nilai asing = Ringkasan), `hasil`."""
    return h._query(penangan, diizinkan={"kode", "tab", "hasil"})


def _detail_query(penangan):
    """(order_id, hasil) dari query Detail order; id harus persis `ord_` + 32 hex, hasil dari allowlist detail."""
    query = h._query(penangan, diizinkan={"id", "hasil"})
    hasil = query.get("hasil")
    if hasil is not None and hasil not in ui.KODE_HASIL_DETAIL:
        raise ValueError("query tidak sah")
    return periksa_order(query.get("id")), hasil


def _token_detail(penangan, principal, detail, gerbang_terbuka):
    """{aksi: (csrf, tinjauan)} hanya untuk aksi yang tampil di Detail order; kosong bila bukan sesi berkuki."""
    if principal.metode != "cookie":
        return {}
    tersedia = ui.aksi_tersedia(detail, gerbang_terbuka)
    if not tersedia:
        return {}
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    csrf = h._csrf(akun, sesi)
    return {
        nama: (csrf, admin_security.buat_tinjauan(akun, sesi, _AKSI_UI[nama], {"target_id": detail["order_id"]}))
        for nama in tersedia}


def _kirim(penangan, principal, isi, kode=200, *, judul=ui.JUDUL, subjudul=ui.SUBJUDUL, skrip=True,
           skrip_tambahan="", jejak=""):
    if _admin(penangan) != principal:
        return h._tidak_ada(penangan)
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "pesanan", isi, penangan=penangan, skrip=skrip, judul=judul, subjudul=subjudul,
        skrip_tambahan=skrip_tambahan, jejak=jejak,
    ), kode, skrip=skrip, skrip_tambahan=skrip_tambahan)


def _peta_username(kon, order_ids) -> dict:
    """{order_id: pengguna} baca-saja untuk tampilan privat admin; fail-safe kosong bila akun/DB tidak terbaca."""
    if not order_ids:
        return {}
    try:
        baris = kon.execute(
            "SELECT order_id, akun_id FROM pesanan_order WHERE order_id IN (%s)" % ",".join("?" * len(order_ids)),
            tuple(order_ids),
        ).fetchall()
    except (sqlite3.Error, OSError, ValueError):
        return {}
    akun = nama_akun_mod.peta()  # akun dihapus (tombstone) tidak ikut, jadi tidak tampil sebagai nama tombstone
    return {b["order_id"]: akun[b["akun_id"]] for b in baris if b["akun_id"] in akun}


def _baca_kotak_masuk(jenis, saring):
    """(semua baris, jenis gagal, baris terpilih terurut, jumlah per jenis, jumlah per status).

    Batas baca per jenis = `BATAS_BARIS` (jauh di atas 25 baris satu halaman) supaya angka chip dan paginasi masuk akal;
    tiap jenis tetap dibaca terpisah sehingga satu ledger rusak tidak mengosongkan yang lain (dilaporkan di `gagal`).
    """
    baris, gagal = bayar_semua.baca(h._path_admin(), alur.waktu_sekarang(), batas=bayar_semua.BATAS_BARIS)
    terpilih = bayar_semua.saring_status(bayar_semua.saring_jenis(baris, jenis), saring)
    return (baris, gagal, bayar_semua.urutkan(terpilih),
            bayar_semua.hitung_jenis(baris), bayar_semua.hitung_status(baris, jenis))


def _sekarang_epoch() -> float:
    return L.waktu(alur.waktu_sekarang() + "Z").timestamp()


def _rekening_terisi() -> bool:
    """True bila rekening transfer terisi; pembaca fail-closed (galat baca = False), tidak pernah memuat nomornya."""
    return pesanan_rekening.baca(h._path_admin()) is not None


def _baca_detail(order_id):
    with pesanan.buka(h._path_admin()) as kon:
        detail = pesanan.detail_order(kon, order_id, alur._sekarang())
        if detail is None:
            return None
        bukti = pesanan_admin_transfer.detail(kon, order_id, alur._sekarang())
        baris = kon.execute("SELECT siswa_id FROM pesanan_order WHERE order_id=?", (order_id,)).fetchone()
        nama = _peta_username(kon, (order_id,)).get(order_id)
    hasil = {**detail, "akun_nama": nama} if nama else detail
    return {**hasil, "siswa_id": baris["siswa_id"] if baris else None,
            "bukti": (bukti or {}).get("bukti") or ()}


def _baca_cek(order_id):
    """Ringkasan data cek untuk order lunas, atau None bila tidak terbaca (galat, atau tiga kunci tidak cocok).

    Tiga kunci (siswa, cek, akun) dibaca dari ledger admin di server, lalu dipakai membaca DB belajar lewat koneksi
    yang dibuka `database.buka()` (pola admin lain) dan dikunci `query_only`: tidak ada tulis ke DB belajar.
    """
    try:
        with pesanan.buka(h._path_admin()) as kon:
            kunci = pesanan_admin_order.kunci_cek(kon, order_id)
        if kunci is None:
            return None
        with database.buka() as kon:
            kon.execute("PRAGMA query_only = ON")
            return cek_ringkasan_admin.ringkasan_untuk_order(kon, *kunci, alur._sekarang())
    except _GALAT_CEK as galat:
        _log.warning("kartu data cek gagal dibaca: %s", type(galat).__name__)
        return None


def _dengan_cek(detail: dict) -> dict:
    """Detail + kunci `cek` bila order lunas (dict baru); selain itu detail apa adanya, tanpa membaca DB belajar."""
    if not pesanan_admin_order.kartu_cek_berlaku(detail["status"]):
        return detail
    return {**detail, "cek": _baca_cek(detail["order_id"])}


def _get_detail(penangan, principal) -> None:
    try:
        order_id, hasil = _detail_query(penangan)
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        detail = _baca_detail(order_id)
        detail = None if detail is None else _dengan_nominal_refund(detail)
        gerbang = _runtime_periksa(penangan) is not None
        forms = {} if detail is None else _token_detail(penangan, principal, detail, gerbang)
    except PermissionError:
        return h._galat(penangan, 403, ui.COPY_GALAT_FORM)
    except pesanan.PesananTidakDitemukan:
        return h._tidak_ada(penangan)
    except _GALAT_BACA:
        return _kirim(penangan, principal, ui.halaman_tidak_siap(), 503, judul=dui.JUDUL, subjudul=dui.SUBJUDUL)
    if detail is None:
        return h._tidak_ada(penangan)
    detail = _dengan_cek(detail)
    siswa_id = detail.get("siswa_id")
    nama = bayar_semua.nama_anak(frozenset([siswa_id]) if siswa_id is not None else ()).get(siswa_id)
    _kirim(penangan, principal, dui.halaman(
        detail, gerbang_terbuka=gerbang, forms=forms, hasil=hasil, baca_saja=principal.metode != "cookie",
        nama_anak=nama, siswa_id=siswa_id),
        judul=dui.JUDUL, subjudul=dui.SUBJUDUL)


def _token_refund(penangan, principal, detail):
    """Token refund untuk Detail tagihan (hanya sesi berkuki & aksi yang memang tampil di halaman itu)."""
    if principal.metode != "cookie" or not detail.get("bisa_refund"):
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return (h._csrf(akun, sesi),
            admin_security.buat_tinjauan(akun, sesi, AKSI_REFUND, {"target_id": detail["order_id"]}))


def _dengan_nominal_refund(detail: dict) -> dict:
    """Detail + data zona refund Peta; dict baru, hanya baca.

    `rupiah` (tagihan `pesanan_order`, batas nominal refund), `refund_nominal` dari ledger, dan `deposit_dipotongkan`
    (deposit order ini sedang dipotongkan di tagihan kelas terbuka: peringatan saja).
    """
    order_id = detail["order_id"]
    with pesanan.buka(h._path_admin()) as kon:
        return {**detail, "rupiah": refund_nominal.rupiah_order(kon, order_id),
                "refund_nominal": refund_nominal.baca(kon, order_id),
                "deposit_dipotongkan": kelas_rincian.deposit_dipotongkan_terbuka(kon, order_id, alur._sekarang())}


def _akun_tagihan(detail: dict) -> str:
    """Nama login pemesan bila terbaca (`akun_nama`); tanpa itu awalan id akun (Peta) atau "—" (Harian dan Kelas)."""
    if detail.get("akun_nama"):
        return _e(detail["akun_nama"])
    if detail.get("akun"):
        return '<code class="admin-id">%s</code>' % _e(detail["akun"])
    return "—"


def _dengan_akun_nama(detail: dict) -> dict:
    """Detail tagihan + `akun_nama` Peta lewat pemesan, Harian dan Kelas lewat login murid; dict baru, hanya baca."""
    if not detail.get("akun"):
        return _dengan_login_murid(detail)
    with pesanan.buka(h._path_admin()) as kon:
        nama = _peta_username(kon, (detail["order_id"],)).get(detail["order_id"])
    return {**detail, "akun_nama": nama} if nama else detail


def _dengan_login_murid(detail: dict):
    """Login murid anak untuk Harian dan Kelas lewat pembaca akun bersama (baca-saja); tanpa login = detail apa adanya."""
    baris = bayar_semua.BarisBayar(
        jenis=detail["jenis"], order_id=detail["order_id"], nominal=detail.get("nominal"),
        status=detail["status"], dibuat=str(detail.get("dibuat") or ""), siswa_id=detail.get("siswa_id"))
    nama = bayar_semua.lengkapi_anak_akun((baris,), auth.BERKAS_SANDI)[0].akun
    return {**detail, "akun_nama": nama} if nama else detail


def _anak_tagihan(detail: dict, nama) -> str:
    """Anak sebagai tombol ke detail anak admin bila id-nya ada; tanpa id = teks biasa (tanpa tautan palsu)."""
    siswa_id = detail.get("siswa_id")
    label = tagihan_ui.label_anak(nama, siswa_id)
    if isinstance(siswa_id, int) and not isinstance(siswa_id, bool):
        return admin_pola.tombol_baris(label, "%s&id=%d" % (RUTE_ANAK, siswa_id))
    return _e(label)


def _pasangan_tagihan(detail, nama) -> tuple:
    """Ringkasan Detail tagihan untuk semua jenis: anak, produk, nominal persis, status, waktu, kode."""
    label = masuk_ui.COPY_STATUS.get(detail["status"], detail["status"])
    produk = detail["produk"] + (" · " + detail["paket"] if detail.get("paket") else "")
    pasangan = [
        ("Anak", _anak_tagihan(detail, nama)),
        ("Produk", _e(produk)),
    ]
    pasangan.append(("Akun", _akun_tagihan(detail)))
    pasangan.extend((
        ("Nominal persis", tagihan_ui.nominal_persis(detail.get("nominal"))),
        ("Status", admin_pola.chip(label, tagihan_ui.NADA_STATUS.get(detail["status"], "netral"))),
        ("Dibuat", _e(tagihan_ui.tanggal(detail.get("dibuat")))),
        ("Batas bayar", _e(tagihan_ui.tanggal(detail.get("kedaluwarsa")))),
        ("Kode tagihan", tagihan_ui.kode_salin(detail["order_id"])),
    ))
    return tuple(pasangan) + dui.baris_uang_kembali(detail.get("status_mentah"), detail.get("refund_nominal"))


def _umpan_tagihan(hasil) -> str:
    return ui.umpan_balik(hasil if hasil in ui.KODE_HASIL_DETAIL else None)


def _zona_harian(detail, token) -> str:
    """Zona "Pengembalian dana" Latihan Harian: form yang sama dengan Peta; konfirmasi menyebut akses berhenti."""
    if not detail.get("bisa_refund"):
        return ""
    form = (dui.form_refund(token, detail["rupiah"], detail.get("nominal"),
                            konfirmasi=dui.COPY_KONFIRMASI_REFUND_HARIAN) if token else "")
    return dui.zona_refund(form, kebijakan=dui.COPY_KEBIJAKAN_REFUND_HARIAN)


def _zona_kelas(detail, token) -> str:
    """Zona "Pengembalian dana" Paket Belajar: form sama dengan Latihan Harian; konfirmasi menyebut paket dihentikan."""
    if not detail.get("bisa_refund"):
        return ""
    form = (dui.form_refund(token, detail["rupiah"], detail.get("nominal"), konfirmasi=dui.COPY_KONFIRMASI_REFUND_KELAS)
            if token else "")
    return dui.zona_refund(form, kebijakan=dui.COPY_KEBIJAKAN_REFUND_KELAS)


def _zona_lomba(detail, token) -> str:
    """Zona "Pengembalian dana" Paket Lomba: konfirmasi menyebut Mode Lomba berhenti."""
    if not detail.get("bisa_refund"):
        return ""
    form = (dui.form_refund(token, detail["rupiah"], detail.get("nominal"), konfirmasi=dui.COPY_KONFIRMASI_REFUND_LOMBA)
            if token else "")
    return dui.zona_refund(form, kebijakan=dui.COPY_KEBIJAKAN_REFUND_LOMBA)


def _zona_tagihan(detail, gerbang, token) -> str:
    """Zona bahaya pengembalian dana: form Latihan Harian dan Paket Belajar; Peta lewat aturan aksi yang ada."""
    if detail["jenis"] == bayar_semua.JENIS_HARIAN:
        return _zona_harian(detail, token)
    if detail["jenis"] == bayar_semua.JENIS_KELAS:
        return _zona_kelas(detail, token)
    if detail["jenis"] == bayar_semua.JENIS_LOMBA:
        return _zona_lomba(detail, token)
    if detail["jenis"] == bayar_semua.JENIS_PETA:
        aksi = ui.aksi_tersedia({"status": detail.get("status_mentah"), "purna": detail.get("purna") or {}},
                                gerbang)
        if ui.AKSI_REFUND in aksi:
            form = dui.form_refund(token, detail["rupiah"], detail.get("nominal")) if token else ""
            return dui.zona_refund(form, catatan=dui.peringatan_deposit(detail))
        return ""
    return ""


def _get_tagihan(penangan, principal) -> None:
    try:
        query = _query_tagihan(penangan)
        kode = tagihan_baca.periksa_kode(query.get("kode"))
    except (ValueError, pesanan.PesananDataTidakSah):
        return h._tidak_ada(penangan)
    tab = tagihan_ui.tab_dari(query.get("tab"))
    try:
        detail = tagihan_baca.baca(h._path_admin(), kode, alur.waktu_sekarang())
        if detail is None:
            return h._tidak_ada(penangan)
        if detail["jenis"] == bayar_semua.JENIS_PETA:
            detail = _dengan_nominal_refund(detail)
        detail = _dengan_akun_nama(detail)
        siswa_id = detail.get("siswa_id")
        nama = bayar_semua.nama_anak(frozenset([siswa_id]) if siswa_id is not None else ()).get(siswa_id)
        gerbang = _runtime_periksa(penangan) is not None
        ringkasan = tab == tagihan_ui.TAB_RINGKASAN
        token = _token_refund(penangan, principal, detail) if ringkasan else None
    except PermissionError:
        return h._galat(penangan, 403, ui.COPY_GALAT_FORM)
    except pesanan.PesananTidakDitemukan:
        return h._tidak_ada(penangan)
    except _GALAT_BACA:
        return _kirim(penangan, principal, masuk_ui.halaman_tidak_siap(), 503,
                      judul=masuk_ui.JUDUL, subjudul=masuk_ui.SUBJUDUL, skrip=False)
    label = masuk_ui.COPY_STATUS.get(detail["status"], detail["status"])
    aksi = ("" if detail["status"] != bayar_semua.S_MENUNGGU else
            '<a class="admin-tombol" href="%s">%s</a>' % (
                _e(bayar_semua.jalur_verifikasi(detail["jenis"], detail["order_id"])), _e(masuk_ui.COPY_PERIKSA)))
    bahaya_html = _zona_tagihan(detail, gerbang, token) if ringkasan else ""
    _kirim(penangan, principal,
           tagihan_ui.halaman(kode=detail["order_id"], status=detail["status"], label_status=label,
                              pasangan_ringkasan=_pasangan_tagihan(detail, nama),
                              daftar_bukti=detail["bukti"], langkah=detail["langkah"],
                              tab=tab, aksi_html=aksi, bahaya_html=bahaya_html, umpan_html=_umpan_tagihan(query.get("hasil")),
                              jam_bayar=detail["jam_bayar"]),
           judul=tagihan_ui.judul_halaman(nama, siswa_id),
           subjudul=tagihan_ui.subjudul(detail["produk"], detail.get("paket") or "", detail.get("nominal")),
           jejak=tagihan_ui.jejak(detail["order_id"]),
           skrip="data-konfirmasi" in bahaya_html, skrip_tambahan=tagihan_browser.SKRIP_SALIN_KODE)


def tangani_get(penangan, jalur) -> bool:
    if admin_verifikasi_http.tangani_get(penangan, jalur) or admin_rekening_http.tangani_get(penangan, jalur):
        return True
    if jalur not in (RUTE, RUTE_ORDER, RUTE_TAGIHAN):
        return False
    principal = _admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    if jalur == RUTE_ORDER:
        _get_detail(penangan, principal)
        return True
    if jalur == RUTE_TAGIHAN:
        _get_tagihan(penangan, principal)
        return True
    try:
        halaman, hasil, saring, jenis = _halaman_query(penangan)
    except ValueError:
        h._tidak_ada(penangan)
        return True
    _kirim_kotak(penangan, principal, halaman, hasil, saring, jenis, csrf=_csrf_kotak(penangan, principal))
    return True


def _kirim_kotak(penangan, principal, halaman: int, hasil, saring: str, jenis, *, q: str = "", csrf: str = "") -> None:
    """Baca dan render Kotak masuk. `q` dan `csrf` hanya dari POST pencarian."""
    try:
        baris, gagal, terpilih, hitung_jenis, hitung_status = _baca_kotak_masuk(jenis, saring)
        # Ketiga ledger tak terbaca: jangan tampilkan halaman kosong yang menyesatkan.
        if set(gagal) == bayar_semua.KODE_JENIS:
            _kirim(penangan, principal, masuk_ui.halaman_tidak_siap(), 503,
                   judul=masuk_ui.JUDUL, subjudul=masuk_ui.SUBJUDUL, skrip=False)
            return
        if q:
            # Sudah diisi nama oleh _saring_cari; jangan baca ulang.
            terpilih = _saring_cari(tuple(terpilih), q)
            tampil = bayar_semua.halaman_baris(terpilih, halaman, masuk_ui.PER_HALAMAN)
        else:
            tampil = bayar_semua.lengkapi_anak_akun(
                bayar_semua.halaman_baris(terpilih, halaman, masuk_ui.PER_HALAMAN), auth.BERKAS_SANDI)
        gerbang = _runtime_periksa(penangan) is not None
        rekening = _rekening_terisi()
        sekarang = _sekarang_epoch()
    except _GALAT_BACA:
        _kirim(penangan, principal, masuk_ui.halaman_tidak_siap(), 503,
               judul=masuk_ui.JUDUL, subjudul=masuk_ui.SUBJUDUL, skrip=False)
        return
    _kirim(penangan, principal, masuk_ui.halaman(
        tampil, jenis=jenis, status=saring, halaman=halaman, total=len(terpilih),
        hitungan_jenis=hitung_jenis, hitungan_status=hitung_status, sekarang=sekarang, gagal=gagal, hasil=hasil,
        gerbang_terbuka=gerbang, rekening_terisi=rekening, q=q, csrf=csrf),
        judul=masuk_ui.JUDUL, subjudul=masuk_ui.SUBJUDUL, skrip=False)


def _csrf_kotak(penangan, principal) -> str:
    """Token pencarian Kotak masuk (pola Anak & orang tua); tanpa sesi berkuki = kosong, sehingga tanpa form."""
    token_sesi = h._token_sesi(penangan, principal)
    return h._csrf(h._akun_principal(principal), token_sesi) if token_sesi else ""


def _post_cari_kotak(penangan, principal, data) -> None:
    """Pencarian POST: token CSRF dicek dulu (salah = PermissionError/403), lalu hasil dirender tanpa redirect."""
    token_sesi = h._wajib_cookie(penangan, principal)
    h._cek_csrf(h._akun_principal(principal), token_sesi, data.get("csrf"))
    query = {nama: nilai for nama, nilai in data.items() if nama != "csrf"}
    if set(query) - KUNCI_POST_KOTAK:
        raise ValueError("field pencarian tidak dikenal")
    halaman, _hasil, saring, jenis = _saring_kotak(query)
    _kirim_kotak(penangan, principal, halaman, None, saring, jenis, q=_kata_cari(query),
                 csrf=_csrf_kotak(penangan, principal))


def _tangani_cari_kotak(penangan) -> None:
    principal = _admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return
    try:
        data = admin_security.baca_form(penangan, maksimum_field=8)
        _post_cari_kotak(penangan, principal, data)
    except PermissionError:
        h._galat(penangan, 403, ui.COPY_GALAT_FORM)
    except ValueError:
        h._galat(penangan, 400, ui.COPY_GALAT_ISIAN)


# --- POST ------------------------------------------------------------------

def operasi_refund(order_id: str) -> str:
    """Id operasi deterministik per order: replay identik idempoten, isi beda = konflik."""
    return "rfd_" + hashlib.sha256(order_id.encode("utf-8")).hexdigest()[:_PANJANG_OPERASI]


def operasi_voucher(order_id: str) -> str:
    """Id operasi pemakaian voucher, deterministik per order (satu catatan per order; replay idempoten)."""
    return "vch_" + hashlib.sha256(order_id.encode("utf-8")).hexdigest()[:_PANJANG_OPERASI]


def _order_dari_tinjauan(tinjauan, pola=_POLA_ORDER) -> str:
    order_id = tinjauan["data"].get("target_id")
    if type(order_id) is not str or pola.fullmatch(order_id) is None:
        raise ValueError("order tidak sah")
    return order_id


def _akun_ledger(order_id: str) -> str:
    """Pemilik order menurut ledger server; bukan dari form."""
    with pesanan.buka(h._path_admin()) as kon:
        baris = st.baris_order(kon, order_id)
    if baris is None:
        raise pesanan.PesananTidakDitemukan()
    return baris["akun_id"]


def _periksa(penangan, principal, order_id: str, data: dict) -> str:
    if data:
        raise ValueError("isian asing")
    runtime = _runtime_periksa(penangan)
    if runtime is None:
        return "gerbang_tertutup"
    akun_id = _akun_ledger(order_id)
    hasil = alur.periksa_status(h._path_admin(), order_id, akun_id, pesanan_midtrans.dari_runtime(runtime))
    if _admin(penangan) != principal:
        raise LookupError("sesi berubah")
    if not hasil.dicoba:
        return "periksa_dilewati"
    return "periksa_ok" if hasil.ok else "periksa_gagal"


# Field form refund (K1b): `nominal` terkirim selalu (kosong = penuh); `transfer_balik` hanya bila dicentang.
_FIELD_REFUND = frozenset({"catatan_kode", "keterangan", "nominal", "transfer_balik"})
TANDA_CENTANG = "1"


def _keterangan_refund(catatan: str, data: dict):
    """Alasan tulis sendiri: teks ternormalisasi untuk `lainnya`, None untuk kode lain (isian kosong diabaikan).

    Textarea selalu terkirim tanpa JS, jadi `keterangan=""` bersama kode lain sah; berisi + kode lain ditolak.
    """
    teks = data.get("keterangan")
    if catatan != refund_alasan.KODE_TEKS:
        if teks is not None and teks.strip():
            raise refund_alasan.AlasanTidakSah("alasan tulis sendiri hanya untuk Lainnya")
        return None
    return refund_alasan.normalisasi(teks)


class _TransferBalikBelumDicentang(ValueError):
    """Centang "uang sudah saya transfer balik" tidak ada: tidak ada tulisan."""


class _NominalTidakSah(ValueError):
    """Nominal bukan angka bulat 1..tagihan: tidak ada tulisan."""


class _NominalBelumAktif(Exception):
    """Refund sebagian sebelum tabel nominal dimigrasikan: fail-closed, tidak ada tulisan."""


def _periksa_field_refund(data: dict) -> None:
    if "catatan_kode" not in data or not set(data) <= _FIELD_REFUND:
        raise ValueError("isian tidak sah")


def _pastikan_transfer_balik(data: dict) -> None:
    """Centang transfer balik wajib di server; tanpa centang tidak ada tulisan."""
    if data.get("transfer_balik") != TANDA_CENTANG:
        raise _TransferBalikBelumDicentang()


def _angka_nominal(teks) -> Optional[int]:
    """Angka nominal dari form: kosong = None (penuh); selain digit ASCII = _NominalTidakSah tanpa tulisan."""
    bersih = (teks or "").strip()
    if not bersih:
        return None
    if not (bersih.isascii() and bersih.isdigit()):
        raise _NominalTidakSah()
    return int(bersih)


def _nominal_refund(kon, order_id: str, teks):
    """Nominal Peta: kosong atau sama tagihan = penuh (None); 1..tagihan-1 = sebagian (tabel nominal wajib)."""
    nominal = _angka_nominal(teks)
    if nominal is None:
        return None
    tagihan = refund_nominal.rupiah_order(kon, order_id)
    if not 0 < nominal <= tagihan:
        raise _NominalTidakSah()
    if nominal == tagihan:
        return None
    if not schema_refund_nominal.terpasang(kon):
        raise _NominalBelumAktif()
    return nominal


def _nominal_harian(kon, order_id: str, teks) -> Optional[int]:
    """Nominal Latihan Harian: 1..tagihan (sama tagihan dinormalkan domain menjadi penuh)."""
    nominal = _angka_nominal(teks)
    if nominal is not None and not 0 < nominal <= harian_refund.rupiah_order(kon, order_id):
        raise _NominalTidakSah()
    return nominal


def _nominal_kelas(kon, order_id: str, teks):
    """Nominal Paket Belajar: kosong atau sama tagihan = penuh (None); 1..tagihan-1 = sebagian. Tanpa tagihan = 404."""
    tagihan = pengembalian_kelas.tagihan_refund_kelas(kon, order_id)
    if tagihan is None:
        raise pesanan.PesananTidakDitemukan()
    nominal = _angka_nominal(teks)
    if nominal is None or nominal == tagihan["tagihan"]:
        return None
    if not 0 < nominal < tagihan["tagihan"]:
        raise _NominalTidakSah()
    return nominal


def _kode_refund(hasil: dict) -> str:
    return "refund_dicatat" if hasil["baru"] else "refund_sudah_ada"


def _refund_peta(principal, order_id: str, catatan: str, keterangan, teks_nominal) -> str:
    with pesanan.buka(h._path_admin(), tulis_data=True) as kon:
        nominal = _nominal_refund(kon, order_id, teks_nominal)
        hasil = pesanan.catat_refund(
            kon, order_id, operasi_refund(order_id), principal.id_akun, catatan, alur._sekarang(),
            keterangan=keterangan, nominal=nominal)
    return _kode_refund(hasil)


def _refund_harian(principal, order_id: str, catatan: str, keterangan, teks_nominal) -> str:
    """Latihan Harian: ledger `harian_refund` di DB belajar; akses order berhenti saat ini juga (lihat domain)."""
    with database.buka() as kon:
        nominal = _nominal_harian(kon, order_id, teks_nominal)
        hasil = harian_refund.catat_refund_harian(
            kon, order_id, operasi_refund(order_id), principal.id_akun, catatan, alur._sekarang(),
            keterangan=keterangan, nominal=nominal)
    return _kode_refund(hasil)


def _refund_kelas(principal, order_id: str, catatan: str, keterangan, teks_nominal) -> str:
    """Paket Belajar: ledger `pengembalian_kelas` di admin-control.db; hanya catatan uang, paket tidak diubah."""
    with kelas_store.buka(h._path_admin(), tulis_data=True) as kon:
        nominal = _nominal_kelas(kon, order_id, teks_nominal)
        hasil = pengembalian_kelas.catat_refund_kelas(
            kon, order_id, operasi_refund(order_id), principal.id_akun, catatan, alur._sekarang(),
            keterangan=keterangan, nominal=nominal)
    return "refund_dicatat" if hasil["status"] == "dicatat" else "refund_sudah_ada"


def _refund_lomba(principal, order_id: str, catatan: str, keterangan, teks_nominal) -> str:
    """Paket Lomba: ledger `lombapaket_refund` di DB belajar; Mode Lomba berhenti di transaksi yang sama."""
    with database.buka() as kon:
        nominal = _angka_nominal(teks_nominal)
        if nominal is not None and not 0 < nominal <= lomba_paket_putusan.rupiah_order(kon, order_id):
            raise _NominalTidakSah()
        hasil = lomba_paket_putusan.catat_refund(
            kon, order_id, operasi_refund(order_id), principal.id_akun, catatan, alur._sekarang(),
            keterangan=keterangan, nominal=nominal)
    return _kode_refund(hasil)


def _penulis_refund(order_id: str):
    """Penulis catatan refund per jenis order (Peta, Latihan Harian, Paket Belajar, Paket Lomba)."""
    if order_id.startswith(pd.PREFIX_ORDER):
        return _refund_peta
    if order_id.startswith(hd.PREFIX_ORDER):
        return _refund_harian
    if order_id.startswith(kd.PREFIX_ORDER):
        return _refund_kelas
    if order_id.startswith(ld.PREFIX_ORDER):
        return _refund_lomba
    raise LookupError("jenis refund belum didukung")


def _refund(principal, order_id: str, data: dict) -> str:
    _periksa_field_refund(data)
    catatan = data["catatan_kode"]
    if catatan not in CATATAN_REFUND:
        raise ValueError("catatan_kode tidak sah")
    keterangan = _keterangan_refund(catatan, data)
    _pastikan_transfer_balik(data)
    return _penulis_refund(order_id)(principal, order_id, catatan, keterangan, data.get("nominal"))


def _voucher(principal, order_id: str, data: dict) -> str:
    """Catat voucher dipakai: hanya field `catatan_kode` (enum `schema_purna.CATATAN_PAKAI`); order dari tinjauan."""
    if set(data) != {"catatan_kode"}:
        raise ValueError("isian voucher tidak sah")
    catatan = data["catatan_kode"]
    if catatan not in CATATAN_PAKAI:
        raise ValueError("catatan_kode voucher tidak sah")
    with pesanan.buka(h._path_admin(), tulis_data=True) as kon:
        hasil = purna.catat_pakai(
            kon, order_id, operasi_voucher(order_id), principal.id_akun, catatan, alur._sekarang())
    return "voucher_dicatat" if hasil["baru"] else "voucher_sudah_ada"


def _kode_hasil(penangan, principal, jalur: str, order_id: str, data: dict) -> str:
    """Jalankan aksi sesuai rute; tiap rute punya penangan sendiri (tidak ada jalur bawaan)."""
    if jalur == RUTE_PERIKSA:
        return _periksa(penangan, principal, order_id, data)
    if jalur == RUTE_REFUND:
        return _refund(principal, order_id, data)
    if jalur == RUTE_VOUCHER:
        return _voucher(principal, order_id, data)
    raise LookupError("rute tidak dikenal")


def _tujuan_hasil(order_id: str, kode: str) -> str:
    """Pengalihan PRG: Latihan Harian, Paket Belajar, dan Paket Lomba kembali ke Detail tagihan (Detail order hanya untuk Peta)."""
    if order_id.startswith((hd.PREFIX_ORDER, kd.PREFIX_ORDER, ld.PREFIX_ORDER)):
        return "%s?kode=%s&hasil=%s" % (RUTE_TAGIHAN, order_id, kode)
    return "%s?id=%s&hasil=%s" % (RUTE_ORDER, order_id, kode)


def _jalankan(penangan, principal, jalur: str, data: dict) -> None:
    aksi = AKSI_RUTE[jalur]
    _akun, tinjauan, _token = h._token_final(penangan, principal, data, aksi)
    pola = _POLA_REFUND if jalur == RUTE_REFUND else _POLA_ORDER
    order_id = _order_dari_tinjauan(tinjauan, pola)
    kode = _kode_hasil(penangan, principal, jalur, order_id, data)
    h._redirect(penangan, _tujuan_hasil(order_id, kode))


def tangani_post(penangan, jalur) -> bool:
    if admin_verifikasi_http.tangani_post(penangan, jalur) or admin_rekening_http.tangani_post(penangan, jalur):
        return True
    if jalur == RUTE:
        _tangani_cari_kotak(penangan)
        return True
    if jalur not in AKSI_RUTE:
        return False
    principal = _admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        data = admin_security.baca_form(penangan, maksimum_field=8)
        _jalankan(penangan, principal, jalur, data)
    except PermissionError:
        h._galat(penangan, 403, ui.COPY_GALAT_FORM)
    except refund_alasan.AlasanTidakSah:
        h._galat(penangan, 400, dui.COPY_GALAT_ALASAN_REFUND)
    except _TransferBalikBelumDicentang:
        h._galat(penangan, 400, dui.COPY_GALAT_TRANSFER_BALIK)
    except _NominalTidakSah:
        h._galat(penangan, 400, dui.COPY_GALAT_NOMINAL)
    except _NominalBelumAktif:
        h._galat(penangan, 503, dui.COPY_NOMINAL_BELUM_AKTIF)
    except (LookupError, pesanan.PesananTidakDitemukan):
        h._tidak_ada(penangan)
    except pesanan.PesananKonflik:
        h._galat(penangan, 409, ui.COPY_GALAT_KONFLIK)
    except (pesanan.PesananError, admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        h._galat(penangan, 503, ui.COPY_GALAT_LAYANAN)
    except (ValueError, KeyError, TypeError):
        h._galat(penangan, 400, ui.COPY_GALAT_ISIAN)
    return True
