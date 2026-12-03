"""Laporan Perkembangan mengikuti mockup Ruang Kerja `laporan-perkembangan.html` (4 Des 2026). Murni render, data sintetis.

Kalimat mockup dipilih dari data: tes ini juga membuktikan kalimat "langkah besar"/"tidak lagi menebak" TIDAK muncul bila
data tidak mendukung, dan ambang dikuasai 4/4 tidak berubah karena tampilan.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import laporan_perkembangan as lp  # noqa: E402
import laporan_perkembangan_bawah as lpb  # noqa: E402
import laporan_perkembangan_materi as lpm  # noqa: E402
from peta_jenis_kesalahan import AMBANG_CEPAT_DETIK  # noqa: E402

PAKET = {"jumlah": 8, "hadir": 6, "tugas": 4, "tugas_terkirim": 3, "bintang": 9, "lencana": [], "topik": ["Pecahan"]}


def _b(materi, awal, akhir, status, dilatih=None):
    return {"materi": materi, "awal": awal, "akhir": akhir, "total": 4, "dilatih": dilatih, "status": status}


BARIS = [_b("Bilangan dasar", 0, 4, lpm.STATUS_DIKUASAI, "Dilatih di sesi 1–5"),
         _b("Pecahan", 0, 2, lpm.STATUS_TERBENTUK, "Dilatih di sesi 6–8"),
         _b("Data & diagram", 1, 2, lpm.STATUS_IKUT_NAIK, lpm.COPY_BELUM_DILATIH),
         _b("Pengukuran", 1, 1, lpm.STATUS_TETAP, lpm.COPY_BELUM_DILATIH),
         _b("Geometri", 4, 4, lpm.STATUS_DIKUASAI, lpm.COPY_BELUM_DILATIH)]


def _perilaku(cepat_awal=3, cepat_akhir=0, ganti=(1, 4), detik=(1500, 1680), lewat=(1, 0)):
    return ({"dilewati": lewat[0], "jumlah": 20, "cepat": cepat_awal, "ganti": ganti[0], "maks_ganti": 1,
             "durasi_detik": detik[0]},
            {"dilewati": lewat[1], "jumlah": 20, "cepat": cepat_akhir, "ganti": ganti[1], "maks_ganti": 1,
             "durasi_detik": detik[1]})


def _aspek(awal, akhir):
    return ([{"tingkat": t, "benar": b, "total": 5} for t, b in awal],
            [{"tingkat": t, "benar": b, "total": 5} for t, b in akhir])


def _data(awal=25, akhir=60, baris=BARIS, lengkap=None, guru="Kak Mutia"):
    perlu = [b["materi"] for b in baris or [] if b["akhir"] < 4]
    return {"awal": {"skor": awal, "kategori": "Perlu pendampingan", "selesai_pada": "2026-11-14T02:00:00",
                     "ringkasan": {"kuat": [], "perlu": [b["materi"] for b in baris or []]}},
            "akhir": {"skor": akhir, "kategori": "Berkembang", "selesai_pada": "2026-12-26T02:00:00",
                      "ringkasan": {"kuat": [b["materi"] for b in baris or [] if b["akhir"] >= 4], "perlu": perlu}},
            "paket": PAKET, "guru": guru,
            "per_materi": {"baris": baris, "berikutnya": "setelah 8 sesi lagi, untuk melihat apakah Pecahan sudah dikuasai.",
                           "kelas": 4} if baris else None,
            "lengkap": lengkap}


def _lengkap(perilaku=None, aspek=None, catatan=None):
    return {"riwayat": [], "aspek": aspek, "perilaku": perilaku, "catatan": catatan}


def test_kepala_memuat_nama_guru_kelas_dan_tombol_unduh():
    isi = lp.kartu_html(_data(), "Raka")
    assert '<h2 id="judul-perkembangan">Laporan Perkembangan <span>Raka</span></h2>' in isi
    assert "Cek 14 Nov → cek ulang 26 Des · setelah 8 sesi bersama Kak Mutia · Kelas 4 SD" in isi
    assert "Unduh PDF" in isi and "data-peta-cetak" in isi


def test_jumlah_soal_benar_dari_baris_per_materi_dan_cadangan_tanpa_per_materi():
    assert "Soal benar naik dari <b>6</b> menjadi <b>13</b> dari 20." in lp.kartu_html(_data(), "Raka")
    assert "Naik 35 poin dari cek pertama." in lp.kartu_html(_data(baris=None), "Raka")


def test_kalimat_sapaan_dari_data_dan_menebak_hanya_bila_data_mendukung():
    dengan = lp.kartu_html(_data(lengkap=_lengkap(perilaku=_perilaku())), "Raka")
    assert ("Bilangan dasar yang dulu belum dikuasai sekarang benar semua. Pecahan mulai terbentuk, dan Raka tidak lagi "
            "menebak asal.") in dengan
    tanpa = lp.kartu_html(_data(lengkap=_lengkap(perilaku=_perilaku(cepat_awal=2, cepat_akhir=1))), "Raka")
    assert "tidak lagi menebak" not in tanpa and "Pecahan mulai terbentuk." in tanpa


def test_tetap_kuat_hanya_bila_penuh_di_kedua_cek_ambang_dikuasai_tidak_berubah():
    isi = lp.kartu_html(_data(), "Raka")
    assert "Tetap kuat" in isi and "Sudah kuat sejak awal" in isi  # Geometri 4 -> 4
    tiga = lp.kartu_html(_data(baris=[_b("Geometri", 3, 3, lpm.STATUS_TETAP, lpm.COPY_BELUM_DILATIH)]), "Raka")
    assert "Tetap kuat" not in tiga and ">Tetap<" in tiga  # 3 dari 4 bukan dikuasai


def test_grafik_menambah_titik_cek_berikutnya_tanpa_menambah_titik_data():
    isi = lp.kartu_html(_data(), "Raka")
    assert isi.count("<circle") == 2 and 'class="lp-grafik-nanti"' in isi and ">cek berikutnya<" in isi
    assert "Garis ini bertambah setiap kali Raka cek ulang." in isi


def test_aspek_berpikir_urut_menalar_dulu_dengan_status_dan_kenaikan_terbesar():
    aspek = _aspek([(1, 3), (2, 1), (3, 1), (4, 0)], [(1, 4), (2, 3), (3, 3), (4, 2)])
    isi = lp.kartu_html(_data(lengkap=_lengkap(aspek=aspek)), "Raka")
    daftar = isi.split('class="lp-materi lp-aspek-daftar"', 1)[1].split("</ul>", 1)[0]
    assert daftar.index("Menalar") < daftar.index("Menerapkan") < daftar.index("Memahami") < daftar.index("Mengingat")
    assert "Soal cerita" in daftar and "Fakta dan istilah" in daftar
    assert ">Mulai bisa<" in daftar and daftar.count(">Naik<") == 3
    assert "Soal benar dari 5 soal per tingkat. Kenaikan terbesar ada di memahami, menerapkan dan menalar." in isi
    turun = lp.kartu_html(_data(lengkap=_lengkap(aspek=_aspek([(1, 3)], [(1, 2)]))), "Raka")
    assert ">Turun<" in turun and "Kenaikan terbesar" not in turun


def test_ubin_perilaku_memakai_ambang_menebak_dan_kalimat_netral_bila_tidak_membaik():
    isi = lp.kartu_html(_data(lengkap=_lengkap(perilaku=_perilaku())), "Raka")
    assert f"Menebak (di bawah {AMBANG_CEPAT_DETIK} detik)" in isi and "<s>3</s> → <em>0 soal</em>" in isi
    assert "Tidak ada lagi soal yang dijawab asal." in isi and "<s>25</s> → <em>28 menit</em>" in isi
    assert "Sedikit lebih lama, dengan lebih sedikit jawaban asal." in isi and "papan coret" not in isi.lower()
    buruk = lp.kartu_html(_data(lengkap=_lengkap(perilaku=_perilaku(1, 2, (3, 1), (900, 600), (0, 2)))), "Raka")
    assert "Masih ada soal yang dijawab cepat tanpa menghitung." in buruk and "Masih ada soal yang dilewati." in buruk
    assert "Lebih cepat dari cek pertama." in buruk and "Mulai mengecek" not in buruk


def test_kartu_guru_inisial_tanpa_sapaan_kehadiran_dan_catatan():
    assert lpb.inisial("Kak Mutia") == "M" and lpb.inisial("Bu  sari") == "S" and lpb.inisial("") == "G"
    isi = lp.kartu_html(_data(lengkap=_lengkap(catatan={"teks": "Rajin <b>mencoba</b>."})), "Raka")
    assert 'id="lp-h-guru">Catatan Kak Mutia<' in isi and "Guru les Raka · paket 8 sesi" in isi
    assert "Kehadiran 6 dari 8 sesi" in isi and isi.count('class="lp-h-ya"') == 6
    assert "Rajin &lt;b&gt;mencoba&lt;/b&gt;." in isi and "Tugas dikirim 3 dari 4 · 9 bintang" in isi
    assert 'id="lp-h-guru">Selama paket<' in lp.kartu_html(_data(), "Raka")


def test_urutan_berikutnya_tuntas_bercentang_lalu_bernomor_dengan_deskripsi():
    isi = lp.kartu_html(_data(), "Raka")
    urut = isi.split('class="lp-urutan"', 1)[1].split("</ol>", 1)[0]
    assert urut.index("Bilangan dasar") < urut.index("Pecahan") and "Selesai di paket ini." in urut
    assert '<span class="lp-no">1</span><span><b>Pecahan</b><small>Menyamakan penyebut' in urut
    # Materi 3/4 (bukan "perlu" di ringkasan) tetap masuk urutan karena belum dikuasai.
    assert "Data &amp; diagram" in urut and "Pengukuran" in urut
    assert "Geometri" not in urut  # sudah kuat sejak awal: bukan "tuntas di paket ini"
    semua = lp.kartu_html(_data(baris=[_b("Geometri", 4, 4, lpm.STATUS_DIKUASAI)]), "Raka")
    assert lpb.COPY_SEMUA_KUAT in semua


def test_deskripsi_urutan_mengikuti_kelas_cek_ulang():
    kelas1 = lp.kartu_html({**_data(), "per_materi": {**_data()["per_materi"], "kelas": 1}}, "Raka")
    assert "Menyamakan penyebut" not in kelas1 and "Mengubah satuan" not in kelas1
    assert "Membandingkan panjang dan berat, lalu urutan waktu." in kelas1
    tanpa = lp.kartu_html({**_data(), "per_materi": {**_data()["per_materi"], "kelas": None}}, "Raka")
    urut = tanpa.split('class="lp-urutan"', 1)[1].split("</ol>", 1)[0]
    assert "<small>" not in urut.split("lp-selesai", 1)[1].split("</li>", 1)[1]


def test_masih_dari_ringkasan_saja_bila_tanpa_per_materi():
    data = {**_data(baris=None), "akhir": {**_data()["akhir"], "ringkasan": {"kuat": [], "perlu": ["Pecahan"]}}}
    urut = lp.kartu_html(data, "Raka").split('class="lp-urutan"', 1)[1].split("</ol>", 1)[0]
    assert "Pecahan" in urut and "Pengukuran" not in urut


def test_penutup_langkah_besar_hanya_bila_ada_kemajuan():
    maju = lp.kartu_html(_data(lengkap=_lengkap(perilaku=_perilaku())), "Raka")
    assert "Dari menebak menjadi menghitung dulu. Itu langkah besar, Raka <span>makin jago karena tahu caranya</span>." in maju
    materi = lp.kartu_html(_data(), "Raka")
    assert "Bilangan dasar sekarang dikuasai. Itu langkah besar" in materi
    mundur = lp.kartu_html(_data(awal=60, akhir=50, baris=[_b("Pecahan", 2, 1, lpm.STATUS_TURUN)]), "Raka")
    assert "langkah besar" not in mundur and lpb.COPY_PENUTUP_NETRAL in mundur and "Tim Jagomat" in mundur


def test_catatan_kaki_menyebut_jumlah_soal_tanggal_dan_catatan_guru():
    isi = lp.kartu_html(_data(lengkap=_lengkap(catatan={"teks": "x"})), "Raka")
    assert "Laporan otomatis dari dua kali cek kemampuan (20 soal, 14 Nov dan 26 Des) ditambah catatan guru." in isi
    assert "ditambah catatan guru" not in lp.kartu_html(_data(), "Raka")
