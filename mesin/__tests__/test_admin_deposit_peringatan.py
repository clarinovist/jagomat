"""Detail tagihan Peta: peringatan refund bila deposit-nya dipotongkan di tagihan kelas terbuka (P7, 24 Des 2026).

Hanya baca dan tidak memblokir. Data sintetis.
"""
from __future__ import annotations

import admin_pesanan_detail_pages as dui
import admin_store
import kelas_rincian
import pesanan
from admin_pesanan_kit import login_admin, minta_admin
from bukti_kit import JPEG
from kelas_http_kit import (AWAL, bukti_terakhir, buat_dan_unggah, buat_murid, jam, kidup, kmati,  # noqa: F401
                            peta_lunas_untuk, server)
from kelas_kit import (ADMIN, KINI, SESUDAH_JENDELA, db_kelas, kon_kelas, peta_lunas, setuju, tagih,  # noqa: F401
                       unggah)
from purna_kit import kon  # noqa: F401
from purna_kit import db  # noqa: F401

DETAIL = "/admin/pesanan/order?id=%s"
TAGIHAN = "/admin/pesanan/tagihan?kode=%s"


def _halaman(server_, cookie, jalur):
    kode, isi, _ = minta_admin(server_, jalur, cookie)
    assert kode == 200, (jalur, kode)
    return isi


def _ada_peringatan(isi: str) -> bool:
    return dui.COPY_PERINGATAN_DEPOSIT in isi


def test_peringatan_tampil_hanya_bila_deposit_dipotongkan_di_tagihan_terbuka(kidup):
    admin = login_admin(kidup)
    murid = buat_murid(kidup, "murid-a", "Anak Alfa")
    peta = peta_lunas_untuk(murid)
    for jalur in (DETAIL % peta, TAGIHAN % peta):                # belum ada tagihan kelas
        isi = _halaman(kidup, admin, jalur)
        assert "admin-zona-bahaya" in isi and not _ada_peringatan(isi), jalur
    buat_dan_unggah(kidup, murid, "mini", JPEG)
    for jalur in (DETAIL % peta, TAGIHAN % peta):
        isi = _halaman(kidup, admin, jalur)
        zona = isi.split('class="admin-kartu admin-zona-bahaya"', 1)[1].split("</section>", 1)[0]
        assert _ada_peringatan(zona), jalur
        assert 'name="catatan_kode"' in zona, jalur              # tidak memblokir: form refund tetap ada


def test_tagihan_kedaluwarsa_tanpa_bukti_tidak_memicu_peringatan(kidup, jam):
    admin = login_admin(kidup)
    murid = buat_murid(kidup, "murid-a", "Anak Alfa")
    peta = peta_lunas_untuk(murid)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as koneksi:
        tagih(koneksi, murid.siswa_id, "mini", akun=murid.id_akun, sekarang=AWAL)
    assert _ada_peringatan(_halaman(kidup, admin, DETAIL % peta))
    jam.maju_jam(80)
    assert not _ada_peringatan(_halaman(kidup, admin, DETAIL % peta))


# --- pembaca domain --------------------------------------------------------------------------------

def test_pembaca_hanya_menghitung_tagihan_terbuka_yang_memegang_deposit_itu(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    lain = peta_lunas(kon_kelas, 2)
    dipegang = kelas_rincian.deposit_dipotongkan_terbuka
    assert dipegang(kon_kelas, peta, KINI) is False
    tagihan = tagih(kon_kelas, 1, "mini")
    assert dipegang(kon_kelas, peta, KINI) is True
    assert dipegang(kon_kelas, lain, KINI) is False
    assert dipegang(kon_kelas, peta, SESUDAH_JENDELA) is False
    bukti = unggah(kon_kelas, 1, "mini", 1)["bukti_id"]
    assert dipegang(kon_kelas, peta, SESUDAH_JENDELA) is True            # menunggu verifikasi tidak kedaluwarsa
    setuju(kon_kelas, tagihan, bukti, admin=ADMIN)
    assert dipegang(kon_kelas, peta, KINI) is False


def test_pembaca_tanpa_skema_kelas_tidak_memperingatkan(kon):
    assert kelas_rincian.deposit_dipotongkan_terbuka(kon, "ord_" + "a" * 32, KINI) is False
