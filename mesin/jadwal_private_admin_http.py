"""Rute admin jadwal Private: buat/batalkan slot, setujui/tolak pengajuan orang tua.

Dijawab `admin_http` sebelum palang guru; anonim dan guru menerima 404 yang sama sebelum data dibaca. Tidak bergantung
pada sakelar PAKET_BELAJAR (sama seperti `jadwal_admin_http`). Aksi memakai CSRF + tinjauan bertanda tangan tanpa sandi
ulang: `admin_id` dari principal sesi, id slot/pengajuan dari TINJAUAN (kunci `target_id`), dan field `id` di form harus
sama persis. Sukses = PRG 303 ke /admin/kelas/private. Galat domain dipetakan ke pesan tetap lewat `aksi.jalankan_aman`;
berkas private yang rusak menjadi 503. GET hanya untuk admin (`_principal_admin`); nama anak di halaman ini tampil
sesuai keputusan pemilik 1 Des 2026, tanpa nama atau kontak orang tua.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Optional, Tuple

import admin_http as h
import admin_pembayaran_semua as bayar_semua
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_store
import guru_jadwal_tetap_peringatan as tetap
import jadwal_admin_http as jah
import jadwal_admin_pages as jadwal_ui
import kelas_admin_pages as kap
import jadwal_private as jp
import jadwal_private_admin_pages as ui
import jadwal_private_dasar as dsr
import jadwal_private_pekan as jpk
import jadwal_private_pola as jpp
import jadwal_private_admin_baca as jpb
import jadwal_private_pola_setujui as jpps
import jadwal_private_tawar as jtw
import jadwal_private_tawar_pages as tawar_ui
import jadwal_private_tawaran as jt
import jadwal_private_tawaran_minta as jtm
import jadwal_store as js
import kelas_dasar as kd
import pesanan_alur as alur
import wa_antrean_admin_http as waadm

_log = logging.getLogger(__name__)

SECTION = "kelas_belajar"
SECTION_MENU = "jadwal_private"  # butir sidebar sendiri; token form tetap memakai SECTION (kontrak tes/tinjauan lama)
AKSI_SLOT_BUAT = "jadwal_private_slot_buat"
AKSI_SLOT_BATAL = "jadwal_private_slot_batal"
AKSI_SETUJUI = "jadwal_private_setujui"
AKSI_TOLAK = "jadwal_private_tolak"
AKSI_POLA_SETUJUI = "jadwal_private_pola_setujui"
AKSI_POLA_TOLAK = "jadwal_private_pola_tolak"
AKSI_TAWAR = "jadwal_private_tawar"
AKSI_TAWAR_MINTA = tawar_ui.AKSI_TAWAR_MINTA
KUNCI_TINJAUAN_ID = "target_id"
FIELD_ID = "id"
FORM_BUAT = frozenset({"guru_id", "tanggal", "jam"})
FORM_ID = frozenset({FIELD_ID})
FORM_POLA_SETUJUI = frozenset({FIELD_ID, "guru_id", "tanggal"})
FORM_TAWAR = frozenset({FIELD_ID, "guru_id", "jam"})
FORM_TAWAR_MINTA = frozenset({FIELD_ID, "kode"})
COPY_KONFLIK_BUAT = ("Slot tidak bisa dibuat: guru dan waktu mulai yang sama sudah ada. "
                     "Tidak ada yang diubah.")
COPY_KONFLIK_BATAL = ("Slot tidak bisa dibatalkan: masih ada pengajuan orang tua. Tolak pengajuannya dulu. "
                      "Tidak ada yang diubah.")
COPY_KONFLIK_SETUJUI = ("Pengajuan tidak bisa disetujui: sudah basi (waktu mulai lewat, slot dibatalkan, guru tidak "
                        "aktif, paket sudah berjadwal, atau slot sudah terisi) atau sudah diputuskan. "
                        "Pengajuan sudah basi: gunakan Tolak. Tidak ada yang diubah.")
COPY_KONFLIK_TOLAK = "Pengajuan sudah diputuskan sebelumnya. Muat ulang halaman. Tidak ada yang diubah."
COPY_KONFLIK_POLA_SETUJUI = ("Pola tidak bisa disetujui: sudah diputuskan, paket sudah berjadwal, masa akses tidak "
                             "cukup, atau pertemuan pertama kurang dari 24 jam lagi. Tidak ada yang diubah.")
COPY_KONFLIK_POLA_TOLAK = "Pola sudah diputuskan sebelumnya. Muat ulang halaman. Tidak ada yang diubah."
COPY_ISIAN = ("Isian jadwal private tidak sah: periksa guru, tanggal, dan jam (waktu mulai tidak boleh sudah lewat). "
              "Tidak ada yang diubah.")
COPY_KONFLIK_TAWAR = "Pola sudah diputuskan sebelumnya. Muat ulang halaman. Tidak ada yang diubah."
COPY_ISIAN_TAWAR = ("Isian tawaran tidak sah: pilih guru aktif dan salah satu jam kosong yang ditampilkan. "
                    "Tidak ada yang diubah.")
COPY_KONFLIK_TAWAR_MINTA = ("Tawaran tidak bisa dicatat: permintaan jam penuh sudah ditutup, order sudah berjadwal, "
                             "atau jam itu sudah penuh. Muat ulang halaman. Tidak ada yang diubah.")
COPY_ISIAN_TAWAR_MINTA = ("Isian tawaran tidak sah: pilih salah satu jam kosong yang ditampilkan. "
                          "Tidak ada yang diubah.")
COPY_LAYANAN = "Jadwal private belum siap di server. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (admin_store.StoreBelumSiap, dsr.GalatJadwalPrivate, sqlite3.Error, OSError)


def _buka(*, tulis: bool = False):
    return js.buka(h._path_admin(), tulis_data=tulis)


def _guru_sah() -> frozenset:
    return frozenset(jah.guru_map())


def _target(tinjauan, data) -> int:
    """Id target dari tinjauan bertanda tangan; field `id` form harus sama persis (selain itu ValueError = 400)."""
    pid = dsr.periksa_id(tinjauan["data"].get(KUNCI_TINJAUAN_ID), "target")
    if data[FIELD_ID] != str(pid):
        raise ValueError("id tidak cocok dengan tinjauan")
    return pid


def _kirim(penangan, principal, isi: str, kode: int = 200, *, aksi_header: str = "") -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION_MENU, isi, penangan=penangan, skrip=True, judul=ui.JUDUL, subjudul=ui.SUBJUDUL,
        aksi_header=aksi_header),
        kode, skrip=True)


def _token(penangan, principal, slot, antrean, pola) -> dict:
    def bentuk(aksi_nama: str, isi: dict):
        return jah.bentuk_token(penangan, principal, aksi_nama, isi)

    return {
        "buat": bentuk(AKSI_SLOT_BUAT, {"section": SECTION}),
        "batal": {s.slot_id: bentuk(AKSI_SLOT_BATAL, {KUNCI_TINJAUAN_ID: s.slot_id})
                  for s in slot if s.status in ui.STATUS_BISA_BATAL},
        "setujui": {e.pengajuan_id: bentuk(AKSI_SETUJUI, {KUNCI_TINJAUAN_ID: e.pengajuan_id}) for e in antrean},
        "tolak": {e.pengajuan_id: bentuk(AKSI_TOLAK, {KUNCI_TINJAUAN_ID: e.pengajuan_id}) for e in antrean},
        "pola_setujui": {e.pola.id: bentuk(AKSI_POLA_SETUJUI, {KUNCI_TINJAUAN_ID: e.pola.id}) for e in pola},
        "pola_tolak": {e.pola.id: bentuk(AKSI_POLA_TOLAK, {KUNCI_TINJAUAN_ID: e.pola.id}) for e in pola},
        "tawar": {e.pola.id: bentuk(AKSI_TAWAR, {KUNCI_TINJAUAN_ID: e.pola.id}) for e in pola},
    }


def _label_anak(order_ids) -> dict:
    """{order_id: (siswa_id, nama atau None)} untuk kolom Anak (antrean, pola, dan slot terisi).

    Galat baca hanya dicatat (nama tipe galat, tanpa data anak) dan menghasilkan {}: sel kembali ke referensi order.
    """
    try:
        with _buka() as kon:
            siswa = jah.siswa_per_order(kon, order_ids)
        nama = bayar_semua.nama_anak(frozenset(siswa.values()))
    except _GALAT_LAYANAN as galat:
        _log.warning("nama anak jadwal private tidak terbaca: %s", type(galat).__name__)
        return {}
    return {oid: (sid, nama.get(sid)) for oid, sid in siswa.items()}


def _halaman(penangan, principal, pekan_ini: bool = False) -> Tuple[str, str]:
    guru = jah.guru_map()
    sah = frozenset(guru)
    sekarang = alur.waktu_sekarang()
    with _buka() as kon:
        slot = jp.daftar_slot_admin(kon, sekarang, sah)
        antrean = jp.antrean_admin(kon, sekarang, sah)
    if pekan_ini:
        slot = jpk.saring_pekan(slot, sekarang)  # sebelum token dan luar jam: keduanya memakai daftar yang tampil
    pola = jpp.antrean_admin(kd.ke_baku(sekarang))
    label = jpk.label_pekan(jpk.senin_kini(sekarang))
    token = _token(penangan, principal, slot, antrean, pola)
    terisi = _order_terisi(slot)
    labels = _label_anak(_order_ids(antrean, pola) + list(terisi.values()))
    isi = ui.halaman(slot, antrean, guru, token,
                     luar_jam=_slot_luar_jam(slot), pola=pola, anak=labels,
                     anak_slot={sid: labels[oid] for sid, oid in terisi.items() if oid in labels},
                     pekan=(label, pekan_ini), pilihan=_pilihan_pola(pola, guru, sekarang))
    return isi, ui.aksi_kepala(guru, token["buat"])


def _order_ids(antrean, pola) -> list:
    return [e.order_id for e in antrean] + [e.pola.order_id for e in pola]


def _order_terisi(slot) -> dict:
    """{slot_id: order_id} untuk slot terisi (baca saja); galat baca = {}: status tampil tanpa nama anak."""
    try:
        return jpb.order_per_slot([s.slot_id for s in slot if s.status == "terisi"])
    except _GALAT_LAYANAN as galat:
        _log.warning("slot terisi tidak terbaca: %s", type(galat).__name__)
        return {}


def _pilihan_pola(pola, guru: Mapping[str, str], sekarang) -> dict:
    """Pilihan jam per pola (baca saja). Galat baca = {}: tiap pola tampil dengan tautan tawaran terpisah."""
    if not pola:
        return {}
    try:
        linimasa = {akun: tetap.linimasa_aktif(akun) for akun in guru}
        with _buka() as kon:
            return jpb.pilihan_pola(kon, [e.pola for e in pola], tuple(guru), kd.ke_baku(sekarang), linimasa)
    except _GALAT_LAYANAN + (ValueError,) as galat:
        _log.warning("pilihan jam pola tidak terbaca: %s", type(galat).__name__)
        return {}



def _slot_luar_jam(slot) -> frozenset:
    """Id slot aktif (tidak dibatalkan) yang punya pertemuan di luar jam tetap guru.

    Jadwal tetap tiap guru dibaca sekali per permintaan.
    """
    blok_per_guru = {guru: tetap.linimasa_aktif(guru) for guru in {s.guru_id for s in slot}}
    return frozenset(s.slot_id for s in slot
                     if s.status != ui.STATUS_DIBATALKAN
                     and tetap.slot_luar_jam_dengan_blok(blok_per_guru[s.guru_id], s.mulai))


# --- GET ------------------------------------------------------------------------------------

def _query_get(penangan) -> Tuple[bool, Optional[str]]:
    """(pekan_ini, hasil): `?pekan=ini` (bawaan, ikut mockup) atau `?pekan=semua`; `?hasil=` hanya kode PRG Setujui/Tolak.

    Nilai lain atau query asing = ValueError (404 identik rute tak dikenal).
    """
    kueri = h._query(penangan, diizinkan={"pekan", "hasil"})
    nilai = kueri.get("pekan")
    if nilai not in (None, ui.PEKAN_INI, ui.PEKAN_SEMUA_NILAI):
        raise ValueError("pekan tidak sah")
    hasil = kueri.get("hasil")
    if hasil is not None and hasil not in kap.PESAN_HASIL:
        raise ValueError("hasil tidak sah")
    return nilai != ui.PEKAN_SEMUA_NILAI, hasil


def _get(penangan, principal) -> None:
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        pekan_ini, hasil = _query_get(penangan)
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        isi, aksi_header = _halaman(penangan, principal, pekan_ini=pekan_ini)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    _kirim(penangan, principal, jadwal_ui.umpan_hasil(kap.PESAN_HASIL.get(hasil, "")) + isi, aksi_header=aksi_header)


# --- POST -----------------------------------------------------------------------------------

def _buat_slot(penangan, principal) -> None:
    _tinjauan, data = jah._terima(penangan, principal, AKSI_SLOT_BUAT)
    aksi.wajib_field(data, FORM_BUAT)
    jp.buat_slot(principal.id_akun, data["guru_id"], data["tanggal"], data["jam"],
                 alur.waktu_sekarang(), _guru_sah())
    h._redirect(penangan, ui.RUTE)


def _batal_slot(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_SLOT_BATAL)
    aksi.wajib_field(data, FORM_ID)
    sid = _target(tinjauan, data)
    with _buka() as kon:
        jp.batalkan_slot(kon, principal.id_akun, sid, alur.waktu_sekarang(), _guru_sah())
    h._redirect(penangan, ui.RUTE)


def _setujui(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_SETUJUI)
    aksi.wajib_field(data, FORM_ID)
    pid = _target(tinjauan, data)
    try:
        with _buka(tulis=True) as kon:
            jp.setujui(kon, principal.id_akun, pid, alur.waktu_sekarang(), _guru_sah())
    except jp.BentrokJadwal:
        # Diperiksa ulang di server (tidak percaya tombol disabled): slot bentrok tidak pernah disetujui.
        return h._galat(penangan, 409, ui.COPY_TOLAK_BENTROK)
    h._redirect(penangan, ui.RUTE)


def _tolak(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TOLAK)
    aksi.wajib_field(data, FORM_ID)
    pid = _target(tinjauan, data)
    jp.tolak(principal.id_akun, pid, alur.waktu_sekarang())
    h._redirect(penangan, ui.RUTE)


def _setujui_pola(penangan, principal) -> None:
    """Pola disetujui: guru dan tanggal mulai dari form (diperiksa domain), id dari tinjauan."""
    tinjauan, data = jah._terima(penangan, principal, AKSI_POLA_SETUJUI)
    aksi.wajib_field(data, FORM_POLA_SETUJUI)
    pid = _target(tinjauan, data)
    with _buka(tulis=True) as kon:
        jpps.setujui(kon, principal.id_akun, pid, data["guru_id"], data["tanggal"], alur.waktu_sekarang(),
                     _guru_sah())
    h._redirect(penangan, ui.RUTE)


def _tolak_pola(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_POLA_TOLAK)
    aksi.wajib_field(data, FORM_ID)
    pid = _target(tinjauan, data)
    jpp.tolak(principal.id_akun, pid, alur.waktu_sekarang())
    h._redirect(penangan, ui.RUTE)


def _label_pola(pola) -> str:
    """"Nama (#id)" / "Anak #id" untuk judul halaman tawaran; galat baca = referensi order (tanpa data anak di log)."""
    try:
        with _buka() as kon:
            siswa = jah.siswa_per_order(kon, [pola.order_id]).get(pola.order_id)
    except _GALAT_LAYANAN as galat:
        _log.warning("nama anak tawaran tidak terbaca: %s", type(galat).__name__)
        return "Pola " + str(pola.id)
    if siswa is None:
        return "Pola " + str(pola.id)
    nama = bayar_semua.nama_anak(frozenset({siswa})).get(siswa)
    return ("%s (#%d)" % (nama, siswa)) if nama else "Anak #%d" % siswa


def _tawar_kini() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _get_tawar(penangan, principal) -> None:
    """Halaman pilih guru + chip jam kosong. Query hanya id pola dan id akun guru; membaca saja."""
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        kueri = h._query(penangan, diizinkan={"id", "guru"})
        pid = int(kueri["id"]) if kueri.get("id", "").isascii() and kueri.get("id", "").isdigit() else None
        if pid is None:
            raise ValueError("id tidak sah")
    except (ValueError, KeyError):
        return h._tidak_ada(penangan)
    guru = jah.guru_map()
    guru_id = kueri.get("guru", "")
    if guru_id and guru_id not in guru:
        return h._tidak_ada(penangan)

    def tampil():
        pola = jtw.pola_diajukan(pid)
        chip = None
        if guru_id:
            with _buka() as kon:
                chip = jtw.kandidat(kon, pola, guru_id, _tawar_kini(), tetap.linimasa_aktif(guru_id))
        token = jah.bentuk_token(penangan, principal, AKSI_TAWAR, {KUNCI_TINJAUAN_ID: pid})
        _kirim_tawar(penangan, principal, tawar_ui.halaman_pilih(pola, _label_pola(pola), guru, guru_id, chip, token))

    _jalankan_tawar(penangan, tampil, COPY_KONFLIK_TAWAR)


def _kirim_tawar(penangan, principal, isi: str) -> None:
    """Halaman admin dengan header privat (no-store) untuk halaman tawaran; nomor orang tua tidak pernah dirender di sini."""
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION_MENU, isi, penangan=penangan, skrip=True, judul=tawar_ui.JUDUL, subjudul=tawar_ui.SUBJUDUL),
        200, skrip=True)


def _tawar(penangan, principal) -> None:
    _jalankan_tawar(penangan, lambda: _tawar_isi(penangan, principal), COPY_KONFLIK_TAWAR)


def _tawar_isi(penangan, principal) -> None:
    """Catat tawaran pola (P9-5). Guru dan jam dihitung ulang di server (jam harus salah satu chip), lalu PRG ke antrean WA."""
    tinjauan, data = jah._terima(penangan, principal, AKSI_TAWAR)
    aksi.wajib_field(data, FORM_TAWAR)
    pid = _target(tinjauan, data)
    guru_id = jtw.periksa_guru(data["guru_id"], jah.guru_map())
    kini = _tawar_kini()
    with dsr.dengan_tulis(None) as kon_priv:
        pola = jtw.pola_diajukan_dalam(kon_priv, pid)
        with _buka() as kon:
            chip = jtw.pilih_chip(kon, pola, guru_id, data["jam"], kini, tetap.linimasa_aktif(guru_id))
        jt.catat(kon_priv, sumber=jt.SUMBER_POLA, ref_id=pid, order_id=pola.order_id, slot=chip.jam,
                 tanggal=chip.tanggal_mulai, guru_id=guru_id, oleh=principal.id_akun, kini=kini)
    h._redirect(penangan, waadm.RUTE)


def _tawar_minta(penangan, principal) -> None:
    _jalankan_tawar(penangan, lambda: _tawar_minta_isi(penangan, principal), COPY_KONFLIK_TAWAR_MINTA,
                    COPY_ISIAN_TAWAR_MINTA)


def _tawar_minta_isi(penangan, principal) -> None:
    """Catat tawaran jam kosong untuk permintaan jam penuh terbuka (kode dicek ulang di server), lalu PRG ke antrean WA."""
    tinjauan, data = jah._terima(penangan, principal, AKSI_TAWAR_MINTA)
    aksi.wajib_field(data, FORM_TAWAR_MINTA)
    mid = _target(tinjauan, data)
    kini = _tawar_kini()
    with dsr.dengan_tulis(None) as kon_priv, _buka() as kon_admin:
        jtm.catat(kon_priv, kon_admin, minta_id=mid, kode=data["kode"], oleh=principal.id_akun, kini=kini)
    h._redirect(penangan, waadm.RUTE)


def _jalankan_tawar(penangan, fungsi, copy_konflik: str, copy_isian: str = COPY_ISIAN_TAWAR) -> None:
    aksi.jalankan_aman(penangan, lambda: _dengan_galat_layanan(fungsi), copy_konflik=copy_konflik,
                       copy_isian=copy_isian, copy_layanan=COPY_LAYANAN)


def _dengan_galat_layanan(fungsi) -> None:
    """Berkas private rusak / skema tak dikenal menjadi galat layanan (503), dicatat hanya nama tipenya."""
    try:
        fungsi()
    except dsr.GalatJadwalPrivate as galat:
        _log.error("Jadwal private gagal: %s", type(galat.__cause__ or galat).__name__)
        raise admin_store.StoreBelumSiap("jadwal private belum siap") from galat


def _jalankan(penangan, fungsi, copy_konflik: str) -> None:
    aksi.jalankan_aman(penangan, lambda: _dengan_galat_layanan(fungsi), copy_konflik=copy_konflik,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)


_AKSI_POST = {
    ui.RUTE_SLOT: (_buat_slot, COPY_KONFLIK_BUAT),
    ui.RUTE_SLOT_BATAL: (_batal_slot, COPY_KONFLIK_BATAL),
    ui.RUTE_SETUJUI: (_setujui, COPY_KONFLIK_SETUJUI),
    ui.RUTE_TOLAK: (_tolak, COPY_KONFLIK_TOLAK),
    ui.RUTE_POLA_SETUJUI: (_setujui_pola, COPY_KONFLIK_POLA_SETUJUI),
    ui.RUTE_POLA_TOLAK: (_tolak_pola, COPY_KONFLIK_POLA_TOLAK),
    tawar_ui.RUTE: (_tawar, COPY_KONFLIK_TAWAR),
    tawar_ui.RUTE_MINTA: (_tawar_minta, COPY_KONFLIK_TAWAR_MINTA),
}


def tangani_get(penangan, jalur) -> bool:
    if jalur not in (ui.RUTE, tawar_ui.RUTE):
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    (_get_tawar if jalur == tawar_ui.RUTE else _get)(penangan, principal)
    return True


def tangani_post(penangan, jalur) -> bool:
    if jalur not in _AKSI_POST:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    fungsi, copy_konflik = _AKSI_POST[jalur]
    _jalankan(penangan, lambda: fungsi(penangan, principal), copy_konflik)
    return True
