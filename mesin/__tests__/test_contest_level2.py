"""Bank Lomba Level 2 (pengembangan, keputusan Pemilik 13 Des 2026): katalog Level 1 tetap, pool Level 2, jalur HTTP.

Data sintetis di tmp_path. Kontrak per template (1.000 seed, verifikator independen) ada di `test_contest_templates`,
yang memakai semua bank.
"""
import base64
import datetime
import http.client
import itertools
import re
import sqlite3
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import contest_assignment_store as AS  # noqa: E402
import contest_bank as B  # noqa: E402
import contest_core as C  # noqa: E402
import contest_event as CE  # noqa: E402
import contest_guru_http  # noqa: E402
import contest_http  # noqa: E402
import contest_session as S  # noqa: E402
import contest_store  # noqa: E402
import contest_templates  # noqa: E402
import database  # noqa: E402
from http_test_kit import SANDI_MURID, ServerUji, isi_token_pengaturan  # noqa: E402

T0 = 1_800_000_000
MURID = ("feby", SANDI_MURID)
JUMLAH_SESI = 40
LEVEL2_BILANGAN = {
    "bil_l2_dua_angka_hitung", "bil_l2_kartu_sedikit", "bil_l2_kartu_tukar", "bil_l2_nilai_kembar",
    "bil_l2_pasangan_kartu", "bil_l2_pola_suku", "bil_l2_pola_warna", "bil_l2_selisih_nol", "bil_l2_syarat_genap",
    "bil_l2_tulis_angka",
}
LEVEL2_OPERASI = {
    "ops_l2_aturan_rahasia", "ops_l2_huruf_cerita", "ops_l2_huruf_dua", "ops_l2_huruf_kali", "ops_l2_huruf_satu",
    "ops_l2_huruf_ulang", "ops_l2_mundur", "ops_l2_teka_angka",
}
LEVEL2_PENGUKURAN = {
    "ukur_l2_banding_lama", "ukur_l2_hari_jauh", "ukur_l2_jam_tambah", "ukur_l2_jengkal", "ukur_l2_kalender_bulan",
    "ukur_l2_lama_istirahat", "ukur_l2_mulai_dari", "ukur_l2_timbangan_tiga", "ukur_l2_uang_balik",
}
LEVEL2_BANGUN = {
    "bgn_l2_keliling_susun", "bgn_l2_kubus_cat", "bgn_l2_persegi_panjang", "bgn_l2_persegi_papan", "bgn_l2_potong_pojok",
    "bgn_l2_prisma_limas", "bgn_l2_segitiga_garis", "bgn_l2_sisi_balik", "bgn_l2_tempel_jajar",
}
LEVEL2 = LEVEL2_BILANGAN | LEVEL2_OPERASI | LEVEL2_PENGUKURAN | LEVEL2_BANGUN
BERKEMBANG = {"bilangan": LEVEL2_BILANGAN, "operasi": LEVEL2_OPERASI, "pengukuran": LEVEL2_PENGUKURAN,
              "bangun": LEVEL2_BANGUN}


def _id(templates):
    return {t.id for t in templates}


# --- katalog dan pool ---------------------------------------------------------------------

def test_katalog_bawaan_tetap_level_1_tanpa_template_level_2():
    katalog = contest_templates.katalog()
    assert all(t.bank == C.BANK_LEVEL_1 for t in katalog)
    assert not _id(katalog) & LEVEL2
    assert _id(katalog) == _id(B.pool(B.BANK_BAWAAN))


def test_semua_template_memuat_kedua_bank():
    semua = _id(contest_templates.semua_template())
    assert LEVEL2 <= semua
    assert _id(contest_templates.katalog()) <= semua
    assert _id(contest_templates.katalog(C.BANK_LEVEL_2)) == LEVEL2


def test_template_bank_asing_ditolak_saat_didaftarkan():
    asal = contest_templates.katalog()[0]
    palsu = C.Template(id="bil_bank_palsu", topik="bilangan", jenis=C.JENIS_PG, tingkat=1, sampler=asal.sampler,
                       bangun=asal.bangun, verifikator=asal.verifikator, bank="lomba_level_9")
    with pytest.raises(ValueError, match="bank template"):
        C.daftarkan(palsu)
    assert "bil_bank_palsu" not in C.REGISTRY


def test_pool_level_2_topik_berkembang_dari_level_2_topik_lain_dari_level_1():
    pool = B.pool(B.BANK_LEVEL_2)
    assert B.topik_berkembang() == tuple(t for t in C.TOPIK if t in BERKEMBANG)
    for topik, ids in BERKEMBANG.items():
        assert _id(t for t in pool if t.topik == topik) == ids
    lain_l1 = _id(t for t in contest_templates.katalog() if t.topik not in BERKEMBANG)
    assert _id(t for t in pool if t.topik not in BERKEMBANG) == lain_l1


def test_pool_bank_asing_keyerror():
    with pytest.raises(KeyError):
        B.pool("lomba_level_9")


def test_ringkas_level_2_dihitung_dari_pool():
    hasil = B.ringkas(B.BANK_LEVEL_2)
    assert dict(hasil["sebaran"])["bilangan"] == len(LEVEL2_BILANGAN)
    assert dict(hasil["sebaran"])["operasi"] == len(LEVEL2_OPERASI)
    assert dict(hasil["sebaran"])["pengukuran"] == len(LEVEL2_PENGUKURAN)
    assert dict(hasil["sebaran"])["bangun"] == len(LEVEL2_BANGUN)
    assert hasil["jenis"] == len(B.pool(B.BANK_LEVEL_2)) == hasil["pg"] + hasil["isian"]


@pytest.mark.parametrize("mode,isian,jumlah", [(S.MODE_LATIHAN, 2, 10), (S.MODE_SIMULASI, 5, 35)])
def test_empat_puluh_sesi_level_2_terakit_dan_topik_berkembang_semua_level_2(mode, isian, jumlah):
    pool = B.pool(B.BANK_LEVEL_2)
    for seed in range(JUMLAH_SESI):
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=mode, jumlah_isian=isian)
        assert len(sesi.butir) == jumlah
        for topik, ids in BERKEMBANG.items():
            dipakai = {b.soal.template_id for b in sesi.butir if b.soal.topik == topik}
            assert dipakai and dipakai <= ids, (seed, topik, dipakai)


@pytest.mark.parametrize("mode,isian", [(S.MODE_LATIHAN, 2), (S.MODE_SIMULASI, 5)])
def test_empat_puluh_sesi_level_2_tanpa_mengulang_soal_lima_sesi_terakhir(mode, isian):
    pool = B.pool(B.BANK_LEVEL_2)
    riwayat = []
    for seed in range(JUMLAH_SESI):
        terlarang = frozenset().union(*riwayat[-S.RIWAYAT_SESI:]) if riwayat else frozenset()
        sesi = S.rakit_sesi(seed, pool, terlarang, mode=mode, jumlah_isian=isian)
        tanda = frozenset(C.tanda_tangan(b.soal) for b in sesi.butir)
        assert not tanda & terlarang, seed
        riwayat.append(tanda)


# --- contest_event.bank -------------------------------------------------------------------

def _kon_event(bank_id):
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE lomba_event (id TEXT PRIMARY KEY, bank_id TEXT)")
    kon.execute("INSERT INTO lomba_event VALUES ('ev', ?)", (bank_id,))
    return kon


@pytest.mark.parametrize("nilai,harap", [
    (None, B.BANK_BAWAAN), (B.BANK_LEVEL_2, B.BANK_LEVEL_2), (B.BANK_BAWAAN, B.BANK_BAWAAN),
    ("bank_hantu", B.BANK_BAWAAN)])
def test_bank_event_dibaca_dari_kolom_dan_nilai_asing_jatuh_ke_bawaan(nilai, harap):
    assert CE.bank(_kon_event(nilai), "ev") == harap


def test_bank_event_tanpa_baris_tabel_atau_kolom_memakai_bawaan():
    assert CE.bank(_kon_event(None), "tidak-ada") == B.BANK_BAWAAN
    assert CE.bank(sqlite3.connect(":memory:"), "ev") == B.BANK_BAWAAN
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE lomba_event (id TEXT PRIMARY KEY)")
    assert CE.bank(kon, "ev") == B.BANK_BAWAAN


# --- HTTP: mulai sesi memakai bank event --------------------------------------------------

class _Jam:
    def __init__(self):
        self.t = T0

    def __call__(self):
        return self.t


@pytest.fixture
def s(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    jam = _Jam()
    monkeypatch.setattr(contest_http, "_sekarang", jam)
    monkeypatch.setattr(contest_guru_http, "_sekarang", jam)
    benih = itertools.count(901)
    monkeypatch.setattr(contest_store.secrets, "randbits", lambda _bit: next(benih))
    server = ServerUji(tmp_path, monkeypatch)
    with server.buka() as kon:
        server.anak = database.tambah_siswa(kon, "feby", pemilik="guru")
        AS.atur(kon, server.anak, aktif=True, target_harian=1, tampil_hitung_mundur=None, durasi_latihan_detik=None,
                durasi_simulasi_detik=None, tanggal_lomba=datetime.date(2026, 12, 12), nama_lomba=None, sekarang=T0,
                oleh="guru")
    yield server
    server.berhenti()


def _mulai(s, mode):
    jalur = "/murid/lomba/mulai"
    kepala = {"Authorization": "Basic " + base64.b64encode(":".join(MURID).encode()).decode(),
              "Content-Type": "application/x-www-form-urlencoded"}
    tubuh = urllib.parse.urlencode(isi_token_pengaturan(jalur, {"mode": mode}, MURID))
    k = http.client.HTTPConnection(s.alamat.split("//")[1], timeout=10)
    k.request("POST", jalur, body=tubuh, headers=kepala)
    r = k.getresponse()
    r.read()
    lokasi = r.getheader("Location") or ""
    k.close()
    cocok = re.fullmatch(r"/murid/lomba/sesi/(\d+)\?no=1", lokasi)
    assert r.status == 303 and cocok, (r.status, lokasi)
    return int(cocok.group(1))


def _bilangan_sesi(s, sesi_id):
    """Jenis soal semua topik di sesi itu (keempat topik sudah punya Level 2)."""
    with s.buka() as kon:
        return {b[0] for b in kon.execute(
            "SELECT template_id FROM lomba_soal WHERE sesi_id = ?", (sesi_id,))}


def _pasang_bank(s, bank_id):
    with s.buka() as kon:
        paket = AS.ambil(kon, s.anak).paket_id
        kon.execute("UPDATE lomba_event SET bank_id = ? WHERE id = ?", (bank_id, paket))
        kon.commit()


def test_event_bank_level_2_membuat_simulasi_dengan_bilangan_level_2(s):
    _pasang_bank(s, B.BANK_LEVEL_2)
    bilangan = _bilangan_sesi(s, _mulai(s, "simulasi"))
    assert bilangan and bilangan <= LEVEL2


def test_event_bank_bawaan_tidak_pernah_memuat_level_2(s):
    bilangan = _bilangan_sesi(s, _mulai(s, "latihan"))
    assert bilangan and not bilangan & LEVEL2
