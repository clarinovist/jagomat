"""Kartu "Persiapan lomba" di halaman orang tua: gerbang, tirai PIN, isi baca-saja, dan galat yang tidak menjatuhkan halaman.

Tiga lapis: fungsi murni (minggu WIB, topik terlemah, render), gerbang dan isi lewat DB sintetis, dan HTTP nyata lewat
fixture `dunia` dari test_orang_tua_http (sakelar `OSN_LOMBA` lewat env, penugasan lewat `contest_assignment_store`).
Data sepenuhnya sintetis di tmp_path; waktu dipalsukan lewat `orang_tua_kartu_lomba.waktu_kini`.
"""
import dataclasses
import html
import re
import datetime
import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_anak  # noqa: E402
import contest_assignment_store as AS  # noqa: E402
import contest_core as C  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_results as R  # noqa: E402
import contest_contoh as CC  # noqa: E402
import contest_store as K  # noqa: E402
import contest_templates  # noqa: E402
import database  # noqa: E402
import orang_tua_http  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
import pin_orang_tua_store as pin_store  # noqa: E402
from test_orang_tua_http import (  # noqa: E402
    NAMA_A, PIN_A, RUTE, SANDI_A, _buka_tirai, _login, _pasang_pin, _req, dunia,
)

SEKARANG = 1_795_000_000                                   # Rabu 18 Nov 2026, 18.06 WIB
SENIN = PK.awal_hari_wib(SEKARANG) - 2 * PK.DETIK_PER_HARI  # Senin 16 Nov 2026, 00.00 WIB
TANGGAL_LOMBA = datetime.date(2026, 12, 12)
KATA_TERLARANG = ("kunci", "malrule", "diagnos", "pembahasan", "jawaban benar", "wa.me", "tel:")
ID_KARTU = f'id="{kartu_lomba.ID_KARTU}"'


@pytest.fixture
def kon(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    jalur = tmp_path / "anak.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


def _jawaban(baris, benar):
    if baris["jenis"] == "isian":
        return baris["kunci"] if benar else str(int(baris["kunci"]) + 1)
    huruf = C.HURUF[json.loads(baris["pilihan_json"]).index(baris["kunci"])]
    return huruf if benar else next(h for h in C.HURUF if h != huruf)


def _kerjakan(kon, siswa, mulai, *, benar, terisi, lama, mode=PK.MODE_LATIHAN):
    """Satu sesi selesai: `terisi` soal dijawab, `benar` pertama benar, sisanya salah; dikumpulkan `lama` detik kemudian."""
    sesi = K.mulai_atau_lanjut(kon, siswa, mulai, seed=mulai % 10_007, mode=mode)
    soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                       (sesi.id,)).fetchall()
    for baris in soal[:terisi]:
        K.simpan_jawaban(kon, siswa, sesi.id, baris["nomor"], _jawaban(baris, baris["nomor"] <= benar), mulai + 1)
    K.kumpulkan(kon, siswa, sesi.id, mulai + lama)
    return sesi.id


def _tugaskan(kon, siswa):
    AS.atur(kon, siswa, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=TANGGAL_LOMBA, nama_lomba=None, sekarang=SEKARANG, oleh="guru-uji")


def _skenario(kon, siswa):
    """Minggu lalu sah (9), minggu ini Latihan sah (8, 6), Latihan asal kumpul (tak dihitung), Simulasi sah (12/35)."""
    _kerjakan(kon, siswa, SENIN - 3600, benar=9, terisi=10, lama=400)
    _kerjakan(kon, siswa, SENIN + 3600, benar=8, terisi=10, lama=400)
    _kerjakan(kon, siswa, SENIN + 7200, benar=6, terisi=10, lama=400)
    _kerjakan(kon, siswa, SENIN + 10800, benar=10, terisi=10, lama=60)
    _kerjakan(kon, siswa, SEKARANG - 7200, benar=12, terisi=15, lama=1200, mode=PK.MODE_SIMULASI)


def _sesi(mulai, *, asal=False, mode=PK.MODE_LATIHAN):
    return R.RingkasSesi(sesi_id=mulai, mulai_epoch=mulai, selesai_epoch=mulai + 300, status="selesai", nilai=5,
                         jumlah_soal=10, waktu_terpakai_detik=300, per_topik=(), terisi=10, asal_kumpul=asal, mode=mode)


CONTOH = kartu_lomba.RingkasLomba(
    nama_lomba="Grand Final Corexis 2026 · Matematika Level 1", tanggal="Sabtu, 12 Des", hitung_mundur="24 hari lagi",
    ditugaskan_oleh="Kak bu-ani", sesi_minggu_ini=3, target_minggu_ini=6, nilai_terbaik_latihan=9, jumlah_latihan=10,
    simulasi_terakhir=12, jumlah_simulasi=35, topik_perlu_dilatih="Pengukuran")


# --- fungsi murni -----------------------------------------------------------------------------------

def test_awal_minggu_wib_adalah_senin_00_wib_dan_minggu_sebelumnya_berbeda():
    assert datetime.datetime.fromtimestamp(SENIN, tz=kartu_lomba.WIB).weekday() == 0
    assert kartu_lomba.awal_minggu_wib(SENIN) == SENIN
    assert kartu_lomba.awal_minggu_wib(SENIN + 6 * PK.DETIK_PER_HARI + 86_399) == SENIN
    assert kartu_lomba.awal_minggu_wib(SENIN - 1) == SENIN - 7 * PK.DETIK_PER_HARI


def test_sesi_minggu_ini_hanya_menghitung_sesi_sah_sejak_senin_wib():
    sesi = (_sesi(SENIN - 3600), _sesi(SENIN), _sesi(SENIN + 100), _sesi(SENIN + 200, asal=True),
            _sesi(SENIN + 300, mode=PK.MODE_SIMULASI))

    assert kartu_lomba.sesi_sah_minggu_ini(sesi, SEKARANG) == 3


def test_simulasi_terakhir_mengambil_simulasi_sah_terakhir_saja():
    sesi = (_sesi(SENIN, mode=PK.MODE_SIMULASI), _sesi(SENIN + 100), _sesi(SENIN + 200, mode=PK.MODE_SIMULASI, asal=True))

    assert kartu_lomba.nilai_simulasi_terakhir(sesi) == 5
    assert kartu_lomba.nilai_simulasi_terakhir((_sesi(SENIN),)) is None


def test_topik_perlu_dilatih_memilih_persen_benar_terendah_dan_melewati_topik_tanpa_salah():
    topik_a, topik_b, topik_c = C.TOPIK[:3]
    per_topik = (R.NilaiTopik(topik_a, 4, 4), R.NilaiTopik(topik_b, 3, 4), R.NilaiTopik(topik_c, 2, 3))

    assert kartu_lomba.topik_perlu_dilatih(per_topik) == C.LABEL_TOPIK[topik_c]


def test_topik_perlu_dilatih_kosong_bila_semua_soal_benar():
    assert kartu_lomba.topik_perlu_dilatih((R.NilaiTopik(C.TOPIK[0], 2, 2),)) is None


def test_blok_memuat_ringkasan_lomba_tanpa_soal_kunci_atau_pembahasan():
    isi = kartu_lomba.blok(CONTOH).lower()

    for teks in ("3/6 latihan minggu ini", "nilai terbaik latihan: 9/10", "simulasi terakhir: 12/35",
                 "paling perlu dilatih: pengukuran", "24 hari lagi", "sabtu, 12 des", "target diatur oleh kak bu-ani",
                 "grand final corexis 2026"):
        assert teks in isi
    assert not [kata for kata in KATA_TERLARANG if kata in isi]


def test_blok_tidak_memuat_nilai_terbaik_simulasi():
    assert "nilai terbaik simulasi" not in kartu_lomba.blok(CONTOH).lower()


def test_blok_tanpa_target_menulis_jumlah_tanpa_penyebut():
    isi = kartu_lomba.blok(dataclasses.replace(CONTOH, target_minggu_ini=None)).lower()

    assert "3 latihan minggu ini" in isi and "3/" not in isi


def test_blok_tanpa_sesi_menyebut_nol_latihan_dan_tanpa_baris_nilai():
    kosong = kartu_lomba.RingkasLomba(
        nama_lomba="Lomba", tanggal="", hitung_mundur="", ditugaskan_oleh="", sesi_minggu_ini=0, target_minggu_ini=2,
        nilai_terbaik_latihan=None, jumlah_latihan=10, simulasi_terakhir=None, jumlah_simulasi=35,
        topik_perlu_dilatih=None)

    isi = kartu_lomba.blok(kosong)

    assert "0/2 latihan minggu ini" in isi
    assert "Nilai terbaik" not in isi and "Paling perlu" not in isi and "ditugaskan" not in isi
    assert 'class="ortu-kecil-st"' in isi


def test_chip_dan_penyebut_mengikuti_hari_dan_target():
    senin = kartu_lomba.target_minggu_ini(2, SENIN)
    minggu = kartu_lomba.target_minggu_ini(2, SENIN + 6 * PK.DETIK_PER_HARI)

    assert (senin, minggu, kartu_lomba.target_minggu_ini(0, SEKARANG)) == (2, 14, None)


def test_chip_hari_lagi_hari_h_dan_tanpa_tampil_saat_mati_atau_lewat():
    paket = PK.PAKET_AKTIF
    hari_h = PK.awal_hari_wib(datetime.datetime(2026, 12, 12, 12, tzinfo=kartu_lomba.WIB).timestamp())

    assert kartu_lomba.chip_hari_lagi(paket, hari_h) == "Hari ini"
    assert kartu_lomba.chip_hari_lagi(paket, SEKARANG) == "24 hari lagi"
    assert kartu_lomba.chip_hari_lagi(dataclasses.replace(paket, tampil_hitung_mundur=False), SEKARANG) == ""
    assert kartu_lomba.chip_hari_lagi(paket, hari_h + 2 * PK.DETIK_PER_HARI) == ""


def test_pengubah_hanya_dikenali_bila_guru_aktif(monkeypatch):
    akun = [
        {"pengguna": "bu-ani", "peran": "guru"},
        {"pengguna": "pak-budi", "peran": "guru", "dinonaktifkan": True},
        {"pengguna": "admin-uji", "peran": "admin"},
        "bukan-dict",
    ]
    monkeypatch.setattr(kartu_lomba.auth, "muat_akun", lambda: akun)

    assert kartu_lomba.nama_guru_pengubah("bu-ani") == "bu-ani"
    assert kartu_lomba.nama_guru_pengubah("pak-budi") == ""
    assert kartu_lomba.nama_guru_pengubah("admin-uji") == ""
    assert kartu_lomba.nama_guru_pengubah("tidak-ada") == ""
    assert kartu_lomba.nama_guru_pengubah(None) == ""


def test_auth_tak_terbaca_hanya_menghilangkan_frasa_ditugaskan(monkeypatch):
    def _rusak():
        raise OSError("uji")

    monkeypatch.setattr(kartu_lomba.auth, "muat_akun", _rusak)

    assert kartu_lomba.nama_guru_pengubah("bu-ani") == ""


def test_blok_meng_escape_nama_lomba():
    isi = kartu_lomba.blok(dataclasses.replace(CONTOH, nama_lomba="<b>x</b>"))

    assert "&lt;b&gt;x&lt;/b&gt;" in isi and "<b>x</b>" not in isi


# --- gerbang dan isi lewat DB ----------------------------------------------------------------------

def test_baca_tanpa_penugasan_tidak_membaca_data_lomba(kon, anak_sintetis, monkeypatch):
    _skenario(kon, anak_sintetis)
    monkeypatch.setattr(contest_anak, "muat_ringkas", _jangan_dipanggil)

    assert kartu_lomba.baca(kon, anak_sintetis, SEKARANG) is None


def test_baca_sakelar_mati_tidak_membaca_data_meski_ditugaskan(kon, anak_sintetis, monkeypatch):
    _tugaskan(kon, anak_sintetis)
    monkeypatch.setenv("OSN_LOMBA", "0")
    monkeypatch.setattr(contest_anak, "muat_ringkas", _jangan_dipanggil)

    assert kartu_lomba.baca(kon, anak_sintetis, SEKARANG) is None


def test_baca_dengan_penugasan_mengisi_ringkasan_dari_sesi_sah(kon, anak_sintetis):
    _tugaskan(kon, anak_sintetis)
    _skenario(kon, anak_sintetis)

    data = kartu_lomba.baca(kon, anak_sintetis, SEKARANG)

    assert data.nama_lomba == PK.PAKET_AKTIF.nama
    assert (data.tanggal, data.hitung_mundur) == ("Sabtu, 12 Des", "24 hari lagi")
    assert data.ditugaskan_oleh == ""                    # guru-uji tidak terdaftar sebagai akun guru
    assert data.sesi_minggu_ini == 3                      # minggu lalu, asal kumpul, dan sesi anak lain tidak ikut
    assert data.target_minggu_ini == 6                    # target 2 x Rabu (hari ke-3)
    assert data.nilai_terbaik_latihan == 9                 # nilai terbaik dari semua minggu, sesi sah saja
    assert data.simulasi_terakhir == 12
    assert (data.jumlah_latihan, data.jumlah_simulasi) == (10, 35)
    assert data.topik_perlu_dilatih in {C.LABEL_TOPIK[t] for t in C.TOPIK}


def test_baca_memakai_nama_event_dan_frasa_guru_pengubah(kon, anak_sintetis, monkeypatch):
    _tugaskan(kon, anak_sintetis)
    kon.execute("UPDATE lomba_event SET nama = 'Lomba Uji Lain' WHERE id = ?", (PK.PAKET_AKTIF.id,))
    kon.execute("UPDATE lomba_penugasan SET diubah_oleh = 'bu-ani' WHERE siswa_id = ?", (anak_sintetis,))
    monkeypatch.setattr(kartu_lomba.auth, "muat_akun", lambda: [{"pengguna": "bu-ani", "peran": "guru"}])

    data = kartu_lomba.baca(kon, anak_sintetis, SEKARANG)

    assert data.nama_lomba == "Lomba Uji Lain"
    assert data.ditugaskan_oleh == "Kak bu-ani"


def test_baca_anak_lain_tidak_ikut_ringkasan(kon, anak_sintetis):
    lain = database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")
    _tugaskan(kon, anak_sintetis)
    _tugaskan(kon, lain)
    _skenario(kon, lain)

    data = kartu_lomba.baca(kon, anak_sintetis, SEKARANG)

    assert data.sesi_minggu_ini == 0 and data.nilai_terbaik_latihan is None and data.simulasi_terakhir is None


def test_kartu_galat_baca_mengembalikan_kosong_dan_tidak_melempar(kon, anak_sintetis, monkeypatch):
    _tugaskan(kon, anak_sintetis)

    def _gagal(*_args, **_kw):
        raise sqlite3.OperationalError("uji")

    monkeypatch.setattr(contest_anak, "muat_ringkas", _gagal)

    assert kartu_lomba.kartu(kon, anak_sintetis, SEKARANG) == ""


def _jangan_dipanggil(*_args, **_kw):
    raise AssertionError("data Lomba tidak boleh dibaca saat gerbang tertutup")


@pytest.fixture
def anak_sintetis(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")


# --- HTTP: akun murid, tirai, dan jalur tautan -----------------------------------------------------

@pytest.fixture
def ortu(dunia, monkeypatch):
    """Sakelar Lomba hidup, jam dipalsukan ke SEKARANG; belum ada penugasan dan belum ada sesi."""
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setattr(kartu_lomba, "waktu_kini", lambda: SEKARANG)
    return dunia


def _tugaskan_dan_isi(dunia, *, sesi=True):
    with dunia.server.buka() as kon:
        _tugaskan(kon, dunia.a)
        if sesi:
            _skenario(kon, dunia.a)


def _halaman_raka(dunia, cookie=None):
    token = cookie or _login(dunia.server, "raka-m", SANDI_A)
    kode, isi, _ = _req(dunia.server, RUTE, cookie=token)
    assert kode == 200
    return isi


def _bagian_kartu(isi):
    awal = isi.index(ID_KARTU)
    return isi[awal:isi.index("</section>", awal)]


def test_kartu_tampil_dengan_penugasan_aktif_dan_sakelar_hidup(ortu):
    _tugaskan_dan_isi(ortu)

    isi = _halaman_raka(ortu)

    assert kartu_lomba.JUDUL in isi and ID_KARTU in isi
    assert "24 hari lagi" in isi and "3/6 latihan minggu ini" in isi


def test_kartu_tidak_tampil_tanpa_penugasan_walau_sakelar_hidup(ortu):
    with ortu.server.buka() as kon:
        _skenario(kon, ortu.a)

    isi = _halaman_raka(ortu)

    assert ID_KARTU not in isi and "Latihan minggu ini" not in isi


def test_kartu_tidak_tampil_saat_sakelar_lomba_mati(ortu):
    _tugaskan_dan_isi(ortu)
    ortu.monkeypatch.setenv("OSN_LOMBA", "0")

    assert ID_KARTU not in _halaman_raka(ortu)


def test_kartu_tidak_tampil_dan_tidak_dibaca_saat_tirai_tertutup(ortu, monkeypatch):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        pin_store.simpan(kon, ortu.a, PIN_A, 1_800_000_000)
    panggilan = []
    monkeypatch.setattr(kartu_lomba, "kartu", lambda *a, **kw: panggilan.append(a) or "")

    isi = _halaman_raka(ortu)

    assert "Masukkan PIN" in isi and ID_KARTU not in isi and panggilan == []


def test_kartu_tampil_setelah_tirai_dibuka_dengan_pin_benar(ortu):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        pin_store.simpan(kon, ortu.a, PIN_A, 1_800_000_000)
    token = _buka_tirai(ortu)

    assert ID_KARTU in _halaman_raka(ortu, cookie=token)


def _tanpa_contoh(isi):
    """Buang blok "Lihat contoh": soal contoh baru + jawaban + langkahnya boleh tampil (keputusan Pemilik 7 Des 2026)."""
    return re.sub(r'<details class="ortu-contoh">.*?</details>', "", isi, flags=re.S)


def test_kartu_tidak_memuat_soal_kunci_atau_pembahasan(ortu):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        tersimpan = kon.execute("SELECT teks, svg, kunci, pembahasan_json FROM lomba_soal").fetchall()
    pembahasan = [p for baris in tersimpan for p in json.loads(baris["pembahasan_json"])]

    isi_utuh = _halaman_raka(ortu)
    isi = _tanpa_contoh(isi_utuh)
    kartu = _bagian_kartu(isi).lower()

    assert pembahasan and not [p for p in pembahasan if p in isi]
    assert not [kata for kata in KATA_TERLARANG if kata in kartu]
    # Contoh boleh berteks sama (template tanpa angka di teks), tetapi tidak boleh soal yang SAMA dengan soal tersimpan
    # anak (teks, gambar, dan jawaban sekaligus): halaman ini terbuka dari akun anak.
    blok = re.findall(r'<details class="ortu-contoh">.*?</details>', isi_utuh, flags=re.S)
    assert blok
    sama = [b["teks"] for b in tersimpan for k in blok
            if html.escape(b["teks"]) in k and b["svg"] in k and kartu_lomba.COPY_JAWABAN_CONTOH % html.escape(b["kunci"]) in k]
    assert not sama


def test_galat_baca_lomba_tidak_menjatuhkan_halaman_orang_tua(ortu, monkeypatch):
    _tugaskan_dan_isi(ortu)

    def _gagal(*_args, **_kw):
        raise sqlite3.OperationalError("uji")

    monkeypatch.setattr(contest_anak, "muat_ringkas", _gagal)

    isi = _halaman_raka(ortu)

    assert NAMA_A in isi and ID_KARTU not in isi


def test_jalur_tautan_tanpa_login_memanggil_kartu_lomba_baca_saja(ortu, monkeypatch):
    _tugaskan_dan_isi(ortu)
    panggilan = []
    asli = kartu_lomba.kartu
    monkeypatch.setattr(kartu_lomba, "kartu", lambda *a, **kw: panggilan.append(kw) or asli(*a, **kw))

    with ortu.server.buka() as kon:
        teks = orang_tua_http.isi_halaman(kon, orang_tua_http.konteks_tautan(ortu.akun_a.id_akun, ortu.a),
                                          ada_pin=False, baca_saja=True).decode("utf-8")

    assert ID_KARTU in teks and panggilan == [{"baca_saja": True}]


# --- Sering salah dan Lihat contoh (kartu orang tua) -----------------------------------------------

def test_kartu_menampilkan_sering_salah_dengan_lihat_contoh(ortu):
    _tugaskan_dan_isi(ortu)

    kartu = _bagian_kartu(_halaman_raka(ortu))

    assert "Sering salah" in kartu and "Lihat contoh" in kartu
    assert "Jawaban: " in kartu
    assert kartu_lomba.COPY_CATATAN_CONTOH in kartu


def test_baca_saja_sering_salah_tidak_menulis_ke_db(kon, anak_sintetis):
    _tugaskan(kon, anak_sintetis)
    _skenario(kon, anak_sintetis)
    sebelum = kon.total_changes

    kon.execute("PRAGMA query_only = 1")
    try:
        isi = kartu_lomba.kartu(kon, anak_sintetis, SEKARANG, baca_saja=True)
    finally:
        kon.execute("PRAGMA query_only = 0")

    assert "Sering salah" in isi
    assert kon.total_changes == sebelum


def test_blok_sering_kosong_tanpa_jenis_salah():
    assert kartu_lomba._blok_sering(()) == ""


def test_blok_contoh_kosong_bila_soal_tidak_dibuat():
    assert kartu_lomba._blok_contoh(kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, None)) == ""


def test_blok_contoh_meng_escape_teks_soal():
    soal = CC.contoh_soal(contest_templates.katalog()[0].id, 1, 0)
    palsu = dataclasses.replace(soal, teks="<img src=x onerror=alert(1)>")

    isi = kartu_lomba._blok_contoh(kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, palsu))

    assert "<img src=x" not in isi
    assert "&lt;img src=x" in isi


def test_blok_sering_ikut_mockup_topik_langkah_lalu_jawaban_dan_satu_catatan():
    template = contest_templates.katalog()[0]
    soal = CC.contoh_soal(template.id, 1, 0)
    jenis = tuple(kartu_lomba.JenisContoh(f"Jenis {i}", "Topik Uji", 1, 2, soal) for i in range(2))

    isi = kartu_lomba._blok_sering(jenis)

    assert isi.count(kartu_lomba.COPY_CATATAN_CONTOH) == 1                  # sekali di bawah daftar, bukan per contoh
    assert "<small>Topik Uji</small>" in isi
    contoh = re.search(r'<details class="ortu-contoh">.*?</details>', isi, flags=re.S).group(0)
    assert contoh.index("<ol>") < contoh.index("Jawaban: ")                 # langkah dulu, lalu jawaban


def test_blok_sering_tanpa_contoh_tanpa_catatan():
    isi = kartu_lomba._blok_sering((kartu_lomba.JenisContoh("Jenis", "", 1, 2, None),))
    assert kartu_lomba.COPY_CATATAN_CONTOH not in isi and "<small>" not in isi
