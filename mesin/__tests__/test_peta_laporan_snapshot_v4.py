"""Snapshot laporan Peta versi 4 (DRAF): aspek berpikir dan jenis kesalahan; versi 1-3 tetap byte-identik.

Data sintetis di basis sementara. Pembaca nyata (`cek_ringkasan_proses`) diuji dengan jawaban PG sungguhan (opsi salah
dari tabel malrule). Guard baru (konsistensi `aspek`) dimutasi lewat `harian_mutasi_kit.uji_mutasi` pada salinan.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_gratis  # noqa: E402
import cek_ringkasan_admin as cra  # noqa: E402
import cek_ringkasan_proses as crp  # noqa: E402
import choice_store  # noqa: E402
import database  # noqa: E402
import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_ortu_pages as halaman  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402
import peta_laporan_snapshot_v4 as v4  # noqa: E402
import peta_laporan_store as toko  # noqa: E402
import peta_otomatis  # noqa: E402
from cek_gratis_kit import (  # noqa: E402
    ID_A, SEKARANG, SELESAI_SESI, mulai_cek_lama, pakai_cek_lama_15, tambah_anak, tandai_selesai,
)
from harian_mutasi_kit import uji_mutasi  # noqa: E402

TES_V4 = "test_peta_laporan_snapshot_v4.py"
SALIN_TES = ("cek_gratis_kit.py", "harian_mutasi_kit.py", TES_V4)
GURU = "guru-a"
NAMA_ANAK = "Anak Sintetis Rahasia"
CATATAN = "Catatan sintetis untuk uji laporan versi tiga."  # sama dengan uji versi 3 (hash golden HTML)
MULAI_SESI = "2026-11-18 08:45:00"
DURASI_DETIK = 900
SEED_SESI = 7
# B = benar, S = salah (opsi salah pertama), - = dilewati. Sama dengan pola uji versi 2 dan 3.
POLA = "BBSBB-BSSBBBB-S"
GRID_POLA = [1, 1, 0, 1, 1, 2, 1, 0, 0, 1, 1, 1, 1, 2, 0]
DETIK = (12, 45, 3, 30, 9, None, 5, 60, 8, 25, 40, 90, 15, None, 4)
GANTI = (1, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0)
TINGKAT_POLA = (1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3)
KODE_POLA = ("K", "H", "B", "T", "E", "N", None, "H", "K", "B", "E", "N", "T", "H", "K")
MATERI = ("Berhitung", "Pengukuran", "Geometri datar")
MATERI_PANJANG = "Materi " + "x" * 73  # tepat 80 karakter (batas `MAKS_NAMA`)
KUNCI_V3 = set(snap.KUNCI_ISI[snap.VERSI_ISI_V3])
KUNCI_V4 = set(snap.KUNCI_ISI[snap.VERSI_ISI_V4])
KUNCI_V2 = set(snap.KUNCI_ISI[snap.VERSI_ISI_V2])
KUNCI_V1 = set(snap.KUNCI_ISI[snap.VERSI_ISI_V1])
KATA_TERLARANG = (
    "kunci", "jawaban", "malrule", "diagnos", "alasan", "sesi_id", "soal_id", "guru", "peringkat",
    "tantangan", "resep", "lencana", "status", "bahan", "hari_tersisa", "selesai_pada", "kontak",
    "belum_pernah", "dicatat", "kode", "cara",
)
# Hash golden versi 1-3 (input sintetis yang sama dengan sebelum versi 4 ada); lihat catatan di laporan.
GOLDEN_ISI = {
    1: "13c5a31aa677af445e6a0a1b60210d86c881cc1d3e4b29bea057c32b0507578c",
    2: "d40529eeaa24f46521c0824742e7d4bcbc6b5eefabf6ff8941f49a03b051a6c2",
    3: "d06760b035cca185ff745680b1998b7ffc083303f8ff8ab0c2cebe6baf08e361",
}
GOLDEN_HTML = {
    1: "67f116e277451a780c4e919460501819c92fe89765cb63c4498d5c091d1a7ab1",
    2: "16b614428317db409d53b2bf2ba4b24c83ca27d9b89f092ccbe7d506287c70d9",
    3: "e365d813932bc70b1dc328006bf3b77e7543c2d0ee093b2e3b24a1fcaaf7761a",
}
# Versi 3 berubah SENGAJA 30 Des 2026: hanya keterangan total waktu (bukti hash lama di test_peta_laporan_ortu_v4).
# Versi 2 berubah SENGAJA oleh 7b5ed5cf (11/30, mockup F): satu paragraf "Ulangi cek kemampuan setelah sekitar 1 bulan".
# Hash lama versi 2 tetap menjadi bukti: HTML sekarang tanpa paragraf itu byte-identik dengan hash lama.
GOLDEN_HTML_V2_SEBELUM_ULANG_CEK = "89a22162267a0cf74dbb19c802eac3aafee1148b21899423624e0ef79801c15c"
PARAGRAF_ULANG_CEK = '<p class="ortu-catatan-st">Ulangi cek kemampuan setelah sekitar 1 bulan untuk melihat perkembangannya.</p>'


def _ringkasan(jumlah: int = 15) -> dict:
    """Ringkasan sintetis (bentuk `KUNCI_HASIL`), sama dengan uji versi 1-3."""
    return {
        "status": "selesai", "kelas": 4, "skor": 60, "kategori": "Cukup baik", "jumlah_soal": jumlah,
        "selesai_pada": "2026-11-18 09:00:00", "ringkasan_kuat": ["Berhitung"],
        "ringkasan_perlu": ["Geometri datar"],
        "per_materi": [{"materi": "Berhitung", "benar": 5, "total": 5},
                       {"materi": "Pengukuran", "benar": 2, "total": 5},
                       {"materi": "Geometri datar", "benar": 2, "total": 5}],
        "bahan": "ada", "hari_tersisa": 20,
    }


def _butir_v2(nomor: int, simbol: str) -> dict:
    if simbol == "-":
        return {"nomor": nomor, "dijawab": False, "benar": None}
    return {"nomor": nomor, "dijawab": True, "benar": 1 if simbol == "B" else 0}


def _isi_v1() -> dict:
    return snap.bangun(_ringkasan())


def _isi_v2() -> dict:
    proses = {"soal": [_butir_v2(n, s) for n, s in enumerate(POLA, start=1)], "durasi_detik": DURASI_DETIK}
    return snap.bangun(_ringkasan(), proses=proses)


def _butir_perilaku(nomor: int, simbol: str, detik, ganti: int, materi: str, tingkat: int = None,
                    kode: str = None) -> dict:
    dijawab = simbol != "-"
    benar = int(simbol == "B") if dijawab else None
    butir = {"nomor": nomor, "dijawab": dijawab, "benar": benar, "detik": detik, "ganti": ganti, "materi": materi}
    if tingkat is None:
        return butir
    jenis = pjk.jenis_kesalahan(kode, detik) if dijawab and benar == 0 else None
    return {**butir, "tingkat": tingkat, "jenis": jenis}


def _proses_perilaku(v4_aktif: bool = True, detik=DETIK) -> dict:
    """Proses sintetis dengan detik dan ganti sama seperti uji versi 3; `v4_aktif` menambah tingkat dan jenis."""
    soal = []
    for i, (simbol, d) in enumerate(zip(POLA, detik)):
        soal.append(_butir_perilaku(i + 1, simbol, d, GANTI[i], MATERI[i % len(MATERI)],
                                    TINGKAT_POLA[i] if v4_aktif else None, KODE_POLA[i]))
    return {"soal": soal, "durasi_detik": DURASI_DETIK}


def _isi_v3() -> dict:
    """Isi versi 3 dari butir berkunci v3 (tanpa tingkat dan jenis), sama dengan uji versi 3."""
    soal = [{k: b[k] for k in crp.KUNCI_SOAL_V3} for b in _proses_perilaku()["soal"]]
    return snap.bangun(_ringkasan(), proses={"soal": soal, "durasi_detik": DURASI_DETIK})


def _isi_v4(**ubah) -> dict:
    return snap.bangun(_ringkasan(), proses=_proses_perilaku(**ubah))


def _sha(teks: str) -> str:
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def _html(isi: dict) -> str:
    return halaman.blok_peta({"catatan": CATATAN, "diterbitkan": "2026-11-24 15:00:00", "isi": isi})


def _ubah_soal(isi: dict, indeks: int, **ubah) -> dict:
    return {**isi, "soal": [{**b, **ubah} if i == indeks else b for i, b in enumerate(isi["soal"])]}


def _proses_panjang(jumlah: int) -> dict:
    """Worst case ukuran: detik 600, ganti 99, materi 80 karakter, dan jenis terpanjang pada setiap jawaban salah."""
    pola = (POLA * (jumlah // len(POLA) + 1))[:jumlah]
    soal = []
    for nomor, simbol in enumerate(pola, start=1):
        i = nomor - 1
        dijawab = simbol != "-"
        benar = int(simbol == "B") if dijawab else None
        jenis = "teliti" if dijawab and benar == 0 else None
        soal.append({"nomor": nomor, "dijawab": dijawab, "benar": benar,
                     "detik": None if not dijawab else 600, "ganti": 0 if not dijawab else 99,
                     "materi": MATERI_PANJANG, "tingkat": TINGKAT_POLA[i % len(TINGKAT_POLA)], "jenis": jenis})
    return {"soal": soal, "durasi_detik": DURASI_DETIK}


@pytest.fixture()
def kon(tmp_path, monkeypatch):
    # Snapshot v2-v4 dikunci pada pola 15 nomor (golden): cek di berkas ini sengaja cek lama 15 soal.
    pakai_cek_lama_15(monkeypatch)
    jalur = tmp_path / "v4.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


# --- golden: versi 1-3 tidak berubah -----------------------------------------------------------

def test_golden_versi_satu_sampai_tiga_tetap_byte_identik():
    isi = {1: _isi_v1(), 2: _isi_v2(), 3: _isi_v3()}
    for versi, hasil in isi.items():
        assert hasil["versi"] == versi
        assert _sha(json.dumps(hasil, sort_keys=True, ensure_ascii=False)) == GOLDEN_ISI[versi]
        assert _sha(_html(hasil)) == GOLDEN_HTML[versi]


def test_golden_versi_dua_hanya_berbeda_satu_paragraf_ulangi_cek_dari_golden_lama():
    html = _html(_isi_v2())
    assert html.count(PARAGRAF_ULANG_CEK) == 1
    assert _sha(html.replace(PARAGRAF_ULANG_CEK, "")) == GOLDEN_HTML_V2_SEBELUM_ULANG_CEK
    assert PARAGRAF_ULANG_CEK not in _html(_isi_v1()) and PARAGRAF_ULANG_CEK not in _html(_isi_v3())


# --- bangun versi 4 (murni) --------------------------------------------------------------------

def test_v4_kunci_persis_dan_butir_berkunci_v4():
    isi = _isi_v4()
    assert set(isi) == KUNCI_V4 and isi["versi"] == snap.VERSI_ISI_V4
    assert len(isi["soal"]) == isi["jumlah_soal"] == 15
    assert all(set(b) == set(crp.KUNCI_SOAL_V4) for b in isi["soal"])
    assert isi["grid"] == GRID_POLA


def test_v4_aspek_dihitung_per_tingkat_dari_butir():
    isi = _isi_v4()
    # Hitungan langsung dari pola (independen dari `v4.hitung_aspek`): benar per tingkat dan total per tingkat.
    harapan = [{"tingkat": t,
                "benar": sum(1 for s, tt in zip(POLA, TINGKAT_POLA) if tt == t and s == "B"),
                "total": sum(1 for tt in TINGKAT_POLA if tt == t)} for t in (1, 2, 3, 4)]
    assert isi["aspek"] == harapan
    assert sum(a["total"] for a in isi["aspek"]) == 15


def test_v4_kesalahan_urut_jenis_dan_nomor_soal():
    isi = _isi_v4()
    assert [k["jenis"] for k in isi["kesalahan"]] == list(pjk.JENIS_KESALAHAN)
    for k in isi["kesalahan"]:
        assert k["jumlah"] == len(k["nomor"]) and set(k) == set(v4.KUNCI_KESALAHAN)
        assert all(isi["soal"][n - 1]["jenis"] == k["jenis"] for n in k["nomor"])
    total_salah = sum(1 for b in isi["soal"] if b["jenis"] is not None)
    assert sum(k["jumlah"] for k in isi["kesalahan"]) == total_salah == 4
    assert [k["nomor"] for k in isi["kesalahan"]] == [[], [3, 9, 15], [8], []]


def test_v4_jenis_cepat_menang_atas_kode_untuk_jawaban_salah_sangat_cepat():
    isi = _isi_v4()
    salah_cepat = [b["nomor"] for b in isi["soal"] if b["benar"] == 0 and b["detik"] is not None and b["detik"] < 10]
    assert salah_cepat == [3, 9, 15]
    assert all(isi["soal"][n - 1]["jenis"] == "cepat" for n in salah_cepat)


def test_v4_jumlah_cepat_dan_rata_tetap_seperti_versi_tiga():
    isi = _isi_v4()
    assert isi["jumlah_cepat"] == 3 and isi["rata_detik_soal"] == 26


def test_v4_tanpa_detik_tetap_versi_dua_walau_butir_berkunci_v4():
    isi = snap.bangun(_ringkasan(), proses=_proses_perilaku(detik=(None,) * 15))
    assert isi["versi"] == snap.VERSI_ISI_V2 and set(isi) == KUNCI_V2


def test_v4_campuran_butir_v3_dan_v4_ditolak():
    proses = _proses_perilaku()
    campuran = {"soal": [{k: b[k] for k in crp.KUNCI_SOAL_V3} if i == 0 else b
                         for i, b in enumerate(proses["soal"])], "durasi_detik": DURASI_DETIK}
    with pytest.raises(ValueError):
        snap.bangun(_ringkasan(), proses=campuran)


# --- pemeriksa: tolak isi yang tidak konsisten --------------------------------------------------

def test_periksa_isi_v4_menolak_aspek_tidak_konsisten():
    isi = _isi_v4()
    aspek = [{**isi["aspek"][0], "benar": isi["aspek"][0]["benar"] + 1}] + isi["aspek"][1:]
    with pytest.raises(ValueError):
        snap.periksa_isi({**isi, "aspek": aspek})


def test_periksa_isi_v4_menolak_kesalahan_tidak_konsisten():
    isi = _isi_v4()
    kesalahan = [dict(k) for k in isi["kesalahan"]]
    # Indeks 1 = jenis "cepat" dengan nomor [3, 9, 15]; geser nomornya dan hitungan tetap lama.
    kesalahan[1] = {**kesalahan[1], "nomor": [n + 1 for n in kesalahan[1]["nomor"]]}
    with pytest.raises(ValueError):
        snap.periksa_isi({**isi, "kesalahan": kesalahan})


def test_periksa_isi_v4_menolak_bool_sebagai_angka_aspek():
    isi = _isi_v4()
    aspek = [{**isi["aspek"][0], "total": True}] + isi["aspek"][1:]
    with pytest.raises(ValueError):
        snap.periksa_isi({**isi, "aspek": aspek})


def test_periksa_isi_v4_menolak_jenis_salah_untuk_jawaban_benar():
    isi = _isi_v4()
    with pytest.raises(ValueError):
        snap.periksa_isi(_ubah_soal(isi, 0, jenis="konsep"))


def test_periksa_isi_v4_menolak_jenis_konsep_pada_jawaban_salah_sangat_cepat():
    isi = _isi_v4()
    # Nomor 3 salah dalam 3 detik: jenisnya wajib "cepat", bukan konsep.
    with pytest.raises(ValueError):
        snap.periksa_isi(_ubah_soal(isi, 2, jenis="konsep"))


def test_periksa_isi_v4_menolak_tingkat_di_luar_rentang_dan_bool():
    isi = _isi_v4()
    for tingkat in (0, 5, True):
        with pytest.raises(ValueError):
            snap.periksa_isi(_ubah_soal(isi, 1, tingkat=tingkat))


def test_periksa_isi_v4_menolak_kunci_isi_kurang():
    isi = _isi_v4()
    with pytest.raises(ValueError):
        snap.periksa_isi({k: v for k, v in isi.items() if k != "kesalahan"})


def test_periksa_isi_v4_menerima_salinan_bersih_dan_idempoten():
    isi = _isi_v4()
    assert snap.periksa_isi(isi) == isi
    assert snap.periksa_isi(snap.periksa_isi(isi)) == isi


# --- ukuran ------------------------------------------------------------------------------------

def _panjang_isi(isi: dict) -> int:
    return len(json.dumps(isi, ensure_ascii=False, sort_keys=True))


def test_ukuran_v4_worst_case_15_dan_25_soal_muat_di_kolom_isi():
    isi15 = snap.bangun(_ringkasan(15), proses=_proses_panjang(15))
    isi25 = snap.bangun(_ringkasan(25), proses=_proses_panjang(25))
    assert isi15["versi"] == isi25["versi"] == snap.VERSI_ISI_V4
    assert _panjang_isi(isi15) <= snap.MAKS_KARAKTER_ISI, _panjang_isi(isi15)
    assert _panjang_isi(isi25) <= snap.MAKS_KARAKTER_ISI, _panjang_isi(isi25)


def test_ukuran_v4_melebihi_batas_kolom_ditolak():
    with pytest.raises(ValueError):
        snap.bangun(_ringkasan(60), proses=_proses_panjang(60))


# --- privasi: keluaran tanpa kode, jawaban, atau kunci -----------------------------------------

def test_isi_v4_tanpa_kata_terlarang_dan_tanpa_kode_diagnosis():
    isi = _isi_v4()
    teks = json.dumps(isi, ensure_ascii=False).lower()
    for kata in KATA_TERLARANG:
        assert kata not in teks, kata
    assert not any(c in json.dumps([b["jenis"] for b in isi["soal"]]) for c in "BKHENT")


def test_sql_kode_hanya_kolom_id_dan_kode_malrule():
    kolom = crp._SQL_KODE.split("FROM", 1)[0].split("SELECT", 1)[1]
    assert "jawaban" not in kolom.lower()
    assert {"ss.id AS id", "m.kode AS kode"} == {p.strip() for p in kolom.split(",")}


# --- jalur nyata: jawaban PG sungguhan, jenis sesuai tabel malrule -----------------------------

def _salah_pertama(pilihan, kunci: str):
    return next(o.nilai for o in pilihan.opsi if o.nilai != kunci)


def _cek_selesai_v4(kon, anak: int):
    """Cek sintetis: B = kunci, S = opsi salah pertama, `-` = dilewati; mengembalikan (cek_id, {nomor: nilai_salah})."""
    sesi_id = mulai_cek_lama(kon, ID_A, anak, GURU, seed=SEED_SESI)
    pilihan = choice_store.daftar_pilihan(kon, sesi_id)
    salah = {}
    for baris, simbol, detik in zip(database.isi_sesi(kon, sesi_id), POLA, DETIK):
        if simbol == "-":
            continue
        nilai = baris["kunci"] if simbol == "B" else _salah_pertama(pilihan[baris["sesi_soal_id"]], baris["kunci"])
        if simbol == "S":
            salah[baris["nomor"]] = (baris["soal_id"], nilai, detik)
        database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=nilai, detik=detik)
    kon.execute("UPDATE sesi SET mulai = ? WHERE id = ?", (MULAI_SESI, sesi_id))
    tandai_selesai(kon, sesi_id, SELESAI_SESI)
    assert cek_gratis.selesaikan_jika_siap(kon, ID_A, SEKARANG) is True
    kon.commit()
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE siswa_id = ?", (anak,)).fetchone()[0]
    return cek_id, salah


def test_pembaca_nyata_menghasilkan_v4_dengan_jenis_sesuai_tabel_malrule(kon):
    anak = tambah_anak(kon, NAMA_ANAK, GURU, 4)
    cek_id, salah = _cek_selesai_v4(kon, anak)
    ringkasan = cra.ringkasan_untuk_order(kon, anak, cek_id, ID_A, SEKARANG)
    isi = snap.bangun(ringkasan, proses=crp.proses_untuk_order(kon, anak, cek_id, ID_A))
    assert isi["versi"] == snap.VERSI_ISI_V4 and set(isi) == KUNCI_V4
    assert isi["grid"] == GRID_POLA
    for nomor, (soal_id, nilai, detik) in salah.items():
        kodes = [m["kode"] for m in database.malrule_soal(kon, soal_id) if m["jawaban"] == nilai]
        kode = kodes[0] if len(kodes) == 1 else None
        assert isi["soal"][nomor - 1]["jenis"] == pjk.jenis_kesalahan(kode, detik), nomor


def test_jalur_otomatis_v4_dan_isi_tersimpan_sama_dengan_bangun(kon):
    anak = tambah_anak(kon, NAMA_ANAK, GURU, 4)
    cek_id, _ = _cek_selesai_v4(kon, anak)
    izin = {"order_id": 1, "siswa_id": anak, "cek_id": cek_id, "akun_id": ID_A, "terbit": None}
    assert peta_otomatis.terbitkan_bila_siap(kon, izin, SEKARANG) == peta_otomatis.TERBIT
    tersimpan = toko.ambil(kon, anak)["isi"]
    assert tersimpan["versi"] == snap.VERSI_ISI_V4
    assert tersimpan == snap.periksa_isi(tersimpan)


# --- renderer: versi 4 memakai renderer v3 dan bagian tambahan tidak terbaca ---------------------

def test_renderer_v4_sama_byte_dengan_proyeksi_v3_kecuali_bungkus_bagian_versi_empat():
    # Bagian versi 4 (aspek dan jenis kesalahan) hanya satu bungkus di halaman 2; tanpa bungkus, halaman sama dengan v3.
    isi = _isi_v4()
    proyeksi = {k: isi[k] for k in snap.KUNCI_ISI[snap.VERSI_ISI_V3]}
    proyeksi["soal"] = [{k: b[k] for k in crp.KUNCI_SOAL_V3} for b in isi["soal"]]
    proyeksi["versi"] = snap.VERSI_ISI_V3
    tanpa_bungkus = re.sub(r'<div class="ortu-peta-v4-berpikir-st[^"]*">.*?</div>', "", _html(isi), flags=re.S)
    # Selisih lain hanya modifier warna meter materi (versi 4 saja, lihat test_peta_v4_cetak_meter.py).
    tanpa_modifier = re.sub(r" ortu-peta-v4-meter-(rendah|sedang|tinggi)-st", "", tanpa_bungkus)
    # V4 juga mengganti tombol cetak v3 dengan tautan unduh PDF (lihat test_peta_cetak_webkit.py).
    tanpa_tombol = re.sub(r'<p class="ortu-peta-v3-cetak-baris-st">.*?</p>'
                          r'(?:<noscript><style>[^<]*</style></noscript>)?', '<p>[unduh]</p>',
                          tanpa_modifier, flags=re.S)
    assert tanpa_tombol == re.sub(r'<p class="ortu-peta-v3-cetak-baris-st">.*?</p>'
                                  r'(?:<noscript><style>[^<]*</style></noscript>)?', '<p>[unduh]</p>',
                                  _html(proyeksi), flags=re.S)


# --- mutasi guard baru -------------------------------------------------------------------------

def test_mutasi_konsistensi_aspek_tertangkap(tmp_path):
    uji_mutasi(tmp_path, "peta_laporan_snapshot_v4.py",
               [("    if aspek != hitung_aspek(soal) or kesalahan != hitung_kesalahan(soal):",
                 "    if kesalahan != hitung_kesalahan(soal):")],
               TES_V4, "test_periksa_isi_v4_menolak_aspek_tidak_konsisten", SALIN_TES)


def test_mutasi_allowlist_sql_kode_tertangkap(tmp_path):
    uji_mutasi(tmp_path, "cek_ringkasan_proses.py",
               [("SELECT ss.id AS id, m.kode AS kode",
                 "SELECT ss.id AS id, m.kode AS kode, j.jawaban AS jawaban")],
               TES_V4, "test_sql_kode_hanya_kolom_id_dan_kode_malrule", SALIN_TES)
