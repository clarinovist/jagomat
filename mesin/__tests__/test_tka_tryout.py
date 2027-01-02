"""Markup Tryout TKA: kunci tidak tertanam, data aman, alamat kunci, simpanan, ajakan, dan CSP."""
from __future__ import annotations

import base64
import hashlib
import json
import re

import pytest

import design_tokens as T
import pantauan_asal
import tka_mapel
import tka_tryout_pages as P
import web
from tka_tryout_browser import SKRIP_TRYOUT
from tka_tryout_style import GAYA_TRYOUT

_POLA_DATA = re.compile(rb'<script type="application/json" id="tka-data">(.*?)</script>', re.S)


def _butir(**timpa) -> list:
    """30 butir sintetis berbentuk sama dengan `tka_soal.publik`."""
    dasar = {"materi": "Waktu", "kelompok": "Geometri dan pengukuran", "bentuk": "pg",
             "tanya": "Soal sintetis", "opsi": ["a", "b", "c", "d"], "gambar": ""}
    return [{**dasar, **timpa, "no": n} for n in range(1, 31)]


def _isi(butir=None, *, nomor=1, sidik="0123456789ab", sumber="langsung", contoh=False,
         punya_akun=False) -> bytes:
    return P.halaman(nomor, butir or _butir(), sidik=sidik, sumber=sumber, contoh=contoh,
                     punya_akun=punya_akun)


def _markup(isi: bytes) -> str:
    badan = isi.decode("utf-8").split("<body", 1)[1]
    return re.sub(r"<script\b[^>]*>.*?</script>", "", badan, flags=re.S)


def test_kunci_dan_pembahasan_tidak_pernah_tertanam():
    butir = _butir(kunci=[2], bahas="RAHASIA-PEMBAHASAN")
    isi = _isi(butir)
    data = json.loads(_POLA_DATA.search(isi).group(1))
    assert b"RAHASIA-PEMBAHASAN" not in isi
    assert all(set(b) == set(tka_mapel.MATEMATIKA.kolom_publik) for b in data["butir"])
    assert "kunci" in butir[0]  # argumen tidak diubah


def test_teks_soal_tidak_bisa_menutup_blok_data():
    jahat = '</script><script>alert(1)</script> 3 < 5'
    isi = _isi(_butir(tanya=jahat))
    blok = _POLA_DATA.search(isi).group(1)
    assert b"<" not in blok
    assert json.loads(blok)["butir"][0]["tanya"] == jahat
    assert b"alert(1)</script>" not in isi


def test_data_memuat_kelompok_berurutan():
    data = json.loads(_POLA_DATA.search(_isi()).group(1))
    assert data["kelompok"] == ["Bilangan", "Geometri dan pengukuran", "Data"]
    assert len(data["butir"]) == 30


@pytest.mark.parametrize("sumber,alamat", (
    ("langsung", "/tka/kunci/2?s=0123456789ab"), ("iklan", "/tka/kunci/2?s=0123456789ab&amp;dari=iklan"),
))
def test_alamat_kunci_membawa_sumber(sumber, alamat):
    assert f'data-kunci="{alamat}"' in _markup(_isi(nomor=2, sumber=sumber))


def test_simpanan_terikat_nomor_dan_sidik():
    assert 'data-simpan="jagomat_tka_3_feedface0000"' in _markup(_isi(nomor=3, sidik="feedface0000"))


def test_layar_pembuka_dan_waktu():
    markup = _markup(_isi())
    for teks in ("30 soal", "75 menit", "Siapkan kertas", "Jawaban hanya tersimpan di perangkat ini."):
        assert teks in markup
    assert 'data-menit="75"' in markup
    assert "<noscript>" in markup


def test_pembuka_tiga_bagian():
    pembuka = _markup(_isi(nomor=2)).split('data-layar="buka"', 1)[1].split("</section>", 1)[0]
    for teks in ("Tryout 2</h1>", "30 soal, dicicil 3 bagian. Boleh dilanjut besok di perangkat yang sama.",
                 "maskot-membaca", "Soal 1 sampai 10, sekitar 25 menit", "Soal 11 sampai 20, sekitar 25 menit",
                 "Soal 21 sampai 30, sekitar 25 menit", "Siapkan kertas untuk menghitung", "Mulai bagian 1</button>",
                 "Mau seperti ujian? 30 soal, 75 menit", "Cicil 3 bagian saja"):
        assert teks in pembuka, teks
    assert pembuka.count('class="tka-t-jj"') == 3


def test_pembagian_soal_dibawa_server_ke_skrip():
    assert json.loads(_POLA_DATA.search(_isi()).group(1))["bagian"] == [10, 10, 10]
    assert all(sum(mapel.bagian) == 30 for mapel in (tka_mapel.MATEMATIKA, tka_mapel.BAHASA_INDONESIA))
    assert "data.bagian" in SKRIP_TRYOUT


def test_kepala_tryout_cukup_nama_mapel():
    assert "<small>Matematika</small>" in _markup(_isi())
    assert "menyusul" not in _markup(_isi())


def test_pita_contoh_hanya_saat_contoh():
    assert P.COPY_CONTOH in _markup(_isi(contoh=True))
    assert P.COPY_CONTOH not in _markup(_isi(contoh=False))


def test_ajakan_daftar_untuk_yang_belum_punya_akun():
    tanpa = _markup(_isi(punya_akun=False))
    assert 'href="/daftar?untuk=tka">Daftar gratis</a>' in tanpa and "/tka/bahan" not in tanpa
    punya = _markup(_isi(punya_akun=True))
    assert 'href="/tka/bahan">Kembali ke bahan TKA' in punya and 'href="/daftar' not in punya


def test_urutan_layar_hasil_di_markup():
    hasil = _markup(_isi()).split('data-layar="hasil"', 1)[1]
    urutan = ("maskot-memeriksa", 'id="tka-benar"', "Hasil tryout 1", "Mulai dari sini",
              "Urutan topik yang paling menaikkan nilai:",
              'id="tka-kelompok"', "Simpan bahan TKA-nya", "Daftar gratis", 'id="tka-bahas-judul"',
              'id="tka-bahas-kisi"', 'class="tka-t-legenda"', 'id="tka-bahas"', tka_mapel.MATEMATIKA.hati, "Ulangi dari awal")
    letak = [hasil.index(potongan) for potongan in urutan]
    assert letak == sorted(letak)
    for label in ("Tepat", "Belum tepat", "Belum dijawab", "Belum lengkap"):
        assert label in hasil


@pytest.mark.parametrize("jenis,tanda", (("benar", "✓"), ("keliru", "!"), ("kosong", "–"), ("separuh", "…")))
def test_status_nomor_dibedakan_warna_dan_tanda(jenis, tanda):
    assert ".tka-tryout .tka-t-h.tka-t-h-%s{background:" % jenis in GAYA_TRYOUT
    assert '.tka-tryout button.tka-t-h-%s::after{content:"%s"}' % (jenis, tanda) in GAYA_TRYOUT


def test_ajakan_daftar_membawa_sumber():
    hasil = pantauan_asal.teruskan_sumber(_isi(), "iklan")
    assert b'href="/daftar?untuk=tka&amp;dari=iklan"' in hasil


@pytest.mark.parametrize("kata", ("lemah", "gagal", "bodoh", "Cek Kemampuan", "Peta Kemampuan", "49.000"))
def test_kata_yang_dihindari(kata):
    teks = _markup(_isi(contoh=True)) + SKRIP_TRYOUT
    assert kata.lower() not in teks.lower()


def test_tanpa_dialog_peramban_dan_tanpa_kirim_jawaban():
    for terlarang in ("confirm(", "alert(", "prompt(", "XMLHttpRequest", "sendBeacon", "method:", "body:",
                      "eval("):
        assert terlarang not in SKRIP_TRYOUT, terlarang
    assert SKRIP_TRYOUT.count("fetch(") == 1
    assert "cache: 'no-store'" in SKRIP_TRYOUT
    assert "<form" not in _markup(_isi())


def test_innerhtml_hanya_untuk_gambar_tepercaya():
    baris = [b.strip() for b in SKRIP_TRYOUT.splitlines() if "innerHTML" in b]
    assert len(baris) == 2
    assert all(".innerHTML = s.gambar;" in b for b in baris)


def test_skrip_berhash_csp_dan_blok_data_tidak():
    isi = _isi()
    sidik = base64.b64encode(hashlib.sha256(SKRIP_TRYOUT.encode("utf-8")).digest()).decode("ascii")
    csp = web.csp_tautan(isi)
    assert f"'sha256-{sidik}'" in csp and "connect-src 'self'" in csp
    blok = _POLA_DATA.search(isi).group(1)
    assert base64.b64encode(hashlib.sha256(blok).digest()).decode("ascii") not in csp
    assert "</script" not in SKRIP_TRYOUT


def test_target_sentuh_dan_tanpa_pihak_ketiga():
    assert f"min-height:{T.TARGET_SENTUH}" in GAYA_TRYOUT
    assert not re.search(rb'(src|href)="https?://(?!jagomat\.id)', _isi())
