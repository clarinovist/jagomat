"""Variasi kalimat dan nama soal baru (variasi-2026-12-v1).

Lembar blueprint kelas 1-6 dan praktik untuk templat bernama dipakai sebagai sampel.
Hanya snapshot cek baru (cek_sesi_blueprint.buat_sesi) yang berubah; parameter, kunci, malrule, pembahasan, dan
snapshot lama tetap. Sakelar OSN_BANK_KALIMAT dibaca dari env di tiap tes.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
from string import Formatter

import pytest

import cek_sesi_blueprint
import database
import question_views as views
import catalog_versions
import topics
import variasi_kalimat as vk
from choice_generation import buat_lembar_pilihan
from choice_store import daftar_pilihan
from templates import REGISTRI

MESIN = Path(__file__).resolve().parent.parent
HIDUP = {
    "OSN_CEK_BLUEPRINT": "1", "OSN_BILANGAN_SEKOLAH": "1", "OSN_MATERI_DASAR": "1",
    "OSN_DASAR_LENGKAP": "1", "OSN_BANK_KALIMAT": "1",
}
SEED_SAMPEL = range(150)
SEED_PRAKTIK = range(400)
NAMA_SEMUA = tuple(sorted(set(vk.NAMA_ANAK + vk.NAMA_IBU + vk.NAMA_BAPAK + vk.NAMA_ASAL)))
POLA_NAMA_TES = re.compile(r"\b(?:(Bu|Pak) )?(" + "|".join(NAMA_SEMUA) + r")\b")
PASANGAN_NAMA = tuple((tid, lv) for tid, lvs in vk.NAMA_BOLEH.items() for lv in lvs)
AMBANG_NAMA = 10
KUNCI_UJI = ("keliling_sisi_hilang", "P3", "")
SKRIP_DETERMINISME = (
    "import json\n"
    "import pasang_inti\n"
    "from dataclasses import replace\n"
    "from templates import REGISTRI\n"
    "import variasi_kalimat as vk\n"
    "soal = replace(REGISTRI['pecahan_dari_jumlah_cerita'](pasangan=1, n=60, nama=0), level='P4')\n"
    "print(json.dumps(vk.untuk_snapshot_baru(soal), ensure_ascii=False))\n"
)


def _lembar_blueprint(kelas):
    paket, _, level = cek_sesi_blueprint.paket_blueprint(kelas)
    return [s for seed in SEED_SAMPEL for s in buat_lembar_pilihan(seed, level=level, topik=paket).soal]


def _lembar_praktik():
    hasil = []
    for tid, lv in PASANGAN_NAMA:
        paket = topics.ambil(topics.pemilik_template(tid))
        for seed in SEED_PRAKTIK:
            param = paket.parameter_untuk(tid, random.Random(seed), lv)
            hasil.append(replace(paket.templates[tid](**param), level=lv))
    return hasil


@pytest.fixture(scope="module")
def sampel():
    with pytest.MonkeyPatch.context() as mp, tempfile.TemporaryDirectory() as tmp:
        mp.setenv("SAKELAR_BERKAS_DB", str(Path(tmp) / "tidak-ada.db"))
        for nama, nilai in HIDUP.items():
            mp.setenv(nama, nilai)
        blueprint = [s for kelas in range(1, 7) for s in _lembar_blueprint(kelas)]
        return {
            "blueprint": blueprint,
            "praktik": _lembar_praktik(),
            "keluaran": [(s, vk.untuk_snapshot_baru(s)) for s in blueprint],
        }


@pytest.fixture()
def hidup(monkeypatch, tmp_path):
    for nama, nilai in HIDUP.items():
        monkeypatch.setenv(nama, nilai)
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "sakelar-tidak-ada.db"))


@pytest.fixture()
def mati(monkeypatch, hidup):
    monkeypatch.setenv("OSN_BANK_KALIMAT", "0")


@pytest.fixture()
def db(tmp_path):
    path = tmp_path / "variasi-sintetis.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        yield kon


def _nama_dalam(teks):
    return {n for n in NAMA_SEMUA if re.search(r"\b" + n + r"\b", teks)}


def _kunci_soal(soal):
    return (soal.template_id, soal.level, vk._varian(soal.template_id, soal.parameter))


def _pola_ke_regex(pola):
    bagian = [re.escape(lit) + ("(.+?)" if campo is not None else "") for lit, campo, _, _ in Formatter().parse(pola)]
    return re.compile("".join(bagian))


def _soal_dan_indeks(sampel, kunci):
    regex = [_pola_ke_regex(p) for p in vk.RANGKA[kunci]]
    for soal, out in sampel["keluaran"]:
        if out is None or _kunci_soal(soal) != kunci:
            continue
        cocok = [j for j, rx in enumerate(regex) if rx.fullmatch(out)]
        if cocok:
            return soal, cocok[0]
    raise AssertionError("tidak ada soal untuk rangka " + str(kunci))


def _rangka_rusak(kunci, indeks):
    pola = vk.RANGKA[kunci]
    return {**vk.RANGKA, kunci: tuple(p.replace("{K}", "beberapa") if i == indeks else p for i, p in enumerate(pola))}


def _bank(kon):
    return {t: [tuple(r) for r in kon.execute("SELECT * FROM " + t + " ORDER BY id")] for t in ("soal", "malrule")}


def test_sakelar_mati_membiarkan_teks_bawaan(sampel, mati):
    # Arrange: sampel dari fixture; sakelar OSN_BANK_KALIMAT=0
    # Act / Assert
    assert all(vk.untuk_snapshot_baru(soal) is None for soal in sampel["blueprint"])
    assert all(views.penyajian_dari_soal(soal).teks_soal == soal.teks for soal in sampel["blueprint"])


def test_hasil_mempertahankan_angka_dan_bentuk_kalimat(sampel):
    keluaran = [(s, out) for s, out in sampel["keluaran"] if out is not None]
    assert len(keluaran) > 1000
    for soal, out in keluaran:
        assert sorted(re.findall(r"\d+", out)) == sorted(re.findall(r"\d+", soal.teks)), soal.teks
        assert "{" not in out and "}" not in out, out
        assert "  " not in out, out
        # Umumnya '?'; baca_jam_awal berakhir '.' di teks bawaan, jadi ikuti akhiran asal.
        assert out[-1] == soal.teks[-1], out
        assert len(out) <= 500, out


def test_nama_boleh_tidak_muncul_di_kunci_pembahasan_malrule(sampel):
    for soal in sampel["blueprint"] + sampel["praktik"]:
        if (soal.template_id, soal.level) not in PASANGAN_NAMA:
            continue
        bagian = [soal.kunci, soal.pembahasan] + [
            isi for m in soal.malrule for isi in (m.id, m.jawaban, m.kode, m.alasan)
        ]
        assert not _nama_dalam(" ".join(bagian)), (soal.template_id, soal.level, soal.kunci)


def test_nama_hasil_berbeda_dan_gelar_sesuai_kumpulan(sampel):
    for _, out in sampel["keluaran"]:
        if out is None:
            continue
        pasangan = {(m.group(1) or "", m.group(2)) for m in POLA_NAMA_TES.finditer(out)}
        assert len({nama for _, nama in pasangan}) == len(pasangan), out
        for gelar, nama in pasangan:
            assert gelar != "Bu" or nama in vk.NAMA_IBU, out
            assert gelar != "Pak" or nama in vk.NAMA_BAPAK, out


def test_setiap_entri_boleh_dan_rangka_muncul_di_sampel(sampel):
    per_level = Counter((s.template_id, s.level) for s in sampel["blueprint"])
    per_kunci = Counter(_kunci_soal(s) for s in sampel["blueprint"])
    for tid, lv in PASANGAN_NAMA:
        assert per_level[(tid, lv)] > 0, (tid, lv)
    for kunci in vk.RANGKA:
        assert per_kunci[kunci] > 0, kunci


def test_setiap_templat_nama_boleh_menghasilkan_banyak_nama(sampel):
    nama_per_templat = {}
    for soal, out in sampel["keluaran"]:
        if soal.template_id in vk.NAMA_BOLEH:
            teks = out if out is not None else soal.teks
            nama_per_templat.setdefault(soal.template_id, set()).update(_nama_dalam(teks))
    for tid in vk.NAMA_BOLEH:
        assert len(nama_per_templat.get(tid, ())) >= AMBANG_NAMA, tid


def test_setiap_rangka_terjangkau_semua_indeks(sampel):
    # Pola yang dipilih = h % jumlah_rangka. Regex saja ambigu (placeholder bisa menelan kata
    # literal pola lain), jadi yang diuji: teks tampil cocok dengan pola indeks itu, dan semua
    # indeks terpilih minimal sekali.
    for kunci, pola in vk.RANGKA.items():
        regex = [_pola_ke_regex(p) for p in pola]
        terpilih = set()
        for soal, out in sampel["keluaran"]:
            if _kunci_soal(soal) != kunci:
                continue
            indeks = vk._indeks_hash(soal) % len(pola)
            teks = out if out is not None else soal.teks
            assert regex[indeks].fullmatch(teks), (kunci, indeks, teks)
            terpilih.add(indeks)
        assert terpilih == set(range(len(pola))), (kunci, terpilih)


def test_kerangka_unik_minimal_sejumlah_rangka(sampel):
    for kunci, pola in vk.RANGKA.items():
        kerangka = set()
        for soal, out in sampel["keluaran"]:
            if _kunci_soal(soal) == kunci:
                teks = out if out is not None else soal.teks
                kerangka.add(re.sub(r"\d+", "#", POLA_NAMA_TES.sub("N", teks)))
        assert len(kerangka) >= len(pola), kunci


def test_hasil_sama_lintas_proses_dan_panggilan(hidup):
    soal = replace(REGISTRI["pecahan_dari_jumlah_cerita"](pasangan=1, n=60, nama=0), level="P4")
    dalam = vk.untuk_snapshot_baru(soal)
    assert dalam is not None
    assert vk.untuk_snapshot_baru(soal) == dalam
    for seed in ("1", "2"):
        keluar = subprocess.run(
            [sys.executable, "-c", SKRIP_DETERMINISME], cwd=str(MESIN),
            env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True, text=True, timeout=120, check=True,
        )
        assert json.loads(keluar.stdout.strip().splitlines()[-1]) == dalam


def test_penyajian_dan_teks_kustom_tidak_diubah(hidup):
    soal = replace(REGISTRI["pecahan_jumlah_cerita"](nama=0, minuman=0, d=8, a=4, b=2), level="P4")
    assert vk.untuk_snapshot_baru(soal) is not None
    # Angkanya sama dengan asal, jadi hanya palang "teks bawaan" yang bisa menolaknya.
    teks_kustom = replace(soal, teks="Catatan guru: " + soal.teks)
    sudah_berpenyajian = replace(soal, penyajian=views.penyajian_dari_soal(soal))
    assert vk.untuk_snapshot_baru(teks_kustom) is None
    assert vk.untuk_snapshot_baru(sudah_berpenyajian) is None


def _opsi(kon, sesi_id):
    return [sorted(o.nilai for o in p.opsi) for p in daftar_pilihan(kon, sesi_id).values()]


def test_sesi_cek_lama_tetap_dan_sesi_baru_memakai_variasi(db, hidup, monkeypatch):
    # Arrange: satu anak sintetis, cek kelas 4 dengan seed yang sama sebelum dan sesudah sakelar hidup
    anak = database.tambah_siswa(db, "Fixture Variasi", "P4", pemilik="guru")
    monkeypatch.setenv("OSN_BANK_KALIMAT", "0")
    lama = cek_sesi_blueprint.buat_sesi(db, anak, 4, 11)
    baris_lama = [dict(b) for b in database.isi_sesi(db, lama)]
    opsi_lama = _opsi(db, lama)
    bank_awal = _bank(db)
    # Act
    monkeypatch.setenv("OSN_BANK_KALIMAT", "1")
    baru = cek_sesi_blueprint.buat_sesi(db, anak, 4, 11)
    baris_baru = [dict(b) for b in database.isi_sesi(db, baru)]
    # Assert: identitas matematis, kunci, bank, dan pilihan jawaban tidak berubah; hanya kalimat
    for kolom in ("soal_id", "fingerprint_matematis", "kunci", "parameter", "template_id"):
        assert [b[kolom] for b in baris_baru] == [b[kolom] for b in baris_lama], kolom
    assert _opsi(db, baru) == opsi_lama
    assert _bank(db) == bank_awal
    paket, _, level = cek_sesi_blueprint.paket_blueprint(4)
    bawaan = [s.teks for s in buat_lembar_pilihan(11, level=level, topik=paket).soal]
    teks_lama = [b["teks_soal"] for b in baris_lama if b["status_visual"] == "tanpa_visual"]
    assert set(teks_lama) <= set(bawaan)
    assert sum(x["teks_soal"] != y["teks_soal"] for x, y in zip(baris_lama, baris_baru)) >= 5
    # Sakelar mati lagi dan modul dikosongkan: kedua sesi dibaca persis seperti tersimpan
    monkeypatch.setenv("OSN_BANK_KALIMAT", "0")
    monkeypatch.setattr(vk, "RANGKA", {})
    monkeypatch.setattr(vk, "NAMA_BOLEH", {})
    assert [dict(b) for b in database.isi_sesi(db, lama)] == baris_lama
    assert [dict(b) for b in database.isi_sesi(db, baru)] == baris_baru
    assert _bank(db) == bank_awal


def test_produksi_tanpa_env_katalog_merender_pola_terpilih(tmp_path, monkeypatch):
    # Produksi: env versi tidak diset, jadi writer katalog = 2. Teks yang tampil (keluaran
    # variasi, atau teks asal bila keluaran None) harus cocok dengan pola indeks h % n.
    for nama in ("OSN_KATALOG_VERSI", "OSN_MATEMATIKA_VERSI", "OSN_TEORI_BILANGAN_VERSI"):
        monkeypatch.delenv(nama, raising=False)
    for nama, nilai in HIDUP.items():
        monkeypatch.setenv(nama, nilai)
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "sakelar-tidak-ada.db"))
    assert catalog_versions.versi_writer() == 2
    soal_kelas = [soal for kelas in (3, 4, 5, 6) for soal in _lembar_blueprint(kelas)]
    assert {s.parameter["versi_katalog"] for s in soal_kelas if "versi_katalog" in s.parameter} == {2}
    for soal in soal_kelas:
        kunci = _kunci_soal(soal)
        if kunci not in vk.RANGKA:
            continue
        pola = vk.RANGKA[kunci]
        assert REGISTRI[soal.template_id](**soal.parameter).teks == soal.teks, kunci
        keluaran = vk.untuk_snapshot_baru(soal)
        teks = soal.teks if keluaran is None else keluaran
        assert _pola_ke_regex(pola[vk._indeks_hash(soal) % len(pola)]).fullmatch(teks), (kunci, teks)


def test_palang_angka_menolak_rangka_yang_kehilangan_angka(sampel, hidup, monkeypatch):
    soal, indeks = _soal_dan_indeks(sampel, KUNCI_UJI)
    assert vk.untuk_snapshot_baru(soal) is not None
    monkeypatch.setattr(vk, "RANGKA", _rangka_rusak(KUNCI_UJI, indeks))
    assert vk.untuk_snapshot_baru(soal) is None


def test_tanpa_palang_angka_rangka_rusak_lolos_dan_angka_berubah(sampel, hidup, monkeypatch):
    soal, indeks = _soal_dan_indeks(sampel, KUNCI_UJI)
    monkeypatch.setattr(vk, "RANGKA", _rangka_rusak(KUNCI_UJI, indeks))
    monkeypatch.setattr(vk, "_angka_sama", lambda asal, hasil: True)
    hasil = vk.untuk_snapshot_baru(soal)
    assert hasil is not None
    assert sorted(re.findall(r"\d+", hasil)) != sorted(re.findall(r"\d+", soal.teks))
