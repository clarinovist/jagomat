"""Mode gelap beranda murid, lembar tugas, dan Latihan Lomba sisi anak: satu media, awalan, kontras, kait, batas guru."""
import re
from pathlib import Path

import pytest

import beranda_gelap
import child_beranda_style_mockup
import contest_pages
import contest_results_pages
import contest_style
import database
import design_roles as R
import design_tokens as T
import gelap_dasar
import les_anak_style
import lomba_gelap
import student_pages
import tugas_anak_pages
import tugas_gelap

MESIN = Path(__file__).resolve().parent.parent
MEDIA = gelap_dasar.MEDIA_GELAP
_BERANDA = "body.st.murid-beranda-st"
GAYA = {
    "beranda": (beranda_gelap.GAYA_BERANDA_GELAP, _BERANDA),
    "beranda-lomba": (beranda_gelap.GAYA_BERANDA_LOMBA_GELAP, _BERANDA),
    "beranda-les": (beranda_gelap.GAYA_BERANDA_LES_GELAP, _BERANDA),
    "tugas": (tugas_gelap.GAYA_TUGAS_GELAP, "body.st"),
    "lomba": (lomba_gelap.GAYA_LOMBA_GELAP, "body.lomba"),
    "lomba-hasil": (lomba_gelap.GAYA_HASIL_GELAP, "body.lomba"),
}
BERDASAR = ("beranda", "tugas", "lomba")  # yang memuat lapisan dasar (latar, topbar, fokus)
_KOMA_LUAR = re.compile(r",(?![^()]*\))")  # koma pemisah selektor, bukan koma di dalam :is(...)


def _aturan(nama: str):
    css = GAYA[nama][0]
    awal = css.index(MEDIA)
    assert css[:awal].strip() == "", "ada aturan di luar blok gelap"
    isi = css[css.index("{", awal) + 1:css.rstrip().rindex("}")]
    return [(" ".join(daftar.split()), badan) for daftar, badan in re.findall(r"([^{}]+)\{([^{}]*)\}", isi)]


def _selektor(nama: str):
    return [s.strip() for daftar, _ in _aturan(nama) for s in _KOMA_LUAR.split(daftar)]


def _deklarasi(nama: str, selektor: str) -> dict:
    hasil = {}
    for daftar, badan in _aturan(nama):
        if selektor in [s.strip() for s in _KOMA_LUAR.split(daftar)]:
            hasil.update({k.strip(): v.strip() for k, v in (d.split(":", 1) for d in badan.split(";") if d.strip())})
    assert hasil, selektor
    return hasil


@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "gelap.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


@pytest.mark.parametrize("nama", sorted(GAYA))
def test_seluruh_aturan_di_dalam_satu_media_dan_tanpa_filter(nama):
    css = GAYA[nama][0]

    assert css.count(MEDIA) == 1 and css.count("@media") == 1
    assert "color-scheme: dark" in css and len(_aturan(nama)) >= 4
    assert "filter" not in css and "invert" not in css


@pytest.mark.parametrize("nama", sorted(GAYA))
def test_setiap_selektor_berawalan_body_permukaannya(nama):
    awalan = GAYA[nama][1]

    for selektor in _selektor(nama):
        assert selektor == ":root" or selektor == awalan or selektor.startswith(awalan + " "), selektor


@pytest.mark.parametrize("nama", sorted(GAYA))
def test_setiap_kelas_di_aturan_gelap_masih_ada_di_sumber_halaman(nama):
    """Kelas yang berganti nama di markup atau gaya terang membuat aturan gelap mati diam-diam."""
    sumber = "".join(p.read_text(encoding="utf-8") for p in sorted(MESIN.glob("*.py")) if not p.name.endswith("gelap.py"))
    kelas = set(re.findall(r"\.([a-zA-Z][\w-]*)", " ".join(_selektor(nama))))

    assert kelas and not sorted(k for k in kelas if k not in sumber)


@pytest.mark.parametrize("depan,belakang,minimum", [
    ("MALAM_LATAR", "MALAM_AKSEN", R.MIN_TEKS), ("MALAM_TEKS", "MALAM_LENCANA", R.MIN_TEKS),
    ("MALAM_AKSEN", "MALAM_AKSEN_LATAR", R.MIN_TEKS), ("MALAM_TEKS", "MALAM_AKSEN_LATAR", R.MIN_TEKS),
    ("MALAM_REDUP", "MALAM_AKSEN_LATAR", R.MIN_TEKS), ("MALAM_BAIK_TEKS", "MALAM_AKSEN_LATAR", R.MIN_TEKS),
    ("MALAM_BAIK_TEKS", "MALAM_BAIK_LATAR", R.MIN_TEKS), ("MALAM_SALAH_TEKS", "MALAM_SALAH_LATAR", R.MIN_TEKS),
    ("MALAM_HANGAT_TEKS", "MALAM_HANGAT_LATAR", R.MIN_TEKS), ("MALAM_TEKS", "MALAM_HANGAT_LATAR", R.MIN_TEKS),
    ("MALAM_REDUP", "MALAM_HANGAT_LATAR", R.MIN_TEKS), ("MALAM_HANGAT_TEKS", "MALAM_KARTU", R.MIN_TEKS),
    ("MALAM_AKSEN", "MALAM_KARTU", R.MIN_TEKS), ("MALAM_SOROT", "MALAM_KARTU", R.MIN_TEKS),
    ("MALAM_BATAS_PILIHAN", "MALAM_LATAR", R.MIN_GRAFIS), ("MALAM_BATAS_PILIHAN", "MALAM_KARTU", R.MIN_GRAFIS),
])
def test_pasangan_warna_yang_dipakai_lolos_kontras(depan, belakang, minimum):
    assert R.rasio_kontras(getattr(T, depan), getattr(T, belakang)) >= minimum


def test_lapisan_dasar_menggelapkan_latar_topbar_dan_fokus():
    for nama in BERDASAR:
        b = GAYA[nama][1]
        assert _deklarasi(nama, b)["background"] == T.MALAM_LATAR and _deklarasi(nama, b)["color"] == T.MALAM_TEKS
        assert _deklarasi(nama, f"{b} :focus-visible") == {"outline-color": T.MALAM_FOKUS}
        assert _deklarasi(nama, f"{b} .murid-topbar-st .murid-brand-st")["color"] == T.MALAM_AKSEN


def test_pilihan_lomba_biasa_dan_terpilih_berbeda_lebih_dari_satu_isyarat():
    biasa, terpilih = _deklarasi("lomba", "body.lomba .pilih"), _deklarasi("lomba", "body.lomba .pilih.dipilih")

    assert biasa["border-color"] == T.MALAM_BATAS_PILIHAN and terpilih["border-color"] == T.MALAM_AKSEN
    assert biasa["background"] != terpilih["background"] and "box-shadow" in terpilih
    assert _deklarasi("lomba", "body.lomba .pilih.dipilih .huruf") == {"background": T.MALAM_AKSEN, "color": T.MALAM_LATAR}


def test_diagram_lomba_beralas_terang():
    for nama, selektor in (("lomba", "body.lomba .kartu-soal svg"), ("lomba", "body.lomba .pilih svg"),
                           ("lomba-hasil", "body.lomba .hl-soal svg")):
        assert _deklarasi(nama, selektor)["background"] == T.MALAM_ALAS_DIAGRAM


def test_gaya_hasil_lomba_terpisah_supaya_layar_soal_bebas_nama_kelas_hasil():
    """Palang murid: layar soal tidak memuat kata seperti "kunci"; aturan `hl-*` hanya ikut halaman hasil anak."""
    dasar = lomba_gelap.GAYA_LOMBA_GELAP.lower()

    assert "kunci" not in dasar and "bahas" not in dasar and ".hl-" not in dasar
    assert "kunci" not in contest_pages.dokumen("Uji", "<p>isi</p>").decode().lower()
    assert ".hl-kunci" in lomba_gelap.GAYA_HASIL_GELAP
    sumber = Path(contest_results_pages.__file__).read_text(encoding="utf-8")
    assert sumber.count("lomba_gelap.GAYA_HASIL_GELAP") == 1


def test_lembar_tugas_memuat_gaya_gelap_paling_akhir():
    isi = tugas_anak_pages.bungkus_halaman("Uji", "<p>isi</p>", kembali="/murid", label_kembali="Beranda").decode()

    assert isi.count(tugas_gelap.GAYA_TUGAS_GELAP) == 1 and isi.count(MEDIA) == 1
    assert isi.index(les_anak_style.GAYA_HALAMAN) < isi.index(tugas_gelap.GAYA_TUGAS_GELAP) < isi.index("</style></head>")


@pytest.mark.parametrize("tambahan", ["", contest_style.GAYA_AWAL, contest_style.GAYA_HASIL], ids=["polos", "awal", "hasil"])
def test_dokumen_lomba_memuat_gaya_gelap_sesudah_gaya_tambahan(tambahan):
    isi = contest_pages.dokumen("Uji", "<p>isi</p>", gaya_tambahan=tambahan).decode()
    gelap = isi.index(lomba_gelap.GAYA_LOMBA_GELAP)

    assert isi.count(lomba_gelap.GAYA_LOMBA_GELAP) == 1 and isi.count(MEDIA) == 1
    assert isi.index(contest_style.GAYA_LOMBA) < gelap < isi.index("</style></head>")
    assert not tambahan or isi.index(tambahan) < gelap


@pytest.mark.parametrize("varian,lomba,les", [({}, 0, 0), ({"orang_tua": True}, 0, 0), ({"ada_paket": True}, 0, 1),
                                              ({"lomba_aktif": True}, 1, 0)], ids=["polos", "ortu", "les", "lomba"])
def test_beranda_murid_memuat_gaya_gelap_dan_bagian_bersyaratnya(db, monkeypatch, varian, lomba, les):
    monkeypatch.setattr(student_pages, "_kartu_lomba", lambda *a, **k: "")  # kartu lomba butuh paket; yang diuji CSS-nya
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Anak Sintetis", "P4", pemilik="guru")
        isi = student_pages.halaman_daftar_sesi_baru(kon, siswa, "Anak Sintetis", **varian).decode()

    assert isi.count(beranda_gelap.GAYA_BERANDA_GELAP) == 1
    assert isi.index(child_beranda_style_mockup.GAYA_BERANDA_MOCKUP) < isi.index(beranda_gelap.GAYA_BERANDA_GELAP)
    assert isi.count(beranda_gelap.GAYA_BERANDA_LOMBA_GELAP) == lomba and isi.count(beranda_gelap.GAYA_BERANDA_LES_GELAP) == les
    assert isi.count(MEDIA) == 1 + lomba + les + 1  # +1: pasangan gelap kontrol "Tampilan" (tema_anak.GAYA_KONTROL_GELAP)
    assert lomba or "lomba-beranda" not in isi  # beranda tanpa lomba bebas CSS lomba


def test_gaya_terang_dan_halaman_guru_tidak_ikut_gelap():
    terang = [nilai for nama, nilai in vars(contest_style).items() if nama.startswith("GAYA_")]
    terang += [les_anak_style.GAYA_HALAMAN, child_beranda_style_mockup.GAYA_BERANDA_MOCKUP]

    assert terang and all("prefers-color-scheme" not in css for css in terang)
    guru = (MESIN / "contest_guru_pages.py").read_text(encoding="utf-8")
    assert "lomba_gelap" not in guru and 'class="lomba"' not in guru  # GAYA_HASIL dipakai guru; gelap hanya body.lomba
