"""Mode gabungan harus eksplisit dan konsisten sampai penilaian anak."""

import pytest

import database
import student_pages
import students
import teacher_pages
import web
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "gabungan-sintetis.db"
    database.siapkan(path)
    monkeypatch.setattr(database, "BAWAAN", path)
    return path


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    # Seed ini menghasilkan soal 36 km/jam × 10 jam, tanpa mengganti generator.
    monkeypatch.setattr(web.random, "randint", lambda a, b: 570)
    with s.buka() as kon:
        s.siswa = database.tambah_siswa(kon, "feby", "P5", pemilik="guru")
    yield s
    s.berhenti()


def _buat(server, mode=None):
    """Buat sesi gabungan lewat service; rute POST-nya sudah dihapus."""
    with server.buka() as kon:
        sesi_id = database.buat_sesi_gabungan(
            kon, server.siswa, 570, ["pola-bilangan", "aritmatika-lanjut"],
            level="P5", mode=mode or "drill", jumlah_soal=4,
        )
        return dict(kon.execute("SELECT * FROM sesi WHERE id = ?", (sesi_id,)).fetchone())


@pytest.mark.parametrize("mode,harapan", [(None, "drill"), ("drill", "drill"), ("diagnostik", "diagnostik")])
def test_http_mode_gabungan_tersimpan_sampai_penilaian_360(server, mode, harapan):
    sesi = _buat(server, mode)
    assert sesi["mode"] == harapan
    assert (sesi["timer_mode"], sesi["timer_auto"]) == ("tanpa", 0)
    with server.buka() as kon:
        butir = next(b for b in database.isi_sesi(kon, sesi["id"])
                     if b["template_id"] == "kecepatan_jarak_waktu" and b["kunci"] == "360")
        ssid = butir["sesi_soal_id"]
        assert students.hasil_murid(kon, server.siswa, sesi["id"]) is None
    status, html, _ = server.minta(f'/murid/kerjakan/{sesi["id"]}', auth=("feby", SANDI_MURID))
    assert status == 200
    assert (f'name="cara_{ssid}"' in html) == (harapan == "diagnostik")
    status, _, _ = server.minta(
        f'/murid/kerjakan/{sesi["id"]}', auth=("feby", SANDI_MURID),
        data={f"jwb_{ssid}": "360", "aksi": "selesai"},
    )
    assert status == 200
    with server.buka() as kon:
        b = next(b for b in database.isi_sesi(kon, sesi["id"]) if b["sesi_soal_id"] == ssid)
        assert b["jawaban"] == "360" and b["cara"] == ""
        assert bool(b["benar"]) == (harapan == "drill")
        assert b["kode_final"] == (None if harapan == "drill" else "N")
    assert server.minta(f'/sesi/{sesi["id"]}', auth=("guru", SANDI_GURU))[0] == 200
    status, html, _ = server.minta(f'/murid/hasil/{sesi["id"]}', auth=("feby", SANDI_MURID))
    assert status == 200
    assert "Jawabanmu sudah diperiksa" in html
    assert not any(kata in html.lower() for kata in ('caranya', 'jawabanmu:', 'jawaban benar'))
    assert '>Benar</span>' not in html
    with server.buka() as kon:
        hasil = student_pages.halaman_hasil_murid(kon, server.siswa, sesi["id"])
    assert hasil is not None
    assert ('>Benar</span>' in hasil.decode()) == (harapan == "drill")


@pytest.mark.parametrize("mode", ["", "asing", None])
def test_service_menolak_mode_tidak_sah_sebelum_generator(db, monkeypatch, mode):
    def dilarang(*args, **kwargs):
        raise AssertionError("Generator tidak boleh dipanggil untuk mode tidak sah")

    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Peserta Sintetis", "P5", pemilik="guru")
        sebelum = tuple(kon.iterdump())
        monkeypatch.setattr(database, "buat_lembar", dilarang)
        with pytest.raises(ValueError, match="mode tidak dikenal"):
            database.buat_sesi_gabungan(kon, siswa, 570, ["pola-bilangan", "aritmatika-lanjut"], mode=mode)
        assert tuple(kon.iterdump()) == sebelum


@pytest.mark.parametrize("mode,jawaban,cara,belum,benar,kode", [
    ("drill", "361", "", False, False, None),
    ("drill", "360", "", True, False, None),
    ("diagnostik", "360", "36 dikali 10", False, True, None),
])
def test_aturan_penilaian_tidak_dilonggarkan(server, mode, jawaban, cara, belum, benar, kode):
    sesi = _buat(server, mode)
    with server.buka() as kon:
        butir = next(b for b in database.isi_sesi(kon, sesi["id"])
                     if b["template_id"] == "kecepatan_jarak_waktu" and b["kunci"] == "360")
        ssid = butir["sesi_soal_id"]
    data = {f"jwb_{ssid}": jawaban, f"cara_{ssid}": cara, "aksi": "selesai"}
    if belum:
        data[f"blm_{ssid}"] = "1"
    assert server.minta(f'/murid/kerjakan/{sesi["id"]}', auth=("feby", SANDI_MURID), data=data)[0] == 200
    with server.buka() as kon:
        b = next(b for b in database.isi_sesi(kon, sesi["id"]) if b["sesi_soal_id"] == ssid)
        assert bool(b["benar"]) == benar
        assert b["kode_final"] == kode
        assert b["cara"] == cara and b["jawaban"] == jawaban


def test_default_service_dan_histori_lama_tidak_berubah(server):
    with server.buka() as kon:
        lama = database.buat_sesi_gabungan(
            kon, server.siswa, 570, ["pola-bilangan", "aritmatika-lanjut"],
            level="P5", jumlah_soal=4,
        )
        assert kon.execute("SELECT mode FROM sesi WHERE id = ?", (lama,)).fetchone()[0] == "diagnostik"
        data = {}
        for b in database.isi_sesi(kon, lama):
            ssid = b["sesi_soal_id"]
            data.update({f"jwb_{ssid}": b["kunci"], f"cara_{ssid}": "Saya hitung", f"kode_{ssid}": "benar"})
        teacher_pages.simpan_sesi(kon, lama, data)
        database.tandai_selesai(kon, lama)
        kon.execute("UPDATE sesi SET direview = datetime('now') WHERE id = ?", (lama,))
        database.konfirmasi_hasil(kon, lama, "guru")
        sesi_lama = tuple(kon.execute("SELECT * FROM sesi WHERE id = ?", (lama,)).fetchone())
        butir_lama = tuple(tuple(b) for b in database.isi_sesi(kon, lama))
        snapshot_lama = tuple(tuple(b) for b in kon.execute("SELECT * FROM snapshot_outcome"))
        kejadian_lama = tuple(tuple(b) for b in kon.execute("SELECT * FROM kejadian_belajar"))
    baru = _buat(server)
    assert baru["mode"] == "drill"
    assert server.minta(f'/sesi/{lama}', auth=("guru", SANDI_GURU))[0] == 200
    with server.buka() as kon:
        assert tuple(kon.execute("SELECT * FROM sesi WHERE id = ?", (lama,)).fetchone()) == sesi_lama
        assert tuple(tuple(b) for b in database.isi_sesi(kon, lama)) == butir_lama
        assert tuple(tuple(b) for b in kon.execute("SELECT * FROM snapshot_outcome")) == snapshot_lama
        assert tuple(tuple(b) for b in kon.execute("SELECT * FROM kejadian_belajar")) == kejadian_lama


def test_sesi_gabungan_sepuluh_soal_bisa_dibuka(server):
    with server.buka() as kon:
        sesi_id = database.buat_sesi_gabungan(
            kon, server.siswa, 570, ["pola-bilangan", "teori-bilangan"],
            level="P5", mode="drill", jumlah_soal=10,
        )
        sesi = kon.execute("SELECT id, mode FROM sesi WHERE id = ?", (sesi_id,)).fetchone()
        assert sesi["mode"] == "drill"
        assert len(database.isi_sesi(kon, sesi["id"])) == 10
    assert server.minta(f'/sesi/{sesi["id"]}', auth=("guru", SANDI_GURU))[0] == 200
    assert server.minta(f'/murid/kerjakan/{sesi["id"]}', auth=("feby", SANDI_MURID))[0] == 200
