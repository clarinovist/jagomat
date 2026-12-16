"""Belajar jenis soal: perakit lima soal, larangan tanda tangan (soal tersimpan, contoh), periksa jawaban, dan tabel Sudah.

Data sepenuhnya sintetis (DB sementara). Tidak ada sesi lomba dibuat oleh Belajar; sesi di sini hanya dibuat tes untuk
membuktikan bahwa soal tersimpan anak (berjalan maupun selesai) tidak pernah sama dengan soal Belajar.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_bank  # noqa: E402
import contest_belajar as B  # noqa: E402
import contest_belajar_selesai as BS  # noqa: E402
import contest_contoh as CC  # noqa: E402
import contest_core as C  # noqa: E402
import contest_results  # noqa: E402
import contest_store as T  # noqa: E402
import contest_templates  # noqa: E402
import database  # noqa: E402

SEKARANG = 1_800_000_000
HARI = CC.hari_contoh(SEKARANG)
POOL_L1 = contest_bank.pool(C.BANK_LEVEL_1)
POOL_SASMO = contest_templates.katalog("sasmo_p2")
PG_TEMPLATE = next(t for t in POOL_L1 if t.jenis == C.JENIS_PG)
ISIAN_TEMPLATE = next(t for t in POOL_L1 if t.jenis == C.JENIS_ISIAN)


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "belajar.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


@pytest.fixture
def anak(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")


def _tanda(butir):
    return tuple(C.tanda_tangan(b.soal) for b in butir)


def _samakan_baris_dengan(kon, sesi_id, nomor, soal):
    """Ubah satu soal tersimpan supaya identik (template + parameter + tanda tangan) dengan `soal`."""
    kon.execute("UPDATE lomba_soal SET template_id = ?, parameter = ?, tanda_tangan = ? WHERE sesi_id = ? AND nomor = ?",
                (soal.template_id, soal.parameter, C.tanda_tangan(soal), sesi_id, nomor))


@pytest.mark.parametrize("template", POOL_L1 + POOL_SASMO, ids=lambda t: t.id)
def test_rakit_putaran_memberi_lima_soal_berbeda_dan_deterministik(template):
    pertama = B.rakit_putaran(template, 7, HARI, 0, frozenset())
    kedua = B.rakit_putaran(template, 7, HARI, 0, frozenset())
    assert pertama is not None and [b.nomor for b in pertama] == [1, 2, 3, 4, 5]
    assert len(set(_tanda(pertama))) == B.JUMLAH_SOAL
    assert pertama == kedua                                          # seed SHA-256, bukan hash(): sama tiap panggilan


@pytest.mark.parametrize("template", POOL_L1 + POOL_SASMO, ids=lambda t: t.id)
def test_putaran_berikutnya_memberi_soal_baru(template):
    lama = B.rakit_putaran(template, 7, HARI, 0, frozenset())
    baru = B.rakit_putaran(template, 7, HARI, 1, frozenset())
    assert set(_tanda(lama)) != set(_tanda(baru))


def test_anak_dan_hari_berbeda_memakai_seed_berbeda():
    template = PG_TEMPLATE
    dasar = B.rakit_putaran(template, 7, HARI, 0, frozenset())
    assert _tanda(B.rakit_putaran(template, 8, HARI, 0, frozenset())) != _tanda(dasar)
    assert _tanda(B.rakit_putaran(template, 7, HARI + 86_400, 0, frozenset())) != _tanda(dasar)


@pytest.mark.parametrize("template", POOL_L1 + POOL_SASMO, ids=lambda t: t.id)
def test_soal_dengan_tanda_tangan_terlarang_tidak_pernah_dipakai(template):
    awal = B.rakit_putaran(template, 7, HARI, 0, frozenset())
    terlarang = frozenset(_tanda(awal))
    baru = B.rakit_putaran(template, 7, HARI, 0, terlarang)
    assert baru is not None
    assert not terlarang & set(_tanda(baru))


def test_semua_percobaan_bertabrakan_memberi_none_bukan_galat(monkeypatch):
    monkeypatch.setattr(B, "MAKS_PERCOBAAN", 1)
    awal = B.rakit_putaran(PG_TEMPLATE, 7, HARI, 0, frozenset())
    assert B.rakit_putaran(PG_TEMPLATE, 7, HARI, 0, frozenset(_tanda(awal))) is None


def test_label_kesalahan_pengecoh_dikosongkan_di_semua_soal_belajar():
    for template in (t for t in POOL_L1 + POOL_SASMO if t.jenis == C.JENIS_PG):
        for butir in B.rakit_putaran(template, 7, HARI, 0, frozenset()):
            assert all(p.kesalahan == "" for p in butir.soal.pengecoh), template.id
            assert butir.huruf_kunci == C.huruf_pilihan(len(butir.pilihan))[butir.pilihan.index(butir.soal.kunci)]


def test_svg_soal_pilihan_dan_contoh_tanpa_atribut_data_yang_membuka_jawaban(kon, anak):
    ada_data = 0
    for template in POOL_L1 + POOL_SASMO:
        butir = B.rakit_putaran(template, anak, HARI, 0, frozenset())
        contoh = B.siapkan_jenis(kon, anak, template, HARI).contoh
        gambar = [b.soal.svg for b in butir] + [g for b in butir for g in b.gambar_pilihan]
        gambar += [b.soal.kunci_svg for b in butir] + [contoh.svg, contoh.kunci_svg]
        gambar += [p.svg for b in butir for p in b.soal.pengecoh]
        ada_data += sum(1 for g in gambar if g and "<svg" in g)
        assert not any(" data-" in g for g in gambar), template.id
    assert ada_data > 0                                                   # ada gambar yang benar-benar diperiksa


@pytest.mark.parametrize("sesi_selesai", [False, True])
def test_siapkan_jenis_menghindari_semua_soal_tersimpan_berjalan_maupun_selesai(kon, anak, sesi_selesai):
    template = PG_TEMPLATE
    sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=11)
    if sesi_selesai:
        T.kumpulkan(kon, anak, sesi.id, SEKARANG + 1)
    status = kon.execute("SELECT status FROM lomba_sesi WHERE id = ?", (sesi.id,)).fetchone()[0]
    assert (status != "berjalan") is sesi_selesai
    bentrok = B.rakit_putaran(template, anak, HARI, 0, frozenset())[0].soal       # soal Belajar nomor 1 percobaan awal
    _samakan_baris_dengan(kon, sesi.id, 1, bentrok)
    siap = B.siapkan_jenis(kon, anak, template, HARI)
    assert C.tanda_tangan(bentrok) in siap.larangan
    soal = B.rakit_putaran(template, anak, HARI, 0, siap.larangan)
    assert C.tanda_tangan(bentrok) not in _tanda(soal)


def test_siapkan_jenis_tanpa_soal_tersimpan_anak_lain_tidak_ikut_dilarang(kon, anak):
    lain = database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")
    sesi = T.mulai_atau_lanjut(kon, lain, SEKARANG, seed=12)
    bentrok = B.rakit_putaran(PG_TEMPLATE, anak, HARI, 0, frozenset())[0].soal
    _samakan_baris_dengan(kon, sesi.id, 1, bentrok)
    assert C.tanda_tangan(bentrok) not in B.siapkan_jenis(kon, anak, PG_TEMPLATE, HARI).larangan


@pytest.mark.parametrize("template", POOL_L1 + POOL_SASMO, ids=lambda t: t.id)
def test_contoh_tidak_sama_dengan_soal_putaran_dan_dengan_soal_tersimpan(kon, anak, template):
    siap = B.siapkan_jenis(kon, anak, template, HARI)
    assert siap.contoh is not None
    soal = B.rakit_putaran(template, anak, HARI, 0, siap.larangan)
    assert C.tanda_tangan(siap.contoh) not in _tanda(soal)
    asli = CC.contoh_soal(template.id, anak, HARI, CC.tanda_tersimpan(kon, anak, [template.id]))
    assert C.tanda_tangan(siap.contoh) == C.tanda_tangan(asli) and siap.contoh.kunci == asli.kunci


def test_contoh_menghindari_soal_tersimpan_anak(kon, anak):
    sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=13)
    contoh_awal = CC.contoh_soal(PG_TEMPLATE.id, anak, HARI)
    _samakan_baris_dengan(kon, sesi.id, 1, contoh_awal)
    siap = B.siapkan_jenis(kon, anak, PG_TEMPLATE, HARI)
    assert siap.contoh is not None and C.tanda_tangan(siap.contoh) != C.tanda_tangan(contoh_awal)


def test_siapkan_jenis_tidak_menulis_ke_tabel_sesi_lomba(kon, anak):
    B.siapkan_jenis(kon, anak, PG_TEMPLATE, HARI)
    B.rakit_putaran(PG_TEMPLATE, anak, HARI, 0, frozenset())
    assert kon.execute("SELECT COUNT(*) FROM lomba_sesi").fetchone()[0] == 0
    assert kon.execute("SELECT COUNT(*) FROM lomba_soal").fetchone()[0] == 0


def _pg():
    return B.rakit_putaran(PG_TEMPLATE, 7, HARI, 0, frozenset())[0]


def _isian():
    return B.rakit_putaran(ISIAN_TEMPLATE, 7, HARI, 0, frozenset())[0]


def test_periksa_pg_menilai_huruf_lewat_teks_pilihan():
    butir = _pg()
    semua = C.huruf_pilihan(len(butir.pilihan))
    for huruf in semua:
        assert B.periksa(butir, huruf) == B.Penilaian(True, huruf == butir.huruf_kunci)
    assert B.periksa(butir, butir.huruf_kunci.lower()).benar is True
    assert B.periksa(butir, "Z") == B.Penilaian(False)
    assert B.periksa(butir, "") == B.Penilaian(False)
    assert B.periksa(butir, butir.soal.kunci) == B.Penilaian(False)        # teks kunci bukan huruf: tidak sah


def test_periksa_isian_menilai_angka_dan_menolak_bentuk_salah():
    butir = _isian()
    kunci = int(butir.soal.kunci)
    assert B.periksa(butir, str(kunci)) == B.Penilaian(True, True)
    assert B.periksa(butir, str(kunci + 1)) == B.Penilaian(True, False)
    assert B.periksa(butir, " ".join(str(kunci))) == B.Penilaian(True, True)  # "1 2 3" dibaca "123"
    for buruk in ("", "abc", "12a", "-5", "1234567", "1,5"):
        assert B.periksa(butir, buruk) == B.Penilaian(False), buruk


def test_nama_jenis_membuang_awalan_sasmo_dan_memakai_label_guru_selain_itu():
    sasmo = POOL_SASMO[0]
    assert not B.nama_jenis(sasmo.id).startswith("SASMO P")
    assert B.nama_jenis(sasmo.id) and B.nama_jenis(PG_TEMPLATE.id)
    assert B.nama_jenis(sasmo.id) != contest_results.label_jenis(sasmo.id)   # nama ramah anak, bukan label Guru mentah


@pytest.mark.parametrize("bank", [C.BANK_LEVEL_1, C.BANK_LEVEL_2, contest_bank.BANK_OSN_K, contest_bank.BANK_OSN_P])
def test_bank_lomba_lama_dan_osn_memakai_nama_ramah_anak(bank):
    import contest_belajar_nama
    for template in contest_bank.pool(bank):
        nama = B.nama_jenis(template.id)
        assert nama == contest_belajar_nama.NAMA_ANAK_LAIN[template.id], template.id
        assert len(nama) <= 24 and "/" not in nama and "OSN" not in nama, template.id


def test_tanpa_nama_ramah_anak_kembali_ke_label_guru(monkeypatch):
    import contest_belajar_nama
    monkeypatch.setattr(contest_belajar_nama, "NAMA_ANAK_LAIN", {})
    assert B.nama_jenis(PG_TEMPLATE.id) == contest_results.label_jenis(PG_TEMPLATE.id)


def test_nama_khusus_anak_menimpa_label(monkeypatch):
    monkeypatch.setitem(B.NAMA_KHUSUS_ANAK, PG_TEMPLATE.id, "Nama Anak")
    assert B.nama_jenis(PG_TEMPLATE.id) == "Nama Anak"


def test_urut_jenis_topik_lalu_tingkat_dan_stabil():
    urut = B.urut_jenis(POOL_L1)
    assert len(urut) == len(POOL_L1) and {t.id for t in urut} == {t.id for t in POOL_L1}
    indeks = {topik: i for i, topik in enumerate(C.SEMUA_TOPIK)}
    kunci = [(indeks[t.topik], t.tingkat) for t in urut]
    assert kunci == sorted(kunci)
    assert B.urut_jenis(tuple(reversed(POOL_L1))) == urut


def test_tabel_sudah_dibaca_kosong_tanpa_membuatnya(kon, anak):
    assert BS.ada(kon) is False
    assert BS.sudah(kon, anak, "paket") == frozenset()
    assert BS.ada(kon) is False                                        # membaca tidak menulis


def test_tandai_idempoten_dan_per_anak_per_event(kon, anak):
    lain = database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")
    BS.tandai(kon, anak, "ev1", "bil_a", SEKARANG)
    BS.tandai(kon, anak, "ev1", "bil_a", SEKARANG + 99)
    BS.tandai(kon, anak, "ev1", "bil_b", SEKARANG)
    assert BS.sudah(kon, anak, "ev1") == frozenset({"bil_a", "bil_b"})
    assert BS.sudah(kon, anak, "ev2") == frozenset() and BS.sudah(kon, lain, "ev1") == frozenset()
    assert kon.execute("SELECT selesai_epoch FROM lomba_belajar_selesai WHERE template_id = 'bil_a'").fetchone()[0] == SEKARANG


def test_hapus_siswa_hanya_membuang_baris_anak_target(kon, anak):
    lain = database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")
    BS.tandai(kon, anak, "ev1", "bil_a", SEKARANG)
    BS.tandai(kon, lain, "ev1", "bil_a", SEKARANG)
    BS.hapus_siswa(kon, [anak])
    assert BS.sudah(kon, anak, "ev1") == frozenset() and BS.sudah(kon, lain, "ev1") == frozenset({"bil_a"})


def test_hapus_siswa_tanpa_tabel_dilewati(kon, anak):
    BS.hapus_siswa(kon, [anak])
    assert BS.ada(kon) is False


def test_sakelar_terdaftar_di_bawah_induk_lomba_setelah_bantu_ai():
    import admin_sakelar_pages as A
    import pengaturan_les as PL
    belajar = dict((id_area, daftar) for id_area, _j, daftar in A.AREA)["belajar"]
    assert belajar.index(B.KUNCI_SAKELAR) == belajar.index("ortu_bantu_ai_aktif") + 1
    assert A.INDUK[B.KUNCI_SAKELAR] == "OSN_LOMBA"
    assert PL.DEFINISI[B.KUNCI_SAKELAR][:2] == (PL.BOOL, False)


@pytest.mark.parametrize("kelas", [2, 3, 4, 5, 6])
def test_setiap_jenis_sasmo_punya_nama_ramah_anak_tanpa_awalan_guru(kelas):
    pool = contest_templates.katalog("sasmo_p%d" % kelas)
    nama = [B.nama_jenis(template.id) for template in pool]
    assert len(set(nama)) == len(pool)                            # unik, supaya daftar tidak membingungkan
    for template, teks in zip(pool, nama):
        assert teks == B.NAMA_ANAK_SASMO[template.id.split("_", 2)[2]], template.id
        assert "SASMO" not in teks and "/" not in teks and len(teks) <= 24, teks


def test_jenis_tanpa_nama_ramah_memakai_label_guru_tanpa_awalan_sasmo(monkeypatch):
    template = POOL_SASMO[0]
    monkeypatch.setattr(B, "NAMA_ANAK_SASMO", {})
    assert B.nama_jenis(template.id) == contest_results.label_jenis(template.id).split(": ", 1)[1]
