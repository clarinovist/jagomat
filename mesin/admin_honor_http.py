"""Rute admin Honor Guru (`/admin/honor*` & `/admin/guru/rekening`, Fase 5b)."""
from __future__ import annotations

import csv
import io
import sqlite3

import admin_honor_pages as ui
import admin_http as h
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import admin_store_core
import auth
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import jadwal_dasar as jd
import jadwal_store as js
import kelas_store as ks
import pesanan_alur as alur

SEKSI = "guru"
RUTE_REKENING = "/admin/guru/rekening"
AKSI_ATURAN = "honor_aturan"
AKSI_BAYAR = "honor_bayar"
AKSI_REKENING = "honor_rekening"
_AWALAN_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _kini() -> str:
    return alur.waktu_sekarang()


def _bersih_csv(nilai) -> str:
    teks = str(nilai or "")
    if teks and teks[0] in _AWALAN_FORMULA:
        return "'" + teks
    return teks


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


def _hitung_rekap(periode: str) -> list:
    try:
        with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k:
            peta = hitung.hitung_semua(kon_j, kon_k, periode)
    except admin_store_core.StoreBelumSiap:
        peta = {}
    return sorted(peta.values(), key=lambda r: r["nama_guru"].casefold())


def tangani_get(penangan, jalur: str) -> bool:
    if jalur not in (ui.RUTE, ui.RUTE_CSV):
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not hd.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        query = h._query(penangan, diizinkan=frozenset({"periode", "pesan"}))
    except ValueError:
        h._tidak_ada(penangan)
        return True

    periode = query.get("periode") or hitung.periode_kini(_kini())
    if not hd.periode_sah(periode):
        h._galat(penangan, 400, "Format periode harus YYYY-MM.")
        return True

    rekap = _hitung_rekap(periode)
    if jalur == ui.RUTE_CSV:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["guru", "periode", "jumlah_sesi", "total_rupiah", "bank", "rekening_samar", "status"])
        for g in rekap:
            w.writerow([
                _bersih_csv(g["nama_guru"]),
                _bersih_csv(periode),
                int(g["jumlah_sesi"]),
                int(g["total_rupiah"]),
                _bersih_csv(g.get("rekening_bank") or "-"),
                _bersih_csv(g.get("rekening_samar") or "-"),
                _bersih_csv(g["status"]),
            ])
        badan = buf.getvalue().encode("utf-8")
        penangan.send_response(200)
        penangan.send_header("Content-Type", "text/csv; charset=utf-8")
        penangan.send_header("Content-Disposition", f'attachment; filename="honor-{periode}.csv"')
        penangan.send_header("Cache-Control", "no-store")
        penangan.send_header("Content-Length", str(len(badan)))
        penangan.end_headers()
        penangan.wfile.write(badan)
        return True

    aturan = hd.aturan_aktif()
    tok_aturan = _token(penangan, principal, AKSI_ATURAN, "aturan")
    tok_bayar = {
        g["guru_id"]: _token(penangan, principal, AKSI_BAYAR, g["guru_id"], {"bulan": periode})
        for g in rekap
    }
    pesan = {
        "aturan": "Aturan honor diperbarui.",
        "bayar": "Honor ditandai sudah dibayar.",
    }.get(query.get("pesan", ""), "")
    _kirim(penangan, principal, ui.render_halaman(periode, aturan, rekap, tok_aturan, tok_bayar, pesan=pesan))
    return True


def _post_aturan(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=8)
    _akun, _tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_ATURAN)
    aksi.wajib_field(data, frozenset({"persen_private", "persen_mini", "tanggal_bayar"}))
    hd.simpan_aturan(
        int(data["persen_private"]), int(data["persen_mini"]), int(data["tanggal_bayar"]),
        principal.id_akun, _kini(),
    )
    h._redirect(penangan, ui.RUTE + "?pesan=aturan")


def _post_bayar(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=4)
    _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_BAYAR)
    aksi.wajib_field(data, frozenset())
    guru_id = tinjauan["data"]["target_id"]
    periode = tinjauan["data"]["bulan"]
    rekap = _hitung_rekap(periode)
    target = next((g for g in rekap if g["guru_id"] == guru_id), None)
    if target is None:
        raise LookupError("Guru tidak ditemukan.")
    hd.tandai_dibayar(
        guru_id, periode, int(target["jumlah_sesi"]), int(target["total_rupiah"]),
        principal.id_akun, _kini(),
    )
    h._redirect(penangan, f"{ui.RUTE}?periode={periode}&pesan=bayar")


def _post_rekening(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=8)
    _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_REKENING)
    aksi.wajib_field(data, frozenset({"bank", "nomor_rekening", "nama_pemilik"}))
    guru_id = tinjauan["data"]["target_id"]
    target = h._target_akun(guru_id)
    if target is None or target.get("peran") != "guru":
        raise LookupError("Guru tidak ditemukan.")
    if not data["bank"].strip() and not data["nomor_rekening"].strip():
        hd.hapus_rekening(guru_id)
    else:
        hd.simpan_rekening(
            guru_id, data["bank"], data["nomor_rekening"], data["nama_pemilik"],
            principal.id_akun, _kini(),
        )
    h._redirect(penangan, f"/admin?section=guru&id={guru_id}&pesan=rekening")


_RUTE_POST = {
    ui.RUTE_ATURAN: _post_aturan,
    ui.RUTE_BAYAR: _post_bayar,
    RUTE_REKENING: _post_rekening,
}


def tangani_post(penangan, jalur: str) -> bool:
    fungsi = _RUTE_POST.get(jalur)
    if fungsi is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not hd.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        fungsi(penangan, principal)
    except PermissionError:
        h._galat(penangan, 403, "Masuk melalui formulir untuk tindakan ini.")
    except LookupError:
        h._tidak_ada(penangan)
    except (jd.JadwalTidakSah, ValueError, KeyError, TypeError) as galat:
        h._galat(penangan, 400, str(galat) or "Isian tidak sah.")
    except (hd.GalatHonor, sqlite3.Error, OSError):
        h._galat(penangan, 503, "Layanan honor belum siap.")
    return True
