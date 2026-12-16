"""Halaman Guru (P12) lewat HTTP nyata: satu rumah guru les, filter + jumlah chip, form yang dipindah, tab, WA
disamarkan, dan URL lama.

Data SINTETIS di tmp_path: guru daftar sendiri (receipt publik), guru anggota lembaga, akun orang tua lama, satu
anak dengan sesi lama (sinyal pemakaian Turun), dan satu lembaga. Semua aksi memakai rute POST yang sudah ada;
tes ini memeriksa bahwa field/action/CSRF/sandi form tidak berubah saat dipindah.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import pytest

import admin_guru_akun as G
import admin_guru_akun_pages as lama
import admin_guru_rumah_pages as rumah
import admin_pages
import admin_registration as reg
import admin_store
import auth
import database
import guru_honor_dasar as honor_dasar
import guru_status
import lembaga_store
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401

ORIGIN = {"Sec-Fetch-Site": "same-origin"}
SANDI_GURU = "sandi-guru-rumah-123"
MANDIRI = "guru-mandiri-rumah"
LEMBAGA_GURU = "guru-lembaga-rumah"
AKUN_LAMA = "akun-lama-rumah"
ZONA_WIB = timezone(timedelta(hours=7))
RUTE = "/admin?section=guru"
RUTE_BUAT = RUTE + "&buat=1"
POLA_CHIP = re.compile(r'<a class="admin-chip"[^>]*>([^<]+)<span class="admin-cnt">(\d+)</span></a>')
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_ISIAN = re.compile(r'<(?:input|select|textarea)\b[^>]*name="(\w+)"', re.S)


def _id(nama: str) -> str:
    akun = auth.cari_akun(nama)
    assert akun is not None, nama
    return akun["id_akun"]


def _form(isi: str, action: str):
    """(potongan form, himpunan nama isian) untuk action tertentu; gagal bila form tidak ada."""
    for cocok in POLA_FORM.finditer(isi):
        if cocok.group(1) == action:
            return cocok.group(0), set(POLA_ISIAN.findall(cocok.group(0)))
    raise AssertionError("form %s tidak ada" % action)


def _nilai(potongan: str, nama: str) -> str:
    """Nilai satu isian di dalam potongan form (bukan isian pertama di halaman)."""
    cocok = re.search(r'name="%s" value="([^"]*)"' % re.escape(nama), potongan)
    assert cocok, nama
    return cocok.group(1)


def _guru_ringkas(nama: str) -> G.GuruRingkas:
    akun = auth.cari_akun(nama)
    assert akun is not None, nama
    return G.GuruRingkas(akun["id_akun"], nama, G.ASAL_ADMIN, None, None, 0, 0, None)


def _minggu_lalu(minggu: int) -> str:
    hari = datetime.now(ZONA_WIB).date()
    senin = hari - timedelta(days=hari.weekday())
    return (senin - timedelta(weeks=minggu)).strftime("%Y-%m-%dT09:00:00")


@pytest.fixture()
def siap(server):
    """Guru mandiri, guru anggota lembaga, akun orang tua lama, dan satu anak dengan sesi lama."""
    reg.daftar_publik(
        admin_store.BAWAAN, auth.BERKAS_SANDI, database.BAWAAN,
        operasi_id="op-" + "a" * 28, alias=MANDIRI, sandi=SANDI_GURU,
        token_form="b" * 64, sekarang=1_800_000_000,
    )
    auth.tambah_akun(LEMBAGA_GURU, SANDI_GURU, "guru")
    auth.tambah_akun(AKUN_LAMA, SANDI_GURU, "guru")
    with server.buka() as kon:
        lembaga_store.buat_lembaga(kon, nama="Lembaga Rumah", pemilik=LEMBAGA_GURU)
        anak = database.tambah_siswa(kon, "Anak Rumah", "P3", pemilik=MANDIRI)
        database.tambah_siswa(kon, "Anak Lama", "P3", pemilik=AKUN_LAMA)
        for minggu in (5, 6):
            kon.execute(
                "INSERT INTO sesi(siswa_id,seed,tanggal,mulai,dibuat) VALUES(?,1,?,?,?)",
                (anak, _minggu_lalu(minggu)[:10], _minggu_lalu(minggu), _minggu_lalu(minggu)),
            )
    return server


def _admin(siap):
    return _login(siap, "Admin-C", SANDI_ADMIN)


def test_daftar_hanya_guru_les_table_kartu_dan_jumlah_chip(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, RUTE, cookie=token)
    assert kode == 200
    tabel = isi.split("Daftar guru", 1)[1]
    assert MANDIRI in tabel and LEMBAGA_GURU in tabel
    # K1: akun orang tua lama (tanpa lembaga, bukan daftar sendiri) tidak ikut; hanya dihitung di catatan.
    assert AKUN_LAMA not in tabel
    assert "akun lama" in isi and "section=siswa&amp;filter=akun_lama" in isi
    assert "admin-tabel admin-tabel-kartu" in isi
    for label in ("Guru", "Lembaga", "Kelas", "Anak", "Jadwal tetap", "Pemakaian", "Aksi"):
        assert '<th scope="col">%s</th>' % label in isi or 'data-l="%s"' % label in isi
    chip = dict(POLA_CHIP.findall(isi))
    assert chip["Semua"] == "2"
    assert chip["Belum masuk lembaga"] == "1"
    assert chip["Nonaktif"] == "0"
    assert chip["Pemakaian turun"] == "1"
    assert 'href="%s&amp;buat=1"' % RUTE.replace("&", "&amp;") in isi


def test_filter_chip_dan_nilai_lama_tetap_sah(siap):
    token = _admin(siap)
    _, semua, _ = _minta(siap, RUTE + "&status=belum_lembaga", cookie=token)
    tabel = semua.split("Daftar guru", 1)[1]
    assert MANDIRI in tabel and LEMBAGA_GURU not in tabel
    assert ('<a class="admin-chip" aria-current="true" href="%s&amp;status=belum_lembaga">'
            % RUTE.replace("&", "&amp;")) in semua
    _, turun, _ = _minta(siap, RUTE + "&status=pemakaian_turun", cookie=token)
    tabel = turun.split("Daftar guru", 1)[1]
    assert MANDIRI in tabel and LEMBAGA_GURU not in tabel
    # Nilai filter lama (tautan antrean/tes) tetap menjawab dan menyaring sama seperti dulu.
    _, mandiri, _ = _minta(siap, RUTE + "&status=mandiri", cookie=token)
    assert MANDIRI in mandiri.split("Daftar guru", 1)[1] and LEMBAGA_GURU not in mandiri.split("Daftar guru", 1)[1]
    _, di_lembaga, _ = _minta(siap, RUTE + "&status=di_lembaga", cookie=token)
    assert LEMBAGA_GURU in di_lembaga.split("Daftar guru", 1)[1] and MANDIRI not in di_lembaga.split("Daftar guru", 1)[1]
    assert _minta(siap, RUTE + "&status=aneh", cookie=token)[0] == 404


def test_nonaktif_hanya_di_chip_nonaktif(siap):
    token = _admin(siap)
    akun = auth.cari_akun(LEMBAGA_GURU)
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), "akun_admin_uji", 1_800_000_000)
    _, semua, _ = _minta(siap, RUTE, cookie=token)
    assert LEMBAGA_GURU not in semua.split("Daftar guru", 1)[1]
    chip = dict(POLA_CHIP.findall(semua))
    assert chip["Semua"] == "1" and chip["Nonaktif"] == "1"
    _, nonaktif, _ = _minta(siap, RUTE + "&status=nonaktif", cookie=token)
    assert LEMBAGA_GURU in nonaktif.split("Daftar guru", 1)[1]
    _, detail, _ = _minta(siap, "%s&id=%s" % (RUTE, akun["id_akun"]), cookie=token)
    assert "Akun nonaktif" in detail and "Aktifkan kembali" in detail
    assert "account_password_reset" not in detail and "guru/nonaktifkan" not in detail


def test_buat_akun_guru_satu_pintu_memakai_form_lama(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, RUTE_BUAT, cookie=token)
    assert kode == 200 and "Buat akun guru" in isi
    potongan, isian = _form(isi, "/admin/akun")
    acuan = admin_pages.form_buat_keluarga("c", "t")
    assert isian == set(POLA_ISIAN.findall(acuan))
    assert 'method="post"' in potongan
    assert 'name="aksi" value="account_teacher_create"' in potongan
    # Alur bulk CSV yang sudah ada, di balik <details>.
    _, isian_bulk = _form(isi, "/admin/bulk/impor")
    acuan_bulk = admin_pages.render_bulk_awal("c", "t")
    assert isian_bulk == set(POLA_ISIAN.findall(acuan_bulk))
    assert "Buat banyak akun sekaligus (CSV)" in isi

    # Pintu itu benar-benar membuat akun guru les (tanpa lembaga) lewat handler lama.
    data = {
        "aksi": "account_teacher_create", "csrf": _hidden(isi, "csrf"), "tinjauan": _hidden(isi, "tinjauan"),
        "alias": "guru-baru-pintu", "sandi_baru": "sandi-guru-baru-123", "reauth": SANDI_ADMIN,
    }
    kode, hasil, _ = _minta(siap, "/admin/akun", cookie=token, data=data,
                            headers={"Origin": siap.alamat, **ORIGIN})
    assert kode == 200 and "Sandi awal, catat sekarang" in hasil
    # K1: akun baru tanpa lembaga belum masuk daftar Guru; setelah dimasukkan ke lembaga, ia muncul.
    baru = auth.cari_akun("guru-baru-pintu")
    assert baru is not None
    _, sebelum, _ = _minta(siap, RUTE + "&status=belum_lembaga", cookie=token)
    assert "guru-baru-pintu" not in sebelum.split("Daftar guru", 1)[1]
    with siap.buka() as kon:
        lembaga_id = int(lembaga_store.daftar_lembaga(kon)[0][0]["id"])
        lembaga_store.tambah_anggota(kon, lembaga_id=lembaga_id, guru="guru-baru-pintu")
    _, sesudah, _ = _minta(siap, RUTE, cookie=token)
    assert "guru-baru-pintu" in sesudah.split("Daftar guru", 1)[1]


def test_tab_tidak_dikenal_jatuh_ke_ringkasan(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, "%s&id=%s&tab=ngawur" % (RUTE, _id(MANDIRI)), cookie=token)
    assert kode == 200
    assert "Anak dipegang" in isi and "Ringkasan" in isi
    assert "Riwayat status guru" not in isi


def test_detail_tidak_ada_dan_non_admin_404_identik(siap):
    token = _admin(siap)
    acuan = _minta(siap, "/admin/tidak-ada-sama-sekali", cookie=token)
    kode, isi, _ = _minta(siap, "%s&id=akun_%s" % (RUTE, "f" * 32), cookie=token)
    assert (kode, isi) == acuan[:2]
    guru_cookie = _login(siap, MANDIRI, SANDI_GURU)
    acuan_guru = _minta(siap, "/admin/tidak-ada-sama-sekali", cookie=guru_cookie)
    assert _minta(siap, RUTE, cookie=guru_cookie)[:2] == acuan_guru[:2]


def test_wa_guru_lengkap_di_detail_admin(siap):
    token = _admin(siap)
    _, detail, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    potongan, _isian = _form(detail, "/admin/guru/kontak")
    kode, _, tajuk = _minta(siap, "/admin/guru/kontak", cookie=token, data={
        "csrf": _nilai(potongan, "csrf"), "tinjauan": _nilai(potongan, "tinjauan"),
        "wa": "081234567890", "reauth": SANDI_ADMIN,
    }, headers={"Origin": siap.alamat, **ORIGIN})
    assert kode == 303 and "pesan=kontak" in tajuk["Location"]
    _, detail2, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    form_kontak, _ = _form(detail2, "/admin/guru/kontak")
    di_luar_form = detail2.replace(form_kontak, "")
    assert "<b>+6281234567890</b>" in di_luar_form  # keputusan Pemilik 8 Des: WA lengkap di detail admin
    assert "(disamarkan)" not in di_luar_form
    # Form sunting tetap terisi nomor tersimpan: Simpan tanpa mengetik ulang tidak boleh menghapus nomor.
    assert re.search(r'name="wa"[^>]*value="6281234567890"', form_kontak)


def test_form_kontak_dan_rekening_identik_dengan_fungsi_lama(siap, tmp_path, monkeypatch):
    monkeypatch.setenv(honor_dasar.ENV_BERKAS_DB, str(tmp_path / "honor.db"))
    monkeypatch.setattr(honor_dasar, "aktif", lambda: True)
    token = _admin(siap)
    guru = _guru_ringkas(MANDIRI)
    _, ringkasan, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    _, honor, _ = _minta(siap, "%s&id=%s&tab=honor" % (RUTE, _id(MANDIRI)), cookie=token)

    _, isian_kontak = _form(ringkasan, "/admin/guru/kontak")
    assert isian_kontak == set(POLA_ISIAN.findall(lama._form_kontak(guru, ("c", "t"))))
    assert isian_kontak == {"csrf", "tinjauan", "wa", "reauth"}

    potongan, isian_rekening = _form(honor, "/admin/guru/rekening")
    assert isian_rekening == set(POLA_ISIAN.findall(lama._form_rekening(("c", "t"), None)))
    assert isian_rekening == {"csrf", "tinjauan", "bank", "nomor_rekening", "nama_pemilik", "reauth"}
    assert 'method="post"' in potongan and "Sandi admin" in potongan


def test_form_ruang_kelas_dan_kelas_dipindah_dengan_field_sama(siap, monkeypatch):
    import guru_jadwal_tetap_aturan as tetap_aturan

    monkeypatch.setattr(tetap_aturan, "guru_jadwal_tetap_aktif", lambda: True)
    token = _admin(siap)
    _, ringkasan, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    _, kelas, _ = _minta(siap, "%s&id=%s&tab=kelas" % (RUTE, _id(MANDIRI)), cookie=token)
    potongan, isian = _form(ringkasan, "/admin/kelas/ruang-guru")
    assert isian == {"csrf", "tinjauan", "tautan"} and 'method="post"' in potongan
    potongan, isian = _form(kelas, "/admin/jadwal/kapasitas?aksi=guru_kelas")
    assert isian == {"csrf", "tinjauan", "kelas_min", "kelas_maks"}
    assert "Ketersediaan guru" in kelas


def test_simpan_ruang_kelas_dari_detail_guru_kembali_ke_detail_guru(siap):
    token = _admin(siap)
    _, ringkasan, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    potongan, _ = _form(ringkasan, "/admin/kelas/ruang-guru")
    kode, _, tajuk = _minta(siap, "/admin/kelas/ruang-guru", cookie=token, data={
        "csrf": _nilai(potongan, "csrf"), "tinjauan": _nilai(potongan, "tinjauan"),
        "tautan": "https://meet.google.com/abc-defg-hij",
    }, headers={"Origin": siap.alamat, **ORIGIN})
    assert (kode, tajuk["Location"]) == (303, "%s&id=%s&pesan=ruang" % (RUTE, _id(MANDIRI)))


def test_simpan_kelas_diajar_dari_detail_guru_kembali_ke_tab_kelas(siap, monkeypatch):
    import guru_jadwal_tetap_aturan as tetap_aturan

    monkeypatch.setattr(tetap_aturan, "guru_jadwal_tetap_aktif", lambda: True)
    token = _admin(siap)
    _, kelas, _ = _minta(siap, "%s&id=%s&tab=kelas" % (RUTE, _id(MANDIRI)), cookie=token)
    potongan, _ = _form(kelas, "/admin/jadwal/kapasitas?aksi=guru_kelas")
    kode, _, tajuk = _minta(siap, "/admin/jadwal/kapasitas?aksi=guru_kelas", cookie=token, data={
        "csrf": _nilai(potongan, "csrf"), "tinjauan": _nilai(potongan, "tinjauan"),
        "kelas_min": "1", "kelas_maks": "3",
    }, headers={"Origin": siap.alamat, **ORIGIN})
    assert (kode, tajuk["Location"]) == (303, "%s&id=%s&tab=kelas&pesan=kelas" % (RUTE, _id(MANDIRI)))


@pytest.mark.parametrize("pesan, banner", [
    ("ruang", "Tautan ruang kelas Private tersimpan."),
    ("kelas", "Kelas yang diajar tersimpan."),
    ("lembaga", "Guru dimasukkan ke lembaga."),
])
def test_banner_pesan_simpan_tampil_di_detail_guru(siap, pesan, banner):
    token = _admin(siap)
    isi = _minta(siap, "%s&id=%s&pesan=%s" % (RUTE, _id(MANDIRI), pesan), cookie=token)[1]
    assert '<p class="admin-pesan" role="status">%s</p>' % banner in isi


def test_pesan_detail_guru_tak_dikenal_tanpa_banner(siap):
    token = _admin(siap)
    isi = _minta(siap, "%s&id=%s&pesan=asing" % (RUTE, _id(MANDIRI)), cookie=token)[1]
    assert not any(b in isi for b in ("Tautan ruang kelas Private tersimpan.", "Kelas yang diajar tersimpan.",
                                      "Guru dimasukkan ke lembaga."))


def test_jadwal_ringkas_dan_per_hari():
    import admin_guru_rumah_pages as halaman
    teks = "Senin 09.00–12.00; Senin 13.00–16.00; Selasa 08.30–09.00"
    assert halaman.ringkas_jam(teks) == "2 hari · 6 jam 30 menit"
    html = halaman.jadwal_harian(teks)
    assert html.count("Senin") == 1 and "13.00–16.00" in html and "Selasa" in html


def test_daftar_guru_ringkas_jadwal_tetap_tanpa_500(siap, monkeypatch):
    """Jadwal tetap aktif mengubah teks di daftar Guru; pemanggilan ringkas_blok tidak boleh menjatuhkan halaman."""
    import guru_jadwal_tetap_aturan as tetap_aturan
    import guru_jadwal_tetap_dasar as tetap

    monkeypatch.setattr(tetap_aturan, "guru_jadwal_tetap_aktif", lambda: True)
    monkeypatch.setattr(tetap, "aktif_semua", lambda: {_id(MANDIRI): {"blok": "1@480-600"}})
    monkeypatch.setattr(tetap, "menunggu_semua", lambda: {})

    token = _admin(siap)
    kode, isi, _ = _minta(siap, RUTE, cookie=token)
    assert kode == 200
    assert "Senin 08.00–10.00" in isi


def test_form_tambah_ke_lembaga_dari_detail_memakai_handler_lama(siap):
    token = _admin(siap)
    _, detail, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    potongan, isian = _form(detail, "/admin/lembaga/anggota")
    assert isian == {"csrf", "tinjauan", "lembaga_id", "guru", "reauth"}
    assert "Lembaga Rumah" in detail and 'value="%s"' % MANDIRI in potongan
    kode, _, tajuk = _minta(siap, "/admin/lembaga/anggota", cookie=token, data={
        "csrf": _nilai(potongan, "csrf"), "tinjauan": _nilai(potongan, "tinjauan"),
        "lembaga_id": re.search(r'name="lembaga_id" value="(\d+)"', potongan).group(1),
        "guru": MANDIRI, "reauth": SANDI_ADMIN,
    }, headers={"Origin": siap.alamat, **ORIGIN})
    assert kode == 303 and tajuk["Location"] == "%s&id=%s&pesan=lembaga" % (RUTE, _id(MANDIRI))
    with siap.buka() as kon:
        assert MANDIRI in lembaga_store.guru_terikat(kon)


def test_ruang_guru_get_lama_404_dan_pemakaian_tetap_ringkasan(siap):
    token = _admin(siap)
    acuan = _minta(siap, "/admin/tidak-ada", cookie=token)
    kode, isi_lama, _tajuk = _minta(siap, "/admin/kelas/ruang-guru", cookie=token)
    assert kode == 404 and (kode, isi_lama) == (acuan[0], acuan[1])
    kode, pemakaian, _ = _minta(siap, "/admin/pemakaian", cookie=token)
    assert kode == 200 and "Pemakaian guru" in pemakaian
    assert '<a href="%s" aria-current="page">' % RUTE.replace("&", "&amp;") in pemakaian


# --- Guru ikut mockup: satu pintu buat di kepala, tautan akun lama berupa teks ----------------

POLA_AKSI_HEADER_MOCKUP = re.compile(r'<div class="admin-aksi-header">(.*?)</div>', re.S)


def test_buat_akun_guru_satu_pintu_di_kepala_kanan_atas(siap):
    token = _admin(siap)
    _, isi, _ = _minta(siap, RUTE, cookie=token)
    kepala = POLA_AKSI_HEADER_MOCKUP.search(isi)
    assert kepala is not None
    assert "+ Buat akun guru" in kepala.group(1)
    assert 'href="%s"' % RUTE_BUAT.replace("&", "&amp;") in kepala.group(1)
    assert isi.count("+ Buat akun guru") == 1


def test_aksi_daftar_tanpa_hak_tulis_tidak_menampilkan_tombol():
    assert rumah.aksi_daftar(boleh_aksi=False) == ""
    assert "+ Buat akun guru" in rumah.aksi_daftar(boleh_aksi=True)


def test_tautan_akun_lama_di_kaki_guru_berbentuk_tombol_ikut_mockup(siap):
    token = _admin(siap)
    _, isi, _ = _minta(siap, RUTE, cookie=token)
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=siswa&amp;filter=akun_lama"' in isi
    assert 'class="admin-tautan-teks" href="/admin?section=siswa&amp;filter=akun_lama"' not in isi


# --- S3 (5 Des 2026): tampilan detail dan daftar guru ikut mockup -------------------------------


def test_tab_detail_guru_memakai_tablist_dengan_aria_selected(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, "%s&id=%s&tab=murid" % (RUTE, _id(MANDIRI)), cookie=token)
    assert kode == 200
    assert 'role="tablist" aria-label="Bagian detail guru"' in isi
    assert 'role="group"' not in isi
    assert 'aria-selected="true" aria-current="page"' in isi


def test_daftar_guru_tanpa_hasil_memakai_kalimat_ganti_filter(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, RUTE + "&status=nonaktif", cookie=token)
    assert kode == 200
    assert "Tidak ada guru di filter ini" in isi and "Ganti filter." in isi
    assert "Tidak ada guru di filter ini. Ganti filter." not in isi


def test_zona_bahaya_guru_biasa_memakai_tombol_nonaktifkan(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(MANDIRI)), cookie=token)
    assert kode == 200
    zona = isi.split('aria-label="Zona bahaya"', 1)[1]
    assert 'class="admin-tombol admin-bahaya" href="/admin/guru/nonaktifkan?id=%s"' % _id(MANDIRI) in zona
    assert "Nonaktifkan guru…" in zona


def test_zona_bahaya_koordinator_tombol_nonaktifkan_tidak_aktif(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(LEMBAGA_GURU)), cookie=token)
    assert kode == 200
    zona = isi.split('aria-label="Zona bahaya"', 1)[1]
    assert '<button type="button" class="admin-tombol admin-bahaya" disabled>Nonaktifkan guru' in zona
    assert "/admin/guru/nonaktifkan" not in zona


def test_form_buat_guru_memakai_nama_pengguna_tanpa_field_sandi_baru(siap):
    token = _admin(siap)
    kode, isi, _ = _minta(siap, RUTE_BUAT, cookie=token)
    assert kode == 200
    assert '<label>Nama pengguna<input name="alias"' in isi
    assert "Alias akun" not in isi
    assert 'name="sandi_baru"' not in isi and 'name="reauth"' in isi


# Mockup 8 Des (guruBaru): satu jejak "Guru > Buat akun guru", sandi di satu baris, CSV di dalam lipatan.
def test_form_buat_guru_tanpa_jejak_dobel_dan_sandi_sebaris():
    import admin_pages
    # Arrange / Act
    tanpa_jejak = admin_pages.form_buat_keluarga("c", "t", jejak=False)
    dengan_jejak = admin_pages.form_buat_keluarga("c", "t")
    # Assert
    assert 'class="admin-jejak"' not in tanpa_jejak
    assert dengan_jejak.count('class="admin-jejak"') == 1
    assert '<option value="">Belum, nanti saja</option>' in tanpa_jejak
    assert 'class="admin-form-baris"' in tanpa_jejak and "<label>Sandi admin<input" in tanpa_jejak


def test_render_bulk_awal_kelola_akun_ada_di_dalam_lipatan_csv():
    import admin_pages
    isi = admin_pages.render_bulk_awal("c", "t")
    assert isi.startswith('<details class="admin-kartu"><summary>Buat banyak akun sekaligus (CSV)</summary>')
    assert isi.index("Kelola akun guru terpilih") < isi.index("</details>")
    assert "Tinjau CSV" in isi

# Mockup 8 Des (guru daftar): sub nama "aktif N hari lalu", kartu galat, dan enam hal Guru terbaik.
def test_aktif_sejak_menghitung_hari_dari_aktivitas_terakhir():
    import admin_guru_rumah_pages as rp
    assert rp._aktif_sejak("2026-12-05 10:00:00", "2026-12-08 09:00:00") == "aktif 3 hari lalu"
    assert rp._aktif_sejak("2026-12-08 01:00:00", "2026-12-08 09:00:00") == "aktif hari ini"
    assert rp._aktif_sejak(None, "2026-12-08 09:00:00") == "—"
    assert rp._aktif_sejak(1733400000, "2026-12-08 09:00:00") == "—"


def test_render_galat_daftar_guru_tidak_menyamar_sebagai_daftar_kosong():
    import admin_guru_rumah_pages as rp
    isi = rp.render_galat_daftar()
    assert "Daftar guru tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert "Belum ada guru" not in isi


def test_rincian_bintang_enam_hal_dan_belum_ada_data():
    import admin_guru_bintang_pages as bp
    import bintang_guru as bg
    metrik = bg.Metrik(hadir=80, izin=1, ubah=0, keluhan=0, pengganti=(2, 3), lapor=90, lanjut=(3, 4))
    isi = bp._rincian_html(metrik)
    assert "<li>Hadir sesuai jadwal 80%</li>" in isi
    assert "<li>Izin 1× · ganti jadwal 0×</li>" in isi
    assert "<li>Keluhan tercatat 0×</li>" in isi
    assert "<li>Terima tawaran pengganti 2 dari 3</li>" in isi
    assert "<li>Laporan sesi tepat waktu 90%</li>" in isi
    assert "<li>Murid lanjut paket 75%</li>" in isi
    kosong = bp._rincian_html(None)
    assert kosong.count("<li>") == 6 and "<li>Keluhan tercatat belum ada data</li>" in kosong

# Mockup 8 Des (guruD): tab Murid memuat jumlah, banner Belum masuk lembaga di Ringkasan, kartu galat detail.
def test_label_tab_murid_memuat_jumlah_anak():
    import admin_guru_rumah_pages as rp
    assert rp._label_tab("murid", "Murid", 3) == "Murid (3)"
    assert rp._label_tab("honor", "Honor", 3) == "Honor"


def test_banner_belum_lembaga_hanya_untuk_guru_tanpa_lembaga():
    from types import SimpleNamespace
    import admin_guru_rumah_pages as rp
    tanpa = SimpleNamespace(baris=SimpleNamespace(lembaga=None))
    dengan = SimpleNamespace(baris=SimpleNamespace(lembaga="Jagomat"))
    isi = rp._banner_belum_lembaga(tanpa, boleh_aksi=False, lembaga=())
    assert "Belum masuk lembaga." in isi and "Guru ini belum bisa menerima murid." in isi
    assert rp._banner_belum_lembaga(dengan, boleh_aksi=False, lembaga=()) == ""


# --- Temuan uji 16 Des 2026 (lanjutan): admin mencari hapus login di samping "Nonaktifkan guru" ------------

def _detail(siap, nama):
    kode, isi, _ = _minta(siap, "%s&id=%s" % (RUTE, _id(nama)), cookie=_admin(siap))
    assert kode == 200
    return isi


def test_hapus_login_guru_bebas_hanya_di_zona_bahaya(siap):
    isi = _detail(siap, MANDIRI)
    sebelum, zona = isi.split('aria-label="Zona bahaya"', 1)
    tautan = "aksi=account_login_delete&amp;id=%s&amp;dari=guru" % _id(MANDIRI)
    assert tautan in zona and "Tinjau penghapusan login" in zona
    assert rumah.COPY_HAPUS_LOGIN in zona
    assert "account_login_delete" not in sebelum            # satu aksi satu entry point
    assert "Lihat anak" in sebelum and "Tambah ke lembaga" in sebelum   # kartu Tindakan tetap ada


@pytest.mark.parametrize("peran", ["pemilik", "anggota"])
def test_hapus_login_guru_di_lembaga_alasannya_di_zona_bahaya(siap, peran):
    nama = LEMBAGA_GURU
    if peran == "anggota":
        nama = MANDIRI
        with siap.buka() as kon:
            lid = lembaga_store.lembaga_milik(kon, LEMBAGA_GURU)["id"]
            lembaga_store.tambah_anggota(kon, lembaga_id=lid, guru=MANDIRI)
    isi = _detail(siap, nama)
    zona = isi.split('aria-label="Zona bahaya"', 1)[1]
    assert "Hapus login tidak tersedia: akun ini masih %s lembaga Lembaga Rumah" % peran in zona
    assert "Nonaktifkan guru tidak menghapus login" in zona
    assert "account_login_delete" not in isi


def test_kartu_tindakan_tidak_tampil_kosong(siap):
    isi = _detail(siap, LEMBAGA_GURU)   # di lembaga dan tanpa anak: tidak ada butir Tindakan
    assert "<h2>Tindakan</h2>" not in isi
