"""Video cara mengerjakan (Tahap 2): urai_id, peta (baca-saja, gagal-aman), simpan (append-only, atomik). Data sintetis."""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_bank  # noqa: E402
import lomba_video as LV  # noqa: E402

ID_A, ID_B = "dQw4w9WgXcQ", "aB3-_xYz012"


@pytest.fixture()
def db(tmp_path, monkeypatch):
    import database
    jalur = tmp_path / "latihan.db"
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _template(monkeypatch, bank="lomba_level_1", urut=0):
    monkeypatch.setenv("OSN_LOMBA_SASMO", "1")
    return contest_bank.pool(bank)[urut].id


# --- urai_id --------------------------------------------------------------------------------------

@pytest.mark.parametrize("link", [
    f"https://youtu.be/{ID_A}",
    f"http://youtu.be/{ID_A}",
    f"https://youtu.be/{ID_A}?si=abc&t=10",
    f"https://youtu.be/{ID_A}/",
    f"https://www.youtube.com/watch?v={ID_A}",
    f"https://youtube.com/watch?v={ID_A}&list=PLxyz&t=5s",
    f"https://m.youtube.com/watch?v={ID_A}",
    f"https://www.youtube.com/watch?feature=share&v={ID_A}",
    f"https://www.youtube.com/shorts/{ID_A}",
    f"https://www.youtube.com/shorts/{ID_A}?feature=share",
    f"https://m.youtube.com/shorts/{ID_A}",
    f"https://www.youtube.com/embed/{ID_A}",
    f"HTTPS://WWW.YOUTUBE.COM/watch?v={ID_A}",
    f"youtu.be/{ID_A}",
    f"  https://youtu.be/{ID_A}  ",
])
def test_urai_id_menerima_bentuk_link_youtube_resmi(link):
    assert LV.urai_id(link) == ID_A


def test_urai_id_mempertahankan_huruf_besar_kecil_strip_dan_garis_bawah_pada_id():
    assert LV.urai_id(f"https://youtu.be/{ID_B}") == ID_B


@pytest.mark.parametrize("link", [
    f"https://youtube.com.evil.com/watch?v={ID_A}",
    f"https://notyoutube.com/watch?v={ID_A}",
    f"https://evil.com/youtu.be/{ID_A}",
    f"https://youtube.com@evil.com/watch?v={ID_A}",
    f"https://evil.com@youtube.com/watch?v={ID_A}",
    f"https://user:sandi@www.youtube.com/watch?v={ID_A}",
    f"https://www.youtube.com:8443/watch?v={ID_A}",
    f"https://youtu.be.evil.com/{ID_A}",
    f"https://www.youtube.com./watch?v={ID_A}",
    f"https://www.youtube-nocookie.com/embed/{ID_A}",
    f"https://music.youtube.com/watch?v={ID_A}",
    f"ftp://youtu.be/{ID_A}",
    f"javascript:alert(1)//youtu.be/{ID_A}",
    "javascript:alert(1)",
    f"data:text/html,youtu.be/{ID_A}",
    f"//youtu.be/{ID_A}",
])
def test_urai_id_menolak_host_skema_dan_bentuk_berbahaya(link):
    with pytest.raises(LV.LinkTidakSah):
        LV.urai_id(link)


@pytest.mark.parametrize("link", [
    "https://youtu.be/", "https://youtu.be/abc", "https://youtu.be/" + ID_A + "x", "https://youtu.be/dQw4w9WgXc!",
    "https://youtu.be/dQw4w9WgXc\xe9", "https://www.youtube.com/watch", "https://www.youtube.com/watch?v=",
    f"https://www.youtube.com/watch?v={ID_A}&v={ID_B}", "https://www.youtube.com/watch?x=" + ID_A,
    f"https://www.youtube.com/playlist?list={ID_A}", f"https://www.youtube.com/channel/{ID_A}",
    f"https://www.youtube.com/shorts/{ID_A}/lain", f"https://youtu.be/{ID_A}/lain",
])
def test_urai_id_menolak_id_salah_panjang_karakter_atau_jalur_tak_dikenal(link):
    with pytest.raises(LV.LinkTidakSah):
        LV.urai_id(link)


@pytest.mark.parametrize("link", ["", "   ", None, 5, b"https://youtu.be/" + ID_A.encode(),
                                  "<iframe src=\"https://youtu.be/" + ID_A + "\"></iframe>",
                                  "https://youtu.be/" + ID_A + "\nx", "https://youtu.be/" + ID_A + " x",
                                  "https://youtu.be/" + "a" * 300, "https://youtu.be/\x00" + ID_A])
def test_urai_id_menolak_kosong_bukan_teks_html_spasi_dan_terlalu_panjang(link):
    with pytest.raises(LV.LinkTidakSah):
        LV.urai_id(link)


def test_pesan_galat_menyebut_sebab_tanpa_gema_isian():
    with pytest.raises(LV.LinkTidakSah) as galat:
        LV.urai_id("https://evil.example/watch?v=" + ID_A)
    assert "YouTube" in str(galat.value) and "evil.example" not in str(galat.value)
    with pytest.raises(LV.LinkTidakSah) as galat:
        LV.urai_id("https://youtu.be/pendek")
    assert "11 karakter" in str(galat.value)


# --- peta (baca-saja) -----------------------------------------------------------------------------

def test_peta_tanpa_berkas_atau_tabel_kosong_dan_tidak_membuat_apa_pun(db):
    assert LV.peta() == {}
    assert not db.exists()
    sqlite3.connect(db).close()
    assert LV.peta() == {}
    with sqlite3.connect(db) as kon:
        assert kon.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_peta_dengan_koneksi_tanpa_tabel_kosong_dan_tidak_membuat_tabel(db):
    kon = sqlite3.connect(db)
    try:
        assert LV.peta(kon) == {}
        assert kon.execute("SELECT name FROM sqlite_master").fetchall() == []
    finally:
        kon.close()


def test_peta_baris_terbaru_menang_dan_kosong_mencabut(db, monkeypatch):
    t1, t2 = _template(monkeypatch, urut=0), _template(monkeypatch, urut=1)
    with sqlite3.connect(db) as kon:
        assert LV.simpan(kon, {t1: ID_A, t2: ID_A}, "admin", "2026-12-17 10:00:00") == 2
        assert LV.simpan(kon, {t1: ID_B}, "admin", "2026-12-17 11:00:00") == 1
        assert LV.simpan(kon, {t2: ""}, "admin", "2026-12-17 12:00:00") == 1
    assert LV.peta() == {t1: ID_B}
    assert LV.video_untuk(LV.peta(), t1) == ID_B and LV.video_untuk(LV.peta(), t2) == ""


def test_peta_baca_saja_tidak_mengubah_berkas(db, monkeypatch):
    t1 = _template(monkeypatch)
    with sqlite3.connect(db) as kon:
        LV.simpan(kon, {t1: ID_A}, "admin", "2026-12-17 10:00:00")
    sebelum = db.read_bytes()

    assert LV.peta() == {t1: ID_A}
    assert db.read_bytes() == sebelum


def test_peta_melewati_baris_dengan_id_rusak(db, monkeypatch):
    t1 = _template(monkeypatch)
    with sqlite3.connect(db) as kon:
        kon.execute(LV.DDL)
        kon.execute("INSERT INTO lomba_video (template_id, video_id, dibuat, oleh) VALUES (?, ?, 'x', 'a')", (t1, ID_A))
        kon.execute("INSERT INTO lomba_video (template_id, video_id, dibuat, oleh) VALUES (?, ?, 'x', 'a')",
                    (t1, "ab<script>1"))   # lolos CHECK panjang 11 tetapi bukan ID sah
    assert LV.peta() == {}


def test_peta_galat_baca_kosong_dan_mencatat_peringatan(db, caplog):
    db.write_bytes(b"bukan sqlite" * 200)

    assert LV.peta() == {}
    assert "video cara mengerjakan tidak terbaca" in caplog.text


def test_peta_galat_pada_koneksi_pemanggil_kosong(caplog):
    class Rusak:
        def execute(self, *a, **k):
            raise sqlite3.OperationalError("uji")

    assert LV.peta(Rusak()) == {}
    assert "OperationalError" in caplog.text


# --- simpan ---------------------------------------------------------------------------------------

def test_simpan_tanpa_perubahan_tidak_membuat_tabel(db, monkeypatch):
    t1 = _template(monkeypatch)
    with sqlite3.connect(db) as kon:
        assert LV.simpan(kon, {t1: ""}, "admin", "2026-12-17 10:00:00") == 0
        assert kon.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_simpan_nilai_sama_tidak_menambah_baris(db, monkeypatch):
    t1 = _template(monkeypatch)
    with sqlite3.connect(db) as kon:
        assert LV.simpan(kon, {t1: ID_A}, "admin", "2026-12-17 10:00:00") == 1
        assert LV.simpan(kon, {t1: ID_A}, "admin", "2026-12-17 11:00:00") == 0
        assert kon.execute("SELECT COUNT(*) FROM lomba_video").fetchone()[0] == 1


@pytest.mark.parametrize("isian,oleh", [
    ({"tidak_ada_template": ID_A}, "admin"), ({"": ID_A}, "admin"), ({None: ID_A}, "admin"),
    ({"@ADA": "pendek"}, "admin"), ({"@ADA": "<script>12"}, "admin"), ({"@ADA": ID_A}, ""), ({"@ADA": ID_A}, "x" * 65),
    ({"@ADA": ID_A}, None),
], ids=["asing", "kosong", "bukan-teks", "id-pendek", "id-html", "pelaku-kosong", "pelaku-panjang", "pelaku-none"])
def test_simpan_isian_tak_sah_ditolak_tanpa_tulis(db, monkeypatch, isian, oleh):
    ada = _template(monkeypatch)
    isian = {(ada if k == "@ADA" else k): v for k, v in isian.items()}
    with sqlite3.connect(db) as kon:
        with pytest.raises(LV.VideoTidakSah):
            LV.simpan(kon, isian, oleh, "2026-12-17 10:00:00")
        assert kon.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_simpan_satu_isian_tak_sah_menggagalkan_semuanya(db, monkeypatch):
    t1 = _template(monkeypatch)
    with sqlite3.connect(db) as kon:
        with pytest.raises(LV.VideoTidakSah):
            LV.simpan(kon, {t1: ID_A, "asing": ID_B}, "admin", "2026-12-17 10:00:00")
        assert kon.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_template_dikenal_mengikuti_bank_yang_bisa_dipilih_admin(monkeypatch):
    monkeypatch.setenv("OSN_LOMBA_SASMO", "1")
    assert any(t.startswith("sasmo_p2_") for t in LV.template_dikenal())
    monkeypatch.setenv("OSN_LOMBA_SASMO", "0")
    assert not any(t.startswith("sasmo_p2_") for t in LV.template_dikenal())
    assert any(t.startswith("osn_") for t in LV.template_dikenal())
