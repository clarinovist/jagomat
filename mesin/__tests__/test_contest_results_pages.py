"""Halaman hasil rinci anak dan kartu soal bersama (unit): jawaban, kunci, pembahasan, escape, tanpa label kesalahan."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_results as R  # noqa: E402
import contest_results_pages as RP  # noqa: E402
import contest_store as K  # noqa: E402

SVG_SOAL = '<svg id="gambar-uji" viewBox="0 0 10 10"><circle cx="5" cy="5" r="4"/></svg>'
SVG_PILIHAN = ['<svg id="pilihan-%s" viewBox="0 0 10 10"><rect width="9" height="9"/></svg>' % h for h in "abcd"]
KESALAHAN = "memilih angka terkecil padahal diminta yang terbesar"


def _butir(**ubah):
    dasar = dict(nomor=3, topik="bilangan", jenis="pg", tingkat=1, template_id="bil_uji", teks="Berapa 2 + 3?", svg="",
                 pilihan=("4", "5", "6", "7"), gambar_pilihan=("", "", "", ""), jawaban="B", jawaban_teks="5", kunci="5",
                 kunci_huruf="B", benar=True, kesalahan=None, pembahasan=("2 + 3 = 5.", "Jadi 5."), inggris=False)
    return R.ButirRinci(**{**dasar, **ubah})


def _salah(**ubah):
    dasar = dict(jawaban="A", jawaban_teks="4", benar=False, kesalahan=KESALAHAN)
    return _butir(**{**dasar, **ubah})


def _isian(**ubah):
    dasar = dict(jenis="isian", pilihan=(), gambar_pilihan=(), jawaban="12", jawaban_teks="12", kunci="12",
                 kunci_huruf=None, benar=True)
    return _butir(**{**dasar, **ubah})


def _hasil(butir=None, status="dikumpul", mulai=1_800_000_000, selesai=1_800_000_330):
    butir = tuple(butir if butir is not None else [_butir(nomor=1), _salah(nomor=2)])
    sesi = K.SesiRingkas(id=7, siswa_id=1, status=status, mulai_epoch=mulai, batas_epoch=mulai + 900, selesai_epoch=selesai)
    return R.HasilRinci(sesi=sesi, nilai=sum(1 for b in butir if b.benar), jumlah_soal=len(butir),
                        waktu_terpakai_detik=selesai - mulai,
                        per_topik=(R.NilaiTopik("bilangan", 1, 2),), butir=butir)


def _halaman(**kw):
    return RP.halaman_hasil_anak(_hasil(**kw)).decode()


def _kartu(butir, **kw):
    return RP.kartu_soal(butir, **kw)


# --- judul, nilai, waktu (teks yang dipakai tes Tahap 2) -----------------------------------

@pytest.mark.parametrize("status,pola_h1", [("dikumpul", r'<h1 class="judul">Sesi selesai!</h1>'),
                                                   ("waktu_habis", r'<h1 class="hl-habis"><svg[^>]*>.*?</svg>Waktu habis!</h1>')])
def test_judul_nilai_dan_waktu_memakai_teks_tahap_dua(status, pola_h1):
    isi = _halaman(status=status)

    assert re.search(pola_h1, isi, flags=re.S)
    assert '<p class="angka-besar"><span class="sr-saja">Nilai: </span>1<small>/2</small></p>' in isi and "Waktu 5 menit" in isi
    assert 'action="/murid/lomba/mulai"' in isi and "Latihan lagi" in isi


def test_ubin_nilai_per_topik_menampilkan_angka_benar_per_total_dan_bintang():
    isi = _halaman()

    assert '<ul class="hl-ubin-topik">' in isi and '<span class="hl-ubin-nama">Bilangan</span>' in isi
    assert '<span class="sr-saja">1 dari 2 benar, 1 bintang</span>' in isi
    assert 'class="hl-topik-nama"' not in isi


@pytest.mark.parametrize("benar,total,bintang", [(3, 3, 3), (2, 3, 2), (1, 3, 1), (0, 4, 1), (2, 2, 3)])
def test_bintang_per_topik_memakai_aturan_bintang_tugas_guru(benar, total, bintang):
    isi = RP.daftar_topik((R.NilaiTopik("bilangan", benar, total),), tampil_bintang=True)

    assert f'<span class="hl-bintang" role="img" aria-label="{bintang} bintang">{RP.BINTANG * bintang}</span>' in isi


def test_bintang_per_topik_tidak_tampil_bila_tidak_diminta_atau_topik_tanpa_soal():
    assert "hl-bintang" not in RP.daftar_topik((R.NilaiTopik("bilangan", 2, 3),))
    assert "hl-bintang" not in RP.daftar_topik((R.NilaiTopik("bilangan", 0, 0),), tampil_bintang=True)


def test_halaman_anak_memuat_bintang_per_topik_dan_tetap_memuat_pembahasan_dan_kunci():
    isi = _halaman()

    assert 'aria-label="1 bintang"' in isi and "Pembahasan" in isi and "Jawaban yang benar" in isi


@pytest.mark.parametrize("nilai,jumlah,kalimat", [
    (9, 10, "Hebat!"), (8, 10, "Hebat!"), (7, 10, "Bagus!"), (5, 10, "Bagus!"), (4, 10, "Tidak apa-apa."), (0, 10, "Tidak apa-apa."),
])
def test_kalimat_semangat_netral_menurut_persen_benar(nilai, jumlah, kalimat):
    assert RP.pesan_semangat(nilai, jumlah).startswith(kalimat)


def test_nada_halaman_tidak_memberi_label_bodoh_atau_peringkat():
    isi = _halaman(butir=[_salah(nomor=n) for n in range(1, 11)]).lower()

    assert not any(kata in isi for kata in ("bodoh", "peringkat", "ranking", "juara", "gagal", "payah"))


# --- kartu soal -----------------------------------------------------------------------------

def test_kartu_benar_menampilkan_jawabanmu_dengan_tanda_dan_teks_aksesibel_tanpa_jawaban_yang_benar():
    kartu = _kartu(_butir())

    assert "Jawabanmu: <strong>B. 5</strong>" in kartu
    assert '<span class="hl-status hl-benar"><span aria-hidden="true">✓</span> benar</span>' in kartu
    assert "Jawaban yang benar" not in kartu


def test_kartu_salah_menampilkan_jawaban_yang_benar_huruf_dan_teks():
    kartu = _kartu(_salah())

    assert "Jawabanmu: <strong>A. 4</strong>" in kartu and "Jawaban yang benar: <strong>B. 5</strong>" in kartu
    assert '<span aria-hidden="true">✗</span> salah' in kartu


def test_kartu_tidak_dijawab_menyebut_status_dan_jawaban_yang_benar():
    kartu = _kartu(_butir(jawaban=None, jawaban_teks=None, benar=False))

    assert "tidak dijawab" in kartu and "Jawabanmu: <strong>belum diisi</strong>" in kartu
    assert "Jawaban yang benar: <strong>B. 5</strong>" in kartu


def test_pilihan_ganda_menampilkan_empat_pilihan_dengan_penanda_pilihanmu_dan_jawaban_benar():
    kartu = _kartu(_salah())

    pilihan = re.findall(r'<li class="(hl-pilih[^"]*)"><span class="hl-huruf">([A-D])</span>.*?<span class="hl-tanda">(.*?)</span></li>',
                         kartu)
    assert [(kelas, huruf) for kelas, huruf, _ in pilihan] == [
        ("hl-pilih hl-dipilih", "A"), ("hl-pilih hl-kunci", "B"), ("hl-pilih", "C"), ("hl-pilih", "D")]
    assert [t for _, _, t in pilihan] == ["Pilihanmu", "Jawaban benar", "", ""]


def test_pilihan_yang_dipilih_benar_menyatukan_dua_penanda():
    kartu = _kartu(_butir())

    assert '<span class="hl-tanda">Pilihanmu · Jawaban benar</span>' in kartu
    assert 'class="hl-pilih hl-dipilih hl-kunci"' in kartu


def test_pilihan_bergambar_menampilkan_svg_pilihan_sekali_dan_teks_huruf_tanpa_isi_pilihan():
    butir = _salah(pilihan=("teks-a", "teks-b", "teks-c", "teks-d"), gambar_pilihan=tuple(SVG_PILIHAN))

    kartu = _kartu(butir)

    assert all(kartu.count(svg) == 1 for svg in SVG_PILIHAN)
    assert "teks-a" not in kartu and "Jawaban yang benar: <strong>B</strong>" in kartu


def test_svg_soal_disisipkan_sekali_apa_adanya():
    assert _kartu(_butir(svg=SVG_SOAL)).count(SVG_SOAL) == 1


def test_soal_isian_menampilkan_jawaban_angka_dan_kunci_tanpa_daftar_pilihan():
    kartu = _kartu(_isian(jawaban="13", jawaban_teks="13", benar=False))

    assert "Jawabanmu: <strong>13</strong>" in kartu and "Jawaban yang benar: <strong>12</strong>" in kartu
    assert "hl-pilihan" not in kartu


def test_pembahasan_berupa_daftar_bernomor_dengan_isi_di_escape():
    kartu = _kartu(_butir(pembahasan=("a < b & c", "<script>x</script>")))

    assert '<ol class="hl-bahas"><li>a &lt; b &amp; c</li><li>&lt;script&gt;x&lt;/script&gt;</li></ol>' in kartu
    assert "<script" not in kartu


def test_tanpa_pembahasan_tidak_ada_daftar_pembahasan():
    assert "Pembahasan" not in _kartu(_butir(pembahasan=()))


def test_teks_soal_topik_dan_jawaban_isian_di_escape():
    butir = _isian(teks='<b onclick="x">Tia & "Budi"</b>', jawaban='"><i>1</i>', kunci="<u>9</u>", benar=False)

    kartu = _kartu(butir)

    assert "&lt;b onclick=&quot;x&quot;&gt;Tia &amp; &quot;Budi&quot;&lt;/b&gt;" in kartu
    assert "<b onclick" not in kartu and "<i>1</i>" not in kartu and "<u>9</u>" not in kartu
    assert "&lt;u&gt;9&lt;/u&gt;" in kartu


def test_topik_tak_dikenal_tetap_di_escape():
    assert "&lt;x&gt;" in _kartu(_butir(topik="<x>")) and "<x>" not in _kartu(_butir(topik="<x>"))


# --- label kesalahan hanya untuk guru --------------------------------------------------------

def test_halaman_anak_tidak_pernah_memuat_label_kesalahan_pengecoh():
    isi = _halaman(butir=[_salah(nomor=n) for n in range(1, 4)])

    assert KESALAHAN not in isi and "Kemungkinan kesalahan" not in isi and "kesalahan" not in isi.lower().replace("salah", "")


def test_kartu_untuk_anak_default_tidak_memuat_kesalahan_dan_untuk_guru_memuatnya_di_escape():
    butir = _salah(kesalahan='memilih <b>kecil</b> & "lupa"')

    anak = _kartu(butir)
    guru = _kartu(butir, untuk_guru=True)

    assert "Kemungkinan kesalahan" not in anak and "kecil" not in anak
    assert 'Kemungkinan kesalahan: memilih &lt;b&gt;kecil&lt;/b&gt; &amp; &quot;lupa&quot;' in guru
    assert "Jawaban anak:" in guru and "Pilihan anak" in guru and "Jawabanmu" not in guru


def test_kartu_guru_tanpa_kesalahan_bila_jawaban_benar_atau_kosong_atau_isian():
    for butir in (_butir(), _butir(jawaban=None, jawaban_teks=None, benar=False), _isian(benar=False)):
        assert "Kemungkinan kesalahan" not in _kartu(butir, untuk_guru=True)


# --- markup aman -----------------------------------------------------------------------------

def test_halaman_tanpa_skrip_penangan_kejadian_atau_tautan_luar():
    isi = _halaman()

    assert "<script" not in isi and not re.search(r"\son[a-z]+\s*=", isi, re.I)
    assert "fetch(" not in isi and "XMLHttpRequest" not in isi


def test_halaman_memuat_gaya_hasil_dan_tidak_memakai_gaya_inline_atribut():
    isi = _halaman()

    assert ".hl-soal" in isi and ' style="' not in re.sub(r"<img[^>]*>", "", isi)  # hanya <img> maskot memakai style


def test_sepuluh_kartu_memakai_id_judul_unik_untuk_aksesibilitas():
    isi = _halaman(butir=[_butir(nomor=n) for n in range(1, 11)])

    ids = re.findall(r'<h3 class="hl-judul" id="(soal-\d+)"', isi)
    assert ids == [f"soal-{n}" for n in range(1, 11)]
    assert len(re.findall(r'aria-labelledby="soal-\d+"', isi)) == 10


def test_halaman_anak_tidak_membuka_id_templat_atau_tingkat_soal():
    isi = re.sub(r"<style>.*?</style>", "", _halaman(butir=[_butir(template_id="bil_rahasia_uji", tingkat=3)]), flags=re.S)

    assert "bil_rahasia_uji" not in isi and "rahasia uji" not in isi and "tingkat" not in isi.lower()


# --- ringkasan, peta nomor, kelompok soal (hasil anak) ---------------------------------------

def _sepuluh(salah=(), kosong=()):
    butir = []
    for n in range(1, 11):
        if n in kosong:
            butir.append(_butir(nomor=n, jawaban=None, jawaban_teks=None, benar=False))
        elif n in salah:
            butir.append(_salah(nomor=n))
        else:
            butir.append(_butir(nomor=n))
    return butir


def _tanpa_gaya(isi):
    return re.sub(r"<style>.*?</style>", "", isi, flags=re.S)


def _blok_bintang_besar(isi):
    """Isi blok bintang besar hasil anak; ubin per topik juga memakai nyala/padam, jadi tidak ikut dihitung."""
    return re.search(r'<p class="hl-bintang-besar"[^>]*>(.*?)</p>', isi, flags=re.S).group(1)


@pytest.mark.parametrize("benar,nyala", [(10, 3), (9, 3), (8, 2), (7, 2), (5, 1), (4, 1), (0, 1)])
def test_bintang_hasil_menurut_persen_benar(benar, nyala):
    butir = _sepuluh(salah=range(benar + 1, 11))

    isi = _halaman(butir=butir)

    blok = _blok_bintang_besar(isi)
    assert blok.count('class="nyala"') == nyala and blok.count('class="padam"') == 3 - nyala
    assert f'aria-label="{nyala} bintang"' in isi


@pytest.mark.parametrize("naik", [False, True])
def test_naik_tidak_mengubah_jumlah_bintang_hasil(naik):
    butir = _sepuluh(salah=range(8, 11))

    isi = RP.halaman_hasil_anak(_hasil(butir=butir), "Naik 2 dari latihan sebelumnya", naik).decode()

    assert _blok_bintang_besar(isi).count('class="nyala"') == 2


def test_hasil_anak_tidak_memuat_maskot():
    isi = _halaman()

    assert "/aset/maskot-" not in isi and "maskot" not in _tanpa_gaya(isi)


def test_waktu_menyebut_nilai_terbaik_hanya_bila_sesi_ini_terbaik():
    biasa = _halaman()
    terbaik = RP.halaman_hasil_anak(_hasil(), terbaik=True).decode()

    assert "<p>Waktu 5 menit</p>" in biasa and "nilai terbaikmu" not in biasa
    assert "<p>Waktu 5 menit · nilai terbaikmu</p>" in terbaik


def test_bilah_atas_dan_tombol_bawah_menautkan_ke_beranda_murid():
    isi = _halaman()

    assert '<a class="tautan-beranda" href="/murid">' in isi and "Beranda</a></header>" in isi
    assert '<a class="tombol sekunder" href="/murid">Kembali</a>' in isi
    assert isi.index("Latihan lagi") > isi.index("Soal yang benar")


def test_kalimat_banding_tampil_hanya_bila_diberikan():
    tanpa = _halaman()
    dengan = RP.halaman_hasil_anak(_hasil(), "Naik 2 dari latihan sebelumnya").decode()

    assert "hl-banding" not in _tanpa_gaya(tanpa) and "latihan sebelumnya" not in tanpa
    assert '<p class="hl-banding">Naik 2 dari latihan sebelumnya</p>' in dengan


def test_kalimat_banding_di_escape():
    isi = RP.halaman_hasil_anak(_hasil(), '<b>x</b> & "y"').decode()

    assert "&lt;b&gt;x&lt;/b&gt; &amp; &quot;y&quot;" in isi and "<b>x</b>" not in isi


def test_peta_memuat_sepuluh_nomor_bertaut_ke_kartu_dengan_status_benar_salah_kosong():
    isi = _tanpa_gaya(_halaman(butir=_sepuluh(salah={2}, kosong={5})))

    peta = isi[isi.index('<ol class="peta">'):isi.index("</ol>", isi.index('<ol class="peta">'))]
    assert len(re.findall(r'<a class="peta-nomor ', peta)) == 10
    assert re.findall(r'href="#soal-(\d+)"', peta) == [str(n) for n in range(1, 11)]
    assert 'class="peta-nomor hl-salah" href="#soal-2"' in peta and 'class="peta-nomor hl-kosong-jawab" href="#soal-5"' in peta
    assert peta.count("hl-benar") == 8
    assert "salah</span>" in peta and "belum diisi</span>" in peta and peta.count("benar</span>") == 8


def test_soal_salah_dan_kosong_masing_masing_dalam_details_terbuka_dengan_ringkasan_nomor_topik_status():
    isi = _tanpa_gaya(_halaman(butir=_sepuluh(salah={2}, kosong={5})))

    assert "Yang perlu dilihat lagi (2)" in isi
    assert "<details class=\"hl-lipat\" open><summary>Soal 2 \u00b7 Bilangan \u00b7 salah</summary>" in isi
    assert "<details class=\"hl-lipat\" open><summary>Soal 5 \u00b7 Bilangan \u00b7 belum diisi</summary>" in isi
    assert isi.count('class="hl-lipat" open') == 2


def test_soal_benar_dalam_satu_details_tertutup_bila_ada_yang_salah():
    isi = _tanpa_gaya(_halaman(butir=_sepuluh(salah={2})))

    assert '<details class="hl-lipat"><summary>Soal yang benar (9)</summary>' in isi
    benar = isi[isi.index("Soal yang benar (9)"):]
    assert benar.count('class="hl-soal"') == 9 and 'id="soal-2"' not in benar


def test_semua_benar_hanya_details_benar_dan_terbuka_tanpa_bagian_perlu_dilihat():
    isi = _tanpa_gaya(_halaman(butir=_sepuluh()))

    assert "Yang perlu dilihat lagi" not in isi
    assert '<details class="hl-lipat" open><summary>Soal yang benar (10)</summary>' in isi


def test_semua_sepuluh_id_soal_tetap_ada_tepat_satu_kali_untuk_anchor_peta():
    for butir in (_sepuluh(), _sepuluh(salah={1, 2, 3}, kosong={10}), _sepuluh(kosong=range(1, 11))):
        isi = _halaman(butir=butir)

        assert re.findall(r'<h3 class="hl-judul" id="(soal-\d+)"', isi) == [f"soal-{n}" for n in range(1, 11)] or \
            sorted(re.findall(r'<h3 class="hl-judul" id="(soal-\d+)"', isi)) == sorted(f"soal-{n}" for n in range(1, 11))


def test_kartu_soal_tidak_berubah_dibungkus_di_luar():
    butir = _salah(nomor=4)

    isi = _halaman(butir=[butir])

    assert _kartu(butir) in isi


def test_hasil_anak_tanpa_skrip_dan_tanpa_label_kesalahan_walau_ada_banyak_salah():
    isi = _halaman(butir=[_salah(nomor=n) for n in range(1, 11)])

    assert "<script" not in isi and KESALAHAN not in isi and "Kemungkinan kesalahan" not in isi
    assert not re.search(r"\son[a-z]+\s*=", isi, re.I)


def test_keterangan_warna_peta_selalu_tampil_di_hasil():
    isi = _halaman(butir=_sepuluh())

    assert "Hijau benar, merah belum tepat." in isi
    assert "bisa kamu tanyakan ke gurumu" not in isi


def test_soal_salah_disebut_untuk_ditanyakan_ke_guru_dengan_nomor_urut_dan_kosong_tidak_termasuk():
    isi = _halaman(butir=_sepuluh(salah={7, 2, 4}, kosong={5}))

    assert "Soal 2, 4, dan 7 bisa kamu tanyakan ke gurumu." in isi
    assert "5 bisa kamu tanyakan" not in isi


@pytest.mark.parametrize("salah,kalimat", [
    ({4}, "Soal 4 bisa kamu tanyakan ke gurumu."),
    ({7, 4}, "Soal 4 dan 7 bisa kamu tanyakan ke gurumu."),
])
def test_satu_atau_dua_soal_salah_memakai_bentuk_kalimat_yang_sesuai(salah, kalimat):
    assert kalimat in _halaman(butir=_sepuluh(salah=salah))
