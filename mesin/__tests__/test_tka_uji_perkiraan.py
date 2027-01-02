"""Alat kunci dan banding perkiraan nilai TKA: data sintetis saja."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import tka_uji_perkiraan as U  # noqa: E402

SEBELUM = date(2027, 4, 1)


def _csv(folder, nama, kepala, baris):
    path = folder / nama
    path.write_text("\n".join([kepala] + [",".join(map(str, b)) for b in baris]) + "\n", encoding="utf-8")
    return path


def _terkunci(tmp_path, jumlah=200):
    return U.kunci(_csv(tmp_path, "p.csv", "kode,benar,tryout", [("k%d" % i, 30 + i % 40, 3) for i in range(jumlah)]),
                   SEBELUM)


def _nilai_dekat(terkunci, geser=0.0):
    return [(p["kode"], p["tengah"] + geser) for p in terkunci["perkiraan"]]


def test_lolos_bila_dekat_dan_cukup_anak(tmp_path):
    terkunci = _terkunci(tmp_path)
    hasil = U.banding(terkunci, _csv(tmp_path, "n.csv", "kode,nilai", _nilai_dekat(terkunci)))
    assert hasil["lolos"] and hasil["anak"] == 200 and hasil["meleset"] == 0


def test_kurang_dari_200_anak_tidak_lolos(tmp_path):
    terkunci = _terkunci(tmp_path, 199)
    hasil = U.banding(terkunci, _csv(tmp_path, "n.csv", "kode,nilai", _nilai_dekat(terkunci)))
    assert not hasil["cukup_anak"] and not hasil["lolos"]


def test_meleset_lebih_dari_9_tidak_lolos(tmp_path):
    terkunci = _terkunci(tmp_path)
    hasil = U.banding(terkunci, _csv(tmp_path, "n.csv", "kode,nilai", _nilai_dekat(terkunci, 9.5)))
    assert hasil["meleset"] > U.MELESET_MAKS and not hasil["lolos"]


def test_kalah_dari_nilai_mentah_tidak_lolos(tmp_path):
    terkunci = _terkunci(tmp_path)
    nilai = [(p["kode"], p["mentah"]) for p in terkunci["perkiraan"]]
    hasil = U.banding(terkunci, _csv(tmp_path, "n.csv", "kode,nilai", nilai))
    assert hasil["meleset_mentah"] < hasil["meleset"] <= U.MELESET_MAKS and not hasil["lolos"]


def test_menolak_kunci_yang_diubah(tmp_path):
    terkunci = json.loads(json.dumps(_terkunci(tmp_path)))
    diubah = {**terkunci, "perkiraan": [{**terkunci["perkiraan"][0], "tengah": 99}] + terkunci["perkiraan"][1:]}
    with pytest.raises(U.DataTidakSah, match="berubah"):
        U.banding(diubah, _csv(tmp_path, "n.csv", "kode,nilai", _nilai_dekat(terkunci)))


def test_menolak_mengunci_setelah_ujian_mulai(tmp_path):
    path = _csv(tmp_path, "p.csv", "kode,benar,tryout", [("a", 10, 1)])
    with pytest.raises(U.DataTidakSah, match="sebelum"):
        U.kunci(path, U.HARI_UJIAN_PERTAMA)


@pytest.mark.parametrize("baris", [("a", 31, 1), ("a", -1, 1), ("a", 5, 4), ("a", "x", 1)])
def test_menolak_angka_di_luar_batas(tmp_path, baris):
    with pytest.raises(U.DataTidakSah):
        U.kunci(_csv(tmp_path, "p.csv", "kode,benar,tryout", [baris]), SEBELUM)


def test_menolak_kolom_nama_anak(tmp_path):
    with pytest.raises(U.DataTidakSah, match="kolom"):
        U.kunci(_csv(tmp_path, "p.csv", "kode,nama,benar,tryout", [("a", "x", 10, 1)]), SEBELUM)
