"""Permukaan HTTP tautan satu sesi dan aksi bagikan milik guru.

Token bearer tetap divalidasi oleh ``share_links``. Modul ini hanya mengatur
parsing request, urutan transaksi, dan pemetaan respons; primitive header tetap
milik ``web.Penangan``.
"""
from __future__ import annotations

import html
import json
import urllib.parse

import brand
import database
import share_links
from funnel_flag import funnel_aktif
from share_finalisasi import catat_kiriman_tautan, finalkan_kiriman_tautan
from support_pages import halaman_pesan as _halaman
from support_pages import halaman_pesan_murid as _halaman_murid


def _sesi_cek(kon, akses) -> bool:
    """True bila tautan ini milik sesi cek gratis DAN sakelar funnel hidup.

    Sakelar mati = jalur lama tanpa menyentuh tabel cek (output tak berubah).
    """
    if not funnel_aktif():
        return False
    import cek_anak_http
    return cek_anak_http.adalah_sesi_cek(kon, int(akses["sesi_id"]))


BATAS_TUBUH_TAUTAN = 1_000_000
BATAS_FIELD_TAUTAN = 160   # +-5 field/soal termasuk coretan_<id>; dulu 64 tanpa papan


def _papan_tautan(kon, akses) -> dict:
    """Papan coret sesi buatan guru lewat tautan HP (token = kepemilikan satu sesi); {} bila tidak berlaku.

    Sesi cek gratis ditangani cek_anak_http sebelum titik ini; kelayakan lain (bukan tugas, bukan cek ulang, belum
    selesai/dibatalkan) sama dengan jalur akun (`student_http._keadaan_papan_kerja`).
    """
    import student_http
    return student_http._keadaan_papan_kerja(kon, int(akses["siswa_id"]), int(akses["sesi_id"]))


def _batas_tubuh_tautan(penangan, token: str) -> int:
    """Batas body POST tautan: di atas 1 MB hanya untuk token aktif yang sesinya berpapan coret (dicek sebelum dibaca)."""
    import student_http
    try:
        panjang = int(penangan.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        return BATAS_TUBUH_TAUTAN
    if panjang <= BATAS_TUBUH_TAUTAN or panjang > student_http.BATAS_ISIAN_TUGAS:
        return BATAS_TUBUH_TAUTAN
    with database.buka() as kon:
        akses = share_links.ambil(kon, token)
        if not akses or _sesi_cek(kon, akses) or not _papan_tautan(kon, akses):
            return BATAS_TUBUH_TAUTAN
    return student_http.BATAS_ISIAN_TUGAS


def tangani_tautan_get(penangan, jalur: str) -> bool:
    """Buka tepat satu lembar dari capability bearer tanpa membuat login."""
    if not jalur.startswith("/mulai/"):
        return False
    import student_pages

    token = jalur[len("/mulai/"):]
    tidak_ada = _halaman_murid("404", "<h1>Halaman tidak ada</h1>")
    with database.buka() as kon:
        akses = share_links.ambil(kon, token)
        if not akses:
            penangan._kirim_tautan(tidak_ada, 404)
            return True
        if _sesi_cek(kon, akses):
            import cek_anak_http
            return cek_anak_http.tangani_get(penangan, kon, token, akses)
        isi = student_pages.halaman_kerja_baru(
            kon,
            int(akses["siswa_id"]),
            int(akses["sesi_id"]),
            jalur_aksi=f"/mulai/{token}",
            akses_tautan=True,
            **_papan_tautan(kon, akses),
        )
    if isi is None:
        penangan._kirim_tautan(tidak_ada, 404)
        return True
    penangan._kirim_tautan(isi)
    return True


def tangani_tautan_post(penangan, jalur: str) -> bool:
    """Simpan jawaban hanya ke sesi yang ditunjuk token aktif."""
    if not jalur.startswith("/mulai/"):
        return False
    import students

    token = jalur[len("/mulai/"):]
    tidak_ada = _halaman_murid("404", "<h1>Halaman tidak ada</h1>")
    tubuh = penangan._baca_tubuh(_batas_tubuh_tautan(penangan, token))
    if tubuh is None:
        penangan._kirim_tautan(_halaman_murid(
            "Terlalu besar",
            "<h1>Isian terlalu besar</h1><p>Coba muat ulang halaman.</p>",
        ), 413)
        return True
    try:
        mentah = tubuh.decode("utf-8", "strict")
    except UnicodeDecodeError:
        penangan._kirim_tautan(
            _halaman_murid("Isian tidak sah", "<h1>Isian tidak sah</h1>"), 400
        )
        return True
    try:
        pasangan = urllib.parse.parse_qs(
            mentah, keep_blank_values=True, max_num_fields=BATAS_FIELD_TAUTAN
        )
    except ValueError:
        penangan._kirim_tautan(
            _halaman_murid("Isian tidak sah", "<h1>Isian terlalu banyak</h1>"), 400
        )
        return True
    if any(len(nilai) != 1 for nilai in pasangan.values()):
        penangan._kirim_tautan(
            _halaman_murid("Isian tidak sah", "<h1>Isian ganda tidak diizinkan</h1>"),
            400,
        )
        return True
    data = {nama: nilai[0] for nama, nilai in pasangan.items()}
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        akses = share_links.ambil(kon, token)
        if not akses:
            penangan._kirim_tautan(tidak_ada, 404)
            return True
        if _sesi_cek(kon, akses):
            import cek_anak_http
            return cek_anak_http.tangani_post(penangan, kon, token, akses, data)
        siswa_id = int(akses["siswa_id"])
        sesi_id = int(akses["sesi_id"])
        if data.get("aksi") == "mulai":
            database.tandai_mulai(kon, sesi_id)
            kon.commit()
            penangan._kirim_tautan(
                json.dumps({"mulai": True}).encode("utf-8")
            )
            return True

        import student_http
        import student_submissions as kiriman
        aksi = data.get("aksi", "simpan")
        if aksi not in ("simpan", "selesai", "kirim_latihan", "kembali"):
            aksi = "simpan"
        isian_coretan = {}
        if _papan_tautan(kon, akses):
            data, isian_coretan = student_http._pisah_coretan(data)
        try:
            kiriman.validasi_versi(kon, sesi_id, data)
            if aksi in ("kirim_latihan", "kembali"):
                kiriman.simpan_refleksi(kon, sesi_id, data)
                hasil = 0
            else:
                hasil = students.simpan_jawaban_murid(
                    kon, siswa_id, sesi_id, data
                )
            if aksi in ("simpan", "selesai") and isian_coretan and hasil is not None:
                student_http._simpan_coretan(kon, sesi_id, isian_coretan)
        except ValueError as galat:
            kon.rollback()
            penangan._kirim_tautan(
                _halaman_murid(
                    "Belum tersimpan",
                    f"<h1>Belum tersimpan</h1><p>{html.escape(str(galat))}</p>"
                    f'<p><a href="/mulai/{html.escape(token, quote=True)}">Buka kembali latihan</a></p>',
                ),
                getattr(galat, "status", 400),
            )
            return True
        if hasil is None:
            penangan._kirim_tautan(tidak_ada, 404)
            return True
        info_sesi = students.sesi_murid(kon, siswa_id, sesi_id)
        if aksi == "selesai" and kiriman.perlu_refleksi(
            kon, info_sesi, data
        ):
            from submission_pages import halaman_refleksi
            isi = halaman_refleksi(
                kon, siswa_id, sesi_id, f"/mulai/{token}"
            )
            kon.commit()
            if hasil:
                import sensor_http
                sensor_http.sesi(sesi_id, 'pekerjaan_disimpan')
            penangan._kirim_tautan(isi)
            return True
        if hasil:
            database.tandai_mulai(kon, sesi_id)
        selesai = aksi in ("selesai", "kirim_latihan")
        if selesai:
            finalkan_kiriman_tautan(kon, sesi_id)
            isi = _halaman_murid(
                "Jawaban tersimpan",
                "<h1>Hebat, selesai!</h1>"
                "<p>Semua jawabanmu sudah masuk. Gurumu akan memeriksanya.</p>",
            )
        else:
            import student_pages
            isi = student_pages.halaman_kerja_baru(
                kon, siswa_id, sesi_id, hasil,
                jalur_aksi=f"/mulai/{token}", akses_tautan=True,
                **_papan_tautan(kon, akses),
            )
            if isi is None:
                penangan._kirim_tautan(tidak_ada, 404)
                return True
        kon.commit()
    import sensor_http
    if hasil:
        sensor_http.sesi(sesi_id, 'pekerjaan_disimpan')
    if selesai:
        catat_kiriman_tautan(sesi_id)
    penangan._kirim_tautan(isi)
    return True


# Host yang boleh muncul di tautan/QR. Tanpa ini tautan dari uji.jagomat.id
# menunjuk produksi (404); Host lain (termasuk header palsu) jatuh ke URL_SITUS.
HOST_TAUTAN = frozenset({"jagomat.id", "uji.jagomat.id"})


def _situs_tautan(penangan) -> str:
    host = (penangan.headers.get("Host") or "").strip().lower()
    return f"https://{host}" if host in HOST_TAUTAN else brand.URL_SITUS


def tangani_guru_post(penangan, jalur: str) -> bool:
    """Buat atau cabut tautan sesi setelah palang guru utama lolos."""
    if not (
        jalur.startswith("/sesi/")
        and jalur.endswith(("/bagikan", "/cabut-tautan"))
    ):
        return False
    try:
        sesi_id = int(jalur.split("/")[2])
    except (ValueError, IndexError):
        penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
        return True
    ident = penangan._identitas()
    with database.buka() as kon:
        if not ident or not penangan._bisa_lihat_sesi(kon, sesi_id):
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return True
        info = kon.execute(
            """SELECT s.siswa_id, w.nama FROM sesi s
               JOIN siswa w ON w.id = s.siswa_id WHERE s.id = ?""",
            (sesi_id,),
        ).fetchone()
        if not info:
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return True
        if jalur.endswith("/bagikan"):
            kon.execute("BEGIN IMMEDIATE")
            status = kon.execute(
                "SELECT selesai, dibatalkan FROM sesi WHERE id = ?", (sesi_id,)
            ).fetchone()
            if status is None:
                penangan._kirim(
                    _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
                )
                return True
            if status["dibatalkan"] is not None:
                penangan._kirim_tautan(_halaman(
                    "Sesi dibatalkan",
                    "<h1>Sesi dibatalkan</h1>"
                    "<p>Tautan sesi tidak dapat dibuat. Riwayat tetap tersimpan; "
                    "kembali ke profil anak untuk melihat rencana berikutnya.</p>",
                ), 409)
                return True
            if status["selesai"]:
                penangan._kirim_tautan(_halaman(
                    "Sesi sudah selesai",
                    f"<h1>Sesi #{sesi_id} sudah selesai dikerjakan</h1>"
                    "<p>Tautan berbagi hanya untuk sesi yang belum selesai. "
                    "Anak bisa melihat hasilnya lewat akun latihannya setelah "
                    "kamu review.</p>",
                ), 400)
                return True
            token = share_links.buat(kon, sesi_id)
            kon.commit()
            tautan = f"{_situs_tautan(penangan)}/mulai/{token}"
            if penangan.headers.get("X-Requested-With") == "fetch":
                penangan._kirim_json({"tautan": tautan})
                return True
            from teacher_pages import halaman_bagikan_sesi
            isi = halaman_bagikan_sesi(
                sesi_id, info["siswa_id"], tautan, ident[0], ident[1],
                nama_anak=info["nama"],
            )
            penangan._kirim_tautan(isi)
            return True
        share_links.cabut(kon, sesi_id)
        pesan_cabut = (
            f"Tautan sesi dicabut — sesi #{sesi_id} tidak bisa lagi "
            "dibuka dari link lama."
        )
        qs = urllib.parse.urlencode({
            "section": "riwayat",
            "pesan": pesan_cabut,
            "sorot": sesi_id,
        })
        import guru_kembali
        tujuan = (
            guru_kembali.tujuan(penangan._principal(), info["siswa_id"], pesan="tautan-dicabut", sorot=sesi_id)
            or f"/anak/{info['siswa_id']}?{qs}"
        )
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
    return True
