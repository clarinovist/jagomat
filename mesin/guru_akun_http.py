"""Akun Panel Guru v2 (P6c): cabang render /akun dan /akun/kontak untuk guru saat Panel Guru v2 hidup.

Identitas HANYA dari principal sesi (peran guru). Admin, mode lokal, murid, dan v2 mati memakai jalur lama tanpa
perubahan. Tidak ada rute POST baru: form memakai /akun dan /akun/kontak yang sudah ada.
"""
from __future__ import annotations

import logging
import urllib.parse
from typing import Optional

import database

_log = logging.getLogger(__name__)
JANGKAR_WA = "/akun?pesan=wa-tersimpan#wa"


def principal_v2(penangan):
    """Principal guru bila Panel Guru v2 hidup; selain itu None (pemanggil memakai jalur lama)."""
    principal = penangan._principal()
    if principal is None or principal.peran != "guru" or not principal.pengguna:
        return None
    import guru_panel_http
    return principal if guru_panel_http.aktif() else None


def kode_pesan_get(jalur_penuh: str) -> Optional[str]:
    """Query GET /akun v2 yang sah: kosong, `section=akun`, dan/atau `pesan=<kode dikenal>`.

    Mengembalikan kode pesan ('' bila tidak ada), atau None bila query bukan milik layar v2 (jalur lama memutuskan:
    section lain tetap halaman lama, parameter asing tetap 404).
    """
    import guru_akun_pages as ui
    try:
        pasangan = urllib.parse.parse_qsl(urllib.parse.urlsplit(jalur_penuh).query, keep_blank_values=True,
                                          errors="strict")
    except (ValueError, UnicodeError):
        return None
    q = dict(pasangan)
    if len(q) != len(pasangan) or set(q) - {"section", "pesan"} or q.get("section", "akun") != "akun":
        return None
    if "pesan" in q and q["pesan"] not in ui.PESAN:
        return None
    return q.get("pesan", "")


def _anak(kon, pengguna: str) -> list:
    import guru_murid_profil
    import students
    hasil = []
    for s in database.daftar_siswa(kon, pengguna):
        sid = int(s["id"])
        hasil.append({"siswa_id": sid, "nama": s["nama"],
                      "kelas": guru_murid_profil.kelas_sekolah(kon, sid) or "",
                      "login": students.akun_murid_dari_siswa(kon, sid) or ""})
    return hasil


def _analitik(penangan) -> str:
    if not penangan._ambil_token():
        return ""
    import product_analytics_http as analitik
    try:
        import sensor_http
        return analitik.form_akun(penangan) + sensor_http.form_akun(penangan)
    except (LookupError, RuntimeError, OSError):
        return "<p>Analitik opsional belum tersedia.</p>"


def kirim(penangan, principal, *, pesan: str = "", galat: str = "", wa: Optional[str] = None,
          wa_galat: str = "", kode: int = 200) -> None:
    """Render layar Akun v2. `wa` None = baca nomor tersimpan milik akun sesi."""
    import guru_akun_pages as ui
    import guru_panel_http as panel_http
    import kontak_akun
    import kontak_http
    import learning_profile_ui
    with database.buka() as kon:
        if wa is None:
            baris = kontak_akun.ambil(kon, principal.id_akun)
            wa = baris["wa"] if baris else ""
        anak = _anak(kon, principal.pengguna)
    gerbang = panel_http._gerbang(principal)
    gerbang["lembaga"] = panel_http._pemilik_lembaga(principal)
    data = {"nama": panel_http._nama_guru(principal), "login": principal.pengguna, "pesan": pesan, "galat": galat,
            "wa": wa, "wa_galat": wa_galat, "token_wa": kontak_http.buat_token(principal, penangan._ambil_token()),
            "anak": anak, "opsi_kelas": learning_profile_ui.opsi_kelas(), "analitik": _analitik(penangan),
            "profil_murid_aktif": bool(gerbang["murid"])}
    cat, periksa = panel_http._lencana(principal, gerbang)
    isi = ui.halaman(data, menu=panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
                     nama_guru=data["nama"], wa=panel_http._wa_guru(principal) or "")
    penangan._kirim_privat(isi, kode, skrip_sandi=True)
