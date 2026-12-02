"""Rute admin Pengaturan layanan: GET/POST `/admin/sakelar` (sakelar fitur + sakelar Pengaturan les satu tabel).

GET menampilkan halaman Sakelar fitur lengkap (kesiapan layanan, satu tabel semua sakelar per area, tahap
pembayaran, rekening, pendaftaran mandiri, dukungan); bagian sakelar dirender di sini, bagian lain oleh
pemiliknya masing-masing. POST di rute ini tetap hanya mengubah sakelar fitur dan tidak berubah; sakelar
Pengaturan les tetap POST ke rutenya sendiri (`/admin/kelas/pengaturan-les`) dengan form yang sama.

Dijawab `admin_http` sebelum palang guru: anonim/murid/guru = 404 identik rute admin tak dikenal sebelum DB
sakelar dibaca. Aturan:

- Aksi = pola uang admin (`h._token_final`: CSRF + tinjauan terikat aksi dan sesi + sandi ulang, sesi berkuki),
  same-origin, tanpa field isian selain itu. Nama sakelar, target, dan revisi HANYA dari tinjauan bertanda
  tangan; `feature_switch.ubah` menegakkan optimistic concurrency (konflik = 409 ramah, bukan menimpa), sehingga
  kirim ulang form yang sama setelah sukses berakhir konflik, bukan ubah ulang.
- Mematikan selalu boleh. Menyalakan PESANAN_TRANSFER_AKTIF ditolak bila funnel efektif mati atau rekening belum
  terisi/tak terbaca; diperiksa ulang di server saat POST, bukan hanya saat render.
- DB sakelar rusak = halaman/aksi 503 jujur tanpa path dan tanpa efek.
"""
from __future__ import annotations

import sqlite3
import threading
from typing import Dict, Optional, Tuple, Union

import admin_http as h
import admin_launch_http as launch
import admin_pages
import admin_pesanan_aksi as aksi
import admin_sakelar_pages as ui
import admin_registration
import admin_rekening_http
import admin_security
import admin_store
import feature_switch
import funnel_flag
import pengaturan_les as pl
import pengaturan_les_admin_http as les_http
import pesanan_rekening
import sakelar_registry

TRANSFER = "PESANAN_TRANSFER_AKTIF"
HASIL_TERSIMPAN = "tersimpan"
HASIL_TETAP = "tetap"
BATAS_ACTOR = 100
REVISI_SEED = 1  # baris yang belum ada di DB dibuat feature_switch.ubah dengan revisi 1
# Kunci proses untuk simpan area: periksa revisi + tulis berurutan tidak disela simpan area lain di proses ini.
_KUNCI_AREA = threading.Lock()
AREA_NAMA = {id_area: tuple(anggota) for id_area, _judul, anggota in ui.AREA}
COPY_BELUM_FUNNEL = ui.COPY_BELUM_FUNNEL
COPY_BELUM_REKENING = ui.COPY_BELUM_REKENING
_GALAT_REKENING = (admin_store.StoreBelumSiap, sqlite3.Error, OSError, ValueError)
_GALAT_BACA = (feature_switch.GalatSakelar, OSError)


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


def _tinjauan(akun, sesi, sakelar: feature_switch.Sakelar) -> str:
    return admin_security.buat_tinjauan(akun, sesi, ui.AKSI_UBAH, {
        "target_id": sakelar.nama, "aktif": int(not sakelar.aktif), "target_revisi": _revisi_harapan(sakelar)})


def _tokens(penangan, principal, daftar, prasyarat) -> Dict[str, Tuple[str, str]]:
    """{nama: (csrf, tinjauan)} untuk baris yang boleh diubah (mematikan, atau menyalakan tanpa prasyarat belum)."""
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    csrf = h._csrf(akun, sesi)
    return {s.nama: (csrf, _tinjauan(akun, sesi, s)) for s in daftar if s.aktif or not prasyarat.get(s.nama)}


def _token_area(akun, sesi, daftar, prasyarat) -> Dict[str, Tuple[str, str]]:
    """{id area: (csrf, tinjauan)} untuk form simpan area; hanya area yang punya sakelar mati & boleh dinyalakan.

    Tinjauan mengikat area (`section`) dan daftar (nama, revisi saat dirender) di `item_ids`, sehingga kiriman
    dari halaman lain atau setelah revisi berubah ditolak seluruhnya.
    """
    peta = {s.nama: s for s in daftar}
    csrf = h._csrf(akun, sesi)
    hasil = {}
    for id_area, _judul, anggota in ui.AREA:
        item = []
        for nama in anggota:
            sakelar = peta.get(nama)
            if sakelar is None or sakelar.aktif or prasyarat.get(nama):
                continue
            item.append((nama, _revisi_harapan(sakelar)))
        if not item:
            continue
        hasil[id_area] = (csrf, admin_security.buat_tinjauan(akun, sesi, ui.AKSI_AREA, {
            "section": id_area,
            "item_ids": ",".join("%s:%d" % (nama, revisi) for nama, revisi in item),
        }))
    return hasil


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


def _pengaturan_les(penangan, principal):
    """(nilai semua kunci Pengaturan les, (csrf, tinjauan) atau None) — nilai None = tak terbaca.

    `pl.revisi()` dibaca lebih dulu: revisi yang tak terbaca berarti nilai bawaan tidak boleh ditampilkan
    seolah-olah berlaku. Sesi tanpa kuki tetap mendapat nilai (baca-saja, tanpa form)."""
    try:
        revisi = pl.revisi()
        nilai = pl.semua()
    except (RuntimeError, sqlite3.Error, OSError):
        return None, None
    if principal.metode != "cookie":
        return nilai, None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return nilai, (h._csrf(akun, sesi), admin_security.buat_tinjauan(
        akun, sesi, les_http.AKSI_SIMPAN, {"target_id": "pengaturan", "target_revisi": revisi}))


def bagian_sakelar(penangan, principal, hasil: Optional[str]) -> Tuple[Union[ui.BagianSakelar, str], int]:
    """(bagian sakelar, kode HTTP). DB sakelar tak terbaca = HTML kartu galat + 503, tanpa membuang bagian
    halaman lain; PermissionError (sesi berkuki tak sah) diteruskan ke pemanggil. Nilai Pengaturan les yang
    tak terbaca hanya menggugurkan barisnya sendiri, bukan seluruh halaman."""
    try:
        daftar = feature_switch.daftar(seed=sakelar_registry.seed_env())
        prasyarat = {s.nama: _prasyarat_belum(s.nama) for s in daftar if not s.aktif}
        tokens = _tokens(penangan, principal, daftar, prasyarat) if principal.metode == "cookie" else None
        token_area = None
        if tokens is not None:
            akun = h._akun_principal(principal)
            sesi = h._wajib_cookie(penangan, principal)
            token_area = _token_area(akun, sesi, daftar, prasyarat)
    except _GALAT_BACA:
        return ui.halaman_galat(), 503
    les, token_les = _pengaturan_les(penangan, principal)
    return ui.bagian(daftar, tokens, prasyarat=prasyarat, hasil=hasil, les=les, token_les=token_les,
                     token_area=token_area), 200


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
            rekening=admin_rekening_http.bagian_pengaturan(),
            pendaftaran=bagian_pendaftaran(penangan, principal, status_daftar),
            status_rekening=admin_rekening_http.status_keadaan(),
            pendaftaran_dibuka=None if status_daftar is None else bool(status_daftar.dibuka))
    except PermissionError:
        return h._galat(penangan, 403, ui.COPY_TANPA_SESI)
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        return h._galat(penangan, 503, "Layanan admin belum siap.")
    except (ValueError, LookupError):
        return h._tidak_ada(penangan)
    launch._kirim(penangan, principal, "operasional", isi, kode)


def tangani_get(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def _perintah(tinjauan) -> Tuple[str, bool, int]:
    """(nama, target, revisi) dari tinjauan bertanda tangan; bentuk tak sah = ValueError."""
    meta = tinjauan["data"]
    nama, nilai, revisi = meta.get("target_id"), meta.get("aktif"), meta.get("target_revisi")
    if nama not in feature_switch.NAMA_SAKELAR or type(nilai) is not int or nilai not in (0, 1):
        raise ValueError("perintah sakelar tidak sah")
    if type(revisi) is not int or revisi < 0:
        raise ValueError("revisi sakelar tidak sah")
    return nama, bool(nilai), revisi


def _actor(principal) -> str:
    actor = principal.id_akun
    if type(actor) is not str or not actor.strip() or len(actor) > BATAS_ACTOR:
        raise ValueError("identitas pelaku tidak sah")
    return actor


def _ubah(principal, nama: str, nyala: bool, revisi: int) -> None:
    """Terapkan perubahan; galat feature_switch dipetakan ke galat umum jalankan_aman (tanpa isi galat)."""
    if nyala:
        belum = _prasyarat_belum(nama)
        if belum:
            raise _PrasyaratBelumTerpenuhi(belum)
    try:
        feature_switch.ubah(nama, nyala, actor_id=_actor(principal), revisi_diharapkan=revisi,
                            seed=sakelar_registry.seed_env())
    except feature_switch.KonflikRevisi:
        raise admin_store.KonflikOperasi("revisi sakelar berubah") from None
    except feature_switch.GalatSakelar:
        raise admin_store.StoreBelumSiap("db sakelar tidak siap") from None


def _terima(penangan, principal, data, aksi_nama):
    """(tinjauan, data) setelah CSRF + tinjauan bertanda tangan + sandi ulang diperiksa `h._token_final`."""
    _akun, tinjauan, _token = h._token_final(penangan, principal, data, aksi_nama)
    return tinjauan, data


def _simpan(penangan, principal, data) -> None:
    tinjauan, data = _terima(penangan, principal, data, ui.AKSI_UBAH)
    aksi.wajib_field(data, frozenset())
    nama, nyala, revisi = _perintah(tinjauan)
    try:
        _ubah(principal, nama, nyala, revisi)
    except _PrasyaratBelumTerpenuhi as galat:
        return h._galat(penangan, 409, " ".join((ui.COPY_PRASYARAT,) + galat.belum))
    h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, HASIL_TERSIMPAN))


def _perintah_area(tinjauan) -> Tuple[str, Tuple[Tuple[str, int], ...]]:
    """(id area, ((nama, revisi), ...)) dari tinjauan bertanda tangan; bentuk/area asing = ValueError."""
    meta = tinjauan["data"]
    id_area = meta.get("section")
    daftar_teks = meta.get("item_ids")
    if id_area not in AREA_NAMA or type(daftar_teks) is not str:
        raise ValueError("perintah area tidak sah")
    anggota = AREA_NAMA[id_area]
    item = []
    for potongan in daftar_teks.split(","):
        nama, _pemisah, revisi_teks = potongan.rpartition(":")
        if not nama or nama not in anggota or nama not in feature_switch.NAMA_SAKELAR:
            raise ValueError("nama sakelar di luar area")
        if not revisi_teks.isdigit() or len(revisi_teks) > 9:
            raise ValueError("revisi sakelar tidak sah")
        item.append((nama, int(revisi_teks)))
    if not item or len({nama for nama, _r in item}) != len(item):
        raise ValueError("daftar sakelar area tidak sah")
    return id_area, tuple(item)


def _perubahan_area(data, item) -> Tuple[Tuple[str, bool], ...]:
    """Pasangan (nama, nyala) yang diminta form area; field asing/nilai selain "1" = ValueError.

    `item` hanya berisi sakelar yang sedang mati (dibangun `_token_area`), jadi centang berarti menyalakan.
    """
    harap = {nama for nama, _revisi in item}
    if set(data) - harap:
        raise ValueError("field di luar area")
    if any(nilai != "1" for nilai in data.values()):
        raise ValueError("nilai sakelar tidak sah")
    return tuple((nama, True) for nama, _revisi in item if nama in data)


def _pastikan_revisi(item, daftar) -> None:
    """Semua revisi harus sama dengan yang dirender; satu saja berubah = KonflikOperasi (tanpa tulis)."""
    peta = {s.nama: s for s in daftar}
    for nama, revisi in item:
        sakelar = peta.get(nama)
        if sakelar is None or _revisi_harapan(sakelar) != revisi or sakelar.aktif:
            raise admin_store.KonflikOperasi("revisi sakelar berubah")


def _kembalikan(tertulis, principal) -> None:
    """Batalkan tulisan yang sudah terjadi bila kiriman gagal di tengah (kompensasi, bukan transaksi lintas DB).

    Dibutuhkan karena `feature_switch.ubah` satu sakelar = satu transaksi; kegagalan di sakelar ke-N tidak bisa
    digulung oleh satu transaksi. Kegagalan kompensasi = layanan belum siap (503), bukan perubahan separuh diam.
    """
    try:
        for nama, lama, revisi_baru in reversed(tertulis):
            feature_switch.ubah(nama, lama, actor_id=_actor(principal), revisi_diharapkan=revisi_baru,
                                seed=sakelar_registry.seed_env())
    except (feature_switch.KonflikRevisi, feature_switch.GalatSakelar, OSError):
        raise admin_store.StoreBelumSiap("kompensasi sakelar gagal") from None


def _simpan_area(penangan, principal, data) -> None:
    """Simpan beberapa sakelar fitur satu area: semua revisi diperiksa dulu, hanya yang berubah ditulis."""
    tinjauan, data = _terima(penangan, principal, data, ui.AKSI_AREA)
    _id_area, item = _perintah_area(tinjauan)
    perubahan = _perubahan_area(data, item)
    if not perubahan:
        return h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, HASIL_TETAP))
    for nama, _nyala in perubahan:
        belum = _prasyarat_belum(nama)
        if belum:
            raise _PrasyaratBelumTerpenuhi(belum)
    with _KUNCI_AREA:
        try:
            daftar = feature_switch.daftar(seed=sakelar_registry.seed_env())
            _pastikan_revisi(item, daftar)
        except feature_switch.GalatSakelar:
            raise admin_store.StoreBelumSiap("db sakelar tidak siap") from None
        except OSError:
            raise admin_store.StoreBelumSiap("db sakelar tidak siap") from None
        tertulis = []
        try:
            for nama, nyala in perubahan:
                revisi = dict(item)[nama]
                hasil = feature_switch.ubah(nama, nyala, actor_id=_actor(principal),
                                            revisi_diharapkan=revisi, seed=sakelar_registry.seed_env())
                tertulis.append((nama, not nyala, hasil.revisi))
        except feature_switch.KonflikRevisi:
            _kembalikan(tertulis, principal)
            raise admin_store.KonflikOperasi("revisi sakelar berubah") from None
        except (feature_switch.GalatSakelar, OSError):
            _kembalikan(tertulis, principal)
            raise admin_store.StoreBelumSiap("db sakelar tidak siap") from None
    h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, HASIL_TERSIMPAN))


# csrf + tinjauan + reauth + aksi (jalur area) + semua centang area terbesar.
MAKS_FIELD = 4 + max(len(anggota) for anggota in AREA_NAMA.values())


def _post(penangan, principal) -> None:
    """Baca form sekali, lalu pilih jalur dari field `aksi` (bawaan = jalur lama satu sakelar).

    Semua field dibaca dengan batas yang sama, jadi handler lama tetap menerima form lama (csurf/tinjauan/reauth)
    dan handler area menerima satu field tambahan `aksi`.
    """
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    jalur = data.pop("aksi", "")
    try:
        if jalur == ui.AKSI_AREA:
            _simpan_area(penangan, principal, data)
            return
        if jalur != "":
            raise ValueError("aksi tidak dikenal")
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
