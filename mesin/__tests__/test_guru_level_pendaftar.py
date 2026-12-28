"""Anak pendaftar (tingkat kosong) di "Buat sesi" guru dan saringan Topik form Buat tugas (Pemilik 28 Des 2026).

Data sintetis. Saringan topik hanya kenyamanan layar; penolakan server diuji di test_guru_tugas_kelas_sekolah.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import guru_panel_v2_browser as br
import learning_cycle_http
import topics
from cek_http_kit import AKUN_A, AKUN_B, jumlah, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from harian_mutasi_kit import uji_mutasi
from test_guru_anak_v2 import _jalur, berkas_ekstra, dunia, v2_hidup  # noqa: F401
from test_guru_diagnosis_v2 import _baris_sesi, _isian, _kirim, _sesi_terbaru, _token_tab
from test_guru_tugas_kelas_sekolah import KINI, SALIN_TES, _pendaftar, _tingkat_mentah
from test_guru_tugas_penilaian_v2 import jadwal  # noqa: F401

JALUR_SESI = "/guru/anak/%d/sesi"
NODE = shutil.which("node")
TES = Path(__file__).name


@pytest.fixture(autouse=True)
def laju_lega(monkeypatch):
    monkeypatch.setattr(learning_cycle_http, "_riwayat", {})


@pytest.mark.parametrize("jenis", ["diagnostik", "campuran", "cepat"])
@pytest.mark.parametrize("kelas, geser, level", [(1, "sesuai", "P1"), (2, "sesuai", "P2"), (5, "sesuai", "P5"),
                                                (5, "naik", "P6")])
def test_buat_sesi_memakai_kelas_sekolah(server, dunia, jenis, kelas, geser, level):
    _pendaftar(server, dunia.beta, kelas)
    topik = "bilangan-dasar" if kelas < 3 else "pola-bilangan"
    isian = _isian(_token_tab(server, dunia.beta), jenis=jenis, topik=topik, level=geser)

    kode, _, _ = _kirim(server, JALUR_SESI % dunia.beta, AKUN_A, isian)

    assert kode == 303
    assert _baris_sesi(server, _sesi_terbaru(server, dunia.beta))["level"] == level
    assert _tingkat_mentah(server, dunia.beta) == ""


def test_form_sesi_menampilkan_kelas_sekolah(server, dunia):
    _pendaftar(server, dunia.beta, 2)
    isi = server.minta(_jalur(dunia.beta) + "?tab=diagnosis&buat=1", auth=AKUN_A)[1]
    assert re.search(r'value="sesuai" selected>Kelas 2 \(sesuai ', isi)


def test_buat_sesi_guru_lain_404_dan_kelas_kosong_400_tanpa_efek(server, dunia):
    _pendaftar(server, dunia.beta, None)
    token, sebelum = _token_tab(server, dunia.beta), jumlah(server, "sesi")
    assert _kirim(server, JALUR_SESI % dunia.beta, AKUN_A, _isian(token))[0] == 400
    _pendaftar(server, dunia.beta, 2)
    assert _kirim(server, JALUR_SESI % dunia.beta, AKUN_B, _isian(token))[0] == 404
    assert jumlah(server, "sesi") == sebelum


def test_form_tugas_membawa_level_dan_skrip_ber_csp(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _pendaftar(server, jadwal["beta"], 2)
    _, isi, hdr = minta_mentah(server, "/guru/tugas-penilaian?tab=buat", AKUN_A)
    assert re.search(r'data-tingkat="P2" value="privat:%s"' % jadwal["ord_beta"], isi)
    assert re.search(r'data-tingkat="" value="kelompok:', isi)
    pasangan = re.findall(r'<option data-level="([^"]*)" value="([^"]+)"', isi)
    assert pasangan
    for level, topik in pasangan:
        assert level.split() == list(topics.ambil(topik).komposisi)
    assert br.SKRIP_TOPIK_LEVEL in isi
    assert "'sha256-%s'" % br.HASH_TOPIK_LEVEL in hdr.get("Content-Security-Policy", "")


HARNESS = r"""
const kasus = JSON.parse(process.argv[1]);
function el(a) { return Object.assign({l: [], getAttribute(k) { return k in this.a ? this.a[k] : null; },
  addEventListener(t, f) { this.l.push(f); }, dispatchEvent() { this.l.forEach((f) => f()); }}, a); }
const untuk = el({a: {}, options: [el({a: {'data-tingkat': kasus.tingkat}})], selectedIndex: 0});
const radio = [-1, 0, 1].map((g) => el({a: {'data-geser': String(g)}, checked: g === 0}));
const topik = el({a: {'data-urutan-level': 'P1 P2 P3 P4 P5 P6'}, value: 'pecahan', options: [
  el({value: 'pecahan', a: {'data-level': 'P3 P4'}}), el({value: 'dasar', a: {'data-level': 'P1 P2'}})]});
topik.form = {querySelector: (s) => s.startsWith('select') ? untuk : radio.find((r) => r.checked),
  querySelectorAll: () => radio};
let ubah = 0; topik.addEventListener('change', () => { ubah += 1; });
global.document = {querySelector: () => topik}; global.Event = class {};
(0, eval)(kasus.skrip);
radio.forEach((r, i) => { r.checked = i === kasus.geser + 1; }); radio[0].dispatchEvent();
console.log(JSON.stringify({nilai: topik.value, ubah, tampil: topik.options.filter((o) => !o.disabled && !o.hidden).map((o) => o.value)}));
"""


@pytest.mark.skipif(NODE is None, reason="node tidak ada")
@pytest.mark.parametrize("tingkat, geser, nilai, tampil", [
    ("P2", 0, "dasar", ["dasar"]), ("P2", 1, "pecahan", ["pecahan"]), ("P4", 0, "pecahan", ["pecahan"]),
    ("P1", -1, "dasar", ["pecahan", "dasar"]), ("", 0, "pecahan", ["pecahan", "dasar"])])
def test_skrip_menyaring_topik(tingkat, geser, nilai, tampil):
    kasus = json.dumps({"skrip": br.SKRIP_TOPIK_LEVEL, "tingkat": tingkat, "geser": geser})
    proses = subprocess.run([NODE, "-e", HARNESS, kasus], capture_output=True, text=True, timeout=30, check=False)
    assert proses.returncode == 0, proses.stderr
    hasil = json.loads(proses.stdout)
    assert (hasil["nilai"], hasil["tampil"]) == (nilai, tampil)
    assert (hasil["ubah"] > 0) == (tingkat in ("P1", "P2"))


def test_mutasi_buat_sesi_tanpa_kelas_sekolah(tmp_path):
    uji_mutasi(tmp_path, "guru_diagnosis_baca.py",
               [("return tingkat_soal.efektif(kon, siswa_id) or \"\"",
                 "return kon.execute(\"SELECT tingkat FROM siswa WHERE id=?\", (siswa_id,)).fetchone()[0]")],
               TES, "buat_sesi_memakai", SALIN_TES)
