"""Halaman antrean periksa guru lewat HTTP (D2a): `/guru/periksa` dan `/guru/periksa/<sesi>`.

Gerbang `GURU_TUGAS_AKTIF` mati = 404 identik. Hanya guru pengampu anak yang tertaut yang melihat dan menulis; selain
itu 404 identik dengan rute tak dikenal, tanpa efek samping. Benar/salah per soal tampil tanpa kunci jawaban. Komentar
dan tanda bahas hanya sampai ke akun anak setelah guru menandai selesai. Server HTTP sungguhan, data sintetis.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest

import database
import form_token
import guru_catatan_dasar as catatan_dasar
import guru_periksa_baca as baca
import guru_periksa_http as gpe
import guru_pertemuan_aturan as aturan
import guru_tugas_aturan as gta
import guru_tugas_buat as gtb
import guru_tugas_dasar as gtd
import guru_tugas_pertemuan as gtp
import learning_cycle_http
import sessions
from cek_http_kit import AKUN_A, AKUN_B, id_akun, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_tugas_buat import MULAI
from test_guru_tugas_http import (  # noqa: F401  (fixture dan helper dari tes tugas HTTP)
    KINI_AWAL,
    _lepas_penempatan,
    _tandai_selesai,
    _topik,
    berkas_tugas,
    tugas,
)

TIDAK_ADA = "/guru/tidak-ada"
RUTE = "/guru/periksa"
POLA_TOKEN = re.compile(r'name="token" value="([^"]+)"')
POLA_ID_MENTAH = re.compile(r"kor_|klp_|akun_|siswa_id|order_id|malrule|diagnosis|kunci")
KOMENTAR = "Nilai tempat puluhan tertukar dengan satuan."
KOMENTAR_BERBAHAYA = "<b>tebal</b> & <script>x</script>"
PESAN_TERSIMPAN = "?pesan=tersimpan"


# --- fixture dan helper ----------------------------------------------------------------------------

@pytest.fixture()
def db_catatan_periksa(tmp_path, monkeypatch):
    berkas = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(berkas))
    return berkas


@pytest.fixture()
def periksa(server, tugas, berkas_tugas, db_catatan_periksa, monkeypatch):
    """Gerbang menyala. Anak Private (beta) punya tugas pertemuan 1 yang sudah selesai dikerjakan."""
    monkeypatch.setattr(learning_cycle_http, "_riwayat", {})
    sesi = _tugas_pertemuan(tugas, "beta", "privat")
    benar, total = _jawab(sesi)
    _tandai_selesai(sesi)
    return {**tugas, "sesi": sesi, "benar": benar, "total": total}


def _tugas_pertemuan(tugas_contoh, nama: str, jenis: str) -> int:
    """Sesi tugas yang ditautkan ke pertemuan 1 untuk anak itu oleh guru A. Belum dikerjakan, belum selesai."""
    id_awal = tugas_contoh["ord_" + nama] if jenis == "privat" else tugas_contoh["kid_a"]
    pertemuan = {"pertemuan_ref": aturan.kunci_pertemuan(id_awal, 1), "mulai": MULAI,
                 "pertemuan_ke": 1, "tenggat": "2026-12-01T08:00:00"}
    return gtb.buat_untuk_pertemuan(id_akun(AKUN_A), tugas_contoh[nama], _topik(), pertemuan, KINI_AWAL)


def _jumlah_soal(sesi_id: int) -> int:
    kon = sqlite3.connect(str(database.BAWAAN))
    try:
        return kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id=?", (sesi_id,)).fetchone()[0]
    finally:
        kon.close()


def _jawab(sesi_id: int):
    """Jawaban sintetis: soal genap (urut nomor) benar, ganjil salah. Mengembalikan (benar, total)."""
    with database.buka() as kon:  # koneksi aplikasi: trigger latihan memanggil fungsi SQL yang terdaftar di sini
        soal = [b[0] for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=? ORDER BY nomor", (sesi_id,))]
        benar = 0
        for indeks, ss_id in enumerate(soal):
            nilai = 1 if indeks % 2 == 0 else 0
            benar += nilai
            jawaban_id = kon.execute("INSERT INTO jawaban(sesi_soal_id, jawaban) VALUES(?, ?)", (ss_id, "1")).lastrowid
            kon.execute("INSERT INTO diagnosis(jawaban_id, benar) VALUES(?, ?)", (jawaban_id, nilai))
    return benar, len(soal)


def _halaman_periksa(server, sesi_id: int, akun=AKUN_A):
    return server.minta(f"{RUTE}/{sesi_id}", auth=akun)


def _token_halaman(server, sesi_id: int) -> str:
    kode, isi, _ = _halaman_periksa(server, sesi_id)
    assert kode == 200, kode
    return POLA_TOKEN.search(isi).group(1)


def _token_langsung(sesi_id: int, akun=AKUN_A) -> str:
    """Token sah dari modul token, untuk sesi yang halamannya tidak memuat form (belum selesai)."""
    principal = sessions.principal_basic(*akun)
    return form_token.buat_token(principal, None, domain=gpe.DOMAIN_TOKEN_PERIKSA, aksi=f"periksa:{sesi_id}")


def _isian(token: str, sesi_id: int, aksi: str, *, bahas=(1,), komentar=None) -> dict:
    """Isian seperti peramban: token, aksi, komentar untuk setiap soal, dan tanda bahas hanya untuk `bahas`."""
    data = {"token": token, "aksi": aksi}
    for nomor in range(1, _jumlah_soal(sesi_id) + 1):
        if nomor in bahas:
            data[f"bahas_{nomor}"] = "1"
        data[f"komentar_{nomor}"] = komentar if (komentar is not None and nomor == 1) else ""
    return data


def _kirim(server, sesi_id: int, data, akun=AKUN_A):
    return minta_mentah(server, f"{RUTE}/{sesi_id}", akun, data)


def _baris_tinjauan(berkas: Path) -> int:
    """Jumlah baris tinjauan; 0 bila berkas atau tabelnya belum ada (tabel dibuat saat tulis pertama)."""
    if not berkas.exists():
        return 0
    kon = sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='tinjauan_tugas'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM tinjauan_tugas").fetchone()[0] if ada else 0
    finally:
        kon.close()


def _badan(isi: str) -> str:
    """Isi `<main>` saja: CSS bersama Stitch memuat kata yang juga dilarang di badan (mis. diagnosis)."""
    return isi[isi.index("<main"):]


def _identik_tak_dikenal(server, jalur: str, akun=AKUN_A) -> bool:
    acuan = server.minta(TIDAK_ADA, auth=akun)
    kode, isi, _ = server.minta(jalur, auth=akun)
    return (kode, isi) == (acuan[0], acuan[1])


# --- gerbang dan kepemilikan -------------------------------------------------------------------

def test_gerbang_mati_daftar_dan_detail_404_identik(server, periksa, monkeypatch):
    monkeypatch.setattr(gta, "GURU_TUGAS_AKTIF", False)

    assert _identik_tak_dikenal(server, RUTE)
    assert _identik_tak_dikenal(server, f"{RUTE}/{periksa['sesi']}")


def test_gerbang_mati_post_404_identik_tanpa_efek_samping(server, periksa, db_catatan_periksa, monkeypatch):
    monkeypatch.setattr(gta, "GURU_TUGAS_AKTIF", False)
    sesi = periksa["sesi"]
    acuan = server.minta(TIDAK_ADA, auth=AKUN_A)

    kode, isi, _ = _kirim(server, sesi, _isian(_token_langsung(sesi), sesi, "selesai", komentar=KOMENTAR))

    assert (kode, isi) == (acuan[0], acuan[1])
    assert _baris_tinjauan(db_catatan_periksa) == 0


def test_guru_lain_404_identik_dan_tanpa_efek_samping(server, periksa, db_catatan_periksa):
    sesi = periksa["sesi"]
    acuan = server.minta(TIDAK_ADA, auth=AKUN_B)

    kode, isi, _ = server.minta(f"{RUTE}/{sesi}", auth=AKUN_B)
    assert (kode, isi) == (acuan[0], acuan[1])

    kode, isi, _ = _kirim(server, sesi, _isian(_token_langsung(sesi, AKUN_B), sesi, "selesai", komentar=KOMENTAR),
                          akun=AKUN_B)
    assert (kode, isi) == (acuan[0], acuan[1])
    assert _baris_tinjauan(db_catatan_periksa) == 0


def test_id_cacat_atau_tak_ada_404_identik(server, periksa):
    for jalur in (f"{RUTE}/9999999", f"{RUTE}/abc", f"{RUTE}/0", f"{RUTE}/01"):
        assert _identik_tak_dikenal(server, jalur), jalur


def test_anak_tak_lagi_tertaut_404_identik(server, periksa, tugas):
    _lepas_penempatan(tugas["ord_beta"])

    assert _identik_tak_dikenal(server, f"{RUTE}/{periksa['sesi']}")


# --- daftar antrean ----------------------------------------------------------------------------

def test_daftar_memuat_tugas_selesai_dengan_nama_jenis_pertemuan_dan_skor(server, periksa):
    kode, isi, _ = server.minta(RUTE, auth=AKUN_A)

    assert kode == 200
    assert "Anak Sintetis Beta" in isi
    assert "Private" in isi
    assert "Tugas pertemuan 1" in isi
    assert f"{periksa['benar']} dari {periksa['total']}" in isi
    assert f'href="{RUTE}/{periksa["sesi"]}"' in isi
    assert POLA_ID_MENTAH.search(_badan(isi)) is None


def test_daftar_mengecualikan_tugas_yang_belum_selesai(server, periksa):
    sesi_belum = _tugas_pertemuan(periksa, "alfa", "kelompok")

    kode, isi, _ = server.minta(RUTE, auth=AKUN_A)

    assert kode == 200
    assert f'href="{RUTE}/{sesi_belum}"' not in isi
    assert "Mini Class" not in isi


def test_daftar_menampilkan_mini_class_bila_sudah_selesai(server, periksa):
    sesi_mini = _tugas_pertemuan(periksa, "alfa", "kelompok")
    _jawab(sesi_mini)
    _tandai_selesai(sesi_mini)

    kode, isi, _ = server.minta(RUTE, auth=AKUN_A)

    assert "Mini Class" in isi
    assert f'href="{RUTE}/{sesi_mini}"' in isi


# --- detail: benar/salah tanpa kunci -------------------------------------------------------------

def test_detail_menampilkan_nomor_dan_benar_salah_tanpa_kunci(server, periksa):
    kode, isi, _ = _halaman_periksa(server, periksa["sesi"])

    assert kode == 200
    assert "Soal 1" in isi and "Benar" in isi and "Salah" in isi
    assert "Anak belum melampirkan coretan atau foto" in isi
    assert POLA_ID_MENTAH.search(_badan(isi)) is None


def test_detail_v2_kunci_sisi_guru_tanpa_bocor_ke_sisi_anak(server, periksa, monkeypatch):
    """K2/K3: kunci boleh tampil di halaman guru v2; palang murid tetap membuangnya."""
    import guru_panel_http
    import guru_periksa_baca
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: True)
    kode, isi, _ = _halaman_periksa(server, periksa["sesi"])
    assert kode == 200
    assert "Jawaban Anak Sintetis Beta" in isi and "Kunci " in isi
    assert "Bahas di kelas" in isi and "Selesai diperiksa" in isi
    assert "benar, tanpa coretan" in isi
    # Sisi anak: hanya nomor dan komentar soal yang dibahas, tanpa kunci/benar/salah.
    for butir in guru_periksa_baca.tinjauan_untuk_anak(periksa["beta"], periksa["sesi"]):
        assert set(butir) == {"nomor", "komentar"}


def test_detail_sesi_belum_selesai_tanpa_formulir(server, periksa):
    sesi_belum = _tugas_pertemuan(periksa, "alfa", "kelompok")

    kode, isi, _ = _halaman_periksa(server, sesi_belum)

    assert kode == 200
    assert 'name="token"' not in isi
    assert "belum selesai" in isi.lower()


# --- tulis: simpan dan selesai ----------------------------------------------------------------

def test_simpan_menulis_tanda_tanpa_membuka_ke_anak(server, periksa, db_catatan_periksa):
    sesi = periksa["sesi"]
    token = _token_halaman(server, sesi)

    kode, _isi, tajuk = _kirim(server, sesi, _isian(token, sesi, "simpan", komentar=KOMENTAR))

    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{sesi}{PESAN_TERSIMPAN}"
    assert _baris_tinjauan(db_catatan_periksa) > 0
    assert baca.tinjauan_untuk_anak(periksa["beta"], sesi) == []


def test_selesai_membuka_komentar_hanya_untuk_soal_dibahas(server, periksa):
    sesi = periksa["sesi"]
    token = _token_halaman(server, sesi)

    kode, _isi, _tajuk = _kirim(server, sesi, _isian(token, sesi, "selesai", bahas=(1,), komentar=KOMENTAR))

    assert kode == 303
    assert baca.tinjauan_untuk_anak(periksa["beta"], sesi) == [{"nomor": 1, "komentar": KOMENTAR}]


def test_komentar_di_halaman_di_escape(server, periksa):
    sesi = periksa["sesi"]
    token = _token_halaman(server, sesi)
    _kirim(server, sesi, _isian(token, sesi, "simpan", komentar=KOMENTAR_BERBAHAYA))

    kode, isi, _ = _halaman_periksa(server, sesi)

    assert kode == 200
    assert "&lt;b&gt;tebal&lt;/b&gt;" in isi
    assert "<script>x</script>" not in isi


def test_selesai_saat_latihan_belum_selesai_409_tanpa_tulis(server, periksa, db_catatan_periksa):
    sesi_belum = _tugas_pertemuan(periksa, "alfa", "kelompok")

    kode, _isi, _ = _kirim(server, sesi_belum, _isian("tidak-dipakai", sesi_belum, "selesai"))

    assert kode == 409
    assert _baris_tinjauan(db_catatan_periksa) == 0


def test_token_tak_sah_403_tanpa_tulis(server, periksa, db_catatan_periksa):
    sesi = periksa["sesi"]

    kode, _isi, _ = _kirim(server, sesi, _isian("tidak-sah", sesi, "simpan", komentar=KOMENTAR))

    assert kode == 403
    assert _baris_tinjauan(db_catatan_periksa) == 0


@pytest.mark.parametrize("ekstra", [{"tugas_lain": "1"}, {"aksi": "entah"}])
def test_isian_asing_atau_aksi_tak_dikenal_400_tanpa_tulis(server, periksa, db_catatan_periksa, ekstra):
    sesi = periksa["sesi"]
    data = {**_isian(_token_halaman(server, sesi), sesi, "simpan", komentar=KOMENTAR), **ekstra}

    kode, _isi, _ = _kirim(server, sesi, data)

    assert kode == 400
    assert _baris_tinjauan(db_catatan_periksa) == 0


def test_komentar_melebihi_batas_400_tanpa_tulis(server, periksa, db_catatan_periksa):
    sesi = periksa["sesi"]

    kode, _isi, _ = _kirim(server, sesi, _isian(_token_halaman(server, sesi), sesi, "simpan", komentar="a" * 501))

    assert kode == 400
    assert _baris_tinjauan(db_catatan_periksa) == 0


def test_sesi_yatim_setelah_tautan_gagal_404_identik(server, periksa, db_catatan_periksa, monkeypatch):
    """Tautan pertemuan 2 gagal: sesinya dibatalkan, baris tugas tertinggal. Halaman periksa tak menampilkannya."""
    def _gagal(*_args, **_kwargs):
        raise catatan_dasar.GalatCatatanSesi("Catatan sesi guru tidak bisa ditulis.")
    monkeypatch.setattr(gtp, "tautkan", _gagal)
    pertemuan_dua = {"pertemuan_ref": aturan.kunci_pertemuan(periksa["ord_beta"], 2),
                     "mulai": "2026-12-02T09:30:00", "pertemuan_ke": 2, "tenggat": "2026-12-08T08:00:00"}
    with pytest.raises(gtb.GalatBuat):
        gtb.buat_untuk_pertemuan(id_akun(AKUN_A), periksa["beta"], _topik(), pertemuan_dua, KINI_AWAL)
    yatim = [t["sesi_id"] for t in gtd.daftar_siswa(periksa["beta"]) if t["sesi_id"] != periksa["sesi"]]
    assert len(yatim) == 1

    assert _identik_tak_dikenal(server, f"{RUTE}/{yatim[0]}")
    kode, isi, _ = server.minta(RUTE, auth=AKUN_A)
    assert f'href="{RUTE}/{yatim[0]}"' not in isi



# --- lampiran tugas (Ruang Anak les 1c): coretan + foto tanpa AI, lewat rute periksa berkunci -------------

@pytest.fixture()
def lampiran_periksa(periksa, tmp_path, monkeypatch):
    import base64
    import tugas_lampiran as tl
    from test_tugas_lampiran import jpeg_sintetis, png_sintetis
    monkeypatch.setenv("OSN_DIREKTORI_LAMPIRAN", str(tmp_path / "lampiran-periksa"))
    with database.buka() as kon:
        coretan = tl.simpan_coretan(kon, periksa["sesi"], 1,
                                    tl.AWALAN_DATA_URL + base64.b64encode(png_sintetis()).decode())
        foto = tl.simpan_foto(kon, periksa["sesi"], jpeg_sintetis())
        tl._tulis(periksa["sesi"], "lembar-1-2-3.jpg", jpeg_sintetis(exif=False))
        lama = database.simpan_lampiran(kon, periksa["sesi"], "lembar-1-2-3.jpg", mime="image/jpeg")
    return {**periksa, "coretan": coretan, "foto": foto, "lama": lama}


def test_detail_menampilkan_coretan_dan_foto_lewat_rute_periksa(server, lampiran_periksa):
    sesi = lampiran_periksa["sesi"]
    kode, isi, _ = _halaman_periksa(server, sesi)
    assert kode == 200
    assert f'src="{RUTE}/{sesi}/lampiran/{lampiran_periksa["coretan"]}"' in isi and "Coretan soal 1" in isi
    assert f'src="{RUTE}/{sesi}/lampiran/{lampiran_periksa["foto"]}"' in isi and "Foto kertas 1" in isi
    assert f'/lampiran/{lampiran_periksa["lama"]}"' not in isi


def test_berkas_lampiran_untuk_guru_tertaut_dengan_tipe_tetap(server, lampiran_periksa):
    sesi = lampiran_periksa["sesi"]
    kode, _isi, tajuk = server.minta(f"{RUTE}/{sesi}/lampiran/{lampiran_periksa['foto']}", auth=AKUN_A, biner=True)
    assert kode == 200 and tajuk["Content-Type"] == "image/jpeg" and tajuk["X-Content-Type-Options"] == "nosniff"
    assert "no-store" in tajuk["Cache-Control"]


def test_berkas_lampiran_guru_lain_sesi_lain_atau_bukan_tugas_404_identik(server, lampiran_periksa):
    sesi = lampiran_periksa["sesi"]
    acuan = server.minta(TIDAK_ADA, auth=AKUN_A)
    hasil = [
        server.minta(f"{RUTE}/{sesi}/lampiran/{lampiran_periksa['foto']}", auth=AKUN_B),
        server.minta(f"{RUTE}/{sesi}/lampiran/{lampiran_periksa['lama']}", auth=AKUN_A),
        server.minta(f"{RUTE}/{sesi + 1}/lampiran/{lampiran_periksa['foto']}", auth=AKUN_A),
        server.minta(f"{RUTE}/{sesi}/lampiran/0", auth=AKUN_A),
    ]
    for kode, isi, _ in hasil:
        assert (kode, isi) == (acuan[0], acuan[1])
