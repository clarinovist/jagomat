"""URL GET admin lama (sebelum admin baru F0–F12) tetap dijawab untuk admin.

Daftar diambil dari ``SECTION`` lama di ``e0441c80^:mesin/admin_pages.py`` ditambah rute GET admin yang
sudah ada di ``*_http.py`` pada commit yang sama. Kontraknya (plan implementasi §4 invariant 3): setiap URL
lama menjawab 200 (halaman baru) atau 303 ke rute admin yang hidup, tidak pernah 404 baru atau 500.

503 hanya sah bila sebabnya "skema/layanan belum dipasang" (fixture ini tidak menjalankan migrasi jadwal);
badan galatnya harus menyebut sebab itu. Rute POST-only (mis. ``/admin/kelas/kode-anak``,
``/admin/layanan/dukungan``, ``/admin/lembaga/buat``) tidak termasuk karena bukan URL GET.

Data SINTETIS lewat fixture transfer yang sudah dipakai tes admin lain; tidak ada DB nyata.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest

import admin_store
import database
import kelas_berkas
import kelas_kit
import kurikulum_cp
import kurikulum_katalog
import pengaturan_les
import pesanan
import schema_kelas
from admin_transfer_kit import id_bukti_terakhir, login_admin, minta_admin, order_menunggu
from bukti_kit import JPEG
from cek_http_kit import AKUN_A, id_akun
from pesanan_transfer_http_kit import jam, keluarga, server, tertutup, transfer  # noqa: F401

# URL tanpa parameter: daftar, pengaturan, halaman baca-saja.
URL_LAMA = (
    # SECTION lama e0441c80^ (fragmen ``#`` tidak dikirim ke server, jadi jalurnya sama).
    "/admin",
    "/admin?section=perhatian",
    "/admin/pembayaran",
    "/admin/pesanan",
    "/admin/sakelar",
    "/admin/langganan",
    "/admin/kelas",
    "/admin/kelas/private",
    "/admin/cek-topik",
    "/admin/kurikulum",
    "/admin?section=keluarga",
    "/admin?section=guru",
    "/admin?section=siswa",
    "/admin/lembaga",
    "/admin/pemakaian",
    "/admin/profil-guru",
    "/admin/riset",
    "/admin?section=riwayat",
    "/admin?section=langganan",
    "/admin?section=kpi",
    "/admin/ai",
    # Rute GET lain yang sudah ada di *_http.py e0441c80^.
    "/admin?section=operasional",
    "/admin/harga",
    "/admin/honor",
    "/admin/honor/csv",
    "/admin/jadwal/jurnal",
    "/admin/jadwal/kapasitas",
    "/admin/jadwal/pengganti",
    "/admin/jadwal/tetap",
    "/admin/kelas/penempatan-murid",
    "/admin/kelas/penempatan-murid?asal=admin",
    "/admin/kelas/pengaturan-les",
    "/admin/kelas/pesan-wa",
    "/admin/kelas/ruang-guru",
    "/admin/kurikulum/cp-detail",
    "/admin/metrik",
    "/admin/pesanan?status=menunggu",
    "/admin/pesanan/rekening",
    "/admin/profil-guru/",
    "/admin/riset/matriks",
    "/admin/sakelar?dukungan=tersimpan",
    "/admin?section=riwayat&sumber=guru",
    "/admin/bulk/pilih?peran=murid",
    "/admin/bulk/templat",
    # Halaman kurikulum yang butuh parameter katalog sah (nilainya sintetis dari katalog yang sama).
    "/admin/kurikulum/buat?kelas=1&bab=1",
    "/admin/kurikulum/cetakan?kelas=1&bab=1",
    "/admin/kurikulum/cetakan/baru?kelas=1&bab=1",
    "/admin/kurikulum/cp?grup=%s" % "/".join(next(iter(kurikulum_cp.CP_PER_GRUP))),
    "/admin/kurikulum/label?topik=%s" % next(iter(kurikulum_katalog.label_awam())),
)

# Rute GET lama yang butuh id nyata dari data sintetis fixture: (pola, kunci nilai).
URL_LAMA_BERID = (
    ("/admin?section=siswa&id={siswa}", "siswa"),                 # detail Anak & orang tua
    ("/admin?section=siswa&id={siswa}&tab=orang_tua", "siswa"),   # tab Orang tua (F4)
    ("/admin?section=guru&id={guru}", "guru"),                    # detail Guru (F5)
    ("/admin/jadwal/tetap/{guru}", "guru"),                       # detail jadwal tetap satu guru
    ("/admin/tinjau?aksi=account_password_reset&id={guru}", "guru"),
    ("/admin/pesanan/order?id={order}", "order"),
    ("/admin/pesanan/verifikasi?order={order}", "order"),
    ("/admin/kelas/verifikasi?order={order_kelas}", "order_kelas"),
    ("/admin/pesanan/bukti?id={bukti}", "bukti"),
    ("/admin/kelas/bukti?id={bukti_kelas}", "bukti_kelas"),
)


def _kelas_sintetis(server):
    """Order Paket Belajar + tagihan + bukti (berkas dan baris) untuk rute detail verifikasi lama."""
    nama = kelas_kit.berkas(1)
    folder = Path(server.folder) / kelas_berkas.SUBFOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / nama).write_bytes(JPEG)
    schema_kelas.migrasikan(admin_store.BAWAAN)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        order_id = kelas_kit.sisip_order(kon)
        kelas_kit.sisip_tagihan(kon, order_id)
        bukti_id = kelas_kit.sisip_bukti(kon, order_id, ukuran=len(JPEG),
                                        sha256=hashlib.sha256(JPEG).hexdigest())
        kon.commit()
    return order_id, bukti_id


def _lokasi(tajuk) -> str:
    return str(tajuk.get("Location", "")).split("#", 1)[0]


def _sebab_boleh_503(isi: str) -> bool:
    """503 hanya sah untuk skema/layanan yang belum dipasang di fixture, bukan galat lain."""
    return any(frasa in isi for frasa in (
        "belum siap", "belum dipasang", "belum bisa dibaca di server", "belum bisa disiapkan",
    ))


def _periksa(transfer, admin, jalur: str) -> None:
    kode, isi, tajuk = minta_admin(transfer, jalur, admin)
    assert kode != 404, jalur
    assert kode != 500, (jalur, isi[:300])
    assert kode in (200, 303, 503), (jalur, kode)
    if kode == 200:
        assert isi, jalur
    elif kode == 303:
        tujuan = _lokasi(tajuk)
        assert tujuan.startswith("/admin"), (jalur, tujuan)
        kode2, isi2, tajuk2 = minta_admin(transfer, tujuan, admin)
        assert kode2 in (200, 303), (jalur, tujuan, kode2, isi2[:200])
        if kode2 == 303:
            tujuan2 = _lokasi(tajuk2)
            assert tujuan2.startswith("/admin"), (jalur, tujuan, tujuan2)
            assert minta_admin(transfer, tujuan2, admin)[0] in (200, 303, 503), (jalur, tujuan2)
    else:
        assert _sebab_boleh_503(isi), (jalur, isi[:300])


@pytest.fixture()
def admin(transfer):
    return login_admin(transfer)


@pytest.fixture()
def sakelar_fitur(transfer):
    """Nyalakan sakelar yang SUDAH ada (honor, izin guru, tawaran pengganti) supaya URL lamanya menjawab."""
    with sqlite3.connect(database.BAWAAN) as kon:
        pengaturan_les.simpan(kon, {"honor_guru_aktif": "1", "izin_guru_aktif": "1", "pengganti_tawar_aktif": "1"},
                              oleh="admin_sintetis", kini="2026-12-02 10.00.00")
    return transfer


@pytest.mark.parametrize("jalur", URL_LAMA)
def test_url_admin_lama_tanpa_parameter_tetap_dijawab(sakelar_fitur, admin, jalur):
    _periksa(sakelar_fitur, admin, jalur)


def test_url_admin_lama_berid_tetap_dijawab(sakelar_fitur):
    """Detail anak, guru, jadwal tetap, order, bukti, dan tinjauan memakai id sintetis yang sah."""
    admin = login_admin(sakelar_fitur)
    order_id = order_menunggu(sakelar_fitur)
    bukti_id = id_bukti_terakhir(order_id)
    order_kelas, bukti_kelas = _kelas_sintetis(sakelar_fitur)
    guru_id = id_akun(AKUN_A)
    siswa_id = int(sakelar_fitur.anak_a)
    nilai = {"siswa": siswa_id, "guru": guru_id, "order": order_id, "bukti": bukti_id,
             "order_kelas": order_kelas, "bukti_kelas": bukti_kelas}
    for pola, kunci in URL_LAMA_BERID:
        _periksa(sakelar_fitur, admin, pola.format(**{kunci: nilai[kunci]}))


def test_detail_guru_jadi_rumah_form_ruang_kelas_tanpa_tautan_mati(sakelar_fitur):
    """F13: halaman lama /admin/kelas/ruang-guru sudah pindah ke detail Guru; tinggal form POST-nya di sana."""
    admin = login_admin(sakelar_fitur)
    jalur = "/admin?section=guru&id=%s" % id_akun(AKUN_A)
    kode, isi, _tajuk = minta_admin(sakelar_fitur, jalur, admin)
    assert kode == 200
    assert 'action="/admin/kelas/ruang-guru"' in isi
    assert 'href="/admin/kelas/ruang-guru"' not in isi


def test_rute_admin_tak_dikenal_tetap_404_bukan_500(transfer, admin):
    kode, isi, _tajuk = minta_admin(transfer, "/admin/tidak-dikenal-uji", admin)
    assert kode == 404 and "tidak" in isi.lower()
