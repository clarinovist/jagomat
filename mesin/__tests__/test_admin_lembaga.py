"""Admin `/admin/lembaga`: buat lembaga, tambah/lepas anggota, bubarkan; CSRF, tinjauan, sandi admin.

Data sintetis. Semua POST memakai cookie admin + CSRF + tinjauan per aksi + sandi admin (jalur Kritis,
keputusan Pemilik 20 Nov 2026). Aksi gagal tidak boleh mengubah DB lembaga maupun berkas akun.
Token form selalu diambil dari <form> yang tepat (aksi + lembaga + guru), bukan token pertama di halaman.
"""
from __future__ import annotations

import hashlib
import re
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pages  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import lembaga_store as L  # noqa: E402
from http_test_kit import SANDI_MURID  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _hidden, _login, _minta, server,  # noqa: F401
)

LINTAS = {"Sec-Fetch-Site": "cross-site", "Origin": "http://situs-lain.invalid"}
BUAT, ANGGOTA, LEPAS, BUBARKAN = (
    "/admin/lembaga/buat", "/admin/lembaga/anggota", "/admin/lembaga/lepas", "/admin/lembaga/bubarkan")
JALUR_TULIS = (BUAT, ANGGOTA, LEPAS, BUBARKAN)


@pytest.fixture()
def data(server):
    for nama in ("pemilik-x", "guru-x1", "guru-x2", "guru-bebas"):
        auth.tambah_akun(nama, SANDI_ORANG_TUA + nama, "guru")
    auth.tambah_akun("admin-kedua", SANDI_ADMIN + "2", "admin")
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    return server


def _halaman(server, token=None):
    kode, isi, _ = _minta(server, "/admin/lembaga", cookie=token or server.token)
    assert kode == 200
    return isi


def _blok(isi, jalur, *penanda):
    """<form> pertama dengan action `jalur` yang memuat semua `penanda`."""
    for blok in re.findall(r"<form\b.*?</form>", isi, re.S):
        if 'action="%s"' % jalur in blok and all(p in blok for p in penanda):
            return blok
    raise AssertionError("form %s %r tidak ada" % (jalur, penanda))


def _tersembunyi(blok):
    return dict(re.findall(r'<input type="hidden" name="([a-z_]+)" value="([^"]*)"', blok))


def _sah(server, jalur, *, lid=None, guru=None, nama="Les Admin", pemilik="guru-bebas",
         nama_konfirmasi=None, token=None):
    """Isian POST lengkap dan sah, dengan token dari form yang sesuai di halaman."""
    isi = _halaman(server, token)
    penanda = ()
    if lid is not None:
        penanda += ('name="lembaga_id" value="%d"' % lid,)
    if jalur == LEPAS:
        penanda += ('name="guru" value="%s"' % guru,)
    form = {**_tersembunyi(_blok(isi, jalur, *penanda)), "reauth": SANDI_ADMIN}
    if jalur == BUAT:
        form.update(nama=nama, pemilik=pemilik)
    elif jalur == ANGGOTA:
        form["guru"] = guru
    elif jalur == BUBARKAN:
        form["konfirmasi_nama"] = nama_konfirmasi if nama_konfirmasi is not None else _nama(server, lid)
    return form


def _nama(server, lid):
    with server.buka() as kon:
        return next(b["nama"] for b, _ in L.daftar_lembaga(kon) if b["id"] == lid)


def _post(server, jalur, form, *, token=None, headers=None):
    pakai = {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}
    pakai.update(headers or {})
    return _minta(server, jalur, raw=urllib.parse.urlencode(form).encode(),
                  cookie=token if token is not None else server.token, headers=pakai)


def _keadaan(server):
    with server.buka() as kon:
        baris = tuple(
            tuple(tuple(r) for r in kon.execute(sql))
            for sql in ("SELECT id,nama,pemilik FROM lembaga ORDER BY id",
                        "SELECT lembaga_id,guru FROM anggota_lembaga ORDER BY guru"))
    return baris, auth.BERKAS_SANDI.read_bytes()


def _buat(server, nama="Les Admin", pemilik="pemilik-x", **kw):
    return _post(server, BUAT, _sah(server, BUAT, nama=nama, pemilik=pemilik), **kw)


def _id_lembaga(server):
    return _id_lembaga_milik(server, "pemilik-x")


def _id_lembaga_milik(server, pemilik):
    with server.buka() as kon:
        return L.lembaga_milik(kon, pemilik)["id"]


@pytest.fixture()
def siap(data):
    """Dua lembaga: Les Satu (pemilik-x, anggota guru-x1) dan Les Dua (guru-x2); guru-bebas calon."""
    with data.buka() as kon:
        satu = L.buat_lembaga(kon, nama="Les Satu", pemilik="pemilik-x")
        L.tambah_anggota(kon, lembaga_id=satu, guru="guru-x1")
        dua = L.buat_lembaga(kon, nama="Les Dua", pemilik="guru-x2")
    data.satu, data.dua = satu, dua
    return data


def _form_aksi(server, jalur, *, token=None):
    """Isian sah untuk `jalur` terhadap Les Satu."""
    if jalur == BUAT:
        return _sah(server, BUAT, token=token)
    if jalur == LEPAS:
        return _sah(server, LEPAS, lid=server.satu, guru="guru-x1", token=token)
    if jalur == ANGGOTA:
        return _sah(server, ANGGOTA, lid=server.satu, guru="guru-bebas", token=token)
    return _sah(server, BUBARKAN, lid=server.satu, token=token)


def test_halaman_admin_memuat_form_dan_tautan_nav(data):
    kode, isi, tajuk = _minta(data, "/admin/lembaga", cookie=data.token)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    assert 'href="/admin/lembaga"' in isi
    assert 'action="/admin/lembaga/buat"' in isi
    assert '<section class="admin-kartu admin-lembaga-buat" id="buat-lembaga" hidden>' in isi
    # Satu-satunya skrip: konfirmasi() tombol destruktif admin yang sudah disetujui.
    import admin_pages
    assert admin_pages.SKRIP_KONFIRMASI_LOGIN in isi
    assert 'src="' not in isi.lower().split("<script", 1)[-1].split("</script>", 1)[0]
    # Pilihan pemilik: hanya akun guru; admin dan murid tidak ditawarkan.
    for nama in ("pemilik-x", "guru-x1", "guru-bebas"):
        assert 'value="%s"' % nama in isi
    for nama in ("Admin-C", "admin-kedua", "feby"):
        assert 'value="%s"' % nama not in isi


def test_halaman_lembaga_memakai_copy_mockup_koordinator_tanpa_tanda_nama_anak(data):
    isi = _halaman(data, data.token)
    assert re.search(r'id="judul-admin"[^>]*>Lembaga<', isi)
    assert "Pemilik les dan guru anggotanya. Setiap aksi meminta sandi admin." in isi
    assert "Tanpa nama anak" not in isi
    assert 'Koordinator (guru)<select name="pemilik"' in isi
    assert "Pemilik les (akun guru)" not in isi


def test_anggota_menampilkan_sejak_tanggal_bergabung(siap):
    with siap.buka() as kon:
        kon.execute("UPDATE anggota_lembaga SET dibuat = ? WHERE guru = ?", ("2026-11-20 10:05:00", "guru-x1"))
    isi = _halaman(siap)
    assert re.search(r'<strong>guru-x1</strong><span class="admin-meta">sejak 20 Nov 2026</span>', isi)


def test_setiap_form_tulis_membawa_csrf_tinjauan_dan_sandi(siap):
    isi = _halaman(siap)
    forms = [b for b in re.findall(r"<form\b.*?</form>", isi, re.S) if 'action="/admin/lembaga/' in b]
    assert {re.search(r'action="([^"]+)"', b).group(1) for b in forms} == set(JALUR_TULIS)
    for blok in forms:
        assert 'name="csrf"' in blok and 'name="tinjauan"' in blok
        assert 'type="password" name="reauth"' in blok and "required" in blok


def test_kartu_ringkas_satu_baris_anggota_dan_zona_bahaya_terpisah(siap):
    isi = _halaman(siap)
    kartu = [k for k in isi.split('<section class="admin-kartu admin-lembaga">')[1:]]
    assert len(kartu) == 2
    satu = next(k for k in kartu if "Les Satu" in k)
    assert '<span class="admin-meta">2 guru · 0 anak</span>' in satu
    assert '<strong>pemilik-x</strong>' in satu  # baris koordinator
    assert '<strong>guru-x1</strong>' in satu  # baris anggota
    # Lepas per baris di balik <details>, tertutup bawaan (tanpa atribut open).
    assert '<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder admin-tombol-kecil">Lepas…</summary>' in satu
    assert " open" not in satu
    # Satu select guru (Tambah) per kartu; Lepas memakai input tersembunyi, bukan select.
    assert satu.count('<select name="guru"') == 1
    # Bubarkan ada di kotak zona bahaya terpisah, bukan di dalam kartu lembaga.
    zona = isi.split('<section class="admin-kartu admin-zona-bahaya" aria-label="Bubarkan Les Satu">')[1]
    assert zona.startswith("<h2>Bubarkan Les Satu</h2>")
    assert 'action="/admin/lembaga/bubarkan"' in zona and 'name="konfirmasi_nama"' in zona


def test_nav_admin_lembaga_ada_di_semua_halaman_admin(data):
    assert 'href="/admin/lembaga"' in _minta(data, "/admin", cookie=data.token)[1]


def test_non_admin_404_identik_dengan_rute_admin_lain(data):
    acuan = _minta(data, "/admin/tidak-ada")[:2]
    assert acuan[0] == 404
    anonim = _minta(data, "/admin/lembaga")[:2]
    guru = _minta(data, "/admin/lembaga", auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
    murid = _minta(data, "/admin/lembaga", auth_basic=("feby", SANDI_MURID))[:2]
    assert anonim == guru == murid == acuan
    for jalur in JALUR_TULIS:
        anonim = _minta(data, jalur, raw=b"a=b")[:2]
        guru = _minta(data, jalur, raw=b"a=b", auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
        assert anonim == guru == acuan
    assert _minta(data, "/admin/lembaga?x=1", cookie=data.token)[0] == 404


def test_get_tanpa_efek_samping(data):
    sebelum = _keadaan(data)
    assert _minta(data, "/admin/lembaga", cookie=data.token)[0] == 200
    assert _keadaan(data) == sebelum


# --- jalur sukses -----------------------------------------------------------------------

def test_buat_lembaga_sukses_lalu_pemilik_tidak_lagi_ditawarkan(data):
    kode, _, tajuk = _buat(data)
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga"
    assert _keadaan(data)[0][0] == ((1, "Les Admin", "pemilik-x"),)
    isi = _halaman(data)
    assert "Les Admin" in isi
    pilihan = isi.split('action="/admin/lembaga/buat"', 1)[1].split("</form>", 1)[0]
    assert 'value="pemilik-x"' not in pilihan and 'value="guru-x1"' in pilihan


def test_tambah_dan_lepas_anggota(data):
    _buat(data)
    lid = _id_lembaga(data)
    kode, _, tajuk = _post(data, ANGGOTA, _sah(data, ANGGOTA, lid=lid, guru="guru-x1"))
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga"
    assert _keadaan(data)[0][1] == ((lid, "guru-x1"),)
    assert 'action="/admin/lembaga/lepas"' in _halaman(data)
    kode, _, _ = _post(data, LEPAS, _sah(data, LEPAS, lid=lid, guru="guru-x1"))
    assert kode == 303 and _keadaan(data)[0][1] == ()


# --- lepas anggota: anak tetap milik gurunya (KP-33) -----------------------------------------

def _tambah_anak(server, nama, pemilik):
    with server.buka() as kon:
        return database.tambah_siswa(kon, nama, "P3", pemilik=pemilik)


def _keadaan_anak(server):
    with server.buka() as kon:
        return tuple(
            tuple(tuple(r) for r in kon.execute(sql))
            for sql in ("SELECT id,nama,pemilik FROM siswa ORDER BY id",
                        "SELECT siswa_id,lembaga_id,dari,ke,oleh FROM pindah_siswa ORDER BY id"))


def _teks_konfirmasi(isi, guru):
    blok = _blok(isi, LEPAS, 'name="guru" value="%s"' % guru)
    return re.search(r'data-konfirmasi="([^"]*)"', blok).group(1)


def test_konfirmasi_lepas_menyebut_anak_tetap_milik_guru(siap):
    for nama in ("Anak Satu", "Anak Dua", "Anak Tiga"):
        _tambah_anak(siap, nama, "guru-x1")
    teks = _teks_konfirmasi(_halaman(siap), "guru-x1")
    assert teks == ("Lepas guru-x1 dari lembaga? 3 anak tetap milik guru-x1; "
                    "pemilik les tidak bisa lagi memindahkannya.")
    assert "antrean" not in teks and "kembali" not in teks


def test_konfirmasi_lepas_tanpa_anak_tidak_menyebut_jumlah(siap):
    assert _teks_konfirmasi(_halaman(siap), "guru-x1") == "Lepas guru-x1 dari lembaga?"


def test_lepas_sukses_anak_tetap_milik_guru_tanpa_jejak_pindah(siap, caplog):
    import admin_store
    import guru_murid_baca
    satu = _tambah_anak(siap, "Anak Satu", "guru-x1")
    kembar = _tambah_anak(siap, "Anak Kembar", "guru-x1")
    lama = _tambah_anak(siap, "Anak Kembar", "pemilik-x")
    lain = _tambah_anak(siap, "Anak Lain", "guru-x2")
    sebelum_anak = _keadaan_anak(siap)
    sebelum_berkas = (auth.BERKAS_SANDI.read_bytes(), admin_store.BAWAAN.read_bytes())   # akun, order/paket, penempatan
    id_admin = auth.cari_akun("Admin-C")["id_akun"]
    with caplog.at_level("WARNING", logger="admin_lembaga_http"):
        kode, _, tajuk = _post(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga?dilepas=" + auth.cari_akun("guru-x1")["id_akun"]
    assert _keadaan(siap)[0][1] == ()
    assert (auth.BERKAS_SANDI.read_bytes(), admin_store.BAWAAN.read_bytes()) == sebelum_berkas
    assert _keadaan_anak(siap) == sebelum_anak              # nama, pemilik, dan jejak pindah identik
    tampil, total = guru_murid_baca.anak_akun_v2("guru-x1")  # panel guru: anak tetap terbaca guru yang dilepas
    assert total == 2 and sorted(a["nama"] for a in tampil) == ["Anak Kembar", "Anak Satu"]
    anak = {a[0]: a[1:] for a in _keadaan_anak(siap)[0]}
    assert anak[satu] == ("Anak Satu", "guru-x1") and anak[kembar] == ("Anak Kembar", "guru-x1")
    assert anak[lama] == ("Anak Kembar", "pemilik-x") and anak[lain] == ("Anak Lain", "guru-x2")
    # Jejak aksi di log server (level WARNING: satu-satunya level yang pasti keluar tanpa konfigurasi logging).
    baris = [r.getMessage() for r in caplog.records if r.getMessage().startswith("lepas anggota")]
    assert len(baris) == 1 and "lembaga_id=%d" % siap.satu in baris[0] and "anak_tetap=2" in baris[0]
    assert "id_admin=%s" % id_admin in baris[0] and "Anak Satu" not in baris[0] and "Admin-C" not in baris[0]


@pytest.mark.parametrize("kolom", ["mulai", "selesai"])
def test_sesi_berjalan_tidak_menahan_lepas_dan_tidak_disentuh(siap, kolom):
    berjalan = _tambah_anak(siap, "Anak Berjalan", "guru-x1")
    with siap.buka() as kon:
        sesi = database.buat_sesi(kon, berjalan, seed=1, jumlah_soal=1)
        kon.execute("UPDATE sesi SET %s='2026-11-01 08:00:00' WHERE id=?" % kolom, (sesi,))
        sebelum_sesi = tuple(kon.execute("SELECT * FROM sesi WHERE id=?", (sesi,)).fetchone())
    assert _post(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))[0] == 303
    with siap.buka() as kon:
        assert tuple(kon.execute("SELECT * FROM sesi WHERE id=?", (sesi,)).fetchone()) == sebelum_sesi
    assert {a[0]: a[2] for a in _keadaan_anak(siap)[0] if a[0] == berjalan} == {berjalan: "guru-x1"}


def test_form_lepas_ditukar_ke_koordinator_ditolak_403_tanpa_efek_dan_tanpa_log(siap, caplog):
    _tambah_anak(siap, "Anak Pemilik", "pemilik-x")
    form = _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1")
    sebelum = (_keadaan(siap), _keadaan_anak(siap))
    with caplog.at_level("WARNING", logger="admin_lembaga_http"):
        kode, _, _ = _post(siap, LEPAS, {**form, "guru": "pemilik-x"})
    assert kode == 403 and (_keadaan(siap), _keadaan_anak(siap)) == sebelum
    assert not [r for r in caplog.records if r.getMessage().startswith("lepas anggota")]


def test_bubarkan_dengan_nama_persis_dan_sandi_berhasil(siap):
    kode, _, tajuk = _post(siap, BUBARKAN, _sah(siap, BUBARKAN, lid=siap.satu))
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga"
    assert _keadaan(siap)[0] == (((siap.dua, "Les Dua", "guru-x2"),), ())


# --- sandi admin, tinjauan, CSRF: tolak tanpa efek samping --------------------------------

@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_tanpa_sandi_admin_ditolak_403_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    form.pop("reauth")
    assert _post(siap, jalur, form)[0] == 403
    form["reauth"] = ""
    assert _post(siap, jalur, form)[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_sandi_salah_ditolak_403_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    for salah in ("sandi-salah", SANDI_ADMIN + "x", SANDI_ADMIN + "2", SANDI_ORANG_TUA + "pemilik-x"):
        assert _post(siap, jalur, {**form, "reauth": salah})[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_csrf_hilang_atau_palsu_ditolak_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    tanpa = {k: v for k, v in form.items() if k != "csrf"}
    assert _post(siap, jalur, tanpa)[0] == 403
    assert _post(siap, jalur, {**form, "csrf": "palsu"})[0] == 403
    assert _post(siap, jalur, {**form, "csrf": form["tinjauan"]})[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_tinjauan_hilang_palsu_atau_rusak_ditolak_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    tanpa = {k: v for k, v in form.items() if k != "tinjauan"}
    assert _post(siap, jalur, tanpa)[0] == 403
    assert _post(siap, jalur, {**form, "tinjauan": "palsu"})[0] == 403
    badan, _, tanda = form["tinjauan"].partition(".")
    assert _post(siap, jalur, {**form, "tinjauan": badan + "." + tanda[::-1]})[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_tinjauan_aksi_lain_ditolak_tanpa_efek(siap, jalur):
    """Tinjauan aksi A tidak boleh dipakai di rute aksi B (terikat aksi)."""
    sebelum = _keadaan(siap)
    for lain in JALUR_TULIS:
        if lain == jalur:
            continue
        form = {**_form_aksi(siap, jalur), "tinjauan": _form_aksi(siap, lain)["tinjauan"]}
        assert _post(siap, jalur, form)[0] == 403
    assert _keadaan(siap) == sebelum


def test_tinjauan_lembaga_lain_atau_guru_lain_ditolak_tanpa_efek(siap):
    """Token terikat target: lembaga 1 tidak boleh dipakai untuk lembaga 2, lepas guru A tidak untuk guru B."""
    with siap.buka() as kon:
        L.tambah_anggota(kon, lembaga_id=siap.dua, guru="guru-bebas")
    sebelum = _keadaan(siap)
    token_satu = _sah(siap, BUBARKAN, lid=siap.satu)["tinjauan"]
    assert _post(siap, BUBARKAN, {**_sah(siap, BUBARKAN, lid=siap.dua), "tinjauan": token_satu})[0] == 403
    assert _post(siap, BUBARKAN, {**_sah(siap, BUBARKAN, lid=siap.dua), "lembaga_id": str(siap.satu)})[0] == 403
    lepas_satu = _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1")
    assert _post(siap, LEPAS, {**lepas_satu, "lembaga_id": str(siap.dua), "guru": "guru-bebas"})[0] == 403
    assert _post(siap, LEPAS, {**lepas_satu, "guru": "guru-bebas"})[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_tinjauan_dan_csrf_dari_sesi_lain_ditolak(siap, jalur):
    token_lain = _login(siap, "admin-kedua", SANDI_ADMIN + "2")
    form_lain = _form_aksi(siap, jalur, token=token_lain)
    sebelum = _keadaan(siap)
    # Sandi admin pertama benar, tetapi token milik sesi admin lain.
    assert _post(siap, jalur, {**form_lain, "reauth": SANDI_ADMIN})[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_post_lintas_situs_ditolak_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    assert _post(siap, jalur, form, headers=LINTAS)[0] == 403
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("jalur", JALUR_TULIS)
def test_post_dengan_field_asing_atau_ganda_ditolak_tanpa_efek(siap, jalur):
    form = _form_aksi(siap, jalur)
    sebelum = _keadaan(siap)
    assert _post(siap, jalur, {**form, "asing": "1"})[0] == 400
    ganda = urllib.parse.urlencode(form) + "&reauth=" + urllib.parse.quote(SANDI_ADMIN)
    kode, _, _ = _minta(siap, jalur, cookie=siap.token, raw=ganda.encode(),
                        headers={"Origin": siap.alamat, "Sec-Fetch-Site": "same-origin"})
    assert kode == 400
    assert _keadaan(siap) == sebelum


def test_basic_admin_tidak_mendapat_form_dan_post_ditolak(siap):
    kode, isi, _ = _minta(siap, "/admin/lembaga", auth_basic=("Admin-C", SANDI_ADMIN))
    assert kode == 200 and 'action="/admin/lembaga/' not in isi and "Les Satu" in isi
    sebelum = _keadaan(siap)
    form = _form_aksi(siap, BUAT)
    for jalur in JALUR_TULIS:
        kode, _, _ = _minta(
            siap, jalur, auth_basic=("Admin-C", SANDI_ADMIN),
            raw=urllib.parse.urlencode(form).encode(),
            headers={"Origin": siap.alamat, "Sec-Fetch-Site": "same-origin"})
        assert kode == 403
    assert _keadaan(siap) == sebelum


# --- bubarkan: konfirmasi nama divalidasi di server ---------------------------------------

@pytest.mark.parametrize("ketikan", ["", "Les", "les satu", "LES SATU", "Les Satu ", " Les Satu", "Les Dua", "Les  Satu"])
def test_bubarkan_nama_salah_ditolak_400_tanpa_efek(siap, ketikan):
    form = _sah(siap, BUBARKAN, lid=siap.satu, nama_konfirmasi=ketikan)
    sebelum = _keadaan(siap)
    kode, isi, _ = _post(siap, BUBARKAN, form)
    assert kode == 400 and "tidak cocok" in isi
    assert _keadaan(siap) == sebelum


def test_bubarkan_tanpa_field_nama_ditolak_tanpa_efek(siap):
    form = _sah(siap, BUBARKAN, lid=siap.satu)
    form.pop("konfirmasi_nama")
    sebelum = _keadaan(siap)
    assert _post(siap, BUBARKAN, form)[0] == 400
    assert _keadaan(siap) == sebelum


def test_bubarkan_menghapus_lembaga_anggota_anak_dan_jejak_tetap(data):
    _buat(data)
    lid = _id_lembaga(data)
    _post(data, ANGGOTA, _sah(data, ANGGOTA, lid=lid, guru="guru-x1"))
    with data.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Bubar", "P3", pemilik="guru-x1")
        kon.execute("INSERT INTO pindah_siswa(siswa_id,lembaga_id,dari,ke,oleh)"
                    " VALUES (?,?,?,?,?)", (anak, lid, "pemilik-x", "guru-x1", "pemilik-x"))
    isi = _halaman(data)
    assert 'action="/admin/lembaga/bubarkan"' in isi and "data-konfirmasi=" in isi
    kode, _, tajuk = _post(data, BUBARKAN, _sah(data, BUBARKAN, lid=lid))
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga"
    assert _keadaan(data)[0] == ((), ())
    with data.buka() as kon:
        assert kon.execute("SELECT pemilik FROM siswa WHERE id=?", (anak,)).fetchone()[0] == "guru-x1"
        assert kon.execute("SELECT lembaga_id FROM pindah_siswa").fetchone()[0] == lid
        assert kon.execute("PRAGMA foreign_key_check").fetchall() == []


def test_bubarkan_lembaga_yang_sudah_hilang_409_tanpa_efek(siap):
    form = _sah(siap, BUBARKAN, lid=siap.satu)
    assert _post(siap, BUBARKAN, form)[0] == 303
    sebelum = _keadaan(siap)
    assert _post(siap, BUBARKAN, form)[0] == 409
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("lid", ["999", "0", "abc", ""])
def test_bubarkan_id_tidak_sah_atau_tidak_cocok_tinjauan_tanpa_efek(siap, lid):
    form = {**_sah(siap, BUBARKAN, lid=siap.satu), "lembaga_id": lid}
    sebelum = _keadaan(siap)
    assert _post(siap, BUBARKAN, form)[0] in (400, 403)
    assert _keadaan(siap) == sebelum


# --- aturan domain tetap berlaku di belakang reauth ---------------------------------------

@pytest.mark.parametrize("pemilik", ["Admin-C", "admin-kedua", "feby", "tidak-ada", ""])
def test_pemilik_harus_akun_guru_yang_ada(data, pemilik):
    sebelum = _keadaan(data)
    assert _buat(data, pemilik=pemilik)[0] == 400
    assert _keadaan(data) == sebelum


@pytest.mark.parametrize("nama", ["", "   ", "x" * 81])
def test_nama_lembaga_tidak_sah_ditolak(data, nama):
    sebelum = _keadaan(data)
    assert _buat(data, nama=nama)[0] == 400
    assert _keadaan(data) == sebelum


def test_pemilik_ganda_dan_anggota_jadi_pemilik_ditolak_409(siap):
    form_buat = _sah(siap, BUAT)
    sebelum = _keadaan(siap)
    assert _post(siap, BUAT, {**form_buat, "pemilik": "pemilik-x"})[0] == 409
    assert _post(siap, BUAT, {**form_buat, "pemilik": "guru-x1"})[0] == 409
    assert _keadaan(siap) == sebelum


@pytest.mark.parametrize("guru", ["Admin-C", "admin-kedua", "feby", "tidak-ada", "pemilik-x", ""])
def test_anggota_harus_guru_yang_ada_dan_bukan_pemilik(siap, guru):
    form = {**_sah(siap, ANGGOTA, lid=siap.satu, guru="guru-bebas"), "guru": guru}
    sebelum = _keadaan(siap)
    assert _post(siap, ANGGOTA, form)[0] in (400, 409)
    assert _keadaan(siap) == sebelum


def test_anggota_tidak_boleh_masuk_dua_lembaga(siap):
    form = _sah(siap, ANGGOTA, lid=siap.dua, guru="guru-bebas")
    sebelum = _keadaan(siap)
    assert _post(siap, ANGGOTA, {**form, "guru": "guru-x1"})[0] == 409
    assert _keadaan(siap) == sebelum


def test_lepas_anggota_yang_sudah_lepas_409_tanpa_efek(siap):
    form = _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1")
    assert _post(siap, LEPAS, form)[0] == 303
    sebelum = _keadaan(siap)
    assert _post(siap, LEPAS, form)[0] == 409
    assert _keadaan(siap) == sebelum


def test_halaman_admin_tanpa_data_anak(data):
    with data.buka() as kon:
        database.tambah_siswa(kon, "Anak Rahasia Admin", "P3", pemilik="guru-x1")
    _buat(data)
    lid = _id_lembaga(data)
    _post(data, ANGGOTA, _sah(data, ANGGOTA, lid=lid, guru="guru-x1"))
    isi = _halaman(data)
    assert "guru-x1" in isi and "Anak Rahasia Admin" not in isi


# --- hapus login guru yang masih terikat lembaga -----------------------------------

def _hapus_login(server, nama):
    import admin_store
    target = auth.cari_akun(nama)
    _, review, _ = _minta(
        server, "/admin/tinjau?aksi=account_login_delete&id=" + target["id_akun"],
        cookie=server.token)
    return _minta(server, "/admin/akun", cookie=server.token, data={
        "aksi": "account_login_delete", "csrf": _hidden(review, "csrf"),
        "tinjauan": _hidden(review, "tinjauan"), "reauth": SANDI_ADMIN,
        "konfirmasi": "1",
    }, headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


@pytest.mark.parametrize("peran_di_lembaga", ["pemilik", "anggota"])
def test_hapus_login_guru_ditahan_selama_terikat_lembaga(data, peran_di_lembaga):
    import admin_store
    with data.buka() as kon:
        if peran_di_lembaga == "pemilik":
            L.buat_lembaga(kon, nama="Les Tahan", pemilik="guru-x1")
        else:
            lid = L.buat_lembaga(kon, nama="Les Tahan", pemilik="pemilik-x")
            L.tambah_anggota(kon, lembaga_id=lid, guru="guru-x1")
        sebelum_db = tuple(kon.iterdump())
    sebelum = (auth.BERKAS_SANDI.read_bytes(), admin_store.BAWAAN.read_bytes())
    kode, isi, _ = _hapus_login(data, "guru-x1")
    assert kode == 409
    assert "masih pemilik/anggota lembaga Les Tahan" in isi
    assert "Lepaskan atau bubarkan lembaganya dulu." in isi
    assert (auth.BERKAS_SANDI.read_bytes(), admin_store.BAWAAN.read_bytes()) == sebelum
    assert auth.cari_akun("guru-x1") is not None
    with data.buka() as kon:
        assert tuple(kon.iterdump()) == sebelum_db
    assert admin_store.daftar_riwayat(admin_store.BAWAAN, aksi="account_login_delete").total == 0


def test_hapus_login_bekas_anggota_berisi_anak_diizinkan_anak_tetap_dan_alias_tidak_bisa_diambil(siap):
    """Dampak KP-33: bekas anggota yang masih memegang anak tidak lagi tertahan lembaga; nama pemilik anak tetap terkunci."""
    import admin_registration
    anak = _tambah_anak(siap, "Anak Tetap", "guru-x1")
    assert _post(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))[0] == 303
    assert _hapus_login(siap, "guru-x1")[0] == 303 and auth.cari_akun("guru-x1") is None
    assert {a[0]: a[2] for a in _keadaan_anak(siap)[0]}[anak] == "guru-x1"
    with siap.buka() as kon:
        assert admin_registration.alias_pemilik_ada(kon, "guru-x1")


def test_hapus_login_guru_diizinkan_setelah_dilepas(data):
    _buat(data, pemilik="guru-x1")
    lid = _id_lembaga_milik(data, "guru-x1")
    assert _post(data, BUBARKAN, _sah(data, BUBARKAN, lid=lid))[0] == 303
    assert _hapus_login(data, "guru-x1")[0] == 303
    assert auth.cari_akun("guru-x1") is None


# Butir QA #5 (25 Nov 2026): "Tambah guru" hanya mengikat guru yang sudah ada; admin perlu jalan ke pembuatan akun guru.
def test_form_tambah_guru_menaut_ke_buat_akun_guru_baik_ada_calon_maupun_kosong():
    import admin_lembaga_pages as P
    token = P.TokenLembaga(csrf="c", buat="b", tambah={1: "tinjauan"})
    tautan = 'href="/admin/tinjau?aksi=account_teacher_create&amp;dari=lembaga">Buat akun guru baru</a>'
    assert tautan in P._form_tambah(token, 1, ["guru-a"])
    kosong = P._form_tambah(token, 1, [])
    assert "Semua guru sudah terikat pada lembaga." in kosong and tautan in kosong
    assert P._form_tambah(P.TokenLembaga(csrf="c", buat="b"), 1, ["guru-a"]) == ""


def test_akun_orang_tua_lama_tidak_masuk_calon_dan_ditolak_saat_post(siap):
    """Regresi #6: akun orang tua alur lama (teacher_created + registrasi_profil) disaring dari Lembaga."""
    import json
    auth.tambah_akun("ortu-lama", SANDI_ORANG_TUA + "lama", "guru")
    id_ortu = auth.cari_akun("ortu-lama")["id_akun"]
    mentah = auth.muat_sandi()
    mentah.setdefault("operasi_registrasi", {})["op_lama_1"] = {
        "hasil_kode": "teacher_created", "hasil_id": id_ortu,
    }
    mentah.setdefault("registrasi_profil", {})["op_lama_1"] = {"nama": "Anak Lama"}
    auth.BERKAS_SANDI.write_text(json.dumps(mentah), encoding="utf-8")

    isi = _halaman(siap)
    assert 'value="guru-bebas"' in isi
    assert 'value="ortu-lama"' not in isi

    sebelum = _keadaan(siap)
    form_anggota = _sah(siap, ANGGOTA, lid=siap.satu, guru="guru-bebas")
    form_anggota["guru"] = "ortu-lama"
    assert _post(siap, ANGGOTA, form_anggota)[0] == 400
    assert _post(siap, BUAT, _sah(siap, BUAT, nama="Les Ortu", pemilik="ortu-lama"))[0] == 400
    assert _keadaan(siap) == sebelum


def test_buat_akun_guru_dari_lembaga_kembali_ke_lembaga(siap):
    """Regresi #6: klik 'Buat akun guru baru' dari Lembaga mengarah dan kembali ke /admin/lembaga."""
    kode, review, _ = _minta(siap, "/admin/tinjau?aksi=account_teacher_create&dari=lembaga", cookie=siap.token)
    assert kode == 200
    assert 'href="/admin/lembaga"' in review
    assert "Kembali ke Lembaga les" in review
    form = {
        "aksi": "account_teacher_create",
        "csrf": _hidden(review, "csrf"),
        "tinjauan": _hidden(review, "tinjauan"),
        "alias": "guru-baru-les",
        "sandi_baru": "sandi-guru-baru-1234",
        "reauth": SANDI_ADMIN,
    }
    kode2, hasil, _ = _post(siap, "/admin/akun", form)
    assert kode2 == 200
    assert "Sandi awal, catat sekarang" in hasil
    assert 'href="/admin/lembaga">Selesai</a>' in hasil
    assert auth.cari_akun("guru-baru-les") is not None


def test_buat_akun_guru_alias_duplikat_menampilkan_pesan_jelas(siap):
    """Regresi #6 (image7): alias yang sudah dipakai memberi pesan 409 yang jelas, bukan 'Data berubah'."""
    _, review, _ = _minta(siap, "/admin/tinjau?aksi=account_teacher_create&dari=lembaga", cookie=siap.token)
    form = {
        "aksi": "account_teacher_create",
        "csrf": _hidden(review, "csrf"),
        "tinjauan": _hidden(review, "tinjauan"),
        "alias": "guru-bebas",
        "sandi_baru": "sandi-guru-baru-1234",
        "reauth": SANDI_ADMIN,
    }
    kode, isi, _ = _post(siap, "/admin/akun", form)
    assert kode == 409
    assert "Nama pengguna sudah dipakai akun lain" in isi
    assert "Data berubah. Buka ulang tinjauan." not in isi


SANDI_BARU_GURU = "sandi-guru-baru-unik-7d31c9"
SANDI_ULANG_GURU = "sandi-guru-ulang-4b8e0f6d21"
# sha256 keluaran form_buat_keluarga tanpa isian. Dikunci ulang 8 Des 2026 (ikut mockup): jejak dobel dihapus dari form
# guru, CSV dan sandi di satu baris, copy WA/lembaga/kelas ikut mockup. Identitas tanpa isian tetap dijaga assert kedua.
GOLDEN_FORM_BUAT_GURU_KOSONG = "4f1658c295ca4daf4a4fca7f7c2bfdf0bbac49638bb219aab2b7dbe6be3f6d90"


def _form_buat_guru(server):
    """Form buat akun guru seperti GET section=guru&buat=1, asal tombol '+ Buat akun guru'."""
    kode, isi, _ = _minta(server, "/admin?section=guru&buat=1", cookie=server.token)
    assert kode == 200
    return isi, _tersembunyi_akun_guru(isi)


def _tersembunyi_akun_guru(isi):
    return _tersembunyi(_blok(isi, "/admin/akun", "account_teacher_create"))


def _kirim_buat_guru(server, tersembunyi, **isian):
    return _post(server, "/admin/akun", {**tersembunyi, "reauth": SANDI_ADMIN, **isian})


def _tautan_aktif(isi):
    return re.findall(r'<a href="([^"]*)" aria-current="page"', isi)


def test_buat_akun_guru_alias_dipakai_render_ulang_form_dengan_isian(siap):
    _, tersembunyi = _form_buat_guru(siap)
    sebelum = _keadaan(siap)

    kode, isi, _ = _kirim_buat_guru(
        siap, tersembunyi, alias="guru-bebas", wa="081234567890", lembaga_id=str(siap.satu),
        kelas_dari="3", kelas_sampai="6", sandi_baru=SANDI_BARU_GURU)

    assert kode == 409
    assert "Nama pengguna sudah dipakai akun lain. Pilih nama lain lalu kirim lagi." in isi
    assert 'role="alert"' in isi
    assert "Buat akun guru</button>" in isi
    assert re.search(r'name="alias"[^>]*value="guru-bebas"', isi)
    assert re.search(r'name="wa"[^>]*value="081234567890"', isi)
    assert '<option value="%d" selected>' % siap.satu in isi
    assert '<option value="3" selected>3</option>' in isi
    assert '<option value="6" selected>6</option>' in isi
    assert set(_tautan_aktif(isi)) == {"/admin?section=guru"}
    assert SANDI_BARU_GURU not in isi and SANDI_ADMIN not in isi
    assert _tersembunyi_akun_guru(isi)["tinjauan"] != tersembunyi["tinjauan"]
    assert _keadaan(siap) == sebelum


def test_buat_akun_guru_alias_berisi_html_ditolak_dan_di_escape(siap):
    _, tersembunyi = _form_buat_guru(siap)

    kode, isi, _ = _kirim_buat_guru(siap, tersembunyi, alias='"><b>', sandi_baru=SANDI_BARU_GURU)

    assert kode == 400
    assert "Nama pengguna tidak sah." in isi
    assert '"><b>' not in isi
    assert 'value="&quot;&gt;&lt;b&gt;"' in isi
    assert SANDI_BARU_GURU not in isi
    assert auth.cari_akun('"><b>') is None


def test_buat_akun_guru_wa_tidak_sah_render_ulang_dan_tanpa_efek(siap):
    """WA dan alias harus tetap terisi walau siapkan() sudah membuang field saat validasi gagal."""
    _, tersembunyi = _form_buat_guru(siap)
    sebelum = _keadaan(siap)

    kode, isi, _ = _kirim_buat_guru(
        siap, tersembunyi, alias="guru-baru-wa", wa="bukan-nomor", sandi_baru=SANDI_BARU_GURU)

    assert kode == 400
    assert "Nomor WhatsApp guru tidak sah." in isi
    assert re.search(r'name="alias"[^>]*value="guru-baru-wa"', isi)
    assert re.search(r'name="wa"[^>]*value="bukan-nomor"', isi)
    assert SANDI_BARU_GURU not in isi
    assert auth.cari_akun("guru-baru-wa") is None
    assert _keadaan(siap) == sebelum


def test_buat_akun_guru_sandi_pendek_dari_form_diabaikan(siap):
    """K2: field sandi_baru dibuang dari form; kiriman pendek tidak lagi ditolak dan tidak dipakai sebagai sandi."""
    _, tersembunyi = _form_buat_guru(siap)

    kode, isi, _ = _kirim_buat_guru(siap, tersembunyi, alias="guru-sandi-pendek", sandi_baru="pendek-1")

    assert kode == 200
    assert "Sandi awal, catat sekarang" in isi
    assert "pendek-1" not in isi
    assert not auth.periksa_peran("guru-sandi-pendek", "pendek-1", "guru")
    assert auth.cari_akun("guru-sandi-pendek") is not None


def test_buat_akun_guru_setelah_galat_bisa_dikirim_ulang_dengan_token_baru(siap):
    _, tersembunyi = _form_buat_guru(siap)
    kode, isi, _ = _kirim_buat_guru(siap, tersembunyi, alias="guru-bebas", sandi_baru=SANDI_BARU_GURU)
    assert kode == 409

    kode2, hasil, _ = _kirim_buat_guru(
        siap, _tersembunyi_akun_guru(isi), alias="guru-baru-ulang", sandi_baru=SANDI_ULANG_GURU)

    assert kode2 == 200
    assert "Sandi awal, catat sekarang" in hasil
    assert auth.cari_akun("guru-baru-ulang") is not None


def test_buat_akun_guru_dari_lembaga_galat_tetap_di_halaman_lembaga(siap):
    _, review, _ = _minta(siap, "/admin/tinjau?aksi=account_teacher_create&dari=lembaga", cookie=siap.token)

    kode, isi, _ = _kirim_buat_guru(
        siap, _tersembunyi_akun_guru(review), alias="guru-bebas", sandi_baru=SANDI_BARU_GURU)

    assert kode == 409
    assert "Kembali ke Lembaga les" in isi
    assert 'href="/admin/lembaga"' in isi
    assert re.search(r'name="alias"[^>]*value="guru-bebas"', isi)


def test_form_buat_keluarga_tanpa_isian_mengunci_keluaran_ikut_mockup():
    isi = admin_pages.form_buat_keluarga(
        "CSRF-X", "TOKEN-X", lembaga=[(1, "Lembaga <A>"), (7, 'Bimbel "B"')])

    assert hashlib.sha256(isi.encode("utf-8")).hexdigest() == GOLDEN_FORM_BUAT_GURU_KOSONG
    assert admin_pages.form_buat_keluarga(
        "CSRF-X", "TOKEN-X", lembaga=[(1, "Lembaga <A>"), (7, 'Bimbel "B"')],
        isian=None, galat="") == isi


def _baca_gagal(kon):
    import sqlite3
    raise sqlite3.OperationalError("database is locked")


# Mockup 8 Des (galatKartu): daftar lembaga yang gagal dibaca menampilkan kartu galat, bukan daftar kosong.
def test_daftar_lembaga_gagal_baca_tampil_kartu_galat_503(siap, monkeypatch):
    # Arrange
    monkeypatch.setattr(L, "daftar_lembaga", _baca_gagal)

    # Act
    kode, isi, _ = _minta(siap, "/admin/lembaga", cookie=siap.token)

    # Assert
    assert kode == 503
    assert "Lembaga tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert "Belum ada lembaga" not in isi


# Mockup 8 Des: copy dan susunan form lembaga (koordinator, tambah guru, bubarkan) ikut mockup; sandi admin tetap ada.
def test_copy_lembaga_ikut_mockup_dan_sandi_tetap_di_form():
    import admin_lembaga_pages as P
    token = P.TokenLembaga(csrf="c", buat="b", tambah={1: "tinjauan"}, bubarkan={1: "tinjauan"})
    koordinator = P._koordinator({"pemilik": "Guru A", "id": 1}, 1, ())
    zona = P._form_bubarkan(token, 1, "Les Satu")
    tambah = P._form_tambah(token, 1, ["guru-a"])
    assert "melihat ringkasan lembaga, boleh memindahkan anak antar guru</span>" in koordinator
    assert 'placeholder="Les Satu"' in zona and "Bubarkan…" in zona
    assert "Ketik nama lembaga untuk memastikan." in zona and "<label>Sandi admin<input" in zona
    assert tambah.index("Buat akun guru baru") < tambah.index(">Tambah</button>")
    assert "<label>Sandi admin<input" in tambah


# --- Temuan uji 16 Des 2026: sesudah Lepas, admin tidak tahu hapus login ada di halaman akun guru ----------

def _banner(isi):
    cocok = re.search(r'<p class="admin-pesan" role="status">.*?</p>', isi, re.S)
    return cocok.group(0) if cocok else ""


def test_sesudah_lepas_banner_menaut_ke_akun_guru_yang_punya_tombol_hapus_login(siap):
    id_akun = auth.cari_akun("guru-x1")["id_akun"]
    kode, _, tajuk = _post(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))
    assert kode == 303 and tajuk["Location"] == "/admin/lembaga?dilepas=" + id_akun
    kode, isi, _ = _minta(siap, tajuk["Location"], cookie=siap.token)
    banner = _banner(isi)
    assert kode == 200 and "guru-x1 sudah dilepas dari lembaga." in banner
    assert "Tinjau penghapusan login" in banner
    assert 'href="/admin?section=guru&amp;id=%s"' % id_akun in banner
    kode, detail, _ = _minta(siap, "/admin?section=guru&id=%s" % id_akun, cookie=siap.token)
    assert kode == 200 and "aksi=account_login_delete&amp;id=%s" % id_akun in detail


def test_banner_dilepas_tidak_tampil_tanpa_parameter_atau_untuk_guru_yang_masih_terikat(siap):
    assert _banner(_halaman(siap)) == ""
    masih = auth.cari_akun("guru-x1")["id_akun"]   # anggota Les Satu
    pemilik = auth.cari_akun("guru-x2")["id_akun"]  # koordinator Les Dua
    admin = auth.cari_akun("Admin-C")["id_akun"]
    for id_akun in (masih, pemilik, admin, "akun_tidak_ada"):
        kode, isi, _ = _minta(siap, "/admin/lembaga?dilepas=" + id_akun, cookie=siap.token)
        assert kode == 200 and _banner(isi) == "", id_akun


@pytest.mark.parametrize("nilai", ["", "akun%3Cb%3E", "a" * 65, "akun+1"])
def test_banner_dilepas_id_format_asing_404(siap, nilai):
    kode, _, _ = _minta(siap, "/admin/lembaga?dilepas=" + nilai, cookie=siap.token)
    assert kode == 404


def test_banner_dilepas_menunjuk_zona_bahaya():
    import admin_lembaga_pages as ui
    assert "di Zona bahaya" in ui.banner_dilepas(ui.GuruDilepas("guru-x1", "/admin?section=guru&id=akun_x"))


def test_tambah_guru_tidak_memilih_guru_otomatis(siap):
    blok = _blok(_halaman(siap), ANGGOTA, 'name="lembaga_id" value="%d"' % siap.satu)
    opsi = re.findall(r"<option\b[^>]*>", blok)
    assert opsi[0] == '<option value="" selected>' and len(opsi) > 1
    assert all("selected" not in o for o in opsi[1:])


def test_tambah_guru_tanpa_pilihan_ditolak_400_tanpa_efek(siap):
    sebelum = _keadaan(siap)
    form = _sah(siap, ANGGOTA, lid=siap.satu, guru="")
    assert _post(siap, ANGGOTA, form)[0] == 400
    assert _keadaan(siap) == sebelum


def test_banner_dilepas_akun_nonaktif_tanpa_petunjuk_hapus_dan_nama_di_escape():
    import admin_lembaga_pages as ui
    nonaktif = ui.banner_dilepas(ui.GuruDilepas("<b>guru</b>", "/admin?section=guru&id=akun_x", nonaktif=True))
    assert "&lt;b&gt;guru&lt;/b&gt; sudah dilepas dari lembaga." in nonaktif and "<b>" not in nonaktif
    assert "Tinjau penghapusan login" not in nonaktif and 'href="/admin?section=guru&amp;id=akun_x"' in nonaktif
    assert ui.banner_dilepas(None) == ""
