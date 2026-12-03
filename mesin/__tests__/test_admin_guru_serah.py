"""Serah-terima jadwal sebelum guru dinonaktifkan (P9-4 / KP-35): daftar butir, pindah Private, guard 409, Mini hanya tampil.

Data sintetis. Hanya jadwal yang BELUM mulai yang dipindah; tiap order satu transaksi; tujuan = guru aktif, bukan guru asal,
dan kosong di semua pertemuan (dihitung ulang server). Mini tidak dipindah otomatis (honor sesi lalu ikut kelompok).
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import admin_guru_serah as sr
import admin_guru_serah_pages as srui
import admin_guru_status_http as st
import admin_penempatan_http as aph
import admin_store
import auth
import guru_izin
import guru_jadwal_tetap_dasar as tetap
import guru_status
import jadwal_admin_http as jah
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import lembaga_store
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, AKUN_B, SANDI_ADMIN, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_sisa_mockup_admin_http import DIBUAT, _aktif_private, _kunci_admin, _token, admin_store_buka

BLOK = ";".join("%d@900-1200" % h for h in range(1, 7))     # Senin-Sabtu 15.00-20.00 WIB
KINI = kelas_kit.KINI
NONAKTIFKAN = "/admin/guru/nonaktifkan"
PINDAH, PINDAH_SEMUA = srui.RUTE_PINDAH, srui.RUTE_PINDAH_SEMUA


def _id(nama: str) -> str:
    return auth.cari_akun(nama)["id_akun"]


def _jadwal_tetap(nama: str) -> None:
    tetap.tetapkan_admin(guru_akun=_id(nama), blok=BLOK, admin_akun=_id(AKUN_ADMIN[0]), dibuat=DIBUAT)


@pytest.fixture()
def siap(kidup, tmp_path, monkeypatch):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv("GURU_JADWAL_TETAP_DB", str(tmp_path / "guru-jadwal-tetap.db"))
    monkeypatch.setattr(aph, "_kini", lambda: KINI)
    monkeypatch.setattr(st, "_kini", lambda: KINI)
    for nama in ("guru-x", "guru-y"):
        auth.tambah_akun(nama, "sandi-" + nama + "-panjang-123", "guru")
    _jadwal_tetap("guru-b")                  # satu-satunya guru berjadwal saat order ditempatkan: guru-b = pemegang
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


def _tempatkan(siap, admin, siswa: int = 1, n: int = 1) -> str:
    oid = _aktif_private(siswa=siswa, n=n)
    assert _kunci_admin(siap, admin, oid) == 303
    return oid


def _serah(guru: str = "guru-b", kini: str = KINI, guru_sah=None):
    guru_sah = jah.guru_map() if guru_sah is None else guru_sah
    with admin_store_buka() as kon:
        return sr.baca_serah(kon, _id(guru), kini, guru_sah)


def _item(guru: str = "guru-b", oid=None):
    return next(i for i in _serah(guru).items if oid is None or i.ref == oid)


def _baris_ganti() -> list:
    berkas = Path(__import__("os").environ["JADWAL_PRIVATE_DB"])
    if not berkas.exists():
        return []
    with closing(sqlite3.connect(str(berkas))) as kon:
        return kon.execute("SELECT pertemuan_id, cara, guru_id FROM sesi_pengganti ORDER BY id").fetchall()


def _mini_di(guru: str, mulai: str, nama: str = "Mini Bentrok") -> str:
    wib = datetime.strptime(mulai, "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return js.buat_kelompok(kon, "admin_sintetis", nama=nama, lokasi="https://zoom.us/j/123456789", guru_id=_id(guru),
                                kuota=5, tanggal=wib.date().isoformat(), jam=wib.strftime("%H:%M"), sekarang=KINI)


def _pindah(oid, tujuan, guru="guru-b", kini=KINI, guru_sah=None):
    with admin_store_buka() as kon:
        return sr.pindah_private(kon, _id(guru), oid, tujuan, _id(AKUN_ADMIN[0]), kini,
                                 jah.guru_map() if guru_sah is None else guru_sah)


# --- domain: daftar butir dan calon ---------------------------------------------------------------

def test_butir_private_dipegang_dengan_calon_dan_saran(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    serah = _serah()
    assert [(i.jenis, i.ref) for i in serah.items] == [(sr.JENIS_PRIVATE, oid)] and serah.sisa_sesi == 0
    item = serah.items[0]
    assert item.calon == (_id("guru-x"),) and item.saran == _id("guru-x") and len(item.pertemuan) == 8
    assert _id("guru-b") not in item.calon and serah.memegang


def test_calon_bukan_guru_nonaktif_dan_bukan_guru_asal(siap, admin):
    _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    _jadwal_tetap("guru-y")
    assert set(_item().calon) == {_id("guru-x"), _id("guru-y")}
    akun = auth.cari_akun("guru-x")
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id(AKUN_ADMIN[0]), 1_800_000_000)
    assert _item().calon == (_id("guru-y"),)
    # Guru asal tetap bukan calon walau (salah) masuk daftar guru sah.
    assert _id("guru-b") not in _item().calon


def test_guru_bentrok_di_salah_satu_pertemuan_bukan_calon(siap, admin):
    _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    _jadwal_tetap("guru-y")
    _mini_di("guru-y", _item().pertemuan[3][1])             # bentrok hanya di pertemuan ke-4
    assert _item().calon == (_id("guru-x"),)


def test_butir_mini_ditampilkan_tanpa_calon_dan_menahan(siap, admin):
    kid = _mini_di("guru-b", "2026-11-26T08:00:00")
    serah = _serah()
    assert [(i.jenis, i.ref, i.calon) for i in serah.items] == [(sr.JENIS_MINI, kid, ())] and serah.memegang


def test_hanya_pertemuan_belum_mulai_dihitung(siap, admin):
    oid = _tempatkan(siap, admin)
    mulai = _item().pertemuan
    sesudah_dua = mulai[1][1]                                   # dua pertemuan pertama sudah mulai
    item = _serah(kini=sesudah_dua).items[0]
    assert item.ref == oid and len(item.pertemuan) == 6 and item.pertemuan[0][1] == mulai[2][1]
    assert _serah(kini="2027-12-31T00:00:00").items == () and not _serah(kini="2027-12-31T00:00:00").memegang


# --- domain: pindah Private -----------------------------------------------------------------------

def test_terakhir_mengajar_pertemuan_tepat_di_kini_ikut_dan_semenit_sesudahnya_tidak(siap, admin):
    """Batas atas `kini` + 1 detik: pertemuan yang mulai tepat di `kini` ikut; yang mulai semenit sesudahnya tidak."""
    _tempatkan(siap, admin)
    mulai = _item().pertemuan[0][1]
    semenit_sebelumnya = (datetime.fromisoformat(mulai) - timedelta(minutes=1)).isoformat(timespec="seconds")
    with admin_store_buka() as kon:
        assert sr.terakhir_mengajar(kon, _id("guru-b"), mulai) == mulai
        assert sr.terakhir_mengajar(kon, _id("guru-b"), semenit_sebelumnya) != mulai


def test_pindah_private_hanya_pertemuan_belum_mulai_dan_riwayat_tetap(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    semua = _item().pertemuan
    kini = semua[1][1]                                          # dua pertemuan pertama sudah mulai
    assert _pindah(oid, _id("guru-x"), kini=kini) == 6
    ganti = _baris_ganti()
    assert [(p, c, g) for p, c, g in ganti] == [(i, "ganti_guru", _id("guru-x")) for i, _w, _m in semua[2:]]
    assert _serah(kini=kini).items == ()                        # guru asal tidak memegang lagi
    assert [i.ref for i in _serah("guru-x", kini=kini).items] == [oid]
    with admin_store_buka() as kon:                              # dua pertemuan lama tetap atas nama guru asal
        import kapasitas_baca as kb
        efektif = {s["id"]: s["guru"] for s in kb.sesi_dari_kon(kon, "2026-01-01T00:00:00", sr.BATAS_AKHIR)}
    assert efektif[semua[0][0]] == efektif[semua[1][0]] == _id("guru-b") and efektif[semua[2][0]] == _id("guru-x")


@pytest.mark.parametrize("tujuan", ["guru-b", "tidak-ada", "", None, 7])
def test_pindah_tujuan_tak_sah_ditolak_tanpa_tulis(siap, admin, tujuan):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    nilai = _id("guru-b") if tujuan == "guru-b" else tujuan
    with pytest.raises(ValueError):
        _pindah(oid, nilai)
    assert _baris_ganti() == []


def test_pindah_tujuan_nonaktif_atau_bentrok_ditolak_tanpa_tulis(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    _jadwal_tetap("guru-y")
    _mini_di("guru-y", _item().pertemuan[7][1])                 # bentrok hanya di pertemuan terakhir
    with pytest.raises(jd.JadwalKonflik):
        _pindah(oid, _id("guru-y"))
    akun = auth.cari_akun("guru-x")
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id(AKUN_ADMIN[0]), 1_800_000_000)
    with pytest.raises(ValueError):
        _pindah(oid, _id("guru-x"))
    assert _baris_ganti() == []


def test_pindah_order_yang_tidak_dipegang_guru_itu_ditolak(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    _pindah(oid, _id("guru-x"))
    with pytest.raises(jd.JadwalKonflik):
        _pindah(oid, _id("guru-x"))                             # sudah pindah: tidak ada tulis ganda
    assert len(_baris_ganti()) == 8
    with pytest.raises(jd.JadwalKonflik):
        _pindah("kor_" + "0" * 32, _id("guru-x"))


def test_pindah_semua_ke_saran_dan_melewati_yang_tanpa_calon(siap, admin):
    satu = _tempatkan(siap, admin, siswa=1)
    dua = _tempatkan(siap, admin, siswa=2, n=2)
    _jadwal_tetap("guru-x")
    _mini_di("guru-x", _item(oid=dua).pertemuan[0][1])          # order kedua tidak punya guru kosong
    with admin_store_buka() as kon:
        hasil = sr.pindah_semua_private(kon, _id("guru-b"), _id(AKUN_ADMIN[0]), KINI, jah.guru_map())
    assert hasil == (1, 1)
    assert [i.ref for i in _serah().items if i.jenis == sr.JENIS_PRIVATE] == [dua]
    assert {i.ref for i in _serah("guru-x").items if i.jenis == sr.JENIS_PRIVATE} == {satu}
    assert {p for p, _c, _g in _baris_ganti()} == {i for i, _w, _m in _item("guru-x", satu).pertemuan}


def test_pindah_semua_tiap_order_atomik_saat_gagal_di_tengah(siap, admin, monkeypatch):
    satu = _tempatkan(siap, admin, siswa=1)
    dua = _tempatkan(siap, admin, siswa=2, n=2)
    _jadwal_tetap("guru-x")
    asli, panggilan = guru_izin.tetapkan_banyak, []

    def rusak_di_kedua(*a, **k):
        panggilan.append(1)
        if len(panggilan) == 2:
            raise dsr.GalatJadwalPrivate("simulasi gagal tulis")
        return asli(*a, **k)

    monkeypatch.setattr(guru_izin, "tetapkan_banyak", rusak_di_kedua)
    with admin_store_buka() as kon, pytest.raises(dsr.GalatJadwalPrivate):
        sr.pindah_semua_private(kon, _id("guru-b"), _id(AKUN_ADMIN[0]), KINI, jah.guru_map())
    pindah = {p for p, _c, _g in _baris_ganti()}
    ids = {r: {i for i, _w, _m in _item("guru-b" if r == dua else "guru-x", r).pertemuan} for r in (satu, dua)}
    # Tepat satu order pindah PENUH (8 pertemuan), order lainnya tidak tersentuh sama sekali.
    assert len(pindah) == 8 and pindah in (ids[satu], ids[dua])


def test_pertemuan_pengganti_di_luar_butir_menahan_sebagai_sisa(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    sesi = _item().pertemuan[0][0]
    _pindah(oid, _id("guru-x"))
    assert not _serah().memegang
    berkas = Path(__import__("os").environ["JADWAL_PRIVATE_DB"])
    with closing(sqlite3.connect(str(berkas))) as kon:           # guru-b jadi pengganti satu kali di order guru-x
        kon.execute("INSERT INTO sesi_pengganti(pertemuan_id, cara, guru_id, oleh, dibuat) VALUES (?, 'pengganti', ?, "
                    "'admin_sintetis', ?)", (sesi, _id("guru-b"), KINI))
        kon.commit()
    serah = _serah()
    assert serah.items == () and serah.sisa_sesi == 1 and serah.memegang


# --- HTTP -----------------------------------------------------------------------------------------

def _hidden(isi: str, nama: str) -> str:
    return re.search(r'name="%s" value="([^"]*)"' % nama, isi).group(1)


def _form_pindah(admin, guru: str, oid: str, tujuan: str, **ubah) -> dict:
    data = _token(admin, srui.AKSI_PINDAH, {"target_id": _id(guru), "order_id": oid})
    data.update({"id": _id(guru), "guru_id": tujuan})
    data.update(ubah)
    return data


def _form_semua(admin, guru: str, **ubah) -> dict:
    data = _token(admin, srui.AKSI_PINDAH_SEMUA, {"target_id": _id(guru)})
    data.update({"id": _id(guru)})
    data.update(ubah)
    return data


def _form_nonaktifkan(admin, guru: str) -> dict:
    akun = auth.cari_akun(guru)
    data = _token(admin, "guru_nonaktifkan", {"target_id": akun["id_akun"], "target_revisi": auth.revisi_auth(akun),
                                              "target_peran": "guru", "section": "guru"})
    data.update({"id": akun["id_akun"], "reauth": SANDI_ADMIN})
    return data


def test_non_admin_404_identik_untuk_rute_pindah(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    formulir = {PINDAH: _form_pindah(admin, "guru-b", oid, _id("guru-x")), PINDAH_SEMUA: _form_semua(admin, "guru-b")}
    for rute, data in formulir.items():
        acuan = minta_mentah(siap, "/admin/tidak-ada", None, data)[:2]
        assert minta_mentah(siap, rute, None, {})[:2] == minta_mentah(siap, "/admin/tidak-ada", None, {})[:2]
        # Guru (pemegang jadwal itu sendiri) dengan formulir yang sah dari admin: 404 identik, tanpa efek.
        assert minta_mentah(siap, rute, AKUN_B, data)[:2] == minta_mentah(siap, "/admin/tidak-ada", AKUN_B, data)[:2]
        assert minta_mentah(siap, rute, None, data)[:2] == acuan
    assert _baris_ganti() == [] and _serah().memegang


def test_konfirmasi_menampilkan_butir_dan_menahan_nonaktifkan(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    kid = _mini_di("guru-b", "2026-12-03T08:00:00")
    sebelum = (_baris_ganti(), auth.BERKAS_SANDI.read_bytes())
    kode, isi, tajuk = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)
    assert kode == 200 and "no-store" in tajuk["Cache-Control"]
    assert "Anak #1" in isi or "(#1)" in isi
    assert 'action="%s"' % PINDAH in isi and 'action="%s"' % PINDAH_SEMUA in isi and _id("guru-x") in isi
    assert "%s?id=%s" % (srui.RUTE_KELOMPOK, kid) in isi and "Kelompok Mini" in isi
    assert 'type="password" name="reauth"' not in isi and "disabled" in isi            # tombol mati, tanpa field sandi
    assert (_baris_ganti(), auth.BERKAS_SANDI.read_bytes()) == sebelum and oid


def test_konfirmasi_tanpa_butir_memuat_form_sandi_seperti_biasa(siap, admin):
    kode, isi, _ = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)
    assert kode == 200 and srui.COPY_BERES in isi and 'type="password" name="reauth"' in isi


def test_post_pindah_memindahkan_order_dan_kembali_ke_konfirmasi(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    kode, _, tajuk = minta_admin(siap, PINDAH, admin, _form_pindah(admin, "guru-b", oid, _id("guru-x")))
    assert kode == 303 and tajuk["Location"] == "%s?id=%s" % (NONAKTIFKAN, _id("guru-b"))
    assert not _serah().memegang and len(_baris_ganti()) == 8


@pytest.mark.parametrize("kasus", ["guru-asal", "tak-dikenal", "kosong", "nonaktif", "field-asing", "id-beda", "csrf"])
def test_post_pindah_tidak_sah_ditolak_tanpa_efek(siap, admin, kasus):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    _jadwal_tetap("guru-y")
    data = _form_pindah(admin, "guru-b", oid, _id("guru-x"))
    if kasus == "guru-asal":
        data["guru_id"] = _id("guru-b")
    elif kasus == "tak-dikenal":
        data["guru_id"] = "akun_" + "0" * 32
    elif kasus == "kosong":
        data["guru_id"] = ""
    elif kasus == "nonaktif":
        akun = auth.cari_akun("guru-x")
        guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id(AKUN_ADMIN[0]), 1_800_000_000)
    elif kasus == "field-asing":
        data["order_id"] = oid
    elif kasus == "id-beda":
        data["id"] = _id("guru-y")                         # tinjauan untuk guru-b, field id guru lain
    else:
        data["csrf"] = "salah"
    kode, isi, _ = minta_admin(siap, PINDAH, admin, data)
    assert kode in (400, 403) and _baris_ganti() == [] and "Location" not in _
    assert _serah().memegang


def test_post_pindah_ke_guru_bentrok_409_tanpa_efek(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-y")
    _mini_di("guru-y", _item().pertemuan[2][1])
    assert minta_admin(siap, PINDAH, admin, _form_pindah(admin, "guru-b", oid, _id("guru-y")))[0] == 409
    assert _baris_ganti() == []


def test_post_pindah_koordinator_ditolak(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    with siap.buka() as kon:
        lembaga_store.buat_lembaga(kon, nama="Jagomat", pemilik="guru-b")
    assert minta_admin(siap, PINDAH, admin, _form_pindah(admin, "guru-b", oid, _id("guru-x")))[0] == 400
    assert minta_admin(siap, PINDAH_SEMUA, admin, _form_semua(admin, "guru-b"))[0] == 400
    assert _baris_ganti() == []


def test_post_pindah_semua_sebagian_tidak_ada_order_setengah_pindah(siap, admin):
    satu = _tempatkan(siap, admin, siswa=1)
    dua = _tempatkan(siap, admin, siswa=2, n=2)
    _jadwal_tetap("guru-x")
    _mini_di("guru-x", _item(oid=dua).pertemuan[0][1])
    kode, _, tajuk = minta_admin(siap, PINDAH_SEMUA, admin, _form_semua(admin, "guru-b"))
    assert kode == 303 and tajuk["Location"] == "%s?id=%s" % (NONAKTIFKAN, _id("guru-b"))
    assert len(_baris_ganti()) == 8
    isi = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)[1]
    assert srui.COPY_TANPA_CALON in isi and 'type="password" name="reauth"' not in isi and satu


def test_nonaktifkan_ditolak_409_selama_guru_memegang_jadwal(siap, admin):
    _tempatkan(siap, admin)
    sebelum = auth.BERKAS_SANDI.read_bytes()
    kode, isi, _ = minta_admin(siap, NONAKTIFKAN, admin, _form_nonaktifkan(admin, "guru-b"))
    assert kode == 409 and "memegang jadwal" in isi
    assert auth.BERKAS_SANDI.read_bytes() == sebelum and "dinonaktifkan" not in auth.cari_akun("guru-b")


def test_nonaktifkan_ditolak_409_bila_hanya_mini_atau_pengganti_tersisa(siap, admin):
    _mini_di("guru-b", "2026-11-26T08:00:00")
    assert minta_admin(siap, NONAKTIFKAN, admin, _form_nonaktifkan(admin, "guru-b"))[0] == 409
    assert "dinonaktifkan" not in auth.cari_akun("guru-b")


def test_nonaktifkan_berhasil_setelah_semua_dipindah(siap, admin):
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    assert minta_admin(siap, PINDAH, admin, _form_pindah(admin, "guru-b", oid, _id("guru-x")))[0] == 303
    kode, _, tajuk = minta_admin(siap, NONAKTIFKAN, admin, _form_nonaktifkan(admin, "guru-b"))
    assert kode == 303 and auth.cari_akun("guru-b")["dinonaktifkan"] is True


def test_guard_membaca_ulang_saat_post_bukan_percaya_halaman(siap, admin):
    """Form nonaktif dibuat saat guru belum memegang apa pun; jadwal masuk sesudahnya: POST tetap ditolak."""
    form = _form_nonaktifkan(admin, "guru-b")
    _mini_di("guru-b", "2026-11-26T08:00:00")
    assert minta_admin(siap, NONAKTIFKAN, admin, form)[0] == 409
    assert "dinonaktifkan" not in auth.cari_akun("guru-b")


def test_riwayat_ganti_tak_terbaca_nonaktifkan_503_tanpa_efek(siap, admin, monkeypatch):
    import guru_murid_baca
    monkeypatch.setattr(guru_murid_baca, "guru_ganti_per_order", lambda kon: None)
    kode, isi, _ = minta_admin(siap, NONAKTIFKAN, admin, _form_nonaktifkan(admin, "guru-b"))
    assert kode == 503 and "dinonaktifkan" not in auth.cari_akun("guru-b")
    assert minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)[0] == 503


def test_tinjauan_order_b_hanya_memindahkan_order_b_bukan_order_lain(siap, admin):
    """Ikat tinjauan -> butir: dua order dipegang; tinjauan bertanda tangan untuk B memindahkan B saja."""
    satu = _tempatkan(siap, admin, siswa=1)
    dua = _tempatkan(siap, admin, siswa=2, n=2)
    _jadwal_tetap("guru-x")
    ids_a = {i for i, _w, _m in _item(oid=satu).pertemuan}
    ids_b = {i for i, _w, _m in _item(oid=dua).pertemuan}
    assert minta_admin(siap, PINDAH, admin, _form_pindah(admin, "guru-b", dua, _id("guru-x")))[0] == 303
    assert {p for p, _c, _g in _baris_ganti()} == ids_b and not ids_a & ids_b
    assert [i.ref for i in _serah().items] == [satu]


def test_pindah_semua_gagal_di_tengah_503_jujur_dan_satu_order_pindah_utuh(siap, admin, monkeypatch):
    _tempatkan(siap, admin, siswa=1)
    _tempatkan(siap, admin, siswa=2, n=2)
    _jadwal_tetap("guru-x")
    asli, panggilan = guru_izin.tetapkan_banyak, []

    def rusak_di_kedua(*a, **k):
        panggilan.append(1)
        if len(panggilan) == 2:
            raise dsr.GalatJadwalPrivate("simulasi gagal tulis")
        return asli(*a, **k)

    monkeypatch.setattr(guru_izin, "tetapkan_banyak", rusak_di_kedua)
    kode, isi, _ = minta_admin(siap, PINDAH_SEMUA, admin, _form_semua(admin, "guru-b"))
    assert kode == 503 and "Tidak ada yang diubah" not in isi and "Sebagian murid mungkin sudah dipindah" in isi
    assert len(_baris_ganti()) == 8 and len(_serah().items) == 1
