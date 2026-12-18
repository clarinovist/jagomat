"""Mode gelap halaman Latihan Harian anak: palet Laut Malam, cakupan, dan keadaan pilihan (murni, tanpa DB/HTTP)."""
import re
from types import SimpleNamespace

import pytest

import design_roles as R
import design_tokens as T
import harian_gelap as G
import harian_latihan_store as hs
import harian_pages as P
import harian_style
import ulangi_pages as U
import visual_contract

MEDIA = "@media screen and (prefers-color-scheme: dark)"
PENYAJIAN = visual_contract.buat_penyajian(
    template_id="tambah_dasar", level="P1", parameter={"a": 1}, teks_soal="Ada 1 apel dan 1 jeruk.\nBerapa 1 + 1?")
SOAL = hs.SoalAnak(3, 10, PENYAJIAN, ("2", "1/2", "3/4", "4"))
SALAH = hs.UmpanBalik(1, False, 0, "Satu tambah satu dua.")
BENAR = hs.UmpanBalik(0, True, 0, "Satu tambah satu dua.")


def _isi_media(css: str) -> str:
    awal = css.index(MEDIA)
    assert css[:awal].strip() == "", "ada aturan di luar blok gelap"
    return re.sub(r"/\*.*?\*/", "", css[css.index("{", awal) + 1:css.rstrip().rindex("}")], flags=re.S)


def _aturan(css: str = G.GAYA_HARIAN_GELAP):
    return [(" ".join(daftar.split()), isi) for daftar, isi in re.findall(r"([^{}]+)\{([^{}]*)\}", _isi_media(css))]


def _deklarasi(selektor: str) -> dict:
    """Deklarasi aturan yang salah satu selektornya persis `selektor`."""
    cocok = [isi for daftar, isi in _aturan() if selektor in [s.strip() for s in daftar.split(",")]]
    assert len(cocok) == 1, (selektor, cocok)
    return {k.strip(): v.strip() for k, v in (d.split(":", 1) for d in cocok[0].split(";") if d.strip())}


def _badan(isi: bytes) -> str:
    return re.sub(r"<style\b.*?</style>", "", isi.decode(), flags=re.S)


@pytest.mark.parametrize("depan,belakang,minimum", [
    ("MALAM_TEKS", "MALAM_LATAR", R.MIN_TEKS), ("MALAM_TEKS", "MALAM_KARTU", R.MIN_TEKS),
    ("MALAM_REDUP", "MALAM_LATAR", R.MIN_TEKS), ("MALAM_REDUP", "MALAM_KARTU", R.MIN_TEKS),
    ("MALAM_AKSEN", "MALAM_LATAR", R.MIN_TEKS),
    ("MALAM_TEKS", "MALAM_LENCANA", R.MIN_TEKS), ("MALAM_LATAR", "MALAM_AKSEN", R.MIN_TEKS),
    ("MALAM_TEKS", "MALAM_AKSEN_LATAR", R.MIN_TEKS),
    ("MALAM_BATAS_PILIHAN", "MALAM_LATAR", R.MIN_GRAFIS), ("MALAM_BATAS_PILIHAN", "MALAM_KARTU", R.MIN_GRAFIS),
    ("MALAM_AKSEN", "MALAM_AKSEN_LATAR", R.MIN_GRAFIS),
    ("MALAM_FOKUS", "MALAM_LATAR", R.MIN_GRAFIS), ("MALAM_FOKUS", "MALAM_KARTU", R.MIN_GRAFIS),
    ("MALAM_AKSEN", "MALAM_PROGRES_KOSONG", R.MIN_GRAFIS), ("AKSEN_MURID_AMBER", "MALAM_PROGRES_KOSONG", R.MIN_GRAFIS),
    ("MALAM_TEKS", "MALAM_BAIK_LATAR", R.MIN_TEKS), ("MALAM_BAIK_TEKS", "MALAM_BAIK_LATAR", R.MIN_TEKS),
    ("MALAM_BAIK_BORDER", "MALAM_LATAR", R.MIN_GRAFIS),
    ("MALAM_TEKS", "MALAM_SALAH_LATAR", R.MIN_TEKS), ("MALAM_SALAH_TEKS", "MALAM_SALAH_LATAR", R.MIN_TEKS),
    ("MALAM_SALAH_BORDER", "MALAM_LATAR", R.MIN_GRAFIS),
    ("MALAM_HANGAT_TEKS", "MALAM_HANGAT_LATAR", R.MIN_TEKS), ("MALAM_HANGAT_BORDER", "MALAM_LATAR", R.MIN_GRAFIS),
    ("TEKS_UTAMA", "MALAM_ALAS_DIAGRAM", R.MIN_TEKS),
    ("TEKS_PUTIH", "AKSEN_KORAL_TUA", R.MIN_TEKS), ("AKSEN_KORAL_TUA", "MALAM_LATAR", R.MIN_GRAFIS),
    ("MALAM_SOROT", "MALAM_KARTU", R.MIN_TEKS), ("TEKS_JUDUL", "AKSEN_MURID_AMBER", R.MIN_TEKS),
    ("MALAM_AKSEN", "MALAM_KARTU", R.MIN_TEKS), ("MALAM_HANGAT_TEKS", "MALAM_HANGAT_LATAR", R.MIN_TEKS),
    ("MALAM_SALAH_TEKS", "MALAM_SALAH_LATAR", R.MIN_TEKS),
])
def test_palet_laut_malam_memenuhi_kontras(depan, belakang, minimum):
    assert R.rasio_kontras(getattr(T, depan), getattr(T, belakang)) >= minimum


def test_seluruh_aturan_gelap_di_dalam_satu_media_layar_preferensi_perangkat():
    css = G.GAYA_HARIAN_GELAP

    assert css.count(MEDIA) == 1 and css.count("@media") == 1
    assert css.count("{") == css.count("}")
    assert _deklarasi(":root") == {"color-scheme": "dark"}
    assert len(_aturan()) >= 50


def test_setiap_selektor_gelap_menang_atas_aturan_terang():
    selektor = [s.strip() for daftar, _ in _aturan() for s in daftar.split(",")]

    assert all(s == ":root" or s == "body.st" or s.startswith("body.st ") for s in selektor), selektor


def test_teks_soal_di_kartu_gelap_ikut_terang():
    """Teks soal membawa warna sendiri dari renderer penyajian (baris biasa dan baris tanya), jadi wajib ditimpa."""
    isi = _badan(P.halaman_soal(7, "t1", SOAL, None, 2))
    assert 'class="kerja-teks-st"' in isi and 'class="kerja-tanya-st"' in isi

    for selektor in ("body.st .hr-soal .kerja-teks-st", "body.st .hr-soal .kerja-tanya-st"):
        assert _deklarasi(selektor) == {"color": T.MALAM_TEKS}


def test_diagram_diberi_alas_terang_bukan_dibalik():
    assert _deklarasi("body.st .hr-soal svg")["background"] == T.MALAM_ALAS_DIAGRAM
    assert "filter" not in G.GAYA_HARIAN_GELAP and "invert" not in G.GAYA_HARIAN_GELAP


def test_pilihan_biasa_terpilih_dan_fokus_berbeda_lebih_dari_satu_isyarat():
    biasa = _deklarasi("body.st .hr-pilih")
    terpilih = _deklarasi("body.st .hr-pilih:has(input:checked)")
    huruf = _deklarasi("body.st .hr-pilih:has(input:checked) .hr-huruf")
    fokus = _deklarasi("body.st .hr-pilih:focus-within")

    assert biasa["border-color"] == T.MALAM_BATAS_PILIHAN and biasa["background"] == T.MALAM_KARTU
    assert terpilih["border-color"] == T.MALAM_AKSEN and terpilih["background"] == T.MALAM_AKSEN_LATAR
    assert terpilih["box-shadow"] == "inset 0 0 0 1px " + T.MALAM_AKSEN  # bingkai terpilih lebih tebal
    assert huruf == {"color": T.MALAM_LATAR, "background": T.MALAM_AKSEN}
    assert fokus == {"outline-color": T.MALAM_FOKUS}
    assert len({T.MALAM_BATAS_PILIHAN, T.MALAM_AKSEN, T.MALAM_FOKUS}) == 3
    assert _deklarasi("body.st .hr-isi :focus-visible") == {"outline-color": T.MALAM_FOKUS}


def test_umpan_benar_salah_berwarna_gelap_dan_tetap_bertanda_teks():
    assert _deklarasi("body.st .hr-pilih.benar") == {"background": T.MALAM_BAIK_LATAR, "border-color": T.MALAM_BAIK_BORDER}
    assert _deklarasi("body.st .hr-pilih.salah") == {"background": T.MALAM_SALAH_LATAR, "border-color": T.MALAM_SALAH_BORDER}
    assert _deklarasi("body.st .ceria-banner.ceria-hampir")["background"] == T.MALAM_HANGAT_LATAR  # hangat, bukan merah
    isi = _badan(P.halaman_soal(7, "t1", SOAL, SALAH, 3))
    assert 'class="hr-tanda">Jawaban benar<' in isi and 'class="hr-tanda">Jawabanmu<' in isi


@pytest.mark.parametrize("rute", [P.RUTE_HARIAN, U.RUTE], ids=["harian", "ulangi"])
@pytest.mark.parametrize("umpan", [None, SALAH, BENAR], ids=["belum", "salah", "benar"])
def test_layar_soal_memuat_gaya_gelap_sesudah_gaya_terang(rute, umpan):
    isi = P.halaman_soal(7, "t1", SOAL, umpan, 3, rute=rute).decode()

    assert isi.count(G.GAYA_HARIAN_GELAP) == 1
    assert isi.index(harian_style.GAYA_HARIAN) < isi.index(G.GAYA_HARIAN_GELAP) < isi.index("</style></head>")


def _sesi(terjawab):
    return hs.SesiRingkas(7, "t4", "berjalan", 10, terjawab, 0, None)


def _halaman_lain():
    """Semua keadaan beranda, ringkasan, dan layar gagal; kartu Ulangi dari `ulangi_pages` (pelanggan dan gratis)."""
    berjalan = SimpleNamespace(id=9, nomor_berikut=3, terjawab=2, jumlah_soal=5)
    return {
        "pilih": P.halaman_beranda(None, False, "t4", "t3", kartu_ulangi=U.kartu_layar_awal(4, None, True)),
        "gratis": P.halaman_beranda(None, False, "t4", None, batasi_saran=True, skor_cek=65,
                                    kartu_ulangi=U.kartu_layar_awal(4, None, False)),
        "berjalan": P.halaman_beranda(_sesi(0), False, "t4", "t4", token_ganti="tok",
                                      kartu_ulangi=U.kartu_layar_awal(5, berjalan, True)),
        # tanpa saran dikenal: tidak ada pembatasan, jadi kalimat Ulangi terkunci (hr-ulangi-plus) tetap dirender
        "gratis-tanpa-saran": P.halaman_beranda(None, False, None, None, batasi_saran=True,
                                                kartu_ulangi=U.kartu_layar_awal(4, None, False)),
        "habis": P.halaman_beranda(None, True, "t4", "t4"),
        "terkunci": P.halaman_beranda(None, False, "t4", None, kunci="t5"),
        "ringkasan": P.halaman_ringkasan(hs.RingkasanSesi("t4", 10, 8), tampil_ajakan_ortu=True, ulangi_aktif=True),
        "ringkasan-habis": P.halaman_ringkasan(hs.RingkasanSesi("t4", 10, 3), jatah_habis=True, ulangi_aktif=True,
                                               boleh_ulangi=False),
        "ringkasan-ulangi": P.halaman_ringkasan(hs.RingkasanSesi("", 5, 5), judul=U.COPY_JUDUL,
                                                kalimat_ulangi=U.kalimat_sisa(0)),
        "gagal": P.halaman_gagal_siapkan(),
    }


@pytest.mark.parametrize("nama", sorted(_halaman_lain()))
def test_beranda_ringkasan_dan_layar_gagal_memuat_gaya_gelap_sekali(nama):
    isi = _halaman_lain()[nama].decode()

    assert isi.count(G.GAYA_HARIAN_GELAP) == 1 and isi.count("prefers-color-scheme: dark") == 1
    assert isi.index(harian_style.GAYA_HARIAN) < isi.index(G.GAYA_HARIAN_GELAP) < isi.index("</style></head>")


def test_gaya_terang_tidak_memuat_cabang_gelap():
    assert "prefers-color-scheme" not in harian_style.GAYA_HARIAN and "MALAM" not in harian_style.GAYA_HARIAN


def test_baris_kelas_biasa_terpilih_dan_fokus_berbeda():
    biasa = _deklarasi("body.st .hr-baris")
    terpilih = _deklarasi("body.st .hr-baris:has(input:checked)")

    assert biasa["border-color"] == T.MALAM_BATAS_PILIHAN and biasa["background"] == T.MALAM_KARTU
    assert terpilih == _deklarasi("body.st .hr-pilih:has(input:checked)")  # satu bahasa "terpilih" di soal dan beranda
    assert terpilih == _deklarasi("body.st div.hr-baris.saran")  # baris saran anak gratis tampil sebagai terpilih
    assert _deklarasi("body.st .hr-baris:has(input:checked) .hr-no") == {"color": T.MALAM_LATAR, "background": T.MALAM_AKSEN}
    assert _deklarasi("body.st .hr-baris:has(input:focus-visible)") == {"outline-color": T.MALAM_FOKUS}
    assert _deklarasi("body.st div.hr-baris.hr-plus:hover") == {"border-color": T.MALAM_BATAS_PILIHAN}  # nonaktif: tanpa hover


def test_tombol_teal_dan_sekunder_terbaca_di_gelap():
    teal = {"color": T.MALAM_LATAR, "background": T.MALAM_AKSEN}

    assert _deklarasi("body.st .hr-tombol.teal") == teal and _deklarasi("body.st .hr-tombol.teal:hover") == teal
    assert _deklarasi("body.st .hr-tombol.sekunder") == {
        "color": T.MALAM_TEKS, "background": T.MALAM_KARTU, "border-color": T.MALAM_BATAS_PILIHAN}


def test_kartu_skor_dan_kotak_info_berpermukaan_gelap():
    assert _deklarasi("body.st .hr-skor") == {"background": T.MALAM_KARTU, "border-color": T.MALAM_BORDER}
    assert _deklarasi("body.st .hr-skor b") == {"color": T.MALAM_TEKS}
    assert _deklarasi("body.st .hr-skor .ceria-bintang i.ceria-isi")["background"] == T.AKSEN_MURID_AMBER
    assert _deklarasi("body.st .hr-plus-info") == {"color": T.MALAM_TEKS, "background": T.MALAM_KARTU}
    assert _deklarasi("body.st .hr-plus-info a") == {"color": T.MALAM_AKSEN}
    assert _deklarasi("body.st .ceria-maskot-baris .ceria-gelembung b") == {"color": T.MALAM_SOROT}


def test_setiap_kelas_di_aturan_gelap_memang_dirender_halaman_harian():
    """Kelas yang berganti nama di markup akan membuat aturan gelap mati diam-diam; test ini menangkapnya."""
    soal = [P.halaman_soal(7, "t1", SOAL, umpan, terjawab) for umpan, terjawab in ((None, 2), (SALAH, 3), (BENAR, 3))]
    badan = "".join(_badan(isi) for isi in soal + list(_halaman_lain().values()))
    dirender = set(re.findall(r"[\w-]+", " ".join(re.findall(r'class="([^"]*)"', badan))))
    dipakai = set(re.findall(r"\.([a-zA-Z][\w-]*)", " ".join(daftar for daftar, _ in _aturan())))

    assert dipakai and dipakai <= dirender, sorted(dipakai - dirender)
