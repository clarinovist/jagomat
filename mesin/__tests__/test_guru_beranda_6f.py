"""P6f: kartu "Murid baru untukmu" di beranda v2 (Mengerti → tandai dibaca, kembali ke beranda) dan subjudul Mini Class.

Data sintetis dari fixture `jadwal` (`test_guru_notifikasi_serah_terima`). `kembali` hanya "beranda"; nilai lain 400
tanpa efek. Kepemilikan serah terima tetap diuji di berkas asalnya.
"""
from __future__ import annotations

import re

import auth
import guru_notifikasi_dasar as nd
from cek_http_kit import AKUN_A, AKUN_ADMIN, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_notifikasi_serah_terima import (  # noqa: F401
    ORIGIN, berkas_ekstra, jadwal, notif_hidup,
)

KINI = "2026-11-24T01:55:00"
RINGKASAN = "Ringkasan sintetis untuk serah terima."
POLA_FORM_MENGERTI = re.compile(r'<form[^>]*action="/guru/serah-terima/baca"[^>]*>(.*?)</form>', re.S)


def _terbitkan(server, jadwal) -> dict:
    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    admin = auth.cari_akun(AKUN_ADMIN[0])["id_akun"]
    return nd.simpan_serah_terima(jadwal["ord_beta"], sid, admin, guru_a, RINGKASAN, True, admin, KINI)


def _form(isi: str) -> dict:
    cocok = POLA_FORM_MENGERTI.search(isi)
    assert cocok, "form Mengerti tidak ada"
    return dict(re.findall(r'name="([^"]+)" value="([^"]*)"', cocok.group(1)))


def _post(server, data: dict):
    return minta_mentah(server, "/guru/serah-terima/baca", akun=AKUN_A, data=data,
                        headers={"Origin": server.alamat, **ORIGIN})


def test_kartu_murid_baru_mengerti_kembali_ke_beranda_lalu_hilang(server, jadwal, jam, notif_hidup):
    jam.nilai = KINI
    st = _terbitkan(server, jadwal)
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert "Murid baru untukmu" in isi and "Lihat di jadwal" in isi
    assert "dikirim sekali, juga lewat WhatsApp" in isi
    form = _form(isi)
    assert form["kembali"] == "beranda" and form["id"] == str(st["id"])

    kode, _, hdr = _post(server, form)

    assert kode == 303 and hdr.get("Location", "").endswith("/guru")
    assert nd.ambil_serah_terima_order(jadwal["ord_beta"])["dibaca_pada"]
    _, isi_akhir, _ = server.minta("/guru", auth=AKUN_A)
    assert "Murid baru untukmu" not in isi_akhir


def test_kembali_asing_ditolak_tanpa_efek(server, jadwal, jam, notif_hidup):
    jam.nilai = KINI
    _terbitkan(server, jadwal)
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    form = _form(isi)

    kode, _, _ = _post(server, {**form, "kembali": "https://contoh.invalid/"})

    assert kode == 400
    assert not nd.ambil_serah_terima_order(jadwal["ord_beta"])["dibaca_pada"]


def test_tanpa_serah_terima_kartu_tidak_tampil(server, jadwal, jam, notif_hidup):
    jam.nilai = KINI
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert "Murid baru untukmu" not in isi


def test_subjudul_mini_class_mockup(server, jadwal, jam, notif_hidup):
    jam.nilai = KINI
    kode, isi, _ = server.minta("/guru/kelas", auth=AKUN_A)
    assert kode == 200
    assert "Anggota kelompok diatur admin; progress dan nilai tetap disimpan per anak." in isi
