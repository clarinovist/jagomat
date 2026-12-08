"""N1b: Ketersediaan Per guru menampilkan penghuni sel (murid Private, kelompok Mini) dan Terisi / minggu.

Data sintetis. Bagian murni memakai kapasitas.bangun dan nama tiruan; dua tes HTTP memakai sesi nyata dari fixture
test_sisa_mockup_admin_http, supaya jalur baca nama (kelompok, order -> murid) ikut teruji.
"""
import re
from datetime import date, timedelta

import admin_kapasitas_pages as halaman
import admin_kapasitas_penghuni as penghuni
import admin_kapasitas_perguru as perguru
import jadwal_dasar as jd
import kapasitas
from admin_pesanan_kit import minta_admin
from cek_http_kit import tambah_anak
from kelas_http_kit import baca_admin, jam, kidup, kmati, server  # noqa: F401
from test_sisa_mockup_admin_http import (  # noqa: F401
    KAPASITAS, _aktif_private, _kelompok_mini, _kunci_admin, admin, jam_tetap, siap)

SENIN = date(2026, 12, 7)
SELASA = SENIN + timedelta(days=1)
G1 = "akun_" + "a" * 32
G2 = "akun_" + "b" * 32
NAMA_MURID = {"kor_1": "Anak Contoh Satu"}
NAMA_KELOMPOK = {"klp_1": "Kelas 4 Pagi"}
NAMA_MURID_UJI = "Anak Contoh Satu"
BLOK_BAWAAN = {G1: ((1, 900, 1200), (2, 900, 1200)), G2: ((1, 900, 1200), (2, 900, 1200))}


def _sesi_private(guru=G1, menit=900):
    return {"guru": guru, "mulai": kapasitas.ke_baku_wib(SENIN, menit), "menit": 60,
            "kelompok_id": None, "order_id": "kor_1"}


def _sesi_mini(guru=G1, menit=960):
    return {"guru": guru, "mulai": kapasitas.ke_baku_wib(SENIN, menit), "menit": 60,
            "kelompok_id": "klp_1", "order_id": None}


def _peta_pekan(sesi, izin=(), blok=None):
    peta = kapasitas.bangun(blok or BLOK_BAWAAN, [(s["guru"], s["mulai"], s["menit"]) for s in sesi], izin)
    return peta, kapasitas.peta_pekan(peta, SENIN)


def _label(sesi, peta_pekan, izin=frozenset(), kelompok=NAMA_KELOMPOK, murid=NAMA_MURID):
    return penghuni.penghuni_pekan(peta_pekan, sesi, izin, SENIN, kelompok, murid)


def _jumlah_terisi(peta_pekan):
    return sum(len(isi.terisi) for isi in peta_pekan.values())


def _jumlah_berlabel(hasil):
    return sum(len(guru_label) for guru_label in hasil.values())


# --- label sel (murni) -----------------------------------------------------------------------------------------

def test_sel_private_menampilkan_nama_murid_dan_mini_nama_kelompok():
    # Arrange: Private 15.00-16.00 dan Mini 16.00-17.00 untuk guru yang sama
    sesi = [_sesi_private(), _sesi_mini()]
    _peta, pekan = _peta_pekan(sesi)

    # Act
    hasil = _label(sesi, pekan)

    # Assert
    assert hasil[(1, 900)] == {G1: "Anak Contoh Satu"}
    assert hasil[(1, 960)] == {G1: "Kelas 4 Pagi"}


def test_sel_yang_beririsan_dua_sesi_menyebut_keduanya_berurutan():
    sesi = [_sesi_private(), _sesi_mini()]
    _peta, pekan = _peta_pekan(sesi)

    hasil = _label(sesi, pekan)

    assert hasil[(1, 930)] == {G1: "Anak Contoh Satu, Kelas 4 Pagi"}


def test_sel_kosong_tidak_diberi_label():
    sesi = [_sesi_private(), _sesi_mini()]
    _peta, pekan = _peta_pekan(sesi)

    hasil = _label(sesi, pekan)

    assert G1 in pekan[(1, 1020)].kosong
    assert G1 not in hasil.get((1, 1020), {})


def test_izin_seharian_diberi_label_izin():
    _peta, pekan = _peta_pekan([], izin={(G1, SELASA)})

    hasil = _label([], pekan, izin=frozenset({(G1, SELASA)}))

    assert hasil[(2, 900)] == {G1: "Izin"}


def test_jumlah_sel_berlabel_sama_dengan_jumlah_sel_terisi():
    sesi = [_sesi_private(), _sesi_mini(), _sesi_mini(guru=G2, menit=1080)]
    izin = frozenset({(G2, SELASA)})
    _peta, pekan = _peta_pekan(sesi, izin=izin)

    hasil = _label(sesi, pekan, izin=izin)

    assert _jumlah_berlabel(hasil) == _jumlah_terisi(pekan) > 0
    assert all(label for guru_label in hasil.values() for label in guru_label.values())


def test_sesi_pengganti_hanya_memberi_label_ke_guru_efektif():
    # Arrange: sesi dipindah ke G2; G1 tetap berjadwal tetapi tidak punya sesi
    sesi = [{**_sesi_mini(guru=G2, menit=900), "guru_asal": G1}]
    _peta, pekan = _peta_pekan(sesi)

    # Act
    hasil = _label(sesi, pekan)

    # Assert
    assert hasil[(1, 900)] == {G2: "Kelas 4 Pagi"}
    assert all(G1 not in guru_label for guru_label in hasil.values())


def test_nama_tidak_terbaca_memakai_label_cadangan_dan_sel_tetap_berlabel():
    sesi = [_sesi_private(), _sesi_mini()]
    _peta, pekan = _peta_pekan(sesi)

    hasil = _label(sesi, pekan, kelompok={}, murid={})

    assert hasil[(1, 900)] == {G1: penghuni.LABEL_MURID}
    assert hasil[(1, 960)] == {G1: penghuni.LABEL_KELOMPOK}


# --- kartu Per guru (murni) ------------------------------------------------------------------------------------

def _baris_tabel_lipat(peta, guru):
    total, terisi = kapasitas.menit_pekan(peta, guru, SENIN)
    return {"guru": guru, "nama": guru, "blok_teks": "", "total": total, "terisi": terisi}


def _dari(baris):
    return "%d dari %d jam" % (baris["terisi"] // 60, baris["total"] // 60)


def test_terisi_minggu_per_guru_memakai_jam_sama_dengan_tabel_lipat():
    # Arrange: G1 terisi 2 jam (Private 15.00 + Mini 16.00) dari blok Senin; G2 izin seharian Selasa (blok 5 jam)
    sesi = [_sesi_private(), _sesi_mini()]
    peta, _pekan = _peta_pekan(sesi, izin={(G2, SELASA)})
    baris = [_baris_tabel_lipat(peta, G1), _baris_tabel_lipat(peta, G2)]

    # Act
    teks = halaman._teks_terisi_per_guru(baris)

    # Assert: teks sama dengan kolom jam tabel lipat "Semua guru pekan ini"
    assert teks == {G1: _dari(baris[0]), G2: _dari(baris[1])}
    lipat = halaman.daftar_guru(baris, {})
    assert "2 jam terisi" in lipat and "5 jam terisi" in lipat


def test_kartu_per_guru_menampilkan_nama_di_sel_dan_kolom_minggu():
    sesi = [_sesi_private(), _sesi_mini()]
    peta, pekan = _peta_pekan(sesi, blok={G1: ((1, 900, 1200),)})
    hasil = _label(sesi, pekan)
    teks = halaman._teks_terisi_per_guru([_baris_tabel_lipat(peta, G1)])

    html = perguru.kartu_per_guru(SENIN, None, perguru.Tampil(guru=True, hari=1), pekan, {G1: "Budi"}, hasil, teks)

    assert '<th scope="col">Terisi / minggu</th>' in html
    assert '<td class="kap-g-isi">Anak Contoh Satu</td>' in html
    assert '<td class="kap-g-isi">Anak Contoh Satu, Kelas 4 Pagi</td>' in html
    assert html.count('<td class="kap-g-isi">') == 4
    assert html.count('<td class="kap-g-bisa">kosong</td>') == 5
    assert '<td>2 dari 5 jam</td></tr>' in html


def test_kartu_per_guru_tanpa_penghuni_tetap_menulis_terisi():
    sesi = [_sesi_private()]
    _peta, pekan = _peta_pekan(sesi, blok={G1: ((1, 900, 1200),)})

    html = perguru.kartu_per_guru(SENIN, None, perguru.Tampil(guru=True, hari=1), pekan, {G1: "Budi"})

    assert html.count('<td class="kap-g-isi">terisi</td>') == 2


def test_nama_penghuni_di_escape_html():
    sesi = [_sesi_private()]
    _peta, pekan = _peta_pekan(sesi, blok={G1: ((1, 900, 1200),)})
    hasil = _label(sesi, pekan, murid={"kor_1": "<i>Anak</i>"})

    html = perguru.kartu_per_guru(SENIN, None, perguru.Tampil(guru=True, hari=1), pekan, {G1: "Budi"}, hasil)

    assert "&lt;i&gt;Anak&lt;/i&gt;" in html and "<i>Anak</i>" not in html


# --- HTTP nyata (data sintetis, sesi dari penempatan admin) ---------------------------------------------------

def _teks_per_guru(isi: str, guru: str) -> str:
    """Teks kolom Terisi / minggu pada baris guru di tabel Per guru."""
    cocok = re.search(r'<th scope="row">%s(?:<br><span class="admin-meta">[^<]*</span>)?</th>(?:<td[^>]*>[^<]*</td>)*<td>([^<]*)</td></tr>' % re.escape(guru), isi)
    return cocok.group(1)


def _teks_tabel_lipat(isi: str, guru: str) -> str:
    """Jam terisi pada baris guru di lipatan "Semua guru pekan ini" (angka sebelum "jam terisi")."""
    cocok = re.search(r"<strong>%s</strong>(?:(?!</li>).)*?([\d.]+ jam) terisi" % re.escape(guru), isi, re.S)
    return cocok.group(1)


def _halaman_per_guru(siap, admin, mulai_baku: str) -> str:
    tanggal = jd.tanggal_wib(mulai_baku)
    senin = kapasitas.senin_dari(tanggal)
    kode, isi, _ = minta_admin(siap, "%s?minggu=%s&mode=guru&hari=%d" % (KAPASITAS, senin.isoformat(),
                                                                        tanggal.isoweekday()), admin)
    assert kode == 200
    return isi


def test_per_guru_sel_mini_menampilkan_nama_kelompok_dari_halaman_admin(siap, admin, jam_tetap):
    kelompok = _kelompok_mini()
    mulai = baca_admin("SELECT mulai FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY mulai LIMIT 1",
                       (kelompok,))[0]["mulai"]

    isi = _halaman_per_guru(siap, admin, mulai)

    assert '<td class="kap-g-isi">Mini uji</td>' in isi
    assert "Terisi / minggu" in isi
    assert _teks_per_guru(isi, "guru-b").split(" dari ")[0] + " jam" == _teks_tabel_lipat(isi, "guru-b")


def test_per_guru_sel_private_menampilkan_nama_murid_dari_halaman_admin(siap, admin, jam_tetap, server):
    siswa = tambah_anak(server, NAMA_MURID_UJI, "guru", 4)
    oid = _aktif_private(siswa=siswa)
    assert _kunci_admin(siap, admin, oid) == 303
    mulai = baca_admin("SELECT mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai LIMIT 1", (oid,))[0]["mulai"]

    isi = _halaman_per_guru(siap, admin, mulai)

    assert '<td class="kap-g-isi">%s</td>' % NAMA_MURID_UJI in isi
    assert _teks_per_guru(isi, "guru-b").split(" dari ")[0] + " jam" == _teks_tabel_lipat(isi, "guru-b")
