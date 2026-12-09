"""Admin sisa mockup lewat HTTP nyata: peta kapasitas, izin guru, dan Penempatan Murid (Fase 1-4). Data sintetis."""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

import admin_http
import admin_security
import admin_store
import auth
import guru_izin
import guru_izin_aturan
import guru_jadwal_tetap_dasar as tetap
import jadwal_store as js
import kelas_kit
import pesanan
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, minta_mentah
from kelas_http_kit import AWAL, jam, kidup, kmati, server  # noqa: F401

KAPASITAS = "/admin/jadwal/kapasitas"
PENEMPATAN = "/admin/kelas/penempatan-murid"
TAK_ADA = "/admin/tidak-ada"
DIBUAT = "2026-11-19T00:00:00"


@pytest.fixture()
def siap(kidup, tmp_path, monkeypatch):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv("GURU_JADWAL_TETAP_DB", str(tmp_path / "guru-jadwal-tetap.db"))
    guru = auth.cari_akun("guru-b")["id_akun"]
    # Senin-Sabtu 15.00-20.00 WIB
    blok = ";".join("%d@900-1200" % h for h in range(1, 7))
    tetap.tetapkan_admin(guru_akun=guru, blok=blok, admin_akun=auth.cari_akun(AKUN_ADMIN[0])["id_akun"], dibuat=DIBUAT)
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


def _token(cookie, aksi, isi):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie), "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi)}


def _aktif_private(siswa=1, n=1) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, "private", n=n).order_id


def _simpan(nama: str, isi: str) -> None:
    folder = os.environ.get("SIMPAN_HTML_UJI")
    if folder:
        Path(folder, nama).write_text(isi, encoding="utf-8")


def test_non_admin_404_identik(siap):
    acuan = minta_mentah(siap, TAK_ADA, None)[:2]
    for jalur in (KAPASITAS, PENEMPATAN):
        assert minta_mentah(siap, jalur, None)[:2] == acuan


def test_kapasitas_menampilkan_peta_dan_guru(siap, admin):
    kode, isi, _ = minta_admin(siap, KAPASITAS + "?minggu=2026-11-23&sel=1-900", admin)
    _simpan("kapasitas.html", isi)
    assert kode == 200
    assert "Peta kapasitas" in isi and "guru-b" in isi and "Senin" in isi


def test_kapasitas_pil_cari_jam_reaktif_dengan_hash_csp(siap, admin):
    """G2-44: pil Cari jam kosong langsung mencari; skrip terpasang di halaman dan diizinkan CSP lewat hash."""
    import base64
    import hashlib

    import admin_kapasitas_cari as kc
    kode, isi, tajuk = minta_admin(siap, KAPASITAS + "?minggu=2026-11-23", admin)
    assert kode == 200 and "data-cari-jam" in isi
    skrip = [s for s in re.findall(r"<script>(.*?)</script>", isi, re.S) if kc.SKRIP_CARI in s]
    assert len(skrip) == 1
    digest = base64.b64encode(hashlib.sha256(skrip[0].encode()).digest()).decode()
    assert "'sha256-" + digest + "'" in tajuk["Content-Security-Policy"]


def test_kapasitas_kueri_asing_404(siap, admin):
    assert minta_admin(siap, KAPASITAS + "?x=1", admin)[0] == 404
    assert minta_admin(siap, KAPASITAS + "?sel=9-0", admin)[0] == 404


def test_izin_admin_setujui_dan_pengganti_ditolak_bila_tidak_kosong(siap, admin, monkeypatch):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    guru = auth.cari_akun("guru-b")["id_akun"]
    izin_id = guru_izin.ajukan(guru, "2026-11-25", "Acara keluarga", kini=kelas_kit.KINI)
    data = _token(admin, "izin_putus", {"target_id": izin_id, "target_revisi": guru_izin.PUTUSAN_SETUJU})
    assert minta_admin(siap, KAPASITAS + "?aksi=izin_putus", admin, data)[0] == 303
    assert guru_izin.ambil(izin_id).status == guru_izin.PUTUSAN_SETUJU
    kode, isi, _ = minta_admin(siap, KAPASITAS, admin)
    _simpan("kapasitas-izin.html", isi)
    assert kode == 200 and "Pengajuan izin dari guru" in isi
    # Pertemuan acak bukan milik guru yang izin: 404 tanpa tulis
    data = _token(admin, "izin_pengganti", {"target_id": 999999, "target_revisi": izin_id})
    data["guru_id"] = guru
    assert minta_admin(siap, KAPASITAS + "?aksi=izin_pengganti", admin, data)[0] == 404
    assert guru_izin.penanganan() == {}


def test_izin_post_saat_sakelar_mati_404(siap, admin):
    data = _token(admin, "izin_putus", {"target_id": 1, "target_revisi": guru_izin.PUTUSAN_SETUJU})
    acuan = minta_mentah(siap, TAK_ADA, None)
    assert minta_admin(siap, KAPASITAS + "?aksi=izin_putus", admin, data)[0] == 404
    assert acuan[0] == 404


def test_penempatan_antrean_lalu_admin_kunci_jadwal(siap, admin):
    oid = _aktif_private()
    kode, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    _simpan("penempatan.html", isi)
    assert kode == 200 and "Perlu admin" in isi and "Belum pilih jadwal" in isi
    pilihan = re.search(r'name="pilihan" value="(\d-\d-\d\d:\d\d)"', isi).group(1)
    data = _token(admin, "penempatan_kunci", {"target_id": oid})
    data["pilihan"] = pilihan
    assert minta_admin(siap, PENEMPATAN + "?aksi=kunci", admin, data)[0] == 303
    from kelas_http_kit import baca_admin
    assert len(baca_admin("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (oid,))) == 8
    kode, isi, _ = minta_admin(siap, PENEMPATAN + "?q=Anak", admin)
    _simpan("penempatan-cari.html", isi)
    assert kode == 200 and "Penempatan terbaru" in isi


def test_penempatan_csv_tanpa_kontak(siap, admin):
    _aktif_private()
    kode, isi, tajuk = minta_admin(siap, PENEMPATAN + "?csv=1", admin)
    assert kode == 200 and isi.startswith("waktu_utc,kode_murid")
    assert "628" not in isi


def test_penempatan_kunci_tinjauan_tanpa_order_400_tanpa_tulis(siap, admin):
    oid = _aktif_private()
    data = _token(admin, "penempatan_kunci", {"target_id": "bukan-order"})
    data["pilihan"] = "0-2-16:00"
    assert minta_admin(siap, PENEMPATAN + "?aksi=kunci", admin, data)[0] == 400
    from kelas_http_kit import baca_admin
    assert baca_admin("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (oid,)) == []


# --- Fase 5: profil murid Panel Guru ---------------------------------------------------------------

@pytest.fixture()
def profil_hidup(monkeypatch):
    import guru_murid_http
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def _ditempatkan_ke_guru_b() -> str:
    import jadwal_private_otomatis as oto
    import jadwal_store as js
    oid = _aktif_private()
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        assert oto.kunci_order(kon, oid, "0-2-16:00", kelas_kit.KINI) == auth.cari_akun("guru-b")["id_akun"]
    return oid


def test_profil_murid_untuk_guru_pemilik(siap, profil_hidup):
    oid = _ditempatkan_ke_guru_b()
    kode, isi, _ = minta_mentah(siap, "/guru/murid/" + oid, AKUN_B)
    _simpan("profil-murid.html", isi)
    assert kode == 200 and "<h2>Kehadiran</h2>" in isi and "<h2>Peta Kemampuan</h2>" in isi
    kode, isi, _ = minta_mentah(siap, "/guru/murid", AKUN_B)
    assert kode == 200 and oid in isi


def test_profil_murid_guru_lain_404_identik(siap, profil_hidup):
    oid = _ditempatkan_ke_guru_b()
    acuan = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_A)[:2]
    assert minta_mentah(siap, "/guru/murid/" + oid, AKUN_A)[:2] == acuan
    assert minta_mentah(siap, "/guru/murid/kor_" + "0" * 32, AKUN_B)[:2] == minta_mentah(
        siap, "/guru/tidak-ada-sama-sekali", AKUN_B)[:2]
    assert oid not in minta_mentah(siap, "/guru/murid", AKUN_A)[1]


def test_profil_murid_sakelar_mati_404(siap):
    oid = _ditempatkan_ke_guru_b()
    acuan = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_B)[:2]
    assert minta_mentah(siap, "/guru/murid/" + oid, AKUN_B)[:2] == acuan


def test_admin_penempatan_tanpa_kartu_ganti_paket_dan_aksi_lama_bukan_aksi(siap, admin):
    kode, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    assert kode == 200 and "Permintaan ganti paket" not in isi
    data = _token(admin, "penempatan_ganti_paket", {"target_id": 1, "target_revisi": "selesai"})
    assert minta_admin(siap, PENEMPATAN + "?aksi=ganti_paket", admin, data)[0] != 303


def test_catatan_akhir_paket_belum_selesai_atau_guru_lain_404(siap, monkeypatch):
    import guru_catatan_akhir_http
    monkeypatch.setattr(guru_catatan_akhir_http, "aktif", lambda: True)
    oid = _ditempatkan_ke_guru_b()
    acuan_b = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_B)[:2]
    acuan_a = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_A)[:2]
    assert minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)[:2] == acuan_b   # 8 pertemuan belum lewat
    assert minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_A)[:2] == acuan_a


def test_kelas_dari_ketersediaan_tetap_kembali_ke_ketersediaan(siap, admin):
    guru = auth.cari_akun("guru-b")["id_akun"]
    data = _token(admin, "guru_kelas", {"target_id": guru})
    data.update({"kelas_min": "1", "kelas_maks": "2"})
    kode, _, tajuk = minta_admin(siap, KAPASITAS + "?aksi=guru_kelas", admin, data)
    assert (kode, tajuk["Location"]) == (303, KAPASITAS)


def test_cocok_kelas_admin_isi_rentang_dan_penempatan_tersaring(siap, admin, monkeypatch):
    import guru_kelas
    import jadwal_private_otomatis as oto
    import jadwal_store as js
    guru = auth.cari_akun("guru-b")["id_akun"]
    data = _token(admin, "guru_kelas", {"target_id": guru})
    data.update({"kelas_min": "1", "kelas_maks": "2"})
    assert minta_admin(siap, KAPASITAS + "?aksi=guru_kelas", admin, data)[0] == 303
    assert guru_kelas.rentang_semua()[guru] == (1, 2)
    data = _token(admin, "guru_kelas", {"target_id": guru})
    data.update({"kelas_min": "5", "kelas_maks": "3"})
    assert minta_admin(siap, KAPASITAS + "?aksi=guru_kelas", admin, data)[0] == 400
    oid = _aktif_private()
    monkeypatch.setattr(guru_kelas, "kelas_siswa", lambda ids: {int(i): 4 for i in ids})   # anak kelas 4
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        with pytest.raises(oto.jd.JadwalPenuh):
            oto.kunci_order(kon, oid, "0-2-16:00", kelas_kit.KINI)   # satu-satunya guru hanya kelas 1-2
    data = _token(admin, "guru_kelas", {"target_id": guru})
    data.update({"kelas_min": "3", "kelas_maks": "6"})
    assert minta_admin(siap, KAPASITAS + "?aksi=guru_kelas", admin, data)[0] == 303
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        assert oto.kunci_order(kon, oid, "0-2-16:00", kelas_kit.KINI) == guru
    assert guru_kelas.cocok({guru: (1, 2)}, guru, (None,)) and not guru_kelas.cocok({guru: (1, 2)}, guru, (4,))
    assert guru_kelas.cocok({}, guru, (4,))


def test_tombol_pengganti_menyebut_kabar_orang_tua_dan_catatan_antrean():
    import admin_kapasitas_http as kh
    from guru_izin import Izin
    item = {"izin": Izin(1, "akun_" + "a" * 32, "2026-12-05", "Acara", "2026-11-28T02:00:00", "disetujui"),
            "mulai": "2026-12-05T09:00:00", "kelompok_id": None, "status": None, "calon": ["akun_" + "b" * 32],
            "token_ganti": {"csrf": "c", "tinjauan": "t"}, "token_ulang": {"csrf": "c", "tinjauan": "t"}}
    baris = kh._baris_terdampak(item, {"akun_" + "b" * 32: "Kak Sari"})
    assert "Tetapkan pengganti dan kabari orang tua" in baris and "Jadwal ulang dengan orang tua" in baris
    assert "antrean Pesan WhatsApp" in kh._izin_html({"menunggu": [], "terdampak": [], "token_putus": {}}, {})


# --- Penempatan murid Fase A: kartu bulan ini, asal, COUNT vs batas log, dan privasi -----------------

@pytest.fixture()
def jam_tetap(monkeypatch):
    import admin_penempatan_http as aph
    monkeypatch.setattr(aph, "_kini", lambda: kelas_kit.KINI)
    return kelas_kit.KINI


def _akun_order(oid: str) -> str:
    with admin_store_buka() as kon:
        return kon.execute("SELECT akun_id FROM kelas_order WHERE id=?", (oid,)).fetchone()[0]


def admin_store_buka():
    import jadwal_store as js
    return js.buka(admin_store.BAWAAN)


def _kunci_admin(siap, admin, oid: str, guru_id=None) -> int:
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    data = _token(admin, "penempatan_kunci", {"target_id": oid})
    data["pilihan"] = re.search(r'name="pilihan" value="(\d-\d-\d\d:\d\d)"', isi).group(1)
    if guru_id is not None:
        data["guru_id"] = guru_id
    return minta_admin(siap, PENEMPATAN + "?aksi=kunci", admin, data)[0]


def test_kartu_bulan_ini_menghitung_penempatan_oleh_admin(siap, admin, jam_tetap):
    oid = _aktif_private()
    assert _kunci_admin(siap, admin, oid) == 303
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    assert re.search(r"Ditempatkan bulan ini</h2><strong>1</strong>", isi)
    assert "<strong>0%</strong><span>tanpa disentuh admin</span>" in isi


def test_penempatan_oleh_orang_tua_masuk_otomatis_dan_filter_asal(siap, admin, jam_tetap):
    import jadwal_private_otomatis as oto
    import jadwal_store as js
    oid = _aktif_private()
    akun = _akun_order(oid)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oto.kunci_order(kon, oid, "0-2-16:00", kelas_kit.KINI, aktor=akun, akun_id=akun, siswa_id=1)
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    otomatis = minta_admin(siap, PENEMPATAN + "?asal=otomatis", admin)[1]
    oleh_admin = minta_admin(siap, PENEMPATAN + "?asal=admin", admin)[1]
    assert "<strong>100%</strong><span>tanpa disentuh admin</span>" in isi
    assert "pukul 16.00 WIB" in otomatis
    assert "Tidak ada penempatan bulan ini dengan asal ini." in oleh_admin


def test_asal_penempatan_hanya_tiga_nilai_sah(siap, admin, jam_tetap):
    for nilai in ("semua", "otomatis", "admin"):
        assert minta_admin(siap, PENEMPATAN + "?asal=" + nilai, admin)[0] == 200
    for nilai in ("x", ""):
        assert minta_admin(siap, PENEMPATAN + "?asal=" + nilai, admin)[0] == 404


def test_jumlah_bulan_ini_dihitung_penuh_meski_log_dibatasi(siap, admin, jam_tetap, monkeypatch):
    import penempatan_baca as pb
    monkeypatch.setattr(pb, "MAKS_LOG", 1)
    _kunci_admin(siap, admin, _aktif_private(siswa=1))
    _kunci_admin(siap, admin, _aktif_private(siswa=2, n=2))
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    assert "Menampilkan 1 dari 2 penempatan bulan ini. CSV memuat semua baris sesuai tab." in isi


def test_ganti_guru_bulan_ini_dihitung_per_order(siap, admin, jam_tetap):
    import penempatan_baca as pb
    oid = _aktif_private()
    _kunci_admin(siap, admin, oid)
    with admin_store_buka() as kon:
        pertemuan = [b[0] for b in kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (oid,))]
    guru = auth.cari_akun("guru-b")["id_akun"]
    oleh = auth.cari_akun(AKUN_ADMIN[0])["id_akun"]
    guru_izin.tetapkan_banyak(pertemuan, cara=guru_izin.CARA_GANTI_GURU, guru_id=guru, oleh=oleh, kini=jam_tetap)
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    assert "Ganti guru bulan ini, oleh admin: <strong>1</strong>" in isi
    with admin_store_buka() as kon:
        assert oid in pb.ganti_terakhir(kon, [oid])


def test_riwayat_ganti_tak_terbaca_tampil_strip_bukan_503(siap, admin, jam_tetap, monkeypatch):
    import penempatan_baca as pb
    monkeypatch.setattr(pb, "ganti_guru_bulan", lambda kon, kini: None)
    kode, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    assert kode == 200 and "riwayat belum terbaca" in isi


def test_halaman_dan_csv_tidak_memuat_nomor_wa(siap, admin, jam_tetap):
    from pesanan_http_kit import WA_SINTETIS
    import kontak_akun
    oid = _aktif_private()
    with siap.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kontak_akun.simpan(kon, _akun_order(oid), WA_SINTETIS, "2026-11-18T09:00:00")
        kon.commit()
    _kunci_admin(siap, admin, oid)
    for jalur in (PENEMPATAN, PENEMPATAN + "?q=7890", PENEMPATAN + "?csv=1"):
        isi = minta_admin(siap, jalur, admin)[1]
        assert WA_SINTETIS not in isi and "1234567" not in isi and "+62" not in isi
    cari = minta_admin(siap, PENEMPATAN + "?q=7890", admin)[1]
    assert 'class="pen-murid"' in cari and "Tidak ada murid yang cocok." not in cari


def test_aturan_kode_di_halaman_memakai_alfabet_nyata(siap, admin, jam_tetap):
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    assert "887 juta kombinasi" in isi
    assert "Memakai 31 karakter" in isi and "tanpa 0, 1, I, L, dan O." in isi


def _baris_csv(isi: str) -> list:
    return [b for b in isi.splitlines()[1:] if b]


def test_csv_memuat_semua_penempatan_bulan_ini_meski_tabel_dibatasi(siap, admin, jam_tetap, monkeypatch):
    # Arrange
    import penempatan_baca as pb
    monkeypatch.setattr(pb, "MAKS_LOG", 1)
    _kunci_admin(siap, admin, _aktif_private(siswa=1))
    _kunci_admin(siap, admin, _aktif_private(siswa=2, n=2))
    # Act
    halaman = minta_admin(siap, PENEMPATAN, admin)[1]
    kode, isi, _ = minta_admin(siap, PENEMPATAN + "?csv=1", admin)
    # Assert
    assert "Menampilkan 1 dari 2" in halaman
    assert kode == 200 and len(_baris_csv(isi)) == 2


def test_csv_mengikuti_tab_asal(siap, admin, jam_tetap):
    # Arrange
    _kunci_admin(siap, admin, _aktif_private())
    # Act
    oleh_admin = minta_admin(siap, PENEMPATAN + "?csv=1&asal=admin", admin)[1]
    otomatis = minta_admin(siap, PENEMPATAN + "?csv=1&asal=otomatis", admin)[1]
    # Assert
    assert len(_baris_csv(oleh_admin)) == 1 and "Oleh admin" in oleh_admin
    assert _baris_csv(otomatis) == []


def test_csv_asal_tak_sah_404_dan_tautan_membawa_asal(siap, admin, jam_tetap):
    # Arrange / Act
    kode = minta_admin(siap, PENEMPATAN + "?csv=1&asal=x", admin)[0]
    halaman = minta_admin(siap, PENEMPATAN + "?asal=otomatis", admin)[1]
    # Assert
    assert kode == 404
    assert "?csv=1&amp;asal=otomatis" in halaman


# --- P6a: Catatan akhir paket di shell Panel Guru v2 ------------------------------------------------

SELESAI_PAKET = "2027-01-15T02:00:00"  # sesudah 8 pertemuan Private Senin+Rabu 16.00 sejak KINI


@pytest.fixture()
def catatan_v2(monkeypatch, tmp_path):
    import guru_catatan_dasar
    monkeypatch.setenv(guru_catatan_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    import guru_catatan_akhir_http
    import guru_jadwal_http
    import guru_panel_http
    monkeypatch.setattr(guru_catatan_akhir_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_jadwal_http, "_kini", lambda: SELESAI_PAKET)


def test_catatan_akhir_v2_shell_subjudul_penghitung_dan_simpan(siap, catatan_v2):
    oid = _ditempatkan_ke_guru_b()
    kode, isi, hdr = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    _simpan("catatan-akhir-v2.html", isi)
    assert kode == 200 and "Catatan akhir paket:" in isi and "Catatan untuk orang tua" in isi
    assert "Private · 8 dari 8 sesi selesai" in isi
    assert 'data-hitung-karakter="catatan-akhir-hitung"' in isi and "/600 karakter" in isi
    import guru_panel_v2_browser as br
    assert br.HASH_HITUNG_KARAKTER in hdr.get("Content-Security-Policy", "")
    assert 'href="/guru/jadwal"' not in isi and "Beranda" in isi
    token = re.search(r'name="token" value="([^"]+)"', isi).group(1)
    k, _, h = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B, data={"token": token, "teks": "Rajin berlatih."},
                           headers={"Origin": siap.alamat, "Sec-Fetch-Site": "same-origin"})
    assert k == 303 and h.get("Location", "").endswith("/guru")
    assert "Rajin berlatih." in minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)[1]


def test_catatan_akhir_v2_guru_lain_404_identik(siap, catatan_v2):
    oid = _ditempatkan_ke_guru_b()
    acuan = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_A)[:2]
    assert minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_A)[:2] == acuan


def test_catatan_akhir_v1_tanpa_shell_v2(siap, catatan_v2, monkeypatch):
    import guru_panel_http
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    oid = _ditempatkan_ke_guru_b()
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    assert kode == 200 and 'href="/guru/jadwal"' in isi and "data-hitung-karakter" not in isi


# --- Pratinjau Laporan Perkembangan di Catatan akhir (baca saja) ----------------------------------

NOMOR_ORTU_UJI = "6281234567890"
PAKET_LAPORAN_UJI = {"hadir": 8, "jumlah": 8, "tugas": 2, "tugas_terkirim": 2, "bintang": 5, "lencana": ["rajin"],
                     "topik": ["Pecahan"]}


@pytest.fixture()
def laporan_v2(catatan_v2, tmp_path, monkeypatch):
    """DB belajar sintetis + gerbang cek ulang hidup. Anak pertama = siswa 1, yang dipakai order `kelas_kit.lunas`."""
    import cek_ulang_aturan
    import database
    import orang_tua_http
    jalur = tmp_path / "belajar-catatan.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    monkeypatch.setattr(cek_ulang_aturan, "aktif", lambda: True)
    monkeypatch.setattr(orang_tua_http, "laporan_lengkap_aktif", lambda: True)
    return jalur


def _seed_pratinjau(jalur, oid: str, *, dinilai: bool) -> None:
    """Pembanding cek gratis + sesi cek ulang terjawab; `dinilai` menambah skor seperti jalur tulis orang tua."""
    import cek_ulang
    import database
    import learning_profile
    with database.buka(jalur) as kon:
        siswa = database.tambah_siswa(kon, "Anak Alfa", tingkat="P4", pemilik="guru")
        assert siswa == 1, "order kelas_kit.lunas memakai siswa=1"
        learning_profile.simpan_kelas(kon, siswa, 4, revisi=0, pemilik="guru")
        kon.execute("INSERT INTO cek_gratis (siswa_id, id_akun, sesi_id, setuju_pada, versi_notice, dibuat, selesai_pada, "
                    "skor, kategori, ringkasan, jumlah_soal) VALUES (?, ?, NULL, ?, 'v', ?, ?, 50, 'Perlu penguatan', ?, 15)",
                    (siswa, "akun_" + "b" * 32, DIBUAT, DIBUAT, DIBUAT,
                     '{"kuat": ["Penjumlahan"], "perlu": ["Pecahan", "Pengukuran"]}'))
        sesi = cek_ulang.mulai(kon, siswa, oid, PAKET_LAPORAN_UJI, SELESAI_PAKET, seed=5)["sesi_id"]
        for b in database.isi_sesi(kon, sesi):
            kon.execute("INSERT OR REPLACE INTO jawaban (sesi_soal_id, jawaban) VALUES (?, ?)", (b["sesi_soal_id"], b["kunci"]))
        database.tandai_selesai(kon, sesi)
        if dinilai:
            cek_ulang.selesaikan_jika_siap(kon, siswa)


def _seed_kontak_ortu(jalur, oid: str) -> None:
    """Nomor WA di akun yang SAMA dengan pemilik order, supaya cek "tidak bocor" tidak kosong."""
    import database
    from kelas_http_kit import baca_admin
    akun_ortu = baca_admin("SELECT akun_id FROM kelas_order WHERE id=?", (oid,))[0]["akun_id"]
    with database.buka(jalur) as kon:
        kon.execute("INSERT INTO kontak_akun (id_akun, wa, dibuat, diperbarui, aktivitas_terakhir) VALUES (?, ?, ?, ?, ?)",
                    (akun_ortu, NOMOR_ORTU_UJI, DIBUAT, DIBUAT, DIBUAT))


def _snapshot_belajar(jalur) -> tuple:
    """Hash berkas DB belajar + (jumlah baris cek ulang, jumlah yang sudah dinilai)."""
    import hashlib
    import database
    with database.buka(jalur) as kon:
        hitung = tuple(kon.execute("SELECT COUNT(*), COUNT(skor) FROM cek_ulang").fetchone())
    return hashlib.sha256(Path(jalur).read_bytes()).hexdigest(), hitung


def test_catatan_akhir_v2_pratinjau_laporan_tampil_dengan_tautan(siap, laporan_v2, catatan_v2):
    # Arrange
    from orang_tua_style import GAYA_ORTU
    from peta_browser import SKRIP_CETAK
    oid = _ditempatkan_ke_guru_b()
    _seed_pratinjau(laporan_v2, oid, dinilai=True)
    # Act
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    # Assert
    assert kode == 200
    assert 'href="#laporan-perkembangan"' in isi and "Lihat Laporan Perkembangan" in isi
    assert 'id="laporan-perkembangan"' in isi and "Seperti dilihat orang tua." in isi
    assert '<h2 id="judul-perkembangan">Laporan Perkembangan <span>Anak Alfa</span></h2>' in isi
    assert GAYA_ORTU in isi
    assert "data-peta-cetak" not in isi and SKRIP_CETAK not in isi
    assert '<div class="lp-hal2">' in isi and "Riwayat skor" in isi
    _simpan("catatan-akhir-v2-laporan.html", isi)


def test_catatan_akhir_v2_laporan_paket_lain_tidak_tampil(siap, laporan_v2, catatan_v2):
    """Cek ulang berskor terbaru milik order lain (paket sebelumnya/guru lain) tidak dipratinjau di catatan paket ini."""
    # Arrange
    oid = _ditempatkan_ke_guru_b()
    _seed_pratinjau(laporan_v2, "kor_" + "e" * 32, dinilai=True)
    # Act
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    # Assert
    assert kode == 200 and 'href="#laporan-perkembangan"' in isi
    assert "Laporan Perkembangan muncul di halaman orang tua setelah anak menyelesaikan cek ulang." in isi
    assert "Perbandingan cek kemampuan Anak Alfa" not in isi


def test_catatan_akhir_v2_tanpa_cek_ulang_tampil_keadaan_kosong(siap, laporan_v2, catatan_v2):
    # Arrange
    oid = _ditempatkan_ke_guru_b()
    # Act
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    # Assert
    assert kode == 200 and 'href="#laporan-perkembangan"' in isi
    assert "Laporan Perkembangan muncul di halaman orang tua setelah anak menyelesaikan cek ulang." in isi
    assert 'id="ortu-perkembangan"' not in isi


def test_catatan_akhir_v2_pratinjau_tidak_bocor_ke_guru_lain(siap, laporan_v2, catatan_v2):
    # Arrange
    oid = _ditempatkan_ke_guru_b()
    _seed_pratinjau(laporan_v2, oid, dinilai=True)
    acuan = minta_mentah(siap, "/guru/tidak-ada-sama-sekali", AKUN_A)[:2]
    sebelum = _snapshot_belajar(laporan_v2)
    # Act
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_A)
    # Assert
    assert (kode, isi) == acuan
    assert "laporan-perkembangan" not in isi
    assert _snapshot_belajar(laporan_v2) == sebelum


def test_catatan_akhir_v2_pratinjau_tanpa_kontak_dan_tagihan(siap, laporan_v2, catatan_v2):
    # Arrange
    oid = _ditempatkan_ke_guru_b()
    _seed_pratinjau(laporan_v2, oid, dinilai=True)
    _seed_kontak_ortu(laporan_v2, oid)
    # Act
    isi = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)[1]
    # Assert
    assert "Laporan Perkembangan <span>Anak Alfa</span>" in isi
    assert NOMOR_ORTU_UJI not in isi
    for teks in ("Bayar", "Tagihan", "wa.me", "/bayar", "/tagihan"):
        assert teks not in isi, teks


def test_catatan_akhir_v2_get_tanpa_tulis_dan_tanpa_menilai(siap, laporan_v2, catatan_v2):
    # Arrange
    oid = _ditempatkan_ke_guru_b()
    _seed_pratinjau(laporan_v2, oid, dinilai=False)
    sebelum = _snapshot_belajar(laporan_v2)
    # Act
    kode, isi, _ = minta_mentah(siap, "/guru/catatan-akhir/" + oid, AKUN_B)
    # Assert
    assert kode == 200 and "muncul di halaman orang tua" in isi
    assert _snapshot_belajar(laporan_v2) == sebelum
    assert sebelum[1] == (1, 0)


# --- Fase 6: admin memilih guru pada kunci jadwal (`guru_id`), dicek ulang di server ----------------------------

@pytest.fixture()
def guru_a_luas(siap):
    """Guru A (akun `guru`) punya jam lebih longgar daripada guru-b: sistem memilih guru-b, admin boleh memilih A."""
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    blok = ";".join("%d@540-1200" % h for h in range(1, 7))
    tetap.tetapkan_admin(guru_akun=guru_a, blok=blok, admin_akun=auth.cari_akun(AKUN_ADMIN[0])["id_akun"],
                         dibuat=DIBUAT)
    return guru_a


def _penempatan_guru(oid: str) -> list:
    from kelas_http_kit import baca_admin
    baris = baca_admin("SELECT guru_id FROM jadwal_penempatan WHERE order_id=? AND kelompok_id IS NULL", (oid,))
    return [b["guru_id"] for b in baris]


def _jumlah_pertemuan(oid: str) -> int:
    from kelas_http_kit import baca_admin
    return len(baca_admin("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (oid,)))


def test_halaman_kunci_menawarkan_guru_dan_pilih_otomatis(siap, admin, guru_a_luas):
    _aktif_private()
    kode, isi, _ = minta_admin(siap, PENEMPATAN, admin)
    assert kode == 200
    assert 'name="guru_id"' in isi and "Pilih otomatis" in isi and "Tempatkan + buat 8 pertemuan" in isi
    assert 'value="%s"' % guru_a_luas in isi


def test_admin_memilih_guru_dipakai_walau_sistem_memilih_lain(siap, admin, guru_a_luas):
    oid = _aktif_private()
    assert _kunci_admin(siap, admin, oid, guru_a_luas) == 303
    assert _penempatan_guru(oid) == [guru_a_luas]
    assert _jumlah_pertemuan(oid) == 8


@pytest.mark.parametrize("tanpa_guru", [None, ""])
def test_tanpa_pilihan_guru_sistem_memilih_guru_jam_kosong_tersedikit(siap, admin, guru_a_luas, tanpa_guru):
    guru_b = auth.cari_akun("guru-b")["id_akun"]
    oid = _aktif_private()
    assert _kunci_admin(siap, admin, oid, tanpa_guru) == 303
    assert _penempatan_guru(oid) == [guru_b]
    assert _jumlah_pertemuan(oid) == 8


def test_guru_pilihan_yang_bentrok_409_tanpa_tulis(siap, admin, guru_a_luas):
    guru_b = auth.cari_akun("guru-b")["id_akun"]
    dulu = _aktif_private(siswa=1)
    assert _kunci_admin(siap, admin, dulu) == 303          # sistem: guru-b di pilihan pertama
    baru = _aktif_private(siswa=2, n=2)
    assert _kunci_admin(siap, admin, baru, guru_b) == 409  # guru-b sudah terisi di pilihan itu
    assert _penempatan_guru(baru) == []
    assert _jumlah_pertemuan(baru) == 0


def test_guru_tidak_dikenal_409_dan_bentuk_salah_400_tanpa_tulis(siap, admin, guru_a_luas):
    oid = _aktif_private()
    assert _kunci_admin(siap, admin, oid, "akun_" + "9" * 32) == 409
    assert _kunci_admin(siap, admin, oid, "bukan-guru") == 400
    assert _penempatan_guru(oid) == []
    assert _jumlah_pertemuan(oid) == 0


def test_non_admin_kunci_dengan_guru_404_identik(siap, guru_a_luas):
    data = {"csrf": "c", "tinjauan": "t", "pilihan": "0-2-16:00", "guru_id": guru_a_luas}
    acuan = minta_mentah(siap, TAK_ADA, None, data)[:2]
    assert minta_mentah(siap, PENEMPATAN + "?aksi=kunci", None, data)[:2] == acuan


VERIFIKASI = "/admin/kelas/verifikasi"
TEMPATKAN_KE_KELOMPOK = re.compile(r'href="([^"]+)">Tempatkan ke kelompok</a>')


def _aktif_mini(siswa=1) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, "mini", n=1).order_id


def _kelompok_mini() -> str:
    admin = auth.cari_akun(AKUN_ADMIN[0])["id_akun"]
    guru = auth.cari_akun("guru-b")["id_akun"]
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return js.buat_kelompok(kon, admin, nama="Mini uji", lokasi="https://zoom.us/j/111222333", guru_id=guru,
                                kuota=5, tanggal="2026-12-07", jam="16:00", sekarang=AWAL)


def test_tautan_tempatkan_ke_kelompok_mini_membuka_form_untuk_admin(siap, admin):
    # Arrange: order Mini lunas belum ditempatkan, dan ada kelompok yang masih punya kursi
    _aktif_mini()
    _kelompok_mini()
    # Act
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    tujuan = TEMPATKAN_KE_KELOMPOK.search(isi)
    # Assert: tujuan adalah detail order yang memuat form kelompok, dan admin mendapat 200
    assert tujuan and tujuan.group(1).startswith(VERIFIKASI + "?order=kor_")
    kode, detail, _ = minta_admin(siap, tujuan.group(1), admin)
    assert kode == 200
    assert 'action="/admin/kelas/penempatan"' in detail and "Tempatkan ke kelompok" in detail


def test_tautan_tempatkan_ke_kelompok_mini_404_identik_untuk_guru_dan_anonim(siap, admin):
    # Arrange
    _aktif_mini()
    _kelompok_mini()
    tujuan = TEMPATKAN_KE_KELOMPOK.search(minta_admin(siap, PENEMPATAN, admin)[1])
    assert tujuan
    # Act + Assert: bukan admin = 404 yang sama dengan rute tak dikenal
    acuan = minta_mentah(siap, TAK_ADA, None)[:2]
    for akun in (None, AKUN_A, AKUN_B):
        assert minta_mentah(siap, tujuan.group(1), akun)[:2] == acuan, akun


def test_penempatan_private_tanpa_tautan_tempatkan_ke_kelompok(siap, admin):
    # Arrange
    _aktif_private()
    # Act
    isi = minta_admin(siap, PENEMPATAN, admin)[1]
    # Assert
    assert "Belum pilih jadwal" in isi and "Tempatkan ke kelompok" not in isi
