"""Permukaan HTTP lampiran dan foto untuk guru/pengelola.

Parsing, kepemilikan, upload, dan pemetaan respons berada di sini. Primitive
respons serta provider fencing tetap dimiliki ``web.Penangan``.
"""
from __future__ import annotations

import html
import urllib.parse
from pathlib import Path

import attachments as lampiran_mod
import batas_id
import database
from support_pages import halaman_pesan as _halaman
from teacher_pages import halaman_sesi_lampiran

# Kode pesan (bukan teks bebas) untuk redirect ke tinjauan; dipetakan di session_http.
PESAN_LEMBAR_TERSIMPAN = "Hasil%20lembar%20tersimpan"


def tangani_get(penangan, jalur: str) -> bool:
    """Tangani file/konfirmasi lampiran dan tab lampiran satu sesi."""
    if jalur.startswith("/lampiran/berkas/"):
        try:
            lampiran_id = int(jalur.rsplit("/", 1)[1])
        except (ValueError, IndexError):
            penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
            return True
        with database.buka() as kon:
            _kirim_berkas(penangan, kon, lampiran_id)
        return True

    if jalur.startswith("/lampiran/"):
        try:
            lampiran_id = int(jalur.split("/")[2])
        except (ValueError, IndexError):
            penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
            return True
        with database.buka() as kon:
            if not penangan._bisa_lihat_lampiran(kon, lampiran_id):
                penangan._kirim(
                    _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
                )
                return True
            isi = lampiran_mod.halaman_konfirmasi_guru(kon, lampiran_id)
        if isi:
            penangan._kirim(isi)
        else:
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
        return True

    if jalur.startswith("/sesi/") and jalur.endswith("/lampiran"):
        try:
            sesi_id = int(jalur.split("/")[2])
        except (ValueError, IndexError):
            penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
            return True
        with database.buka() as kon:
            if not penangan._bisa_lihat_sesi(kon, sesi_id):
                penangan._kirim(
                    _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
                )
                return True
            ident = penangan._identitas()
            isi = halaman_sesi_lampiran(
                kon, sesi_id,
                peran=ident[1] if ident else "guru",
                pengguna=ident[0] if ident else "",
            )
        if isi is None:
            penangan._kirim(_halaman("404", "<h1>Sesi tidak ada</h1>"), 404)
        else:
            penangan._kirim_privat(isi, skrip_sandi=True, skrip_cegah=True)
        return True

    return False


def _kirim_berkas(penangan, kon, lampiran_id: int) -> None:
    """Kirim isi foto hanya bila lampiran dan sesi berada dalam scope akun."""
    lampiran = (None if batas_id.di_luar_jangkauan(lampiran_id)
                else database.ambil_lampiran(kon, lampiran_id))
    if not lampiran or not penangan._bisa_lihat_sesi(
        kon, int(lampiran["sesi_id"])
    ):
        penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
        return
    berkas = (
        lampiran_mod.direktori_lampiran()
        / str(lampiran["sesi_id"])
        / lampiran["nama_berkas"]
    )
    if Path(lampiran["nama_berkas"]).name != lampiran["nama_berkas"]:
        # Nama berkas berasal dari DB, bukan klien; penjaga ini pertahanan
        # berlapis bila baris/berkas lain keliru ditulis di masa depan.
        penangan._kirim(_halaman("404", "<h1>Berkas hilang</h1>"), 404)
        return
    try:
        isi = berkas.read_bytes()
    except OSError:
        penangan._kirim(_halaman("404", "<h1>Berkas hilang</h1>"), 404)
        return
    penangan.send_response(200)
    penangan.send_header("Content-Type", lampiran["mime"])
    penangan.send_header("Content-Length", str(len(isi)))
    if str(lampiran["nama_berkas"]).startswith("tugas-"):
        # Coretan/foto tugas anak: sama dengan guru_periksa_http._kirim_lampiran (tanpa cache, sandbox).
        penangan.send_header("Cache-Control", "private, no-store")
        penangan.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
    else:
        penangan.send_header("Cache-Control", "private, max-age=3600")
    penangan.end_headers()
    penangan.wfile.write(isi)


def tangani_post(penangan, jalur: str) -> bool:
    """Tangani baca ulang, penerapan, atau upload foto lampiran."""
    if not jalur.startswith("/lampiran/"):
        return False
    bagian = jalur.split("/")
    try:
        angka = int(bagian[2])
    except (ValueError, IndexError):
        penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
        return True

    if len(bagian) >= 4 and bagian[3] == "baca-ulang":
        _baca_ulang(penangan, angka)
        return True
    if len(bagian) >= 4 and bagian[3] == "terapkan":
        _terapkan(penangan, angka)
        return True
    _unggah(penangan, angka)
    return True


def _baca_ulang(penangan, lampiran_id: int) -> None:
    with database.buka() as kon:
        if not penangan._bisa_lihat_lampiran(kon, lampiran_id):
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        terjaga = lampiran_mod.penegakan_foto()
        if not terjaga:
            pesan = lampiran_mod.baca_ulang(kon, lampiran_id)
            isi = lampiran_mod.halaman_konfirmasi_guru(kon, lampiran_id, pesan)
            if isi is None:
                penangan._kirim(
                    _halaman("404", "<h1>Lampiran hilang</h1>"), 404
                )
            else:
                penangan._kirim(isi)
            return
        sesi_foto = database.ambil_lampiran(kon, lampiran_id)["sesi_id"]

    panjang = int(penangan.headers.get("Content-Length", 0) or 0)
    if not 0 < panjang <= 512:
        penangan._kirim(
            _halaman("Ditolak", "<h1>Permintaan foto tidak sah</h1>"), 400
        )
        return
    try:
        bidang = urllib.parse.parse_qs(
            penangan.rfile.read(panjang).decode("utf-8"), keep_blank_values=True
        )
    except UnicodeError:
        penangan._kirim(
            _halaman("Ditolak", "<h1>Permintaan foto tidak sah</h1>"), 400
        )
        return
    if set(bidang) != {"operasi_foto"} or len(bidang["operasi_foto"]) != 1:
        penangan._kirim(
            _halaman("Ditolak", "<h1>Permintaan foto tidak sah</h1>"), 400
        )
        return
    _lid, pesan = penangan._proses_foto_terjaga(
        sesi_foto, target_id=lampiran_id,
        operasi_id=bidang["operasi_foto"][0],
    )
    if pesan == "not_found":
        penangan._kirim(
            _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
        )
        return
    with database.buka() as kon:
        if not penangan._bisa_lihat_lampiran(kon, lampiran_id):
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        penangan._kirim(
            lampiran_mod.halaman_konfirmasi_guru(kon, lampiran_id, pesan)
        )


def _terapkan(penangan, lampiran_id: int) -> None:
    # 15 soal × (jawaban + cara) sudah 30 field; centang benar/belum menambah
    # sampai 60. Batas 400 mengikuti session_http; tubuh 32 KiB cukup untuk
    # cara anak yang panjang.
    tubuh = penangan._baca_tubuh(32768)
    if tubuh is None:
        penangan._tolak_isian(413)
        return
    try:
        mentah = tubuh.decode("utf-8", "strict")
    except UnicodeDecodeError:
        penangan._tolak_isian(400)
        return
    data = {
        nama: nilai[0]
        for nama, nilai in urllib.parse.parse_qs(
            mentah, keep_blank_values=True, max_num_fields=400
        ).items()
    }
    ident = penangan._identitas()
    with database.buka() as kon:
        if not penangan._bisa_lihat_lampiran(kon, lampiran_id):
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        info_lampiran = database.ambil_lampiran(kon, lampiran_id)
        sesi_foto = info_lampiran["sesi_id"]
        sudah_kirim = kon.execute(
            "SELECT 1 FROM pengiriman_sesi WHERE sesi_id=?", (sesi_foto,)
        ).fetchone()
        try:
            _jumlah, pesan = lampiran_mod.terapkan(kon, lampiran_id, data)
        except ValueError as galat:
            # Tolak seluruh kiriman: tidak ada butir yang ditulis sebagian.
            kon.rollback()
            isi = lampiran_mod.halaman_konfirmasi_guru(kon, lampiran_id, str(galat))
            penangan._kirim(isi if isi is not None else _halaman("404", "<h1>Lampiran hilang</h1>"), 400 if isi is not None else 404)
            return
        isi = lampiran_mod.halaman_konfirmasi_guru(kon, lampiran_id, pesan)
        if isi is None:
            penangan._kirim(
                _halaman("404", "<h1>Lampiran hilang</h1>"), 404
            )
            return
        baru_kirim = not sudah_kirim and bool(kon.execute(
            "SELECT 1 FROM pengiriman_sesi WHERE sesi_id=?", (sesi_foto,)
        ).fetchone())
        # Satu alur sesi: lembar lengkap → langsung ke tinjauan (bukan halaman isi lagi).
        lengkap = bool(kon.execute(
            "SELECT 1 FROM sesi WHERE id=? AND selesai IS NOT NULL", (sesi_foto,)
        ).fetchone())
    if baru_kirim:
        import sensor_http
        sensor_http.sesi(sesi_foto, 'dikirim', pengguna=ident[0], peran=ident[1])
    if lengkap:
        penangan.send_response(303)
        penangan.send_header("Location", f"/sesi/{int(sesi_foto)}?pesan={PESAN_LEMBAR_TERSIMPAN}")
        penangan.send_header("Content-Length", "0")
        penangan.end_headers()
        return
    penangan._kirim(isi)


def _unggah(penangan, sesi_id: int) -> None:
    content_type = penangan.headers.get("Content-Type", "")
    tubuh = penangan._baca_tubuh(lampiran_mod.BATAS_UKURAN * 2)
    if tubuh is None:
        penangan._kirim(
            _halaman("Terlalu besar", "<h1>Upload terlalu besar</h1>"), 400
        )
        return
    with database.buka() as kon:
        if not penangan._bisa_lihat_sesi(kon, sesi_id) or not kon.execute(
            "SELECT 1 FROM sesi WHERE id = ?", (sesi_id,)
        ).fetchone():
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        terjaga = lampiran_mod.penegakan_foto()
        if not terjaga:
            lid, pesan = lampiran_mod.proses_upload(
                kon, sesi_id, content_type, tubuh
            )
    if terjaga:
        lid, pesan = penangan._proses_foto_terjaga(
            sesi_id, content_type=content_type, tubuh=tubuh
        )
        if pesan == "not_found":
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
    if lid is None:
        penangan._kirim(
            _halaman(
                "Upload ditolak",
                f"<h1>Upload ditolak</h1><p>{html.escape(pesan)}</p>"
                f'<p><a href="/sesi/{sesi_id}/lampiran">Pilih foto lain</a></p>',
            ),
            400,
        )
        return
    penangan.send_response(303)
    penangan.send_header("Location", f"/lampiran/{lid}")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
