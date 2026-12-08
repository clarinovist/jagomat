"""Keadaan jarang Peta Kemampuan di permukaan murid memakai susunan Pembayaran bersama, bukan halaman status lama.

Keadaan: kedaluwarsa (dengan/tanpa buka waktu bayar baru, bukti ditolak lalu habis), perlu diperiksa, refund, dan
lunas yang laporannya belum terbit. Renderer diuji dengan tampilan sintetis; jalur kedaluwarsa -> buka waktu bayar
baru diuji lewat HTTP nyata (token dari halaman, efek dari ledger). Data sintetis saja.
"""
from __future__ import annotations

import re

import pembayaran_pages as byr
import pesanan_dasar as d
import pesanan_pembayaran as pp
import pesanan_transfer_pages as trf
from pesanan_http_kit import jam, ledger, keluarga, minta_mentah, server, teks_tampak, tertutup  # noqa: F401,E501
from pesanan_murid_kit import M, NAMA_ANAK_A, buat_murid, sakelar_hidup  # noqa: F401
from pesanan_permukaan import RUTE_MURID
from pesanan_transfer_http_kit import kirim, transfer  # noqa: F401
from pesanan_transfer_tampil import TampilanTransfer

ULANG = RUTE_MURID.ulang_transfer
TOKEN = re.compile(r'action="%s"><input type="hidden" name="token" value="([^"]+)"' % re.escape(ULANG))
HALAMAN_LAMA = 'class="funnel-catatan-st"'    # penanda kartu/catatan halaman status lama


def _tampil(status, **kw):
    dasar = dict(status=status, nominal=49123, kedaluwarsa="2026-12-01T02:00:00", alasan_tolak=None,
                 jumlah_bukti=0, boleh_tagihan=False, boleh_unggah=False)
    dasar.update(kw)
    return TampilanTransfer(**dasar)


def _token_untuk(aksi):
    return "tok-" + aksi


def _isi(tampil, **kw):
    p = pp.pembayaran_akhir(tampil, _token_untuk, RUTE_MURID, "Anak Sintetis", "Kelas 4", "JM-AAA-111", **kw)
    return None if p is None else byr.isi(p)


def test_kedaluwarsa_boleh_ulang_satu_tombol_ke_rute_ulang_transfer_dengan_token_aksi_transfer():
    isi = _isi(_tampil(d.STATUS_KEDALUWARSA, boleh_ulang=True))
    assert isi.count("<form") == 1 and 'action="%s"' % ULANG in isi
    assert 'value="tok-%s"' % trf.AKSI_ULANG in isi            # token aksi transfer, bukan aksi Midtrans
    assert trf.COPY_TOMBOL_ULANG in isi and pp.COPY_LABEL_KEDALUWARSA in isi
    assert "jangan memakai nominal sebelumnya" in teks_tampak(isi)
    assert "49.123" not in isi                                   # nominal lama tidak ditampilkan lagi


def test_kedaluwarsa_tanpa_ulang_tanpa_form_dan_arahkan_ke_tim():
    isi = _isi(_tampil(d.STATUS_KEDALUWARSA))
    assert "<form" not in isi and ULANG not in isi
    assert pp.COPY_KEDALUWARSA in isi and "Hubungi tim" in isi


def test_bukti_ditolak_lalu_habis_alasan_tetap_tampil_dengan_atau_tanpa_ulang():
    for boleh in (True, False):
        isi = _isi(_tampil(d.STATUS_KEDALUWARSA, ditolak_lewat=True, alasan_tolak="Nominal <tidak> cocok",
                           boleh_ulang=boleh))
        assert pp.COPY_LABEL_DITOLAK_LEWAT in isi
        assert "Nominal &lt;tidak&gt; cocok" in isi           # alasan di-escape
        assert ('action="%s"' % ULANG in isi) is boleh


def test_perlu_diperiksa_tanpa_janji_kabar_whatsapp_dan_tanpa_form():
    isi = _isi(_tampil(d.STATUS_PERLU_DIPERIKSA))
    assert pp.COPY_DIPERIKSA in isi and "WhatsApp" not in isi and "<form" not in isi


def test_refund_tidak_menyebut_tidak_dapat_dikembalikan():
    isi = _isi(_tampil(d.STATUS_DIREFUND))
    assert pp.COPY_REFUND in isi and "<form" not in isi
    assert "tidak dapat dikembalikan" not in teks_tampak(isi).lower()


def test_lunas_belum_terbit_bukan_klaim_terbit_dan_tanpa_tautan_laporan():
    isi = _isi(_tampil(d.STATUS_SUDAH_DIBAYAR))
    assert pp.COPY_DITERIMA_JUDUL in isi and pp.COPY_DITERIMA_SUB in isi
    assert "sudah terbit" not in isi and pp.COPY_TOMBOL_LAPORAN not in isi
    assert _isi(_tampil(d.STATUS_SUDAH_DIBAYAR), laporan_terbit=True) is None   # layar lunas terbit tetap terpisah


def test_status_yang_masih_dibayar_bukan_urusan_pembayaran_akhir():
    for status in (d.STATUS_BELUM_BAYAR, d.STATUS_MENUNGGU_VERIFIKASI, d.STATUS_DITOLAK):
        assert _isi(_tampil(status)) is None


def test_selesai_kelas_tanpa_form_tetap_tanpa_tombol():
    p = byr.Pembayaran(produk="Kelas", tahap=byr.TAHAP_SELESAI, info=("koral", "Habis."), label_selesai="Kedaluwarsa")
    assert "<form" not in byr.isi(p)


# --- HTTP: kedaluwarsa -> buka waktu bayar baru dari halaman baru --------------------------------------------------

def _jumlah_jendela():
    with ledger() as kon:
        return kon.execute("SELECT COUNT(*) FROM pesanan_jendela").fetchone()[0]


def test_murid_kedaluwarsa_halaman_baru_lalu_tombol_ulang_membuka_jendela_baru(transfer, sakelar_hidup, jam):
    murid = buat_murid(transfer, "murid-a", NAMA_ANAK_A)
    assert kirim(transfer, M + "/pesan", murid.akun, aksi="pesan")[0] == 303
    assert kirim(transfer, M + "/tagihan", murid.akun, aksi="tagihan")[0] == 303
    jam.maju_jam(d.KEDALUWARSA_JAM + 1)
    kode, isi, _t = minta_mentah(transfer, M, murid.akun)
    assert kode == 200 and 'class="lg-isi"' in isi and HALAMAN_LAMA not in isi
    assert pp.COPY_LABEL_KEDALUWARSA in isi and isi.count(ULANG) == 1
    tok = TOKEN.search(isi).group(1)
    sebelum = _jumlah_jendela()
    kode, _isi_post, tajuk = minta_mentah(transfer, ULANG, murid.akun, {"token": tok})
    assert kode == 303 and _jumlah_jendela() == sebelum + 1
    kode, isi, _t = minta_mentah(transfer, M, murid.akun)
    assert kode == 200 and pp.COPY_LABEL_KEDALUWARSA not in isi and ULANG not in isi
    assert pp.COPY_TOMBOL_TAGIHAN in isi or trf.COPY_TOMBOL_UNGGAH in isi or "Nominal persis" in isi
