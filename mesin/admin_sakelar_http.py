"""Rute admin Pengaturan layanan: GET/POST `/admin/sakelar` (sakelar fitur + sakelar Pengaturan les satu form).

GET menampilkan halaman Sakelar fitur lengkap (kesiapan layanan, satu form berisi semua sakelar per area, tahap
pembayaran, rekening, pendaftaran mandiri, dukungan, Meta Pixel); bagian sakelar dirender di sini, bagian lain oleh pemiliknya.
POST menyimpan SEMUA perubahan dari satu kiriman dengan satu sandi. Aksi POST di rute `/admin/kelas/pengaturan-les`
tetap hanya untuk angka dan teks Aturan les.

Dijawab `admin_http` sebelum palang guru: anonim/murid/guru = 404 identik rute admin tak dikenal sebelum DB
sakelar dibaca. Aturan:

- Aksi = pola uang admin (`h._token_final`: CSRF + tinjauan terikat aksi dan sesi + sandi ulang), same-origin.
- Tinjauan bertanda tangan memuat daftar (nama, revisi, keadaan saat dirender) untuk setiap centang yang dirender,
  dan revisi Pengaturan les. Kiriman hanya boleh memilih nilai di dalam daftar itu; field lain = 400 tanpa efek.
  Revisi atau keadaan yang berubah sejak halaman dibuka = 409 tanpa efek.
- Mematikan selalu boleh. Menyalakan PESANAN_TRANSFER_AKTIF ditolak bila funnel efektif mati atau rekening belum
  terisi/tak terbaca; diperiksa ulang di server saat POST, bukan hanya saat render.
- Urutan tulis: semua sakelar fitur satu per satu (kompensasi bila gagal), lalu Pengaturan les dalam satu transaksi
  yang di-commit paling akhir. Kegagalan di mana pun mengembalikan sakelar fitur yang sudah ditulis.
- DB sakelar rusak = halaman/aksi 503 jujur tanpa path dan tanpa efek.
"""
from __future__ import annotations

import sqlite3
import threading
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

import admin_http as h
import admin_launch_http as launch
import admin_pages
import admin_security
import admin_pesanan_aksi as aksi
import admin_pixel_http
import admin_registration
import admin_rekening_http
import admin_sakelar_pages as ui
import admin_store
import database
import feature_switch
import funnel_flag
import pengaturan_les as pl
import pesanan_alur as alur
import pesanan_rekening
import sakelar_registry

TRANSFER = ui.TRANSFER
HASIL_TERSIMPAN = "tersimpan"
HASIL_TETAP = "tetap"
BATAS_ACTOR = 100
REVISI_SEED = 1  # baris yang belum ada di DB dibuat feature_switch.ubah dengan revisi 1
# Kunci proses: periksa revisi + tulis semua sakelar tidak disela simpan lain di proses ini.
_KUNCI_AREA = threading.Lock()
SEMUA_NAMA = tuple(ui.URUTAN)  # sakelar fitur + sakelar Pengaturan les, satu centang per baris
FITUR = frozenset(feature_switch.NAMA_SAKELAR)
MAKS_FIELD = 3 + len(SEMUA_NAMA)  # csrf, tinjauan, reauth, dan satu centang per sakelar
COPY_BELUM_FUNNEL = ui.COPY_BELUM_FUNNEL
COPY_BELUM_REKENING = ui.COPY_BELUM_REKENING
_GALAT_REKENING = (admin_store.StoreBelumSiap, sqlite3.Error, OSError, ValueError)
_GALAT_BACA = (feature_switch.GalatSakelar, OSError)

Item = Tuple[str, int, bool]  # (nama, revisi saat dirender, hidup saat dirender)


class _PrasyaratBelumTerpenuhi(Exception):
    """Menyalakan sakelar ditolak karena prasyarat; daftar teks aman ditampilkan ke admin."""

    def __init__(self, belum: Tuple[str, ...]):
        super().__init__("prasyarat belum terpenuhi")
        self.belum = belum


def _rekening_terisi() -> bool:
    try:
        return pesanan_rekening.baca(h._path_admin()) is not None
    except _GALAT_REKENING:
        return False


def _prasyarat_belum(nama: str) -> Tuple[str, ...]:
    """Teks prasyarat menyalakan `nama` yang belum terpenuhi (kosong = boleh); dibaca segar tiap panggilan."""
    if nama != TRANSFER:
        return ()
    feature_switch.bersihkan_cache()  # status funnel segar, bukan hasil cache proses lain
    belum = []
    if not funnel_flag.funnel_aktif():
        belum.append(COPY_BELUM_FUNNEL)
    if not _rekening_terisi():
        belum.append(COPY_BELUM_REKENING)
    return tuple(belum)


def _revisi_harapan(sakelar: feature_switch.Sakelar) -> int:
    return sakelar.revisi if sakelar.sumber == "db" else REVISI_SEED


def _les_terbaca() -> Optional[Tuple[int, Dict[str, object]]]:
    """(revisi, nilai) Pengaturan les, atau None bila tak terbaca. Revisi dibaca lebih dulu (lihat `pl.revisi`)."""
    try:
        revisi = pl.revisi()
        nilai = pl.semua()
    except (RuntimeError, sqlite3.Error, OSError):
        return None
    return revisi, nilai


def _item_fitur(daftar: Sequence[feature_switch.Sakelar]) -> Tuple[Item, ...]:
    """Semua sakelar fitur ikut tinjauan; yang prasyaratnya belum terpenuhi tidak dicentang tetapi tetap ditolak
    server (409) bila dikirim untuk dinyalakan."""
    return tuple((s.nama, _revisi_harapan(s), s.aktif) for s in daftar)


def _boleh_dicentang(daftar: Sequence[feature_switch.Sakelar], prasyarat: Mapping[str, Sequence[str]],
                     les_ada: bool) -> frozenset:
    """Nama yang dirender sebagai centang: hidup, atau mati tanpa prasyarat yang belum terpenuhi; les bila terbaca."""
    fitur = {s.nama for s in daftar if s.aktif or not prasyarat.get(s.nama)}
    return frozenset(fitur | (set(ui.KUNCI_LES) if les_ada else set()))


def _item_les(revisi: int, nilai: Mapping[str, object]) -> Tuple[Item, ...]:
    return tuple((kunci, revisi, bool(nilai[kunci])) for kunci in ui.KUNCI_LES)


def _kodekan(item: Sequence[Item]) -> str:
    return ",".join("%s:%d:%d" % (nama, revisi, int(aktif)) for nama, revisi, aktif in item)


def _formulir(penangan, principal, item: Sequence[Item]):
    """(csrf, tinjauan) untuk form tunggal, atau None bila baca-saja (tanpa kuki). Tinjauan mengikat seluruh daftar."""
    if principal.metode != "cookie" or not item:
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    tinjauan = admin_security.buat_tinjauan(akun, sesi, ui.AKSI_SIMPAN, {
        "section": ui.AKSI_SIMPAN, "item_ids": _kodekan(item)})
    return h._csrf(akun, sesi), tinjauan


def bagian_sakelar(penangan, principal, hasil: Optional[str]) -> Tuple[Union[ui.BagianSakelar, str], int]:
    """(bagian sakelar, kode HTTP). DB sakelar tak terbaca = HTML kartu galat + 503, tanpa membuang bagian
    halaman lain; PermissionError (sesi berkuki tak sah) diteruskan ke pemanggil. Pengaturan les yang tak terbaca
    hanya menggugurkan barisnya sendiri, bukan seluruh halaman."""
    try:
        daftar = feature_switch.daftar(seed=sakelar_registry.seed_env())
        prasyarat = {s.nama: _prasyarat_belum(s.nama) for s in daftar if not s.aktif}
    except _GALAT_BACA:
        return ui.halaman_galat(), 503
    les_baca = _les_terbaca()
    item = _item_fitur(daftar) + (_item_les(*les_baca) if les_baca else ())
    token = _formulir(penangan, principal, item)
    boleh = _boleh_dicentang(daftar, prasyarat, les_baca is not None)
    return ui.bagian(daftar, boleh=boleh, token=token, prasyarat=prasyarat, hasil=hasil,
                     les=les_baca[1] if les_baca else None), 200


def status_pendaftaran():
    """Status pendaftaran mandiri, atau None bila store admin belum siap (tanpa membuat store)."""
    try:
        return admin_registration.status(h._path_admin())
    except _GALAT_REKENING:
        return None


def bagian_pendaftaran(penangan, principal, status) -> str:
    """Bagian "Pendaftaran mandiri" (sakelar ke-6): form yang sama dengan kontrak lama, POST tetap ke /admin/pendaftaran.
    `status` None (store admin belum siap) = kartu galat tanpa form; sesi non-cookie = hanya status baca-saja."""
    if status is None:
        return ui.halaman_pendaftaran_galat()
    if principal.metode != "cookie":
        return ui.halaman_pendaftaran_baca(status.dibuka)
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    token = admin_security.buat_tinjauan(
        akun, sesi, "registration_config_update", {"revisi": status.revisi, "section": "pendaftaran"})
    return admin_pages.render_bagian_pendaftaran(status, csrf=h._csrf(akun, sesi), token=token)


def _get(penangan, principal) -> None:
    try:
        hasil, dukungan = _query_halaman(penangan)
        sakelar, kode = bagian_sakelar(penangan, principal, hasil)
        status_daftar = status_pendaftaran()
        isi = launch.halaman_pengaturan(
            penangan, principal, kode_dukungan=dukungan, sakelar=sakelar,
            pendaftaran=bagian_pendaftaran(penangan, principal, status_daftar),
            status_rekening=admin_rekening_http.status_keadaan(),
            kesiapan_rekening=admin_rekening_http.kesiapan_rekening(),
            pixel=admin_pixel_http.kartu(penangan, principal),
            pendaftaran_dibuka=None if status_daftar is None else bool(status_daftar.dibuka))
    except PermissionError:
        return h._galat(penangan, 403, ui.COPY_TANPA_SESI)
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        return h._galat(penangan, 503, "Layanan admin belum siap.")
    except (ValueError, LookupError):
        return h._tidak_ada(penangan)
    launch._kirim(penangan, principal, "operasional", isi, kode, skrip_tambahan=ui.SKRIP_KONFIRMASI_SAKELAR)


KUNCI_QUERY = frozenset({"hasil", "dukungan"})
KODE_DUKUNGAN = frozenset(launch.FEEDBACK_DUKUNGAN)


def _query_halaman(penangan) -> Tuple[Optional[str], str]:
    """(kode hasil sakelar, kode hasil dukungan) dari query; kunci/nilai di luar daftar = ValueError (404)."""
    query = h._query(penangan, diizinkan=KUNCI_QUERY)
    hasil, dukungan = query.get("hasil"), query.get("dukungan")
    if "hasil" in query and hasil not in ui.KODE_HASIL:
        raise ValueError("hasil tidak sah")
    if "dukungan" in query and dukungan not in KODE_DUKUNGAN:
        raise ValueError("dukungan tidak sah")
    return hasil, dukungan or ""


def tangani_get(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def _urai_item(teks) -> Tuple[Item, ...]:
    """Daftar (nama, revisi, hidup) dari tinjauan; nama asing, duplikat, atau bentuk tak sah = ValueError."""
    if type(teks) is not str or not teks:
        raise ValueError("daftar sakelar tidak sah")
    item: List[Item] = []
    for potongan in teks.split(","):
        bagian = potongan.split(":")
        if len(bagian) != 3:
            raise ValueError("daftar sakelar tidak sah")
        nama, revisi_teks, aktif_teks = bagian
        if nama not in SEMUA_NAMA or not revisi_teks.isdigit() or len(revisi_teks) > 9 or aktif_teks not in ("0", "1"):
            raise ValueError("daftar sakelar tidak sah")
        item.append((nama, int(revisi_teks), aktif_teks == "1"))
    if len({nama for nama, _revisi, _aktif in item}) != len(item):
        raise ValueError("daftar sakelar tidak sah")
    return tuple(item)


def _perintah(tinjauan) -> Tuple[Item, ...]:
    """Daftar item dari tinjauan bertanda tangan; bentuk/bagian asing = ValueError."""
    meta = tinjauan["data"]
    if meta.get("section") != ui.AKSI_SIMPAN:
        raise ValueError("perintah sakelar tidak sah")
    return _urai_item(meta.get("item_ids"))


def _perubahan(data: Mapping[str, str], item: Sequence[Item]) -> Tuple[Tuple[str, bool], ...]:
    """Pasangan (nama, hidup yang diminta) yang berbeda dari keadaan yang dirender.

    Centang = hidup; tidak dicentang = mati. Field di luar daftar atau nilai selain "1" = ValueError (tanpa tulis).
    """
    daftar = {nama for nama, _revisi, _aktif in item}
    if set(data) - daftar:
        raise ValueError("field di luar daftar sakelar")
    if any(nilai != "1" for nilai in data.values()):
        raise ValueError("nilai sakelar tidak sah")
    return tuple((nama, nama in data) for nama, _revisi, aktif in item if (nama in data) != aktif)


def _pastikan_prasyarat(perubahan: Sequence[Tuple[str, bool]]) -> None:
    """Menyalakan sakelar yang prasyaratnya belum terpenuhi = ditolak seluruhnya (tanpa tulis)."""
    for nama, nyala in perubahan:
        belum = _prasyarat_belum(nama) if nyala else ()
        if belum:
            raise _PrasyaratBelumTerpenuhi(belum)


def _pastikan_fitur(item: Sequence[Item], daftar: Sequence[feature_switch.Sakelar]) -> None:
    """Revisi dan keadaan tiap sakelar fitur harus sama dengan yang dirender; beda satu = KonflikOperasi (tanpa tulis)."""
    peta = {s.nama: s for s in daftar}
    for nama, revisi, aktif in item:
        if nama not in FITUR:
            continue
        sakelar = peta[nama]
        if _revisi_harapan(sakelar) != revisi or sakelar.aktif != aktif:
            raise admin_store.KonflikOperasi("revisi sakelar berubah")


def _pastikan_les(kon, item: Sequence[Item]) -> None:
    """Revisi Pengaturan les harus sama dengan yang dirender (dicek di dalam transaksi tulis)."""
    kini = pl.revisi(kon)
    for nama, revisi, _aktif in item:
        if nama not in FITUR and revisi != kini:
            raise admin_store.KonflikOperasi("pengaturan les berubah sejak halaman dibuka")


def _actor(principal) -> str:
    actor = principal.id_akun
    if type(actor) is not str or not actor.strip() or len(actor) > BATAS_ACTOR:
        raise ValueError("identitas pelaku tidak sah")
    return actor


def _kembalikan(tertulis: Sequence[Tuple[str, bool, int]], principal) -> None:
    """Batalkan sakelar fitur yang sudah ditulis bila kiriman gagal di tengah (kompensasi, bukan transaksi lintas DB).

    Kegagalan kompensasi = layanan belum siap (503), bukan perubahan separuh diam.
    """
    try:
        for nama, lama, revisi_baru in reversed(tertulis):
            feature_switch.ubah(nama, lama, actor_id=_actor(principal), revisi_diharapkan=revisi_baru,
                                seed=sakelar_registry.seed_env())
    except (feature_switch.KonflikRevisi, feature_switch.GalatSakelar, OSError):
        raise admin_store.StoreBelumSiap("kompensasi sakelar gagal") from None


def _tulis_dalam_kunci(principal, item: Sequence[Item], perubahan: Sequence[Tuple[str, bool]],
                       tertulis: List[Tuple[str, bool, int]]) -> None:
    """Tulis sakelar fitur satu per satu, lalu Pengaturan les dalam satu transaksi yang di-commit terakhir."""
    fitur = [(nama, nyala) for nama, nyala in perubahan if nama in FITUR]
    les = {nama: pl.ke_teks(nyala) for nama, nyala in perubahan if nama not in FITUR}
    revisi = {nama: revisi_item for nama, revisi_item, _aktif in item}
    _pastikan_fitur(item, feature_switch.daftar(seed=sakelar_registry.seed_env()))
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        if any(nama not in FITUR for nama, _revisi, _aktif in item):
            _pastikan_les(kon, item)
        for nama, nyala in fitur:
            hasil = feature_switch.ubah(nama, nyala, actor_id=_actor(principal),
                                        revisi_diharapkan=revisi[nama], seed=sakelar_registry.seed_env())
            tertulis.append((nama, not nyala, hasil.revisi))
        if les:
            pl.simpan(kon, les, _actor(principal), alur.waktu_sekarang())


def _tulis_semua(principal, item: Sequence[Item], perubahan: Sequence[Tuple[str, bool]]) -> None:
    """Tulis semua perubahan; galat di tengah membatalkan sakelar fitur yang sudah ditulis."""
    tertulis: List[Tuple[str, bool, int]] = []
    with _KUNCI_AREA:
        try:
            _tulis_dalam_kunci(principal, item, perubahan, tertulis)
        except (admin_store.KonflikOperasi, feature_switch.KonflikRevisi):
            _kembalikan(tertulis, principal)
            raise admin_store.KonflikOperasi("revisi sakelar berubah") from None
        except (feature_switch.GalatSakelar, OSError, sqlite3.Error):
            _kembalikan(tertulis, principal)
            raise admin_store.StoreBelumSiap("db sakelar tidak siap") from None


def _simpan(penangan, principal, data) -> None:
    _akun, tinjauan, _token = h._token_final(penangan, principal, data, ui.AKSI_SIMPAN)
    item = _perintah(tinjauan)
    perubahan = _perubahan(data, item)
    if not perubahan:
        return h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, HASIL_TETAP))
    _pastikan_prasyarat(perubahan)
    _tulis_semua(principal, item, perubahan)
    h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, HASIL_TERSIMPAN))


def _post(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    try:
        _simpan(penangan, principal, data)
    except _PrasyaratBelumTerpenuhi as galat:
        h._galat(penangan, 409, " ".join((ui.COPY_PRASYARAT,) + galat.belum))


def tangani_post(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _post(penangan, principal), copy_konflik=ui.COPY_GALAT_KONFLIK,
                       copy_isian=ui.COPY_GALAT_ISIAN, copy_layanan=ui.COPY_TIDAK_SIAP)
    return True
