"""Palang sisi anak untuk tingkat kesulitan (keputusan Pemilik 3 Des 2026).

Tugas sulit untuk anak tidak boleh menampilkan label kesulitan, label relatif kelas, atau tingkat tujuan ke anak.
Label hanya untuk panel guru. Halaman anak yang diuji: beranda, layar kirim, dan layar terkirim.
"""
from __future__ import annotations

import guru_pertemuan_aturan as pertemuan
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kesulitan_kit import keadaan, kirim_buat, set_tingkat, sesi_anak, token_buat, topik_dengan
from test_guru_tugas_http import SANDI_ANAK, _tandai_selesai, berkas_tugas, tugas  # noqa: F401
from test_guru_tugas_penilaian_v2 import v1_hidup, v2_hidup  # noqa: F401

KINI = "2026-11-24T01:55:00"
AKUN_ANAK_BETA = ("anak-beta", SANDI_ANAK)
LABEL_TERLARANG = (
    "Di bawah kelasnya", "Sesuai kelas", "Di atas kelasnya", "Tingkat kesulitan", "Riwayat Kelas", "Mudah", "Sulit",
)


def _halaman_anak(server, sesi_id: int) -> dict:
    """Beranda, layar tugas, dan halaman orang tua (yang bisa dibaca anak) tempat catatan level dan kemajuan tampil."""
    return {
        "beranda": server.minta("/murid/", auth=AKUN_ANAK_BETA),
        "kirim": server.minta("/murid/tugas/%d/kirim" % sesi_id, auth=AKUN_ANAK_BETA),
        "terkirim": server.minta("/murid/tugas/%d/terkirim" % sesi_id, auth=AKUN_ANAK_BETA),
        "orang-tua": server.minta("/murid/orang-tua", auth=AKUN_ANAK_BETA),
        "orang-tua/peta": server.minta("/murid/orang-tua/peta", auth=AKUN_ANAK_BETA),
    }


HALAMAN_TUGAS = ("beranda", "kirim", "terkirim")


def test_tugas_sulit_tidak_membocorkan_label_atau_tingkat_ke_anak(server, tugas, jam, v2_hidup, monkeypatch):
    # Arrange: anak P4 diberi tugas Sulit (level P5) lewat Buat tugas v2; halaman orang tua butuh sakelar pendaftaran
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    monkeypatch.setenv("PAKET_BELAJAR", "1")
    jam.nilai = KINI
    beta = tugas["beta"]
    topik = topik_dengan("P5")
    set_tingkat(server, beta, "P4")
    token = token_buat(server)
    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + tugas["ord_beta"], "topik": topik,
                                              "jumlah": "5", "kesulitan": "sulit"})
    assert kode == 200 and "Tugas berhasil dibuat." in isi
    sesi_id = sesi_anak(server, beta)[-1][0]
    assert [level for _id, level in sesi_anak(server, beta)] == ["P5"]
    _tandai_selesai(sesi_id)  # layar terkirim memerlukan sesi yang sudah dikirim
    nama_topik = pertemuan.label_topik(topik)

    # Act
    halaman = _halaman_anak(server, sesi_id)

    # Assert: halaman nyata (200; layar tugas memuat topik), lalu label tidak ada di semua halaman anak
    for nama, (kode_halaman, isi_halaman, _) in halaman.items():
        assert kode_halaman == 200, nama
        if nama in HALAMAN_TUGAS:
            assert nama_topik in isi_halaman, nama
        for label in LABEL_TERLARANG:
            assert label not in isi_halaman, (nama, label)
