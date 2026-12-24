"""P9-3 (KP-27): pemeriksaan bersama pengganti (waktu, penanganan), peta Per guru + saring kelas, Cari jam kosong, grid terkunci."""
from __future__ import annotations

import re
from datetime import date

import pytest

import guru_izin
import guru_kelas
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as otomatis
import kapasitas
import pengganti_cek
from admin_kapasitas_cari import Cari, hitung, urai as urai_cari
from admin_kapasitas_perguru import Tampil, baris_per_guru, tautan, urai
from admin_pesanan_kit import minta_admin
from kelas_http_kit import jam  # noqa: F401
from test_pengganti_tawar_p93 import (  # noqa: F401
    KAPASITAS, SETUJU, _halaman, kidup, kmati, server, siap, skenario, guru_a_luas, jam_tetap, tawar_hidup)

MULAI = "2026-11-23T08:00:00"


# --- waktu dan penanganan (murni) -------------------------------------------------------------------------

@pytest.mark.parametrize("kini,hasil", [
    ("2026-11-22T08:01:00", True),    # 23 jam 59 menit lagi
    ("2026-11-22T08:00:00", False),   # tepat 24 jam: belum mendadak
    ("2026-11-21T08:00:00", False),
    ("2026-11-23T08:00:00", True),    # sudah mulai
    ("2026-11-24T08:00:00", True),    # sudah lewat
])
def test_mendadak_batas_tepat_24_jam(kini, hasil):
    assert pengganti_cek.mendadak(MULAI, kini) is hasil


def test_menit_sejak_dan_tanda():
    assert pengganti_cek.menit_sejak("2026-11-23T04:00:00", "2026-11-23T07:30:00") == 210
    assert pengganti_cek.menit_sejak("2026-11-23T08:00:00", "2026-11-23T07:30:00") == -30


class _Izin:
    guru_id = "akun_" + "a" * 32


@pytest.mark.parametrize("status,perlu", [
    (None, True),
    ({"cara": guru_izin.CARA_PENGGANTI, "guru_id": _Izin.guru_id}, True),        # tawaran dibatalkan: pulih ke guru asal
    ({"cara": guru_izin.CARA_PENGGANTI, "guru_id": "akun_" + "b" * 32}, False),
    ({"cara": guru_izin.CARA_JADWAL_ULANG, "guru_id": None}, False),
    ({"cara": guru_izin.CARA_GANTI_GURU, "guru_id": _Izin.guru_id}, True),       # pemegang hasil ganti guru yang izin
    ({"cara": guru_izin.CARA_GANTI_GURU, "guru_id": "akun_" + "b" * 32}, False),
])
def test_perlu_penanganan(status, perlu):
    assert pengganti_cek.perlu_penanganan(status, _Izin()) is perlu


# --- Per guru dan saring kelas (murni) ---------------------------------------------------------------------

def _peta_pekan():
    return {(1, 900): kapasitas.Sel(("g1", "g2"), ("g3",)), (1, 960): kapasitas.Sel(("g2",), ("g1", "g3")),
            (2, 900): kapasitas.Sel(("g1",), ())}


NAMA = {"g1": "Budi", "g2": "ani", "g3": "Citra", "g4": "Dewi"}


def test_per_guru_urut_paling_banyak_kosong_lalu_nama():
    waktu, baris = baris_per_guru(_peta_pekan(), NAMA, Tampil(guru=True, hari=1))
    assert waktu == [900, 960]
    assert [(b[1], b[3]) for b in baris] == [("ani", 2), ("Budi", 1), ("Citra", 0)]  # Dewi tak berjadwal: tak tampil


def test_per_guru_urut_nama_dan_hanya_yang_kosong():
    _w, baris = baris_per_guru(_peta_pekan(), NAMA, Tampil(guru=True, hari=1, urut="nama"))
    assert [b[1] for b in baris] == ["ani", "Budi", "Citra"]
    _w, baris = baris_per_guru(_peta_pekan(), NAMA, Tampil(guru=True, hari=1, hanya=True))
    assert [b[1] for b in baris] == ["ani", "Budi"]


def test_per_guru_sel_sama_dengan_peta_per_jam():
    peta = _peta_pekan()
    _w, baris = baris_per_guru(peta, NAMA, Tampil(guru=True, hari=1))
    for menit in (900, 960):
        kosong = {nama for _g, nama, sel, _k in baris if sel.get(menit) == "kosong"}
        assert len(kosong) == len(peta[(1, menit)].kosong)


def test_tampil_tautan_dan_urai_bolak_balik():
    from urllib.parse import parse_qsl, urlsplit
    asal = Tampil(guru=True, kelas=4, hari=3, urut="nama", hanya=True)
    url = tautan(date(2026, 11, 23), (1, 900), asal)
    kueri = dict(parse_qsl(urlsplit(url).query))
    assert urai(kueri) == asal and kueri["minggu"] == "2026-11-23" and "sel" not in kueri  # sel hanya di mode Per jam
    assert tautan(date(2026, 11, 23), (1, 900), None).endswith("?minggu=2026-11-23&sel=1-900")


@pytest.mark.parametrize("kueri", [{"mode": "x"}, {"pk": "3"}, {"pk": "9"}, {"hari": "0"}, {"hari": "8"}, {"urut": "z"},
                                    {"hanya": "2"}, {"hanya": ""}])
def test_urai_tampil_nilai_asing_ditolak(kueri):
    with pytest.raises(ValueError):
        urai(kueri)


@pytest.mark.parametrize("kueri", [{"cj_kelas": "1"}, {"cj_kelas": "0", "cj_a": "0", "cj_b": "1"},
                                    {"cj_kelas": "10", "cj_a": "0", "cj_b": "1"}, {"cj_kelas": "1", "cj_a": "6", "cj_b": "1"},
                                    {"cj_kelas": "1", "cj_a": "2", "cj_b": "2"}, {"cj_kelas": "x", "cj_a": "0", "cj_b": "1"}])
def test_urai_cari_ditolak(kueri):
    with pytest.raises(ValueError):
        urai_cari(kueri)


def test_urai_cari_urut_hari_dan_tanpa_kunci():
    assert urai_cari({}) is None
    assert urai_cari({"cj_kelas": "4", "cj_a": "3", "cj_b": "1"}) == Cari(4, 1, 3)


# --- HTTP -----------------------------------------------------------------------------------------------

def test_halaman_per_guru_dan_saring_kelas(skenario):
    s = skenario
    kode, isi, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&mode=guru&hari=1", s["admin"])
    assert kode == 200 and "Jadwal semua guru" in isi and "kap-per-guru" in isi and "guru-b" in isi
    guru_kelas.simpan(s["guru_a"], 7, 9, oleh="admin-uji", kini="2026-11-20T09:00:00")
    _k, isi_6, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&mode=guru&hari=1&pk=6", s["admin"])
    bagian = isi_6[isi_6.index('class="admin-tabel kap-per-guru"'):isi_6.index("</table>", isi_6.index("kap-per-guru"))]
    assert "guru-b" in bagian and "tidak mengajar kelas 6" in bagian and 'style="opacity:.4"' in bagian  # guru A (kelas 7-9) dipudarkan
    _k, isi_9, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&mode=guru&hari=1&pk=2", s["admin"])
    assert "guru-b" in isi_9


def test_peta_per_jam_menyaring_kelas_dan_tautan_membawa_keadaan(skenario):
    s = skenario
    guru_kelas.simpan(s["guru_a"], 7, 9, oleh="admin-uji", kini="2026-11-20T09:00:00")
    _k, semua, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23", s["admin"])
    _k, kelas6, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&pk=6", s["admin"])
    assert 'aria-label="2 guru kosong' in semua and 'aria-label="2 guru kosong' not in kelas6
    assert "pk=6" in kelas6 and "Pekan depan" in kelas6
    assert "minggu=2026-11-30&amp;pk=6" in kelas6   # navigasi pekan mempertahankan saring kelas


@pytest.mark.parametrize("kueri", ["mode=x", "hari=8", "urut=z", "hanya=2", "pk=3", "cj_kelas=1", "cj_kelas=0&cj_a=0&cj_b=1",
                                    "cj_kelas=1&cj_a=2&cj_b=2"])
def test_kueri_tampilan_asing_404_identik(skenario, kueri):
    s = skenario
    acuan = minta_admin(s["siap"], KAPASITAS + "?x=1", s["admin"])
    kode, isi, _ = minta_admin(s["siap"], KAPASITAS + "?" + kueri, s["admin"])
    assert kode == 404 == acuan[0] and isi == acuan[1]


def test_cari_jam_kosong_menyebut_guru_dan_jam(skenario):
    s = skenario
    kode, isi, _ = minta_admin(s["siap"], KAPASITAS + "?cj_kelas=2&cj_a=0&cj_b=2", s["admin"])
    assert kode == 200 and "Cari jam kosong" in isi
    # 15.00 sudah dipakai sesi guru-b pada pola ini: tinggal satu guru; jam lain dua guru
    assert '<strong>15:00</strong> · guru</span><span class="kap-tanda">tinggal 1</span>' in isi
    assert "<strong>16:00</strong> · guru, guru-b</span>" in isi and "Penuh untuk kelas 2 di Senin &amp; Rabu: —." in isi
    assert "Tawarkan ke orang tua" in isi  # tombol pesan siap salin (diuji di test_admin_kapasitas_tawarkan.py)


def test_cari_jam_kosong_cocok_dengan_pilihan_orang_tua(skenario):
    """Jumlah guru per jam sama dengan status pilihan yang dilihat orang tua (jadwal_private_otomatis.hitung_pilihan)."""
    import kapasitas_baca as kb
    from datetime import timedelta
    import jadwal_dasar as jd
    s = skenario
    guru_kelas.simpan(s["guru_a"], 7, 9, oleh="admin-uji", kini="2026-11-20T09:00:00")
    kini = s["jam"].nilai
    for kelas in (2, 8):
        hasil = hitung(Cari(kelas, 0, 2), kini)
        ada = dict(hasil.ada)
        peta, _gm, _ = kb.baca(jd.tanggal_wib(kini), jd.tanggal_wib(kini) + timedelta(days=otomatis.HARI_CAKUPAN))
        blok = guru_kelas.saring_blok(dict(peta.blok), (kelas,), guru_kelas.rentang_semua())
        peta_k = kapasitas.Peta(blok, peta.sesi, peta.izin, {g: v for g, v in peta.versi.items() if g in blok})
        pilihan = {p.jam: p.status for p in otomatis.hitung_pilihan(peta_k, "2099-01-01T00:00:00", kini)
                   if (p.hari_a, p.hari_b) == (0, 2)}
        for jam_ in dsr.JAM_BOLEH:
            n = len(ada.get(jam_, ()))
            assert pilihan[jam_] == otomatis._status(n)


def test_cari_jam_kosong_galat_baca_mematikan_kartu_saja(skenario, monkeypatch):
    import admin_kapasitas_cari as cari
    s = skenario
    monkeypatch.setattr(cari, "hitung", lambda *a, **k: (_ for _ in ()).throw(OSError("x")))
    kode, isi, _ = minta_admin(s["siap"], KAPASITAS + "?cj_kelas=2&cj_a=0&cj_b=2", s["admin"])
    assert kode == 200 and "belum bisa dihitung" in isi and "Peta kapasitas" in isi


def test_grid_mengunci_sel_terisi_murid_dan_punya_kembalikan(skenario):
    s = skenario
    _k, isi, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&guru=" + s["guru_b"], s["admin"])
    assert 'class="admin-grid-terisi"' in isi and "terisi murid" in isi and "Terisi (terkunci)" in isi
    assert 'type="reset"' in isi and "Kembalikan" in isi
    # sel terisi tetap ikut terkirim sebagai nilai tersembunyi, bukan dianggap dihapus
    terkunci = re.findall(r'class="admin-grid-terisi"><label class="admin-grid-sel"><input type="checkbox" checked disabled '
                          r'aria-label="[^"]+"><input type="hidden" name="sel" value="(\d-\d+)">', isi)
    assert terkunci and all("checked disabled" in isi for _ in terkunci)


def test_grid_guru_tanpa_sesi_tidak_punya_sel_terkunci(skenario):
    s = skenario
    _k, isi, _ = minta_admin(s["siap"], KAPASITAS + "?minggu=2026-11-23&guru=" + s["guru_a"], s["admin"])
    assert 'class="admin-grid-terisi"' not in isi and "Kembalikan" in isi
