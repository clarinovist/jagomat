"""Kolom Oleh / Pelaku / Akun di panel admin memakai nama login, bukan id akun (`akun_` + 32 hex).

Renderer dites dengan peta nama yang dikirim pemanggil (sintetis). Lapis HTTP kecil dites dengan
`nama_akun.peta` dipalsukan, jadi sandi.json asli tidak pernah dibaca. Data SINTETIS.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_harga_baca as baca  # noqa: E402
import admin_harga_pages as harga_ui  # noqa: E402
import admin_kurikulum_cetakan_pages as cetakan_ui  # noqa: E402
import admin_kurikulum_cp_pages as cp_ui  # noqa: E402
import admin_kurikulum_label_pages as label_ui  # noqa: E402
import admin_rekening_http as rekening_http  # noqa: E402
import admin_rekening_pages as rekening_ui  # noqa: E402
import cetakan_pola as pola  # noqa: E402
import cetakan_store as store  # noqa: E402
import harga  # noqa: E402
import kurikulum_override as ko  # noqa: E402
import nama_akun  # noqa: E402
import wa_antrean_admin_http as wa_http  # noqa: E402

ID_ADMIN = "akun_" + "a" * 32
ID_HAPUS = "akun_" + "b" * 32
ID_AMP = "akun_" + "c" * 32
NAMA_ADMIN = "admin-contoh"
NAMA_AMP = "admin&contoh"
PETA = {ID_ADMIN: NAMA_ADMIN, ID_AMP: NAMA_AMP}
TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
KEADAAN = {"status": rekening_ui.KEADAAN_TERISI, "nama_bank": "Bank Contoh", "nomor": "1234567890",
           "atas_nama": "Jagomat Contoh", "revisi": 2, "diperbarui": "2026-11-25T08:00:00", "actor": ID_ADMIN}


def _tanpa_id(isi: str, id_akun: str) -> None:
    """Id akun mentah (dengan awalan dan 32 hex-nya) tidak boleh muncul di HTML."""
    assert id_akun not in isi
    assert id_akun[len("akun_"):] not in isi


def _tampilan_riwayat(oleh: str) -> baca.Tampilan:
    produk = (baca.BarisProduk("private", "Private", 640_000, True, "", 591_000),)
    riwayat = (harga.RiwayatHarga(1, "private", 640_000, 650_000, oleh, "2026-11-25T08:00:00"),)
    return baca.Tampilan(terpasang=True, produk=produk, riwayat=riwayat, harian=())


def _tokens_harga():
    return {"private": TOKEN}


def test_riwayat_harga_menampilkan_nama_pelaku_bukan_id():
    isi = harga_ui.halaman(_tampilan_riwayat(ID_ADMIN), _tokens_harga(), None, peta_nama=PETA)

    assert NAMA_ADMIN in isi
    _tanpa_id(isi, ID_ADMIN)


def test_riwayat_harga_nama_ter_escape_sekali_dan_akun_terhapus_ditandai():
    isi_amp = harga_ui.halaman(_tampilan_riwayat(ID_AMP), _tokens_harga(), None, peta_nama=PETA)
    isi_hapus = harga_ui.halaman(_tampilan_riwayat(ID_HAPUS), _tokens_harga(), None, peta_nama=PETA)

    assert "admin&amp;contoh" in isi_amp and "&amp;amp;" not in isi_amp
    assert "Akun terhapus (akun_bbbbbbbb)" in isi_hapus
    _tanpa_id(isi_hapus, ID_HAPUS)


def test_renderer_harga_tanpa_peta_tidak_membaca_akun_dan_tak_menampilkan_id(monkeypatch):
    def peta_dilarang():
        raise AssertionError("renderer pure tidak boleh memuat peta akun sendiri")

    monkeypatch.setattr(nama_akun, "peta", peta_dilarang)
    isi = harga_ui.halaman(_tampilan_riwayat(ID_ADMIN), _tokens_harga(), None)

    _tanpa_id(isi, ID_ADMIN)


def test_tab_terkirim_wa_menampilkan_nama_pelaku_bukan_id():
    terkirim = [{"momen": "tagihan", "nama": "Anak Satu", "ditandai": "2026-12-18T01:00:00", "oleh": ID_ADMIN}]
    isi = wa_http.halaman([], {}, tab="terkirim", terkirim=terkirim, peta_nama=PETA)

    assert NAMA_ADMIN in isi
    _tanpa_id(isi, ID_ADMIN)


def test_info_revisi_rekening_menampilkan_nama_pelaku_utuh():
    isi = rekening_ui.kartu_ubah(KEADAAN, TOKEN, peta_nama=PETA)

    assert "oleh %s." % NAMA_ADMIN in isi
    _tanpa_id(isi, ID_ADMIN)


def test_kartu_rekening_baca_saja_memakai_nama_ter_escape():
    isi = rekening_ui.kartu_harga_baca({**KEADAAN, "actor": ID_AMP}, sakelar_aktif=False, peta_nama=PETA)

    assert "oleh admin&amp;contoh." in isi


def test_kartu_harga_baca_http_memuat_peta_sekali_per_halaman(monkeypatch):
    panggilan = []

    def peta_sekali():
        panggilan.append(1)
        return PETA

    monkeypatch.setattr(nama_akun, "peta", peta_sekali)
    monkeypatch.setattr(rekening_http, "_keadaan", lambda path: KEADAAN)
    monkeypatch.setattr(rekening_http.h, "_path_admin", lambda: "berkas-sintetis")
    monkeypatch.setattr(rekening_http.gerbang, "transfer_aktif", lambda: False)
    isi = rekening_http.bagian_harga_baca()

    assert NAMA_ADMIN in isi and len(panggilan) == 1
    _tanpa_id(isi, ID_ADMIN)


ITEM_LABEL = ko.ItemLabel("topik-contoh", "Label efektif", "Label bawaan", "kode", 1, None)


def test_riwayat_label_kurikulum_menampilkan_nama_pelaku_tanpa_kode():
    riwayat = (ko.RiwayatLabel(1, "2026-11-25 08:00", ID_ADMIN, "Lama", "Baru"),)
    isi = label_ui.halaman_edit(ITEM_LABEL, nama_resmi="Topik contoh", riwayat=riwayat,
                                token_ubah=None, token_kembalikan=None, peta_nama=PETA)

    assert "· %s</p>" % NAMA_ADMIN in isi
    _tanpa_id(isi, ID_ADMIN)


ITEM_CP = ko.ItemCP("topik-contoh", "grup-contoh", (), (), "kode", 1, None)


def test_riwayat_cp_kurikulum_menampilkan_nama_pelaku_tanpa_kode():
    riwayat = (ko.RiwayatCP(1, "2026-11-25 08:00", ID_AMP, (), ()),)
    isi = cp_ui.halaman_edit(ITEM_CP, nama_topik="Topik", nama_grup="Grup", pola=("p1",), riwayat=riwayat,
                             token_ubah=None, token_kembalikan=None, peta_nama=PETA)

    assert "· admin&amp;contoh</p>" in isi
    assert "<code>admin&amp;contoh</code>" not in isi
    _tanpa_id(isi, ID_AMP)


def _periksa_cetakan(riwayat, peta_nama):
    c = pola.Cetakan(3, 1, "Judul contoh", "Teks {a} contoh", (("a", 1, 9),), False, ("contoh",), "a",
                     "Pembahasan {kunci}")
    item = store.ItemCetakan(1, 3, 1, "aktif", "ai", c, 1, "2026-11-20", "2026-11-20")
    soal = pola.SoalCetakan("Soal contoh", "7", "Pembahasan contoh", {"a": 7}, "t")
    hasil = pola.HasilKelayakan(False, ("alasan contoh",), 3, (soal,))
    return cetakan_ui.halaman_periksa(item, contoh=(soal,), kelayakan=hasil, riwayat=riwayat, tokens=None,
                                      peta_nama=peta_nama)


def test_riwayat_cetakan_menampilkan_nama_pelaku_bukan_id():
    riwayat = (store.RiwayatCetakan(1, "buat", "2026-11-20", ID_ADMIN, None, "{}"),)
    isi = _periksa_cetakan(riwayat, PETA)

    assert "· %s" % NAMA_ADMIN in isi
    _tanpa_id(isi, ID_ADMIN)


def test_riwayat_cetakan_tanpa_peta_tidak_membaca_akun_dan_tak_menampilkan_id(monkeypatch):
    def peta_dilarang():
        raise AssertionError("renderer pure tidak boleh memuat peta akun sendiri")

    monkeypatch.setattr(nama_akun, "peta", peta_dilarang)
    riwayat = (store.RiwayatCetakan(1, "buat", "2026-11-20", ID_AMP, None, "{}"),)
    isi = _periksa_cetakan(riwayat, None)

    _tanpa_id(isi, ID_AMP)
