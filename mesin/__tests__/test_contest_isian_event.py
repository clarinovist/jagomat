"""Isian per event (H, KP-20): perakit menerima jumlah isian dari event; bawaan tetap byte-identik.

- Golden: rakitan bawaan (Latihan 2 isian, Simulasi 5) sama bit per bit dengan kode sebelum parameter isian
  (`golden_isian_perakit.json`, dibuat dari HEAD sebelum perubahan; 40 seed x 2 mode x 2 varian riwayat).
  Regenerasi hanya bila katalog soal berubah secara sengaja: sidik per entri = `sidik(rakit)` di kode yang dituju.
- Matriks: nilai isian baru (Latihan 0, 1, 3; Simulasi 3, 4) lintas 30 seed: jumlah isian tepat, jumlah soal 10/35,
  sebaran topik tetap, deterministik, tanpa soal kembar, kunci numerik dan pembahasan sah, pengecoh PG tetap sah.
- Store, paket, halaman awal anak, dan form admin membaca isian dari event. Data sintetis di DB sementara.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

import contest_anak as CA
import contest_assignment_store as AS
import contest_awal as W
import contest_core as C
import contest_paket as PK
import contest_session as S
import contest_store as T
import contest_templates
import database
from cek_http_kit import server  # noqa: F401
from test_admin_lomba import (  # noqa: F401
    ID_BARU, ID_CORE, RUTE, _baris, _cookie_admin, _get, _isian, _post, _token_form, _token_ubah)
from test_contest_awal import _badan, _ringkas

POOL = contest_templates.katalog()
GOLDEN = json.loads((Path(__file__).parent / "golden_isian_perakit.json").read_text(encoding="utf-8"))
SEED_GOLDEN = range(1, 41)
JUMLAH_SEED_MATRIKS = 30
ISIAN_BAWAAN = {PK.MODE_LATIHAN: S.JUMLAH_ISIAN, PK.MODE_SIMULASI: S.JUMLAH_ISIAN_SIMULASI}
JUMLAH_SOAL = {PK.MODE_LATIHAN: 10, PK.MODE_SIMULASI: 35}
KASUS_ISIAN = [(PK.MODE_LATIHAN, 0), (PK.MODE_LATIHAN, 1), (PK.MODE_LATIHAN, 3),
               (PK.MODE_SIMULASI, 3), (PK.MODE_SIMULASI, 4)]
SEKARANG = 1_800_000_000
CORE = PK.PAKET_AKTIF.id


def sidik(sesi) -> str:
    """Sidik satu rakitan: sha256 dari JSON kanonik seluruh isi sesi (soal, pilihan, kunci, urutan, posisi)."""
    blob = json.dumps(dataclasses.asdict(sesi), sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _riwayat_dari(seed: int, mode: str):
    """Larangan dan rotasi dari satu sesi sebelumnya (seed + 500), seperti riwayat anak di store."""
    sebelumnya = S.rakit_sesi(seed + 500, POOL, frozenset(), mode=mode)
    terlarang = frozenset(C.tanda_tangan(b.soal) for b in sebelumnya.butir)
    dihindari = frozenset(b.soal.template_id for b in sebelumnya.butir)
    return terlarang, dihindari


def _rakit_varian(varian: str, seed: int, mode: str):
    if varian == "tanpa_riwayat":
        return S.rakit_sesi(seed, POOL, frozenset(), mode=mode)
    terlarang, dihindari = _riwayat_dari(seed, mode)
    return S.rakit_dengan_pelonggaran(seed, POOL, [terlarang], template_dihindari=dihindari, mode=mode)


# --- golden: bawaan byte-identik -------------------------------------------------------------------

@pytest.mark.parametrize("varian", ["tanpa_riwayat", "dengan_riwayat"])
def test_bawaan_byte_identik_dengan_golden_kode_sebelum_isian_event(varian):
    gagal = []
    for mode in (PK.MODE_LATIHAN, PK.MODE_SIMULASI):
        for seed in SEED_GOLDEN:
            if sidik(_rakit_varian(varian, seed, mode)) != GOLDEN[varian][f"{mode}/{seed}"]:
                gagal.append(f"{mode}/{seed}")
    assert gagal == []


@pytest.mark.parametrize("mode", [PK.MODE_LATIHAN, PK.MODE_SIMULASI])
def test_isian_bawaan_eksplisit_sama_dengan_tanpa_parameter(mode):
    for seed in SEED_GOLDEN:
        sesi = S.rakit_sesi(seed, POOL, frozenset(), mode=mode, jumlah_isian=ISIAN_BAWAAN[mode])
        assert sidik(sesi) == GOLDEN["tanpa_riwayat"][f"{mode}/{seed}"]


# --- matriks isian baru ----------------------------------------------------------------------------

def _periksa_sebaran(sesi, mode: str) -> None:
    hitung = Counter(b.soal.topik for b in sesi.butir)
    if mode == PK.MODE_SIMULASI:
        assert dict(hitung) == S.SEBARAN_SIMULASI
    else:
        assert set(hitung) == set(C.TOPIK) and all(2 <= n <= 3 for n in hitung.values()), dict(hitung)


def _periksa_tingkat(sesi, mode: str) -> None:
    batas = S.BATAS_PER_TINGKAT_SIMULASI if mode == PK.MODE_SIMULASI else S.BATAS_PER_TINGKAT
    hitung = Counter(b.soal.tingkat for b in sesi.butir)
    for tingkat, (minimal, maksimal) in batas.items():
        assert minimal <= hitung[tingkat] <= maksimal, (tingkat, dict(hitung))


def _periksa_isian(butir) -> None:
    assert butir.pilihan == () and butir.gambar_pilihan == () and butir.posisi_kunci == -1
    assert butir.soal.kunci.isdigit() and int(butir.soal.kunci) >= 1
    assert butir.soal.pembahasan


def _periksa_pg(butir) -> None:
    assert len(butir.pilihan) == 4 and len(set(butir.pilihan)) == 4
    assert butir.pilihan[butir.posisi_kunci] == butir.soal.kunci
    assert len(butir.soal.pengecoh) == C.JUMLAH_PENGECOH
    assert butir.soal.pembahasan


def _periksa_posisi_kunci(sesi) -> None:
    posisi = Counter(b.posisi_kunci for b in sesi.butir if b.soal.jenis == C.JENIS_PG)
    hitung = [posisi.get(huruf, 0) for huruf in range(len(C.HURUF))]
    assert max(hitung) - min(hitung) <= 1, hitung


def _periksa_sesi(sesi, mode: str, isian: int) -> None:
    total = JUMLAH_SOAL[mode]
    assert [b.nomor for b in sesi.butir] == list(range(1, total + 1))
    jenis = Counter(b.soal.jenis for b in sesi.butir)
    assert (jenis[C.JENIS_ISIAN], jenis[C.JENIS_PG]) == (isian, total - isian)
    _periksa_sebaran(sesi, mode)
    _periksa_tingkat(sesi, mode)
    _periksa_posisi_kunci(sesi)
    assert len({C.tanda_tangan(b.soal) for b in sesi.butir}) == total, "soal kembar dalam satu sesi"
    inggris_maks = S.MAKS_INGGRIS_SIMULASI if mode == PK.MODE_SIMULASI else S.MAKS_INGGRIS
    assert sum(1 for b in sesi.butir if b.soal.inggris) <= inggris_maks
    for butir in sesi.butir:
        if butir.soal.jenis == C.JENIS_ISIAN:
            _periksa_isian(butir)
        else:
            _periksa_pg(butir)
    if mode == PK.MODE_LATIHAN:
        assert len({b.soal.template_id for b in sesi.butir}) == total


@pytest.mark.parametrize("mode,isian", KASUS_ISIAN)
def test_isian_event_tepat_dan_rakitan_sah_lintas_seed(mode, isian):
    for seed in range(1, JUMLAH_SEED_MATRIKS + 1):
        sesi = S.rakit_sesi(seed, POOL, frozenset(), mode=mode, jumlah_isian=isian)
        assert sidik(sesi) == sidik(S.rakit_sesi(seed, POOL, frozenset(), mode=mode, jumlah_isian=isian))
        _periksa_sesi(sesi, mode, isian)


@pytest.mark.parametrize("mode,isian", KASUS_ISIAN)
def test_isian_event_lolos_pelonggaran_riwayat(mode, isian):
    for seed in range(1, 11):
        terlarang, dihindari = _riwayat_dari(seed, mode)
        sesi = S.rakit_dengan_pelonggaran(seed, POOL, [terlarang], template_dihindari=dihindari, mode=mode,
                                          jumlah_isian=isian)
        _periksa_sesi(sesi, mode, isian)


@pytest.mark.parametrize("mode,isian", [(PK.MODE_LATIHAN, 4), (PK.MODE_LATIHAN, -1), (PK.MODE_LATIHAN, True),
                                        (PK.MODE_LATIHAN, 2.0), (PK.MODE_SIMULASI, 2), (PK.MODE_SIMULASI, 6)])
def test_jumlah_isian_di_luar_rentang_mode_ditolak_sebelum_merakit(mode, isian):
    with pytest.raises(ValueError):
        S.rakit_sesi(1, POOL, frozenset(), mode=mode, jumlah_isian=isian)


# --- isian tidak cukup: gagal keras, tidak pernah sesi lebih pendek ------------------------------------

def _pool_isian_di_topik(topik_isian) -> list:
    """Katalog utuh, tetapi soal isian hanya ada di `topik_isian`; soal PG tetap utuh."""
    return [t for t in POOL if t.jenis != C.JENIS_ISIAN or t.topik in topik_isian]


def _pool_pg_satu_di_topik(topik: str) -> list:
    """Katalog utuh, tetapi topik `topik` hanya punya satu soal PG (tidak cukup untuk sebaran Simulasi)."""
    pg_topik = [t for t in POOL if t.topik == topik and t.jenis == C.JENIS_PG]
    return [t for t in POOL if t.jenis == C.JENIS_ISIAN or t.topik != topik] + pg_topik[:1]


@pytest.mark.parametrize("mode", [PK.MODE_LATIHAN, PK.MODE_SIMULASI])
@pytest.mark.parametrize("jumlah_topik", [1, 2])
def test_isian_tiga_tanpa_cukup_topik_gagal_keras_dengan_galat(mode, jumlah_topik):
    pool = _pool_isian_di_topik(C.TOPIK[:jumlah_topik])
    with pytest.raises(S.GagalMerakitSesi):
        S.rakit_dengan_pelonggaran(1, pool, [frozenset()], mode=mode, jumlah_isian=3)


def test_simulasi_tanpa_cukup_pg_di_satu_topik_gagal_keras_dengan_galat():
    pool = _pool_pg_satu_di_topik(C.TOPIK[0])
    with pytest.raises(S.GagalMerakitSesi):
        S.rakit_sesi(1, pool, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=3)


# --- store: sesi baru membaca isian event ----------------------------------------------------------

@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "lomba.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


def _jumlah_jenis(kon, sesi_id: int, jenis: str) -> int:
    return kon.execute("SELECT COUNT(*) FROM lomba_soal WHERE sesi_id = ? AND jenis = ?",
                       (sesi_id, jenis)).fetchone()[0]


def test_sesi_baru_latihan_dan_simulasi_memakai_isian_event(kon):
    kon.execute("UPDATE lomba_event SET jumlah_isian = 3, isian_simulasi = 4 WHERE id = ?", (CORE,))
    anak_latihan = database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")
    anak_simulasi = database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")

    latihan = T.mulai_atau_lanjut(kon, anak_latihan, SEKARANG, seed=1)
    simulasi = T.mulai_atau_lanjut(kon, anak_simulasi, SEKARANG, seed=2, mode=T.SIMULASI)

    assert (latihan.jumlah_soal, _jumlah_jenis(kon, latihan.id, "isian")) == (10, 3)
    assert (simulasi.jumlah_soal, _jumlah_jenis(kon, simulasi.id, "isian")) == (35, 4)


def test_ubah_isian_event_tidak_merakit_ulang_sesi_yang_berjalan(kon):
    anak = database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")
    sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1)
    kon.execute("UPDATE lomba_event SET jumlah_isian = 0 WHERE id = ?", (CORE,))

    lanjut = T.mulai_atau_lanjut(kon, anak, SEKARANG + 60, seed=2)

    assert lanjut.id == sesi.id
    assert _jumlah_jenis(kon, sesi.id, "isian") == S.JUMLAH_ISIAN


# --- halaman awal anak: catatan simulasi -----------------------------------------------------------

def test_catatan_simulasi_di_awal_memakai_isian_event():
    paket = dataclasses.replace(PK.PAKET_AKTIF, jumlah_isian=3, jumlah_isian_simulasi=4)

    isi = _badan(W.halaman_awal(_ringkas(paket=paket)).decode())

    assert "Simulasi Lomba mirip lomba sungguhan: 31 pilihan ganda + 4 isian." in isi


# --- form admin: radio isian per event -------------------------------------------------------------

def test_ubah_event_menyimpan_isian_dari_radio(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie,
                               _isian(token=token, jumlah_isian="1", isian_simulasi="4"))

    assert kode == 303
    baris = _baris(server, ID_CORE)
    assert (baris["jumlah_isian"], baris["isian_simulasi"]) == (1, 4)


def test_buat_event_menyimpan_isian_dari_radio(server):
    cookie = _cookie_admin(server)
    token = _token_form(_get(server, f"{RUTE}/baru", cookie)[1], f"{RUTE}/baru")

    kode, _isi, _tajuk = _post(server, f"{RUTE}/baru", cookie,
                               _isian(token=token, id=ID_BARU, jumlah_isian="3", isian_simulasi="3"))

    assert kode == 303
    baris = _baris(server, ID_BARU)
    assert (baris["jumlah_isian"], baris["isian_simulasi"]) == (3, 3)

# --- sesi tanpa isian cukup: tanpa baris sesi; paket anak membawa isian event ------------------------

def test_sesi_baru_gagal_keras_tanpa_baris_sesi_bila_isian_simulasi_tidak_terpenuhi(kon):
    kon.execute("UPDATE lomba_event SET isian_simulasi = 3 WHERE id = ?", (CORE,))
    anak = database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")
    pool = _pool_isian_di_topik(C.TOPIK[:1])

    with pytest.raises(S.GagalMerakitSesi):
        T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1, pool=pool, mode=T.SIMULASI)

    jumlah = kon.execute("SELECT COUNT(*) FROM lomba_sesi WHERE siswa_id = ?", (anak,)).fetchone()[0]
    assert jumlah == 0


def test_paket_anak_dan_catatan_simulasi_memakai_isian_event(kon):
    kon.execute("UPDATE lomba_event SET jumlah_isian = 3, isian_simulasi = 4 WHERE id = ?", (CORE,))
    anak = database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")
    AS.atur(kon, anak, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=SEKARANG, oleh="guru",
            paket_id=CORE)

    ringkas = CA.muat_ringkas(kon, anak, SEKARANG)

    assert (ringkas.paket.jumlah_isian, ringkas.paket.jumlah_isian_simulasi) == (3, 4)
    isi = _badan(W.halaman_awal(ringkas).decode())
    assert "Simulasi Lomba mirip lomba sungguhan: 31 pilihan ganda + 4 isian." in isi
