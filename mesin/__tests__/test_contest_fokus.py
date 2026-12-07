"""Latihan Fokus: tabel tanda `lomba_sesi_fokus` (lazy), perakit `rakit_fokus`, pemilihan jenis, dan agregat."""
import dataclasses
import json

import pytest

import contest_anak as CA
import contest_contoh as CC
import contest_core as C
import contest_fokus as CF
import contest_fokus_mulai as FM
import contest_results as R
import contest_session as S
import contest_store as T
import contest_templates
import database

SEKARANG = 1_800_000_000
PG, ISIAN = C.JENIS_PG, C.JENIS_ISIAN


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "fokus.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


@pytest.fixture
def anak(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru")


@pytest.fixture
def anak_lain(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru")


def _sesi(kon, siswa_id, seed=1):
    return T.mulai_atau_lanjut(kon, siswa_id, SEKARANG, seed=seed).id


def test_tabel_fokus_belum_ada_dibaca_sebagai_kosong_tanpa_membuatnya(kon, anak):
    sesi_id = _sesi(kon, anak)
    assert CF.ada(kon) is False
    assert CF.sesi_fokus(kon, [sesi_id]) == frozenset()
    assert CF.ada(kon) is False                                  # pembacaan tidak menulis


def test_tandai_sesi_lalu_terbaca_sebagai_fokus(kon, anak):
    sesi_id = _sesi(kon, anak)
    CF.tandai(kon, sesi_id, SEKARANG)
    assert CF.ada(kon) is True
    assert CF.sesi_fokus(kon, [sesi_id]) == frozenset({sesi_id})


def test_sesi_biasa_tidak_ikut_terbaca_sebagai_fokus(kon, anak):
    fokus_id = _sesi(kon, anak, seed=1)
    CF.tandai(kon, fokus_id, SEKARANG)
    T.kumpulkan(kon, anak, fokus_id, SEKARANG + 10)
    biasa_id = T.mulai_atau_lanjut(kon, anak, SEKARANG + 20, seed=2).id
    assert CF.sesi_fokus(kon, [fokus_id, biasa_id]) == frozenset({fokus_id})


def test_hapus_siswa_membuang_tanda_semua_sesi_anak_itu_saja(kon, anak, anak_lain):
    sesi_anak = _sesi(kon, anak)
    CF.tandai(kon, sesi_anak, SEKARANG)
    sesi_lain = _sesi(kon, anak_lain)
    CF.tandai(kon, sesi_lain, SEKARANG)
    CF.hapus_siswa(kon, [anak])
    assert CF.sesi_fokus(kon, [sesi_anak]) == frozenset()
    assert CF.sesi_fokus(kon, [sesi_lain]) == frozenset({sesi_lain})


def test_hapus_siswa_tanpa_tabel_dilewati(kon, anak):
    CF.hapus_siswa(kon, [anak])                                   # tidak error, tidak membuat tabel
    assert CF.ada(kon) is False


def test_pasang_idempoten(kon):
    CF.pasang(kon)
    CF.pasang(kon)
    assert CF.ada(kon) is True


# --- perakit sesi Fokus (contest_session.rakit_fokus) -----------------------------------------



def _katalog_jenis(jenis, banyak, topik=None):
    kandidat = [t for t in contest_templates.katalog() if t.jenis == jenis and (topik is None or t.topik == topik)]
    return kandidat[:banyak]


def _tanda(sesi):
    return [C.tanda_tangan(b.soal) for b in sesi.butir]


def _periksa_sesi_sah(sesi, templates, jumlah=10):
    ids = {t.id for t in templates}
    assert len(sesi.butir) == jumlah
    assert [b.nomor for b in sesi.butir] == list(range(1, jumlah + 1))
    assert all(b.soal.template_id in ids for b in sesi.butir)
    assert len(set(_tanda(sesi))) == jumlah                     # tanda soal unik dalam sesi
    for b in sesi.butir:
        if b.soal.jenis == PG:
            assert len(b.pilihan) == 4 and b.pilihan[b.posisi_kunci] == b.soal.kunci
        else:
            assert b.pilihan == () and b.posisi_kunci == -1


def test_rakit_fokus_hanya_memakai_jenis_terpilih_dengan_sepuluh_soal_unik():
    pilihan = _katalog_jenis(PG, 3, topik="bilangan")
    assert len(pilihan) == 3
    sesi = S.rakit_fokus(7, pilihan, frozenset())
    _periksa_sesi_sah(sesi, pilihan)


def test_rakit_fokus_deterministik_untuk_seed_yang_sama():
    pilihan = _katalog_jenis(PG, 3, topik="bilangan")
    pertama = S.rakit_fokus(11, pilihan, frozenset())
    kedua = S.rakit_fokus(11, pilihan, frozenset())
    assert _tanda(pertama) == _tanda(kedua)
    assert [b.posisi_kunci for b in pertama.butir] == [b.posisi_kunci for b in kedua.butir]


def test_rakit_fokus_nol_pg_semua_isian_tanpa_pilihan():
    isian = _katalog_jenis(ISIAN, 3)
    assert isian, "katalog harus punya template isian"
    sesi = S.rakit_fokus(3, isian, frozenset())
    _periksa_sesi_sah(sesi, isian)
    assert all(b.soal.jenis == ISIAN for b in sesi.butir)


@pytest.mark.parametrize("ambil_jenis", [
    pytest.param(lambda: _katalog_jenis(PG, 1), id="satu-pg"),
    pytest.param(lambda: _katalog_jenis(PG, 2), id="dua-pg"),
    pytest.param(lambda: _katalog_jenis(ISIAN, 1), id="satu-isian"),
])
def test_rakit_fokus_kumpulan_kecil_menghasilkan_sesi_sah_atau_galat_terkendali(ambil_jenis):
    pilihan = ambil_jenis()
    try:
        sesi = S.rakit_fokus(5, pilihan, frozenset())
    except S.GagalMerakitSesi:
        return                                                  # domain kecil: galat terkendali, bukan error acak
    _periksa_sesi_sah(sesi, pilihan)


def test_rakit_fokus_tanpa_jenis_ditolak_dengan_galat_terkendali():
    with pytest.raises(S.GagalMerakitSesi):
        S.rakit_fokus(1, [], frozenset())


def test_rakit_fokus_menghindari_tanda_terlarang_bila_masih_mungkin():
    pilihan = _katalog_jenis(PG, 3, topik="bilangan")
    awal = S.rakit_fokus(21, pilihan, frozenset())
    terlarang = frozenset(_tanda(awal))
    sesi = S.rakit_fokus(22, pilihan, terlarang)
    _periksa_sesi_sah(sesi, pilihan)
    assert not terlarang & set(_tanda(sesi))


# --- Latihan Fokus lewat store, pemilihan jenis, dan agregat -----------------------------------

def _jawab_semua(kon, siswa_id, sesi_id, benar, sekarang):
    """Jawab semua soal sesi: benar semua atau salah semua."""
    for baris in kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                             (sesi_id,)).fetchall():
        if baris["jenis"] == ISIAN:
            jawaban = baris["kunci"] if benar else str(int(baris["kunci"]) + 1)
        else:
            huruf_benar = C.HURUF[json.loads(baris["pilihan_json"]).index(baris["kunci"])]
            jawaban = huruf_benar if benar else next(h for h in C.HURUF if h != huruf_benar)
        T.simpan_jawaban(kon, siswa_id, sesi_id, baris["nomor"], jawaban, sekarang)
    T.kumpulkan(kon, siswa_id, sesi_id, sekarang)


def _jenis_bilangan(banyak=3):
    return [t.id for t in contest_templates.katalog() if t.jenis == PG and t.topik == "bilangan"][:banyak]


def _template_di_sesi(kon, sesi_id):
    return {baris[0] for baris in kon.execute("SELECT template_id FROM lomba_soal WHERE sesi_id = ?", (sesi_id,))}


def test_mulai_fokus_membuat_sesi_latihan_bertanda_fokus_dengan_jenis_terpilih_saja(kon, anak):
    pilihan = _jenis_bilangan()
    sesi = FM.mulai(kon, anak, SEKARANG, pilihan, seed=5)
    assert sesi.mode == "latihan" and sesi.jumlah_soal == 10
    assert CF.sesi_fokus(kon, [sesi.id]) == frozenset({sesi.id})
    assert _template_di_sesi(kon, sesi.id) <= set(pilihan)


def test_mulai_fokus_di_event_yang_sama_melanjutkan_sesi_berjalan(kon, anak):
    pertama = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=5)
    lanjut = FM.mulai(kon, anak, SEKARANG + 5, _jenis_bilangan(), seed=9)
    assert lanjut.id == pertama.id
    assert CF.sesi_fokus(kon, [pertama.id]) == frozenset()


def test_mulai_fokus_tanpa_jenis_gagal_tanpa_sesi_baru(kon, anak):
    with pytest.raises(S.GagalMerakitSesi):
        FM.mulai(kon, anak, SEKARANG, [])
    assert kon.execute("SELECT COUNT(*) FROM lomba_sesi").fetchone()[0] == 0


def test_sesi_fokus_menghindari_soal_lima_sesi_terakhir(kon, anak):
    sebelumnya = []
    for urut in range(3):
        sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG + urut * 1000, seed=10 + urut)
        sebelumnya.append(sesi.id)
        _jawab_semua(kon, anak, sesi.id, benar=False, sekarang=SEKARANG + urut * 1000 + 300)
    fokus = FM.mulai(kon, anak, SEKARANG + 5000, _jenis_bilangan(), seed=77)
    tanda_fokus = {r[0] for r in kon.execute("SELECT tanda_tangan FROM lomba_soal WHERE sesi_id = ?", (fokus.id,))}
    tanda_sebelumnya = {r[0] for sid in sebelumnya
                        for r in kon.execute("SELECT tanda_tangan FROM lomba_soal WHERE sesi_id = ?", (sid,))}
    assert not (tanda_fokus & tanda_sebelumnya)


def test_sesi_fokus_tidak_memuat_tanda_contoh_orang_tua_hari_ini(kon, anak):
    pilihan = _jenis_bilangan()
    hari = CC.hari_contoh(SEKARANG)
    contoh = {CC.tanda_contoh(t, anak, hari) for t in pilihan} - {None}
    fokus = FM.mulai(kon, anak, SEKARANG, pilihan, seed=5)
    tanda_fokus = {r[0] for r in kon.execute("SELECT tanda_tangan FROM lomba_soal WHERE sesi_id = ?", (fokus.id,))}
    assert contoh and not (tanda_fokus & contoh)


def _tanda_sesi(kon, sesi_id):
    return [(r[0], r[1]) for r in kon.execute(
        "SELECT template_id, tanda_tangan FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor", (sesi_id,))]


def test_larangan_contoh_benar_benar_mengubah_rakitan_saat_contoh_bertabrakan(kon, anak, anak_lain, monkeypatch):
    # Anak lain tanpa riwayat, seed sama: rakitan tanpa larangan apa pun. Contoh dipaksa sama dengan soal rakitan itu,
    # jadi bila larangan contoh hilang, sesi Fokus anak ini akan memuat soal yang sama persis dengan contoh orang tua.
    pilihan = _jenis_bilangan()
    acuan = FM.mulai(kon, anak_lain, SEKARANG, pilihan, seed=5)
    dicari = {t.id: t for t in contest_templates.katalog()}
    rakitan = S.rakit_fokus(5, [dicari[i] for i in pilihan], frozenset())
    assert [C.tanda_tangan(b.soal) for b in rakitan.butir] == [tanda for _, tanda in _tanda_sesi(kon, acuan.id)]
    tabrak = {}
    for butir in rakitan.butir:
        tabrak.setdefault(butir.soal.template_id, butir.soal)
    monkeypatch.setattr(CC, "contoh_anak", lambda kon_, siswa_id, template_ids, sekarang: dict(tabrak))
    fokus = FM.mulai(kon, anak, SEKARANG, pilihan, seed=5)
    tanda_fokus = {tanda for _, tanda in _tanda_sesi(kon, fokus.id)}
    assert tabrak and not (tanda_fokus & {C.tanda_tangan(soal) for soal in tabrak.values()})


def test_jenis_untuk_fokus_tanpa_riwayat_kosong(kon, anak):
    assert R.jenis_untuk_fokus(kon, anak, SEKARANG) == ()


def test_jenis_untuk_fokus_mengambil_jenis_sering_salah_dan_memotong_lima(kon, anak):
    T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=3)
    sesi = kon.execute("SELECT id FROM lomba_sesi WHERE siswa_id = ?", (anak,)).fetchone()[0]
    _jawab_semua(kon, anak, sesi, benar=False, sekarang=SEKARANG + 300)
    pilihan = R.jenis_untuk_fokus(kon, anak, SEKARANG + 99999)
    assert 3 <= len(pilihan) <= 5 and len(set(pilihan)) == len(pilihan)


def test_jenis_untuk_fokus_kurang_dari_tiga_jenis_tidak_tersedia(kon, anak, monkeypatch):
    T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=3)
    sesi = kon.execute("SELECT id FROM lomba_sesi WHERE siswa_id = ?", (anak,)).fetchone()[0]
    _jawab_semua(kon, anak, sesi, benar=False, sekarang=SEKARANG + 300)
    monkeypatch.setattr(CF, "MIN_JENIS_FOKUS", 99)
    assert R.jenis_untuk_fokus(kon, anak, SEKARANG + 99999) == ()


def test_progres_dan_terbaik_mengecualikan_sesi_fokus(kon, anak):
    latihan1 = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1)
    _jawab_semua(kon, anak, latihan1.id, benar=False, sekarang=SEKARANG + 300)
    fokus = FM.mulai(kon, anak, SEKARANG + 1000, _jenis_bilangan(), seed=2)
    _jawab_semua(kon, anak, fokus.id, benar=True, sekarang=SEKARANG + 1300)
    p = R.progres(kon, anak, SEKARANG + 99999)
    assert p.jumlah == 2
    assert p.terbaik == 0 and p.rata_rata == 0.0
    assert [s.fokus for s in p.sesi] == [False, True]


def test_banding_dan_nilai_terbaik_mengabaikan_fokus_tetapi_target_menghitungnya(kon, anak):
    latihan1 = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1)
    _jawab_semua(kon, anak, latihan1.id, benar=True, sekarang=SEKARANG + 300)
    fokus = FM.mulai(kon, anak, SEKARANG + 1000, _jenis_bilangan(), seed=2)
    _jawab_semua(kon, anak, fokus.id, benar=True, sekarang=SEKARANG + 1300)
    latihan2 = T.mulai_atau_lanjut(kon, anak, SEKARANG + 2000, seed=3)
    _jawab_semua(kon, anak, latihan2.id, benar=True, sekarang=SEKARANG + 2300)
    nilai_latihan = T.hasil_ringkas(kon, anak, latihan1.id, SEKARANG + 99999).nilai
    assert CA.nilai_sebelumnya(kon, anak, latihan2.id, SEKARANG + 99999) == nilai_latihan
    assert CA.nilai_sebelumnya(kon, anak, fokus.id, SEKARANG + 99999) is None
    assert CA.sesi_terbaik(kon, anak, latihan2.id, SEKARANG + 99999) is True
    assert CA.sesi_terbaik(kon, anak, fokus.id, SEKARANG + 99999) is False
    kini = SEKARANG + 2300                                   # masih hari WIB yang sama dengan ketiga sesi
    assert CA._selesai_hari_ini(CA.sesi_sah(kon, anak, kini), kini) == 3


def test_sesi_fokus_bernilai_tertinggi_tidak_membuat_latihan_biasa_kehilangan_status_terbaik(kon, anak):
    latihan1 = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1)
    _jawab_semua(kon, anak, latihan1.id, benar=False, sekarang=SEKARANG + 300)
    fokus = FM.mulai(kon, anak, SEKARANG + 1000, _jenis_bilangan(), seed=2)
    _jawab_semua(kon, anak, fokus.id, benar=True, sekarang=SEKARANG + 1300)

    assert CA.sesi_terbaik(kon, anak, latihan1.id, SEKARANG + 99999) is True
    assert CA.sesi_terbaik(kon, anak, fokus.id, SEKARANG + 99999) is False


def test_tanda_tersimpan_memuat_sesi_berjalan_anak_itu_saja(kon, anak, anak_lain):
    berjalan = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=4)
    lain = T.mulai_atau_lanjut(kon, anak_lain, SEKARANG, seed=8)
    milik = {tanda for _, tanda in _tanda_sesi(kon, berjalan.id)}
    jenis = {template_id for template_id, _ in _tanda_sesi(kon, berjalan.id)}
    hanya_lain = {tanda for template_id, tanda in _tanda_sesi(kon, lain.id) if template_id in jenis} - milik
    tersimpan = CC.tanda_tersimpan(kon, anak, jenis)
    assert tersimpan == milik
    assert not hanya_lain & tersimpan
    assert CC.tanda_tersimpan(kon, anak, []) == frozenset()


def test_contoh_anak_tidak_pernah_sama_dengan_soal_tersimpan(kon, anak):
    sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=4)
    milik = _tanda_sesi(kon, sesi.id)
    contoh = CC.contoh_anak(kon, anak, [template_id for template_id, _ in milik], SEKARANG)
    tanda_contoh = {C.tanda_tangan(soal) for soal in contoh.values() if soal is not None}
    assert not tanda_contoh & {tanda for _, tanda in milik}


def test_contoh_anak_menghindari_soal_sesi_berjalan_saat_bertabrakan(kon, anak, monkeypatch):
    # Percobaan pertama contoh dipaksa sama persis (tanda tangan) dengan soal di sesi anak yang masih berjalan.
    sesi = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=4)
    template_id, tanda = _tanda_sesi(kon, sesi.id)[0]
    parameter = tanda.split("|", 1)[1]
    asli, panggilan = C.buat_soal, []

    def buat_palsu(template, rng):
        soal = asli(template, rng)
        panggilan.append(template.id)
        if template.id == template_id and panggilan.count(template_id) == 1:
            return dataclasses.replace(soal, parameter=parameter)
        return soal

    monkeypatch.setattr(C, "buat_soal", buat_palsu)
    contoh = CC.contoh_anak(kon, anak, [template_id], SEKARANG)[template_id]
    assert panggilan.count(template_id) >= 2                       # tabrakan pertama memang terjadi
    assert contoh is not None and C.tanda_tangan(contoh) != tanda


def test_tanda_fokus_gagal_membatalkan_sesi_dan_soalnya(kon, anak, monkeypatch):
    def gagal(*_a, **_k):
        raise RuntimeError("tanda gagal")

    monkeypatch.setattr(CF, "tandai", gagal)
    with pytest.raises(RuntimeError):
        FM.mulai(kon, anak, SEKARANG, _jenis_bilangan(), seed=5)
    assert kon.execute("SELECT COUNT(*) FROM lomba_sesi").fetchone()[0] == 0
    assert kon.execute("SELECT COUNT(*) FROM lomba_soal").fetchone()[0] == 0


def test_sesi_pemenang_balapan_tidak_diberi_tanda_fokus(kon, anak, monkeypatch):
    biasa = T.mulai_atau_lanjut(kon, anak, SEKARANG, seed=1)
    monkeypatch.setattr(T, "_berjalan", lambda *_a: None)      # pemeriksaan awal tidak melihat sesi berjalan
    monkeypatch.setattr(T, "_finalkan_habis", lambda *_a: None)
    # Insert kalah balapan: _simpan_sesi_baru mengembalikan sesi pemenang (sesi biasa yang sudah berjalan).
    monkeypatch.setattr(T, "_simpan_sesi_baru", lambda kon_, *_a, **_k: T.ambil_sesi(kon_, anak, biasa.id, SEKARANG))
    hasil = FM.mulai(kon, anak, SEKARANG + 1, _jenis_bilangan(), seed=9)
    assert hasil.id == biasa.id
    assert CF.sesi_fokus(kon, [biasa.id]) == frozenset()
