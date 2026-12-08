"""Antrean Pesan WhatsApp admin (Fase 3, semi-otomatis). Data sintetis, DB temp, tanpa jaringan."""
from __future__ import annotations

import sqlite3
import urllib.parse

import pytest

import admin_http
import admin_security
import auth
import database
import kelas_status as ks
import kelas_dasar as kd
import pesanan_alur
import tautan_ortu_dasar as tautan
import wa_antrean
import wa_antrean_aturan
import wa_tanda
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN
from kelas_http_kit import (ADMIN, AWAL, bukti_terakhir, buat, buat_murid, jam, kidup, kmati,  # noqa: F401
                            minta_mentah, order_terakhir, server, unggah)

KINI = "2026-12-20T03:00:00"
WA = "6281234567890"
ORDER_TAGIH = "kor_" + "a" * 32
ORDER_PAKET = "kor_" + "b" * 32


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _anak(kon, nama="Anak Alfa"):
    return database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")


def _persetujuan(kon, siswa_id, waktu="2026-12-18T01:00:00"):
    kon.execute("INSERT INTO persetujuan_daftar_anak (siswa_id, versi_notice, setuju_pada) VALUES (?, 'v', ?)",
                (siswa_id, waktu))


def _kontak(kon, akun):
    kon.execute("INSERT INTO kontak_akun (id_akun, wa, dibuat, diperbarui, aktivitas_terakhir) VALUES (?, ?, ?, ?, ?)",
                (akun, WA, KINI, KINI, KINI))


@pytest.fixture()
def tanpa_putar(monkeypatch):
    """Antrean tidak boleh pernah membuat atau memutar tautan orang tua."""
    def terlarang(*a, **k):
        raise AssertionError("antrean membuat/memutar tautan")
    monkeypatch.setattr(tautan, "pastikan_tautan", terlarang)
    monkeypatch.setattr(tautan, "putar_tautan", terlarang)


# --- murni ------------------------------------------------------------------------------------

def test_tautan_wa_angka_saja_dan_teks_terenkode():
    url = wa_antrean.tautan_wa("+62 812-3456", "Halo & ?x=1 https://jagomat.id/ortu/t")
    assert url.startswith("https://wa.me/628123456?text=")
    assert urllib.parse.unquote(url.split("text=", 1)[1]) == "Halo & ?x=1 https://jagomat.id/ortu/t"
    assert "&" not in url.split("text=", 1)[1] and " " not in url


def test_penanda_append_only_idempoten_dan_kunci_ketat(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        assert wa_tanda.sudah(kon, ["daftar:1"]) == set() and not wa_tanda.ada(kon)
        assert wa_tanda.tandai(kon, f"daftar:{s}", s, "akun_admin", KINI)
        assert not wa_tanda.tandai(kon, f"daftar:{s}", s, "akun_admin", KINI)
        for salah in ("daftar:1;DROP", "lain:1", "", "catatan:" + "x" * 41, "bukti:" + "a" * 32 + ":draft",
                      "bukti:" + "a" * 32 + ":setuju:x"):
            with pytest.raises(ValueError):
                wa_tanda.tandai(kon, salah, s, "akun_admin", KINI)
        assert wa_tanda.tandai(kon, "bukti:" + "a" * 36 + ":tolak", s, "akun_admin", KINI)
        assert wa_tanda.sudah(kon, ["bukti:" + "a" * 36 + ":tolak"]) == {"bukti:" + "a" * 36 + ":tolak"}
        assert wa_tanda.sudah(kon, [f"daftar:{s}", "paket:x"]) == {f"daftar:{s}"}
        wa_tanda.hapus_siswa(kon, [s])
        assert wa_tanda.sudah(kon, [f"daftar:{s}"]) == set()


def test_penghapusan_keluarga_membuang_penanda(db):
    import family_deletion
    with database.buka(db) as kon:
        s = _anak(kon)
        wa_tanda.tandai(kon, f"daftar:{s}", s, "akun_admin", KINI)
    family_deletion._ubah_belajar(db, "guru", "akun_" + "d" * 32, "pseudonim-uji")
    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM wa_terkirim").fetchone()[0] == 0


def _orders_db():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE kelas_order (id TEXT, akun_id TEXT, siswa_id INTEGER, paket TEXT, dibuat TEXT, "
                "kedaluwarsa TEXT)")
    kon.execute("CREATE TABLE kelas_verifikasi (id INTEGER PRIMARY KEY, order_id TEXT, keputusan TEXT, dibuat TEXT)")
    kon.execute("CREATE TABLE jadwal_kelompok (id TEXT, nama TEXT)")
    kon.execute("CREATE TABLE jadwal_penempatan (order_id TEXT, kelompok_id TEXT, dibuat TEXT, dibuat_oleh TEXT)")
    for oid in (ORDER_TAGIH, ORDER_PAKET):
        kon.execute("INSERT INTO kelas_order VALUES (?, ?, 1, 'mini', '2026-12-01T00:00:00', '2026-12-30T00:00:00')",
                    (oid, "akun_" + "e" * 32))
    return kon


def test_antrean_turunan_daftar_tagihan_paket_dan_penanda(db, monkeypatch, tanpa_putar):
    akun = "akun_" + "e" * 32
    status = {ORDER_TAGIH: kd.STATUS_BELUM_BAYAR, ORDER_PAKET: kd.STATUS_AKTIF}
    monkeypatch.setattr(ks, "fakta_order", lambda kon, oid: oid)
    monkeypatch.setattr(ks, "status_dari", lambda order, fakta, kini: status[fakta])
    monkeypatch.setattr(wa_antrean, "_paket_selesai_baru",
                        lambda kon, order, kini: "2026-12-15T02:00:00" if order["id"] == ORDER_PAKET else None)
    monkeypatch.setattr(wa_antrean, "_momen_catatan", lambda kini: [])
    monkeypatch.setattr(wa_antrean, "_akun_anak", lambda kon, s: akun)
    monkeypatch.setattr(tautan, "tautan_aktif", lambda s, **k: "tokensintetis")
    with database.buka(db) as kon:
        s = _anak(kon, "Alfa <b>")
        assert s == 1
        _persetujuan(kon, s)
        _persetujuan(kon, _anak(kon, "Lama"), "2026-10-01T00:00:00")   # di luar jendela 14 hari
        _kontak(kon, akun)
        daftar = wa_antrean.antrean(kon, _orders_db(), KINI)
        kunci = [i["kunci"] for i in daftar]
        assert sorted(kunci) == sorted([f"daftar:{s}", f"tagihan:{ORDER_TAGIH}", f"paket:{ORDER_PAKET}"])
        item = next(i for i in daftar if i["momen"] == "daftar")
        assert item["wa"] == WA and "https://jagomat.id/ortu/tokensintetis" in item["teks"]
        assert item["tautan_wa"].startswith("https://wa.me/" + WA)
        assert "#" not in item["teks"]
        # Pesan tagihan langsung membuka kartu tagihan di halaman orang tua (keputusan Pemilik K3, 1 Des 2026).
        tagih = next(i for i in daftar if i["momen"] == "tagihan")
        assert "https://jagomat.id/ortu/tokensintetis#ortu-tagihan-banner" in tagih["teks"]
        assert tagih["url"] == "https://jagomat.id/ortu/tokensintetis"
        wa_tanda.tandai(kon, f"tagihan:{ORDER_TAGIH}", s, "akun_admin", KINI)
        assert f"tagihan:{ORDER_TAGIH}" not in [i["kunci"] for i in wa_antrean.antrean(kon, _orders_db(), KINI)]


def test_tanpa_tautan_atau_tanpa_nomor_tidak_ada_tombol_wa(db, monkeypatch, tanpa_putar):
    monkeypatch.setattr(wa_antrean, "_momen_catatan", lambda kini: [])
    monkeypatch.setattr(wa_antrean, "_akun_anak", lambda kon, s: "akun_" + "e" * 32)
    monkeypatch.setattr(tautan, "tautan_aktif", lambda s, **k: None)
    with database.buka(db) as kon:
        s = _anak(kon)
        _persetujuan(kon, s)
        _kontak(kon, "akun_" + "e" * 32)
        item = wa_antrean.antrean(kon, None, KINI)[0]
        assert item["teks"] is None and item["tautan_wa"] is None and item["wa"] == WA
    monkeypatch.setattr(tautan, "tautan_aktif", lambda s, **k: "tok")
    monkeypatch.setattr(wa_antrean, "_akun_anak", lambda kon, s: None)
    with database.buka(db) as kon:
        item = wa_antrean.antrean(kon, None, KINI)[0]
        assert item["wa"] is None and item["tautan_wa"] is None


def test_catatan_terkirim_terbaru_per_anak_draf_tidak_dibaca(tmp_path, monkeypatch):
    import guru_catatan_dasar as gcd
    monkeypatch.setenv(gcd.ENV_DB, str(tmp_path / "guru-catatan.db"))
    kunci = "kor_" + "f" * 32 + ":"
    guru = "akun_" + "a" * 32

    def catat(ke, siswa, status, dibuat):
        gcd.catat(gcd.bentuk_baris(pertemuan_ref=kunci + str(ke), mulai="2026-12-10T02:00:00", pertemuan_ke=ke,
                                   guru_akun=guru, materi=["Pembulatan"], catatan_anak_ortu={siswa: "Catatan"},
                                   catatan_kelompok=None, status=status, dibuat=dibuat))
    catat(1, 1, "terkirim", "2026-12-10T05:00:00")
    catat(2, 1, "terkirim", "2026-12-17T05:00:00")
    catat(3, 2, "draf", "2026-12-18T05:00:00")
    catat(1, 3, "terkirim", "2026-11-01T05:00:00")        # di luar jendela
    hasil = wa_antrean._momen_catatan(KINI)
    assert [(m["siswa_id"], m["ke"]) for m in hasil] == [(1, 2)]
    assert wa_antrean._momen_catatan.__name__ and hasil[0]["kunci"].startswith("catatan:")


def test_paket_selesai_baru_hanya_bila_pertemuan_terakhir_berakhir_dalam_jendela(monkeypatch):
    import guru_pertemuan_ortu as ortu
    monkeypatch.setattr(ortu, "_penempatan_order", lambda kon, oid: {"order_id": oid})
    baris = {"isi": []}
    monkeypatch.setattr(ortu, "_pertemuan_semua", lambda kon, p: baris["isi"])
    order = {"id": ORDER_PAKET}
    baris["isi"] = [{"ke": k, "mulai": f"2026-12-{k + 5:02d}T02:00:00", "menit": 90} for k in range(1, 9)]
    assert wa_antrean._paket_selesai_baru(None, order, KINI) == "2026-12-13T02:00:00"
    assert wa_antrean._paket_selesai_baru(None, order, "2026-12-13T03:00:00") is None   # belum berakhir
    baris["isi"] = baris["isi"][:7]
    assert wa_antrean._paket_selesai_baru(None, order, KINI) is None
    baris["isi"] = [{"ke": k, "mulai": f"2026-11-{k:02d}T02:00:00", "menit": 90} for k in range(1, 9)]
    assert wa_antrean._paket_selesai_baru(None, order, KINI) is None                      # lewat 14 hari


def test_momen_bukti_dari_keputusan_dalam_jendela_tanpa_bukti_belum_diputus():
    kon = _orders_db()
    kon.execute("INSERT INTO kelas_verifikasi VALUES (1, ?, 'setuju', '2026-12-18T05:00:00')", (ORDER_TAGIH,))
    kon.execute("INSERT INTO kelas_verifikasi VALUES (2, ?, 'tolak', '2026-12-19T05:00:00')", (ORDER_PAKET,))
    kon.execute("INSERT INTO kelas_verifikasi VALUES (3, ?, 'setuju', '2026-11-01T05:00:00')", ("kor_" + "c" * 32,))
    hasil = wa_antrean._momen_bukti(kon, KINI)
    assert [(m["kunci"], m["momen"], m["siswa_id"]) for m in hasil] == [
        (f"bukti:{ORDER_TAGIH}:setuju", "bukti_setuju", 1),
        (f"bukti:{ORDER_PAKET}:tolak", "bukti_tolak", 1),
    ]
    assert all(wa_tanda.kunci_sah(m["kunci"]) for m in hasil)
    assert wa_antrean.LABEL["bukti_setuju"] and "{" in wa_antrean.TEMPLAT["bukti_tolak"]


# --- templat yang bisa diganti admin -------------------------------------------------------

def test_templat_wajib_nama_dan_url_dan_penanda_asing_ditolak():
    import wa_templat
    assert wa_templat.periksa("  Halo {nama}, lihat {url} pertemuan {ke}.  ") == "Halo {nama}, lihat {url} pertemuan {ke}."
    for salah in ("Halo {nama}, tanpa tautan sama sekali ya", "Halo anak, lihat {url} di sini sekarang",
                  "Halo {nama} {url} {0.__class__} pesan", "Halo {nama} {url} {nama!r} pesan", "{nama}{url}",
                  "Halo {nama} {url} " + "x" * 700, None):
        with pytest.raises(wa_templat.TemplatTidakSah):
            wa_templat.periksa(salah)


def test_isi_templat_tanpa_format_dan_nilai_tidak_ditafsirkan_ulang():
    import wa_templat
    teks = wa_templat.isi("Halo {nama}, buka {url} ({ke})", {"nama": "{url}", "url": "https://x/ortu/t", "ke": 3})
    assert teks == "Halo {url}, buka https://x/ortu/t (3)"


def test_templat_tersimpan_dipakai_antrean_dan_riwayat_append_only(db, monkeypatch, tanpa_putar):
    import wa_templat
    monkeypatch.setattr(wa_antrean, "_momen_catatan", lambda kini: [])
    monkeypatch.setattr(wa_antrean, "_akun_anak", lambda kon, s: "akun_" + "e" * 32)
    monkeypatch.setattr(tautan, "tautan_aktif", lambda s, **k: "tok")
    with database.buka(db) as kon:
        s = _anak(kon, "Alfa")
        _persetujuan(kon, s)
        _kontak(kon, "akun_" + "e" * 32)
        assert wa_antrean.antrean(kon, None, KINI)[0]["teks"].startswith("Halo Ayah/Bunda Alfa, terima kasih")
        wa_templat.simpan(kon, "daftar", "Selamat datang {nama}! Tautan: {url}", "akun_admin", KINI,
                          momen_sah=frozenset(wa_antrean.LABEL))
        wa_templat.simpan(kon, "daftar", "Halo lagi {nama}, ini tautannya: {url}", "akun_admin", KINI,
                          momen_sah=frozenset(wa_antrean.LABEL))
        item = wa_antrean.antrean(kon, None, KINI)[0]
        assert item["teks"] == "Halo lagi Alfa, ini tautannya: https://jagomat.id/ortu/tok"
        assert kon.execute("SELECT COUNT(*) FROM wa_templat").fetchone()[0] == 2
        with pytest.raises(wa_templat.TemplatTidakSah):
            wa_templat.simpan(kon, "lain", "Halo {nama} tautan {url} ok", "akun_admin", KINI,
                              momen_sah=frozenset(wa_antrean.LABEL))


def test_semua_momen_bertemplat_bisa_disimpan_termasuk_bergaris_bawah(db):
    # Regresi: pola momen lama [a-z]{1,20} menolak bukti_setuju/bukti_tolak walau momen itu bertemplat.
    import wa_templat
    momen_sah = frozenset(wa_antrean.TEMPLAT)
    with database.buka(db) as kon:
        for momen in sorted(momen_sah):
            wa_templat.simpan(kon, momen, "Halo {nama}, lihat tautan {url} ya", "akun_admin", KINI, momen_sah=momen_sah)
        berlaku = wa_templat.berlaku(kon, wa_antrean.TEMPLAT)
    assert {"bukti_setuju", "bukti_tolak"} <= momen_sah
    assert all(berlaku[m] == "Halo {nama}, lihat tautan {url} ya" for m in momen_sah)


def test_momen_berpola_asing_tetap_ditolak_walau_ada_di_daftar_sah(db):
    import wa_templat
    asing = ["Bukti_setuju", "_awal", "a-b", "a b", "a" * 21, "", "bukti1"]
    with database.buka(db) as kon:
        for momen in asing:
            with pytest.raises(wa_templat.TemplatTidakSah):
                wa_templat.simpan(kon, momen, "Halo {nama} tautan {url} ok", "akun_admin", KINI,
                                  momen_sah=frozenset(asing))
        assert not wa_templat.ada(kon) or kon.execute("SELECT COUNT(*) FROM wa_templat").fetchone()[0] == 0


# --- HTTP admin -------------------------------------------------------------------------------

RUTE = "/admin/kelas/pesan-wa"
ITEM = {"kunci": "daftar:1", "momen": "daftar", "siswa_id": 1, "akun": None, "waktu": "2026-12-18T01:00:00",
        "nama": "Anak Alfa", "wa": WA, "url": "https://jagomat.id/ortu/tok",
        "teks": "Halo Ayah/Bunda Anak Alfa https://jagomat.id/ortu/tok",
        "tautan_wa": wa_antrean.tautan_wa(WA, "Halo Ayah/Bunda Anak Alfa https://jagomat.id/ortu/tok")}


@pytest.fixture()
def siap(kidup, monkeypatch):  # noqa: F811
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: KINI)
    antre = {"isi": [dict(ITEM, siswa_id=kidup.a.siswa_id)]}

    def palsu(kon_belajar, kon_jadwal, kini):
        tanda = wa_tanda.sudah(kon_belajar, [i["kunci"] for i in antre["isi"]])
        return [i for i in antre["isi"] if i["kunci"] not in tanda]
    monkeypatch.setattr(wa_antrean, "antrean", palsu)
    return kidup


def _token(cookie, kunci):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pesan_wa_tandai", {"target_id": kunci})}


def _jumlah_tanda():
    with database.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM wa_terkirim").fetchone()[0] if wa_tanda.ada(kon) else 0


def test_gerbang_mati_404_identik_untuk_admin_juga(siap, monkeypatch):
    monkeypatch.setattr(wa_antrean_aturan, "WA_ANTREAN_AKTIF", False)
    cookie = login_admin(siap)
    acuan = minta_admin(siap, "/admin/tidak-ada-sama-sekali", cookie)
    get = minta_admin(siap, RUTE, cookie)
    post = minta_admin(siap, RUTE, cookie, _token(cookie, "daftar:1"))
    assert get[0] == post[0] == acuan[0] == 404 and get[1] == acuan[1] and post[1] == acuan[1]
    assert _jumlah_tanda() == 0


def test_admin_melihat_antrean_privat_dan_menandai_terkirim(siap, monkeypatch):
    monkeypatch.setattr(wa_antrean_aturan, "WA_ANTREAN_AKTIF", True)
    cookie = login_admin(siap)
    kode, isi, tajuk = minta_admin(siap, RUTE, cookie)
    assert kode == 200 and "no-store" in tajuk.get("Cache-Control", "")
    import re
    tag = re.search(r'<a [^>]*href="https://wa\.me/' + WA + r'[^>]*>', isi).group(0)
    assert 'rel="noopener noreferrer"' in tag and 'target="_blank"' in tag
    assert "+62 ••• 7890" in isi and ">" + WA + "<" not in isi
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, _token(cookie, "daftar:1"))
    assert kode == 303 and _jumlah_tanda() == 1
    kode, isi, _ = minta_admin(siap, RUTE, cookie)
    assert "wa.me" not in isi and "Semua pesan sudah terkirim" in isi


def test_tanpa_csrf_kunci_asing_dan_bukan_admin_tanpa_tulis(siap, monkeypatch):
    monkeypatch.setattr(wa_antrean_aturan, "WA_ANTREAN_AKTIF", True)
    cookie = login_admin(siap)
    assert minta_admin(siap, RUTE, cookie, {"x": "1"})[0] in (400, 403)
    assert minta_admin(siap, RUTE, cookie, _token(cookie, "paket:" + "c" * 20))[0] == 404
    assert minta_admin(siap, RUTE, cookie, _token(cookie, "lain:1"))[0] == 400
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", siap.a.akun)
    kode, isi, _ = minta_mentah(siap, RUTE, siap.a.akun)
    assert (kode, isi) == (acuan[0], acuan[1])
    assert _jumlah_tanda() == 0


def test_integrasi_tagihan_dari_order_nyata_lalu_hilang_setelah_disetujui(kidup, tanpa_putar):  # noqa: F811
    """Tanpa monkeypatch penurunan: skema kelas/jadwal nyata, akun murid nyata, kontak nyata."""
    import admin_store
    import kelas_putusan
    import kelas_store
    import kontak_akun
    import schema_jadwal
    import wa_antrean_admin_http
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    murid = buat_murid(kidup, "murid-wa", "Anak Wa")
    assert buat(kidup, murid, "mini")[0] == 303
    order_id = order_terakhir()["id"]
    with database.buka() as kon:
        kontak_akun.simpan(kon, murid.id_akun, WA, pesanan_alur.waktu_sekarang())
    daftar = wa_antrean_admin_http._antrean(pesanan_alur.waktu_sekarang())
    item = next(i for i in daftar if i["kunci"] == f"tagihan:{order_id}")
    assert item["momen"] == "tagihan" and item["wa"] == WA and item["siswa_id"] == murid.siswa_id
    assert unggah(kidup, murid, kode="mini")[0] == 303
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_putusan.setujui(kon, order_id, ADMIN, AWAL, bukti_dilihat=bukti_terakhir(order_id))
    kunci = [i["kunci"] for i in wa_antrean_admin_http._antrean(pesanan_alur.waktu_sekarang())]
    assert f"tagihan:{order_id}" not in kunci and f"paket:{order_id}" not in kunci


def _token_templat(cookie, momen):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pesan_wa_templat", {"target_id": momen})}


def _jumlah_templat():
    import wa_templat
    with database.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM wa_templat").fetchone()[0] if wa_templat.ada(kon) else 0


def test_admin_mengganti_templat_dan_isian_buruk_ditolak(siap, monkeypatch):
    import wa_templat
    monkeypatch.setattr(wa_antrean_aturan, "WA_ANTREAN_AKTIF", True)
    cookie = login_admin(siap)
    kode, isi, _ = minta_admin(siap, RUTE, cookie)
    assert kode == 200 and 'href="/admin/templat-pesan"' in isi and "dipindah ke Konten" not in isi
    assert 'action="/admin/kelas/pesan-wa/templat"' not in isi
    kode, isi, _ = minta_admin(siap, "/admin/templat-pesan", cookie)
    assert kode == 200 and "Templat pesan" in isi and 'action="/admin/kelas/pesan-wa/templat"' in isi
    rute = RUTE + "/templat"
    kode, _isi, tajuk = minta_admin(siap, rute, cookie, {**_token_templat(cookie, "paket"),
                                                         "teks": "Paket {nama} selesai, lihat {url} ya"})
    assert kode == 303 and _jumlah_templat() == 1
    with database.buka() as kon:
        assert wa_templat.berlaku(kon, wa_antrean.TEMPLAT)["paket"] == "Paket {nama} selesai, lihat {url} ya"
    assert minta_admin(siap, rute, cookie, {**_token_templat(cookie, "paket"), "teks": "tanpa penanda wajib sama sekali"})[0] == 400
    assert minta_admin(siap, rute, cookie, {**_token_templat(cookie, "asing"), "teks": "Halo {nama} lihat {url} ok"})[0] == 400
    assert minta_admin(siap, rute, cookie, {"teks": "Halo {nama} lihat {url} ok"})[0] in (400, 403)
    assert minta_admin(siap, rute, cookie, {**_token_templat(cookie, "paket"), "teks": "Halo {nama} {url} ok",
                                            "momen": "daftar"})[0] == 400
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", siap.a.akun)
    kode, isi, _ = minta_mentah(siap, rute, siap.a.akun, {"teks": "x"})
    assert kode == acuan[0] == 404
    assert _jumlah_templat() == 1
    monkeypatch.setattr(wa_antrean_aturan, "WA_ANTREAN_AKTIF", False)
    assert minta_admin(siap, rute, cookie, {**_token_templat(cookie, "paket"), "teks": "Halo {nama} {url} lagi"})[0] == 404
    assert _jumlah_templat() == 1
