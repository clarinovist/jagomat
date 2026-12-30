"""`scripts/tka_impor.py`: xlsx sintetis (sharedStrings dan inlineStr), penolakan, dan modul data yang ditulis."""
import importlib.util
import sys
import types
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

import tka_contoh
import tka_soal

SKRIP = Path(__file__).resolve().parents[2] / "scripts" / "tka_impor.py"
NAMA_BENTUK = {"pg": "Pilihan ganda", "banyak": "Jawaban lebih dari satu", "bs": "Kategori benar/salah"}
KEPALA = ("No", "Materi", "Bentuk soal", "Soal", "A", "B", "C", "D", "Kunci AI", "Pembahasan AI", "Jawaban Mutia",
          "Cek", "Catatan Citra")
KOLOM = "ABCDEFGHIJKLM"
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _muat(path: Path):
    spec = importlib.util.spec_from_file_location("tka_impor_uji", str(path))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


impor = _muat(SKRIP)


def _baris_soal(s) -> dict:
    opsi = list(s.opsi) + ["-"] * (4 - len(s.opsi))
    huruf = ",".join("ABCD"[i] for i in s.kunci) or "-"
    nilai = ([str(s.no), s.materi, NAMA_BENTUK[s.bentuk], "Soal sintetis %d" % s.no] + opsi
             + [huruf, "Bahas sintetis %d" % s.no, huruf])
    return dict(zip(KOLOM, nilai))


def _lembar(ubah: dict = None) -> dict:
    """{nomor baris: {kolom: nilai}}; `ubah` = {(no soal, kolom): nilai}."""
    baris = {4: dict(zip(KOLOM, KEPALA))}
    for s in tka_contoh.SOAL:
        baris[4 + s.no] = _baris_soal(s)
    for (no, kolom), nilai in (ubah or {}).items():
        baris[4 + no] = {**baris[4 + no], kolom: nilai}
    return baris


def _sel(ref: str, nilai, cara: str, bagikan: list) -> str:
    """`nilai` str = teks; tuple (angka, gaya) = sel angka."""
    if isinstance(nilai, tuple):
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, nilai[1], nilai[0])
    if nilai == "":
        return '<c r="%s"/>' % ref
    if cara == "inline":
        return '<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, escape(nilai))
    bagikan.append(nilai)
    return '<c r="%s" t="s"><v>%d</v></c>' % (ref, len(bagikan) - 1)


def _xml_lembar(isi: dict, cara: str, bagikan: list) -> str:
    baris = "".join('<row r="%d">%s</row>' % (n, "".join(_sel("%s%d" % (k, n), v, cara, bagikan)
                                                         for k, v in sel.items())) for n, sel in sorted(isi.items()))
    return '<worksheet xmlns="%s"><sheetData>%s</sheetData></worksheet>' % (NS, baris)


def buat_xlsx(path: Path, tryout: dict, cara: str = "bagikan") -> Path:
    """`tryout` = {nomor: isi lembar}. Gaya sel: 0 General, 1 "@" buatan, 2 persen, 3 tanggal."""
    bagikan: list = []
    nomor = sorted(tryout)
    lembar = "".join('<sheet name="Tryout %d" sheetId="%d" r:id="rId%d"/>' % (n, n, n) for n in nomor)
    relasi = "".join('<Relationship Id="rId%d" Target="worksheets/sheet%d.xml"/>' % (n, n) for n in nomor)
    gaya = ('<styleSheet xmlns="%s"><numFmts count="1"><numFmt numFmtId="164" formatCode="@"/></numFmts>'
            '<cellXfs count="4"><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="9"/><xf numFmtId="14"/>'
            '</cellXfs></styleSheet>' % NS)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/workbook.xml", '<workbook xmlns="%s" xmlns:r="%s"><sheets>%s</sheets></workbook>'
                    % (NS, NS_REL, lembar))
        zf.writestr("xl/_rels/workbook.xml.rels", "<Relationships>%s</Relationships>" % relasi)
        zf.writestr("xl/styles.xml", gaya)
        for n in nomor:
            zf.writestr("xl/worksheets/sheet%d.xml" % n, _xml_lembar(tryout[n], cara, bagikan))
        if bagikan:
            zf.writestr("xl/sharedStrings.xml", '<sst xmlns="%s">%s</sst>' % (NS, "".join(
                '<si><r><t xml:space="preserve">%s</t></r></si>' % escape(t) for t in bagikan)))
    return path


def _jalankan(tmp_path, ubah=None, *argumen, cara="bagikan", modul=None):
    """(kode keluar, folder keluaran) untuk satu tryout sintetis."""
    folder = tmp_path / "mesin"
    folder.mkdir(exist_ok=True)
    berkas = buat_xlsx(tmp_path / "soal.xlsx", {1: _lembar(ubah)}, cara)
    kode = (modul or impor).utama([str(berkas), "--tryout", "1", *argumen], folder=folder)
    return kode, folder


def _data(folder: Path, nomor: int = 1) -> tuple:
    ruang = {}
    path = folder / ("tka_data_%d.py" % nomor)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), ruang)
    return ruang["SOAL"]


def _ditolak(tmp_path, capsys, ubah, pesan, *argumen):
    kode, folder = _jalankan(tmp_path, ubah, "--tulis", *argumen)
    keluaran = capsys.readouterr().out
    assert kode == 1 and pesan in keluaran, keluaran
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize("cara", ["bagikan", "inline"])
def test_impor_menulis_modul_yang_lolos_periksa(tmp_path, capsys, cara):
    kode, folder = _jalankan(tmp_path, None, "--tulis", cara=cara)
    assert kode == 0, capsys.readouterr().out
    soal = _data(folder)
    assert tka_soal.periksa(soal) == ()
    assert [s.kunci for s in soal] == [s.kunci for s in tka_contoh.SOAL]
    assert [s.opsi for s in soal] == [s.opsi for s in tka_contoh.SOAL]
    assert soal[4].tanya == "Soal sintetis 5" and soal[4].bahas == "Bahas sintetis 5"
    assert soal[4].kelompok == "Geometri dan pengukuran"
    assert [p.name for p in folder.iterdir()] == ["tka_data_1.py"]


def test_modul_hasil_impor_dipakai_bank_soal(tmp_path, monkeypatch):
    _kode, folder = _jalankan(tmp_path, None, "--tulis")
    monkeypatch.setitem(sys.modules, "tka_data_1", types.SimpleNamespace(SOAL=_data(folder)))
    assert tka_soal.contoh(1) is False


def test_tanpa_tulis_hanya_memeriksa(tmp_path, capsys):
    kode, folder = _jalankan(tmp_path)
    assert kode == 0 and list(folder.iterdir()) == []
    assert "Hanya diperiksa" in capsys.readouterr().out


def test_teks_berkutip_dan_banyak_baris_utuh(tmp_path):
    teks = "Baris 1\nBaris 2 'kutip' \"ganda\" \\ & 3 < 5 \"\"\""
    _kode, folder = _jalankan(tmp_path, {(1, "D"): teks}, "--tulis")
    assert _data(folder)[0].tanya == teks


@pytest.mark.parametrize("ubah,pesan", [
    ({(3, "I"): "A", (3, "K"): "B"}, "Soal 3: kunci (kolom I) dan jawaban Mutia (kolom K) beda"),
    ({(3, "I"): "A,C", (3, "K"): "A"}, "Soal 3: kunci (kolom I) dan jawaban Mutia (kolom K) beda"),
    ({(3, "I"): ""}, "Soal 3: kunci kosong"),
    ({(3, "K"): ""}, "Soal 3: jawaban Mutia kosong"),
    ({(3, "I"): "E", (3, "K"): "E"}, "tidak terbaca"),
    ({(1, "I"): "A,B", (1, "K"): "A,B"}, "Soal 1: jumlah kunci"),
    ({(1, "J"): ""}, "Soal 1: pembahasan kosong"),
    ({(1, "B"): "Aljabar"}, "Soal 1: materi tidak dikenal"),
    ({(1, "C"): "Isian"}, "Soal 1: bentuk soal tidak dikenal"),
    ({(1, "A"): "2"}, "Soal 1: nomor harus urut"),
    ({(5, "H"): "pernyataan keempat"}, 'Soal 5: kolom H harus "-"'),
    ({(1, "E"): ("0.5", 2)}, "Soal 1: kolom E diformat sebagai persen"),
    ({(1, "E"): ("46022", 3)}, "Soal 1: kolom E diformat sebagai persen/tanggal"),
    ({(2, "D"): "[GAMBAR: diagram batang] Hari apa?"}, "Soal 2: soal minta gambar"),
    ({(2, "E"): "[GAMBAR: persegi]"}, "Soal 2: masih memuat penanda [GAMBAR"),
])
def test_impor_menolak_tanpa_menulis(tmp_path, capsys, ubah, pesan):
    _ditolak(tmp_path, capsys, ubah, pesan)


def test_baris_belum_diisi_ditolak(tmp_path, capsys):
    ubah = {(7, kolom): "" for kolom in "DEFGHIJK"}
    _ditolak(tmp_path, capsys, ubah, "Soal 7: soal belum diisi")


def test_kolom_bergeser_ditolak(tmp_path, capsys):
    folder = tmp_path / "mesin"
    folder.mkdir()
    isi = _lembar()
    isi[4] = {**isi[4], "I": "Jawaban Mutia", "K": "Kunci AI"}
    berkas = buat_xlsx(tmp_path / "geser.xlsx", {1: isi})
    assert impor.utama([str(berkas), "--tryout", "1", "--tulis"], folder=folder) == 1
    assert "Baris 4 kolom I" in capsys.readouterr().out and list(folder.iterdir()) == []


@pytest.mark.parametrize("huruf,harap", [
    ("B", (1,)), (" a , c ", (0, 2)), ("A dan C", (0, 2)), ("c;a", (0, 2)), ("B.", (1,)), ("-", ()),
    ("AC", None), ("dan", None), ("A atau B", None), ("5", None),
])
def test_huruf_kunci(huruf, harap):
    assert impor.huruf_kunci(huruf) == harap


def test_angka_polos_dan_format_teks_dibaca(tmp_path):
    ubah = {(1, "E"): ("24", 0), (1, "F"): ("0.5", 1), (1, "G"): ("7.0", 0), (1, "H"): ("1000000", 1),
            (1, "A"): ("1", 1)}
    kode, folder = _jalankan(tmp_path, ubah, "--tulis")
    assert kode == 0
    assert _data(folder)[0].opsi == ("24", "0,5", "7", "1000000")


def test_gambar_dipasang_dan_penanda_dibuang(tmp_path):
    kode, folder = _jalankan(tmp_path, {(2, "D"): "[GAMBAR: diagram batang buku] Hari apa terbanyak?"},
                             "--gambar", "2=contoh_diagram_batang", "--tulis")
    soal = _data(folder)[1]
    assert kode == 0 and soal.tanya == "Hari apa terbanyak?" and soal.gambar == "contoh_diagram_batang"


@pytest.mark.parametrize("argumen", [
    ("--gambar", "2=tidak_ada"), ("--gambar", "31=contoh_diagram_batang"), ("--gambar", "x=contoh_diagram_batang"),
    ("--gambar", "2=contoh_diagram_batang", "--gambar", "2=contoh_diagram_batang"),
])
def test_argumen_gambar_salah_ditolak(tmp_path, argumen):
    kode, folder = _jalankan(tmp_path, None, "--tulis", *argumen)
    assert kode == 2 and list(folder.iterdir()) == []


def test_gambar_tanpa_tryout_ditolak(tmp_path, capsys):
    berkas = buat_xlsx(tmp_path / "soal.xlsx", {n: _lembar() for n in (1, 2, 3)})
    assert impor.utama([str(berkas), "--gambar", "2=contoh_diagram_batang"], folder=tmp_path) == 2
    assert "--gambar butuh --tryout" in capsys.readouterr().out


def test_tiga_tryout_sekaligus_semua_atau_tidak_sama_sekali(tmp_path, capsys):
    folder = tmp_path / "mesin"
    folder.mkdir()
    berkas = buat_xlsx(tmp_path / "soal.xlsx", {1: _lembar(), 2: _lembar(), 3: _lembar({(9, "K"): "D"})})
    assert impor.utama([str(berkas), "--tulis"], folder=folder) == 1
    assert "Tryout 3: Soal 9" in capsys.readouterr().out and list(folder.iterdir()) == []
    berkas = buat_xlsx(tmp_path / "soal.xlsx", {n: _lembar() for n in (1, 2, 3)})
    assert impor.utama([str(berkas), "--tulis"], folder=folder) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["tka_data_1.py", "tka_data_2.py", "tka_data_3.py"]


def test_berkas_bukan_xlsx_atau_lembar_hilang(tmp_path, capsys):
    bukan = tmp_path / "bukan.xlsx"
    bukan.write_bytes(b"bukan zip")
    assert impor.utama([str(bukan)], folder=tmp_path) == 2
    satu = buat_xlsx(tmp_path / "satu.xlsx", {1: _lembar()})
    assert impor.utama([str(satu), "--tryout", "2"], folder=tmp_path) == 2
    assert 'lembar "Tryout 2" tidak ada' in capsys.readouterr().out


# --- mutation ------------------------------------------------------------------

BEDA = "if not masalah and hasil[0] != hasil[1]:"


def test_guard_kunci_beda_merah_saat_dimatikan(tmp_path):
    asli = SKRIP.read_text(encoding="utf-8")
    assert asli.count(BEDA) == 1
    mutan = tmp_path / "tka_impor_mutan.py"
    mutan.write_text(asli.replace(BEDA, "if False:"), encoding="utf-8")
    ubah = {(1, "I"): "B", (1, "K"): "A"}  # pilihan ganda: tanpa guard, kunci yang belum dicocokkan lolos
    kode_asli, folder = _jalankan(tmp_path, ubah, "--tulis")
    assert kode_asli == 1 and list(folder.iterdir()) == []
    kode_mutan, folder = _jalankan(tmp_path, ubah, "--tulis", modul=_muat(mutan))
    assert kode_mutan == 0 and (folder / "tka_data_1.py").exists()
