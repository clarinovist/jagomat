"""Hasil dan pembahasan Tryout TKA: `SKRIP_TRYOUT` dijalankan di Node pada markup server (DOM tiruan).

Soal sintetis: nomor 1-20 pilihan ganda, 21-25 benar/salah, 26-30 pilih banyak. Kunci pg = pilihan ke-2.
"""
from __future__ import annotations

import pytest

import tka_soal
import tka_tryout_pages as P
from tka_dom_kit import NODE, jalankan
from tka_tryout_browser import SKRIP_TRYOUT

pytestmark = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")

SIDIK = "0123456789ab"
SIMPANAN = "jagomat_tka_1_" + SIDIK
BILANGAN, GEOMETRI, DATA = tka_soal.KELOMPOK
GAMBAR = "<svg>sintetis</svg>"
BUKA = "const nomor = n => semua('button', $('tka-bahas-kisi'))[n - 1];\n"


def _kelompok(no: int) -> str:
    return BILANGAN if no <= 11 else GEOMETRI if no <= 28 else DATA


def _bentuk(no: int) -> str:
    return "pg" if no <= 20 else "bs" if no <= 25 else "banyak"


def _soal(no: int) -> dict:
    bentuk = _bentuk(no)
    jumlah = 3 if bentuk == "bs" else 4
    return {"no": no, "materi": "Materi %d" % (no % 7), "kelompok": _kelompok(no), "bentuk": bentuk,
            "tanya": "Tanya %d" % no, "opsi": ["opsi %d%s" % (no, h) for h in "abcd"[:jumlah]],
            "gambar": GAMBAR if no == 5 else ""}


BUTIR = [_soal(no) for no in range(1, 31)]
KUNCI_BENTUK = {"pg": [1], "bs": [0, 2], "banyak": [0, 1]}
TEPAT = {"pg": [1], "bs": [1, 0, 1], "banyak": [0, 1]}
MELESET = {"pg": [0], "bs": [1, 1, 1], "banyak": [0, 2]}


def _langkah(soal: dict) -> list:
    if soal["bentuk"] == "pg":
        return [["Ket awal %d" % soal["no"], "6 x 6 = 36"], ["Ket akhir %d" % soal["no"], "36 : 6 = 6"]]
    return ["hitung %d-%d" % (soal["no"], n) for n in range(len(soal["opsi"]))]


def _kunci(**timpa) -> dict:
    dasar = {"kunci": [KUNCI_BENTUK[s["bentuk"]] for s in BUTIR],
             "bahas": ["Paragraf bahas %d" % s["no"] for s in BUTIR],
             "langkah": [_langkah(s) for s in BUTIR]}
    return {**dasar, **timpa}


def _simpanan(meleset=(), kosong=(), khusus=None, ragu=()) -> dict:
    """Simpanan selesai: semua tepat kecuali nomor di `meleset`/`kosong`; `khusus` = {nomor: jawaban}."""
    def jawab(s):
        if s["no"] in (khusus or {}):
            return khusus[s["no"]]
        if s["no"] in kosong:
            return None
        return (MELESET if s["no"] in meleset else TEPAT)[s["bentuk"]]

    return {SIMPANAN: {"jawab": [jawab(s) for s in BUTIR], "ragu": [s["no"] in ragu for s in BUTIR],
                       "detik": 100, "posisi": 0, "selesai": True}}


def _halaman(punya_akun: bool = False) -> bytes:
    return P.halaman(1, BUTIR, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=punya_akun)


def _jalan(tmp_path, skenario: str, simpanan: dict, *, kunci=None, punya_akun=False):
    return jalankan(tmp_path, _halaman(punya_akun), SKRIP_TRYOUT, BUKA + skenario,
                    simpanan=simpanan, kunci=kunci or _kunci())


def test_hasil_tampil_dari_simpanan_selesai(tmp_path):
    hasil = _jalan(tmp_path, """
return {layar: layarAktif(), benar: teks($('tka-benar')), sisa: teks($('tka-jumlah-kosong')),
  judul: teks(dunia.fokus), permintaan: dunia.permintaan};""",
                   _simpanan(meleset=(1, 2), kosong=(3,), khusus={21: [1, None, None]}))
    assert hasil["layar"] == ["hasil"] and hasil["benar"] == "26" and hasil["judul"] == "Hasil tryout 1"
    assert hasil["sisa"] == "1 soal belum dijawab. 1 soal belum lengkap."
    assert hasil["permintaan"] == [{"alamat": "/tka/kunci/1?s=0123456789ab&ulang=1", "opsi": ["cache", "credentials", "signal"]}]


def test_urutan_layar_hasil_dengan_ajakan_tepat_di_bawah_grafik(tmp_path):
    hasil = _jalan(tmp_path, """
const layar = semua('[data-layar="hasil"]')[0];
const posisi = el => layar.keturunan().indexOf(el);
const ajakan = semua('.tka-t-ajakan', layar)[0];
const grafik = $('tka-kelompok').parentNode;
const saudara = grafik.parentNode.children;
return {urutan: [posisi(semua('img', layar)[0]), posisi($('tka-benar')), posisi(semua('h2', layar)[0]),
    posisi($('tka-saran-judul')), posisi($('tka-kelompok')), posisi(ajakan), posisi($('tka-bahas-judul')),
    posisi($('tka-bahas-kisi')), posisi($('tka-bahas')), posisi($('tka-ulangi'))],
  sesudahGrafik: saudara[saudara.indexOf(grafik) + 1] === ajakan,
  ajakan: teks(ajakan), href: semua('a', ajakan)[0].getAttribute('href')};""", _simpanan(meleset=(1,)))
    assert hasil["urutan"] == sorted(hasil["urutan"]) and -1 not in hasil["urutan"]
    assert hasil["sesudahGrafik"] is True and hasil["href"] == "/daftar?untuk=tka"
    for potongan in ("Simpan bahan TKA-nya", "Tryout 2 dan 3, 4 ringkasan materi, dan panduan untuk Bunda. Gratis.",
                     "Daftar gratis"):
        assert potongan in hasil["ajakan"]


def test_punya_akun_hanya_tombol_kembali_ke_bahan(tmp_path):
    hasil = _jalan(tmp_path, """
const layar = semua('[data-layar="hasil"]')[0];
return {tautan: semua('a', layar).map(a => [teks(a), a.getAttribute('href')]),
  ajakan: semua('.tka-t-ajakan', layar).length};""", _simpanan(), punya_akun=True)
    assert hasil == {"tautan": [["Kembali ke bahan TKA", "/tka/bahan"]], "ajakan": 0}


_SARAN = """
const batang = semua('.tka-t-batang', $('tka-kelompok'));
return {label: $('tka-saran-label').hidden, kelompok: teks($('tka-saran-judul')),
  utama: $('tka-saran-utama').hidden, materi: semua('li', $('tka-saran')).map(teks),
  pesan: teks($('tka-saran-pesan')),
  angka: batang.map(b => teks(semua('span', b)[1])),
  koral: batang.map(b => semua('i', b)[0].className), lebar: batang.map(b => semua('i', b)[0].style.width)};"""


def test_kotak_saran_dan_grafik_menyebut_soal_kosong(tmp_path):
    hasil = _jalan(tmp_path, _SARAN, _simpanan(meleset=(12, 13, 14, 15), kosong=tuple(range(1, 10)),
                                              khusus={21: [1, None, None]}))
    # judul = materi nomor 1; batang yang diwarnai = kelompok materi itu
    assert hasil["label"] is False and hasil["kelompok"] == "Materi 5" and hasil["utama"] is False
    assert 1 <= len(hasil["materi"]) <= 5 and hasil["materi"][0].startswith("Materi 5")
    assert hasil["pesan"] == ""
    assert hasil["angka"] == ["2 dari 11, 9 belum dijawab", "12 dari 17, 1 belum lengkap", "2 dari 2"]
    assert hasil["koral"] == ["", "tka-t-disarankan", ""] and hasil["lebar"][2] == "100%"


def test_tanpa_saran_hanya_pesan(tmp_path):
    hasil = _jalan(tmp_path, _SARAN, _simpanan())
    assert hasil["label"] is True and hasil["utama"] is True and hasil["materi"] == [] and hasil["kelompok"] == ""
    assert hasil["pesan"].startswith("Semua benar.") and hasil["koral"] == ["", "", ""]


def test_kisi_semua_nomor_dengan_empat_status(tmp_path):
    hasil = _jalan(tmp_path, """
const tombol = semua('button', $('tka-bahas-kisi'));
return {jumlah: tombol.length, judul: teks($('tka-bahas-judul')),
  contoh: [1, 2, 3, 21].map(n => [teks(nomor(n)), nomor(n).className, nomor(n).getAttribute('aria-label'),
    nomor(n).getAttribute('aria-pressed'), nomor(n).disabled]),
  kartu: $('tka-bahas').children.length};""",
                   _simpanan(meleset=(2,), kosong=(3,), khusus={21: [1, None, None]}))
    assert hasil["jumlah"] == 30 and hasil["kartu"] == 0
    assert hasil["judul"] == "Lihat 3 soal yang belum tepat"
    assert hasil["contoh"] == [
        ["1", "tka-t-h tka-t-h-benar", "Soal 1, tepat", "false", False],
        ["2", "tka-t-h tka-t-h-keliru", "Soal 2, belum tepat", "false", False],
        ["3", "tka-t-h tka-t-h-kosong", "Soal 3, belum dijawab", "false", False],
        ["21", "tka-t-h tka-t-h-separuh", "Soal 21, belum lengkap", "false", False]]


def test_menekan_nomor_membuka_lalu_menutup(tmp_path):
    hasil = _jalan(tmp_path, """
const lihat = () => [nomor(1).getAttribute('aria-pressed'), nomor(2).getAttribute('aria-pressed'),
  $('tka-bahas').children.length];
const catatan = [];
klik(nomor(1)); catatan.push(lihat());
catatan.push(teks(dunia.fokus), dunia.digulir.length, dunia.digulir[0].elemen === $('tka-bahas').children[0],
  dunia.digulir[0].opsi.block);
klik(nomor(2)); catatan.push(lihat());
klik(nomor(2)); catatan.push(lihat());
return catatan;""", _simpanan())
    assert hasil == [["true", "false", 1], "Soal 1", 1, True, "start", ["false", "true", 1], ["false", "false", 0]]


_KARTU = """
const buka = n => { klik(nomor(n)); return $('tka-bahas').children[0]; };
const isiDari = (k, wadah, tag) => semua(wadah, k).reduce((h, w) => h.concat(semua(tag, w)), []);
const rinci = k => ({teks: teks(k), judul: teks(semua('h4', k)[0]),
  tanda: semua('.tka-t-tanda', k).map(teks),
  kotak: isiDari(k, '.tka-t-banding', 'div').map(d => [d.className, teks(semua('span', d)[0]), teks(semua('b', d)[0])]),
  cara: isiDari(k, '.tka-t-cara', 'li').map(li => [teks(semua('span', li)[0]), teks(semua('b', li)[0])]),
  baris: isiDari(k, '.tka-t-cek', 'li').map(li => [
    teks(semua('b', li)[0]), semua('span', li).map(teks).join(''), semua('small', li).map(teks).join(''),
    teks(semua('em', li)[0]), semua('em', li)[0].className]),
  gambar: semua('.tka-t-gambar', k).map(g => g.innerHTML)});
"""


def test_kartu_pilihan_ganda(tmp_path):
    hasil = _jalan(tmp_path, _KARTU + "return [rinci(buka(5)), rinci(buka(1)), rinci(buka(2))];",
                   _simpanan(meleset=(5,), kosong=(2,), ragu=(5,)))
    meleset, tepat, kosong = hasil
    assert meleset["judul"] == "Soal 5" and meleset["tanda"] == ["Tadi ragu-ragu", "Belum tepat"]
    assert meleset["kotak"] == [["tka-t-jawabanmu", "Jawabanmu", "opsi 5a"],
                                ["tka-t-yang-tepat", "Yang tepat", "opsi 5b"]]
    assert meleset["cara"] == [["Ket awal 5", "6 x 6 = 36"], ["Ket akhir 5", "36 : 6 = 6"]]
    assert meleset["gambar"] == [GAMBAR] and "Tanya 5" in meleset["teks"] and "Caranya" in meleset["teks"]
    assert "Paragraf bahas" not in meleset["teks"]
    assert tepat["kotak"] == [["tka-t-yang-tepat", "Jawabanmu tepat", "opsi 1b"]] and tepat["tanda"] == ["Tepat"]
    assert tepat["gambar"] == []
    assert kosong["kotak"][0] == ["tka-t-jawabanmu", "Jawabanmu", "Belum dijawab"]
    assert kosong["tanda"] == ["Belum dijawab"]


def test_kartu_benar_salah_dan_pilih_banyak(tmp_path):
    hasil = _jalan(tmp_path, _KARTU + "return [rinci(buka(21)), rinci(buka(22)), rinci(buka(26)), rinci(buka(27))];",
                   _simpanan(meleset=(26,), kosong=(27,), khusus={21: [1, 1, None], 22: [1, 0, 1]}))
    bs, bs_tepat, banyak, banyak_kosong = hasil
    assert bs["baris"] == [
        ["opsi 21a", "hitung 21-0", "", "Benar", "tka-t-benar"],
        ["opsi 21b", "hitung 21-1", "Jawabanmu: Benar", "Salah", "tka-t-keliru"],
        ["opsi 21c", "hitung 21-2", "Belum dijawab", "Benar", "tka-t-benar"]]
    assert bs["tanda"] == ["Belum lengkap"] and bs["kotak"] == [] and "Paragraf bahas" not in bs["teks"]
    assert [b[2] for b in bs_tepat["baris"]] == ["", "", ""]
    assert [(b[2], b[3]) for b in banyak["baris"]] == [
        ("", "Benar"), ("Tidak kamu pilih", "Benar"), ("Kamu pilih", "Salah"), ("", "Salah")]
    assert [b[2] for b in banyak_kosong["baris"]] == ["", "", "", ""]


@pytest.mark.parametrize("kunci", (
    _kunci(langkah=[None] * 30),
    {k: v for k, v in _kunci().items() if k != "langkah"},
), ids=("langkah_null", "tanpa_langkah"))
def test_cadangan_ke_bahas_bila_langkah_tidak_ada(tmp_path, kunci):
    hasil = _jalan(tmp_path, _KARTU + "return [rinci(buka(1)), rinci(buka(21))];",
                   _simpanan(meleset=(1, 21)), kunci=kunci)
    pg, bs = hasil
    assert "Paragraf bahas 1" in pg["teks"] and pg["cara"] == [] and len(pg["kotak"]) == 2
    assert "Paragraf bahas 21" in bs["teks"]
    assert [(b[1], b[3]) for b in bs["baris"]] == [("", "Benar"), ("", "Salah"), ("", "Benar")]


def _rusak(no: int, isi) -> list:
    return [isi if s["no"] == no else _langkah(s) for s in BUTIR]


@pytest.mark.parametrize("langkah", (
    "teks", [None] * 29, _rusak(1, []), _rusak(1, ["6"]), _rusak(1, [["satu"]]), _rusak(1, [["ket", 6]]),
    _rusak(21, ["a", "b"]), _rusak(26, ["a", "b", "c", 4]), _rusak(26, {}),
))
def test_langkah_rusak_ditolak(tmp_path, langkah):
    hasil = _jalan(tmp_path, "return {layar: layarAktif(), judul: teks($('tka-muat-judul'))};",
                   _simpanan(), kunci=_kunci(langkah=langkah))
    assert hasil == {"layar": ["muat"], "judul": "Hasil belum bisa diambil"}


_LANJUT = """
const lanjut = () => semua('button', $('tka-bahas').children[0]);
const jalan = [];
klik(nomor(AWAL));
for (let n = 0; n < 3 && lanjut().length; n += 1) {
  jalan.push(teks(lanjut()[0]));
  klik(lanjut()[0]);
}
return {jalan: jalan, fokus: teks(dunia.fokus), gulir: dunia.digulir.length,
  puncak: dunia.digulir[dunia.digulir.length - 1].elemen === $('tka-bahas').children[0],
  ditekan: semua('button', $('tka-bahas-kisi')).filter(b => b.getAttribute('aria-pressed') === 'true').map(teks),
  tombol: lanjut().length};"""


def test_tombol_berikutnya_melompat_ke_yang_belum_tepat_dan_berputar(tmp_path):
    hasil = _jalan(tmp_path, _LANJUT.replace("AWAL", "5"), _simpanan(meleset=(5, 10), kosong=(30,)))
    assert hasil["jalan"] == ["Soal 10 →", "Soal 30 →", "Soal 5 →"]
    assert hasil["fokus"] == "Soal 5" and hasil["ditekan"] == ["5"] and hasil["puncak"] and hasil["gulir"] == 4


def test_tanpa_tombol_bila_tidak_ada_nomor_lain_yang_belum_tepat(tmp_path):
    hasil = _jalan(tmp_path, _LANJUT.replace("AWAL", "5"), _simpanan(meleset=(5,)))
    assert hasil["jalan"] == [] and hasil["tombol"] == 0


def test_semua_tepat_judulnya_lihat_caranya_dan_tanpa_tombol_berikutnya(tmp_path):
    hasil = _jalan(tmp_path, """
klik(nomor(1));
return [teks($('tka-bahas-judul')), semua('button', $('tka-bahas').children[0]).length];""", _simpanan())
    assert hasil == ["Lihat caranya", 0]


def test_ulangi_tetap_minta_konfirmasi(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-ulangi'));
const tanya = [$('tka-ulangi-yakin').hidden, layarAktif()];
klik($('tka-ulangi-ya'));
return [tanya, layarAktif(), dunia.simpanan.size];""", _simpanan())
    assert hasil == [[False, ["hasil"]], ["buka"], 0]


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_tiga_puluh_kartu_data_asli_terbuka(tmp_path, nomor):
    butir = tka_soal.publik(nomor)
    sidik = tka_soal.sidik(nomor)
    isi = P.halaman(nomor, butir, sidik=sidik, sumber="langsung", contoh=False, punya_akun=False)
    simpanan = {"jagomat_tka_%d_%s" % (nomor, sidik): {
        "jawab": [None] * 30, "ragu": [False] * 30, "detik": 1, "posisi": 0, "selesai": True}}
    hasil = jalankan(tmp_path, isi, SKRIP_TRYOUT, BUKA + """
return semua('button', $('tka-bahas-kisi')).map((_, i) => { klik(nomor(i + 1)); return teks($('tka-bahas')); });""",
                     simpanan=simpanan, kunci=tka_soal.kunci(nomor))
    assert len(hasil) == 30 and all(t.startswith("Soal %d" % n) for n, t in enumerate(hasil, 1))


@pytest.mark.parametrize("panjang,ditumpuk", ((24, False), (25, True)))
def test_kotak_pembanding_ditumpuk_bila_jawaban_panjang(tmp_path, panjang, ditumpuk):
    butir = [{**s, "opsi": ["x" * panjang] + s["opsi"][1:]} if s["no"] == 1 else s for s in BUTIR]
    isi = P.halaman(1, butir, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=False)
    hasil = jalankan(tmp_path, isi, SKRIP_TRYOUT, BUKA + """
klik(nomor(1));
return semua('.tka-t-banding', $('tka-bahas'))[0].className;""", simpanan=_simpanan(meleset=(1,)), kunci=_kunci())
    assert ("tka-t-tumpuk" in hasil) is ditumpuk
