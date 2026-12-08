"""T4c sisa (3 Des 2026): baris per anak (Pesan WA, Penempatan), grup Guru murid baru, lencana Ketersediaan,
dan tautan Aturan honor. Data sintetis; nama anak dan sumber Guru dipalsukan di tingkat fungsi baca, tanpa DB nyata."""
import logging
import sqlite3
from datetime import datetime, timezone

import pytest

import admin_antrean as A
import admin_antrean_murid_baru as AMB
import admin_antrean_nama as AN
import admin_antrean_pages as AP
import admin_antrean_wa as AW
import admin_hari_ini as HI
import admin_pages
import auth
import guru_notifikasi_baca as gnb
import guru_notifikasi_dasar as nd
import kapasitas_baca as kb
import kelas_peserta
import pengaturan_les_admin_http as pla

KINI = "2026-12-03T08:00:00"
SEKARANG = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc).timestamp()
JALUR_PESAN_WA = "/admin/kelas/pesan-wa"
GURU = "g-1"
BARIS = 'class="admin-antrean-item"'


def _serah(path, siswa_id, dibuat):
    return nd.simpan_serah_terima("order-%d" % siswa_id, siswa_id, "g-asal", GURU, "Ringkasan sintetis", True,
                                  "admin-uji", dibuat, path=path)


@pytest.fixture
def sakelar_hidup(monkeypatch):
    monkeypatch.setattr(nd, "aktif", lambda: True)
    monkeypatch.setattr(auth, "id_akun_sah", lambda _id: True)


@pytest.fixture
def murid_baru_sintetis(monkeypatch):
    """Satu serah terima 2 hari lalu untuk anak 7 dan guru 'Guru Budi'; semua sumber lain dipalsukan."""
    monkeypatch.setattr(nd, "aktif", lambda: True)
    monkeypatch.setattr(kb, "guru_aktif", lambda: {GURU: "Guru Budi"})
    monkeypatch.setattr(nd, "wa_guru_sudah", lambda **k: set())
    monkeypatch.setattr(AN, "nama_siswa", lambda ids: {7: "Anak Contoh Tujuh"})
    monkeypatch.setattr(gnb, "murid_baru_belum_dibuka", lambda ids, kini, **k: [
        {"id": 5, "siswa_id": 7, "guru_tujuan": GURU, "dibuat": "2026-12-01T08:00:00"}])


# --- 4c-3: pembaca serah terima belum dibuka (basis penanda sementara) -------------------------


def test_murid_baru_lewat_24_jam_tanpa_dibuka_masuk_daftar(tmp_path, sakelar_hidup):
    path = tmp_path / "guru.db"
    _serah(path, 7, "2026-12-01T08:00:00")  # 48 jam: masuk
    _serah(path, 8, "2026-12-02T08:00:00")  # tepat 24 jam: masuk (batas ikut)
    _serah(path, 9, "2026-12-02T08:01:00")  # kurang dari 24 jam: tidak masuk
    hasil = gnb.murid_baru_belum_dibuka([GURU], KINI, path=path)
    assert sorted(s["siswa_id"] for s in hasil) == [7, 8]


def test_serah_yang_sudah_dibuka_lewat_dua_sumber_tidak_masuk(tmp_path, sakelar_hidup):
    path = tmp_path / "guru.db"
    lewat_lonceng = _serah(path, 7, "2026-12-01T08:00:00")
    lewat_baca = _serah(path, 8, "2026-12-01T08:00:00")
    _serah(path, 9, "2026-12-01T08:00:00")
    nd.tandai_notifikasi_dibaca(GURU, "serah:%d" % lewat_lonceng["id"], KINI, path=path)
    nd.tandai_serah_terima_dibaca(lewat_baca["id"], GURU, KINI, path=path)
    hasil = gnb.murid_baru_belum_dibuka([GURU], KINI, path=path)
    assert [s["siswa_id"] for s in hasil] == [9]


def test_sakelar_mati_tidak_membaca_serah_terima(monkeypatch):
    dibaca = []
    monkeypatch.setattr(nd, "aktif", lambda: False)
    monkeypatch.setattr(nd, "serah_terima_untuk_guru", lambda guru_id, **k: dibaca.append(guru_id) or [])
    assert gnb.murid_baru_belum_dibuka([GURU], KINI) == []
    assert dibaca == []


# --- 4c-3: butir grup Guru --------------------------------------------------------------------


def test_butir_murid_baru_satu_baris_dengan_tautan_ingatkan_guru(murid_baru_sintetis):
    (item,) = AMB.butir(SEKARANG)
    assert item.judul == "Murid baru belum dibuka guru · Anak Contoh Tujuh → Guru Budi"
    assert (item.tingkat, item.jalur, item.cta, item.umur_hari) == ("penting", JALUR_PESAN_WA, "Ingatkan guru", 2)
    assert HI.grup_item(item) == "guru"


def test_butir_murid_baru_di_bawah_48_jam_berumur_jam_seperti_mockup(murid_baru_sintetis, monkeypatch):
    monkeypatch.setattr(gnb, "murid_baru_belum_dibuka", lambda ids, kini, **k: [
        {"id": 5, "siswa_id": 7, "guru_tujuan": GURU, "dibuat": "2026-12-02T06:00:00"}])
    (item,) = AMB.butir(SEKARANG)
    assert (item.umur_hari, item.umur_jam) == (1, 26)
    assert "26 jam" in HI._umur(item, False)


def test_butir_murid_baru_membawa_kunci_serah_untuk_tombol_hari_ini(murid_baru_sintetis):
    (item,) = AMB.butir(SEKARANG)
    assert item.kunci_tandai == AMB.kunci_serah(5) == "serah:5"


def test_butir_murid_baru_hilang_setelah_wa_guru_ditandai(murid_baru_sintetis, monkeypatch):
    monkeypatch.setattr(nd, "wa_guru_sudah", lambda **k: {"serah:5"})
    assert AMB.butir(SEKARANG) == ()


def test_butir_murid_baru_tidak_membaca_guru_saat_sakelar_mati(monkeypatch):
    dibaca = []
    monkeypatch.setattr(nd, "aktif", lambda: False)
    monkeypatch.setattr(kb, "guru_aktif", lambda: dibaca.append("guru") or {})
    assert AMB.butir(SEKARANG) == ()
    assert dibaca == []


def test_galat_baca_murid_baru_hanya_mengosongkan_butirnya(murid_baru_sintetis, monkeypatch, caplog):
    def gagal(ids, kini, **k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(gnb, "murid_baru_belum_dibuka", gagal)
    with caplog.at_level(logging.WARNING):
        assert AMB.butir(SEKARANG) == ()
    assert "OperationalError" in caplog.text


# --- 4c-5: baris per anak dan batas empat baris ----------------------------------------------


def _item_guru(i):
    return AP.ItemAntrean("penting", "Murid baru belum dibuka guru · Anak %d → Guru Budi" % i, "Kalimat uji.",
                          JALUR_PESAN_WA, "Ingatkan guru", umur_hari=2)


def test_grup_guru_murid_baru_maksimal_empat_baris_dengan_lihat_semua():
    semua = tuple(_item_guru(i) for i in range(5))
    html_ = HI.render(HI.RingkasHariIni(), antrean=AP.AntreanAdmin(item=semua, semua=semua, total=5))
    assert 'Guru <span class="admin-prioritas-jumlah">(5)</span>' in html_ and "Lihat semua 5" in html_ and "1 lainnya" in html_
    assert html_.count(BARIS) == 4


def test_baris_pesan_wa_per_anak_maksimal_empat_tanpa_nomor():
    siap = [{"momen": "daftar", "nama": "Anak %d" % i, "wa": "62811000%d" % i,
             "tautan_wa": "https://wa.me/62811000%d" % i} for i in range(5)]
    semua = AW.butir(siap)
    html_ = HI.render(HI.RingkasHariIni(), antrean=AP.AntreanAdmin(item=semua, semua=semua, total=5))
    assert "Lihat semua 5" in html_ and html_.count(BARIS) == 4
    assert "Anak terdaftar · Anak 0" in html_
    assert "wa.me" not in html_ and "628110000" not in html_


def test_penempatan_satu_baris_per_anak_dengan_nama_cadangan_bila_tidak_terbaca(monkeypatch):
    monkeypatch.setattr(AN, "nama_siswa", lambda ids: {7: "Anak Contoh Tujuh"})
    peserta = (
        kelas_peserta.PesertaAktif("o-1", 7, "private", "Private", "2026-12-20T00:00:00", False),
        kelas_peserta.PesertaAktif("o-2", 8, "mini", "Mini Class", "2026-12-20T00:00:00", False),
    )
    baris = A._item_belum_ditempatkan(peserta)
    assert [b.judul for b in baris] == [
        "Anak Contoh Tujuh · Private belum ditempatkan", "Anak #8 · Mini Class belum ditempatkan"]
    assert all(b.tingkat == "penting" for b in baris)
    assert HI.grup_item(baris[0]) == "penempatan"


# --- 4c-6: lencana Ketersediaan dan tautan Aturan honor ---------------------------------------


def test_lencana_ketersediaan_menghitung_izin_menunggu():
    ada = admin_pages._badge_nav(AP.SinyalNav(ketersediaan_menunggu=2), "ketersediaan")
    assert ">2<" in ada and "izin guru menunggu keputusan" in ada
    assert admin_pages._badge_nav(AP.SinyalNav(ketersediaan_menunggu=0), "ketersediaan") == ""
    assert AP.sinyal_dari(AP.AntreanAdmin(izin_menunggu=3)).ketersediaan_menunggu == 3


def test_aturan_les_memuat_tautan_aturan_honor_hanya_saat_honor_hidup():
    hidup = pla._catatan_kaki({"honor_guru_aktif": True})
    mati = pla._catatan_kaki({"honor_guru_aktif": False})
    assert 'href="%s"' % pla.RUTE_HONOR in hidup
    assert pla.RUTE_HONOR not in mati


def test_butir_wa_berumur_jam_sejak_masuk_seperti_mockup():
    """G1-05: baris Pesan WA di Hari ini memakai umur sejak masuk (UTC naif), "N jam" di bawah 48 jam."""
    import admin_antrean_wa as AW
    (item,) = AW.butir([{"momen": "daftar", "nama": "Anak Contoh", "waktu": "2026-12-03T03:00:00"}], SEKARANG)
    assert (item.umur_hari, item.umur_jam) == (0, 5)
    assert "5 jam" in HI._umur(item, False)
    (masa_depan,) = AW.butir([{"momen": "daftar", "nama": "Anak", "waktu": "2026-12-04T03:00:00"}], SEKARANG)
    (rusak,) = AW.butir([{"momen": "daftar", "nama": "Anak", "waktu": "bukan-waktu"}], SEKARANG)
    assert masa_depan.umur_jam is None and rusak.umur_jam is None and rusak.umur_hari is None
