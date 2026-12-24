"""Tombol dan pemutar video "Tonton caranya": markup, skrip polos, gaya (Tahap 2). Data sintetis."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lomba_video_pemutar as P  # noqa: E402

ID_A = "dQw4w9WgXcQ"


def test_tombol_hidden_dengan_id_dan_wadah_kosong_hidden_sesudahnya():
    markup = P.tombol(ID_A)

    assert markup.startswith(P.AWAL_TOMBOL_VIDEO)
    tag, sisa = markup.split(">", 1)
    assert " hidden " in tag + " " and f'data-video-id="{ID_A}"' in tag and 'type="button"' in tag
    assert "Tonton caranya" in sisa
    assert sisa.endswith('</button><div class="lv-wadah" hidden></div>')


def test_markup_awal_tanpa_iframe_url_pemutar_skrip_dan_thumbnail():
    markup = P.tombol(ID_A).lower()

    for terlarang in ("<iframe", "youtube", "youtu.be", "http", "<script", "<img", "ytimg", "src="):
        assert terlarang not in markup


@pytest.mark.parametrize("nilai", ["", None, 5, "pendek", ID_A + "x", "dQw4w9WgXc!", '" onclick="x', "<script>1234", b"dQw4w9WgXcQ"])
def test_tombol_kosong_bila_id_kosong_atau_tidak_sah(nilai):
    assert P.tombol(nilai) == ""


def test_label_di_escape():
    markup = P.tombol(ID_A, '<b>"x"</b>')

    assert "<b>" not in markup and "&lt;b&gt;" in markup


def test_ada_tombol_hanya_untuk_markup_sungguhan_baik_str_maupun_bytes():
    markup = P.tombol(ID_A)

    assert P.ada_tombol(markup) and P.ada_tombol(("<p>" + markup).encode())
    assert not P.ada_tombol("<p>teks biasa</p>") and not P.ada_tombol(b"<p>teks biasa</p>")
    import html
    assert not P.ada_tombol(html.escape(markup)) and not P.ada_tombol(html.escape(markup).encode())


def test_skrip_satu_blok_polos_tanpa_atribut_dan_tanpa_penutup_di_dalamnya():
    skrip = P.SKRIP_VIDEO

    assert skrip.startswith("<script>") and skrip.endswith("</script>")
    assert skrip.count("<script") == 1 and skrip.count("</script>") == 1
    assert skrip == "<script>" + P.ISI_SKRIP_VIDEO + "</script>"
    assert "</script" not in P.ISI_SKRIP_VIDEO.lower()


@pytest.mark.parametrize("terlarang", [
    "fetch(", "XMLHttpRequest", "sendBeacon", "localStorage", "sessionStorage", "document.cookie", "WebSocket", "indexedDB",
    "eval(", "Function(", "innerHTML", "outerHTML", "document.write", "insertAdjacentHTML", "import(", "navigator.",
])
def test_skrip_tanpa_jaringan_penyimpanan_cookie_dan_penyisipan_markup_mentah(terlarang):
    assert terlarang not in P.ISI_SKRIP_VIDEO


def test_skrip_membuat_iframe_hanya_saat_klik_dengan_atribut_yang_ditetapkan():
    isi = P.ISI_SKRIP_VIDEO

    assert "createElement('iframe')" in isi and "addEventListener('click'" in isi
    assert "https://www.youtube-nocookie.com/embed/" in isi and P.HOST_PEMUTAR == "https://www.youtube-nocookie.com"
    assert "strict-origin-when-cross-origin" in isi and "encrypted-media; picture-in-picture; fullscreen" in isi
    assert "'allowfullscreen'" in isi and "'loading', 'eager'" in isi and "Video cara mengerjakan" in isi
    assert "noopener noreferrer" in isi and "_blank" in isi and "https://www.youtube.com/watch?v=" in isi
    assert "?rel=0&playsinline=1" in isi and "autoplay" not in isi
    assert isi.count("createElement('iframe')") == 1
    # iframe dibuat di dalam fungsi pembangun yang dipanggil dari buka(), bukan di tubuh skrip.
    sebelum_buka = isi.split("function buka(")[0]
    assert "bangunPemutar(" not in sebelum_buka.split("function bangunPemutar")[0]
    assert "Array.prototype.forEach" in isi.split("function buka(")[1]


def test_skrip_memvalidasi_id_lagi_dan_hanya_satu_pemutar_terbuka():
    isi = P.ISI_SKRIP_VIDEO

    assert "/^[A-Za-z0-9_-]{11}$/" in isi
    assert isi.count("POLA_ID.test(") == 2     # saat memasang tombol dan lagi saat membuka
    buka = isi.split("function buka(")[1].split("Array.prototype.forEach")[0]
    assert "tutup(false);" in buka and "terbuka = {" in buka
    assert "wadah.querySelector('.lv-tutup').focus()" in buka
    tutup = isi.split("function tutup(")[1].split("function bangunPemutar")[0]
    assert "textContent = ''" in tutup and "hidden = true" in tutup and "tombol.focus()" in tutup


def test_gaya_memakai_token_tanpa_hex_dan_menyembunyikan_saat_hidden():
    sumber = Path(P.__file__).read_text(encoding="utf-8")
    assert "{T." in sumber and not re.search(r"#[0-9a-fA-F]{3,8}\b", sumber)
    assert "{T." not in P.GAYA_VIDEO and "{{" not in P.GAYA_VIDEO
    assert ".lv-tombol[hidden]" in P.GAYA_VIDEO and ".lv-wadah[hidden]" in P.GAYA_VIDEO
    assert "padding-top: 177.78%" in P.GAYA_VIDEO and "max-width: 20rem" in P.GAYA_VIDEO
    assert P.blok_gaya() == "<style>" + P.GAYA_VIDEO + "</style>"


def _aturan(selektor):
    """Isi blok CSS `selektor` yang ditulis di awal baris di GAYA_VIDEO."""
    return re.search(r"^%s \{([^}]*)\}" % re.escape(selektor), P.GAYA_VIDEO, re.M).group(1)


def test_batas_lebar_di_wadah_supaya_bingkai_tetap_9_16_di_kartu_lebar():
    # padding-top persen dihitung dari lebar INDUK: batas lebar di bingkai sendiri membuatnya sempit tetapi sangat tinggi.
    # width: 100% perlu karena kartu anak memakai flex kolom: margin auto saja membuat wadah menciut.
    assert "width: 100%; max-width: 20rem" in _aturan(".lv-wadah")
    assert "max-width" not in _aturan(".lv-bingkai") and "padding-top: 177.78%" in _aturan(".lv-bingkai")


def test_tautan_youtube_mengikuti_warna_teks_kartu_supaya_terbaca_di_mode_gelap():
    assert "color: inherit" in _aturan(".lv-yt")


# --- video sendiri --------------------------------------------------------------------------------

import lomba_video as LV  # noqa: E402

ID_S = "jgm.041.v01"
ARAB_041 = "".join(map(chr, (0x660, 0x664, 0x661)))     # angka Arab-Indic "041": bukan [0-9]


def _bagian(awal, akhir):
    return P.ISI_SKRIP_VIDEO.split(awal)[1].split(akhir)[0]


def test_tombol_video_sendiri_markup_sama_tanpa_url_media():
    markup = P.tombol(ID_S)

    assert markup == P.tombol(ID_A).replace(ID_A, ID_S)
    for terlarang in ("http", "video.jagomat", ".mp4", "<video", "src="):
        assert terlarang not in markup


def test_jenis_tombol_dikenali_dari_markup_sungguhan():
    yt, sendiri = P.tombol(ID_A), P.tombol(ID_S)

    assert P.ada_tombol_youtube(yt) and not P.ada_tombol_sendiri(yt)
    assert P.ada_tombol_sendiri(sendiri.encode()) and not P.ada_tombol_youtube(sendiri.encode())
    assert P.ada_tombol_youtube(yt + sendiri) and P.ada_tombol_sendiri(yt + sendiri)
    import html
    for isi in ("", "<p>" + ID_S + "</p>", html.escape(sendiri + yt)):
        assert not P.ada_tombol_youtube(isi) and not P.ada_tombol_sendiri(isi)


@pytest.mark.parametrize("nilai", [
    ID_S, "jgm.001.v01", "jgm.999.v99", "jgm.000.v01", "jgm.041.v00", "jgm.41.v001", "JGM.041.v01",
    "jgm." + ARAB_041 + ".v01", "jgm-041-v01", ID_A,
])
def test_pola_video_sendiri_di_skrip_setara_dengan_python(nilai):
    literal = re.search(r"POLA_SENDIRI = /\^(.+?)\$/;", P.ISI_SKRIP_VIDEO).group(1)

    assert literal == LV.SUMBER_ID_SENDIRI
    assert "\\d" not in literal
    assert (re.fullmatch(literal, nilai) is not None) == LV.id_sendiri_sah(nilai)


def test_skrip_memvalidasi_id_video_sendiri_saat_memasang_dan_membuka():
    isi = P.ISI_SKRIP_VIDEO

    assert isi.count("POLA_SENDIRI.test(") == 1 and isi.count("POLA_SENDIRI.exec(") == 1


def test_skrip_membuat_video_dengan_atribut_yang_ditetapkan_dan_alamat_dari_satu_format():
    isi = P.ISI_SKRIP_VIDEO
    bangun = _bagian("function bangunBerkas(", "function bangunTautan(")

    assert isi.count("createElement('video')") == 1 and "createElement('video')" in bangun
    for atribut in ("'controls', ''", "'playsinline', ''", "'preload', 'metadata'", "'title', JUDUL"):
        assert "setAttribute(%s)" % atribut in bangun
    assert "lv-bingkai" in bangun and "autoplay" not in isi
    assert LV.FORMAT_BERKAS in isi and "replace('{nomor}', cocok[1]).replace('{versi}', cocok[2])" in bangun
    assert LV.FORMAT_BERKAS.format(nomor="041", versi="01") == LV.tautan(ID_S)


def test_skrip_memutar_dengan_penolakan_promise_ditangkap():
    putar = _bagian("function putar(", "function buka(")

    assert ".play()" in putar and ".catch(" in putar
    assert "putar(" in _bagian("function buka(", "Array.prototype.forEach")


def test_skrip_menghentikan_suara_sebelum_elemen_dibuang():
    hentikan = _bagian("function hentikan(", "function tutup(")
    tutup = _bagian("function tutup(", "function bangunPemutar")

    assert (hentikan.index(".pause()") < hentikan.index(".removeAttribute('src')")
            < hentikan.index(".load()"))
    assert tutup.index("hentikan(sekarang.wadah);") < tutup.index("textContent = ''")
    assert "tutup(false);" in _bagian("function buka(", "Array.prototype.forEach")


def test_skrip_menampilkan_pesan_galat_media_berperan_status():
    isi = P.ISI_SKRIP_VIDEO

    assert P.COPY_GALAT == "Video belum bisa diputar. Coba lagi nanti."
    assert P.COPY_GALAT in isi and "'role', 'status'" in isi
    assert "addEventListener('error'" in _bagian("function bangunBerkas(", "function bangunTautan(")


def test_skrip_tautan_youtube_hanya_untuk_pemutar_youtube():
    aksi = _bagian("function bangunAksi(", "function putar(")

    assert "if (youtube) aksi.appendChild(bangunTautan(id));" in aksi
    assert "bangunAksi(id, !sendiri)" in _bagian("function buka(", "Array.prototype.forEach")


def test_gaya_video_mengisi_bingkai_yang_sama_dengan_iframe():
    assert ".lv-bingkai iframe, .lv-bingkai video {" in P.GAYA_VIDEO
