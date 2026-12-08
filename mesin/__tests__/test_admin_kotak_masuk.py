"""Kotak masuk pembayaran (F2): daftar tiga jenis + halaman Detail tagihan + pengalihan URL lama.

Yang dibuktikan: saringan jenis/status memakai kunci `?status=` lama, jumlah chip dihitung dari data yang sama, urutan
(menunggu verifikasi terlama di atas, status lain terbaru di atas), paginasi 8 baris, tombol "Periksa" menuju rute
verifikasi per jenis, tidak ada kontak WhatsApp, jenis yang gagal dibaca dilaporkan tanpa mengosongkan jenis lain,
`/admin/pembayaran` dan `/admin/langganan` 303 ke Kotak masuk (detail Langganan Harian tetap 200), non-admin tetap 404
identik, dan halaman Detail tagihan memakai kerangka Ringkasan/Bukti/Perjalanan dengan refund di zona bahaya.

Data sintetis. Bagian pembaca memakai DB admin + DB belajar nyata (pola `test_admin_pembayaran.py`); bagian HTTP
menyuntikkan baris sintetis ke pembaca supaya ketiga jenis bisa diuji tanpa tiga ledger terpasang di server uji.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

import admin_pages
import admin_pembayaran_pages as ui
import admin_pembayaran_semua as S
import admin_tagihan_pages as tp
import auth
import database
import harian_langganan_putusan as hp
import harian_langganan_store as hs
import kelas_kit as kk
from admin_pesanan_kit import login_admin, minta_admin, order_lunas
from bukti_kit import JPEG
from cek_http_kit import AKUN_A, AKUN_MURID
from harian_kit import buat, buat_murid, hidup, jam, mati, minta_mentah, server, unggah  # noqa: F401
from kelas_kit import db_kelas, kon_kelas  # noqa: F401
from pesanan_http_kit import bayar, keluarga, tertutup  # noqa: F401

T0 = "2026-11-23T03:00:00"
ADMIN = "admin_sintetis"
KOTAK = "/admin/pesanan"
PETA_MENUNGGU = "ord_" + "a" * 32
PETA_LUNAS = "ord_" + "b" * 32
HARIAN_MENUNGGU = "hor_" + "c" * 32
KELAS_BELUM = "kor_" + "d" * 32


def _baris(jenis, oid, status, dibuat, **ganti):
    return S.BarisBayar(jenis=jenis, order_id=oid, nominal=ganti.pop("nominal", 49007), status=status,
                        dibuat=dibuat, **ganti)


def _render(baris, **ganti):
    arg = {"jenis": None, "status": "menunggu", "halaman": 1, "total": len(baris),
           "hitungan_jenis": S.hitung_jenis(baris), "hitungan_status": S.hitung_status(baris),
           "sekarang": 1_800_000_000.0}
    arg.update(ganti)
    return ui.halaman(tuple(baris), **arg)


# --- pembaca: tiga jenis, saringan, dan hitungan ------------------------------------------------

@pytest.fixture
def belajar(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    monkeypatch.setattr(auth, "BERKAS_SANDI", tmp_path / "tidak-ada-sandi.json")
    with database.buka(jalur) as kon:
        yield kon


def _anak(kon, nama="Anak Uji"):
    sid = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return sid


def test_pembaca_tiga_jenis_bisa_disaring_jenis_dan_status(belajar, db_kelas, kon_kelas):
    harian = hs.buat_tagihan(belajar, _anak(belajar), "bulanan", T0)["order_id"]
    kelas, _bukti = kk.menunggu(kon_kelas)
    peta_lunas = kk.peta_lunas(kon_kelas, 9)
    baris, gagal = S.baca(db_kelas, kk.SESUDAH_UPLOAD)
    assert gagal == ()
    assert {b.jenis for b in baris} == {S.JENIS_PETA, S.JENIS_HARIAN, S.JENIS_KELAS}
    # Jenis: saringan per jenis mengembalikan hanya jenis itu.
    assert [b.order_id for b in S.saring_jenis(baris, S.JENIS_HARIAN)] == [harian]
    assert [b.order_id for b in S.saring_jenis(baris, S.JENIS_KELAS)] == [kelas.order_id]
    assert S.hitung_jenis(baris)[S.JENIS_PETA] == 1 and S.hitung_jenis(baris)[None] == len(baris)
    # Status: kunci lama dipertahankan; "belum_bayar" = menunggu pembayaran, "menunggu" = menunggu verifikasi.
    assert [b.order_id for b in S.saring_status(baris, "belum_bayar")] == [harian]
    assert [b.order_id for b in S.saring_status(baris, "menunggu")] == [kelas.order_id]
    assert [b.order_id for b in S.saring_status(baris, "dibayar")] == [peta_lunas]
    assert len(S.saring_status(baris, "semua")) == len(baris)
    assert S.hitung_status(baris, S.JENIS_HARIAN) == {"menunggu": 0, "belum_bayar": 1, "dibayar": 0,
                                                      "ditolak": 0, "kedaluwarsa": 0, "semua": 1}
    with pytest.raises(ValueError):
        S.saring_jenis(baris, "cambridge")
    with pytest.raises(ValueError):
        S.saring_status(baris, "lunas")


def test_pembaca_membawa_paket_jumlah_bukti_dan_waktu_unggah(belajar, db_kelas, kon_kelas):
    harian = hs.buat_tagihan(belajar, _anak(belajar), "bulanan", T0)["order_id"]
    hs.catat_bukti(belajar, 1, "image/png", 100, "%064x" % 1, "%032x" % 1, T0)
    baris, _gagal = S.baca(db_kelas, T0)
    item = next(b for b in baris if b.order_id == harian)
    assert (item.paket, item.jumlah_bukti, item.diunggah) == ("Bulanan", 1, T0)


def test_urutan_menunggu_verifikasi_terlama_di_atas_lain_terbaru_di_atas():
    baris = (
        _baris(S.JENIS_PETA, PETA_LUNAS, S.S_LUNAS, "2026-11-20T10:00:00"),
        _baris(S.JENIS_KELAS, KELAS_BELUM, S.S_MENUNGGU, "2026-11-21T10:00:00", diunggah="2026-11-22T10:00:00"),
        _baris(S.JENIS_HARIAN, HARIAN_MENUNGGU, S.S_MENUNGGU, "2026-11-20T10:00:00", diunggah="2026-11-20T12:00:00"),
    )
    assert [b.order_id for b in S.urutkan(baris)] == [HARIAN_MENUNGGU, KELAS_BELUM, PETA_LUNAS]


def test_paginasi_8_baris_dan_tautan_hal_mempertahankan_saringan():
    baris = [_baris(S.JENIS_PETA, "ord_%032x" % n, S.S_LUNAS, "2026-11-%02dT10:00:00" % (n % 28 + 1))
             for n in range(1, 31)]
    terurut = S.urutkan(baris)
    assert ui.PER_HALAMAN == 8
    assert len(S.halaman_baris(terurut, 1, ui.PER_HALAMAN)) == 8
    assert len(S.halaman_baris(terurut, 4, ui.PER_HALAMAN)) == 6
    isi = _render(terurut[:8], jenis=S.JENIS_PETA, status="dibayar", total=len(terurut))
    assert "Halaman 1 dari 4 · 30 pembayaran" in isi
    assert 'href="/admin/pesanan?jenis=peta&amp;status=dibayar&amp;hal=2"' in isi
    kosong = _render((), jenis=S.JENIS_PETA, status="dibayar", total=0)
    assert ui.COPY_KOSONG_JUDUL in kosong and ui.COPY_TAMPILKAN_SEMUA in kosong


# --- renderer: chip, tombol per jenis, kontak, peringatan ---------------------------------------

def test_chip_jenis_dan_status_berlabel_dengan_jumlah_dari_data_yang_sama():
    baris = (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),
             _baris(S.JENIS_HARIAN, HARIAN_MENUNGGU, S.S_BELUM_BAYAR, T0),
             _baris(S.JENIS_KELAS, KELAS_BELUM, S.S_MENUNGGU, T0))
    isi = _render(baris)
    assert '<span class="admin-meta admin-chip-judul">Jenis</span>' in isi and '<span class="admin-meta admin-chip-judul">Status</span>' in isi
    assert re.search(r'href="/admin/pesanan\?jenis=peta">Peta Kemampuan<span class="admin-cnt">1</span>', isi)
    assert re.search(r'href="/admin/pesanan\?jenis=semua"', isi) is None       # "Semua" jenis = tanpa parameter
    assert re.search(r'aria-current="true" href="/admin/pesanan\?status=menunggu"', isi)
    assert re.search(r'href="/admin/pesanan\?status=dibayar">Lunas<span class="admin-cnt">0</span>', isi)


def test_tombol_periksa_menuju_verifikasi_jenisnya_dan_detail_ke_tagihan():
    baris = (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),
             _baris(S.JENIS_HARIAN, HARIAN_MENUNGGU, S.S_MENUNGGU, T0),
             _baris(S.JENIS_KELAS, KELAS_BELUM, S.S_MENUNGGU, T0),
             _baris(S.JENIS_KELAS, "kor_" + "e" * 32, S.S_LUNAS, T0))
    isi = _render(baris, status="semua")
    for jalur in ("/admin/pesanan/verifikasi?order=" + PETA_MENUNGGU,
                  "/admin/langganan/verifikasi?order=" + HARIAN_MENUNGGU,
                  "/admin/kelas/verifikasi?order=" + KELAS_BELUM):
        assert 'href="%s"' % jalur in isi
    assert 'href="/admin/pesanan/tagihan?kode=kor_' + "e" * 32 + '"' in isi
    assert 'class="admin-tombol admin-tombol-kecil" href="/admin/kelas/verifikasi?order=' + KELAS_BELUM in isi
    assert ui.COPY_PERIKSA in isi and ui.COPY_DETAIL in isi


def test_tabel_kartu_dengan_label_sel_dan_tanpa_nomor_whatsapp():
    baris = (_baris(S.JENIS_HARIAN, HARIAN_MENUNGGU, S.S_MENUNGGU, T0, nama_anak="Anak Uji", siswa_id=7,
                    paket="Bulanan", jumlah_bukti=2),)
    isi = _render(baris, sekarang=1_800_000_000.0)
    assert 'class="admin-tabel admin-tabel-kartu"' in isi
    for label in ("Anak", "Jenis", "Nominal", "Menunggu", "Status", "Aksi"):
        assert 'data-l="%s"' % label in isi
    assert "Anak Uji (#7)" in isi and "bukti ke-2" in isi and 'class="admin-umur admin-umur-telat"' in isi
    assert re.search(r"(\+62|62|0)8\d{7,}", isi) is None


def test_peringatan_jenis_gagal_tampil_di_atas_tabel():
    isi = _render((_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),), gagal=(S.JENIS_KELAS,))
    assert 'role="alert"' in isi and "Paket Belajar" in isi
    assert isi.index('role="alert"') < isi.index("<table")                    # peringatan di atas tabel


def test_kosong_dengan_tautan_tampilkan_semua_dan_kosong_total_tanpa_tautan():
    isi = _render((), status="ditolak")
    assert ui.COPY_KOSONG_JUDUL in isi and 'href="/admin/pesanan?status=semua"' in isi
    semua = _render((), status="semua")
    assert ui.COPY_KOSONG_SEMUA in semua and ui.COPY_TAMPILKAN_SEMUA not in semua


# --- HTTP: pengalihan URL lama ------------------------------------------------------------------

def test_303_pembayaran_status_lama_dipetakan_dan_langganan_ke_kotak_masuk(hidup):
    admin = login_admin(hidup)
    for lama, harap in (("", "semua"), ("?status=menunggu", "menunggu"), ("?status=belum_bayar", "belum_bayar"),
                        ("?status=dibayar", "dibayar"), ("?status=ditolak", "ditolak")):
        kode, isi, tajuk = minta_admin(hidup, "/admin/pembayaran" + lama, admin)
        assert (kode, isi) == (303, "") and tajuk["Location"] == "/admin/pesanan?status=" + harap
    kode, isi, tajuk = minta_admin(hidup, "/admin/langganan", admin)
    assert (kode, isi, tajuk["Location"]) == (303, "", "/admin/pesanan?jenis=harian")


def test_303_langganan_meneruskan_banner_hasil_dan_menolak_hasil_asing(hidup):
    admin = login_admin(hidup)
    kode, _isi, tajuk = minta_admin(hidup, "/admin/langganan?hasil=verifikasi_setuju", admin)
    assert (kode, tajuk["Location"]) == (303, "/admin/pesanan?jenis=harian&hasil=verifikasi_setuju")
    acuan = minta_admin(hidup, "/admin/tidak-ada", admin)
    assert minta_admin(hidup, "/admin/langganan?hasil=sembarang", admin)[:2] == acuan[:2]
    assert minta_admin(hidup, "/admin/pembayaran?status=bukan", admin)[:2] == acuan[:2]
    assert minta_admin(hidup, "/admin/pembayaran?status=dibayar&x=1", admin)[:2] == acuan[:2]


def test_303_non_admin_dan_anonim_tetap_404_identik(hidup):
    for akun in (None, AKUN_A, AKUN_MURID):
        for jalur in ("/admin/pembayaran", "/admin/pembayaran?status=dibayar", "/admin/langganan"):
            acuan = minta_mentah(hidup, "/admin/tidak-ada", akun)
            assert minta_mentah(hidup, jalur, akun)[:2] == acuan[:2]
            assert acuan[0] in (401, 403, 404)


def test_detail_verifikasi_langganan_harian_tetap_200(hidup):
    admin = login_admin(hidup)
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    assert buat(hidup, murid)[0] == 303 and unggah(hidup, murid, JPEG)[0] == 303
    with hidup.buka() as kon:
        oid = kon.execute("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC").fetchone()[0]
    kode, isi, _t = minta_admin(hidup, "/admin/langganan/verifikasi?order=" + oid, admin)
    assert kode == 200 and 'action="/admin/langganan/setujui"' in isi


# --- HTTP: Kotak masuk dengan tiga jenis --------------------------------------------------------

def _tiga_jenis():
    return (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, "2026-11-22T10:00:00",
                   nama_anak="Anak Peta", siswa_id=1, jumlah_bukti=1, diunggah="2026-11-22T11:00:00"),
            _baris(S.JENIS_HARIAN, HARIAN_MENUNGGU, S.S_MENUNGGU, "2026-11-21T10:00:00",
                   nama_anak="Anak Harian", siswa_id=2, paket="Bulanan", nominal=39798,
                   jumlah_bukti=1, diunggah="2026-11-21T11:00:00"),
            _baris(S.JENIS_KELAS, KELAS_BELUM, S.S_BELUM_BAYAR, "2026-11-20T10:00:00",
                   nama_anak="Anak Kelas", siswa_id=3, paket="Private", nominal=640123))


def _suntik(monkeypatch, gagal=()):
    """Ganti pembaca + pelengkap nama dengan data sintetis tiga jenis (tanpa tiga ledger di server uji)."""
    monkeypatch.setattr(S, "baca", lambda *_a, **_k: (_tiga_jenis(), tuple(gagal)))
    monkeypatch.setattr(S, "lengkapi_anak_akun", lambda baris, _path: tuple(baris))


def test_http_kotak_masuk_tiga_jenis_chip_urutan_dan_tombol_per_jenis(hidup, monkeypatch):
    _suntik(monkeypatch)
    admin = login_admin(hidup)
    kode, isi, _t = minta_admin(hidup, KOTAK + "?status=semua", admin)
    assert kode == 200
    assert "Kotak masuk" in isi and "Semua pembayaran dalam satu daftar" in isi
    for teks in ("Anak Peta (#1)", "Anak Harian (#2)", "Anak Kelas (#3)", "Bulanan", "Private"):
        assert teks in isi
    assert 'href="/admin/pesanan/verifikasi?order=' + PETA_MENUNGGU + '"' in isi
    assert 'href="/admin/langganan/verifikasi?order=' + HARIAN_MENUNGGU + '"' in isi
    # Urutan: menunggu verifikasi terlama dulu (harian 21 Nov, lalu peta 22 Nov), baru status lain.
    assert isi.index("Anak Harian (#2)") < isi.index("Anak Peta (#1)") < isi.index("Anak Kelas (#3)")
    # Jumlah chip status dari data (menunggu 2, belum_bayar 1, semua 3).
    assert re.search(r'href="/admin/pesanan\?status=menunggu"[^>]*>Menunggu verifikasi'
                     r'<span class="admin-cnt[^"]*">2</span>', isi)
    assert re.search(r'href="/admin/pesanan\?status=belum_bayar">Menunggu pembayaran'
                     r'<span class="admin-cnt">1</span>', isi)
    assert re.search(r'href="/admin/pesanan\?status=semua">Semua<span class="admin-cnt">3</span>', isi)


def test_http_saringan_jenis_dan_status_memilah_baris(hidup, monkeypatch):
    _suntik(monkeypatch)
    admin = login_admin(hidup)
    isi = minta_admin(hidup, KOTAK + "?jenis=harian", admin)[1]
    assert "Anak Harian (#2)" in isi and "Anak Peta (#1)" not in isi and "Anak Kelas (#3)" not in isi
    isi = minta_admin(hidup, KOTAK + "?status=belum_bayar", admin)[1]
    assert "Anak Kelas (#3)" in isi and "Anak Harian (#2)" not in isi
    isi = minta_admin(hidup, KOTAK + "?jenis=kelas&status=belum_bayar", admin)[1]
    assert "Anak Kelas (#3)" in isi
    assert minta_admin(hidup, KOTAK + "?jenis=cambridge", admin)[:2] == \
        minta_admin(hidup, "/admin/tidak-ada", admin)[:2]


def test_http_satu_jenis_gagal_dilaporkan_tanpa_mengosongkan_jenis_lain(hidup, monkeypatch):
    _suntik(monkeypatch, (S.JENIS_KELAS,))
    admin = login_admin(hidup)
    kode, isi, _t = minta_admin(hidup, KOTAK, admin)
    assert kode == 200 and "Paket Belajar" in isi and 'role="alert"' in isi
    assert "Anak Peta (#1)" in isi and "Anak Harian (#2)" in isi


def test_http_503_hanya_bila_ketiga_jenis_tak_terbaca(hidup, monkeypatch):
    monkeypatch.setattr(S, "baca", lambda *_a, **_k: ((), tuple(S.KODE_JENIS)))
    admin = login_admin(hidup)
    kode, isi, _t = minta_admin(hidup, KOTAK, admin)
    assert kode == 503 and "Daftar pembayaran tidak bisa dimuat" in isi and "Coba lagi" in isi and "Traceback" not in isi


def test_http_baris_tanpa_nomor_whatsapp_atau_kolom_akun_login(hidup, monkeypatch):
    _suntik(monkeypatch)
    admin = login_admin(hidup)
    isi = minta_admin(hidup, KOTAK, admin)[1]
    assert re.search(r"(\+62|62|0)8\d{7,}", isi) is None
    assert 'data-l="Akun"' not in isi                    # kolom akun login tidak ada di Kotak masuk


# --- HTTP: halaman Detail tagihan ---------------------------------------------------------------

def test_tagihan_peta_ringkasan_bukti_perjalanan_dan_refund_di_zona_bahaya(bayar):  # noqa: F811
    admin = login_admin(bayar)
    order, _trx = order_lunas(bayar, admin)
    kode, isi, _t = minta_admin(bayar, KOTAK + "/tagihan?kode=" + order["order_id"], admin)
    assert kode == 200
    assert "Tagihan · " in isi and "<h2>Ringkasan</h2>" in isi
    assert 'role="tablist"' in isi and "Bukti (" in isi and "Perjalanan" in isi
    assert "<h2>Bukti</h2>" not in isi and "<h2>Perjalanan</h2>" not in isi  # hanya tab terpilih yang dirender
    # Refund yang sudah ada pindah ke zona bahaya (tab Ringkasan); form + handler tidak berubah.
    assert 'class="admin-kartu admin-zona-bahaya"' in isi and 'action="/admin/pesanan/refund"' in isi
    assert 'name="reauth"' in isi
    assert tp.COPY_JUDUL % "" in isi
    _kode, bukti, _t = minta_admin(bayar, KOTAK + "/tagihan?kode=" + order["order_id"] + "&tab=bukti", admin)
    # Order tanpa bukti: kalimat kosong, tanpa tabel (tabel bukti dites di test_admin_tagihan_tab.py).
    assert tp.COPY_BUKTI_KOSONG in bukti and "<h2>Bukti</h2>" not in bukti
    assert 'class="admin-tabel admin-tabel-kartu"' not in bukti
    assert 'action="/admin/pesanan/refund"' not in bukti  # zona refund hanya di tab Ringkasan


def test_tagihan_langganan_harian_memakai_kerangka_sama_tanpa_form_refund(hidup):  # noqa: F811
    admin = login_admin(hidup)
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    assert buat(hidup, murid)[0] == 303 and unggah(hidup, murid, JPEG)[0] == 303
    with hidup.buka() as kon:
        oid = kon.execute("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC").fetchone()[0]
    kode, isi, _t = minta_admin(hidup, KOTAK + "/tagihan?kode=" + oid, admin)
    assert kode == 200
    assert "Anak Alfa (#%d)" % murid.siswa_id in isi
    assert "<h2>Ringkasan</h2>" in isi and "<h2>Bukti</h2>" not in isi
    assert "Latihan Harian" in isi and "Bulanan" in isi
    assert 'action="/admin/pesanan/refund"' not in isi                  # refund Peta saja, tanpa pintu samping
    _kode, bukti, _t = minta_admin(hidup, KOTAK + "/tagihan?kode=" + oid + "&tab=bukti", admin)
    assert 'href="/admin/langganan/verifikasi?order=%s"' % oid in bukti and "<h2>Bukti</h2>" not in bukti  # menunggu: Buka ke verifikasi


def test_tagihan_kode_tak_dikenal_atau_tak_ada_404_identik(hidup):  # noqa: F811
    admin = login_admin(hidup)
    acuan = minta_admin(hidup, "/admin/tidak-ada", admin)
    for kode in ("", "?kode=", "?kode=kel_1", "?kode=x&y=1", "?kode=hor_" + "A" * 32):
        assert minta_admin(hidup, KOTAK + "/tagihan" + kode, admin)[:2] == acuan[:2]
    # Kode berbentuk sah tetapi tidak ada: 404 juga (skema jenisnya sudah terpasang karena ada satu order).
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    assert buat(hidup, murid)[0] == 303
    assert minta_admin(hidup, KOTAK + "/tagihan?kode=hor_" + "0" * 32, admin)[:2] == acuan[:2]


def test_tagihan_non_admin_404_identik(hidup):  # noqa: F811
    jalur = KOTAK + "/tagihan?kode=hor_" + "0" * 32
    for akun in (None, AKUN_A, AKUN_MURID):
        assert minta_mentah(hidup, jalur, akun)[:2] == minta_mentah(hidup, "/admin/tidak-ada", akun)[:2]


# --- menu: id section tetap ---------------------------------------------------------------

def test_id_section_lama_tetap_ada_dan_menunjuk_kotak_masuk():
    peta = {sid: jalur for sid, _label, jalur in admin_pages.SECTION}
    assert peta["pesanan"] == KOTAK and peta["pembayaran"] == "/admin/pembayaran"
    assert admin_pages.MENU_INDUK["pembayaran"] == "pesanan"
    assert admin_pages.MENU_INDUK["langganan_harian"] == "pesanan"


def test_tidak_ada_sql_tulis_di_pembaca_kotak_masuk():
    for modul in (S, ui):
        sumber = Path(modul.__file__).read_text(encoding="utf-8").upper()
        for tulis in ("INSERT ", "UPDATE ", "DELETE ", "DROP "):
            assert tulis not in sumber


# --- Ikut mockup (4 Des 2026): tata letak Kotak masuk; perilaku dikunci oleh tes di atas ---------

def _iso_utc_naif(detik: float) -> str:
    return datetime.fromtimestamp(detik, timezone.utc).replace(tzinfo=None).isoformat()


def test_kotak_cari_label_di_atas_input_penuh_dengan_tombol_garis_di_kanan():
    isi = ui.form_cari("", None, "menunggu", "csrf-uji")
    assert 'class="admin-form-cari admin-cari-kotak"' in isi
    assert '<button class="admin-tombol admin-tombol-sekunder" type="submit">Cari</button>' in isi
    assert 'name="q"' in isi and ui.COPY_CARI_CONTOH in isi


def test_kepala_kartu_tabel_dihapus_dan_pager_hanya_bila_lebih_satu_halaman():
    isi = _render((_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),))
    assert "admin-kartu-kepala" not in isi and "tampil</span>" not in isi
    assert 'class="admin-kartu admin-kartu-tabel admin-masuk-tabel"' in isi
    assert "Halaman 1 dari 1" not in isi  # pager hanya bila lebih dari satu halaman (ikut mockup)


def test_menunggu_lewat_24_jam_ditandai_telat_dan_yang_baru_tidak():
    sekarang = 1_800_000_000.0
    lewat = _iso_utc_naif(sekarang - (ui.JAM_MENUNGGU_TELAT + 1) * 3600)
    baru = _iso_utc_naif(sekarang - 3600)
    baris = (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, lewat),
             _baris(S.JENIS_PETA, PETA_LUNAS, S.S_MENUNGGU, baru))
    isi = _render(baris)
    assert ui.JAM_MENUNGGU_TELAT == 24
    assert isi.count('class="admin-umur admin-umur-telat"') == 1


def test_baris_layanan_hanya_muncul_bila_pembayaran_ditutup_atau_rekening_kosong():
    dasar = dict(jenis=None, status="semua", halaman=1, total=0, hitungan_jenis={}, hitungan_status={},
                 sekarang=1_800_000_000.0)
    normal = ui.halaman([], gerbang_terbuka=True, rekening_terisi=True, **dasar)
    assert "Sakelar fitur" not in normal and "Pembayaran dibuka" not in normal
    tutup = ui.halaman([], gerbang_terbuka=False, rekening_terisi=True, **dasar)
    assert '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/sakelar">Sakelar fitur</a>' in tutup
    assert "Pembayaran ditutup" in tutup and 'class="admin-tautan"' not in tutup


def test_label_jenis_dan_status_di_baris_chip_berlabel_tetap():
    dasar = dict(jenis=None, status="semua", halaman=1, total=0, hitungan_jenis={}, hitungan_status={},
                 sekarang=1_800_000_000.0)
    isi = ui.halaman([], gerbang_terbuka=True, rekening_terisi=True, **dasar)
    assert 'class="admin-meta admin-chip-judul">Jenis</span>' in isi
    assert 'class="admin-meta admin-chip-judul">Status</span>' in isi


def test_detail_jadi_tombol_kecil_dan_status_ditolak_ringkas_s1():
    baris = (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),
             _baris(S.JENIS_KELAS, "kor_" + "e" * 32, S.S_DITOLAK, T0))
    isi = _render(baris, status="semua")
    assert 'admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/pesanan/tagihan?kode=kor_' in isi
    assert '>Ditolak</span>' in isi and "menunggu unggah ulang" not in isi


def test_chip_menunggu_verifikasi_diberi_penanda_perhatian_saat_ada_isinya_s1():
    baris = (_baris(S.JENIS_PETA, PETA_MENUNGGU, S.S_MENUNGGU, T0),)
    isi = _render(baris, status="semua")
    assert re.search(r'status=menunggu"[^>]*>Menunggu verifikasi<span class="admin-cnt admin-cnt-perhatian">1</span>', isi)
    kosong = _render((), status="semua")
    assert "admin-cnt-perhatian" not in kosong
