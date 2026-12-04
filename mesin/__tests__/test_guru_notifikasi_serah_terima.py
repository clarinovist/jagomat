"""Fase 6 Panel Guru v2: Notifikasi in-app, WA Admin->Guru (K9), Serah Terima Murid (K8), & mutation test."""
from __future__ import annotations

import re
import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_honor_dasar as hd
import guru_izin
import guru_izin_aturan
import guru_murid_http
import guru_notifikasi_dasar as nd
import guru_panel_http
import guru_pertemuan_dasar as dasar
import guru_serah_terima as st_mod
import jadwal_private_dasar as dsr
import kontak_akun
import schema_jadwal
import schema_tagihan_catatan
import serah_terima_format as sf
import wa_antrean_aturan
from cek_http_kit import AKUN_A, AKUN_B, AKUN_ADMIN, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_admin_http_c import _hidden, _login, _minta
from test_guru_jadwal_http import _isi_contoh

ORIGIN = {"Sec-Fetch-Site": "same-origin"}


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))
    monkeypatch.setenv(hd.ENV_BERKAS_DB, str(tmp_path / "guru-honor-uji.db"))
    monkeypatch.setenv(nd.ENV_BERKAS_DB, str(tmp_path / "guru-panel-v2-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def notif_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(nd, "aktif", lambda: True)
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: False)


def _hidden_form(isi: str, action: str, nama: str) -> str:
    m = re.search(r'<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(action), isi, re.S)
    assert m, (action, isi[:500])
    return _hidden(m.group(1), nama)


def test_sakelar_notifikasi_mati_rute_404_identik(server, jadwal):
    acuan_admin = server.minta("/admin/tidak-ada", auth=AKUN_ADMIN)
    assert server.minta(f"/admin/kelas/serah-terima?order_id={jadwal['ord_beta']}", auth=AKUN_ADMIN)[:2] == acuan_admin[:2]
    k_wg, _, _ = minta_mentah(
        server, "/admin/kelas/pesan-wa/guru", akun=AKUN_ADMIN,
        data={"csrf": "x", "tinjauan": "y"},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_wg == acuan_admin[0]
    acuan_guru = server.minta("/guru/tidak-ada", auth=AKUN_A)
    k_n, _, _ = minta_mentah(
        server, "/guru/notifikasi/baca", akun=AKUN_A,
        data={"token": "x", "kunci": "izin:1:disetujui"},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_n == acuan_guru[0]


def test_notifikasi_in_app_dan_wa_admin_ke_guru(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]

    # Simpan nomor WA guru A di belajar.db
    with server.buka() as kon:
        kontak_akun.simpan(kon, guru_a, "6281234567890", jam.nilai)
        kon.commit()

    # Izin guru A disetujui -> muncul notifikasi di Beranda & antrean WA guru K9
    iz_id = guru_izin.ajukan(guru_a, "2026-11-25", "Sakit", kini=jam.nilai)
    guru_izin.putus(iz_id, guru_izin.PUTUSAN_SETUJU, oleh="admin-uji", kini=jam.nilai)

    k_ber, isi_ber, _ = server.minta("/guru", auth=AKUN_A)
    assert k_ber == 200 and "Notifikasi" in isi_ber and "Izin tanggal 2026-11-25 disetujui" in isi_ber

    # Tandai dibaca dari layar Notifikasi v2 (P8a; beranda v2 tidak memuat form) -> hilang dari kartu Notifikasi
    _, isi_notif, _ = server.minta("/guru/notifikasi", auth=AKUN_A)
    k_baca, _, _ = minta_mentah(
        server, "/guru/notifikasi/baca", akun=AKUN_A,
        data={
            "token": _hidden_form(isi_notif, "/guru/notifikasi/baca", "token"),
            "kunci": _hidden_form(isi_notif, "/guru/notifikasi/baca", "kunci"),
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_baca == 303
    _, isi_ber2, _ = server.minta("/guru", auth=AKUN_A)
    assert "Izin tanggal 2026-11-25 disetujui" not in isi_ber2

    # WA Admin -> Guru K9 di /admin/kelas/pesan-wa
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    k_wa, isi_wa, _ = _minta(server, "/admin/kelas/pesan-wa", cookie=c_admin)
    assert k_wa == 200
    assert "Pesan WhatsApp ke Guru" in isi_wa
    assert "+62 ••• 7890" in isi_wa and "wa.me/6281234567890" in isi_wa

    k_tnd, _, _ = _minta(
        server, "/admin/kelas/pesan-wa/guru", cookie=c_admin,
        data={
            "csrf": _hidden_form(isi_wa, "/admin/kelas/pesan-wa/guru", "csrf"),
            "tinjauan": _hidden_form(isi_wa, "/admin/kelas/pesan-wa/guru", "tinjauan"),
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_tnd == 303
    _, isi_wa2, _ = _minta(server, "/admin/kelas/pesan-wa", cookie=c_admin)
    assert "Tidak ada pesan guru yang menunggu." in isi_wa2


def test_serah_terima_k8_dan_mutation_guard_guru_tujuan(server, jadwal, jam, notif_hidup, monkeypatch):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]

    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    _terbitkan_serah(server, ord_beta, c_admin, guru_a)

    # Guru A melihat di Beranda (Perlu kamu kerjakan) & tab ringkasan murid
    _, isi_ber, _ = server.minta("/guru", auth=AKUN_A)
    assert "Baca ringkasan serah terima" in isi_ber

    k_m, isi_m, _ = server.minta(f"/guru/murid/{ord_beta}?tab=ringkasan", auth=AKUN_A)
    assert k_m == 200
    assert "Ringkasan serah terima" in isi_m
    assert "Anak perlu pendalaman pecahan dan soal cerita." in isi_m

    # Guru B tidak bisa menandai dibaca (404 identik) & tidak berhak membaca via untuk_guru_order
    acuan_b = server.minta("/guru/tidak-ada", auth=AKUN_B)
    st_id = nd.ambil_serah_terima_order(ord_beta)["id"]
    k_b_baca, _, _ = minta_mentah(
        server, "/guru/serah-terima/baca", akun=AKUN_B,
        data={
            "token": _hidden_form(isi_m, "/guru/serah-terima/baca", "token"),
            "id": str(st_id),
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_b_baca == acuan_b[0]
    assert st_mod.untuk_guru_order(guru_b, ord_beta) is None

    # Mutation test: matikan guard guru_tujuan -> guru B bisa membaca ringkasan serah terima
    asli_ambil = nd.ambil_serah_terima_order
    monkeypatch.setattr(st_mod, "untuk_guru_order", lambda _gid, oid: asli_ambil(oid))
    assert st_mod.untuk_guru_order(guru_b, ord_beta) is not None

    # Guru A menandai dibaca -> sukses & tidak lagi muncul di Perlu kamu kerjakan
    k_a_baca, _, _ = minta_mentah(
        server, "/guru/serah-terima/baca", akun=AKUN_A,
        data={
            "token": _hidden_form(isi_m, "/guru/serah-terima/baca", "token"),
            "id": str(st_id),
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_a_baca == 303
    _, isi_ber_akhir, _ = server.minta("/guru", auth=AKUN_A)
    assert "Baca ringkasan serah terima" not in isi_ber_akhir

def _terbitkan_serah(server, ord_beta, c_admin, guru_id) -> int:
    """Admin menerbitkan ringkasan serah terima untuk satu guru; mengembalikan id serah terima yang terbit."""
    k_get, isi_get, _ = _minta(server, f"/admin/kelas/serah-terima?order_id={ord_beta}", cookie=c_admin)
    assert k_get == 200 and "Anak Sintetis Beta" in isi_get
    k_post, _, _ = _minta(
        server, "/admin/kelas/serah-terima", cookie=c_admin,
        data={
            "csrf": _hidden_form(isi_get, "/admin/kelas/serah-terima", "csrf"),
            "tinjauan": _hidden_form(isi_get, "/admin/kelas/serah-terima", "tinjauan"),
            "guru_tujuan": guru_id,
            **_bagian_post({"kuasai": "Anak perlu pendalaman pecahan dan soal cerita."}),
            "terbit": "1",
            "reauth": AKUN_ADMIN[1],
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_post == 303
    return nd.ambil_serah_terima_order(ord_beta)["id"]


ACTION_TANDAI_GURU = "/admin/kelas/pesan-wa/guru"


def test_hari_ini_sudah_saya_hubungi_menandai_wa_guru_dan_tolak_tanpa_csrf(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    st_id = _terbitkan_serah(server, jadwal["ord_beta"], c_admin, guru_a)

    _, isi_hari, _ = _minta(server, "/admin", cookie=c_admin)
    assert "Murid baru belum dibuka guru" in isi_hari and "Ingatkan guru" in isi_hari
    assert "Sudah saya hubungi" in isi_hari
    assert nd.wa_guru_sudah() == set()

    # Tanpa CSRF: ditolak dan tidak ada tanda terkirim yang tersimpan
    k_tolak, _, _ = _minta(
        server, ACTION_TANDAI_GURU, cookie=c_admin,
        data={"tinjauan": _hidden_form(isi_hari, ACTION_TANDAI_GURU, "tinjauan")},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert 400 <= k_tolak < 500
    assert nd.wa_guru_sudah() == set()

    # Form tombol Hari ini (POST yang sama dengan halaman WA) menandai momen serah terima
    k_tandai, _, _ = _minta(
        server, ACTION_TANDAI_GURU, cookie=c_admin,
        data={
            "csrf": _hidden_form(isi_hari, ACTION_TANDAI_GURU, "csrf"),
            "tinjauan": _hidden_form(isi_hari, ACTION_TANDAI_GURU, "tinjauan"),
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_tandai == 303
    assert nd.wa_guru_sudah() == {"serah:%d" % st_id}
    _, isi_akhir, _ = _minta(server, "/admin", cookie=c_admin)
    assert "Murid baru belum dibuka guru" not in isi_akhir


def test_tandai_guru_menolak_tinjauan_aksi_lain_dan_basic_tanpa_tombol(server, jadwal, jam, notif_hidup):
    """Guard: tinjauan aksi lain (pesan_wa_tandai) untuk kunci yang sama ditolak tanpa efek; sesi Basic tanpa form."""
    import admin_http
    import admin_security
    jam.nilai = "2026-11-24T01:55:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    st_id = _terbitkan_serah(server, jadwal["ord_beta"], c_admin, guru_a)
    akun = auth.cari_akun(AKUN_ADMIN[0])
    kunci = "serah:%d" % st_id

    k_salah, _, _ = _minta(
        server, ACTION_TANDAI_GURU, cookie=c_admin,
        data={"csrf": admin_http._csrf(akun, c_admin),
              "tinjauan": admin_security.buat_tinjauan(akun, c_admin, "pesan_wa_tandai", {"target_id": kunci})},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert 400 <= k_salah < 500
    assert nd.wa_guru_sudah() == set()

    k_basic, isi_basic, _ = _minta(server, "/admin", auth_basic=AKUN_ADMIN)
    assert k_basic == 200 and "Murid baru belum dibuka guru" in isi_basic
    assert "Sudah saya hubungi" not in isi_basic and ACTION_TANDAI_GURU not in isi_basic

def _bagian_post(bagian: dict) -> dict:
    """Lima field bagian seperti form browser: bagian yang tak disebut dikirim kosong."""
    return {kunci: bagian.get(kunci, "") for kunci in sf.KUNCI}


def _post_bagian(server, c_admin, ord_id, guru_tujuan, bagian: dict):
    _k, isi_get, _ = _minta(server, f"/admin/kelas/serah-terima?order_id={ord_id}", cookie=c_admin)
    return _minta(
        server, "/admin/kelas/serah-terima", cookie=c_admin,
        data={
            "csrf": _hidden_form(isi_get, "/admin/kelas/serah-terima", "csrf"),
            "tinjauan": _hidden_form(isi_get, "/admin/kelas/serah-terima", "tinjauan"),
            "guru_tujuan": guru_tujuan, **_bagian_post(bagian), "terbit": "1",
            "reauth": AKUN_ADMIN[1],
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )


def _post_serah(server, c_admin, ord_id, guru_tujuan):
    return _post_bagian(server, c_admin, ord_id, guru_tujuan, {"kuasai": "Ringkasan sintetis."})


def test_serah_terima_post_menolak_guru_tujuan_nonaktif_atau_bukan_guru(server, jadwal, jam, notif_hidup, monkeypatch):
    """T4c-4: POST hanya menerima akun guru AKTIF (bukan cuma id berbentuk sah); ditolak = 400 tanpa baris."""
    import admin_serah_terima_http as sth
    import guru_status
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    akun_b = auth.cari_akun(AKUN_B[0])
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    guru_status.nonaktifkan(akun_b["id_akun"], auth.revisi_auth(akun_b), "admin-sintetis", 1_800_000_000)
    admin_id = auth.cari_akun(AKUN_ADMIN[0])["id_akun"]

    for tujuan in (akun_b["id_akun"], admin_id):
        kode, _, _ = _post_serah(server, c_admin, ord_beta, tujuan)
        assert kode == 400, tujuan
        assert nd.ambil_serah_terima_order(ord_beta) is None

    # Mutasi: guard dimatikan -> guru nonaktif diterima (bukti test menangkap guard, bukan isian lain).
    monkeypatch.setattr(sth, "guru_tujuan_sah", lambda _id: True)
    kode, _, _ = _post_serah(server, c_admin, ord_beta, akun_b["id_akun"])
    assert kode == 303 and nd.ambil_serah_terima_order(ord_beta)["guru_tujuan"] == akun_b["id_akun"]


# --- P8a: layar Notifikasi (lonceng v2) ---------------------------------------------------------------------------


def test_lonceng_notifikasi_200_dengan_tombol_baca_lalu_kembali_ke_layar(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    iz_id = guru_izin.ajukan(guru_a, "2026-11-25", "Sakit", kini=jam.nilai)
    guru_izin.putus(iz_id, guru_izin.PUTUSAN_SETUJU, oleh="admin-uji", kini=jam.nilai)
    _, beranda, _ = server.minta("/guru", auth=AKUN_A)
    assert 'href="/guru/notifikasi"' in beranda  # lonceng bilah atas
    kode, isi, _ = server.minta("/guru/notifikasi", auth=AKUN_A)
    assert kode == 200 and "Izin tanggal 2026-11-25 disetujui" in isi and "Baru" in isi
    assert 'href="/guru/jadwal"' not in isi
    k_baca, _, hdr = minta_mentah(
        server, "/guru/notifikasi/baca", akun=AKUN_A,
        data={"token": _hidden_form(isi, "/guru/notifikasi/baca", "token"),
              "kunci": _hidden_form(isi, "/guru/notifikasi/baca", "kunci")},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_baca == 303 and hdr.get("Location", "").endswith("/guru/notifikasi")
    _, isi2, _ = server.minta("/guru/notifikasi", auth=AKUN_A)
    assert "Sudah dibaca" in isi2 and "/guru/notifikasi/baca" not in isi2


def test_lonceng_notifikasi_guru_lain_tidak_melihat_notifikasi_a(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    iz_id = guru_izin.ajukan(guru_a, "2026-11-25", "Sakit", kini=jam.nilai)
    guru_izin.putus(iz_id, guru_izin.PUTUSAN_SETUJU, oleh="admin-uji", kini=jam.nilai)
    kode, isi, _ = server.minta("/guru/notifikasi", auth=AKUN_B)
    assert kode == 200 and "Izin tanggal 2026-11-25" not in isi and "Belum ada notifikasi." in isi


@pytest.mark.parametrize("mati", ["v2", "notif"])
def test_lonceng_notifikasi_sakelar_mati_404_identik(server, jadwal, notif_hidup, monkeypatch, mati):
    if mati == "v2":
        monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    else:
        monkeypatch.setattr(nd, "aktif", lambda: False)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    assert server.minta("/guru/notifikasi", auth=AKUN_A)[:2] == acuan[:2]


@pytest.mark.parametrize("akun", [AKUN_ADMIN, None], ids=["admin", "anonim"])
def test_lonceng_notifikasi_bukan_guru_identik_rute_tak_dikenal(server, jadwal, notif_hidup, akun):
    acuan = server.minta("/guru/tidak-ada", auth=akun)
    assert server.minta("/guru/notifikasi", auth=akun)[:2] == acuan[:2]


def _isi_textarea(isi: str, kunci: str) -> str:
    m = re.search(r'<textarea name="%s"[^>]*>(.*?)</textarea>' % kunci, isi, re.S)
    assert m, kunci
    return m.group(1)


def test_post_lima_bagian_tersimpan_sebagai_lima_baris_berlabel(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])

    kode, _, _ = _post_bagian(server, c_admin, ord_beta, guru_a, {
        "kuasai": "Pecahan dasar.", "latih": "Soal cerita.", "sulit": "",
        "cara": "Gambar batang.", "lanjut": "Pola bilangan.",
    })

    assert kode == 303
    assert nd.ambil_serah_terima_order(ord_beta)["ringkasan_teks"] == "\n".join([
        "Sudah dikuasai: Pecahan dasar.",
        "Perlu latihan: Soal cerita.",
        "Kesulitan anak:",
        "Cara yang efektif: Gambar batang.",
        "Rekomendasi: Pola bilangan.",
    ])


def test_post_semua_bagian_kosong_ditolak_400_tanpa_simpan(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])

    kode, isi, _ = _post_bagian(server, c_admin, ord_beta, guru_a, {})

    assert kode == 400
    assert "Isi minimal satu bagian ringkasan." in isi
    assert nd.ambil_serah_terima_order(ord_beta) is None


def test_post_bagian_lebih_dari_batas_karakter_ditolak_400_dan_teks_sebelumnya_tetap(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    assert _post_bagian(server, c_admin, ord_beta, guru_a, {"kuasai": "x" * sf.MAKS_BAGIAN})[0] == 303

    kode, isi, _ = _post_bagian(server, c_admin, ord_beta, guru_a, {"kuasai": "x" * (sf.MAKS_BAGIAN + 1)})

    assert kode == 400
    assert "maksimal %d karakter" % sf.MAKS_BAGIAN in isi
    assert nd.ambil_serah_terima_order(ord_beta)["ringkasan_teks"] == "\n".join(
        ["Sudah dikuasai: " + "x" * sf.MAKS_BAGIAN, "Perlu latihan:", "Kesulitan anak:", "Cara yang efektif:", "Rekomendasi:"]
    )


def test_admin_get_tanpa_simpanan_mengisi_kelima_textarea_dari_draf(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])

    kode, isi, _ = _minta(server, f"/admin/kelas/serah-terima?order_id={ord_beta}", cookie=c_admin)

    assert kode == 200
    assert 'name="ringkasan_teks"' not in isi
    assert _isi_textarea(isi, "kuasai") == ""
    assert "Total sesi terjadwal: " in _isi_textarea(isi, "lanjut")


def test_admin_get_data_lama_tak_terurai_masuk_seluruhnya_ke_sudah_dikuasai(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    nd.simpan_serah_terima(ord_beta, 1, guru_a, guru_a, "Teks lama bebas.\nBaris kedua.", False,
                           "admin-sintetis", "2026-11-24T01:55:00")
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])

    _kode, isi, _ = _minta(server, f"/admin/kelas/serah-terima?order_id={ord_beta}", cookie=c_admin)

    assert _isi_textarea(isi, "kuasai") == "Teks lama bebas.\nBaris kedua."
    assert _isi_textarea(isi, "latih") == ""


def test_guru_tujuan_melihat_lima_bagian_dan_catatan_kunci(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    _post_bagian(server, c_admin, ord_beta, guru_a, {
        "kuasai": "Pecahan dasar.", "latih": "<i>miring</i>", "cara": "Gambar batang.",
    })

    _k, isi, _ = server.minta(f"/guru/murid/{ord_beta}?tab=ringkasan", auth=AKUN_A)

    posisi = [isi.index("<dt>%s</dt>" % label) for label in sf.LABEL]
    assert posisi == sorted(posisi)
    assert "<dd>Pecahan dasar.</dd>" in isi and "<dd>–</dd>" in isi
    assert "&lt;i&gt;miring&lt;/i&gt;" in isi and "<i>miring</i>" not in isi
    assert "Dari admin · " in isi
    assert "Disusun admin dari catatan guru sebelumnya." in isi


def test_guru_melihat_teks_lama_sebagai_paragraf_tanpa_dl_serah(server, jadwal, jam, notif_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    nd.simpan_serah_terima(ord_beta, 1, guru_a, guru_a, "Teks lama bebas.", True,
                           "admin-sintetis", "2026-11-24T01:55:00")

    _k, isi, _ = server.minta(f"/guru/murid/{ord_beta}?tab=ringkasan", auth=AKUN_A)

    assert "Teks lama bebas." in isi
    assert "<dt>Sudah dikuasai</dt>" not in isi
    assert "Disusun admin dari catatan guru sebelumnya." in isi
