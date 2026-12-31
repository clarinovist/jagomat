"""Halaman bahan TKA: skripnya dijalankan di Node pada markup server, dan syarat tawaran Mini Class. Data sintetis.

Yang dijaga: tawaran hanya muncul bila dua tryout terakhir sama-sama banyak keliru di kelompok yang sama, soal kosong
bukan keliru, dan ringkasan rusak tidak merusak halaman.
"""
import json
import re
from types import SimpleNamespace

import pytest

import funnel_http
import paket_belajar_katalog as katalog
import tka_bahan
import tka_bahan_pages
import tka_soal
import tka_tawaran
import tka_tawaran_pages
from tka_bahan_browser import SKRIP_BAHAN
from tka_dom_kit import NODE, jalankan
from tka_tawaran import Tawaran

butuh_node = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")
BILANGAN, GEOMETRI, DATA = tka_soal.KELOMPOK
KELILING = "Keliling dan luas bangun datar"
SUDUT = "Besar sudut"
SIDIK = {n: "sidik%d" % n for n in tka_soal.NOMOR_TRYOUT}
RARA = (SimpleNamespace(siswa_id=7, nama="Rara <S>"),)
BERDUA = RARA + (SimpleNamespace(siswa_id=9, nama="Sari Sintetis"),)
PAKET = katalog.paket_dengan_harga(katalog.KODE_MINI, 320_000)
TAWARAN = Tawaran(PAKET, "https://wa.me/62800?text=Halo", True)
_AMBIL = """
const lihat = id => $(id) ? !$(id).hidden : null;
return {judul: teks($('bm-judul')), mulai: lihat('bm-mulai'), hasil: lihat('bm-hasil'), tawaran: lihat('bm-tawaran'),
  kartu: teks($('bm-hasil-judul')), deret: semua('.bm-deret p').map(teks), aksi: lihat('bm-hasil-aksi'),
  batu: semua('[data-batu]').map(b => [b.className, teks(b.querySelector('b')), b.querySelector('img').hidden]),
  ringkasan: semua('[data-ke-ringkasan]').map(a => a.hidden ? null : a.getAttribute('href')),
  bahas: semua('[data-ke-bahas]').map(a => !a.hidden), permintaan: dunia.permintaan.length};"""


def _hasil(tepat: int, keliru: int, *materi: str, kelompok: str = GEOMETRI, jumlah: int = 17) -> dict:
    return {"kelompok": [[BILANGAN, 11, 0, 11], [kelompok, tepat, keliru, jumlah]],
            "saran": [kelompok, *materi] if materi else []}


def _halaman(peran="orang_tua", anak=RARA, tawaran=TAWARAN) -> bytes:
    return tka_bahan_pages.halaman(
        peran, frozenset(tka_bahan.BERKAS), False, anak=anak if peran == "orang_tua" else (), tawaran=tawaran, sidik=SIDIK)


def _jalan(tmp_path, hasil: dict, skenario: str = _AMBIL, **lain):
    simpanan = {"jagomat_tka_%d_%s_hasil" % (n, SIDIK[n]): isi for n, isi in hasil.items()}
    skrip = SKRIP_BAHAN[len("<script>"):-len("</script>")]
    return jalankan(tmp_path, _halaman(**lain), skrip, skenario, simpanan=simpanan, kunci={})


@butuh_node
def test_tanpa_hasil_tetap_seperti_dari_server(tmp_path):
    lihat = _jalan(tmp_path, {})
    assert (lihat["mulai"], lihat["hasil"], lihat["tawaran"]) == (True, False, False)
    assert lihat["judul"] == "Ayo mulai, Rara <S>!" and [b[1] for b in lihat["batu"]] == ["Mulai", "2", "3"]


@butuh_node
def test_satu_tryout_menunjuk_ringkasan_tanpa_tawaran(tmp_path):
    lihat = _jalan(tmp_path, {1: _hasil(9, 8, SUDUT, KELILING)})
    assert lihat["judul"] == "Satu tryout selesai!" and lihat["kartu"] == "Mulai dari keliling dan luas"
    assert lihat["batu"] == [["bm-batu bm-selesai", "20dari 28", True], ["bm-batu bm-kini", "Mulai", False],
                             ["bm-batu bm-nanti", "3", True]]
    assert lihat["deret"] == [GEOMETRI + "9 dari 17"] and lihat["tawaran"] is False and lihat["aksi"] is True
    assert set(lihat["ringkasan"]) == {"/tka/berkas/keliling-luas.pdf"} and not any(lihat["bahas"])


@butuh_node
def test_materi_tanpa_ringkasan_diarahkan_ke_pembahasan(tmp_path):
    lihat = _jalan(tmp_path, {2: _hasil(9, 8, SUDUT)}, """
let ditekan = 0;
semua('[data-batu="2"]')[0].click = () => { ditekan += 1; };
klik(semua('[data-ke-bahas]')[0]);
return {kartu: teks($('bm-hasil-judul')), bahas: semua('[data-ke-bahas]').map(a => !a.hidden), ditekan: ditekan,
  ringkasan: semua('[data-ke-ringkasan]').map(a => a.hidden)};""")
    assert lihat == {"kartu": "Mulai dari besar sudut", "bahas": [True, True], "ditekan": 1, "ringkasan": [True, True]}


@butuh_node
def test_dua_tryout_sulit_di_kelompok_sama_membuka_tawaran(tmp_path):
    lihat = _jalan(tmp_path, {1: _hasil(9, 8, KELILING), 2: _hasil(10, 7, KELILING)})
    assert lihat["tawaran"] is True and lihat["aksi"] is False and lihat["judul"] == "Tinggal satu lagi!"
    assert lihat["kartu"] == GEOMETRI + " masih bikin bingung"
    assert lihat["deret"] == ["Tryout 19 dari 17", "Tryout 210 dari 17"] and lihat["permintaan"] == 0


@butuh_node
@pytest.mark.parametrize("pertama,kedua", [
    (_hasil(9, 8, KELILING), _hasil(15, 2, KELILING)),  # sudah membaik
    (_hasil(15, 2, KELILING), _hasil(9, 8, KELILING)),  # baru sekali sulit
    (_hasil(2, 0), _hasil(3, 0)),  # kosong, bukan keliru
    (_hasil(1, 1, "Mengambil informasi dan memakai data", kelompok=DATA, jumlah=2),) * 2,  # dua soal saja
])
def test_tawaran_tidak_muncul(tmp_path, pertama, kedua):
    assert _jalan(tmp_path, {1: pertama, 2: kedua})["tawaran"] is False


@butuh_node
def test_tawaran_menilai_dua_tryout_terakhir(tmp_path):
    lihat = _jalan(tmp_path, {1: _hasil(9, 8, KELILING), 2: _hasil(9, 8, KELILING), 3: _hasil(16, 1, KELILING)})
    assert lihat["tawaran"] is False and lihat["judul"] == "Tiga tryout selesai!"


@butuh_node
@pytest.mark.parametrize("rusak", [None, [], {"kelompok": []}, {"kelompok": [["x", 9, 9, 10]], "saran": []},
                                   {"kelompok": [["x", 1, 1, 10 ** 9]], "saran": []}, {"kelompok": [["x", 1, 1, 9]]}])
def test_ringkasan_rusak_dianggap_belum_ada(tmp_path, rusak):
    assert _jalan(tmp_path, {1: rusak})["hasil"] is False


@butuh_node
def test_pilihan_dan_pertemuan_bisa_ditekan(tmp_path):
    lihat = _jalan(tmp_path, {1: _hasil(9, 8, KELILING), 2: _hasil(9, 8, KELILING)}, """
const tampak = () => semua('[data-catatan]').filter(c => !c.hidden).map(c => c.dataset.catatan);
const awal = tampak();
klik(semua('[data-temu="4"]')[0]);
const sesudah = tampak();
klik(semua('[data-pilih="bunda"]')[0]);
return [awal, sesudah, semua('[data-isi]').filter(i => !i.hidden).map(i => i.dataset.isi), teks($('bm-bunda-isi'))];""")
    assert lihat == [["0"], ["4"], ["bunda"], "Keliling dan luas"]


@butuh_node
def test_lebih_dari_satu_anak_tidak_diberi_nilai_atas_nama(tmp_path):
    lihat = _jalan(tmp_path, {1: _hasil(9, 8, SUDUT)}, anak=BERDUA)
    assert lihat["batu"] == [] and lihat["judul"] == "Ayo mulai!" and lihat["hasil"] is True
    assert not any(lihat["bahas"])


@butuh_node
def test_hasil_tryout_menulis_ringkasan_dan_ulangi_menghapusnya(tmp_path):
    import test_tka_hasil_browser as h
    skenario = """
const nama = Array.from(dunia.simpanan.keys()).find(k => k.endsWith('_hasil'));
const isi = JSON.parse(dunia.simpanan.get(nama));
klik($('tka-ulangi')); klik($('tka-ulangi-ya'));
return [nama, isi, dunia.simpanan.size];"""
    nama, isi, sisa = h._jalan(tmp_path, skenario, h._simpanan(meleset=(12, 13, 14), kosong=(15,)))
    assert nama == h.SIMPANAN + "_hasil" and sisa == 0
    assert isi["kelompok"] == [[BILANGAN, 11, 0, 11], [GEOMETRI, 13, 3, 17], [DATA, 2, 0, 2]]
    assert isi["saran"][0] == GEOMETRI and len(isi["saran"]) == 4 and "jawab" not in json.dumps(isi)


def test_materi_ringkasan_ada_di_soal():
    ada = {s["materi"] for n in tka_soal.NOMOR_TRYOUT for s in tka_soal.publik(n)}
    assert set(tka_bahan.RINGKASAN_MATERI) <= ada
    assert set(tka_bahan.RINGKASAN_MATERI.values()) <= {kode for kode, _ in tka_bahan.RINGKASAN}


@pytest.mark.parametrize("peran", ["murid", "guru", "admin"])
def test_tawaran_hanya_di_sesi_orang_tua(peran):
    assert b'id="bm-tawaran"' not in _halaman(peran) and b"wa.me" not in _halaman(peran)
    assert b'id="bm-tawaran"' not in _halaman(tawaran=None)


def test_isi_tawaran_jujur_dan_nama_di_escape():
    isi = tka_tawaran_pages.bagian(TAWARAN, "Rara <S>")
    assert "Rp320.000" in isi and "Rp40.000 per pertemuan" in isi and "<S>" not in isi
    for teks in ("tidak dikembalikan", "tidak menjanjikan nilai", "Tidak diperpanjang otomatis", "Contoh catatan"):
        assert teks in isi, teks
    assert not re.search(r"kelas TKA|khusus TKA|lemah|dijamin", isi, re.I)
    assert len(tka_tawaran_pages.CATATAN) == PAKET.pertemuan and len(tka_tawaran_pages.TEMAN) == PAKET.kuota


# --- syarat tawaran ------------------------------------------------------------

DUKUNGAN = SimpleNamespace(whatsapp_url="https://wa.me/62800")


@pytest.fixture
def siap(monkeypatch):
    monkeypatch.setattr(tka_tawaran.paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(funnel_http, "_harga_kelas_aktif", lambda: {"mini": 320_000, "private": 640_000})
    monkeypatch.setattr(funnel_http, "_dukungan", lambda: DUKUNGAN)
    monkeypatch.setattr(tka_tawaran, "_ada_paket_aktif", lambda anak: False)
    return monkeypatch


def test_tawaran_lewat_whatsapp_tanpa_data_anak(siap):
    hasil = tka_tawaran.untuk(RARA)
    assert hasil.lewat_wa and hasil.paket.harga == 320_000 and hasil.tujuan.startswith("https://wa.me/62800?text=Halo")
    assert "Rara" not in hasil.tujuan and "7" not in hasil.tujuan.split("text=")[1].replace("%27", "")


def test_tanpa_nomor_dukungan_menuju_halaman_paket(siap):
    siap.setattr(funnel_http, "_dukungan", lambda: None)
    hasil = tka_tawaran.untuk(RARA)
    assert hasil.tujuan == "/orang-tua/anak/7/ruang/murid/paket" and not hasil.lewat_wa


@pytest.mark.parametrize("modul,nama,nilai", [
    (tka_tawaran.paket_belajar_gate, "aktif", False), (funnel_http, "_harga_kelas_aktif", None)])
def test_tanpa_tawaran_bila_tertutup_atau_tanpa_harga(siap, modul, nama, nilai):
    siap.setattr(modul, nama, lambda: nilai)
    assert tka_tawaran.untuk(RARA) is None


def test_tanpa_tawaran_bila_sudah_punya_paket_atau_tanpa_anak(siap):
    assert tka_tawaran.untuk(()) is None
    siap.setattr(tka_tawaran, "_ada_paket_aktif", lambda anak: True)
    assert tka_tawaran.untuk(RARA) is None
