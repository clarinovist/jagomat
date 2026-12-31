"""HTTP terjaga untuk pusat kendali admin."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
import html
import logging
import os
import secrets
import sqlite3
import time
import urllib.parse
from pathlib import Path

import admin_accounts
import admin_akses_dialog
import admin_anak_baca
import admin_anak_pages
import admin_antrean
import admin_antrean_pages
import admin_bulk
import admin_bulk_http
import admin_hari_ini
import admin_upload
import admin_pages
import admin_pola
import admin_queries
import admin_reauth_jendela as jendela
import admin_registration
import admin_riwayat_pages
import admin_security
import admin_sinyal_cache
import admin_service
import admin_store
import admin_students
import admin_subscription
import admin_transfer_menunggu
import auth
import database
import guru_status
import guru_status_jurnal
import laju_masuk
import nama_akun as nama_akun_mod
import pesanan_alur as alur
import sessions
from admin_contracts import (
    AKSI_BUAT_GURU,
    AKSI_BUAT_LOGIN_MURID,
    AKSI_CABUT_SESI,
    AKSI_HAPUS_LOGIN,
    AKSI_HAPUS_SISWA,
    AKSI_RESET_SANDI,
    AKSI_UBAH_LEVEL,
    AKSI_UBAH_KELAS_SEKOLAH,
    PerintahProfilSiswa,
    KontrakTidakSah,
    PerintahAkun,
    PerintahPembuatanAkun,
    PerintahHapusSiswa,
    PerintahSiswa,
)
from teacher_style import SKRIP_MATA_SANDI

_SECTION = frozenset(("ringkasan", "keluarga", "siswa", "riwayat"))
_AKSI_AKUN = frozenset((
    AKSI_BUAT_GURU, AKSI_BUAT_LOGIN_MURID, AKSI_RESET_SANDI,
    AKSI_CABUT_SESI, AKSI_HAPUS_LOGIN,
))
_AKSI_DESTRUKTIF = frozenset((AKSI_CABUT_SESI, AKSI_HAPUS_LOGIN))
_TEMA = frozenset(("sistem", "terang", "gelap"))
_COOKIE_TEMA = "jagomat_admin_tema"


def _path_admin() -> Path:
    return admin_store.BAWAAN


def _path_transient() -> Path:
    return Path(os.environ.get(
        "ADMIN_TRANSIENT_DB", str(_path_admin().parent / "transient" / "admin-drafts.db")
    ))


def _akun_penandatangan_publik():
    akun = auth.muat_akun()
    kandidat = sorted(
        (item for item in akun if item.get("peran") == "admin"),
        key=lambda item: item.get("id_akun", ""),
    )
    return kandidat[0] if kandidat else None


def buat_token_pendaftaran() -> str:
    akun = _akun_penandatangan_publik()
    if akun is None:
        raise admin_store.StoreBelumSiap("penandatangan form tidak tersedia")
    return admin_security.buat_tinjauan(
        akun, None, "daftar_publik", {"section": "pendaftaran"}
    )


def periksa_token_pendaftaran(token: str):
    akun = _akun_penandatangan_publik()
    if akun is None:
        raise PermissionError("Form pendaftaran tidak sah.")
    data = admin_security.periksa_tinjauan(akun, None, token)
    if data["aksi"] != "daftar_publik" or data["data"] != {"section": "pendaftaran"}:
        raise PermissionError("Form pendaftaran tidak sah.")
    return data


def _akun_principal(principal):
    akun = auth.cari_akun(principal.pengguna)
    if (
        akun is None or akun.get("peran") != "admin"
        or akun.get("id_akun") != principal.id_akun
        or auth.revisi_auth(akun) != principal.revisi_auth
    ):
        return None
    return akun


def _principal_admin(penangan):
    principal = penangan._principal()
    if principal is None or principal.peran != "admin":
        return None
    return principal if _akun_principal(principal) is not None else None


def _token_sesi(penangan, principal) -> str | None:
    return penangan._ambil_token() if principal.metode == "cookie" else None


def _wajib_cookie(penangan, principal):
    token = _token_sesi(penangan, principal)
    if not token:
        raise PermissionError("Masuk melalui formulir untuk tindakan ini.")
    return token


def _identitas_bulk_hidup(penangan, principal):
    """Pertahankan snapshot actor, tetapi pastikan cookie request masih hidup."""
    token = _wajib_cookie(penangan, principal)
    terbaru = sessions.ambil_principal(
        token, path=sessions.BERKAS_SESI, path_akun=auth.BERKAS_SANDI,
    )
    if (terbaru is None or terbaru.peran != 'admin'
            or terbaru.id_akun != principal.id_akun
            or terbaru.revisi_auth != principal.revisi_auth
            or terbaru.pengguna != principal.pengguna):
        raise PermissionError('Sesi pengelola berubah.')
    return dict(path_auth=auth.BERKAS_SANDI, path_sesi=sessions.BERKAS_SESI,
                token_sesi=token, actor_id=principal.id_akun,
                actor_revisi=principal.revisi_auth)


def _csrf(akun, token_sesi: str | None) -> str:
    return admin_security.buat_tinjauan(akun, token_sesi, "cari", {"section": "search"})


def _cek_csrf(akun, token_sesi, token):
    data = admin_security.periksa_tinjauan(akun, token_sesi, token)
    if data["aksi"] != "cari" or data["data"] != {"section": "search"}:
        raise PermissionError("Form kedaluwarsa atau tidak sah.")


def _tema_cookie(penangan) -> str:
    import http.cookies
    try:
        nilai = http.cookies.SimpleCookie(penangan.headers.get("Cookie", "")).get(_COOKIE_TEMA)
        return nilai.value if nilai is not None and nilai.value in _TEMA else "sistem"
    except (http.cookies.CookieError, ValueError):
        return "sistem"


def _cookie_tema(penangan, tema: str) -> str:
    if tema not in _TEMA:
        raise ValueError("Tema tidak sah.")
    bagian = [f"{_COOKIE_TEMA}={tema}", "Path=/admin", "Max-Age=31536000", "HttpOnly", "SameSite=Lax"]
    if penangan._di_https():
        bagian.append("Secure")
    return "; ".join(bagian)


def _token_tema(penangan, principal) -> str:
    if principal.metode != "cookie":
        return ""
    akun = _akun_principal(principal)
    sesi = _token_sesi(penangan, principal)
    return admin_security.buat_tinjauan(akun, sesi, "tema_admin", {"section": "tema"})


def _kirim_privat(penangan, isi: bytes, kode: int = 200, *, skrip=False, skrip_tambahan="", connect_self=False):
    """Kirim HTML privat. `skrip_tambahan` ikut digabung ke skrip berhash yang sudah ada."""
    import lomba_video_pemutar
    import panel_session
    isi = panel_session.tautan(penangan, isi)
    penangan.send_response(kode)
    penangan.send_header("Content-Type", "text/html; charset=utf-8")
    penangan.send_header("Content-Length", str(len(isi)))
    for nama, nilai in admin_security.header_privat(
        skrip_sandi=((SKRIP_MATA_SANDI + admin_pages.SKRIP_KONFIRMASI_LOGIN) if skrip else "") + skrip_tambahan,
        connect_self=connect_self,
        frame_video=lomba_video_pemutar.ada_tombol_youtube(isi),
        media_video=lomba_video_pemutar.ada_tombol_sendiri(isi),
    ).items():
        penangan.send_header(nama, nilai)
    penangan.send_header("Vary", "Cookie")
    penangan.end_headers()
    penangan.wfile.write(isi)


def _redirect(penangan, lokasi):
    penangan.send_response(303)
    penangan.send_header("Location", lokasi)
    for nama, nilai in admin_security.header_privat().items():
        penangan.send_header(nama, nilai)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def arahkan_admin(penangan, lokasi="/admin"):
    penangan.send_response(303)
    penangan.send_header("Location", lokasi)
    for nama, nilai in admin_security.header_privat().items():
        penangan.send_header(nama, nilai)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _tidak_ada(penangan):
    _kirim_privat(
        penangan,
        admin_pages.halaman_admin(
            "ringkasan", '<section class="admin-kartu"><h2>Halaman tidak ada</h2>'
            '<p>Periksa alamat atau <a href="/admin/masuk">masuk ke panel admin</a> lagi.</p></section>',
            pengguna="Akses terbatas", tema=_tema_cookie(penangan),
        ),
        404,
    )


def tidak_ada(penangan):
    """Respons admin generik untuk rute asing tanpa memantulkan parameter."""
    return _tidak_ada(penangan)


def tangani_akun_admin(penangan):
    """Alihkan section lintas keluarga lama; akun saya tetap di /akun."""
    principal = _principal_admin(penangan)
    if principal is None:
        return False
    try:
        query = _query(penangan, diizinkan={"section", "halaman", "chat"})
    except ValueError:
        _tidak_ada(penangan)
        return True
    if query.get("section", "akun") in ("akun", "arsip-pendamping"):
        return False
    arahkan_admin(penangan)
    return True


def _galat(penangan, kode, pesan):
    _kirim_privat(
        penangan,
        admin_pages.halaman_admin(
            "ringkasan",
            '<section class="admin-kartu admin-galat" role="alert"><h2>Permintaan tidak dapat diproses</h2><p>%s</p></section>'
            % html.escape(pesan),
            pengguna="pengelola", tema=_tema_cookie(penangan),
        ),
        kode,
    )


def _query(penangan, *, diizinkan):
    try:
        pasangan = urllib.parse.parse_qsl(
            urllib.parse.urlsplit(penangan.path).query,
            keep_blank_values=True, errors="strict", max_num_fields=12,
        )
    except (UnicodeError, ValueError):
        raise ValueError("Parameter tidak sah.") from None
    if len(pasangan) != len({nama for nama, _nilai in pasangan}):
        raise ValueError("Parameter ganda tidak sah.")
    hasil = dict(pasangan)
    if set(hasil) - set(diizinkan):
        raise ValueError("Parameter tidak dikenal.")
    return hasil


def _angka(nilai, bawaan=1):
    if nilai in (None, ""):
        return bawaan
    if not nilai.isascii() or not nilai.isdigit():
        raise ValueError("Angka tidak sah.")
    hasil = int(nilai)
    if hasil < 1:
        raise ValueError("Angka tidak sah.")
    return hasil


def _tanggal(nilai, akhir=False):
    if not nilai:
        return None
    waktu = datetime.strptime(nilai, "%Y-%m-%d").replace(tzinfo=timezone(timedelta(hours=7)))
    if waktu.strftime("%Y-%m-%d") != nilai:
        raise ValueError("Tanggal tidak sah.")
    return int(waktu.timestamp()) + (86399 if akhir else 0)


def _konteks(kon):
    return admin_queries.buat_konteks(kon, auth.muat_akun())


def sinyal_nav():
    """Penanda sidebar dari antrean yang sama dengan Ringkasan; gagal berarti tanpa penanda.

    Di-cache singkat (admin_sinyal_cache): dipanggil di setiap halaman admin dan antrean penuh
    terukur ~7 ms. Dikosongkan tiap POST admin diproses.
    """
    return admin_sinyal_cache.ambil(_hitung_sinyal_nav)


def _ada_langganan_lama() -> bool:
    """False hanya bila terbukti tidak ada akun langganan lama lagi; tidak terbaca berarti menunya tetap tampil."""
    try:
        return admin_subscription.hitung_akun(_path_admin(), auth.BERKAS_SANDI)[0] > 0
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError, RuntimeError, ValueError):
        return True


def _sinyal_dari(antrean):
    return replace(admin_antrean_pages.sinyal_dari(antrean), langganan_lama=_ada_langganan_lama())


def _hitung_sinyal_nav():
    try:
        with database.buka() as kon:
            antrean = admin_antrean.kumpulkan(_konteks(kon), _path_admin(), sekarang=time.time())
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError, RuntimeError, ValueError):
        return None
    return _sinyal_dari(antrean)


def _halaman_admin(principal, section, isi, *, penangan=None, skrip=False, judul=None, subjudul=None, sinyal=None, aksi_header="", skrip_tambahan="", jejak="", subjudul_html=None):
    return admin_pages.halaman_admin(
        section, isi, pengguna=principal.pengguna, judul=judul,
        subjudul=subjudul,
        skrip_sandi=((SKRIP_MATA_SANDI + admin_pages.SKRIP_KONFIRMASI_LOGIN) if skrip else "") + skrip_tambahan,
        sinyal=sinyal_nav() if sinyal is None else sinyal,
        aksi_header=aksi_header,
        tema=_tema_cookie(penangan) if penangan is not None else "sistem",
        csrf_tema=_token_tema(penangan, principal) if penangan is not None else "",
        jejak=jejak,
        subjudul_html=subjudul_html,
    )


_log = logging.getLogger(__name__)


def _nama_guru_akun() -> dict:
    """id_akun -> nama pengguna guru yang masih ada; tombstone penghapusan keluarga dilewati."""
    return {
        akun["id_akun"]: akun.get("pengguna", "")
        for akun in auth.muat_akun()
        if akun.get("peran", guru_status.PERAN_GURU) == guru_status.PERAN_GURU
        and akun.get("id_akun")
        and not str(akun.get("pengguna", "")).startswith(guru_status.AWALAN_TOMBSTONE)
    }


def _isi_riwayat_guru(query, halaman) -> str:
    """Tab Status guru. ID tak sah = ValueError (404 lewat jalur galat yang ada); galat baca diteruskan."""
    id_akun = query.get("id", "")
    jurnal = guru_status_jurnal.daftar(halaman=halaman, id_akun=id_akun)
    return admin_pages.render_riwayat_guru(jurnal, nama_akun=_nama_guru_akun(), filter_id=id_akun,
                                           peta_nama=nama_akun_mod.peta())


def _status_layanan_hari_ini(antrean) -> dict:
    """Empat chip kondisi layanan untuk papan Hari ini; sumber gagal tampil "belum terbaca", bukan nol."""
    hasil = {}
    try:
        registrasi = admin_registration.status(_path_admin())
        hasil["Pendaftaran"] = (("Pendaftaran dibuka", "baik") if registrasi.dibuka
                               else ("Pendaftaran ditutup", "netral"))
    except admin_store.StoreBelumSiap:
        hasil["Pendaftaran"] = ("Pendaftaran belum tersedia", "perhatian")
    try:
        import feature_switch
        import sakelar_registry
        hidup = feature_switch.aktif(
            "PESANAN_TRANSFER_AKTIF",
            lambda: sakelar_registry.seed_env()["PESANAN_TRANSFER_AKTIF"],
        )
        hasil["Transfer rekening"] = (("Transfer rekening hidup", "baik") if hidup
                                      else ("Transfer rekening mati", "netral"))
    except (OSError, ValueError):
        hasil["Transfer rekening"] = ("Transfer rekening belum terbaca", "perhatian")
    try:
        import admin_launch_pages
        import admin_launch_service
        with admin_store.buka_baca(_path_admin()) as layanan:
            tahap = admin_launch_service.konfigurasi_pembayaran(layanan)["tahap"]
        hasil["QRIS"] = (("QRIS tutup", "netral") if tahap in admin_launch_pages.TAHAP_QRIS_TUTUP
                         else ("QRIS terbuka", "baik"))
    except (admin_store.StoreBelumSiap, KeyError, TypeError):
        hasil["QRIS"] = ("QRIS belum siap", "perhatian")
    if antrean is None:
        hasil["Cadangan"] = ("Basis data pembayaran sibuk", "bahaya")
    elif antrean.backup_terverifikasi:
        hasil["Cadangan"] = ("Cadangan terverifikasi", "baik")
    elif antrean.bukti_backup == "Bukti backup tidak valid":
        hasil["Cadangan"] = ("Cadangan tidak valid", "bahaya")
    else:
        hasil["Cadangan"] = ("Cadangan belum terverifikasi", "perhatian")
    return hasil


def _tombol_tandai_guru(penangan, principal, antrean):
    """Form "Sudah saya hubungi" untuk Hari ini; kamus kosong bila antrean tidak terbaca (galat)."""
    if antrean is None:
        return {}
    import wa_antrean_admin_http
    return wa_antrean_admin_http.tombol_tandai_guru(penangan, principal, antrean.semua)


def _render_get(penangan, principal, query):
    section = query.get("section", "ringkasan")
    import admin_launch_http
    if section == "perhatian":
        # Ringkasan + Perlu ditangani sudah jadi satu papan Hari ini; bookmark lama tetap hidup.
        return _redirect(penangan, "/admin")
    if section in admin_launch_http.SECTION:
        return admin_launch_http.get(penangan, principal, query)
    if section == "guru":
        import admin_guru_akun_http
        return admin_guru_akun_http.get(penangan, principal, query)
    if section == "pendaftaran":
        # Pendaftaran mandiri pindah ke Pengaturan layanan (sakelar ke-6); bookmark lama tetap sampai.
        return _redirect(penangan, "/admin/sakelar#pendaftaran")
    if section == "laporan":
        # Halaman Laporan punya rute sendiri; bookmark ?section=laporan tetap sampai.
        return _redirect(penangan, "/admin/laporan")
    if section == "riwayat":
        import admin_riwayat_gabungan
        lokasi = admin_riwayat_gabungan.alamat_lama(query)
        if lokasi is not None:
            # Tab riwayat lama (Tindakan, Batch, AI, Status guru) kini nilai Jenis pada daftar gabungan.
            return _redirect(penangan, lokasi)
    if section not in _SECTION:
        section = "ringkasan"
    halaman = _angka(query.get("halaman"), 1)
    sinyal = judul = subjudul = None
    skrip_tambahan = ""
    with database.buka() as kon:
        konteks = _konteks(kon)
        if section == "ringkasan":
            sekarang = time.time()
            generasi_cache = admin_sinyal_cache.generasi()
            galat_antrean = False
            try:
                antrean = admin_antrean.kumpulkan(konteks, _path_admin(), sekarang=sekarang)
            except admin_transfer_menunggu.GALAT_BACA + (ValueError, RuntimeError) as galat:
                _log.warning("Antrean Hari ini tidak terbaca: %s", type(galat).__name__)
                antrean = None
                galat_antrean = True
            hari_ini = admin_hari_ini.baca(_path_admin(), sekarang)
            ringkas_layanan = _status_layanan_hari_ini(antrean)
            if galat_antrean:
                # Lencana menu disembunyikan (bukan nol) selama antrean belum terbaca.
                sinyal = admin_antrean_pages.SinyalNav()
                subjudul = admin_hari_ini.subjudul(sekarang, 0, galat=True)
                antrean_render = None
            else:
                sinyal = _sinyal_dari(antrean)
                admin_sinyal_cache.simpan(sinyal, generasi_cache)  # Hari ini selalu segar; badge ikut segar.
                subjudul = admin_hari_ini.subjudul(sekarang, sinyal.total)
                antrean_render = antrean
            isi = admin_pages.render_ringkasan(
                None, status_layanan=ringkas_layanan, antrean=antrean_render,
                hari_ini=hari_ini, galat_antrean=galat_antrean,
                tandai_guru=_tombol_tandai_guru(penangan, principal, antrean_render),
            )
        elif section == "keluarga":
            if not query.get("id"):
                # Daftar Keluarga diganti "Anak & orang tua › Akun lama" (P11); detail akun lama tetap hidup.
                return _redirect(penangan, "/admin?section=siswa&filter=akun_lama")
            detail = admin_queries.detail_keluarga(
                kon, konteks, query["id"], halaman=halaman
            )
            if detail is None:
                return _tidak_ada(penangan)
            isi = admin_pages.render_detail_keluarga(
                detail, tindakan=None if principal.metode == "cookie" else ""
            )
            judul = "Anak & orang tua \u00b7 Akun lama"
            subjudul = "Akun orang tua lama yang dulu berperan guru (sebelum 23 Nov 2026). Baca-saja."
        elif section == "siswa":
            if query.get("id"):
                detail = admin_queries.detail_siswa(kon, konteks, _angka(query["id"]))
                if detail is None:
                    return _tidak_ada(penangan)
                csrf = ""
                form_kelas = kartu_tautan = form_keluarkan = form_pin = form_kontak = form_sandi = kartu_lomba = ""
                kartu_akun_ortu = ""
                boleh_aksi = principal.metode == "cookie"
                if boleh_aksi:
                    import pin_admin_http
                    import tautan_ortu_admin
                    akun_admin = _akun_principal(principal)
                    sesi = _wajib_cookie(penangan, principal)
                    csrf = _csrf(akun_admin, sesi)
                    token_kelas = admin_security.buat_tinjauan(
                        akun_admin, sesi, AKSI_UBAH_KELAS_SEKOLAH,
                        {"siswa_id": detail.siswa.id, "revisi_profil": detail.siswa.revisi_profil,
                         "section": "siswa"},
                    )
                    form_kelas = admin_pages.form_kelas_sekolah(detail, csrf, token_kelas)
                    kartu_tautan = tautan_ortu_admin.kartu_putar(principal, sesi, detail.siswa.id)
                    form_pin = pin_admin_http.form_hapus(principal, sesi, detail.siswa.id)
                    import admin_anak_kontak_http
                    import admin_anak_perangkat
                    form_kontak = admin_anak_kontak_http.form_ubah(kon, akun_admin, sesi, csrf, detail.siswa.id)
                    import admin_anak_lomba_http
                    kartu_lomba = admin_anak_lomba_http.kartu(
                        kon, akun_admin, sesi, csrf, detail.siswa.id, query.get("pesan", "")) \
                        if query.get("tab") == "paket" else ""
                    import admin_ortu_http
                    kartu_akun_ortu = admin_ortu_http.kartu(
                        kon, akun_admin, sesi, csrf, detail.siswa.id, query.get("pesan", "")) \
                        if query.get("tab") == "orang_tua" else ""
                    import admin_anak_sandi_http
                    form_sandi = admin_anak_sandi_http.form_sandi(kon, akun_admin, sesi, csrf, detail.siswa.id)
                    if detail.siswa.login_id:
                        target = _target_akun(detail.siswa.login_id)
                        if (target is not None and target.get("peran") == "murid"
                                and target.get("siswa_id") == detail.siswa.id):
                            isi_token = {
                                "target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target),
                                "target_peran": "murid", "section": "siswa",
                            }
                            # Sandi ulang diganti sandi sementara (form_sandi); tab Login hanya memuat cabut sesi.
                            tinjauan_cabut = admin_security.buat_tinjauan(akun_admin, sesi, AKSI_CABUT_SESI, isi_token)
                            form_keluarkan = admin_anak_perangkat.form_keluarkan(csrf, tinjauan_cabut)
                try:
                    snapshot = admin_students.tinjau_hapus_siswa(
                        database.BAWAAN, auth.BERKAS_SANDI, detail.siswa.id)
                except admin_accounts.KonflikAkun:
                    snapshot = None
                tab = query.get("tab", "ringkasan")
                try:
                    data_anak = admin_anak_baca.baca_detail(
                        kon, konteks, detail, auth.muat_akun(), path_admin=_path_admin(),
                        sekarang=alur.waktu_sekarang(),
                        tab_belajar=tab == "belajar" or admin_anak_pages.tab_aktif(tab) == "ringkasan",
                    )
                except sqlite3.Error as galat:
                    _log.error("Detail anak tidak bisa dibaca: %s", type(galat).__name__)
                    return _kirim_privat(
                        penangan, _halaman_admin(principal, section, admin_anak_pages.render_detail_galat(), penangan=penangan),
                        503,
                    )
                riwayat = None
                if tab == "riwayat":
                    import admin_anak_riwayat
                    import students
                    akun_mentah = auth.muat_akun()
                    try:
                        akun_murid = students.id_akun_murid_banyak(
                            kon, [detail.siswa.id], akun=akun_mentah).get(detail.siswa.id)
                    except (sqlite3.Error, OSError, ValueError):
                        akun_murid = None
                    akun_ids = tuple(x for x in (akun_murid, detail.siswa.login_id) if x)
                    nama_akun = {a.get("id_akun"): nama_akun_mod.label_akun(a) for a in akun_mentah
                                 if a.get("id_akun") and a.get("pengguna")}
                    riwayat = admin_anak_riwayat.baca(
                        _path_admin(), detail.siswa.id, akun_ids, nama_akun=nama_akun)
                    import pin_orang_tua_store
                    try:
                        jejak_pin = pin_orang_tua_store.daftar_jejak(kon, detail.siswa.id, admin_anak_riwayat.BATAS)
                    except sqlite3.Error:
                        jejak_pin = ()
                    riwayat = admin_anak_riwayat.gabung_jejak_pin(riwayat, jejak_pin, nama_akun=nama_akun)
                    jejak_kontak = admin_anak_riwayat.baca_jejak_kontak(akun_murid)
                    riwayat = admin_anak_riwayat.gabung_jejak_kontak(riwayat, jejak_kontak, nama_akun=nama_akun)
                isi = admin_anak_pages.render_detail(
                    data_anak, tab=tab, form_kelas=form_kelas,
                    kartu_tautan=kartu_tautan, form_keluarkan=form_keluarkan, form_pin=form_pin, form_kontak=form_kontak,
                    pesan=query.get("pesan", "") if tab == "orang_tua" else "", boleh_aksi=boleh_aksi,
                    boleh_hapus=boleh_aksi and snapshot is not None, riwayat=riwayat,
                    form_sandi=form_sandi, kartu_lomba=kartu_lomba, kartu_akun_ortu=kartu_akun_ortu,
                )
                judul = detail.siswa.nama
                subjudul = admin_anak_pages.judul_detail(data_anak)
                skrip_tambahan = admin_anak_pages.SKRIP_SALIN
            else:
                skrip_tambahan = admin_anak_pages.SKRIP_PILIH
                csrf = (
                    _csrf(_akun_principal(principal), _token_sesi(penangan, principal))
                    if principal.metode == "cookie" else ""
                )
                data_anak = admin_anak_baca.baca_daftar(
                    kon, konteks, auth.muat_akun(), auth.muat_sandi(),
                    path_admin=_path_admin(), filter=query.get("filter", "semua"),
                    cari="", status_lama=query.get("status", "semua"), halaman=halaman,
                    sekarang=alur.waktu_sekarang(),
                )
                token_bulk = ""
                token_pilih = token_halaman = ""
                murid_peta = {}
                if principal.metode == "cookie":
                    import students as siswa_mod
                    akun_admin = _akun_principal(principal)
                    sesi = _wajib_cookie(penangan, principal)
                    token_bulk = admin_security.buat_tinjauan(
                        akun_admin, sesi, "bulk_teacher_create", {"section": "siswa"},
                    )
                    # Pilihan per baris memakai alur bulk yang sudah ada: token pilihan + token halaman
                    # diterbitkan dengan fungsi penerbit yang sama seperti halaman bulk.
                    try:
                        akun_mentah = auth.muat_akun()
                        murid_peta = siswa_mod.id_akun_murid_banyak(
                            kon, [item.id for item in data_anak.item], akun=akun_mentah)
                    except (sqlite3.Error, OSError, ValueError):
                        # Degradasi halus seperti cabang detail: kolom Pilih nonaktif, daftar tetap tampil.
                        akun_mentah, murid_peta = [], {}
                    indeks_murid = {a["id_akun"]: a for a in akun_mentah
                                    if a.get("peran") == "murid" and a.get("id_akun") in murid_peta.values()}
                    snapshot = [[indeks_murid[akun_id]["id_akun"], auth.revisi_auth(indeks_murid[akun_id]), "murid"]
                                for akun_id in dict.fromkeys(murid_peta.values()) if akun_id in indeks_murid]
                    token_pilih = admin_security.buat_tinjauan(
                        akun_admin, sesi, "bulk_selection", {"pilihan": [], "target_peran": "murid"},
                    )
                    token_halaman = admin_security.buat_tinjauan(
                        akun_admin, sesi, "bulk_page", {"pilihan": snapshot, "target_peran": "murid"},
                    )
                isi = admin_anak_pages.render_daftar(
                    data_anak, csrf=csrf, token_bulk=token_bulk, token_pilih=token_pilih,
                    token_halaman=token_halaman, akun_murid=murid_peta,
                )
                if data_anak.filter == "akun_lama":
                    judul = "Anak & orang tua \u00b7 Akun lama"
                    subjudul = ("Akun orang tua lama yang dulu berperan guru (sebelum 23 Nov 2026). "
                                "Baca-saja; yang bisa dilakukan hanya reset atau hapus login.")
        else:
            # Tab lama sudah dialihkan `_render_get` (admin_riwayat_gabungan.alamat_lama); di sini tersisa
            # daftar gabungan, detail batch (`id`), dan status per guru (`id`). Kode lain = ValueError (404).
            sumber = query.get("sumber") or "gabungan"
            if sumber == "gabungan":
                import admin_riwayat_gabungan
                bacaan = admin_riwayat_gabungan.kumpulkan(
                    _path_admin(), nama_guru=_nama_guru_akun(), peta_nama=nama_akun_mod.peta())
                data = admin_riwayat_gabungan.saring(
                    bacaan, jenis=query.get("jenis", ""), mulai=query.get("mulai", ""),
                    selesai=query.get("selesai", ""), oleh=query.get("oleh", ""), halaman=halaman)
                isi = admin_riwayat_pages.render_riwayat_gabungan(data, filter_data=query)
            elif sumber == "batch" and query.get("id"):
                riwayat = admin_store.baca_batch_durable(_path_admin(), query["id"])
                if riwayat is None:
                    return _tidak_ada(penangan)
                isi = admin_pages.render_audit_batch_detail(riwayat, peta_nama=nama_akun_mod.peta())
            elif sumber == "guru" and query.get("id"):
                try:
                    isi = _isi_riwayat_guru(query, halaman)
                except guru_status_jurnal.GalatJurnal as galat:
                    _log.error("Jurnal status guru tidak bisa dibaca: %s", type(galat.__cause__ or galat).__name__)
                    return _galat(penangan, 503, "Jurnal status guru tidak bisa dibaca.")
            else:
                raise ValueError("Sumber tidak dikenal.")
    # Detail anak juga memuat form bersandi (login anak, hapus PIN tirai): mata sandi + confirm() destruktif.
    skrip = principal.metode == "cookie" and (section == "keluarga" or (section == "siswa" and bool(query.get("id"))))
    _kirim_privat(
        penangan,
        _halaman_admin(principal, section, isi, penangan=penangan, skrip=skrip, judul=judul,
                       subjudul=subjudul, sinyal=sinyal, skrip_tambahan=skrip_tambahan),
        skrip=skrip,
        skrip_tambahan=skrip_tambahan,
    )


def tangani_get(penangan, jalur):
    import admin_cek_topik_http
    import admin_kurikulum_cetakan_http
    import admin_kurikulum_cp_http
    import admin_kurikulum_http
    import admin_kurikulum_label_http
    import admin_kurikulum_merdeka_http
    import admin_lembaga_http
    import admin_laporan_http
    import admin_pembayaran_http
    import admin_pesanan_http
    import admin_profil_guru_http
    import admin_harga_http
    import admin_guru_status_http
    import admin_guru_kontak_http
    import admin_sakelar_http
    import admin_surel_ortu_http
    import admin_usage_http
    import harian_langganan_admin_http
    import lomba_paket_bukti_admin_http
    import kelas_admin_http
    import jadwal_admin_http
    import jadwal_private_admin_http
    import admin_jurnal_koreksi_http
    if admin_jurnal_koreksi_http.tangani_get(penangan, jalur):
        return True
    import admin_jadwal_tetap_http
    if admin_jadwal_tetap_http.tangani_get(penangan, jalur):
        return True
    import admin_kapasitas_http
    if admin_kapasitas_http.tangani_get(penangan, jalur):
        return True
    import admin_penempatan_http
    if admin_penempatan_http.tangani_get(penangan, jalur):
        return True
    if admin_kurikulum_merdeka_http.tangani_get(penangan, jalur):
        return True
    if admin_pembayaran_http.tangani_get(penangan, jalur):
        return True
    if harian_langganan_admin_http.tangani_get(penangan, jalur):
        return True
    if lomba_paket_bukti_admin_http.tangani_get(penangan, jalur):
        return True
    if kelas_admin_http.tangani_get(penangan, jalur):
        return True
    if jadwal_admin_http.tangani_get(penangan, jalur):
        return True
    import wa_antrean_admin_http
    if wa_antrean_admin_http.tangani_get(penangan, jalur):
        return True
    import pengaturan_les_admin_http
    if pengaturan_les_admin_http.tangani_get(penangan, jalur):
        return True
    if jadwal_private_admin_http.tangani_get(penangan, jalur):
        return True
    if admin_kurikulum_http.tangani_get(penangan, jalur):
        return True
    if admin_kurikulum_cp_http.tangani_get(penangan, jalur):
        return True
    if admin_kurikulum_label_http.tangani_get(penangan, jalur):
        return True
    if admin_kurikulum_cetakan_http.tangani_get(penangan, jalur):
        return True
    if admin_profil_guru_http.tangani_get(penangan, jalur):
        return True
    if admin_pesanan_http.tangani_get(penangan, jalur):
        return True
    if admin_harga_http.tangani_get(penangan, jalur):
        return True
    import admin_lomba_video_http
    if admin_lomba_video_http.tangani_get(penangan, jalur):
        return True
    import admin_lomba_contoh_http
    if admin_lomba_contoh_http.tangani_get(penangan, jalur):
        return True
    import admin_lomba_paket_http
    if admin_lomba_paket_http.tangani_get(penangan, jalur):
        return True
    import admin_lomba_http
    if admin_lomba_http.tangani_get(penangan, jalur):
        return True
    if admin_guru_status_http.tangani_get(penangan, jalur):
        return True
    if admin_sakelar_http.tangani_get(penangan, jalur):
        return True
    if admin_usage_http.tangani_get(penangan, jalur):
        return True
    if admin_cek_topik_http.tangani_get(penangan, jalur):
        return True
    if admin_lembaga_http.tangani_get(penangan, jalur):
        return True
    if admin_laporan_http.tangani_get(penangan, jalur):
        return True
    if admin_surel_ortu_http.tangani_get(penangan, jalur):
        return True
    import admin_pengganti_http
    if admin_pengganti_http.tangani_get(penangan, jalur):
        return True
    import admin_honor_http
    if admin_honor_http.tangani_get(penangan, jalur):
        return True
    import admin_serah_terima_http
    if admin_serah_terima_http.tangani_get(penangan, jalur):
        return True
    if jalur not in ("/admin", "/admin/tinjau", "/admin/bulk/pilih", "/admin/bulk/hasil", "/admin/bulk/templat"):
        return False
    principal = _principal_admin(penangan)
    if principal is None:
        _tidak_ada(penangan)
        return True
    try:
        if jalur == "/admin/bulk/pilih":
            admin_bulk_http.get_pilihan(penangan, principal)
            return True
        if jalur == "/admin/bulk/hasil":
            query = _query(penangan, diizinkan={"id"})
            tampilkan_batch(penangan, principal, query.get("id", ""))
            return True
        if jalur == "/admin/bulk/templat":
            isi = b"pengguna\r\n"
            penangan.send_response(200)
            penangan.send_header("Content-Type", "text/csv; charset=utf-8")
            penangan.send_header("Content-Disposition", 'attachment; filename="templat-akun.csv"')
            penangan.send_header("Content-Length", str(len(isi)))
            for nama, nilai in admin_security.header_privat().items():
                penangan.send_header(nama, nilai)
            penangan.end_headers()
            penangan.wfile.write(isi)
            return True
        if jalur == "/admin/tinjau":
            query = _query(penangan, diizinkan={"aksi", "id", "dari"})
            _render_tinjauan(penangan, principal, query)
            return True
        query = _query(
            penangan,
            diizinkan={"section", "id", "halaman", "status", "memiliki_anak", "kategori", "aktivitas", "tingkat",
                       "keluarga_id", "filter", "tab", "actor_id", "aksi", "mulai", "selesai", "sumber", "bulan",
                       "dukungan", "pesan", "buat", "jenis", "oleh"},
        )
        _render_get(penangan, principal, query)
    except LookupError:
        _tidak_ada(penangan)
    except PermissionError:
        _galat(penangan, 403, "Masuk melalui formulir untuk tindakan ini.")
    except admin_accounts.KonflikAkun:
        _tidak_ada(penangan)
    except (admin_store.StoreBelumSiap, sqlite3.Error):
        _galat(penangan, 503, "Layanan admin belum siap.")
    except (admin_queries.InputQueryTidakSah, admin_store.DataAuditTidakSah, ValueError):
        _tidak_ada(penangan)
    return True


def _target_akun(id_akun):
    cocok = [item for item in auth.muat_akun() if item.get("id_akun") == id_akun]
    return cocok[0] if len(cocok) == 1 else None


_TUJUAN_BUAT_GURU = {
    "lembaga": ("lembaga", "/admin/lembaga", "Kembali ke Lembaga les"),
    "guru": ("guru", "/admin?section=guru", "Kembali ke daftar guru"),
    "keluarga": ("keluarga", "/admin?section=keluarga", "Kembali ke daftar keluarga"),
}


def _form_buat_tinjauan(akun, token_sesi, *, section, kembali, label_kembali, isian=None, galat=""):
    """Form buat akun guru dengan CSRF dan tinjauan BARU; isian/galat opsional saat render ulang."""
    token = admin_security.buat_tinjauan(
        akun, token_sesi, AKSI_BUAT_GURU,
        {"target_id": "candidate_" + secrets.token_hex(16), "target_peran": "guru", "section": section},
    )
    import guru_buat_tambahan
    return admin_pages.form_buat_keluarga(
        _csrf(akun, token_sesi), token, kembali=kembali, label_kembali=label_kembali,
        lembaga=guru_buat_tambahan.daftar_pilihan(), isian=isian, galat=galat)


def _render_ulang_buat_guru(penangan, principal, galat) -> None:
    """Render ulang form buat akun guru di section asalnya setelah isian ditolak (sandi tidak pernah diisi)."""
    if galat.section == "guru":
        import admin_guru_akun_http
        return admin_guru_akun_http.halaman_buat(
            penangan, principal, isian=galat.isian, galat=str(galat), kode=galat.kode)
    akun = _akun_principal(principal)
    token_sesi = _wajib_cookie(penangan, principal)
    section, kembali, label_kembali = _TUJUAN_BUAT_GURU.get(
        galat.section, _TUJUAN_BUAT_GURU["keluarga"])
    isi = _form_buat_tinjauan(
        akun, token_sesi, section=section, kembali=kembali, label_kembali=label_kembali,
        isian=galat.isian, galat=str(galat))
    return _kirim_privat(
        penangan, _halaman_admin(principal, section, isi, penangan=penangan, skrip=True),
        galat.kode, skrip=True,
    )


def _render_ulang_reset_guru(penangan, principal, galat) -> None:
    """Tinjauan reset sandi guru dengan token baru dan pesan galat (form kosong lagi)."""
    import admin_guru_akun_http
    akun = _akun_principal(principal)
    token_sesi = _wajib_cookie(penangan, principal)
    return admin_guru_akun_http.tinjau(
        penangan, principal, AKSI_RESET_SANDI, galat.target_id, akun, token_sesi, _csrf(akun, token_sesi),
        galat=str(galat), kode=galat.kode)


def _render_tinjauan(penangan, principal, query):
    aksi = query.get("aksi", "")
    akun = _akun_principal(principal)
    token_sesi = _wajib_cookie(penangan, principal)
    csrf = _csrf(akun, token_sesi)
    if aksi == AKSI_BUAT_GURU:
        section, kembali, label_kembali = _TUJUAN_BUAT_GURU.get(
            query.get("dari", ""), _TUJUAN_BUAT_GURU["keluarga"]
        )
        isi = _form_buat_tinjauan(
            akun, token_sesi, section=section, kembali=kembali, label_kembali=label_kembali)
        return _kirim_privat(
            penangan, _halaman_admin(principal, section, isi, penangan=penangan, skrip=True),
            skrip=True,
        )
    if query.get("dari") == "guru":
        import admin_guru_akun_http
        return admin_guru_akun_http.tinjau(penangan, principal, aksi, query.get("id", ""), akun, token_sesi, csrf)
    if aksi in (AKSI_RESET_SANDI, AKSI_CABUT_SESI, AKSI_HAPUS_LOGIN):
        target = _target_akun(query.get("id", ""))
        if target is None or target.get("peran") not in ("guru", "murid"):
            return _tidak_ada(penangan)
        token = admin_security.buat_tinjauan(
            akun, token_sesi, aksi,
            {"target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target), "target_peran": target["peran"], "section": "keluarga" if target["peran"] == "guru" else "siswa"},
        )
        tindakan = admin_pages.form_tindakan_akun(
            nama_akun_mod.label_akun(target), target["peran"], csrf, {aksi: token},
            kembali="/admin?section=siswa",
        )
        with database.buka() as kon:
            konteks = _konteks(kon)
            if target["peran"] == "guru":
                detail = admin_queries.detail_keluarga(
                    kon, konteks, target["id_akun"]
                )
                if detail is None:
                    return _tidak_ada(penangan)
                tindakan = admin_pages.form_tindakan_akun(
                    target["pengguna"], target["peran"], csrf, {aksi: token},
                    kembali="/admin?section=keluarga&id=" + target["id_akun"],
                    jumlah_siswa=detail.keluarga.jumlah_siswa,
                    jumlah_sesi=detail.keluarga.jumlah_sesi,
                )
                isi = admin_pages.render_detail_keluarga(
                    detail, tindakan=tindakan
                )
                section = "keluarga"
            else:
                siswa_id = target.get("siswa_id")
                detail = (
                    admin_queries.detail_siswa(kon, konteks, int(siswa_id))
                    if type(siswa_id) is int else None
                )
                if detail is None or detail.siswa.login_id != target["id_akun"]:
                    return _tidak_ada(penangan)
                isi = admin_pages.render_detail_siswa(
                    detail, tindakan=tindakan
                )
                section = "siswa"
        return _kirim_privat(
            penangan, _halaman_admin(principal, section, isi, penangan=penangan, skrip=True),
            skrip=True,
        )
    if aksi == AKSI_HAPUS_SISWA:
        siswa_id = _angka(query.get('id'))
        snapshot = admin_students.tinjau_hapus_siswa(database.BAWAAN, auth.BERKAS_SANDI, siswa_id)
        if snapshot is None:
            return _tidak_ada(penangan)
        payload = {'siswa_id': snapshot.siswa_id, 'tingkat': snapshot.expected_level,
                   'login_id': snapshot.login_id or '', 'login_revisi': snapshot.login_revisi or 0}
        token = admin_security.buat_tinjauan(akun, token_sesi, aksi, payload)
        with database.buka() as kon:
            detail = admin_queries.detail_siswa(kon, _konteks(kon), siswa_id)
        if detail is None:
            return _tidak_ada(penangan)
        isi = admin_pages.render_detail_siswa(detail, tindakan=admin_pages.form_hapus_siswa(csrf, token))
        return _kirim_privat(penangan, _halaman_admin(principal, 'siswa', isi, penangan=penangan, skrip=True), skrip=True)
    if aksi in (AKSI_UBAH_LEVEL, AKSI_UBAH_KELAS_SEKOLAH, AKSI_BUAT_LOGIN_MURID):
        siswa_id = _angka(query.get("id"))
        with database.buka() as kon:
            konteks = _konteks(kon)
            detail = admin_queries.detail_siswa(kon, konteks, siswa_id)
        if detail is None:
            return _tidak_ada(penangan)
        if aksi == AKSI_UBAH_KELAS_SEKOLAH:
            payload = {'siswa_id': siswa_id, 'revisi_profil': detail.siswa.revisi_profil, 'section': 'siswa'}
            token = admin_security.buat_tinjauan(akun, token_sesi, aksi, payload)
            isi = admin_pages.render_detail_siswa(detail, tindakan=admin_pages.form_kelas_sekolah(detail, csrf, token))
            return _kirim_privat(penangan, _halaman_admin(principal, 'siswa', isi, penangan=penangan, skrip=True), skrip=True)
        if aksi == AKSI_UBAH_LEVEL:
            payload = {"siswa_id": siswa_id, "tingkat": detail.siswa.tingkat, "section": "siswa"}
            token_level = admin_security.buat_tinjauan(akun, token_sesi, aksi, payload)
            token_login = ""
        else:
            token_level = ""
            token_login = admin_security.buat_tinjauan(
                akun, token_sesi, aksi,
                {"siswa_id": siswa_id, "target_id": "candidate_" + secrets.token_hex(16), "target_peran": "murid", "section": "siswa"},
            )
        isi = admin_pages.render_detail_siswa(
            detail,
            tindakan=admin_pages.form_tindakan_siswa(
                detail, csrf, token_level, token_login
            ),
        )
        return _kirim_privat(
            penangan, _halaman_admin(principal, "siswa", isi, penangan=penangan, skrip=True),
            skrip=True,
        )
    _tidak_ada(penangan)


# Pembatas sandi ulang aksi berisiko: pembatas laju login yang sama (`laju_masuk`: 5 gagal / 15 menit),
# kunci per AKUN admin pada ruang IP tersendiri supaya tidak bertabrakan dengan kunci login (nama, IP).
RUANG_REAUTH = "reauth"


def _reauth(principal, sandi, sekarang=None):
    """Sandi ulang admin; `sekarang` (detik epoch) disuntik oleh tes, bawaan jam sistem.

    Selama diblokir (5 gagal dalam 15 menit) langsung False tanpa menjalankan PBKDF2, jadi sandi benar pun
    ditolak sampai jendela lewat. Sukses mengosongkan hitungan; kegagalan akun lain tidak berpengaruh.
    """
    if laju_masuk.sedang_diblokir(principal.id_akun, RUANG_REAUTH, sekarang):
        return False
    akun = auth.autentikasi(principal.pengguna, sandi)
    sah = akun is not None and (
        akun.id_akun == principal.id_akun
        and akun.revisi_auth == principal.revisi_auth
        and akun.peran == "admin"
    )
    if sah:
        laju_masuk.catat_berhasil(principal.id_akun, RUANG_REAUTH)
    else:
        laju_masuk.catat_gagal(principal.id_akun, RUANG_REAUTH, sekarang)
    return sah


class ReauthSalah(PermissionError):
    """Sandi admin salah. Tetap PermissionError (403 di semua handler lama); `section` diisi dari tinjauan yang
    sudah lolos, supaya Buat akun guru bisa merender ulang form di section asalnya dengan pesan yang jelas."""

    def __init__(self, section: str = ""):
        super().__init__("Autentikasi ulang gagal.")
        self.section = section
        self.meta = {}


def _sandi_ulang(principal, data):
    """Satu tempat pemeriksaan PBKDF2; palang lama tetap utuh dan bisa diuji terpisah dari jendela."""
    if not _reauth(principal, data.pop("reauth", "")):
        raise ReauthSalah()


def _jendela_sah(penangan, principal, aksi) -> bool:
    """Aksi daftar putih boleh lewat sandi bila jendela sesi ini masih sah."""
    return aksi in jendela.AKSI_DIINGATKAN and jendela.sah(
        _token_sesi(penangan, principal), principal)


DETIK_PER_MENIT = 60


def _kolom_sandi(penangan, principal, aksi) -> str:
    """Markup kolom sandi form aksi rutin: teks jendela bila sah; spanduk habis bila jendela sudah lewat."""
    import admin_verifikasi_pages as halaman_verifikasi

    if aksi not in jendela.AKSI_DIINGATKAN:
        return halaman_verifikasi.SANDI
    token = _token_sesi(penangan, principal)
    sisa = jendela.sisa_detik(token, principal)
    if sisa <= 0:
        return halaman_verifikasi.kolom_sandi(habis=jendela.habis(token, principal))
    akhir = admin_pola.tanggal_wib(
        datetime.now(timezone(timedelta(hours=7))) + timedelta(seconds=sisa))
    jam_menit = akhir.rsplit(", ", 1)[-1]  # tanggal_wib: "2 Des 2026, 15.30 WIB"
    menit = -(-sisa // DETIK_PER_MENIT)  # pembulatan ke atas: sisa 1 detik tetap sisa 1 menit
    return halaman_verifikasi.kolom_sandi(
        "Sandi berlaku sampai %s · sisa %d menit" % (jam_menit, menit))


def _token_final(penangan, principal, data, aksi):
    akun = _akun_principal(principal)
    if akun is None:
        raise PermissionError('Identitas pengelola berubah.')
    token_sesi = _wajib_cookie(penangan, principal)
    _cek_csrf(akun, token_sesi, data.pop("csrf", None))
    token = data.pop("tinjauan", None)
    tinjauan = admin_security.periksa_tinjauan(akun, token_sesi, token)
    if tinjauan["aksi"] != aksi:
        raise PermissionError("Tinjauan tidak cocok.")
    sandi = data.get("reauth", "")
    if sandi or not _jendela_sah(penangan, principal, aksi):
        try:
            _sandi_ulang(principal, data)
        except ReauthSalah as galat:
            if not sandi and aksi in jendela.AKSI_DIINGATKAN:
                raise jendela.SandiPerluDiketik() from None
            galat.section = str(tinjauan["data"].get("section", ""))
            galat.meta = dict(tinjauan["data"])
            raise
        jendela.buka(token_sesi, principal)
    else:
        data.pop("reauth", None)  # kolom tidak dirender; field kosong tidak boleh jadi isian asing
    data.pop("aksi", None)
    return akun, tinjauan, token


def token_domain(token):
    """Opaque bounded untuk receipt; signed token lengkap tetap hanya di request."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _perintah_akun(akun, tinjauan, token):
    meta = tinjauan["data"]
    return PerintahAkun(
        tinjauan["op"], akun["id_akun"], auth.revisi_auth(akun),
        tinjauan["aksi"], meta["target_id"], int(meta["target_revisi"]),
        meta["target_peran"], token_domain(token),
    )


def _pastikan_sukses(hasil):
    if hasil.hasil.status != "succeeded":
        raise admin_store.KonflikOperasi("operasi tidak berhasil")
    return hasil


class _AkunDitahan(Exception):
    """Aksi akun ditolak karena aturan domain; pesannya aman ditampilkan ke admin."""


class _ResetGuruDitolak(Exception):
    """Reset sandi guru (halaman Guru) ditolak karena hal yang bisa diperbaiki admin; tinjauan dirender ulang
    dengan pesan. Sandi baru dan sandi admin tidak pernah diisi kembali."""

    def __init__(self, pesan: str, kode: int, target_id: str):
        super().__init__(pesan)
        self.kode = kode
        self.target_id = target_id


class _BuatGuruDitolak(Exception):
    """Buat akun guru ditolak karena isian yang bisa diperbaiki admin; form dirender ulang tanpa sandi."""

    def __init__(self, pesan: str, kode: int, isian: dict, section: str):
        super().__init__(pesan)
        self.kode = kode
        self.isian = isian
        self.section = section


PESAN_ALIAS_DIPAKAI = "Nama pengguna sudah dipakai akun lain. Pilih nama lain lalu kirim lagi."
PESAN_ALIAS_PEMILIK = (
    "Nama pengguna ini masih tercatat sebagai pemilik data murid lama, jadi tidak boleh dipakai ulang. "
    "Pilih nama lain lalu kirim lagi.")
PESAN_ALIAS_TIDAK_SAH = (
    "Nama pengguna tidak sah. Pakai 3 sampai 40 karakter: diawali huruf, lalu huruf, angka, titik, "
    "garis bawah, atau tanda hubung, tanpa dua titik berurutan.")
PESAN_LOGIN_MURID_DIPAKAI = "Nama login sudah dipakai akun lain. Pilih nama lain lalu buka ulang form buat login murid."
PESAN_LOGIN_MURID_PEMILIK = (
    "Nama login ini masih tercatat sebagai pemilik data murid lama, jadi tidak boleh dipakai ulang. "
    "Pilih nama lain lalu buka ulang form buat login murid.")
PESAN_SANDI_TIDAK_SAH = "Sandi baru belum memenuhi batas minimal untuk akun guru. Isi sandi baru lalu kirim lagi."
PESAN_REAUTH_SALAH = "Sandi admin salah. Isian lain tetap tersimpan; ketik sandi admin lagi lalu kirim."
PESAN_RESET_BELUM_VERIFIKASI = (
    "Centang dulu bahwa pemohon sudah diverifikasi lewat jalur terpisah, lalu ketik sandi baru dan sandi admin lagi.")
PESAN_RESET_SANDI_PENDEK = "Sandi baru minimal 12 karakter. Ketik sandi baru yang lebih panjang dan sandi admin lagi."
PESAN_RESET_REAUTH_SALAH = "Sandi admin salah. Ketik sandi baru dan sandi admin lagi."
PESAN_RESET_REAUTH_DIBLOKIR = (
    "Sandi admin sudah %d kali salah, jadi dikunci sementara. Tunggu %d menit lalu coba lagi."
    % (laju_masuk.BATAS_GAGAL, laju_masuk.BATAS_JENDELA // 60))
PESAN_REAUTH_DIBLOKIR = (
    "Sandi admin sudah %d kali salah, jadi dikunci sementara. Tunggu %d menit lalu coba lagi; isian tetap tersimpan."
    % (laju_masuk.BATAS_GAGAL, laju_masuk.BATAS_JENDELA // 60))


def _teks_isian(nilai) -> str:
    return nilai if type(nilai) is str else ""


def _isian_buat_guru(data: dict, alias) -> dict:
    """Isian yang boleh tampil lagi di form. Sandi dan reauth tidak pernah disalin; dibaca sebelum siapkan() membuang field."""
    import guru_buat_tambahan
    nama_tambahan = (
        guru_buat_tambahan.NAMA_WA, guru_buat_tambahan.NAMA_LEMBAGA,
        guru_buat_tambahan.NAMA_DARI, guru_buat_tambahan.NAMA_SAMPAI,
    )
    return {"alias": _teks_isian(alias), **{nama: _teks_isian(data.get(nama)) for nama in nama_tambahan}}


def _siapkan_tambahan_guru(data: dict, isian: dict, section: str):
    import guru_buat_tambahan
    try:
        return guru_buat_tambahan.siapkan(data)
    except ValueError as galat:
        raise _BuatGuruDitolak(str(galat), 400, isian, section) from galat


def _pastikan_isian_akun_guru(perintah, sandi, isian: dict, section: str) -> None:
    """Pra-cek murni alias dan sandi sebelum buat_akun, supaya galatnya tampil di form. Tidak menulis apa pun."""
    try:
        admin_accounts.validasi_alias(perintah.alias)
    except KontrakTidakSah:
        raise _BuatGuruDitolak(PESAN_ALIAS_TIDAK_SAH, 400, isian, section) from None
    try:
        admin_accounts.validasi_pembuatan_input(perintah, sandi)
    except KontrakTidakSah:
        raise _BuatGuruDitolak(PESAN_SANDI_TIDAK_SAH, 400, isian, section) from None


def _pastikan_tidak_terikat_lembaga(aksi, target_id):
    """Login guru pemilik/anggota lembaga tidak boleh dihapus (cegah pemakaian ulang nama)."""
    if aksi != AKSI_HAPUS_LOGIN:
        return
    target = _target_akun(target_id)
    if target is None or target.get("peran") != "guru":
        return
    import lembaga_store
    with database.buka() as kon:
        nama = lembaga_store.nama_lembaga_terikat(kon, target["pengguna"])
    if nama is not None:
        raise _AkunDitahan(
            "Akun ini masih pemilik/anggota lembaga %s. "
            "Lepaskan atau bubarkan lembaganya dulu." % nama)


def _post_akun(penangan, principal, data):
    aksi = data.get("aksi", "")
    if aksi not in _AKSI_AKUN:
        raise ValueError("Aksi akun tidak dikenal.")
    # Isian dibaca sebelum _token_final membuang field; reauth tidak pernah ikut (lihat _isian_buat_guru).
    isian_awal = _isian_buat_guru(data, data.get("alias", "")) if aksi == AKSI_BUAT_GURU else None
    try:
        akun, tinjauan, token = _token_final(penangan, principal, data, aksi)
    except ReauthSalah as galat:
        # Hanya sandi admin salah (tinjauan + CSRF sudah lolos) yang dirender ulang; galat lain tetap halaman umum.
        diblokir = laju_masuk.sedang_diblokir(principal.id_akun, RUANG_REAUTH)
        if isian_awal is not None:
            pesan = PESAN_REAUTH_DIBLOKIR if diblokir else PESAN_REAUTH_SALAH
            raise _BuatGuruDitolak(pesan, 403, isian_awal, galat.section) from None
        if aksi == AKSI_RESET_SANDI and galat.section == "guru":
            pesan = PESAN_RESET_REAUTH_DIBLOKIR if diblokir else PESAN_RESET_REAUTH_SALAH
            raise _ResetGuruDitolak(pesan, 403, str(galat.meta.get("target_id", ""))) from None
        raise
    meta = tinjauan["data"]
    _pastikan_tidak_terikat_lembaga(aksi, meta.get("target_id"))
    sandi = data.pop("sandi_baru", None)
    reset_guru = aksi == AKSI_RESET_SANDI and meta.get("section") == "guru"
    if aksi == AKSI_RESET_SANDI and data.pop("verifikasi_independen", None) != "1":
        if reset_guru:
            raise _ResetGuruDitolak(PESAN_RESET_BELUM_VERIFIKASI, 403, meta["target_id"])
        raise PermissionError("Reset ditahan sampai verifikasi independen selesai.")
    if aksi in _AKSI_DESTRUKTIF and data.pop("konfirmasi", None) != "1":
        raise ValueError("Konfirmasi wajib.")
    if aksi == AKSI_BUAT_GURU:
        alias = data.pop("alias", "")
        section_asal = meta.get("section", "")
        isian = _isian_buat_guru(data, alias)
        # Field baru divalidasi SEMUA sebelum akun dibuat; form lama tanpa field tetap diterima.
        import guru_buat_tambahan
        tambahan = _siapkan_tambahan_guru(data, isian, section_asal)
        if data:
            raise ValueError("Field tidak dikenal.")
        perintah = PerintahPembuatanAkun(
            tinjauan["op"], akun["id_akun"], auth.revisi_auth(akun), aksi,
            meta["target_id"], "guru", alias, token_domain(token),
        )
        # sandi_baru dari form tidak dipakai lagi: sandi awal dibuat server, sama seperti bulk.
        sandi = admin_accounts.buat_sandi_awal()
        _pastikan_isian_akun_guru(perintah, sandi, isian, section_asal)
        hasil = admin_service.buat_akun(
            _path_admin(), auth.BERKAS_SANDI, database.BAWAAN,
            perintah, sandi_baru=sandi,
        )
        if hasil.hasil.status != "succeeded":
            if any(a.get("pengguna", "").strip().casefold() == alias.strip().casefold() for a in auth.muat_akun()):
                raise _BuatGuruDitolak(PESAN_ALIAS_DIPAKAI, 409, isian, section_asal)
            import admin_registration
            with database.buka() as kon:
                if admin_registration.alias_pemilik_ada(kon, alias):
                    raise _BuatGuruDitolak(PESAN_ALIAS_PEMILIK, 409, isian, section_asal)
        hasil = _pastikan_sukses(hasil)
        if hasil.credential_sekali is not None:
            section, kembali, _ = _TUJUAN_BUAT_GURU.get(
                meta.get("section", ""), _TUJUAN_BUAT_GURU["keluarga"]
            )
            akun_baru = auth.cari_akun(alias)
            id_baru = akun_baru["id_akun"] if akun_baru is not None else ""
            gagal = guru_buat_tambahan.tulis_lanjutan(
                id_baru, tambahan, alias=alias)
            isi = admin_akses_dialog.latar("Akun guru %s sudah dibuat." % alias, kembali)
            if gagal:
                isi += guru_buat_tambahan.render_gagal(gagal, id_baru)
            isi += admin_akses_dialog.render_sandi_awal(alias, hasil.credential_sekali, kembali=kembali)
            return _kirim_akses(principal, penangan, section, isi, judul="Akun guru dibuat")
    elif aksi == AKSI_BUAT_LOGIN_MURID:
        alias = data.pop("alias", "")
        if data:
            raise ValueError("Field tidak dikenal.")
        perintah = PerintahPembuatanAkun(
            tinjauan["op"], akun["id_akun"], auth.revisi_auth(akun), aksi,
            meta["target_id"], "murid", alias, token_domain(token),
            siswa_id=int(meta["siswa_id"]),
        )
        hasil = admin_service.buat_akun(
            _path_admin(), auth.BERKAS_SANDI, database.BAWAAN,
            perintah, sandi_baru=sandi,
        )
        if hasil.hasil.status != "succeeded":
            if any(a.get("pengguna", "").strip().casefold() == alias.strip().casefold() for a in auth.muat_akun()):
                raise _AkunDitahan(PESAN_LOGIN_MURID_DIPAKAI)
            import admin_registration
            with database.buka() as kon:
                if admin_registration.alias_pemilik_ada(kon, alias):
                    raise _AkunDitahan(PESAN_LOGIN_MURID_PEMILIK)
        hasil = _pastikan_sukses(hasil)
        if hasil.credential_sekali is not None:
            kembali = _kembali_login_murid(meta.get("siswa_id"))
            isi = admin_akses_dialog.latar("Login murid %s sudah dibuat." % alias, kembali)
            isi += admin_akses_dialog.render_sandi_baru(
                alias, hasil.credential_sekali, kembali=kembali, penerima=admin_akses_dialog.ORANG_TUA)
            return _kirim_akses(principal, penangan, "siswa", isi, judul="Login murid dibuat")
    else:
        if aksi != AKSI_RESET_SANDI and sandi is not None:
            raise ValueError("Field tidak dikenal.")
        if data:
            raise ValueError("Field tidak dikenal.")
        perintah = _perintah_akun(akun, tinjauan, token)
        if reset_guru:
            try:
                admin_accounts.validasi_input(perintah, sandi)
            except KontrakTidakSah:
                raise _ResetGuruDitolak(PESAN_RESET_SANDI_PENDEK, 400, meta["target_id"]) from None
        hasil = _pastikan_sukses(admin_service.jalankan(
            _path_admin(), auth.BERKAS_SANDI, perintah, sandi_baru=sandi,
            path_db=database.BAWAAN,
        ))
        # Hanya reset dari halaman Guru (section "guru"); akun orang tua lama juga berperan "guru" tetapi lewat
        # section keluarga, jadi kartu lamanya tetap (tanpa "Salin pesan untuk guru").
        if hasil.credential_sekali is not None and meta.get("section") == "guru":
            target = _target_akun(meta["target_id"])
            alias = target["pengguna"] if target else "Akun"
            kembali = "/admin?section=guru"
            isi = admin_akses_dialog.latar("Sandi %s sudah diganti." % alias, kembali)
            isi += admin_akses_dialog.render_sandi_baru(alias, hasil.credential_sekali, kembali=kembali)
            return _kirim_akses(principal, penangan, "guru", isi, judul="Sandi diganti")
        if hasil.credential_sekali is not None and meta.get("target_peran") == "murid":
            target = _target_akun(meta["target_id"])
            alias = nama_akun_mod.label_akun(target) if target else "Akun"
            kembali = _kembali_login_murid(target.get("siswa_id") if target else None)
            isi = admin_akses_dialog.latar("Sandi login %s sudah diganti." % alias, kembali)
            isi += admin_akses_dialog.render_sandi_baru(
                alias, hasil.credential_sekali, kembali=kembali, penerima=admin_akses_dialog.ORANG_TUA)
            return _kirim_akses(principal, penangan, "siswa", isi, judul="Sandi diganti")
        if hasil.credential_sekali is not None:
            target = _target_akun(meta["target_id"])
            alias = target["pengguna"] if target else "Akun"
            isi = admin_pages.render_hasil_credential(
                alias, hasil.credential_sekali,
                kembali="/admin?section=guru" if meta.get("section") == "guru" else "/admin?section=keluarga",
            )
            return _kirim_privat(
                penangan,
                _halaman_admin(
                    principal, meta.get("section", "keluarga"), isi,
                    penangan=penangan, skrip=True,
                ),
                skrip=True,
            )
    # Cabut sesi/reset sandi menaikkan revisi auth; tutup juga jendela yang masih terbuka.
    if aksi in (AKSI_CABUT_SESI, AKSI_RESET_SANDI):
        jendela.tutup_akun(meta["target_id"])
    _redirect(penangan, "/admin?section=" + meta.get("section", "keluarga"))


def _kembali_login_murid(siswa_id) -> str:
    """Tab Login detail anak bila id anak sah; selain itu daftar anak."""
    if type(siswa_id) is int or (type(siswa_id) is str and siswa_id.isdigit()):
        return "/admin?section=siswa&id=%d&tab=login" % int(siswa_id)
    return "/admin?section=siswa"


def _kirim_akses(principal, penangan, section, isi, *, judul):
    """Halaman berisi pop-up akses (sekali tampil): no-store lewat _kirim_privat, skrip dialog ikut hash CSP."""
    skrip = admin_akses_dialog.SKRIP_DIALOG_AKSES
    return _kirim_privat(
        penangan,
        _halaman_admin(principal, section, isi, penangan=penangan, skrip=True, judul=judul,
                       subjudul="Simpan sandi sebelum menutup.", skrip_tambahan=skrip),
        skrip=True, skrip_tambahan=skrip,
    )


def _post_siswa(penangan, principal, data):
    aksi = data.get("aksi", "")
    if aksi not in (AKSI_UBAH_LEVEL, AKSI_UBAH_KELAS_SEKOLAH, AKSI_HAPUS_SISWA):
        raise ValueError("Aksi siswa tidak dikenal.")
    akun, tinjauan, token = _token_final(penangan, principal, data, aksi)
    if aksi == AKSI_HAPUS_SISWA:
        if data.pop('konfirmasi', None) != '1' or data:
            raise ValueError('Konfirmasi hapus wajib.')
        meta = tinjauan['data']
        login_id = meta['login_id'] or None
        perintah = PerintahHapusSiswa(
            tinjauan['op'], akun['id_akun'], auth.revisi_auth(akun), aksi,
            int(meta['siswa_id']), meta['tingkat'], login_id,
            int(meta['login_revisi']) if login_id else None, token_domain(token),
        )
        _pastikan_sukses(admin_service.hapus_siswa(
            _path_admin(), auth.BERKAS_SANDI, database.BAWAAN, perintah,
        ))
        return _redirect(penangan, '/admin?section=siswa')
    if aksi == AKSI_UBAH_KELAS_SEKOLAH:
        import learning_profile_ui
        kelas = learning_profile_ui.baca_kelas_form(data.pop('kelas_sekolah', None))
        revisi = learning_profile_ui.baca_revisi_form(data.pop('revisi_profil', None))
        meta = tinjauan['data']
        if data or set(meta) != {'siswa_id', 'revisi_profil', 'section'}:
            raise ValueError('Field profil tidak dikenal.')
        if revisi != meta['revisi_profil']:
            raise ValueError('Revisi tidak cocok dengan tinjauan. Muat ulang.')
        perintah = PerintahProfilSiswa(tinjauan['op'], akun['id_akun'], auth.revisi_auth(akun),
            aksi, meta['siswa_id'], revisi, kelas, token_domain(token))
        _pastikan_sukses(admin_service.ubah_kelas_sekolah(
            _path_admin(), auth.BERKAS_SANDI, database.BAWAAN, perintah,
        ))
        return _redirect(penangan, '/admin?section=siswa&id=%d' % meta['siswa_id'])
    level_baru = data.pop("tingkat_baru", "")
    if data:
        raise ValueError("Field tidak dikenal.")
    meta = tinjauan["data"]
    perintah = PerintahSiswa(
        tinjauan["op"], akun["id_akun"], auth.revisi_auth(akun), aksi,
        int(meta["siswa_id"]), meta["tingkat"], level_baru, token_domain(token),
    )
    _pastikan_sukses(admin_service.ubah_kelas(
        _path_admin(), auth.BERKAS_SANDI, database.BAWAAN, perintah
    ))
    _redirect(penangan, "/admin?section=siswa&id=%d" % int(meta["siswa_id"]))


def _post_pendaftaran(penangan, principal, data):
    aksi = data.get("aksi", "")
    if aksi != "registration_config_update":
        raise ValueError("Aksi pendaftaran tidak dikenal.")
    akun, tinjauan, token = _token_final(penangan, principal, data, aksi)
    pesan = data.pop("pesan_kode", "")
    nilai_dibuka = data.pop("dibuka", None)
    if nilai_dibuka not in (None, "1"):
        raise ValueError("Nilai sakelar tidak sah.")
    dibuka = nilai_dibuka == "1"
    if data:
        raise ValueError("Field tidak dikenal.")
    hasil = admin_registration.ubah(
        _path_admin(), operasi_id=tinjauan["op"], actor_id=akun["id_akun"],
        path_auth=auth.BERKAS_SANDI, actor_revisi=principal.revisi_auth,
        revisi=int(tinjauan["data"]["revisi"]), dibuka=dibuka,
        pesan_kode=pesan, token_tinjauan=token_domain(token),
    )
    if hasil.status != "succeeded":
        raise admin_store.KonflikOperasi("pengaturan tidak tersimpan")
    _redirect(penangan, "/admin/sakelar?hasil=pendaftaran_tersimpan#pendaftaran")


def _post_tema(penangan, principal, data):
    if principal.metode != "cookie":
        raise PermissionError("Masuk melalui formulir untuk mengubah tampilan.")
    tema = data.pop("tema", "")
    akun = _akun_principal(principal)
    sesi = _wajib_cookie(penangan, principal)
    token = admin_security.periksa_tinjauan(akun, sesi, data.pop("token_tema", None))
    if token["aksi"] != "tema_admin" or token["data"] != {"section": "tema"} or data:
        raise PermissionError("Form tampilan tidak sah.")
    if tema not in _TEMA:
        raise ValueError("Tema tidak sah.")
    penangan.send_response(303)
    penangan.send_header("Location", "/admin")
    penangan.send_header("Set-Cookie", _cookie_tema(penangan, tema))
    for nama, nilai in admin_security.header_privat().items():
        penangan.send_header(nama, nilai)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _post_cari(penangan, principal, data):
    section = data.pop("section", "")
    if data.pop("mode", "") != "cari" or section not in ("keluarga", "siswa"):
        raise ValueError("Pencarian tidak sah.")
    akun = _akun_principal(principal)
    token_sesi = _wajib_cookie(penangan, principal)
    _cek_csrf(akun, token_sesi, data.pop("csrf", None))
    halaman = _angka(data.pop("halaman", None), 1)
    with database.buka() as kon:
        konteks = _konteks(kon)
        if section == "keluarga":
            # Form pencarian alias lama tetap diterima; hasilnya halaman Akun lama (baca-saja).
            diizinkan = {"cari", "status", "memiliki_anak", "kategori", "aktivitas"}
            if set(data) - diizinkan:
                raise ValueError("Field tidak dikenal.")
            hasil = admin_anak_baca.baca_daftar(
                kon, konteks, auth.muat_akun(), auth.muat_sandi(), path_admin=_path_admin(),
                filter="akun_lama", cari=data.get("cari", ""), halaman=halaman,
                sekarang=alur.waktu_sekarang(),
            )
            isi = admin_anak_pages.render_akun_lama(hasil, csrf=_csrf(akun, token_sesi))
        else:
            diizinkan = {"cari", "tingkat", "keluarga_id", "status", "filter"}
            if set(data) - diizinkan:
                raise ValueError("Field tidak dikenal.")
            hasil = admin_anak_baca.baca_daftar(
                kon, konteks, auth.muat_akun(), auth.muat_sandi(), path_admin=_path_admin(),
                filter=data.get("filter", "semua"), cari=data.get("cari", ""),
                status_lama=data.get("status", "semua"), halaman=halaman,
                sekarang=alur.waktu_sekarang(),
            )
            token_bulk = admin_security.buat_tinjauan(
                akun, token_sesi, "bulk_teacher_create", {"section": "siswa"},
            )
            isi = admin_anak_pages.render_daftar(hasil, csrf=_csrf(akun, token_sesi), token_bulk=token_bulk)
    _kirim_privat(penangan, _halaman_admin(principal, section, isi, penangan=penangan))


def _post_bulk_impor(penangan, principal, data):
    akun, tinjauan, _token = _token_final(
        penangan, principal, data, "bulk_teacher_create"
    )
    isi_csv = data.pop("csv", b"")
    if data:
        raise ValueError("Field tidak dikenal.")
    alias = admin_bulk.parse_csv_alias(isi_csv)
    existing = {a["pengguna"].casefold() for a in auth.muat_akun()}
    with database.buka() as kon:
        if any(nama.casefold() in existing or admin_registration.alias_pemilik_ada(kon, nama) for nama in alias):
            raise admin_bulk.BulkTidakSah("Alias sudah digunakan atau memiliki data lama.")
    target = tuple(
        admin_bulk.TargetBulk(
            "item_" + secrets.token_hex(16), "op_" + secrets.token_hex(16),
            "candidate_" + secrets.token_hex(16), 0, "guru", nama,
        )
        for nama in alias
    )
    return buat_tinjauan_batch(penangan, principal, AKSI_BUAT_GURU, "guru", target)


def buat_tinjauan_batch(penangan, principal, aksi, peran, target):
    identitas = _identitas_bulk_hidup(penangan, principal)
    batch_id = "batch_" + secrets.token_hex(16)
    admin_bulk.buat_batch(
        _path_admin(), _path_transient(), batch_id=batch_id,
        aksi=aksi, target_peran=peran, target=target, **identitas,
    )
    tampilkan_batch(penangan, principal, batch_id)


def tampilkan_batch(penangan, principal, batch_id, hasil=()):
    identitas = _identitas_bulk_hidup(penangan, principal)
    akun = _akun_principal(principal)
    if akun is None:
        raise PermissionError('Identitas pengelola berubah.')
    sesi = identitas['token_sesi']
    batch = admin_bulk.baca_batch(
        _path_admin(), _path_transient(), batch_id=batch_id, **identitas,
    )
    item_serah = ','.join(x.item_id for x in batch.item
                         if x.status == 'succeeded' and x.credential_status == 'unconfirmed')
    tokens = {aksi: admin_security.buat_tinjauan(
        akun, sesi, "bulk_" + aksi,
        {"batch_id": batch_id, **({"item_ids": item_serah} if aksi == 'handover' else {})},
        operasi_id=batch.kelompok_aktif_id if aksi == 'process' else None,
    ) for aksi in ("process", "stop", "handover")}
    aliases = {a['id_akun']: nama_akun_mod.label_akun(a) for a in auth.muat_akun()}
    isi = admin_pages.render_bulk_batch(batch, hasil, _csrf(akun, sesi), tokens, aliases)
    # Perubahan cookie selama query/render juga membuang credential response.
    _identitas_bulk_hidup(penangan, principal)
    _kirim_privat(penangan, _halaman_admin(
        principal, "keluarga" if batch.target_peran == "guru" else "siswa",
        isi, penangan=penangan, skrip=True, judul="Tinjau batch", subjudul="Target tetap; maksimal 10 akun per permintaan.",
    ), skrip=True)


def _post_bulk_proses(penangan, principal, data, mode="process"):
    akun, tinjauan, _token = _token_final(
        penangan, principal, data, "bulk_" + mode
    )
    batch_id = data.pop("batch_id", "")
    item_ids = data.pop("item_ids", "").split(",") if mode == "handover" else []
    if data.pop("konfirmasi", None) != "1":
        raise ValueError("Konfirmasi dampak wajib.")
    if data or batch_id != tinjauan["data"].get("batch_id"):
        raise ValueError("Batch tidak sah.")
    identitas = dict(_identitas_bulk_hidup(penangan, principal), batch_id=batch_id)
    if mode == "stop":
        admin_bulk.hentikan(_path_admin(), _path_transient(), **identitas)
        return _redirect(penangan, "/admin/bulk/hasil?id=" + batch_id)
    if mode == "handover":
        if ','.join(item_ids) != tinjauan['data'].get('item_ids'):
            raise ValueError("Item penyerahan tidak sesuai tinjauan.")
        admin_bulk.konfirmasi_penyerahan(
            _path_admin(), _path_transient(), item_ids=tuple(item_ids),
            operasi_id=tinjauan['op'], **identitas,
        )
        return _redirect(penangan, "/admin/bulk/hasil?id=" + batch_id)
    path_auth = identitas.pop('path_auth')
    hasil = admin_bulk.proses_kelompok(
        _path_admin(), path_auth, database.BAWAAN,
        path_transient=_path_transient(), kelompok_id=tinjauan["op"], **identitas,
    )
    tampilkan_batch(penangan, principal, batch_id, hasil)


def tangani_post(penangan, jalur):
    """Dispatcher POST admin; setiap POST admin yang diproses mengosongkan cache badge sidebar.

    Dikosongkan juga SEBELUM penanganan (bukan hanya sesudah): redirect pasca-POST bisa tiba di thread
    lain sebelum fungsi ini kembali, dan harus menghitung badge dari data yang sudah tertulis.
    """
    if jalur == "/admin" or jalur.startswith("/admin/"):
        admin_sinyal_cache.kosongkan()
    try:
        ditangani = _tangani_post_admin(penangan, jalur)
    except BaseException:
        admin_sinyal_cache.kosongkan()  # Tindakan bisa sudah menulis sebelum galat.
        raise
    if ditangani:
        admin_sinyal_cache.kosongkan()
    return ditangani


def _tangani_post_admin(penangan, jalur):
    import admin_kurikulum_cetakan_ai_http
    import admin_kurikulum_cetakan_http
    import admin_kurikulum_cp_http
    import admin_kurikulum_label_http
    import admin_lembaga_http
    import admin_pesanan_http
    import admin_profil_guru_http
    import admin_harga_http
    import admin_guru_status_http
    import admin_guru_kontak_http
    import admin_guru_penghargaan_http
    import admin_sakelar_http
    import harian_langganan_admin_http
    import lomba_paket_bukti_admin_http
    import kelas_admin_http
    import jadwal_admin_http
    import jadwal_private_admin_http
    import admin_kode_anak_http
    import admin_jurnal_koreksi_http
    if admin_jurnal_koreksi_http.tangani_post(penangan, jalur):
        return True
    import admin_kapasitas_http
    if admin_kapasitas_http.tangani_post(penangan, jalur):
        return True
    import admin_penempatan_http
    if admin_penempatan_http.tangani_post(penangan, jalur):
        return True
    import admin_jadwal_tetap_http
    if admin_jadwal_tetap_http.tangani_post(penangan, jalur):
        return True
    if harian_langganan_admin_http.tangani_post(penangan, jalur):
        return True
    if lomba_paket_bukti_admin_http.tangani_post(penangan, jalur):
        return True
    if kelas_admin_http.tangani_post(penangan, jalur):
        return True
    if jadwal_admin_http.tangani_post(penangan, jalur):
        return True
    import ruang_guru_admin_http
    if ruang_guru_admin_http.tangani_post(penangan, jalur):
        return True
    import wa_antrean_admin_http
    if wa_antrean_admin_http.tangani_post(penangan, jalur):
        return True
    import pengaturan_les_admin_http
    if pengaturan_les_admin_http.tangani_post(penangan, jalur):
        return True
    import admin_honor_aturan_http
    if admin_honor_aturan_http.tangani_post(penangan, jalur):
        return True
    if jadwal_private_admin_http.tangani_post(penangan, jalur):
        return True
    if admin_kode_anak_http.tangani_post(penangan, jalur):
        return True
    import tautan_ortu_admin  # `/admin/tautan-ortu/putar`: putar tautan orang tua per anak (admin saja)
    if tautan_ortu_admin.tangani_post(penangan, jalur):
        return True
    import pin_admin_http  # `/admin/siswa/pin-hapus`: hapus PIN tirai anak (orang tua lupa PIN; sandi ulang admin)
    if pin_admin_http.tangani_post(penangan, jalur):
        return True
    import admin_anak_kontak_http  # `/admin/siswa/kontak`: sunting nomor WA orang tua anak (tinjauan + CSRF + sandi ulang)
    if admin_anak_kontak_http.tangani_post(penangan, jalur):
        return True
    import admin_anak_lomba_http  # `/admin/siswa/akses-lomba/...`: akses Mode Lomba gratis (alasan wajib; tinjauan + CSRF + sandi ulang)
    if admin_anak_lomba_http.tangani_post(penangan, jalur):
        return True
    import admin_ortu_http  # `/admin/siswa/ortu/...`: sambung, lepas, sandi, nomor, hapus akun orang tua (F5b)
    if admin_ortu_http.tangani_post(penangan, jalur):
        return True
    if admin_kurikulum_cp_http.tangani_post(penangan, jalur):
        return True
    if admin_kurikulum_label_http.tangani_post(penangan, jalur):
        return True
    if admin_kurikulum_cetakan_http.tangani_post(penangan, jalur):
        return True
    if admin_kurikulum_cetakan_ai_http.tangani_post(penangan, jalur):
        return True
    if admin_profil_guru_http.tangani_post(penangan, jalur):
        return True
    if admin_pesanan_http.tangani_post(penangan, jalur):
        return True
    if admin_harga_http.tangani_post(penangan, jalur):
        return True
    import admin_lomba_video_http
    if admin_lomba_video_http.tangani_post(penangan, jalur):
        return True
    import admin_lomba_contoh_http
    if admin_lomba_contoh_http.tangani_post(penangan, jalur):
        return True
    import admin_lomba_paket_http
    if admin_lomba_paket_http.tangani_post(penangan, jalur):
        return True
    import admin_lomba_http
    if admin_lomba_http.tangani_post(penangan, jalur):
        return True
    if admin_guru_status_http.tangani_post(penangan, jalur):
        return True
    if admin_guru_kontak_http.tangani_post(penangan, jalur):
        return True
    if admin_guru_penghargaan_http.tangani_post(penangan, jalur):
        return True
    import admin_pengganti_http
    if admin_pengganti_http.tangani_post(penangan, jalur):
        return True
    import admin_honor_http
    if admin_honor_http.tangani_post(penangan, jalur):
        return True
    import admin_serah_terima_http
    if admin_serah_terima_http.tangani_post(penangan, jalur):
        return True
    if admin_sakelar_http.tangani_post(penangan, jalur):
        return True
    import admin_pixel_http  # `/admin/iklan/pixel`: ID Meta Pixel (tinjauan + CSRF + sandi ulang); tanpa GET
    if admin_pixel_http.tangani_post(penangan, jalur):
        return True
    if admin_lembaga_http.tangani_post(penangan, jalur):
        return True
    import admin_launch_http
    if admin_launch_http.tangani_post(penangan, jalur):
        return True
    if jalur not in (
        "/admin", "/admin/tema", "/admin/akun", "/admin/siswa", "/admin/pendaftaran",
        "/admin/bulk/impor", "/admin/bulk/proses", "/admin/bulk/pilih",
        "/admin/bulk/hentikan", "/admin/bulk/serahkan",
    ):
        return False
    principal = _principal_admin(penangan)
    if principal is None:
        _tidak_ada(penangan)
        return True
    try:
        if jalur == "/admin/bulk/impor":
            data = admin_upload.baca_csv(penangan)
        else:
            data = admin_security.baca_form(
                penangan, batas=65536 if jalur.startswith("/admin/bulk/") else admin_security.BATAS_FORM,
                maksimum_field=132 if jalur.startswith("/admin/bulk/") else 32,
                berulang=("target", "hapus") if jalur == "/admin/bulk/pilih" else (),
            )
        if jalur == "/admin":
            _post_cari(penangan, principal, data)
        elif jalur == "/admin/tema":
            _post_tema(penangan, principal, data)
        elif jalur == "/admin/akun":
            _post_akun(penangan, principal, data)
        elif jalur == "/admin/siswa":
            _post_siswa(penangan, principal, data)
        elif jalur == "/admin/pendaftaran":
            _post_pendaftaran(penangan, principal, data)
        elif jalur == "/admin/bulk/pilih":
            admin_bulk_http.post_pilihan(penangan, principal, data)
        elif jalur == "/admin/bulk/impor":
            _post_bulk_impor(penangan, principal, data)
        else:
            mode = {"/admin/bulk/proses": "process", "/admin/bulk/hentikan": "stop", "/admin/bulk/serahkan": "handover"}[jalur]
            _post_bulk_proses(penangan, principal, data, mode)
    except _BuatGuruDitolak as galat:
        _render_ulang_buat_guru(penangan, principal, galat)
    except _ResetGuruDitolak as galat:
        _render_ulang_reset_guru(penangan, principal, galat)
    except _AkunDitahan as galat:
        _galat(penangan, 409, str(galat))
    except KeyError:
        _galat(penangan, 400, "Isian tidak sah.")
    except LookupError:
        _tidak_ada(penangan)
    except PermissionError:
        _galat(penangan, 403, "Form kedaluwarsa atau tidak sah.")
    except (KontrakTidakSah, admin_bulk.BulkTidakSah, admin_queries.InputQueryTidakSah, ValueError, KeyError):
        _galat(penangan, 400, "Isian tidak sah.")
    except (admin_accounts.KonflikAkun, admin_students.KonflikSiswa, admin_store.KonflikOperasi):
        _galat(penangan, 409, "Data berubah. Buka ulang tinjauan.")
    except admin_service.OperasiTidakDapatDilanjutkan:
        _galat(penangan, 409, "Operasi tidak dapat dilanjutkan dengan aman.")
    except (admin_service.CrashSebelumFinalisasi, admin_service.CrashSetelahFinalisasi):
        _galat(penangan, 503, "Hasil tindakan belum dapat dipastikan. Perlu pemeriksaan receipt, bukan tindakan baru.")
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        _galat(penangan, 503, "Layanan admin belum dapat menyelesaikan tindakan.")
    return True
