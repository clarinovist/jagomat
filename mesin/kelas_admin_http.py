"""Rute admin Paket Belajar 1 Bulan: antrean `/admin/kelas`, detail `/verifikasi`, pratinjau `/bukti`, aksi `/setujui`
dan `/tolak`.

Dijawab `admin_http` sebelum palang guru, jadi anonim, murid, dan guru menerima 404 yang sama dengan rute admin tak
dikenal SEBELUM DB atau berkas disentuh. Rute admin TIDAK bergantung pada sakelar `PAKET_BELAJAR`: antrean tetap
terbuka walau sakelar mati supaya bukti transfer yang sudah masuk tetap bisa diputuskan (hanya rute murid yang
404 saat sakelar mati). Data ada di admin-control.db (`kelas_store.buka`), bukan DB belajar. Aturan aksi (pola uang
yang sama dengan verifikasi transfer dan Latihan Harian):

- CSRF + tinjauan bertanda tangan terikat aksi dan sesi + sandi admin ulang (`h._token_final`), wajib sesi berkuki.
  `order_id` dan bukti terakhir yang dilihat admin HANYA dari tinjauan (`target_id`, `target_revisi`); `admin_id`
  dari principal sesi. Field lain (admin_id, order_id, nominal, paket) = 400. Keputusan hanya sah atas bukti terbaru
  yang dilihat admin (bukti baru = 409). Setujui tanpa field; Tolak hanya `alasan_kode` (wajib, empat pilihan tetap)
  dan `catatan` (opsional); teks `alasan` disusun server (`alasan_tolak.susun_alasan`), field `alasan` lama ditolak.
- Setujui menulis verifikasi, akses, dan pemakaian deposit dalam satu transaksi (`kelas_putusan`). Deposit yang tidak
  lagi berlaku = pesan jelas khusus (tolak bukti, hubungi orang tua; tagihan baru sesudah batas bayar lewat); TIDAK
  ada yang disetujui.
- Pratinjau memakai pembaca berkas dan header yang sama dengan bukti Paket Coba (tipe dari ledger dan magic bytes,
  `nosniff`, CSP ketat, nama unduhan generik); berkas dari subfolder `kelas`. Id bukti = bilangan ledger.
- Detail GET menerima `?bukti=<id>` (F3): memilih bukti lama untuk DIBANDINGKAN lewat tautan tab. Hanya render;
  `?bukti=` tidak pernah ikut ke form keputusan (token tinjauan tetap terikat bukti terbaru), dan form keputusan
  disembunyikan saat bukti lama yang dilihat. "Lanjut ke bukti berikutnya" dibaca dari sumber Kotak masuk F2.
- Tidak ada `str(galat)` di respons; PRG 303 dengan kode hasil dari enum tetap.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Optional

import admin_http as h
import admin_pembayaran_semua as bayar_semua
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_security
import admin_store
import admin_kode_anak_http as kode_anak
import admin_verifikasi_browser
import admin_verifikasi_http as bukti_umum
import admin_verifikasi_pages as verifikasi_ui
import alasan_tolak
import bukti_berkas
import guru_jadwal_tetap_peringatan as tetap
import kelas_admin_pages as ui
import kelas_berkas as berkas
import kelas_dasar as dasar
import kelas_putusan as putusan
import kelas_status as ks
import kelas_store as store
import jadwal_admin_http as jadwal_http
import jadwal_admin_pages as jadwal_ui
import jadwal_admin_baca
import jadwal_admin_sibuk as jadwal_sibuk
import jadwal_bentrok_baca as bentrok_baca
import jadwal_mini_aksi
import jadwal_private_admin_pages as jadwal_private_ui
import jadwal_private_dasar as jadwal_dsr
import jadwal_store
import jadwal_tunggu_mini as jadwal_tunggu
import nominal_kembar
import paket_belajar_katalog as katalog
import pembayaran_lanjutan
import pesanan
import admin_antrean_private
import pesanan_alur as alur
from schema_transfer import BATAS_UKURAN_BUKTI, MIME_BUKTI

HASIL_SETUJU = ui.HASIL_SETUJU
HASIL_TOLAK = ui.HASIL_TOLAK
PESAN_HASIL = ui.PESAN_HASIL
COPY_DEPOSIT_TIDAK_AKTIF = (
    "Deposit Peta di tagihan ini sudah direfund, sudah dipakai, atau pembayarannya perlu diperiksa, jadi potongannya "
    "tidak berlaku. Tidak ada yang disetujui. Tolak bukti ini dan hubungi orang tua; tagihan baru bisa dibuat setelah "
    "batas bayar tagihan ini lewat.")
# Halaman daftar kelompok Mini = butir menu "Kelompok Mini"; verifikasi bukti = bagian "Kotak masuk".
SECTION_DAFTAR = "kelompok_mini"
SECTION_VERIFIKASI = "pesanan"
RUTE_GET = frozenset({ui.RUTE, ui.RUTE_VERIFIKASI, ui.RUTE_BUKTI})
_AKSI_POST = {ui.RUTE_SETUJUI: ui.AKSI_SETUJUI, ui.RUTE_TOLAK: ui.AKSI_TOLAK}
_GALAT_BACA = (admin_store.StoreBelumSiap, pesanan.PesananError, sqlite3.Error, OSError)


def _buka(*, tulis: bool = False):
    return store.buka(h._path_admin(), tulis_data=tulis)


def _kirim(penangan, principal, isi: str, kode: int = 200, *, section: str = SECTION_VERIFIKASI,
           judul: Optional[str] = ui.JUDUL, subjudul: Optional[str] = ui.SUBJUDUL,
           aksi_header: str = "", jejak: str = "", skrip_tambahan: str = "") -> None:
    if h._principal_admin(penangan) != principal:
        return h._tidak_ada(penangan)
    h._kirim_privat(penangan, h._halaman_admin(
        principal, section, isi, penangan=penangan, skrip=True, judul=judul, subjudul=subjudul,
        aksi_header=aksi_header, jejak=jejak, skrip_tambahan=skrip_tambahan,
    ), kode, skrip=True, skrip_tambahan=skrip_tambahan)


def _token_form(penangan, principal, kode_aksi: str, isi: dict):
    """(csrf, tinjauan) untuk satu form, hanya untuk sesi berkuki; selain itu None."""
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return h._csrf(akun, sesi), admin_security.buat_tinjauan(akun, sesi, kode_aksi, isi)


# --- antrean dan detail -----------------------------------------------------------------------

def _guru_form() -> dict:
    """Peta akun guru aktif untuk form; galat baca = peta kosong (form tampil tanpa pilihan guru)."""
    try:
        return jadwal_http.guru_map()
    except (OSError, ValueError):
        return {}


def _sibuk_json(guru: dict) -> Optional[str]:
    """Jam sibuk guru untuk pratinjau Buat kelompok (baca saja); galat baca = None, pratinjau bilang belum bisa dicek."""
    try:
        with jadwal_http._buka() as kon:
            peta = jadwal_sibuk.sesi_guru(kon, guru.keys(), dasar.ke_baku(alur.waktu_sekarang()))
    except (sqlite3.Error, ValueError, OSError):
        return None
    return jadwal_sibuk.json_sibuk(peta)


def _get_buat(penangan, principal) -> None:
    """Layar penuh "Buat kelompok Mini" (GET `?buat=1`): form yang sama dengan POST `/admin/kelas/kelompok`."""
    try:
        token_jadwal = jadwal_http.bentuk_token(penangan, principal, jadwal_http.AKSI_BUAT, {"section": ui.SECTION})
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    guru = _guru_form()
    isi = jadwal_ui.halaman_buat(token_jadwal, guru, kini=alur.waktu_sekarang(),
                                 sibuk_json=_sibuk_json(guru), menit=jadwal_sibuk.menit_mini())
    _kirim(penangan, principal, isi, section=SECTION_DAFTAR, judul=jadwal_ui.JUDUL_BUAT,
           subjudul=jadwal_ui.SUBJUDUL_BUAT, skrip_tambahan=jadwal_ui.SKRIP_CEK_JADWAL)


def _pertemuan_berikut(kon) -> dict:
    """Nomor pertemuan berikut per kelompok (baca saja); galat baca = tanpa nomor, tabel kelompok tetap tampil."""
    try:
        return jadwal_admin_baca.pertemuan_berikut(kon, dasar.ke_baku(alur.waktu_sekarang()))
    except (sqlite3.Error, ValueError):
        return {}


def _anggota_kelompok(kon, kelompok) -> dict:
    """{kelompok_id: [siswa_id]} semua anggota (baca saja); galat baca = tanpa anggota, halaman tetap tampil."""
    try:
        return jadwal_admin_baca.siswa_per_kelompok(kon, [k["id"] for k in kelompok])
    except sqlite3.Error as galat:
        logging.getLogger(__name__).warning("anggota kelompok tidak terbaca: %s", type(galat).__name__)
        return {}


def _kelas_kelompok(anggota) -> dict:
    """{kelompok_id: "kelas X"} dari kelas sekolah anggota (baca saja); kelompok tanpa kelas yang diketahui tidak ada."""
    kelas = jadwal_http._kelas_anak_tunggu(s for ids in anggota.values() for s in ids)
    labels = {kid: jadwal_ui.label_kelas(kelas.get(s) for s in ids) for kid, ids in anggota.items()}
    return {kid: label for kid, label in labels.items() if label}


def _get_antrean(penangan, principal) -> None:
    """Halaman daftar kelompok Mini (chip filter GET) dengan tombol buat di kepala halaman.

    Antrean bukti Paket Belajar TIDAK lagi dirender di sini: isinya sudah tampil di Kotak masuk
    (`admin_pembayaran_semua` membaca ledger kelas). Rute ini tetap tujuan PRG Setujui/Tolak paket Mini (Private kembali ke Jadwal Private), jadi banner
    `?hasil=` tetap dirender.
    """
    try:
        kueri = h._query(penangan, diizinkan={"hasil", "mini", "buat"})
        hasil = kueri.get("hasil")
        if hasil is not None and hasil not in PESAN_HASIL:
            raise ValueError("hasil tidak sah")
        mini = kueri.get("mini", "semua")
        if mini not in jadwal_ui.FILTER_MINI_SAH:
            raise ValueError("filter tidak sah")
        buat = kueri.get("buat")
        if buat not in (None, "1"):
            raise ValueError("buat tidak sah")
    except ValueError:
        return h._tidak_ada(penangan)
    if buat == "1":
        return _get_buat(penangan, principal)
    try:
        with _buka() as kon:
            daftar = store.antrean(kon)
            try:
                kelompok = jadwal_mini_aksi.daftar_kelompok(kon, alur.waktu_sekarang())
            except (sqlite3.OperationalError, ValueError):
                kelompok = None
            try:
                tunggu = jadwal_tunggu.hitung_per_kelompok(kon)
            except (sqlite3.Error, OSError, ValueError, jadwal_dsr.GalatJadwalPrivate):
                tunggu = {}       # daftar tunggu tak terbaca: chip menghitung 0, tabel kelompok tetap tampil
            berikut_ke = _pertemuan_berikut(kon)
            anggota = _anggota_kelompok(kon, kelompok or [])
        # Token dibuat di dalam try: bentuk_token bisa melempar PermissionError (sesi cookie tanpa token) -> 403.
        token_jadwal = jadwal_http.bentuk_token(penangan, principal, jadwal_http.AKSI_BUAT, {"section": ui.SECTION})
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503, section=SECTION_DAFTAR,
                      judul=None, subjudul=None)
    kelas_kelompok = _kelas_kelompok(anggota)
    # Satu baris jumlah pengajuan Private menunggu (dengan tautan ke Jadwal Private) tetap ada di sini.
    isi = ui.tautan_private(admin_antrean_private.jumlah(h._path_admin(), alur.waktu_sekarang()))
    aksi_header = ""
    if kelompok is not None and token_jadwal is not None:
        guru = _guru_form()
        aksi_header = jadwal_ui.aksi_kepala(guru)
        isi += jadwal_ui.blok_daftar(kelompok, guru, token_jadwal, filter=mini, tunggu=tunggu,
                                     berikut_ke=berikut_ke, kelas_kelompok=kelas_kelompok)
    _kirim(penangan, principal, jadwal_ui.umpan_hasil(PESAN_HASIL.get(hasil, "")) + isi,
           section=SECTION_DAFTAR, judul=None, subjudul=jadwal_ui.SUBJUDUL_DAFTAR, aksi_header=aksi_header,
           skrip_tambahan=jadwal_ui.SKRIP_CEK_JADWAL)


def _order_query(penangan):
    """(order_id, bukti_id) dari query; `?bukti=` opsional, hanya untuk tab bukti lama (render)."""
    query = h._query(penangan, diizinkan={"order", "bukti"})
    return dasar.periksa_order_id(query.get("order")), bukti_umum._bukti_query(query)


def _forms(penangan, principal, detail):
    """{'setujui': (csrf, tinjauan), 'tolak': ...} hanya untuk order menunggu dan sesi berkuki."""
    if principal.metode != "cookie" or detail["status"] != dasar.STATUS_MENUNGGU:
        return None
    isi = {"target_id": detail["order_id"], "target_revisi": detail["bukti_terakhir_id"]}
    return {nama: _token_form(penangan, principal, kode, isi)
            for nama, kode in (("setujui", ui.AKSI_SETUJUI), ("tolak", ui.AKSI_TOLAK))}


def _tampilan(detail):
    """(ItemAntrean, TagihanKelas, [BuktiView]) dari hasil `putusan.detail` (kamus ledger) untuk renderer murni."""
    bukti = detail["bukti"]
    terakhir = max((b["diunggah"] for b in bukti), default="")
    item = katalog.ItemAntrean(detail["order_id"], detail["siswa_id"], detail["kode_paket"], detail["total"], terakhir)
    tagihan = katalog.TagihanKelas(detail["order_id"], detail["kode_paket"], detail["rincian"], detail["kode_unik"],
                                   detail["total"], detail["status"], None, len(bukti), None)
    return item, tagihan, [ui.BuktiView(str(b["id"]), b["diunggah"], b["ukuran"], b["mime"], b.get("keadaan", ""))
                           for b in bukti]


def _tandai_penempatan(ringkas: Optional[dict]) -> Optional[dict]:
    """Sesi penempatan ditandai luar jam tetap guru pemilik sesinya: guru kelompok Mini, atau guru Private."""
    if ringkas is None:
        return None
    guru = ringkas["kelompok_guru"] if ringkas["kelompok_id"] else ringkas["guru_id"]
    return {**ringkas, "sesi": tetap.tandai(ringkas["sesi"], guru)}


def _get_detail(penangan, principal) -> None:
    try:
        order_id, bukti_id = _order_query(penangan)
    except (ValueError, pesanan.PesananDataTidakSah):
        return h._tidak_ada(penangan)
    kini = alur.waktu_sekarang()
    try:
        with _buka() as kon:
            detail = putusan.detail(kon, order_id, kini)
        forms = None if detail is None else _forms(penangan, principal, detail)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    if detail is None:
        return h._tidak_ada(penangan)
    rusak = bukti_umum._berkas_rusak(detail, bukti_id, _muat_bukti)
    kembar = (detail["status"] == dasar.STATUS_MENUNGGU
              and nominal_kembar.lain("kelas", detail["total"], kini))
    nama_anak = bayar_semua.nama_anak((detail["siswa_id"],))
    isi = ui.halaman_detail(*_tampilan(detail), forms, baca_saja=principal.metode != "cookie",
                            kembar=kembar, nama_anak=nama_anak,
                            sekarang=bukti_umum._sekarang_epoch(kini), bukti_id=bukti_id,
                            bukti_berikut=bukti_umum.bukti_berikutnya(h._path_admin(), kini, order_id),
                            alasan_tolak=verifikasi_ui.tolak_terakhir(detail["keputusan"]),
                            sandi=h._kolom_sandi(penangan, principal, ui.AKSI_SETUJUI),
                            berkas_rusak=rusak, keputusan=detail["keputusan"])
    if principal.metode == "cookie":
        kelompok, ringkas, tersedia = [], None, False
        try:
            with jadwal_http._buka() as kon_jadwal:
                kelompok = jadwal_mini_aksi.daftar_kelompok(kon_jadwal, alur.waktu_sekarang())
                ringkas = jadwal_store.ringkas_order(kon_jadwal, order_id)
                if ringkas is not None:
                    ringkas = {**ringkas, "sesi": bentrok_baca.tandai_sesi(kon_jadwal, ringkas["sesi"])}
                berakhir_order = jadwal_store._batas_akses_order(kon_jadwal, order_id)
                tersedia = True
        except (admin_store.StoreBelumSiap, sqlite3.Error, ValueError):
            pass
        if tersedia:
            try:
                guru = jadwal_http.guru_map()
            except (OSError, ValueError):
                guru = {}
            ringkas = _tandai_penempatan(ringkas)
            isi_lepas = {"order_id": order_id}
            if ringkas is not None:                   # versi = penempatan yang dilihat admin; form lama ditolak
                isi_lepas = {**isi_lepas, "target_revisi": ringkas["dibuat"]}
            tokens = {nama: jadwal_http.bentuk_token(penangan, principal, kode, isi)
                      for nama, kode, isi in (("tempatkan", jadwal_http.AKSI_TEMPATKAN, {"order_id": order_id}),
                                              ("lepas", jadwal_http.AKSI_LEPAS, isi_lepas),
                                              ("sesi_ubah", jadwal_http.AKSI_SESI_UBAH, {"order_id": order_id}),
                                              ("sesi_batal", jadwal_http.AKSI_SESI_BATAL, {"order_id": order_id}))}
            isi += jadwal_ui.blok_penempatan({"paket": detail["kode_paket"], "berakhir": berakhir_order},
                                             ringkas, kelompok, guru,
                                             detail["status"] == dasar.STATUS_AKTIF, tokens,
                                             kini=alur.waktu_sekarang())
    isi += kode_anak.blok_html(penangan, principal, order_id)
    anak = verifikasi_ui.label_anak(nama_anak.get(detail["siswa_id"]), detail["siswa_id"])
    _kirim(penangan, principal, isi, jejak=verifikasi_ui.remah_bukti(anak),
           skrip_tambahan=admin_verifikasi_browser.SKRIP_KUNCI_SETUJU)


# --- pratinjau bukti --------------------------------------------------------------------------

def _muat_bukti(bukti_id: int):
    """(mime, isi) atau None bila bukti tak ada atau berkas hilang; berkas rusak = BuktiBerkasError."""
    with _buka() as kon:
        meta = putusan.bukti_meta(kon, bukti_id)
    if meta is None:
        return None
    try:
        with berkas.buka(meta["berkas"]) as f:
            isi = f.read(BATAS_UKURAN_BUKTI + 1)
    except FileNotFoundError:
        return None
    except OSError:
        raise bukti_berkas.BuktiBerkasError("berkas bukti tidak bisa dibuka") from None
    if (meta["mime"] not in MIME_BUKTI or len(isi) > BATAS_UKURAN_BUKTI
            or bukti_berkas.mime_dari_isi(isi) != meta["mime"]):
        raise bukti_berkas.BuktiBerkasError("berkas bukti tidak cocok dengan catatan")
    return meta["mime"], isi


def _get_bukti(penangan, principal) -> None:
    try:
        bukti_id, unduh = bukti_umum._query_bukti(penangan)
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        muat = _muat_bukti(bukti_id)
    except bukti_berkas.BuktiBerkasError:
        return _kirim(penangan, principal, bukti_umum.ui.halaman_bukti_rusak(), 503)
    except _GALAT_BACA:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    if muat is None:
        return _kirim(penangan, principal, bukti_umum.ui.halaman_bukti_tidak_tersedia(), 404)
    if h._principal_admin(penangan) != principal:
        return h._tidak_ada(penangan)
    bukti_umum._kirim_bukti(penangan, muat[0], muat[1], unduh)


def tangani_get(penangan, jalur) -> bool:
    if jalur not in RUTE_GET:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    {ui.RUTE: _get_antrean, ui.RUTE_VERIFIKASI: _get_detail, ui.RUTE_BUKTI: _get_bukti}[jalur](penangan, principal)
    return True


# --- keputusan --------------------------------------------------------------------------------

def _bukti_dilihat(tinjauan) -> int:
    nilai = tinjauan["data"].get("target_revisi")
    if type(nilai) is not int or nilai < 1:
        raise ValueError("bukti tidak sah")
    return nilai


def _order_dari_tinjauan(tinjauan) -> str:
    """`order_id` hanya dari tinjauan bertanda tangan (`target_id`), tidak pernah dari field form."""
    return dasar.periksa_order_id(tinjauan["data"].get("target_id"))


def _tujuan_hasil(paket: str, hasil: str) -> str:
    """PRG Setujui/Tolak: bukti paket Private kembali ke Jadwal Private, paket lain ke Kelompok Mini."""
    rute = jadwal_private_ui.RUTE if paket == katalog.KODE_PRIVATE else ui.RUTE
    return "%s?hasil=%s" % (rute, hasil)


def _putuskan(penangan, principal, jalur: str) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, _AKSI_POST[jalur])
    setuju = jalur == ui.RUTE_SETUJUI
    wajib, opsional = (frozenset(), frozenset()) if setuju else (alasan_tolak.FIELD_WAJIB, alasan_tolak.FIELD_OPSIONAL)
    aksi.wajib_field(data, wajib, opsional=opsional)
    alasan = None if setuju else alasan_tolak.susun_alasan(data)
    order_id, dilihat = _order_dari_tinjauan(tinjauan), _bukti_dilihat(tinjauan)
    kode = HASIL_SETUJU
    with _buka(tulis=True) as kon:
        if setuju:
            putusan.setujui(kon, order_id, principal.id_akun, alur.waktu_sekarang(), bukti_dilihat=dilihat)
        else:
            kode = pembayaran_lanjutan.kode_tolak(HASIL_TOLAK, putusan.tolak(
                kon, order_id, principal.id_akun, alasan, alur.waktu_sekarang(), bukti_dilihat=dilihat))
        paket = ks.baris_order(kon, order_id)["paket"]
    h._redirect(penangan, _tujuan_hasil(paket, kode))


def _putuskan_dengan_deposit(penangan, principal, jalur: str) -> None:
    """Deposit yang tidak lagi berlaku mendapat pesan jelas (bukan konflik generik); tidak ada yang tertulis."""
    try:
        _putuskan(penangan, principal, jalur)
    except dasar.DepositTidakAktif:
        h._galat(penangan, 409, COPY_DEPOSIT_TIDAK_AKTIF)


def tangani_post(penangan, jalur) -> bool:
    if jalur not in _AKSI_POST:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(
        penangan, lambda: _putuskan_dengan_deposit(penangan, principal, jalur),
        copy_konflik=ui.COPY_GALAT_KONFLIK,
        copy_isian=ui.COPY_GALAT_ALASAN if jalur == ui.RUTE_TOLAK else daftar_ui.COPY_GALAT_ISIAN)
    return True
