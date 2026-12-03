"""Fase 5 Panel Guru v2: tawaran guru pengganti, konfirmasi admin, batal, persiapan, & akses terbatas K5."""
from __future__ import annotations

import re
import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_izin
import guru_izin_aturan
import guru_jadwal_tetap_dasar as tetap
import guru_panel_http
import guru_pengganti
import guru_pengganti_tawar as tawar_db
import guru_pertemuan_aturan as aturan_p
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import jadwal_store as js
import schema_jadwal
import schema_tagihan_catatan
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
    monkeypatch.setenv(tawar_db.ENV_BERKAS_DB, str(tmp_path / "guru-pengganti-uji.db"))
    monkeypatch.setenv(tetap.ENV_DB, str(tmp_path / "guru-jadwal-tetap-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def v2_pengganti_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(tawar_db, "aktif", lambda: True)


def _pertemuan_pertama(jadwal):
    with js.buka(admin_store.BAWAAN) as kon:
        row = kon.execute(
            "SELECT id, ke, mulai, kelompok_id FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai LIMIT 1",
            (jadwal["ord_beta"],),
        ).fetchone()
        return dict(row)


def _guru_kosong_sepekan(guru_id: str) -> None:
    """Jadwal tetap luas untuk calon pengganti: P9-3 memeriksa ulang calon KOSONG di jam sesi saat Konfirmasi."""
    blok = ";".join("%d@420-1260" % hari for hari in range(1, 8))
    tetap.tetapkan_admin(guru_akun=guru_id, blok=blok, admin_akun=auth.cari_akun(AKUN_ADMIN[0])["id_akun"],
                         dibuat="2026-11-19T00:00:00")


def _login_cookie(server, akun):
    return _login(server, akun[0], akun[1])


def _hidden_form(isi: str, action: str, nama: str) -> str:
    m = re.search(r'<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(action), isi, re.S)
    assert m, (action, isi[:500])
    return _hidden(m.group(1), nama)


def _post_cookie(server, jalur, cookie, data):
    return _minta(
        server,
        jalur,
        cookie=cookie,
        data=data,
        headers={"Origin": server.alamat, **ORIGIN},
    )


def test_sakelar_pengganti_mati_rute_identik_404(server, jadwal, jam):
    jam.nilai = "2026-11-23T01:55:00"
    acuan_admin = server.minta("/admin/tidak-ada", auth=AKUN_ADMIN)
    assert server.minta("/admin/jadwal/pengganti", auth=AKUN_ADMIN)[:2] == acuan_admin[:2]
    acuan_guru = server.minta("/guru/tidak-ada", auth=AKUN_B)
    k_tolak, _, _ = minta_mentah(
        server, "/guru/pengganti/terima", akun=AKUN_B,
        data={"token": "x", "tawaran_id": "1"},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_tolak == acuan_guru[0]


def test_alur_tawar_terima_konfirmasi_dan_k5_terbatas_lalu_cabut(server, jadwal, jam, v2_pengganti_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    sesi = _pertemuan_pertama(jadwal)
    pid = int(sesi["id"])
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]
    _guru_kosong_sepekan(guru_b)

    # Guru A mengajukan izin H-2 agar sesi muncul di daftar admin/jadwal/pengganti
    iz_id = guru_izin.ajukan(guru_a, "2026-11-25", "Sakit", kini=jam.nilai)
    guru_izin.putus(iz_id, guru_izin.PUTUSAN_SETUJU, oleh="admin-uji", kini=jam.nilai)

    # Guru A isi persiapan sesi via detail sesi di kalender (/guru/jadwal-mengajar?sesi=...)
    k_det, isi_det, _ = server.minta(f"/guru/jadwal-mengajar?sesi={pid}", auth=AKUN_A)
    assert k_det == 200 and f"/guru/pertemuan/{pid}/persiapan" in isi_det
    k_prep, _, _ = minta_mentah(
        server, f"/guru/pertemuan/{pid}/persiapan", akun=AKUN_A,
        data={"token": _hidden(isi_det, "token"), "catatan": "Ulang materi pecahan sederhana dahulu."},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_prep == 303

    # P9-3 (6866da77): pengganti harus KOSONG di jam sesi menurut jadwal tetap; guru B diberi jam Senin-Sabtu 09.00-20.00.
    tetap.tetapkan_admin(guru_akun=guru_b, blok=";".join("%d@540-1200" % h for h in range(1, 7)),
                         admin_akun=auth.cari_akun(AKUN_ADMIN[0])["id_akun"], dibuat="2026-11-19T00:00:00")

    # Admin login cookie & tawarkan sesi ke guru B lewat HTTP (reauth + tinjauan + CSRF)
    c_admin = _login_cookie(server, AKUN_ADMIN)
    k_adm, isi_adm, _ = _minta(server, "/admin/jadwal/pengganti", cookie=c_admin)
    assert k_adm == 200 and "Tawarkan pengganti" in isi_adm

    k_taw, _, _ = _post_cookie(
        server,
        "/admin/jadwal/pengganti/tawar",
        c_admin,
        {
            "csrf": _hidden(isi_adm, "csrf"),
            "tinjauan": _hidden(isi_adm, "tinjauan"),
            "guru_id": guru_b,
            "reauth": AKUN_ADMIN[1],
        },
    )
    assert k_taw == 303
    tawaran = [t for t in tawar_db.semua_tawaran() if t["pertemuan_id"] == pid]
    assert len(tawaran) == 1 and tawaran[0]["status"] == tawar_db.STATUS_DITAWARKAN

    # Sebelum konfirmasi: kepemilikan efektif masih guru_a
    assert guru_pengganti.peta().get(pid) is None

    # Guru B melihat tawaran di Beranda dan menerima
    k_ber, isi_ber, _ = server.minta("/guru", auth=AKUN_B)
    assert k_ber == 200 and "Kelas pengganti" in isi_ber and "Terima" in isi_ber
    k_ter, _, _ = minta_mentah(
        server, "/guru/pengganti/terima", akun=AKUN_B,
        data={"token": _hidden(isi_ber, "token"), "tawaran_id": str(tawaran[0]["id"])},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_ter == 303
    # P9-3: terima = langsung terjadwal bila server menghitung ulang syaratnya lolos (tanpa konfirmasi admin).
    assert [t for t in tawar_db.semua_tawaran() if t["pertemuan_id"] == pid][0]["status"] == tawar_db.STATUS_DIKONFIRMASI
    assert guru_pengganti.peta().get(pid) == guru_b

    # Guru A tidak bisa merespons tawaran milik Guru B (404 identik)
    acuan_a = server.minta("/guru/tidak-ada", auth=AKUN_A)
    with pytest.raises(Exception):
        tawar_db.respons_guru(tawaran[0]["id"], guru_a, True, jam.nilai)
    k_a, _, _ = minta_mentah(
        server, "/guru/pengganti/tolak", akun=AKUN_A,
        data={"token": _hidden(isi_ber, "token"), "tawaran_id": str(tawaran[0]["id"])},
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_a == acuan_a[0]

    assert guru_pengganti.peta().get(pid) == guru_b

    # K5: Guru B mendapat akses terbatas di halaman pertemuan, bukan profil penuh murid
    k_p, isi_p, _ = server.minta(f"/guru/pertemuan/{pid}", auth=AKUN_B)
    assert k_p == 200
    assert "Info terbatas pengganti" in isi_p
    assert "Ulang materi pecahan sederhana dahulu." in isi_p
    assert "Anak Sintetis Beta" in isi_p

    # Profil murid penuh tetap 404 untuk guru B (K5)
    acuan_b = server.minta("/guru/tidak-ada", auth=AKUN_B)
    assert server.minta(f"/guru/murid/{jadwal['ord_beta']}", auth=AKUN_B)[:2] == acuan_b[:2]

    # Setelah laporan sesi terkirim: akses terbatas dicabut otomatis (K5)
    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
    kunci = aturan_p.kunci_pertemuan(jadwal["ord_beta"], int(sesi["ke"]))
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci, mulai=sesi["mulai"], pertemuan_ke=int(sesi["ke"]),
        guru_akun=guru_b, materi=["Pecahan"], catatan_anak_ortu={sid: "Baik sekali"},
        catatan_kelompok=None, status="terkirim", dibuat=jam.nilai,
    ))
    with js.buka(admin_store.BAWAAN) as kon_j:
        info = tawar_db.akses_terbatas_pengganti(kon_j, guru_b, pid, jam.nilai)
        assert info is not None and info["terkirim"] is True
    k_p2, isi_p2, _ = server.minta(f"/guru/pertemuan/{pid}", auth=AKUN_B)
    assert k_p2 == 200
    assert "Akses persiapan berakhir setelah laporan sesi dikirim." in isi_p2
    assert "Ulang materi pecahan sederhana dahulu." not in isi_p2


def test_k4_tunjuk_langsung_dan_batal_mengembalikan_guru_asal(server, jadwal, jam, v2_pengganti_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    sesi = _pertemuan_pertama(jadwal)
    pid = int(sesi["id"])
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]

    # Tunjuk langsung K4 tetap bekerja via guru_izin.tetapkan_pengganti
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=guru_b, oleh="admin-uji", kini=jam.nilai)
    assert guru_pengganti.peta().get(pid) == guru_b

    # Batalkan tawaran terkonfirmasi -> kembali ke guru_a
    tid = tawar_db.tawarkan(pid, None, guru_a, guru_b, "admin-uji", jam.nilai)
    tawar_db.respons_guru(tid, guru_b, True, jam.nilai)
    tawar_db.konfirmasi_admin(tid, "admin-uji", jam.nilai)
    assert guru_pengganti.peta().get(pid) == guru_b
    tawar_db.batalkan_admin(tid, "admin-uji", jam.nilai)
    assert guru_pengganti.peta().get(pid) == guru_a


def test_mutation_k5_dan_respons_guru(server, jadwal, jam, v2_pengganti_hidup, monkeypatch):
    """Mutation test: matikan pembatas status=='terkirim' -> catatan persiapan bocor setelah sesi dikirim."""
    jam.nilai = "2026-11-23T01:55:00"
    sesi = _pertemuan_pertama(jadwal)
    pid = int(sesi["id"])
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]

    tid = tawar_db.tawarkan(pid, None, guru_a, guru_b, "admin", jam.nilai)
    tawar_db.respons_guru(tid, guru_b, True, jam.nilai)
    tawar_db.konfirmasi_admin(tid, "admin", jam.nilai)
    tawar_db.simpan_persiapan(pid, guru_a, "Catatan rahasia persiapan.", jam.nilai)

    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
    kunci = aturan_p.kunci_pertemuan(jadwal["ord_beta"], int(sesi["ke"]))
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci, mulai=sesi["mulai"], pertemuan_ke=int(sesi["ke"]),
        guru_akun=guru_b, materi=["Pecahan"], catatan_anak_ortu={sid: "Baik sekali"},
        catatan_kelompok=None, status="terkirim", dibuat=jam.nilai,
    ))
    with js.buka(admin_store.BAWAAN) as kon_j:
        assert tawar_db.akses_terbatas_pengganti(kon_j, guru_b, pid, jam.nilai)["terkirim"] is True
        # Mutan: bypass status terkirim -> catatan persiapan bocor setelah sesi dikirim
        monkeypatch.setattr(tawar_db.catatan_sesi, "terkini_per_siswa", lambda *a, **kw: {sid: {"status": "draf"}})
        bocor = tawar_db.akses_terbatas_pengganti(kon_j, guru_b, pid, jam.nilai)
        assert bocor["terkirim"] is False and bocor["catatan_persiapan"] == "Catatan rahasia persiapan."


# --- detail sesi Panel Guru v2: form persiapan untuk guru utama (regresi 461caa0e) ----------------

FORM_PERSIAPAN = 'action="/guru/pertemuan/%d/persiapan"'


def test_v2_detail_guru_utama_melihat_form_persiapan(server, jadwal, jam, v2_pengganti_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    pid = int(_pertemuan_pertama(jadwal)["id"])

    kode, isi, _ = server.minta(f"/guru/jadwal-mengajar?sesi={pid}", auth=AKUN_A)

    assert kode == 200
    assert FORM_PERSIAPAN % pid in isi and "Catatan persiapan untuk pengganti" in isi
    assert "Kamu pengganti untuk sesi ini." not in isi


def test_v2_detail_pengganti_melihat_info_tanpa_form_persiapan(server, jadwal, jam, v2_pengganti_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    pid = int(_pertemuan_pertama(jadwal)["id"])
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    tawar_db.simpan_persiapan(pid, guru_a, "Catatan sintetis: ulang pembagian bersusun.", jam.nilai)
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=guru_b,
                                 oleh="admin-uji", kini=jam.nilai)

    kode, isi, _ = server.minta(f"/guru/jadwal-mengajar?sesi={pid}", auth=AKUN_B)

    assert kode == 200
    assert "Kamu pengganti untuk sesi ini." in isi and "Sebagai pengganti kamu hanya melihat" in isi
    assert "Catatan sintetis: ulang pembagian bersusun." in isi
    assert FORM_PERSIAPAN % pid not in isi and "Catatan persiapan untuk pengganti" not in isi


def test_v2_detail_sesi_guru_lain_404_identik(server, jadwal, jam, v2_pengganti_hidup):
    jam.nilai = "2026-11-23T01:55:00"
    pid = int(_pertemuan_pertama(jadwal)["id"])
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)

    hasil = server.minta(f"/guru/jadwal-mengajar?sesi={pid}", auth=AKUN_B)

    assert hasil[:2] == acuan[:2]
    assert FORM_PERSIAPAN % pid not in hasil[1]
