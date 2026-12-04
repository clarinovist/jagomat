"""Panel Guru v2 Lomba (7d): menu "Lomba", GET `/guru/lomba`, POST `/guru/lomba/tugaskan`, dan target harian 0-5.

Data sepenuhnya sintetis di `ServerUji` (tmp_path). Dua guru, masing-masing punya anak sendiri; anak guru lain
(`guru-lain`) dipakai untuk membuktikan 404 identik tanpa efek samping. Waktu dipalsukan lewat
`guru_lomba_http._sekarang`. Event bawaan = seed Corexis (kelas 1-2, target 2, tanggal 12 Des 2026).
"""
from __future__ import annotations

import base64
import datetime
import http.client
import json
import re
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import contest_assignment_store as AS  # noqa: E402
import contest_core as C  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_results as R  # noqa: E402
import contest_store as K  # noqa: E402
import database  # noqa: E402
import guru_lomba_baca as baca  # noqa: E402
import guru_lomba_http as lomba_http  # noqa: E402
import guru_panel_http  # noqa: E402
from http_test_kit import ServerUji, isi_token_pengaturan  # noqa: E402

SANDI_LAIN = "sandi-guru-lain-lomba-123"
SANDI_ADMIN = "sandi-admin-lomba-123"
GURU = ("guru", "sandi-guru-panjang-123")
GURU_LAIN = ("guru-lain", SANDI_LAIN)
ADMIN = ("admin-uji", SANDI_ADMIN)
EVENT_ID = "corexis_l1_matematika"
# Rabu 2 Des 2026 10.00 WIB: minggu Senin-Minggu dimulai Senin 30 Nov 2026 00.00 WIB.
EPOCH_UJI = int(datetime.datetime(2026, 12, 2, 3, 0, tzinfo=datetime.timezone.utc).timestamp())
# Senin 01.00 WIB minggu ini: sesi sah yang dihitung ringkasan minggu ini.
SENIN_UJI = PK.awal_hari_wib(EPOCH_UJI) - 2 * PK.DETIK_PER_HARI + 3600
TANGGAL_BULAN = "12 Des"


def raw(s, jalur, data=None, auth=GURU, headers=None):
    """Satu permintaan tanpa mengikuti redirect: (status, header huruf kecil, isi). `data` boleh berisi kunci berulang."""
    kepala = {}
    if auth:
        kepala["Authorization"] = "Basic " + base64.b64encode(":".join(auth).encode()).decode()
    tubuh = None
    if data is not None:
        tubuh = urllib.parse.urlencode(isi_token_pengaturan(jalur, data, auth))
        kepala["Content-Type"] = "application/x-www-form-urlencoded"
    kepala.update(headers or {})
    k = http.client.HTTPConnection(s.alamat.split("//")[1], timeout=10)
    k.request("POST" if data is not None else "GET", jalur, body=tubuh, headers=kepala)
    r = k.getresponse()
    isi = r.read()
    header = {nama.lower(): nilai for nama, nilai in r.getheaders()}
    k.close()
    return r.status, header, isi


def _token(isi: bytes) -> str:
    cocok = re.search(rb'name="token" value="([^"]+)"', isi)
    assert cocok is not None, "token form Lomba tidak ditemukan"
    return cocok.group(1).decode()


def _tidak_ada(s, auth=GURU):
    """Jawaban 404 identik rute tak dikenal: acuan untuk semua penolakan gerbang."""
    kode, header, isi = raw(s, "/guru/tidak-ada", auth=auth)
    return kode, isi


def _aktifkan(s, siswa_id: int, paket_id: str = EVENT_ID) -> None:
    with s.buka() as kon:
        AS.atur(kon, siswa_id, aktif=True, target_harian=None, tampil_hitung_mundur=None,
                durasi_latihan_detik=None, durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None,
                sekarang=EPOCH_UJI, oleh="guru", paket_id=paket_id)


def _penugasan(s) -> list:
    with s.buka() as kon:
        return [tuple(b) for b in kon.execute("SELECT * FROM lomba_penugasan ORDER BY siswa_id").fetchall()]


def _ambil(s, siswa_id: int):
    with s.buka() as kon:
        return AS.ambil(kon, siswa_id)


def _set_event_status(s, status: str) -> None:
    with s.buka() as kon:
        kon.execute("UPDATE lomba_event SET status = ? WHERE id = ?", (status, EVENT_ID))


def _token_halaman(s) -> str:
    kode, _, isi = raw(s, "/guru/lomba")
    assert kode == 200
    return _token(isi)


@pytest.fixture()
def s(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(lomba_http, "_sekarang", lambda: EPOCH_UJI)
    server = ServerUji(tmp_path, monkeypatch)
    auth.tambah_akun("guru-lain", SANDI_LAIN, "guru", path=auth.BERKAS_SANDI)
    auth.tambah_akun("admin-uji", SANDI_ADMIN, "admin", path=auth.BERKAS_SANDI)
    with server.buka() as kon:
        server.a1 = database.tambah_siswa(kon, "Anak Sintetis A1", pemilik="guru")
        server.a2 = database.tambah_siswa(kon, "Anak Sintetis A2", pemilik="guru")
        server.a3 = database.tambah_siswa(kon, "Anak Sintetis A3", pemilik="guru")
        server.a4 = database.tambah_siswa(kon, "Anak Sintetis A4", pemilik="guru")
        server.lain = database.tambah_siswa(kon, "Anak Guru Lain", pemilik="guru-lain")
        # Kelas sekolah: A1 dan A2 di kelas 1-2 (peserta); A3 kelas 4 (di luar rentang); A4 belum diisi.
        kon.execute("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, 1, 1)", (server.a1,))
        kon.execute("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, 2, 1)", (server.a2,))
        kon.execute("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, 4, 1)", (server.a3,))
        kon.execute("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, 1, 1)", (server.lain,))
    yield server
    server.berhenti()


# --- menu dan gerbang GET --------------------------------------------------------------------------

def test_menu_lomba_tampil_hanya_bila_ada_anak_ditugaskan_ke_event_aktif(s):
    _, _, sebelum = raw(s, "/guru/jadwal-mengajar")
    assert b'href="/guru/lomba"' not in sebelum

    _aktifkan(s, s.a1)
    _, _, sesudah = raw(s, "/guru/jadwal-mengajar")
    assert b'href="/guru/lomba"' in sesudah


def test_menu_lomba_hilang_saat_sakelar_lomba_mati(s, monkeypatch):
    _aktifkan(s, s.a1)
    monkeypatch.setenv("OSN_LOMBA", "0")
    _, _, mati = raw(s, "/guru/jadwal-mengajar")
    assert b'href="/guru/lomba"' not in mati


def test_get_lomba_404_identik_tanpa_anak_ditugaskan(s):
    acuan = _tidak_ada(s)
    kode, _, isi = raw(s, "/guru/lomba")
    assert (kode, isi) == acuan


def test_get_lomba_404_identik_saat_sakelar_v2_mati(s, monkeypatch):
    _aktifkan(s, s.a1)
    acuan = _tidak_ada(s)
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)

    kode, _, isi = raw(s, "/guru/lomba")

    assert (kode, isi) == acuan


def test_get_lomba_404_identik_untuk_admin(s):
    _aktifkan(s, s.a1)

    kode, _, isi = raw(s, "/guru/lomba", auth=ADMIN)

    assert (kode, isi) == _tidak_ada(s, auth=ADMIN)


def test_get_lomba_menampilkan_ringkasan_daftar_dan_kandidat_sesuai_kelas(s):
    _aktifkan(s, s.a1)
    _aktifkan(s, s.a2)
    kode, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert kode == 200
    assert "Grand Final Corexis 2026" in teks and TANGGAL_BULAN in teks and "10 hari lagi" in teks
    assert "0/12" in teks and "latihan minggu ini dari target" in teks            # dua anak x target 2 x Rabu (hari ke-3)
    assert "anak belum latihan 3 hari" in teks
    assert f'href="/guru/lomba?event={EVENT_ID}&amp;anak={s.a1}"' in teks and f'href="/guru/lomba?event={EVENT_ID}&amp;anak={s.a2}"' in teks
    assert f'name="siswa" value="{s.a4}"' in teks         # kelas belum diisi tetap ditawarkan
    assert f'name="siswa" value="{s.a3}"' not in teks     # kelas 4 di luar rentang 1-2
    assert "Anak Guru Lain" not in teks                   # anak guru lain tidak pernah tampil
    assert "Peserta kelas 1 sampai 2." in teks


def test_ringkasan_hitung_latihan_sah_minggu_ini_dan_mengurangi_yang_belum_latihan(s):
    _aktifkan(s, s.a1)
    _aktifkan(s, s.a2)
    with s.buka() as kon:
        sesi = K.mulai_atau_lanjut(kon, s.a1, SENIN_UJI, seed=SENIN_UJI % 10_007, mode=PK.MODE_LATIHAN)
        soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                           (sesi.id,)).fetchall()
        for baris in soal:
            K.simpan_jawaban(kon, s.a1, sesi.id, baris["nomor"], _jawaban_benar(baris), SENIN_UJI + 1)
        K.kumpulkan(kon, s.a1, sesi.id, SENIN_UJI + 400)
    kode, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert kode == 200
    assert "1/12" in teks and "latihan minggu ini dari target" in teks              # satu sesi sah Senin, target 6 + 6
    assert "anak belum latihan 3 hari" in teks          # A2 belum latihan; A1 sudah dalam 3 hari terakhir


def _jawaban_benar(baris) -> str:
    if baris["jenis"] == "isian":
        return baris["kunci"]
    return C.HURUF[json.loads(baris["pilihan_json"]).index(baris["kunci"])]


def test_batas_belum_latihan_tiga_hari_wib_termasuk_hari_ini():
    batas = PK.awal_hari_wib(EPOCH_UJI) - 2 * PK.DETIK_PER_HARI
    sesi_di_batas = R.RingkasSesi(sesi_id=1, mulai_epoch=batas, selesai_epoch=batas + 300, status="selesai", nilai=5,
                                  jumlah_soal=10, waktu_terpakai_detik=300, per_topik=())
    sesi_sebelum_batas = R.RingkasSesi(sesi_id=2, mulai_epoch=batas - 1, selesai_epoch=batas + 299, status="selesai",
                                       nilai=5, jumlah_soal=10, waktu_terpakai_detik=300, per_topik=())

    assert baca.belum_latihan([], EPOCH_UJI) is True
    assert baca.belum_latihan([sesi_di_batas], EPOCH_UJI) is False
    assert baca.belum_latihan([sesi_sebelum_batas], EPOCH_UJI) is True


# --- POST Tugaskan --------------------------------------------------------------------------------

def test_tugaskan_dua_anak_sendiri_menjadi_penugasan_aktif_ke_event(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)

    kode, header, _ = raw(s, "/guru/lomba/tugaskan",
                          data=[("token", token), ("siswa", str(s.a2)), ("siswa", str(s.a4))])

    assert kode == 303 and header["location"] == f"/guru/lomba?hasil=ditugaskan&event={EVENT_ID}"
    for sid in (s.a2, s.a4):
        penugasan = _ambil(s, sid)
        assert penugasan.aktif is True and penugasan.paket_id == EVENT_ID and penugasan.diubah_oleh == "guru"


def test_tugaskan_mempertahankan_override_target_dan_durasi_anak(s):
    _aktifkan(s, s.a1)
    with s.buka() as kon:
        AS.atur(kon, s.a2, aktif=False, target_harian=5, tampil_hitung_mundur=None, durasi_latihan_detik=1200,
                durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=EPOCH_UJI, oleh="guru",
                paket_id=EVENT_ID)
    token = _token_halaman(s)

    raw(s, "/guru/lomba/tugaskan", data=[("token", token), ("siswa", str(s.a2))])

    penugasan = _ambil(s, s.a2)
    assert penugasan.aktif is True and penugasan.target_harian == 5 and penugasan.durasi_latihan_detik == 1200


@pytest.mark.parametrize("nama_anak", [("lain",), ("a2", "lain")])
def test_tugaskan_anak_guru_lain_404_identik_dan_nol_baris_berubah(s, nama_anak):
    """Satu anak guru lain (sendiri atau dicampur anak sendiri) = 404 identik; anak sendiri pun tidak ditulis."""
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    acuan = _tidak_ada(s)
    sebelum = _penugasan(s)
    data = [("token", token)] + [("siswa", str(getattr(s, nama))) for nama in nama_anak]

    kode, _, isi = raw(s, "/guru/lomba/tugaskan", data=data)

    assert (kode, isi) == acuan
    assert _penugasan(s) == sebelum


def test_tugaskan_token_salah_403_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    _token_halaman(s)
    sebelum = _penugasan(s)

    kode, _, _ = raw(s, "/guru/lomba/tugaskan", data=[("token", "tidak-sah"), ("siswa", str(s.a2))])

    assert kode == 403
    assert _penugasan(s) == sebelum


def test_tugaskan_anak_di_luar_kelas_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    sebelum = _penugasan(s)

    kode, _, _ = raw(s, "/guru/lomba/tugaskan",
                     data=[("token", token), ("siswa", str(s.a2)), ("siswa", str(s.a3))])

    assert kode == 400
    assert _penugasan(s) == sebelum


def test_tugaskan_non_guru_404_identik(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    acuan = _tidak_ada(s, auth=ADMIN)
    sebelum = _penugasan(s)

    kode, _, isi = raw(s, "/guru/lomba/tugaskan", auth=ADMIN, data=[("token", token), ("siswa", str(s.a2))])

    assert (kode, isi) == acuan
    assert _penugasan(s) == sebelum


def test_tugaskan_tanpa_pilihan_kembali_dengan_galat_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    sebelum = _penugasan(s)

    kode, header, _ = raw(s, "/guru/lomba/tugaskan", data=[("token", token)])

    assert kode == 303 and header["location"] == f"/guru/lomba?galat=pilih&event={EVENT_ID}"
    assert _penugasan(s) == sebelum


def test_tugaskan_lebih_dari_batas_id_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    sebelum = _penugasan(s)
    siswa = [("siswa", str(n)) for n in range(1, lomba_http.tugas.MAKS_ANAK_PER_TUGAS + 2)]

    kode, _, _ = raw(s, "/guru/lomba/tugaskan", data=[("token", token)] + siswa)

    assert kode == 400
    assert _penugasan(s) == sebelum


def test_tugaskan_event_arsip_404_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    _set_event_status(s, "arsip")
    acuan = _tidak_ada(s)
    sebelum = _penugasan(s)

    kode, _, isi = raw(s, "/guru/lomba/tugaskan", data=[("token", token), ("siswa", str(s.a2))])

    assert (kode, isi) == acuan
    assert _penugasan(s) == sebelum


def test_mutasi_tanpa_guard_akan_menulis_anak_guru_lain(s, monkeypatch):
    """Mutation: guard `_periksa_akses` dilumpuhkan -> anak guru lain tertulis. Membuktikan guard adalah satu-satunya palang."""
    _aktifkan(s, s.a1)
    token = _token_halaman(s)
    monkeypatch.setattr(lomba_http, "_periksa_akses", lambda *_args, **_kw: None)

    kode, _, _ = raw(s, "/guru/lomba/tugaskan", data=[("token", token), ("siswa", str(s.lain))])

    assert kode == 303
    assert _ambil(s, s.lain).paket_id == EVENT_ID


# --- target harian 0-5 (KP-21) -----------------------------------------------------------------------

def test_target_5_tersimpan_lewat_pengaturan_anak(s):
    _aktifkan(s, s.a1)

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan",
                          data=[("aktif", "1"), ("target", "5")])

    assert kode == 303 and "tersimpan=1" in header["location"]
    assert _ambil(s, s.a1).target_harian == 5
    _, _, isi = raw(s, f"/guru/lomba?event={EVENT_ID}&anak={s.a1}")
    assert b'value="5" selected' in isi
