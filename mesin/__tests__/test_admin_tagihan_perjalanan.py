"""Detail tagihan ikut mockup (8 Des 2026): Perjalanan, catatan kedaluwarsa, dan tombol Buka. Data SINTETIS."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pembayaran_semua as semua  # noqa: E402
import admin_tagihan_baca as tagihan_baca  # noqa: E402
import admin_tagihan_pages as tagihan_ui  # noqa: E402

DIBUAT = "2026-11-25T08:00:00"
BATAS = "2026-11-28T08:00:00"
KODE = "ord_" + "0" * 32


def _judul(langkah):
    return [baris["judul"] for baris in langkah]


def _halaman(status, tab=tagihan_ui.TAB_RINGKASAN):
    return tagihan_ui.halaman(kode=KODE, nama_anak="Anak Sintetis", siswa_id=7, status=status, label_status="Sintetis",
                              pasangan_ringkasan=(("Produk", "Peta Kemampuan"),), daftar_bukti=(), langkah=(), tab=tab)


def test_tagihan_dibuat_menyebut_batas_bayar_72_jam():
    langkah = tagihan_baca._langkah(DIBUAT, (), (), None, semua.S_MENUNGGU)
    assert langkah[0] == {"judul": "Tagihan dibuat", "keterangan": "batas bayar 72 jam", "waktu": DIBUAT, "nada": ""}


def test_pengembalian_dana_tanpa_waktu_tampil_paling_akhir():
    langkah = tagihan_baca._langkah(DIBUAT, (), (), None, semua.S_LUNAS, refund=True)
    assert _judul(langkah) == ["Tagihan dibuat", "Pengembalian dana dicatat"]


def test_menunggu_keputusan_dan_menunggu_bayar_abu_di_ujung():
    menunggu = tagihan_baca._langkah(DIBUAT, (), (), None, semua.S_MENUNGGU)
    bayar = tagihan_baca._langkah(DIBUAT, (), (), BATAS, semua.S_BELUM_BAYAR)
    assert menunggu[-1] == {"judul": "Menunggu keputusan admin", "keterangan": "", "waktu": None, "nada": "abu"}
    assert bayar[-1] == {"judul": "Menunggu pembayaran", "keterangan": "batas bayar", "waktu": BATAS, "nada": "abu"}


def test_bukti_bernomor_disetujui_dan_kedaluwarsa_memakai_copy_mockup():
    bukti = ({"nomor": 1, "waktu": "2026-11-25T09:00:00"},)
    setuju = ({"keputusan": "setuju", "alasan": "", "dibuat": "2026-11-26T08:00:00"},)
    lunas = tagihan_baca._langkah(DIBUAT, bukti, setuju, None, semua.S_LUNAS)
    assert _judul(lunas) == ["Tagihan dibuat", "Bukti 1 diunggah", "Disetujui admin"]
    assert lunas[-1]["keterangan"] == "paket aktif"
    kedaluwarsa = tagihan_baca._langkah(DIBUAT, (), (), BATAS, semua.S_KEDALUWARSA)
    assert kedaluwarsa[-1] == {"judul": "Kedaluwarsa", "keterangan": "lewat 72 jam tanpa bukti", "waktu": BATAS,
                               "nada": "merah"}


def test_bukti_kosong_memakai_copy_mockup():
    assert "Belum ada bukti diunggah." in tagihan_ui.bukti(())


def test_buka_bukti_memakai_tombol_kecil_dan_tab_baru():
    bukti = ({"nomor": 1, "waktu": DIBUAT, "mime": "image/jpeg", "ukuran": 2048, "keadaan": "menunggu",
              "jalur": "/admin/pesanan/bukti?id=1"},)
    isi = tagihan_ui.bukti(bukti)
    assert ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/pesanan/bukti?id=1" '
            'target="_blank" rel="noopener noreferrer">Buka</a>') in isi


def test_catatan_kedaluwarsa_hanya_di_ringkasan_tagihan_kedaluwarsa():
    assert "Lewat batas bayar 72 jam tanpa bukti." in _halaman(semua.S_KEDALUWARSA)
    assert "Lewat batas bayar" not in _halaman(semua.S_MENUNGGU)
    assert "Lewat batas bayar" not in _halaman(semua.S_KEDALUWARSA, tab=tagihan_ui.TAB_BUKTI)
