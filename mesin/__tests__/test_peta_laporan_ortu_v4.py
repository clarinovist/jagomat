"""Render bagian versi 4 laporan Peta (DRAF): "Aspek berpikir" dan "Jenis kesalahan" di halaman 2, golden v1-v3, escape, mutasi.

Data sintetis saja (tanpa nama anak). Isi dibangun lewat `peta_laporan_snapshot.bangun` dari butir berkunci v4. Mutasi
dijalankan lewat `harian_mutasi_kit.uji_mutasi` pada salinan tmp; berkas repo diperiksa sidiknya sebelum dan sesudah.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_ringkasan_proses as crp  # noqa: E402
import peta_aspek  # noqa: E402
import peta_jenis_kesalahan as pjk  # noqa: E402
import peta_laporan_ortu_pages as halaman  # noqa: E402
import peta_laporan_snapshot as snap  # noqa: E402
import test_peta_laporan_ortu_v3 as t3  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
TES_V4 = "test_peta_laporan_ortu_v4.py"
SALIN_TES = ("harian_mutasi_kit.py", TES_V4, "test_peta_laporan_ortu_v3.py")
BERKAS_ASPEK = "peta_v4_aspek_html.py"
BERKAS_KESALAHAN = "peta_v4_kesalahan_html.py"
CATATAN = "Catatan sintetis untuk uji laporan versi empat."
DURASI = 900
MATERI = ("Berhitung", "Pengukuran", "Geometri datar")
# Pola utama 15 soal: B benar, S salah, - dilewati. Jenis salah: K->konsep (1,5,9), B/N dengan detik < 10 -> cepat (4,10),
# H->langkah (3), E dan B lambat -> teliti (7,11). Tingkat: t1 {1,8,10} 1/3; t2 {2,4,5,11} 1/4; t3 {3,9,12,14} 1/4; t4 3/4.
SIMBOL_UTAMA = "SBSSSBSBSSS-BBB"
DETIK_UTAMA = (30, 20, 40, 5, 25, 15, 50, 18, 33, 8, 44, None, 22, 9, 28)
KODE_UTAMA = ("K", None, "H", "B", "K", None, "E", None, "K", "N", "B", None, None, None, None)
TINGKAT_UTAMA = (1, 2, 3, 2, 2, 4, 4, 1, 3, 1, 2, 3, 4, 3, 4)
ANGKA_UTAMA = {4: "3/4", 3: "1/4", 2: "1/4", 1: "1/3"}
KATA_TERLARANG = (
    "kunci", "jawaban benar", "malrule", "diagnos", "alasan", "sesi_id", "soal_id", "peringkat", "persentil",
    "pasti", "dijamin", "menjamin", "tel:", "wa.me", "/sesi/", "raka", "kode",
)
# Sidik HTML v1-v3 dari kode SEBELUM bagian versi 4 ada (dihitung dari `t3` pada basis bab4175).
# V2 diperbarui 1 Des 2026: 7b5ed5cf menambah kalimat "Ulangi cek kemampuan setelah sekitar 1 bulan" (perubahan disengaja).
HASH_V1_PLAIN = "41f3d538d08b1c3413fa8c80c75e319315653e99bed511712e215d8fded57286"
HASH_V2_PLAIN = "ae02831d90202403aca5e012daa7c8b8a7720cf435a8c48f4efc00238b2a8a74"
HASH_V2_SISTEM = "6fe7c5fbc7ab03cecceaa25ae727a0a4c6b40e7b02060dae498bf859f1155b94"
# Versi 3 berubah SENGAJA 30 Des 2026 (daftar uji): hanya keterangan total waktu. Hash lama tetap menjadi bukti.
HASH_V3_PLAIN = "20ad44501c89818294194c8f2cf336d080ed453c14cedf4b6c762e38c2e4e139"
HASH_V3_SISTEM = "9fc3cf9e72f49fb453ceaefb4e0e2a8d13bdd00ed1e018821d7e174a7df4712e"
HASH_V3_PLAIN_LAMA = "86cf3918f3a0c6a703e65ce7f850f614926209f268e48a1ab241cb2bd23e1322"
HASH_V3_SISTEM_LAMA = "a3254ef3433e08ab803c698ca8cb8edf5dc4d0ab41509a11dbdebe6f88ba1053"


def _sidik(teks: str) -> str:
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def _ringkasan() -> dict:
    return {
        "status": "selesai", "kelas": 4, "skor": 60, "kategori": "Cukup baik", "jumlah_soal": 15,
        "selesai_pada": "2026-11-18 09:00:00", "ringkasan_kuat": ["Berhitung"],
        "ringkasan_perlu": ["Geometri datar"],
        "per_materi": [{"materi": "Berhitung", "benar": 5, "total": 5},
                       {"materi": "Pengukuran", "benar": 2, "total": 5},
                       {"materi": "Geometri datar", "benar": 2, "total": 5}],
        "bahan": "ada", "hari_tersisa": 20,
    }


def _butir(nomor: int, simbol: str, detik, kode, tingkat) -> dict:
    dijawab = simbol != "-"
    benar = int(simbol == "B") if dijawab else None
    jenis = pjk.jenis_kesalahan(kode, detik) if dijawab and benar == 0 else None
    return {"nomor": nomor, "dijawab": dijawab, "benar": benar, "detik": detik, "ganti": 0,
            "materi": MATERI[(nomor - 1) % len(MATERI)], "tingkat": tingkat, "jenis": jenis}


def _isi(simbol=SIMBOL_UTAMA, tingkat=TINGKAT_UTAMA, detik=DETIK_UTAMA, kode=KODE_UTAMA) -> dict:
    soal = [_butir(n, s, d, k, t) for n, (s, d, k, t) in enumerate(zip(simbol, detik, kode, tingkat), start=1)]
    return snap.bangun(_ringkasan(), proses={"soal": soal, "durasi_detik": DURASI})


def _html(isi: dict) -> str:
    return halaman.blok_peta({"isi": isi, "catatan": CATATAN, "diterbitkan": "2026-11-24 15:00:00"})


def _tampak(html: str) -> str:
    """Teks yang dibaca pembaca: tanpa blok style, script, dan noscript, tanpa tag, spasi dirapikan."""
    tanpa_blok = re.sub(r"<(style|script|noscript)\b.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tanpa_blok)).strip()


def _kartu(html: str, id_judul: str) -> str:
    cocok = re.search(r'<section class="[^"]*" aria-labelledby="%s">.*?</section>' % id_judul, html, re.S)
    return cocok.group(0) if cocok else ""


def _bagian_berpikir(html: str) -> str:
    cocok = re.search(r'<div class="ortu-peta-v4-berpikir-st[^"]*">.*?</div>', html, re.S)
    return cocok.group(0) if cocok else ""


def _baris_aspek(html: str) -> list:
    return re.findall(r'<li class="ortu-peta-v4-tingkat-st">(.*?)</li>', _kartu(html, "ortu-peta-v4-h-aspek"), re.S)


def _nama_aspek(baris: str) -> str:
    return re.search(r'<b class="ortu-peta-v4-nama-st">([^<]*)</b>', baris).group(1)


def _angka_aspek(baris: str) -> str:
    return re.search(r'<span class="ortu-peta-v4-angka-st" aria-hidden="true">([^<]*)</span>', baris).group(1)


def _salah_per_label(html: str) -> dict:
    """{label: (jumlah, teks soal)} dari daftar jenis kesalahan."""
    hasil = {}
    for baris in re.findall(r'<li class="ortu-peta-v4-salah-item-st[^"]*">(.*?)</li>',
                            _kartu(html, "ortu-peta-v4-h-salah"), re.S):
        label = re.search(r"<b>([^<]*)</b>", baris).group(1)
        jumlah = re.search(r'<span class="ortu-peta-v4-jml-st">([^<]*)</span>', baris).group(1)
        soal = re.search(r'<span class="ortu-peta-v4-soal-st">([^<]*)</span>', baris)
        hasil[label] = (jumlah, soal.group(1) if soal else "")
    return hasil


# --- golden dan proyeksi ---------------------------------------------------------------------

def test_v1_sampai_v3_tetap_byte_identik_dengan_sebelum_v4():
    assert _sidik(halaman.blok_peta(t3._peta(t3._isi_v1()))) == HASH_V1_PLAIN
    assert _sidik(halaman.blok_peta(t3._peta(t3._isi_v2()))) == HASH_V2_PLAIN
    assert _sidik(halaman.blok_peta(t3._peta(t3._isi_v2(), oleh_sistem=True))) == HASH_V2_SISTEM
    assert _sidik(halaman.blok_peta(t3._peta(t3._isi_v3()))) == HASH_V3_PLAIN
    assert _sidik(halaman.blok_peta(t3._peta(t3._isi_v3(), oleh_sistem=True))) == HASH_V3_SISTEM


def test_v3_hanya_berbeda_keterangan_total_waktu_dari_golden_lama():
    for sistem, lama in ((False, HASH_V3_PLAIN_LAMA), (True, HASH_V3_SISTEM_LAMA)):
        html = halaman.blok_peta(t3._peta(t3._isi_v3(), oleh_sistem=sistem))
        semula, jumlah = re.subn(r"Dari mulai sampai selesai (\d+) soal, termasuk jeda", r"Total waktu untuk \1 soal", html)
        assert jumlah == 1 and _sidik(semula) == lama


def test_v3_tidak_memuat_wrapper_bagian_versi_empat():
    assert "ortu-peta-v4-berpikir-st" not in _html(t3._isi_v3())


def test_v4_semua_tingkat_tanpa_soal_tidak_menampilkan_kartu_v4():
    """LPV-3a: snapshot v4 yang semua templatnya tanpa tingkat tidak menampilkan kartu kosong."""
    isi = {**_isi(), "aspek": [{"tingkat": t, "benar": 0, "total": 0} for t in (1, 2, 3, 4)]}
    html = _html(isi)
    assert "ortu-peta-v4-berpikir-st" not in html
    assert "Aspek berpikir" not in html and "Jenis kesalahan" not in html


def test_v4_tanpa_wrapper_bagian_baru_sama_byte_dengan_proyeksi_v3():
    isi = _isi()
    proyeksi = {k: isi[k] for k in snap.KUNCI_ISI[snap.VERSI_ISI_V3]}
    proyeksi["soal"] = [{k: b[k] for k in crp.KUNCI_SOAL_V3} for b in isi["soal"]]
    proyeksi["versi"] = snap.VERSI_ISI_V3
    tanpa_bagian = re.sub(r'<div class="ortu-peta-v4-berpikir-st[^"]*">.*?</div>', "", _html(isi), flags=re.S)
    # Selisih lain hanya modifier warna meter materi (versi 4 saja, lihat test_peta_v4_cetak_meter.py).
    tanpa_modifier = re.sub(r" ortu-peta-v4-meter-(rendah|sedang|tinggi)-st", "", tanpa_bagian)
    # V4 juga mengganti tombol cetak v3 dengan tautan unduh PDF (lihat test_peta_cetak_webkit.py).
    tanpa_tombol = re.sub(r'<p class="ortu-peta-v3-cetak-baris-st">.*?</p>'
                          r'(?:<noscript><style>[^<]*</style></noscript>)?', '<p>[unduh]</p>',
                          tanpa_modifier, flags=re.S)
    assert tanpa_tombol == re.sub(r'<p class="ortu-peta-v3-cetak-baris-st">.*?</p>'
                                  r'(?:<noscript><style>[^<]*</style></noscript>)?', '<p>[unduh]</p>',
                                  _html(proyeksi), flags=re.S)


# --- isi dan urutan ------------------------------------------------------------------------------

def test_v4_memuat_dua_seksi_di_halaman_dua_sebelum_cara_mengerjakan():
    html = _html(_isi())
    posisi = [html.index(judul) for judul in (">Aspek berpikir<", ">Jenis kesalahan<", ">Cara mengerjakan<")]
    assert posisi == sorted(posisi)
    assert html.index('class="ortu-peta-v3-halaman2-st"') < posisi[0]


def test_aspek_urut_dari_menalar_ke_mengingat_dengan_benar_per_total():
    baris = _baris_aspek(_html(_isi()))
    assert [_nama_aspek(b) for b in baris] == ["Menalar", "Menerapkan", "Memahami", "Mengingat"]
    assert [_angka_aspek(b) for b in baris] == [ANGKA_UTAMA[t] for t in (4, 3, 2, 1)]
    assert "3 dari 4 benar" in _tampak(baris[0])


def test_kesalahan_jumlah_dan_nomor_soal_sesuai_jawaban_salah():
    isi = _isi()
    salah = _salah_per_label(_html(isi))
    assert salah == {
        "Belum paham konsep": ("3", "Soal 1, 5, 9."),
        "Dijawab terlalu cepat": ("2", "Soal 4, 10."),
        "Langkah keliru": ("1", "Soal 3."),
        "Kurang teliti": ("2", "Soal 7, 11."),
    }
    jawaban_salah = sum(1 for b in isi["soal"] if b["benar"] == 0)
    assert jawaban_salah == 8 == sum(int(j) for j, _ in salah.values())
    assert "8 jawaban salah, dikelompokkan menurut penyebabnya." in _tampak(_kartu(_html(isi), "ortu-peta-v4-h-salah"))


def test_kalimat_keterangan_cepat_memakai_ambang_dari_konstanta():
    teks = _tampak(_kartu(_html(_isi()), "ortu-peta-v4-h-salah"))
    assert "Di bawah %d detik, kemungkinan menebak." % pjk.AMBANG_CEPAT_DETIK in teks


# --- kalimat "Artinya" ------------------------------------------------------------------------------

def test_artinya_menyebut_tingkat_tertinggi_dan_terendah_dengan_seri_ke_tingkat_rendah():
    teks = _tampak(_kartu(_html(_isi()), "ortu-peta-v4-h-aspek"))
    assert ("Artinya: hasil paling kuat ada di tingkat Menalar, dan paling perlu dilatih di tingkat Memahami."
            in teks)


def test_artinya_satu_tingkat_aktif_tidak_membandingkan():
    isi = _isi(tingkat=(1, 1, 1) + (None,) * 12)
    teks = _tampak(_kartu(_html(isi), "ortu-peta-v4-h-aspek"))
    assert "Artinya: baru ada soal di tingkat Mengingat, jadi belum cukup untuk membandingkan tingkat lain." in teks


def test_artinya_semua_tingkat_sama_rasio_menyebut_sama():
    isi = _isi(simbol="BBBBSSSSBBBSSSS", tingkat=(1, 2, 3, 4, 1, 2, 3, 4) + (None,) * 7)
    html = _html(isi)
    assert "Artinya: hasil di setiap tingkat sama." in _tampak(html)
    assert [_angka_aspek(b) for b in _baris_aspek(html)] == ["1/2", "1/2", "1/2", "1/2"]


def test_artinya_semua_benar_menyebut_sudah_benar():
    isi = _isi(simbol="B" * 15)
    assert "Artinya: semua soal di setiap tingkat sudah benar." in _tampak(_html(isi))


def test_artinya_tanpa_jawaban_benar_menyebut_belum_ada():
    isi = _isi(simbol="S" * 15)
    assert "Artinya: belum ada jawaban benar di tingkat mana pun." in _tampak(_html(isi))


# --- kondisi kosong dan sembunyi --------------------------------------------------------------

def test_aspek_total_nol_semua_tingkat_tanpa_soal_sembunyikan_kedua_kartu():
    """LPV-3a: semua templat tanpa tingkat = tidak ada aspek maupun jenis kesalahan yang ditampilkan."""
    html = _html(_isi(tingkat=(None,) * 15))
    assert "Aspek berpikir" not in _tampak(html)
    assert "Jenis kesalahan" not in _tampak(html)


def test_tingkat_tanpa_soal_ditulis_teks_tanpa_meter_nol():
    tanpa_empat = tuple(3 if t == 4 else t for t in TINGKAT_UTAMA)
    html = _html(_isi(tingkat=tanpa_empat))
    baris_menalar = _baris_aspek(html)[0]
    assert "Belum ada soal di tingkat ini." in _tampak(baris_menalar)
    assert 'max="0"' not in html


def test_nol_jawaban_salah_tampilkan_kalimat_positif_tanpa_daftar():
    html = _html(_isi(simbol="B" * 12 + "-" * 3, detik=DETIK_UTAMA[:12] + (None,) * 3))
    seksi = _kartu(html, "ortu-peta-v4-h-salah")
    assert "Semua jawaban yang diisi sudah benar." in _tampak(seksi)
    assert "<svg" not in seksi and "ortu-peta-v4-salah-item-st" not in seksi


def test_satu_jenis_dominan_segmen_tunggal_dan_jenis_lain_nol():
    html = _html(_isi(simbol="S" * 15, kode=("K",) * 15, detik=(30,) * 15))
    seksi = _kartu(html, "ortu-peta-v4-h-salah")
    assert _salah_per_label(html)["Belum paham konsep"] == ("15", "Soal 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15.")
    assert len(re.findall(r"<rect ", seksi)) == 1
    assert seksi.count('class="ortu-peta-v4-salah-item-st ortu-peta-v4-nol-st"') == 3
    assert "Tidak ada soal dengan jenis ini." in _tampak(seksi)


# --- escape, label dari konstanta, dan gaya ----------------------------------------------------

def test_label_dibaca_saat_render_dan_di_escape(monkeypatch):
    monkeypatch.setitem(pjk.LABEL_JENIS_KESALAHAN, "konsep", "<b>Ujian & uji</b>")
    monkeypatch.setitem(peta_aspek.NAMA_TINGKAT, 4, "<i>Nalar</i>")
    html = _html(_isi())
    assert "&lt;b&gt;Ujian &amp; uji&lt;/b&gt;" in html and "&lt;i&gt;Nalar&lt;/i&gt;" in html
    assert "<b>Ujian" not in html and "<i>Nalar" not in html


def test_bagian_v4_tanpa_style_inline_dan_skrip():
    bagian = _bagian_berpikir(_html(_isi()))
    assert bagian
    assert 'style="' not in bagian and "<script" not in bagian and "<style" not in bagian


def test_bagian_v4_tanpa_kata_terlarang_dan_tanpa_nama_anak():
    teks = _tampak(_bagian_berpikir(_html(_isi()))).lower()
    assert teks
    for kata in KATA_TERLARANG:
        assert kata not in teks, kata


def test_kelas_v4_dan_v3_yang_dipakai_terdefinisi_di_gaya():
    import peta_style_laporan_v3 as gaya3
    import peta_style_laporan_v4 as gaya4
    css = gaya3.GAYA_PETA_V3 + gaya4.GAYA_PETA_V4
    kelas = set()
    for daftar in re.findall(r'class="([^"]+)"', _bagian_berpikir(_html(_isi()))):
        kelas.update(k for k in daftar.split() if k.startswith(("ortu-peta-v4-", "ortu-peta-v3-")))
    assert kelas
    for nama in kelas:
        assert "." + nama in css, nama


def test_css_v4_tanpa_hex_rgba_important_dan_cetak_tidak_terpotong():
    import peta_style_laporan_v4 as gaya4
    sumber = Path(gaya4.__file__).read_text(encoding="utf-8")
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sumber)
    css = gaya4.GAYA_PETA_V4
    assert "!important" not in css
    assert "@media print" in css and "break-inside: avoid" in css
    assert ".ortu-peta-v4-tingkat-st" in css and ".ortu-peta-v4-salah-item-st" in css


# --- mutasi (salinan tmp; berkas repo diperiksa sidiknya) -------------------------------------

def _uji_mutasi_repo_utuh(tmp_path: Path, berkas: str, ganti: list, tes: str) -> None:
    sumber = AKAR / "mesin" / berkas
    sidik_awal = _sidik(sumber.read_text(encoding="utf-8"))
    uji_mutasi(tmp_path, berkas, ganti, TES_V4, tes, SALIN_TES)
    assert _sidik(sumber.read_text(encoding="utf-8")) == sidik_awal


def test_mutasi_urutan_tingkat_tertangkap(tmp_path):
    _uji_mutasi_repo_utuh(
        tmp_path, BERKAS_ASPEK,
        [('sorted(aspek, key=lambda b: b["tingkat"], reverse=True)',
          'sorted(aspek, key=lambda b: b["tingkat"])')],
        "test_aspek_urut_dari_menalar_ke_mengingat_dengan_benar_per_total")


def test_mutasi_seri_terendah_tertangkap(tmp_path):
    _uji_mutasi_repo_utuh(
        tmp_path, BERKAS_ASPEK,
        [('min(aktif, key=lambda baris: (_rasio(baris), baris["tingkat"]))',
          'min(aktif, key=lambda baris: (_rasio(baris), -baris["tingkat"]))')],
        "test_artinya_menyebut_tingkat_tertinggi_dan_terendah_dengan_seri_ke_tingkat_rendah")


def test_mutasi_escape_label_kesalahan_tertangkap(tmp_path):
    _uji_mutasi_repo_utuh(
        tmp_path, BERKAS_KESALAHAN,
        [('<b>{e(pjk.LABEL_JENIS_KESALAHAN[jenis])}</b>', '<b>{pjk.LABEL_JENIS_KESALAHAN[jenis]}</b>')],
        "test_label_dibaca_saat_render_dan_di_escape")


def test_mutasi_jumlah_dan_nomor_tertukar_tertangkap(tmp_path):
    _uji_mutasi_repo_utuh(
        tmp_path, BERKAS_KESALAHAN,
        [('<span class="ortu-peta-v4-jml-st">{jumlah}</span></li>', '<span class="ortu-peta-v4-jml-st">{soal}</span></li>')],
        "test_kesalahan_jumlah_dan_nomor_soal_sesuai_jawaban_salah")
