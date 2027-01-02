"""Pembagian recovery menjaga cakupan penuh tanpa xdist satu runner."""

import importlib.util
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest


SKRIP = Path(__file__).resolve().parents[2] / "scripts/pytest_shard.py"
SPEK = importlib.util.spec_from_file_location("pytest_shard", SKRIP)
assert SPEK is not None
pytest_shard = importlib.util.module_from_spec(SPEK)
assert SPEK.loader is not None
SPEK.loader.exec_module(pytest_shard)

# Anchor koleksi snapshot immutable yang diuji/dibangun CI, bukan jumlah kandidat.
# Recovery baru harus diukur dan direview sebelum dimasukkan; tidak ada fallback.
JUMLAH_RECOVERY = {
    "33e241c18024190f41ebca1986e35af26c0397fd": 9851,
    "0ee93109f7950fb6fd86ae93fb63ffbd69bcb10c": 10635,
    "e38e2e150c514c54db5470820561e69654c699bf": 10851,
    "175d8fb2d340c0c56d2f0ace5b6a1145792b8097": 11344,
    "e206563468afb805af9612711f3c4d0f9ec81539": 11425,
    "4c88dc956b33ae6246b6f7b15f54e87e6c8f172a": 11708,
    "781fbcd0aad62a02b311be8b585802cce230b7c1": 11866,
    "6a18cc745b79d31aa6112270732fbbb5a63cbc27": 12312,
    # Koleksi source exact identik artifact kandidat CI36375996743.
    "d973bf8dc329374fc24e928a87f56e7a088ac623": 12481,
    # Koleksi arsip exact identik artifact kandidat CI36399916977 (hash nodeid).
    "e03fbd0c782b309705f0e5d6297b1d47ae4e0f54": 12564,
    # Koleksi registrasi: manifest kandidat CI36498678456 == collect-only arsip
    # (set nodeid identik lintas 3.9.6/3.12), dihitung saat pin baseline baru.
    "adc441959bb08fdbb43ffc8ad3309a6eb01b2fbf": 12663,
    # Koleksi penutupan tagihan: collect-only arsip dc79c82 (2026-09-29).
    "dc79c82d0546602cdd354244eea872f27a03dc95": 12686,
    # Koleksi exact baseline registrasi kosong 634e077, 2026-09-29.
    "634e077830938dbd3ae20d17e5ac019004e97fc2": 12727,
    # Koleksi exact baseline dukungan 6621f46, 2026-09-30.
    "6621f46c2d1d155c9e607441608407a244d185e0": 12837,
    # Koleksi exact baseline soft launch db492ef, 2026-10-01.
    "db492efa96a46626c3c5d599e82f47a02e4f34c6": 12856,
    # Baseline soft launch clock membekukan tanggal fixture; koleksi tetap exact.
    "1f056352075578d01caad4d80de382b04aef028f": 12856,
    # Collect-only arsip exact fondasi sensor, 18 Oktober 2026 (tanpa menjalankan suite).
    "ff0857fc674aa31d475007812c92ada22fcdaf5a": 13109,
    # Recovery sensor dengan fixture gate lengkap; koleksi exact 18 Oktober 2026.
    "b76c15a5c2b464c17d6343324bfdfa978818bfc2": 13110,
    # Collect-only arsip exact receipt persetujuan, 18 Oktober 2026.
    "caa19b256ea81f48a167104d04168071db7eafcf": 13126,
    "c71038bb3b8ceedf10e469eb94766aed7c4c8472": 13126,
    # Koleksi WAL: collect-only arsip 9c924d9 (sebelum pin recovery WAL).
    "9c924d97be4e2d1dc252195f10e54e6e08aa1c9e": 20037,
    # Koleksi recovery WAL dengan pin 9c924d9 (bf5de20); ukur ulang saat pin.
    "bf5de20bf247abd5fddf9a6c8b9f077c57b8ba33": 20042,
    # Koleksi recovery cetakan AI 4cef3ab (kode C2+C3, kontrak 660fe23);
    # collect-only arsip exact 20.512 nodeid di Python 3.9, 21 Nov 2026.
    "4cef3abcc545764ddb8b60b545cb8a4900322837": 20512,
    # Koleksi recovery matematika-awal e94244d (kode 40d57aa, kontrak 4b20d8c);
    # collect-only arsip exact 26.123 nodeid di Python 3.9, 22 Nov 2026.
    "e94244d43a016b263e081f96efaabd2c713015e5": 26123,
    # Koleksi recovery matematika-awal a8c587e (68c68d9 + perbaikan lembar P6/pancingan);
    # collect-only arsip exact 26.123 nodeid di Python 3.9, 22 Nov 2026.
    "a8c587e1d3c209a113c0e4a9546ba73c1d235dc4": 26123,
    # Koleksi recovery lomba-penugasan 1206bc9 (47bfc46 tabel lomba_penugasan + kontrak 47a7cd9): collect-only
    # arsip exact 26.438 nodeid di Python 3.9, 22 Nov 2026.
    "1206bc95f0aa1f074393e01e0955e0f6d364fe90": 26438,
    # Koleksi recovery lomba-simulasi 3bd368e (43935bd skema/store Simulasi + kontrak bf0b139): collect-only
    # arsip exact 26.509 nodeid di Python 3.9, 22 Nov 2026.
    "3bd368e6b5edc4741e15b1e7a3720e8b7a0fd390": 26509,
    # Koleksi recovery akun-anak 7ab483c (1d7c104 F0-F3 akun anak + kontrak d177f0e): collect-only
    # arsip exact 27.023 nodeid di Python 3.9, 23 Nov 2026.
    "7ab483cdd0daff2a85a4384d07a545853615614c": 27023,
    # Koleksi recovery latihan-harian c1bf719 (0c17f2c F4/F5/F6 + kontrak 3cf1062): collect-only
    # arsip exact 27.526 nodeid di Python 3.9, 23 Nov 2026.
    "c1bf7191d8fd4c1c46a5cfc0574f1d3bbd5b1f38": 27526,
    # Koleksi recovery lomba-tanggal 3cf536c (c1bf719 + berkas kontrak tanggal/nama lomba + kontrak 464074b): collect-only
    # arsip exact 27.556 nodeid di Python 3.9, 23 Nov 2026.
    "3cf536c9da6fee9e86a25beee1c22f42f57f5e78": 27556,
    # Koleksi recovery peta-purna 6613e5d (87d6ff4 + kontrak peta_laporan/purna_* + kontrak 7206a9f): collect-only
    # arsip exact 27.849 nodeid di Python 3.9, 24 Nov 2026.
    "6613e5d72404b421b84b41f1387e9aa6d39df378": 27849,
    # Koleksi recovery kelas-paket 85bbd52 (6613e5d + lapisan data kelas_* + kontrak fec2fd5): collect-only
    # arsip exact 27.849 nodeid di Python 3.9, 24 Nov 2026 (tanpa tes baru di pohon recovery).
    "85bbd528264b221148d522d958bcb31bb66ce907": 27849,
    # Koleksi recovery jadwal 6142611 (85bbd52 + lapisan data jadwal_* + kontrak 9443dac): tanpa tes baru di pohon
    # recovery, jadi jumlah sama dengan 85bbd52. Diverifikasi ulang oleh test_pytest_shard (collect-only arsip exact).
    "6142611adbc79a2a659e9adb764211856494f2ce": 27849,
    # Koleksi recovery jadwal-2 36eb20d (6142611 + jadwal_store perpanjangan byte-identik dengan main 17bd0b6 + kontrak 50a32be):
    # tanpa tes baru di pohon recovery, jumlah sama dengan 6142611. Diverifikasi ulang oleh test_pytest_shard.
    "36eb20d9ded0e2ef460b6ce8b6d7a0cf541e97e9": 27849,
    # Koleksi recovery jadwal-3 37307ed (36eb20d + jadwal_store tutup/bentrok/versi byte-identik dengan main a005c85 + kontrak 1bd09a6):
    # tanpa tes baru di pohon recovery, jumlah sama dengan 36eb20d. Diverifikasi ulang oleh test_pytest_shard.
    "37307ed58f93d766f90225d1075169b1b91b867e": 27849,
    # Koleksi recovery harga d91a1c5 (37307ed + lapisan data harga/kelas byte-identik dengan main + kontrak 9d20466):
    # tanpa tes baru di pohon recovery, jumlah sama dengan 37307ed. Diverifikasi ulang oleh test_pytest_shard (collect-only arsip exact).
    "d91a1c50e8a3458c17a35635542307bd43aaa5a0": 27849,
    # Koleksi recovery tagihan c1778a0 (d91a1c5 + lapisan data tagihan_*/kelas_* byte-identik dengan main 9630f0f + kontrak 352c666):
    # tanpa tes baru di pohon recovery, jumlah sama dengan d91a1c5. Berkas yang ditambah semuanya mesin/*.py non-tes.
    "c1778a006ec3deb055d259b3e1a38f7ce867bad5": 27849,
    # Koleksi recovery harga-harian c576780 (c1778a0 + enam berkas lapisan data harga Latihan Harian byte-identik dengan
    # branch dasar-lengkap-sakelar d49f9092 + kontrak a4343fe): tanpa tes baru di pohon recovery. DIUKUR collect-only 30 Nov 2026: 27849.
    "c576780f071740c09f9e933e01f9ffcc8a21eef5": 27849,
    "ff6acb158985f78ef0287ec18fb045d273921bdc": 13507,
    "c228749faef8acf29b7d6895173ead6aa5bc9e66": 13572,
    # Arsip exact reader katalog; nodeid identik empat manifest CI39596225447
    # lintas Python3.9/3.12, SHA256 himpunan 83c2010d… (21 Oktober 2026).
    "542dcd94132c4b91bca78004643c8eb2c82686d7": 13859,
    # Reader pilot katalog; collect-only arsip identik CI39609036312 empat shard.
    "edd323c4822347f6d584bb0f311e76cac4962e40": 13896,
    # Baseline recovery P1/P2 writer1 (mode persiapan, 1 Nov 2026): collect-only arsip
    # 15.083 nodeid unik, sama dengan koleksi shard CI kandidat 9b0c3df/d799d3a.
    "39fcfa7c5558444f014fd88a6d562847b4d132cc": 15083,
    # Recovery G3 (39fcfa7 + schema laporan_ortu, writer1, 4 Nov 2026): collect-only arsip exact, 15.106 nodeid unik.
    "cb3c5f537dc8ce39638bf28d937095351ae3a341": 15106,
    # Recovery lembaga (cb3c5f5 + schema/store lembaga, writer1, 6 Nov 2026): collect-only exact, 15.132 nodeid unik.
    # Recovery dasar-lengkap (c58390a = 57817a5 + writer katalog1/teori1, pembaca
    # empat jenis baru; kandidat aktivasi 2f7136e, 6 Nov 2026):
    # collect-only exact 15.708 di Python 3.9.
    "c58390a691d12392d3f701e71c318dfd3156729f": 15708,
    # Recovery store telepon (c58390a + assistant_store tanpa _TELEPON, 10 Nov 2026;
    # kontrak store sama dengan kandidat 3184e0f): collect-only exact 15.708 di Python 3.9.
    "f935c7a73c3bfe61369db362029043d8d61dba08": 15708,
    # Recovery store telepon 461c2bc (f935c7a + pin mandiri di pohon recovery): collect-only exact 15.708 di Python 3.9.
    "461c2bc14fa6d54916e700569e950eb70bf2ee6a": 15708,
    # Recovery diagnostik 6a5f0ec (461c2bc + database.buat_sesi_diagnostik, pin 6f02dbf,
    # kontrak dd3e0fce sama dengan kandidat 15 Nov 2026): collect-only exact 15.708 di Python 3.9.
    "6a5f0ecb73fc1cade989393deea055308358f1cc": 15708,
    # Recovery transfer 7bab118 (baseline 74a18f2 = 5b8e1d3 + schema_transfer/hook/rekening, pin mandiri,
    # 19 Nov 2026; kontrak sama dengan kandidat): collect-only exact 17.007 di Python 3.9.
    "7bab1189e2edbe75c918d7e29d22523125dab925": 17007,
    "68a262c0a7391c8e95f409cf704703de4b90cea9": 15132,
    # Recovery pasca-DROP tahap C recovery-p10-final (rc-migrasi 946aacd7 + skema-rilis 5ecec1cb + main 0cc6e844 + fixture
    # 955181c4, tanpa p8-pensiun dan skrip; kontrak 59392417 identik dengan kandidat b4e72ce4): collect-only arsip exact
    # 36675 nodeid di Python 3.9, 3 Des 2026.
    "770cdd08dfa28e3557e7e55c2ed4764f7aa2ca72": 36675,
    # 36285 nodeid di Python 3.9, 3 Des 2026, koleksi 0 error (recovery-p10-final + hapus modul Pendamping yatim + fix(test) impor).
    "34d10661da953fab70cddb5f2d292eacee7ce4ff": 36285,
    # 36438 nodeid di Python 3.9, 3 Des 2026, koleksi 0 error (93b21f35 + T4f-1 + guard guru_aktif lembaga; kontrak aa9b01ff).
    "14cb82a29b02e4a6de77878975b14be640725a84": 36438,
    # 36816 nodeid di Python 3.9, 3 Des 2026, koleksi 0 error (904e654c + cherry-pick 9a82c74e akun tak terbaca 503; kontrak c91a4d80).
    "0ea360c4bf20fd24b2ed698660486877c523662f": 36816,
    "fdc22e8da9dc5b3066f8e826363ea0a3502680ce": 37272,
    "6006dcd3146f335fd7e9959c0b5d936a3faf9d13": 37294,
    "8ff6e73291078039048a1633eff1d0182c914ca0": 37294,
    # 37570 nodeid di Python 3.9, 5 Des 2026, koleksi 0 error (0f57404d + K3 tahap 1/2 + lapisan data main; kontrak 1bc7c03d).
    "faeb8f5b3911474e2feddf385df4c0337cd84dea": 37570,
    # 38904 nodeid di Python 3.9, 13 Des 2026, koleksi 0 error (4fd844cc live + lapisan data lomba 5 pilihan main; kontrak 5bff514b).
    "29b1f8791eca97720e89e65322a49132c5c43c2b": 38904,
    # 42526 nodeid di Python 3.9, 14 Des 2026, koleksi 0 error (rilis gabungan lomba live 44c1c0e2; kontrak 5bff514b).
    "44c1c0e2183b714aba927516f1e1acca1e182444": 42526,
    # 42646 nodeid di Python 3.9, 16 Des 2026, koleksi 0 error (recovery Lomba berbayar c38618ff; kontrak d634fe2d).
    "c38618ffd3fbeb7c886d272c7eab8fe4fb1c87a6": 42646,
    # 45657 nodeid di Python 3.9, 24 Des 2026, koleksi 0 error (a5052a0c + lapisan data akun orang tua; kontrak 1b0ef828).
    "ea13bc8fca955f8f247183e97f1a34a5a098348b": 45657,
    # 46097 nodeid di Python 3.9, 24 Des 2026, koleksi 0 error (rilis akun orang tua live; kontrak 1b0ef828).
    "c18430fe9bbb6e74779f8ae4e5178b828dd20d53": 46097,
    # 46118 nodeid di Python 3.9, 2 Jan 2027, koleksi 0 error (c18430fe + perbaikan nama login; kontrak 0895dd2c).
    "cc7893a3689e1fce2138286b8438513593c6c02c": 46118,
}


class ItemPalsu:
    def __init__(self, nodeid):
        self.nodeid = nodeid


class HookPalsu:
    def __init__(self):
        self.dilewati = []

    def pytest_deselected(self, items):
        self.dilewati.extend(items)


class ConfigPalsu:
    def __init__(self):
        self.hook = HookPalsu()


def test_vector_blake2b_tetap_dan_1_based():
    assert pytest_shard.shard_untuk_nodeid(
        "mesin/__tests__/test_a.py::test_x", 4
    ) == 1
    assert pytest_shard.shard_untuk_nodeid(
        "mesin/__tests__/test_generator.py::test_kasus[0]", 4
    ) == 4
    assert pytest_shard.shard_untuk_nodeid(
        "mesin/__tests__/test_generator.py::test_kasus[1]", 4
    ) == 4


def test_pemetaan_stabil_walau_urutan_collection_berubah():
    nodeids = [
        f"mesin/__tests__/test_area_{nomor}.py::test_kasus[{varian}]"
        for nomor in range(80)
        for varian in range(40)
    ]
    awal = pytest_shard.petakan_nodeid(nodeids, 4)
    acak = list(nodeids)
    random.Random(20260915).shuffle(acak)
    assert pytest_shard.petakan_nodeid(acak, 4) == awal
    muatan = [sum(nilai == shard for nilai in awal.values()) for shard in range(1, 5)]
    assert set(awal.values()) == {1, 2, 3, 4}
    assert max(muatan) <= min(muatan) * 1.15


def test_koleksi_recovery_pinned_stabil_dan_seluruh_shard_exact_once(tmp_path):
    """Buktikan helper terhadap nodeid snapshot yang benar-benar dibangun."""
    akar = Path(__file__).resolve().parents[2]
    workflow = (akar / ".github/workflows/deploy.yml").read_text()
    cocok = re.search(r"^  RECOVERY_SHA: ([0-9a-f]{40})$", workflow, re.M)
    assert cocok is not None
    recovery = cocok.group(1)
    assert recovery in JUMLAH_RECOVERY, "Ukur dan tinjau anchor koleksi recovery baru."
    arsip = tmp_path / "recovery.tar"
    with arsip.open("wb") as keluaran:
        subprocess.run(
            ["git", "-C", str(akar), "archive", recovery],
            stdout=keluaran, check=True,
        )
    salinan = tmp_path / "recovery"
    salinan.mkdir()
    subprocess.run(["tar", "-xf", str(arsip), "-C", str(salinan)], check=True)
    lingkungan = os.environ.copy()
    lingkungan.pop("PYTEST_ADDOPTS", None)
    lingkungan.pop("PYTEST_PLUGINS", None)
    lingkungan["TMPDIR"] = str(tmp_path)
    hasil = subprocess.run(
        [sys.executable, "-m", "pytest", "mesin/__tests__/", "--collect-only", "-q",
         "-p", "no:cacheprovider"],
        cwd=salinan, env=lingkungan, capture_output=True, text=True, check=True, timeout=180,
    )
    nodeids = [baris for baris in hasil.stdout.splitlines() if "::" in baris]
    assert len(nodeids) == JUMLAH_RECOVERY[recovery]
    assert len(nodeids) == len(set(nodeids))
    tujuan = pytest_shard.petakan_nodeid(nodeids, 4)
    acak = list(reversed(nodeids))
    assert pytest_shard.petakan_nodeid(acak, 4) == tujuan
    shard = [{nodeid for nodeid, nomor in tujuan.items() if nomor == n} for n in range(1, 5)]
    assert all(shard)
    assert sum(map(len, shard)) == len(nodeids)
    assert set().union(*shard) == set(nodeids)
    assert all(shard[a].isdisjoint(shard[b]) for a in range(4) for b in range(a + 1, 4))


def test_plugin_memilih_union_disjoint_dan_melaporkan_deselected():
    nodeids = [f"mesin/__tests__/test_{nomor}.py::test_x" for nomor in range(40)]
    semua = set()
    for shard in range(1, 5):
        items = [ItemPalsu(nodeid) for nodeid in nodeids]
        config = ConfigPalsu()
        plugin = pytest_shard.PemilihShard(shard, 4)
        plugin.pytest_collection_modifyitems(config, items)
        dipilih = {item.nodeid for item in items}
        dilewati = {item.nodeid for item in config.hook.dilewati}
        assert dipilih.isdisjoint(semua)
        assert dipilih | dilewati == set(nodeids)
        assert plugin.terpilih == len(dipilih)
        semua.update(dipilih)
    assert semua == set(nodeids)


def test_koleksi_kandidat_nyata_identik_lintas_hashseed(tmp_path):
    """Setiap runner harus mengoleksi himpunan kandidat yang sama."""
    akar = Path(__file__).resolve().parents[2]
    acuan = None
    for seed in ("17", "9281"):
        lingkungan = os.environ.copy()
        lingkungan.pop("PYTEST_ADDOPTS", None)
        lingkungan.pop("PYTEST_PLUGINS", None)
        lingkungan.update(PYTHONHASHSEED=seed, TMPDIR=str(tmp_path))
        hasil = subprocess.run(
            [sys.executable, "-m", "pytest", "mesin/__tests__/", "--collect-only",
             "-q", "-W", "error", "-p", "no:cacheprovider"],
            cwd=akar, env=lingkungan, capture_output=True, text=True, timeout=180,
        )
        assert hasil.returncode == 0, hasil.stdout + hasil.stderr
        nodeids = sorted(baris for baris in hasil.stdout.splitlines() if "::" in baris)
        assert len(nodeids) >= 9910
        assert len(nodeids) == len(set(nodeids))
        if acuan is None:
            acuan = nodeids
        assert nodeids == acuan
        partisi = [
            {nodeid for nodeid in nodeids if pytest_shard.shard_untuk_nodeid(nodeid, 4) == n}
            for n in range(1, 5)
        ]
        assert all(partisi)
        assert sum(map(len, partisi)) == len(nodeids)
        assert set().union(*partisi) == set(nodeids)
        assert all(partisi[a].isdisjoint(partisi[b]) for a in range(4) for b in range(a + 1, 4))


@pytest.mark.parametrize(
    "argv",
    [
        ["--shard", "0", "--total", "4", "--", "tests"],
        ["--shard", "5", "--total", "4", "--", "tests"],
        ["--shard", "1", "--total", "0", "--", "tests"],
        ["--shard", "1", "--total", "4"],
        ["--shard", "1", "--total", "4", "--manifest", "sintetis.json", "--", "tests"],
        ["--shard", "1", "--total", "4", "--manifest", "sintetis.json",
         "--revision", "", "--", "tests"],
        ["--shard", "1", "--total", "4", "--manifest", "sintetis.json",
         "--revision", " ", "--", "tests"],
    ],
)
def test_argumen_tidak_aman_ditolak(argv):
    with pytest.raises(SystemExit):
        pytest_shard.parse_argumen(argv)


@pytest.mark.parametrize("opsi", [[], ["--manifest", "sintetis.json", "--revision", "a" * 40]])
def test_parse_argumen_mempertahankan_tuple_recovery(opsi):
    assert pytest_shard.parse_argumen(
        ["--shard", "2", "--total", "4"] + opsi + ["--", "tests", "-q"]
    ) == (2, 4, ["tests", "-q"])


def test_pemanggilan_recovery_tanpa_manifest_tidak_memasang_pencatat(monkeypatch):
    def jalankan(argumen, plugins):
        assert argumen == ["tests", "-q"]
        assert len(plugins) == 1
        assert type(plugins[0]) is pytest_shard.PemilihShard
        assert plugins[0].shard == 2
        assert plugins[0].total == 4
        return 5

    monkeypatch.setattr(pytest_shard.pytest, "main", jalankan)
    assert pytest_shard.main(["--shard", "2", "--total", "4", "--", "tests", "-q"]) == 5
