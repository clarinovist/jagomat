"""Lencana permanen dan layar Paket selesai (Ruang Anak les 1d). Data sintetis, DB temp."""
from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import pytest

import database
import domain_clock
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp
import lencana_anak
import lencana_les
import paket_belajar_gate
import perjalanan_les_kartu as pk
import pesanan_alur
import reports
import student_http
import students
import tugas_anak_baca as tab
from http_test_kit import SANDI_MURID, ServerUji

ORDER = "kor_" + "1" * 32
ORDER_LAMA = "kor_" + "2" * 32
AKUN = "akun_" + "b" * 32
GURU = "akun_" + "a" * 32
KINI = "2026-12-31T00:00:00"
TENGGAT = "2026-12-10T08:00:00"   # = 10 Des 15.00 WIB
CARA = students.PILIHAN_CARA[0][0]


@pytest.fixture(autouse=True)
def berkas_sintetis(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setattr(domain_clock, "hari_wib", lambda: date(2026, 12, 31))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _titik(ke, *, hadir="hadir", mulai=None, sudah=True, menit=90):
    return {"ke": ke, "mulai": mulai or f"2026-12-{ke + 1:02d}T09:00:00", "menit": menit, "sudah_mulai": sudah,
            "hadir": hadir, "topik": None}


def _delapan(ubah=None):
    ubah = ubah or {}
    return [_titik(k, **ubah.get(k, {})) for k in range(1, 9)]


def _tugas(selesai=True, dikirim="2026-12-10 14:59:00", tenggat=TENGGAT, ref=ORDER + ":3", bintang=2):
    return {"selesai": selesai, "dikirim": dikirim if selesai else None, "tenggat_waktu": tenggat,
            "pertemuan_ref": ref, "bintang": bintang if selesai else 0}


# --- aturan murni ---------------------------------------------------------------------------------

def test_waktu_kirim_wib_dinormalkan_ke_utc_sebelum_dibanding_tenggat():
    # Perbandingan teks mentah "2026-12-10 15:01:00" < "2026-12-10T08:00:00" (spasi < T) akan salah menyebut tepat.
    assert lencana_les.tepat_waktu(_tugas(dikirim="2026-12-10 14:59:00")) is True
    assert lencana_les.tepat_waktu(_tugas(dikirim="2026-12-10 15:01:00")) is False
    assert lencana_les.tepat_waktu(_tugas(selesai=False)) is None
    assert lencana_les.tepat_waktu(_tugas(tenggat=None)) is None


def test_paket_selesai_butuh_pertemuan_ke_delapan_dan_sudah_berakhir():
    assert lencana_les.paket_selesai(_delapan(), KINI)
    assert not lencana_les.paket_selesai(_delapan()[:7], KINI)
    assert not lencana_les.paket_selesai(_delapan({8: {"sudah": False}}), KINI)
    # pertemuan 8 mulai 9 Des 09.00 UTC, 90 menit: baru berakhir 10.30 UTC.
    assert not lencana_les.paket_selesai(_delapan(), "2026-12-09T10:29:00")
    assert lencana_les.paket_selesai(_delapan(), "2026-12-09T10:30:00")
    assert not lencana_les.paket_selesai([], KINI)


def test_lencana_materi_hanya_semua_terkirim_dan_minimal_80_persen():
    tugas = [
        {"topik": "a", "label": "A", "selesai": True, "benar": 4, "jumlah": 5},
        {"topik": "a", "label": "A", "selesai": True, "benar": 4, "jumlah": 5},
        {"topik": "b", "label": "B", "selesai": True, "benar": 3, "jumlah": 5},
        {"topik": "c", "label": "C", "selesai": False, "benar": 0, "jumlah": 5},
        {"topik": "c", "label": "C", "selesai": True, "benar": 5, "jumlah": 5},
    ]
    assert lencana_les.lencana_materi(tugas) == [{"kode": "a", "label": "A", "benar": 8, "total": 10}]
    assert lencana_les.lencana_materi([]) == []


def test_lencana_rajin_dan_tepat_waktu():
    nilai = lencana_les.nilai_paket(_delapan(), [_tugas(), _tugas(ref=ORDER + ":4")], KINI)
    assert nilai["lencana"] == ["rajin", "tepat_waktu"] and nilai["bintang"] == 4
    absen = lencana_les.nilai_paket(_delapan({2: {"hadir": "izin"}}), [_tugas()], KINI)
    assert absen["lencana"] == ["tepat_waktu"]
    telat = lencana_les.nilai_paket(_delapan(), [_tugas(dikirim="2026-12-10 16:00:00")], KINI)
    assert telat["lencana"] == ["rajin"]
    belum_kirim = lencana_les.nilai_paket(_delapan(), [_tugas(), _tugas(selesai=False)], KINI)
    assert belum_kirim["lencana"] == []
    berjalan = lencana_les.nilai_paket(_delapan({8: {"sudah": False}}), [_tugas()], KINI)
    assert berjalan["lencana"] == [] and berjalan["rajin_mungkin"] and berjalan["sisa_rajin"] == 1


def test_beruntun_tepat_dihitung_dari_kiriman_terbaru():
    daftar = [_tugas(dikirim="2026-12-10 14:00:00"), _tugas(dikirim="2026-12-09 16:00:00", tenggat="2026-12-09T08:00:00"),
              _tugas(dikirim="2026-12-08 10:00:00", tenggat="2026-12-08T08:00:00")]
    assert lencana_les.beruntun_tepat(daftar) == 1
    assert lencana_les.beruntun_tepat([_tugas(), _tugas(tenggat=None)]) == 1


def test_tugas_paket_lama_tidak_ikut_paket_baru():
    daftar = [_tugas(), _tugas(ref=ORDER_LAMA + ":3"), _tugas(ref=None)]
    assert lencana_les.tugas_paket(daftar, ORDER) == [daftar[0]]
    berke = [{**t, "pertemuan_ke": 3} for t in daftar]
    assert tab.ringkas_per_pertemuan(berke, ORDER) == {3: berke[0]}
    assert tab.ringkas_per_pertemuan(berke) == {3: berke[0]}


# --- penyimpanan --------------------------------------------------------------------------------

def _siswa(kon, nama="Anak Alfa"):
    return database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")


def test_lencana_append_only_idempoten_dan_tanpa_tabel_bila_kosong(db):
    with database.buka(db) as kon:
        s = _siswa(kon)
        assert lencana_anak.catat(kon, s, [], ORDER) == 0 and not lencana_anak.ada(kon)
        assert lencana_anak.catat(kon, s, ["rajin"], ORDER) == 1
        assert lencana_anak.catat(kon, s, ["rajin", "tepat_waktu"], ORDER) == 1
        assert lencana_anak.catat(kon, s, ["rajin"], ORDER_LAMA) == 1
        assert lencana_anak.jumlah_per_kode(kon, s) == {"rajin": 2, "tepat_waktu": 1}
        for kode, order in (("juara", ORDER), ("rajin", "ord_x"), ("rajin", "")):
            with pytest.raises(ValueError):
                lencana_anak.catat(kon, s, [kode], order)
        assert lencana_anak.jumlah_per_kode(kon, s) == {"rajin": 2, "tepat_waktu": 1}


def test_penghapusan_keluarga_membuang_lencana(db, monkeypatch):
    import family_deletion
    with database.buka(db) as kon:
        s = _siswa(kon)
        lencana_anak.catat(kon, s, ["rajin"], ORDER)
    family_deletion._ubah_belajar(db, "guru", "akun_" + "d" * 32, "pseudonim-uji")
    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM lencana_anak").fetchone()[0] == 0


# --- HTTP murid ---------------------------------------------------------------------------------

def _hash(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _server(tmp_path, monkeypatch, *, titik=None, gerbang=True):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", gerbang)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: KINI)
    monkeypatch.setattr(student_http, "_id_akun", lambda pengguna: AKUN)
    dipanggil = []

    def paket(akun_id, siswa_id, kini):
        dipanggil.append((akun_id, siswa_id))
        return {"order_id": ORDER, "id_awal": ORDER, "titik": titik if titik is not None else _delapan()}
    monkeypatch.setattr(pk, "paket_anak", paket)
    return ServerUji(tmp_path, monkeypatch), dipanggil


def _siapkan(server):
    with server.buka() as kon:
        s = _siswa(kon, "feby")
        sesi = database.buat_sesi(kon, s, seed=11, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=sesi, siswa_id=s, guru_akun=GURU, topik="pola-bilangan", tenggat="2026-12-10",
                    dibuat="2026-12-01T09:00:00")
        gtp.tautkan(sesi_id=sesi, pertemuan_ref=ORDER + ":3", mulai="2026-12-04T09:00:00", pertemuan_ke=3,
                    siswa_id=s, tenggat=TENGGAT, dibuat="2026-12-01T09:00:00")
        data = {}
        for b in database.isi_sesi(kon, sesi):
            data[f"jwb_{b['sesi_soal_id']}"] = b["kunci"]
            data[f"pilih_{b['sesi_soal_id']}"] = CARA
        students.simpan_jawaban_murid(kon, s, sesi, data)
        reports.diagnosa_murid(kon, sesi)
        database.tandai_selesai(kon, sesi)
        kon.execute("UPDATE sesi SET selesai='2026-12-10 14:00:00' WHERE id=?", (sesi,))
    return s


def _minta(server, jalur):
    return server.minta(jalur, auth=("feby", SANDI_MURID))


def test_gerbang_mati_paket_selesai_404_identik_tanpa_baca_dan_tanpa_tulis(tmp_path, monkeypatch):
    server, dipanggil = _server(tmp_path, monkeypatch, gerbang=False)
    try:
        _siapkan(server)
        sebelum = _hash(server.db)
        acuan = _minta(server, "/murid/tidak-ada")
        hasil = _minta(server, "/murid/paket-selesai")
        beranda = _minta(server, "/murid")
        sesudah = _hash(server.db)
    finally:
        server.berhenti()
    assert hasil[0] == acuan[0] == 404 and hasil[1] == acuan[1]
    assert dipanggil == [] and sebelum == sesudah
    assert "Lencana" not in beranda[1] and pk.RUTE_PAKET_SELESAI not in beranda[1]


def test_paket_selesai_menampilkan_hasil_dan_mencatat_lencana_sekali(tmp_path, monkeypatch):
    server, dipanggil = _server(tmp_path, monkeypatch)
    try:
        s = _siapkan(server)
        pertama = _minta(server, "/murid/paket-selesai")
        kedua = _minta(server, "/murid/paket-selesai")
        beranda = _minta(server, "/murid")
        with server.buka() as kon:
            koleksi = lencana_anak.jumlah_per_kode(kon, s)
    finally:
        server.berhenti()
    assert pertama[0] == kedua[0] == 200
    isi = pertama[1]
    assert "Paket selesai, Jagoan!" in isi and "8/8" in isi and "1/1" in isi
    assert "Jagoan Rajin" in isi and "Selalu Tepat Waktu" in isi and "Kamu dapat lencana ini" in isi
    assert "Lencana materi" in isi and "Jago Pola Bilangan" in isi
    assert ORDER not in isi and "kor_" not in isi
    assert koleksi == {"rajin": 1, "tepat_waktu": 1}
    assert dipanggil and all(a == AKUN for a, _ in dipanggil)
    assert pk.RUTE_PAKET_SELESAI in beranda[1] and "Jagoan Rajin" in beranda[1]


def test_paket_belum_selesai_404_dan_tanpa_lencana(tmp_path, monkeypatch):
    server, _ = _server(tmp_path, monkeypatch, titik=_delapan({8: {"sudah": False}}))
    try:
        s = _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        hasil = _minta(server, "/murid/paket-selesai")
        beranda = _minta(server, "/murid")
        with server.buka() as kon:
            ada = lencana_anak.ada(kon)
    finally:
        server.berhenti()
    assert hasil[0] == 404 and hasil[1] == acuan[1] and not ada
    assert "Tinggal 1 pertemuan lagi" in beranda[1]
