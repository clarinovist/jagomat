"""Konfirmasi "Selesai & kumpulkan" Latihan Lomba di sandbox Node (stub DOM dan confirm); dilewati bila Node tidak ada.

Skrip hanya bertanya sebelum kirim. Server tetap menerima kumpul walau skrip tidak berjalan.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_browser as B  # noqa: E402

HARNESS = r"""
const vm = require('node:vm');
const berkas = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const pesanConfirm = [];
let dicegah = false;
let penangan = null;
const tombol = {
  getAttribute: function (nama) { return nama === 'data-kosong' ? String(berkas.kosong) : null; },
  addEventListener: function (jenis, fungsi) { if (jenis === 'click') { penangan = fungsi; } },
};
const isian = berkas.isian ? {
  value: berkas.isian.value,
  getAttribute: function (nama) { return nama === 'data-tersimpan' ? berkas.isian.tersimpan : null; },
} : null;
const kotak = {
  document: {
    querySelectorAll: function () { return [tombol]; },
    getElementById: function (id) { return id === 'isi-jawaban' ? isian : null; },
  },
  window: { confirm: function (pesan) { pesanConfirm.push(pesan); return berkas.jawab; } },
};
vm.createContext(kotak);
vm.runInContext(berkas.skrip, kotak);
if (penangan) {
  penangan.call(tombol, { preventDefault: function () { dicegah = true; } });
}
console.log(JSON.stringify({ pesan: pesanConfirm, dicegah: dicegah }));
"""


def _jalankan(tmp_path, *, kosong, isian=None, jawab=True):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node tidak tersedia; gate browser wajib sebelum rilis.")
    masukan = tmp_path / "masukan.json"
    harness = tmp_path / "harness.js"
    masukan.write_text(json.dumps({"skrip": B.SKRIP_KUMPUL, "kosong": kosong, "isian": isian, "jawab": jawab}))
    harness.write_text(HARNESS)
    keluaran = subprocess.run([node, str(harness), str(masukan)], capture_output=True, text=True, timeout=20, check=True)
    return json.loads(keluaran.stdout)


@pytest.mark.parametrize("kosong,pesan", [
    (3, "Masih ada 3 soal kosong. Yakin mau dikumpulkan sekarang?"),
    (0, "Semua soal sudah kamu jawab. Yakin mau dikumpulkan sekarang?"),
], ids=["ada-kosong", "semua-terisi"])
def test_konfirmasi_menyebut_jumlah_soal_kosong_persis(tmp_path, kosong, pesan):
    hasil = _jalankan(tmp_path, kosong=kosong)

    assert hasil["pesan"] == [pesan]


def test_isian_angka_sah_yang_belum_tersimpan_dihitung_terisi(tmp_path):
    hasil = _jalankan(tmp_path, kosong=3, isian={"value": " 1 2 ", "tersimpan": "0"})

    assert hasil["pesan"] == ["Masih ada 2 soal kosong. Yakin mau dikumpulkan sekarang?"]


@pytest.mark.parametrize("isian", [
    {"value": "1a", "tersimpan": "0"},
    {"value": "12", "tersimpan": "1"},
    {"value": "", "tersimpan": "0"},
], ids=["tidak-sah", "sudah-tersimpan", "kosong"])
def test_isian_tidak_sah_atau_sudah_tersimpan_tidak_mengurangi_jumlah_kosong(tmp_path, isian):
    hasil = _jalankan(tmp_path, kosong=3, isian=isian)

    assert hasil["pesan"] == ["Masih ada 3 soal kosong. Yakin mau dikumpulkan sekarang?"]


def test_batal_di_konfirmasi_mencegah_kirim(tmp_path):
    hasil = _jalankan(tmp_path, kosong=2, jawab=False)

    assert hasil["dicegah"] is True


def test_setuju_di_konfirmasi_membiarkan_kirim_berjalan(tmp_path):
    hasil = _jalankan(tmp_path, kosong=2, jawab=True)

    assert hasil["dicegah"] is False
