"""Riwayat admin gabungan: satu daftar, chip Jenis, pengalihan tab lama, saringan, batas, galat, dan keamanan.

Semua data sintetis; jurnal/jadwal/sakelar diarahkan ke berkas tmp_path, dan pembaca batch/AI diganti palsu
bila perlu. Tidak ada kontak orang tua, nominal bukti per anak, sandi, atau token yang dipakai pembaca.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote_plus
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_riwayat_gabungan as G  # noqa: E402
import admin_riwayat_pages as H  # noqa: E402
import ai_service  # noqa: E402
import feature_switch  # noqa: E402
import guru_jadwal_tetap_dasar  # noqa: E402
import guru_status_jurnal  # noqa: E402
from admin_transfer_kit import TAK_ADA, login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_A, minta_mentah  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    keluarga, jam, server, tertutup, transfer,
)

RUTE_RIWAYAT = "/admin?section=riwayat"


@pytest.fixture(autouse=True)
def _berkas_sumber_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(guru_status_jurnal.ENV_BERKAS_DB, str(tmp_path / "guru.db"))
    monkeypatch.setenv(guru_jadwal_tetap_dasar.ENV_DB, str(tmp_path / "jadwal.db"))
    monkeypatch.setenv(feature_switch.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))


def _waktu(bulan, hari, jam, menit):
    """Waktu UTC sintetis; jam WIB = jam UTC + 7."""
    return int(datetime(2026, bulan, hari, jam, menit, tzinfo=timezone.utc).timestamp())


def _sintetis(monkeypatch):
    """Delapan sumber palsu dengan waktu sengaja tidak urut menurut urutan pembacaan."""
    Contoh = G.EntriGabungan
    data = {
        "baca_akun": (Contoh(_waktu(11, 30, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh"),),
        "baca_sakelar": (Contoh(_waktu(12, 1, 14, 50), "Sakelar", '"Panel Guru baru" dinyalakan', "admin-contoh"),),
        "baca_harga": (Contoh(_waktu(12, 1, 3, 5), "Harga", "Harga Mini Class Rp250.000 → Rp300.000", "admin-contoh"),),
        "baca_bukti": (Contoh(_waktu(12, 2, 1, 12), "Pembayaran", "Bukti transfer disetujui", "admin-contoh"),
                       Contoh(_waktu(11, 29, 3, 5), "Pembayaran", "Bukti Latihan Harian ditolak", "admin-contoh")),
        "baca_guru": (Contoh(_waktu(11, 29, 10, 5), G.JENIS_STATUS_GURU, "Guru dinonaktifkan", "admin-contoh"),),
        "baca_jadwal": (Contoh(_waktu(11, 29, 9, 40), "Jadwal", "Jadwal guru disetujui", "admin-contoh"),),
        "baca_batch": (Contoh(_waktu(12, 1, 9, 0), "Batch", "Buat guru · 3 item", "admin-contoh"),),
        "baca_ai": (Contoh(_waktu(11, 30, 8, 0), "AI", "Tes koneksi AI (Berhasil)", "admin-contoh"),),
    }
    for nama, isi in data.items():
        monkeypatch.setattr(G, nama, lambda *args, isi=isi: isi)
    return data


def test_gabungan_terurut_waktu_dari_delapan_sumber_sintetis(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    hasil = G.kumpulkan()

    # Assert
    assert len(hasil.item) == 9
    assert not hasil.dilewati
    assert [x.waktu for x in hasil.item] == sorted((x.waktu for x in hasil.item), reverse=True)
    assert {x.jenis for x in hasil.item} == set(G.JENIS)
    assert hasil.item[0].tindakan == "Bukti transfer disetujui"
    assert all(isinstance(x, G.EntriGabungan) for x in hasil.item)


def test_saring_jenis_tanggal_pengelola_dan_halaman(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)
    hasil = G.kumpulkan()

    # Act and Assert
    pembayaran = G.saring(hasil, jenis="Pembayaran")
    assert pembayaran.total == 2 and {x.jenis for x in pembayaran.item} == {"Pembayaran"}
    assert G.saring(hasil, jenis="Tidak dikenal").total == 9
    # 1 Des 2026 WIB sampai 2 Des 2026 WIB: bukti transfer, sakelar, batch, dan harga (AI dan akun di luar).
    rentang = G.saring(hasil, mulai="2026-12-01", selesai="2026-12-02")
    assert rentang.total == 4 and all(x.waktu >= _waktu(12, 1, 0, 0) - 7 * 3600 for x in rentang.item)
    assert G.saring(hasil, mulai="2026-12-02", selesai="2026-12-01").total == 9
    assert G.saring(hasil, oleh="admin-CONTOH").total == 9
    assert G.saring(hasil, oleh="orang lain").total == 9  # nilai asing bukan pilihan: diabaikan seperti Jenis asing
    satu = G.saring(hasil, per_halaman=2, halaman=2)
    assert len(satu.item) == 2 and satu.halaman == 2 and satu.jumlah_halaman == 5
    assert G.saring(hasil, halaman=99).halaman == 1


def test_saring_jenis_batch_dan_ai_hanya_entri_jenis_itu(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)
    hasil = G.kumpulkan()

    # Act
    batch = G.saring(hasil, jenis="Batch")
    ai = G.saring(hasil, jenis="AI")

    # Assert
    assert batch.total == 1 and [x.tindakan for x in batch.item] == ["Buat guru · 3 item"]
    assert ai.total == 1 and {x.jenis for x in ai.item} == {"AI"}


def test_batas_per_sumber_diterapkan(monkeypatch):
    # Arrange
    contoh = G.EntriGabungan(_waktu(12, 2, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh")
    monkeypatch.setattr(G, "baca_akun", lambda path, batas: tuple(contoh for _ in range(batas + 25)))
    for nama in ("baca_sakelar", "baca_bukti", "baca_guru", "baca_jadwal", "baca_harga", "baca_ai"):
        monkeypatch.setattr(G, nama, lambda *args: ())
    monkeypatch.setattr(G, "baca_batch", lambda path, batas: ())

    # Act
    hasil = G.kumpulkan(batas_per_sumber=20)

    # Assert
    assert len(hasil.item) == 20
    with pytest.raises(ValueError):
        G.kumpulkan(batas_per_sumber=0)


def test_galat_satu_sumber_dilewati_dan_halaman_tetap_terrender(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    def _rusak(*args):
        raise OSError("jurnal sakelar tidak terbaca")

    monkeypatch.setattr(G, "baca_sakelar", _rusak)

    # Act
    hasil = G.kumpulkan()
    halaman = H.render_riwayat_gabungan(G.saring(hasil), filter_data={})

    # Assert
    assert "Sakelar" in hasil.dilewati
    assert len(hasil.item) == 8
    assert "Sumber tidak terbaca: Sakelar" in halaman
    assert "admin-tabel-kartu" in halaman and "Bukti transfer disetujui" in halaman
    assert "Perubahan lembaga dan aturan honor belum tercatat di riwayat." in halaman


def test_kepala_tabel_gabungan_berupa_th_bukan_repr_tuple(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert '<thead><tr><th scope="col">Waktu</th><th scope="col">Jenis</th>' in halaman
    assert "('<th" not in halaman and "</th>', '" not in halaman


def test_status_guru_yang_jurnalnya_rusak_dilewati_tanpa_menggagalkan_daftar(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    def _rusak(*args):
        raise guru_status_jurnal.GalatJurnal("detail internal")

    monkeypatch.setattr(G, "baca_guru", _rusak)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert "Sumber tidak terbaca: Status guru" in halaman
    assert "detail internal" not in halaman and "Bukti transfer disetujui" in halaman


def test_semua_sumber_gagal_tampil_kartu_galat_riwayat_bukan_tabel(monkeypatch):
    # Arrange
    def _rusak(*args):
        raise OSError("jurnal tidak terbaca")

    for nama in ("baca_akun", "baca_sakelar", "baca_harga", "baca_bukti", "baca_guru", "baca_jadwal",
                 "baca_batch", "baca_ai"):
        monkeypatch.setattr(G, nama, _rusak)

    # Assert
    assert len(G.kumpulkan().dilewati) == H.JUMLAH_SUMBER_RIWAYAT
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert "Riwayat tidak bisa dimuat" in halaman and 'role="alert"' in halaman and "Coba lagi." in halaman
    assert "<table" not in halaman and "Sumber tidak terbaca: Akun" in halaman
    assert "jurnal tidak terbaca" not in halaman


def test_filter_riwayat_memakai_label_dari_dan_sampai(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert '<label>Dari<input type="date" name="mulai"' in halaman
    assert '<label>Sampai<input type="date" name="selesai"' in halaman
    assert "WIB</time>" in halaman


def test_daftar_gabungan_memuat_chip_dan_entri_dari_tiap_jenis(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    for jenis in [j for j in G.JENIS if j in H.jenis_chip_tampil()]:
        assert 'href="/admin?section=riwayat&amp;sumber=gabungan&amp;jenis=%s"' % quote_plus(jenis) in halaman
    for tindakan in ("Bukti transfer disetujui", "Buat guru · 3 item", "Tes koneksi AI (Berhasil)",
                     "Guru dinonaktifkan", "Reset sandi pada akun"):
        assert tindakan in halaman


def test_tampilan_gabungan_tidak_memakai_data_sensitif(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    for rahasia in ("081234567890", "sandi-rahasia", "token-rahasia", "Anak Contoh", "Rp49.321"):
        assert rahasia not in halaman
    assert 'aria-label="Jenis riwayat"' not in halaman
    assert 'aria-label="Jenis catatan"' in halaman
    for jenis in [j for j in G.JENIS if j in H.jenis_chip_tampil()]:
        assert 'jenis=%s' % quote_plus(jenis) in halaman.replace("&amp;", "&")
    sql = " ".join(re.findall(r'"(?:SELECT|INSERT|UPDATE|DELETE)[^"]+"',
                             (Path(G.__file__).parent / "admin_riwayat_gabungan.py").read_text()))
    for kolom in ("telepon", "sandi", "token", "nominal", "alasan"):
        assert kolom not in sql.lower()


def test_escape_tindakan_dan_pengelola_di_daftar(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)
    jahat = G.EntriGabungan(_waktu(12, 2, 1, 12), "Akun", "<script>alert(1)</script>", "<img src=x onerror=1>")
    monkeypatch.setattr(G, "baca_akun", lambda *args: (jahat,))

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert "<script>alert(1)</script>" not in halaman and "&lt;script&gt;alert(1)&lt;/script&gt;" in halaman
    assert "<img src=x onerror=1>" not in halaman and "&lt;img src=x onerror=1&gt;" in halaman


@pytest.mark.parametrize("query, tujuan", [
    ({"sumber": "panel"}, "/admin?section=riwayat&sumber=gabungan&jenis=Akun"),
    ({"sumber": "panel", "actor_id": "akun_a", "aksi": "x", "status": "y", "mulai": "2026-12-01"},
     "/admin?section=riwayat&sumber=gabungan&jenis=Akun&mulai=2026-12-01&oleh=akun_a"),
    ({"aksi": "account_password_reset", "selesai": "2026-12-02"},
     "/admin?section=riwayat&sumber=gabungan&jenis=Akun&selesai=2026-12-02"),
    ({"sumber": "batch"}, "/admin?section=riwayat&sumber=gabungan&jenis=Batch"),
    ({"sumber": "ai", "actor_id": "akun_a"}, "/admin?section=riwayat&sumber=gabungan&jenis=AI&oleh=akun_a"),
    ({"sumber": "guru"}, "/admin?section=riwayat&sumber=gabungan&jenis=Status+guru"),
])
def test_alamat_tab_lama_menunjuk_jenis_yang_setara(query, tujuan):
    # Arrange and Act
    lokasi = G.alamat_lama(query)

    # Assert
    assert lokasi == tujuan


@pytest.mark.parametrize("query", [
    {},
    {"sumber": "gabungan"},
    {"sumber": "batch", "id": "batch_x"},
    {"sumber": "guru", "id": "akun_x"},
    {"sumber": "tidak-dikenal"},
    {"jenis": "AI"},
])
def test_alamat_bukan_tab_lama_tidak_dialihkan(query):
    # Arrange and Act and Assert
    assert G.alamat_lama(query) is None


def test_baca_batch_berhalaman_sampai_batas_dan_memetakan_label(monkeypatch):
    # Arrange
    panggilan = []

    def _batch(batch_id, aksi, jumlah, dibuat):
        return SimpleNamespace(batch_id=batch_id, actor_id="akun_a", aksi=aksi, jumlah_total=jumlah, dibuat=dibuat)

    halaman_palsu = {
        1: SimpleNamespace(item=(_batch("b1", "account_teacher_create", 3, _waktu(12, 2, 1, 0)),
                                 _batch("b2", "account_password_reset", 1, _waktu(12, 1, 1, 0))),
                           jumlah_halaman=2),
        2: SimpleNamespace(item=(_batch("b3", "account_session_revoke", 2, _waktu(11, 30, 1, 0)),),
                           jumlah_halaman=2),
    }

    def _palsu(path, *, halaman, per_halaman, **_):
        panggilan.append(per_halaman)
        return halaman_palsu[halaman]

    monkeypatch.setattr(G.admin_store, "daftar_batch_durable", _palsu)

    # Act
    hasil = G.baca_batch("path-uji", 3)

    # Assert
    assert panggilan == [3, 1]
    assert [x.tindakan for x in hasil] == ["Buat guru · 3 item", "Reset sandi · 1 item", "Cabut sesi · 2 item"]
    assert {x.jenis for x in hasil} == {"Batch"} and hasil[0].oleh == "akun_a"


def test_baca_ai_memetakan_pengelola_kosong_dan_lewati_bila_belum_ada_berkas(monkeypatch, tmp_path):
    # Arrange
    berkas = tmp_path / "ai.db"
    monkeypatch.setattr(ai_service, "path_store", lambda: berkas)
    panggilan = []

    def _palsu(**kwargs):
        panggilan.append(kwargs)
        item = (SimpleNamespace(actor_id=None, aksi="ai_synthetic_test", status="succeeded",
                                dibuat=_waktu(12, 1, 2, 0)),)
        return SimpleNamespace(item=item, jumlah_halaman=1)

    monkeypatch.setattr(ai_service, "riwayat_admin", _palsu)

    # Act and Assert: berkas belum ada = tanpa panggilan dan tanpa galat
    assert G.baca_ai(5) == () and panggilan == []

    berkas.write_bytes(b"")
    hasil = G.baca_ai(5)
    assert len(hasil) == 1 and hasil[0].tindakan.startswith("Tes koneksi AI (")
    assert hasil[0].oleh == "Tidak tercatat" and hasil[0].jenis == "AI"
    assert panggilan == [{"halaman": 1, "per_halaman": 5}]


def test_status_guru_memakai_nama_dari_peta_dan_tanpa_nama_bila_akun_hilang(monkeypatch):
    # Arrange
    entri = (
        SimpleNamespace(pada=_waktu(12, 1, 1, 0), aksi=guru_status_jurnal.AKSI_NONAKTIFKAN,
                        id_akun="akun_a", oleh="admin-contoh"),
        SimpleNamespace(pada=_waktu(12, 1, 2, 0), aksi=guru_status_jurnal.AKSI_AKTIFKAN,
                        id_akun="akun_hilang", oleh="admin-contoh"),
    )
    monkeypatch.setattr(guru_status_jurnal, "daftar", lambda **_: SimpleNamespace(item=entri))

    # Act
    hasil = G.baca_guru(10, {"akun_a": "Budi"})

    # Assert
    assert [x.tindakan for x in hasil] == ["Guru Budi dinonaktifkan", "Guru diaktifkan kembali"]


def test_http_daftar_gabungan_tab_lama_dialihkan_dan_non_admin_404(transfer, monkeypatch):
    # Arrange
    monkeypatch.setattr(G, "baca_akun", lambda path, batas: (
        G.EntriGabungan(_waktu(12, 2, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh"),))
    cookie = login_admin(transfer)

    # Act
    kode, isi, _ = minta_admin(transfer, RUTE_RIWAYAT, cookie)

    # Assert
    assert kode == 200
    for kolom in ("Waktu", "Jenis", "Tindakan", "Oleh"):
        assert 'data-l="%s"' % kolom in isi
    assert "Perubahan lembaga dan aturan honor belum tercatat di riwayat." in isi
    assert 'aria-label="Jenis riwayat"' not in isi
    assert 'href="/admin?section=riwayat&amp;sumber=panel"' not in isi
    kode_saring, isi_saring, _ = minta_admin(transfer, "/admin?section=riwayat&jenis=Harga", cookie)
    assert kode_saring == 200 and 'aria-current="true"' in isi_saring
    for sumber, tujuan in (("panel", "jenis=Akun"), ("batch", "jenis=Batch"), ("ai", "jenis=AI"),
                           ("guru", "jenis=Status+guru")):
        kode_lama, _, tajuk = minta_admin(transfer, RUTE_RIWAYAT + "&sumber=" + sumber, cookie)
        assert kode_lama == 303, sumber
        assert tajuk["Location"].startswith("/admin?section=riwayat&sumber=gabungan&") and tujuan in tajuk["Location"]
        assert minta_admin(transfer, tajuk["Location"], cookie)[0] == 200, sumber
    acuan = minta_mentah(transfer, TAK_ADA, AKUN_A)[0:2]
    dapat = minta_mentah(transfer, RUTE_RIWAYAT, AKUN_A)[0:2]
    assert dapat == acuan == (404, acuan[1])
    assert minta_mentah(transfer, RUTE_RIWAYAT + "&sumber=batch", AKUN_A)[0:2] == acuan


def test_chip_jenis_menampilkan_jumlah_per_jenis_dan_semua(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert 'Pembayaran<span class="admin-cnt">2</span>' in halaman
    assert 'Semua<span class="admin-cnt">9</span>' in halaman


def test_jumlah_chip_sama_dengan_total_setelah_diklik_dengan_filter_tanggal(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)
    hasil = G.kumpulkan()
    rentang = {"mulai": "2026-12-01", "selesai": "2026-12-02"}

    # Act
    jumlah = dict(G.saring(hasil, **rentang).hitung)
    diklik = G.saring(hasil, jenis="Pembayaran", **rentang)

    # Assert
    assert jumlah["Pembayaran"] == diklik.total
    assert jumlah["Semua"] == G.saring(hasil, **rentang).total


def test_jumlah_hasil_tampil_sekali_dan_saringan_tanpa_kartu(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert halaman.count("9 hasil") == 1
    assert 'class="admin-form-cari admin-filter-riwayat"' in halaman
    assert 'class="admin-kartu admin-form-cari' not in halaman


def test_chip_ai_tidak_dirender_selama_section_ai_akan_dimatikan(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)
    import admin_pages

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert "AI" not in H.jenis_chip_tampil()
    assert "jenis=AI" not in halaman
    assert "jenis=Akun" in halaman
    monkeypatch.setattr(admin_pages, "SECTION_AKAN_DIMATIKAN", frozenset())
    assert "AI" in H.jenis_chip_tampil()


def test_catatan_gabungan_hanya_kalimat_cakupan_tanpa_catatan_desainer(monkeypatch):
    # Arrange
    _sintetis(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert H.CATATAN_GABUNGAN in halaman
    assert "Riwayat per guru atau per anak" not in halaman


# --- Nama pengelola di kolom Oleh dan tautan Pembayaran ke Tagihan (6 Des 2026) -------------------------------------

ID_ADMIN = "akun_" + "a" * 32
ID_HILANG = "akun_" + "b" * 32
KODE_ORDER = "ord_" + "c" * 32


def _sumber_dengan_id(monkeypatch, order_id=KODE_ORDER):
    for nama in ("baca_akun", "baca_sakelar", "baca_harga", "baca_guru", "baca_jadwal", "baca_batch", "baca_ai"):
        monkeypatch.setattr(G, nama, lambda *args: ())
    monkeypatch.setattr(G, "baca_bukti", lambda *args: (
        G.EntriGabungan(_waktu(12, 5, 3, 5), "Pembayaran", "Bukti transfer disetujui", ID_ADMIN, order_id=order_id),
        G.EntriGabungan(_waktu(12, 4, 3, 5), "Pembayaran", "Bukti Paket Belajar disetujui", ID_HILANG),
        G.EntriGabungan(_waktu(12, 3, 3, 5), "Pembayaran", "Bukti Latihan Harian ditolak", "Tidak tercatat"),
    ))


def test_oleh_memakai_nama_login_dan_akun_terhapus_berupa_id_singkat(monkeypatch):
    # Arrange
    _sumber_dengan_id(monkeypatch)

    # Act
    hasil = G.kumpulkan(peta_nama={ID_ADMIN: "admin"})
    halaman = H.render_riwayat_gabungan(G.saring(hasil), filter_data={})

    # Assert
    assert [x.oleh for x in hasil.item] == ["admin", "Akun terhapus (akun_bbbbbbbb)", "Tidak tercatat"]
    assert hasil.item[0].oleh_id == ID_ADMIN
    assert ID_ADMIN not in halaman and ID_HILANG not in halaman
    assert '<td data-l="Oleh">admin</td>' in halaman


def test_tanpa_peta_nama_id_tetap_apa_adanya(monkeypatch):
    _sumber_dengan_id(monkeypatch)
    assert G.kumpulkan().item[0].oleh == ID_ADMIN


def test_saring_pengelola_cocok_ke_nama_dan_id_mentah(monkeypatch):
    # Arrange
    _sumber_dengan_id(monkeypatch)
    hasil = G.kumpulkan(peta_nama={ID_ADMIN: "admin"})

    # Act and Assert
    assert G.saring(hasil, oleh="ADMIN").total == 1
    assert G.saring(hasil, oleh=ID_ADMIN).total == 1  # tautan lama actor_id=akun_... dialihkan ke oleh=
    assert G.saring(hasil, oleh="Akun terhapus (akun_bbbbbbbb)").total == 1
    assert G.saring(hasil, oleh="akun terhapus").total == 3  # nama sebagian bukan pilihan: diabaikan


def test_pengelola_berupa_pilihan_dari_seluruh_bacaan_dan_id_mentah_tidak_tampil(monkeypatch):
    # Arrange
    _sumber_dengan_id(monkeypatch)
    hasil = G.kumpulkan(peta_nama={ID_ADMIN: "admin"})

    # Act
    data = G.saring(hasil, per_halaman=1, oleh="admin")
    halaman = H.render_riwayat_gabungan(data, filter_data={"oleh": "admin"})

    # Assert
    assert data.pengelola == ("admin", "Akun terhapus (akun_bbbbbbbb)", "Tidak tercatat")
    assert '<select name="oleh">' in halaman
    assert '<option value="admin" selected>admin</option>' in halaman
    assert ID_ADMIN not in halaman


def test_entri_pembayaran_bertautan_ke_tagihan_hanya_bila_kode_sah(monkeypatch):
    # Arrange
    _sumber_dengan_id(monkeypatch)

    # Act
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})

    # Assert
    assert '<a class="admin-tautan" href="/admin/pesanan/tagihan?kode=%s">Bukti transfer disetujui</a>' % KODE_ORDER \
        in halaman
    assert halaman.count('href="/admin/pesanan/tagihan?') == 1


@pytest.mark.parametrize("kode", ["ord_x\"><script>", "bukan-kode", "ord_" + "C" * 32])
def test_kode_tagihan_tidak_sah_tanpa_tautan(monkeypatch, kode):
    _sumber_dengan_id(monkeypatch, order_id=kode)
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})
    assert "/admin/pesanan/tagihan" not in halaman and "<script>" not in halaman


def test_http_riwayat_menampilkan_nama_admin_dan_bukti_bisa_dibuka_dari_tagihan(transfer):
    # Arrange: bukti transfer diunggah lalu disetujui admin lewat HTTP (data sintetis).
    from admin_transfer_kit import SETUJUI, kirim_putusan, minta_biner, order_menunggu
    from cek_http_kit import AKUN_ADMIN
    from pesanan_transfer_http_kit import JPEG
    import html as html_std
    order_id = order_menunggu(transfer)
    cookie = login_admin(transfer)
    assert kirim_putusan(transfer, cookie, SETUJUI, order_id)[0] == 303

    # Act
    kode, isi, _ = minta_admin(transfer, RUTE_RIWAYAT + "&jenis=Pembayaran", cookie)

    # Assert: kolom Oleh = nama login, baris bertaut ke Tagihan, dan bukti di sana bisa dibuka.
    assert kode == 200
    assert '<td data-l="Oleh">%s</td>' % AKUN_ADMIN[0] in isi
    assert not re.search(r'data-l="Oleh">akun_[0-9a-f]{32}<', isi)
    tautan = "/admin/pesanan/tagihan?kode=" + order_id
    assert 'href="%s"' % tautan in isi
    kode_t, isi_t, _ = minta_admin(transfer, tautan + "&tab=bukti", cookie)
    assert kode_t == 200
    # Baris Akun di Tagihan dan judul Verifikasi memakai nama login pemesan, bukan awalan id.
    kode_r, isi_r, _ = minta_admin(transfer, tautan, cookie)
    assert kode_r == 200 and '<dd>%s</dd>' % AKUN_A[0] in isi_r
    kode_v, isi_v, _ = minta_admin(transfer, "/admin/pesanan/verifikasi?order=" + order_id, cookie)
    assert kode_v == 200 and not re.search(r"akun_[0-9a-f]{8}", isi_v)
    assert not re.search(r">[^<]*akun_[0-9a-f]{8}", isi_r)  # tidak ada id akun sebagai teks tampil di Tagihan
    buka = re.findall(r'href="(/admin/pesanan/bukti\?id=[^"]+)"', isi_t)
    assert buka, "tautan Buka bukti tidak ada di halaman Tagihan"
    kode_b, badan, _ = minta_biner(transfer, html_std.unescape(buka[0]), cookie)
    assert kode_b == 200 and badan == JPEG
