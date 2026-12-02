"""Rute admin `/admin/jadwal/pengganti`: tawarkan, konfirmasi, dan batalkan kelas pengganti (Fase 5)."""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict

import admin_http as h
import admin_pengganti_pages as ui
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import admin_store_core
import auth
import guru_izin
import guru_pengganti_tawar as gpt
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_store as js
import kapasitas_baca as kb
import kelas_dasar as kd
import pengganti_cek
import pesanan_alur as alur
from pesanan_transfer_pages import waktu_wib

_log = logging.getLogger(__name__)
SEKSI = "kelas_belajar"
AKSI_TAWAR = "pengganti_tawar"
AKSI_KONFIRMASI = "pengganti_konfirmasi"
AKSI_BATAL = "pengganti_batal"


def _kini() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _nama_guru_map() -> Dict[str, str]:
    return {a["id_akun"]: a.get("pengguna", "Guru") for a in auth.muat_akun() if a.get("id_akun")}


def _token(penangan, principal, aksi_kode: str, target_id, meta_extra: dict = None):
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    payload = {"target_id": target_id, **(meta_extra or {})}
    return {"csrf": h._csrf(akun, sesi),
            "tinjauan": admin_security.buat_tinjauan(akun, sesi, aksi_kode, payload)}


def _kirim(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=ui.JUDUL, subjudul=ui.SUBJUDUL), skrip=True)


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not gpt.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        query = h._query(penangan, diizinkan=frozenset({"pesan"}))
    except ValueError:
        h._tidak_ada(penangan)
        return True

    kini = _kini()
    nama_guru = _nama_guru_map()
    sesi_terdampak = []
    try:
        izin_setuju = guru_izin.izin_disetujui_sejak(jd.tanggal_wib(kini).isoformat())
        tangan = guru_izin.penanganan()
    except (dsr.GalatJadwalPrivate, OSError):
        izin_setuju, tangan = [], {}

    try:
        with js.buka(admin_store.BAWAAN) as kon:
            for iz in izin_setuju:
                rows = kon.execute(
                    "SELECT s.id, s.mulai, s.menit, s.ke, k.nama AS nama_klp "
                    "FROM jadwal_pertemuan s LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
                    "LEFT JOIN jadwal_penempatan p ON p.order_id=s.order_id "
                    "WHERE (k.guru_id=? OR (p.guru_id=? AND p.kelompok_id IS NULL)) AND s.dibatalkan=0",
                    (iz.guru_id, iz.guru_id),
                ).fetchall()
                for r in rows:
                    if jd.tanggal_wib(r["mulai"]).isoformat() != iz.tanggal or int(r["id"]) in tangan:
                        continue
                    calon = gpt.calon_pengganti(kon, int(r["id"]), iz.guru_id, kini)
                    tok = _token(penangan, principal, AKSI_TAWAR, int(r["id"]), {"akun": iz.guru_id, "target_revisi": iz.id})
                    judul = ("Mini Class %s · Pertemuan %d" % (r["nama_klp"], int(r["ke"]))
                             if r["nama_klp"] else "Private · Pertemuan %d" % int(r["ke"]))
                    sesi_terdampak.append({
                        "id": int(r["id"]), "waktu": waktu_wib(r["mulai"]), "judul": judul,
                        "guru_asal": nama_guru.get(iz.guru_id, "Guru"), "calon": calon, "token_tawar": tok,
                    })
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError):
        pass

    tawaran_raw = gpt.semua_tawaran()
    tawaran_vm = []
    rekap_hitung: Dict[str, int] = {}
    for t in tawaran_raw:
        if t["status"] == gpt.STATUS_DIKONFIRMASI:
            rekap_hitung[t["guru_id"]] = rekap_hitung.get(t["guru_id"], 0) + 1
        tawaran_vm.append({
            **t,
            "guru_asal_nama": nama_guru.get(t["guru_asal"], "Guru"),
            "guru_nama": nama_guru.get(t["guru_id"], "Guru"),
            "token_konfirmasi": (_token(penangan, principal, AKSI_KONFIRMASI, t["id"])
                                 if t["status"] == gpt.STATUS_DITERIMA else None),
            "token_batal": (_token(penangan, principal, AKSI_BATAL, t["id"])
                            if t["status"] in (gpt.STATUS_DITAWARKAN, gpt.STATUS_DITERIMA, gpt.STATUS_DIKONFIRMASI)
                            else None),
        })
    rekap_vm = [{"nama": nama_guru.get(gid, "Guru"), "jumlah": jml}
                for gid, jml in sorted(rekap_hitung.items(), key=lambda x: -x[1])]
    pesan_teks = {
        "tawar": "Tawaran pengganti dikirim ke guru.",
        "konfirmasi": "Guru pengganti dikonfirmasi. Kepemilikan sesi berpindah.",
        "batal": "Tawaran pengganti dibatalkan.",
    }.get(query.get("pesan", ""), "")
    _kirim(penangan, principal, ui.render_halaman(sesi_terdampak, tawaran_vm, rekap_vm, pesan=pesan_teks))
    return True


def _post_tawar(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=6)
    _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_TAWAR)
    aksi.wajib_field(data, frozenset({"guru_id"}))
    meta = tinjauan["data"]
    pertemuan, izin_id = int(meta["target_id"]), meta.get("target_revisi")
    guru = jd.periksa_guru_id(data["guru_id"])
    # Dihitung ulang server (P9-3, T1): pasangan izin-pertemuan sah (tinjauan lama tanpa izin = 404) dan guru termasuk
    # calon yang ditawarkan halaman ini; id guru dari form tidak dipercaya.
    item, _peta = pengganti_cek.item_terdampak(pertemuan, izin_id)
    kini = _kini()
    with js.buka(admin_store.BAWAAN) as kon:
        kandidat = {c["id_akun"] for c in gpt.calon_pengganti(kon, pertemuan, item["izin"].guru_id, kini)}
    if guru not in kb.guru_aktif() or guru not in kandidat:
        raise jd.JadwalKonflik("guru tidak termasuk calon pengganti")
    gpt.tawarkan(pertemuan, izin_id, item["izin"].guru_id, guru, principal.id_akun, kini)
    h._redirect(penangan, ui.RUTE + "?pesan=tawar")


def _post_konfirmasi(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=4)
    _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_KONFIRMASI)
    aksi.wajib_field(data, frozenset())
    # Syarat dihitung ulang server (P9-3) dengan pemeriksa yang sama dengan kartu Ketersediaan dan terima otomatis:
    # izin masih disetujui, sesi belum ditangani cara lain, guru aktif + kosong + cocok kelas. Gagal = 409 tanpa tulis.
    gpt.konfirmasi_admin(int(tinjauan["data"]["target_id"]), principal.id_akun, _kini(),
                         pemeriksa=gpt._pemeriksa_bawaan)
    h._redirect(penangan, ui.RUTE + "?pesan=konfirmasi")


def _post_batal(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=4)
    _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_BATAL)
    aksi.wajib_field(data, frozenset())
    gpt.batalkan_admin(int(tinjauan["data"]["target_id"]), principal.id_akun, _kini())
    h._redirect(penangan, ui.RUTE + "?pesan=batal")


_RUTE_POST = {ui.RUTE_TAWAR: _post_tawar, ui.RUTE_KONFIRMASI: _post_konfirmasi, ui.RUTE_BATAL: _post_batal}


def tangani_post(penangan, jalur: str) -> bool:
    fungsi = _RUTE_POST.get(jalur)
    if fungsi is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not gpt.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        fungsi(penangan, principal)
    except PermissionError:
        h._galat(penangan, 403, "Masuk melalui formulir untuk tindakan ini.")
    except (LookupError, jd.JadwalTidakDitemukan):
        h._tidak_ada(penangan)
    except jd.JadwalKonflik as galat:
        h._galat(penangan, 409, str(galat))
    except (jd.JadwalTidakSah, ValueError, KeyError, TypeError):
        h._galat(penangan, 400, "Isian tidak sah.")
    except (gpt.GalatTawaran, dsr.GalatJadwalPrivate, sqlite3.Error, OSError):
        h._galat(penangan, 503, "Layanan pengganti belum siap.")
    return True
