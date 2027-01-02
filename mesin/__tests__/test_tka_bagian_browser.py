"""Tryout TKA dicicil 3 bagian: `SKRIP_TRYOUT` dijalankan di Node pada markup server (DOM tiruan).

Yang dijaga: simpanan versi lama tidak kehilangan apa pun, kunci baru diminta sesudah ketiga bagian selesai, mode cicil
tanpa batas waktu, dan mode ujian tetap seperti dulu. Soal sintetis dipinjam dari tes layar hasil.
"""
from __future__ import annotations

import json

import pytest

from test_tka_hasil_browser import SIMPANAN, TEPAT, BUTIR, _halaman, _kunci
from tka_dom_kit import NODE, jalankan
from tka_tryout_browser import SKRIP_TRYOUT

pytestmark = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")

_BANTU = """
const KUNCI_SIMPAN = %r;
const simpanan = () => dunia.simpanan.has(KUNCI_SIMPAN) ? JSON.parse(dunia.simpanan.get(KUNCI_SIMPAN)) : null;
const pilih = x => { x.checked = true; x.kirim('change'); };
const jawabSoal = () => {
  const nyata = semua('.tka-t-nyata', $('tka-jawab'));
  if (nyata.length) nyata.forEach(f => pilih(semua('input', f)[0]));
  else pilih(semua('input', $('tka-jawab'))[0]);
};
const kerjakan = n => { for (let i = 0; i < n; i += 1) { jawabSoal(); klik($('tka-maju')); } };
const bagian = () => { klik($('tka-mulai')); kerjakan(10); klik($('tka-ya')); };
const kartu = () => [1, 2, 3].map(n => [$('tka-bagian-' + n).disabled, teks($('tka-bagian-ket-' + n)),
  teks($('tka-bagian-n-' + n))]);
const buka = () => ({layar: layarAktif(), tombol: teks($('tka-mulai')), lanjutan: teks($('tka-lanjutan')),
  kabar: teks($('tka-kabar-bagian')), jejak: !$('tka-jejak').hidden, ujian: !$('tka-ujian').hidden,
  cicil: !$('tka-cicil').hidden});
""" % SIMPANAN


def _jalan(tmp_path, skenario: str, lama=None, *, skrip: str = SKRIP_TRYOUT, kunci=None):
    return jalankan(tmp_path, _halaman(), skrip, _BANTU + skenario,
                    simpanan={} if lama is None else {SIMPANAN: lama}, kunci=kunci or _kunci())


def _keadaan(jawab=None, *, ragu=(), detik=0, posisi=0, selesai=False, **baru) -> dict:
    """`jawab` = {nomor: jawaban}; `baru` = medan mode/tuntas (tanpa itu: bentuk simpanan versi lama)."""
    return {"jawab": [(jawab or {}).get(n) for n in range(1, 31)], "ragu": [n in ragu for n in range(1, 31)],
            "detik": detik, "posisi": posisi, "selesai": selesai, **baru}


def _tepat(*nomor) -> dict:
    return {n: TEPAT[BUTIR[n - 1]["bentuk"]] for n in nomor}


LAMA = _keadaan(_tepat(1, 2, 14), ragu=(2, 14), detik=1234.5, posisi=13)

_LANJUT_LAMA = """
const pembuka = buka();
klik($('tka-mulai'));
return {pembuka: pembuka, posisi: teks($('tka-posisi')), sisa: teks($('tka-sisa')), ragu: $('tka-ragu').checked,
  ruas: $('tka-ruas').hidden, simpan: simpanan(), permintaan: dunia.permintaan.length};"""


def _harap_lanjut_lama() -> dict:
    return {
        "pembuka": {"layar": ["buka"], "tombol": "Lanjutkan", "lanjutan": "Jawabanmu masih ada. Lanjut dari soal 14.",
                    "kabar": "", "jejak": False, "ujian": False, "cicil": True},
        "posisi": "Soal 14 dari 30", "sisa": "Sisa 55 menit", "ragu": True, "ruas": True,
        "simpan": {**LAMA, "mode": "ujian", "tuntas": 0}, "permintaan": 0,
    }


def test_simpanan_lama_di_tengah_tryout_lanjut_persis(tmp_path):
    assert _jalan(tmp_path, _LANJUT_LAMA, LAMA) == _harap_lanjut_lama()


def test_simpanan_lama_selesai_langsung_ke_hasil_dengan_ulang(tmp_path):
    hasil = _jalan(tmp_path, "return [layarAktif(), dunia.permintaan.map(p => p.alamat)];",
                   _keadaan(_tepat(1), detik=50, selesai=True))
    assert hasil == [["hasil"], ["/tka/kunci/1?s=0123456789ab&ulang=1"]]


@pytest.mark.parametrize("aneh,mode,tuntas", (
    ({"mode": "lain", "tuntas": 2}, "ujian", 0),
    ({"mode": 7, "tuntas": "3"}, "ujian", 0),
    ({"mode": None, "tuntas": None}, "ujian", 0),
    ({"mode": "bagian", "tuntas": 99}, "bagian", 0),
    ({"mode": "bagian", "tuntas": -1}, "bagian", 0),
    ({"mode": "bagian", "tuntas": 1.5}, "bagian", 0),
))
def test_medan_aneh_tidak_membuang_jawaban(tmp_path, aneh, mode, tuntas):
    lama = _keadaan(_tepat(1, 2), ragu=(2,), detik=10, posisi=1, **aneh)
    hasil = _jalan(tmp_path, "klik($('tka-mulai')); return simpanan();", lama)
    assert (hasil["mode"], hasil["tuntas"]) == (mode, tuntas)
    assert hasil["jawab"] == lama["jawab"] and hasil["ragu"] == lama["ragu"]


def test_pembuka_anak_baru(tmp_path):
    hasil = _jalan(tmp_path, "return {pembuka: buka(), kartu: kartu(), simpan: simpanan()};")
    assert hasil["pembuka"] == {"layar": ["buka"], "tombol": "Mulai bagian 1", "lanjutan": "", "kabar": "",
                                "jejak": True, "ujian": True, "cicil": False}
    assert hasil["kartu"] == [[False, "Soal 1 sampai 10, sekitar 25 menit", "1"],
                              [True, "Soal 11 sampai 20, sekitar 25 menit", "2"],
                              [True, "Soal 21 sampai 30, sekitar 25 menit", "3"]]
    assert hasil["simpan"] is None


_TIGA_BAGIAN = """
const catatan = [];
for (let n = 0; n < 3; n += 1) {
  bagian();
  catatan.push({pembuka: buka(), kartu: kartu(), permintaan: dunia.permintaan.length, tuntas: simpanan().tuntas});
}
await tunggu();
return {catatan: catatan, permintaan: dunia.permintaan.map(p => p.alamat), layar: layarAktif(),
  benar: teks($('tka-benar')), selesai: simpanan().selesai, terisi: simpanan().jawab.filter(j => j !== null).length};"""


def test_tiga_bagian_kunci_diminta_sekali_sesudah_bagian_ketiga(tmp_path):
    hasil = _jalan(tmp_path, _TIGA_BAGIAN)
    catatan = hasil["catatan"]
    assert [c["permintaan"] for c in catatan] == [0, 0, 1]  # bagian terakhir langsung ke hasil
    assert [c["tuntas"] for c in catatan] == [1, 2, 3]
    assert [c["pembuka"]["tombol"] for c in catatan[:2]] == ["Lanjut bagian 2", "Lanjut bagian 3"]
    assert [c["pembuka"]["kabar"] for c in catatan[:2]] == [
        "Bagian 1 selesai! Boleh istirahat, atau lanjut sekarang.",
        "Bagian 2 selesai! Boleh istirahat, atau lanjut sekarang."]
    assert catatan[2]["pembuka"]["layar"] == ["muat"]
    assert catatan[0]["kartu"][0] == [False, "Soal 1 sampai 10, selesai", "✓"]
    assert catatan[0]["kartu"][1][0] is False and catatan[0]["kartu"][2][0] is True
    assert catatan[0]["pembuka"]["ujian"] is False and catatan[0]["pembuka"]["cicil"] is False
    assert hasil["permintaan"] == ["/tka/kunci/1?s=0123456789ab"] and hasil["layar"] == ["hasil"] and hasil["selesai"] is True
    assert hasil["terisi"] == 30 and hasil["benar"] == "0"  # pilihan pertama memang bukan kunci soal sintetis


def test_bagian_dua_dilanjutkan_sesudah_muat_ulang(tmp_path):
    lama = _jalan(tmp_path, "bagian(); klik($('tka-mulai')); kerjakan(3); picu('pagehide'); return simpanan();")
    assert (lama["mode"], lama["tuntas"], lama["posisi"]) == ("bagian", 1, 13)
    hasil = _jalan(tmp_path, """
const pembuka = buka();
klik($('tka-mulai'));
return {pembuka: pembuka, posisi: teks($('tka-posisi')), simpan: simpanan(), permintaan: dunia.permintaan.length};""",
                   lama)
    assert hasil["pembuka"]["tombol"] == "Lanjutkan bagian 2" and hasil["pembuka"]["lanjutan"] == ""
    assert hasil["posisi"] == "Bagian 2, soal 14 dari 30" and hasil["simpan"] == lama and hasil["permintaan"] == 0


def test_layar_pengerjaan_hanya_sepuluh_soal_bagian_itu(tmp_path):
    hasil = _jalan(tmp_path, """
const ruas = () => semua('i', $('tka-ruas')).map(r => r.className);
klik($('tka-mulai'));
const awal = {posisi: teks($('tka-posisi')), mundur: $('tka-mundur').disabled, ruas: ruas(),
  tampak: !$('tka-ruas').hidden, label: $('tka-ruas').getAttribute('aria-label'), sisa: $('tka-sisa').hidden};
jawabSoal();
const terisi = ruas().slice(0, 2);
klik($('tka-ragu')); pilih($('tka-ragu'));
klik($('tka-buka-daftar'));
const daftar = {nomor: semua('button', $('tka-kisi')).map(teks), tombol: teks($('tka-selesai'))};
klik(semua('button', $('tka-kisi'))[9]);
const akhir = {posisi: teks($('tka-posisi')), maju: teks($('tka-maju'))};
klik($('tka-maju'));
return {awal: awal, terisi: terisi, daftar: daftar, akhir: akhir, judul: teks($('tka-yakin-judul')),
  sisa: teks($('tka-sisa-soal')), ya: teks($('tka-ya'))};""", _keadaan(mode="bagian", tuntas=1, posisi=9))
    assert hasil["awal"] == {"posisi": "Bagian 2, soal 11 dari 30", "mundur": True,
                             "ruas": ["tka-t-ruas-kini"] + [""] * 9, "tampak": True,
                             "label": "Soal 1 dari 10 di bagian ini", "sisa": True}
    assert hasil["terisi"] == ["tka-t-ruas-isi tka-t-ruas-kini", ""]
    assert hasil["daftar"] == {"nomor": [str(n) for n in range(11, 21)], "tombol": "Selesai bagian 2"}
    assert hasil["akhir"] == {"posisi": "Bagian 2, soal 20 dari 30", "maju": "Selesai bagian 2"}
    assert hasil["judul"] == "Selesai bagian 2?" and hasil["ya"] == "Ya, selesai"
    assert hasil["sisa"] == "Masih ada 9 soal belum dijawab. 1 soal masih ditandai ragu-ragu."


def test_bagian_selesai_bisa_diperiksa_tanpa_mengurangi_tuntas(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-bagian-1'));
const masuk = [teks($('tka-posisi')), $('tka-mundur').disabled];
klik($('tka-buka-daftar')); klik($('tka-selesai')); klik($('tka-ya'));
return [masuk, simpanan().tuntas, buka().tombol, dunia.permintaan.length];""",
                   _keadaan(_tepat(*range(1, 21)), mode="bagian", tuntas=2, posisi=19))
    assert hasil == [["Bagian 1, soal 1 dari 30", True], 2, "Lanjut bagian 3", 0]


_WAKTU = """
klik($(TOMBOL));
for (let n = 0; n < 1000; n += 1) maju(5000);
return {sisa: teks($('tka-sisa')), habis: teks($('tka-habis')), sembunyi: $('tka-sisa').hidden,
  detik: simpanan().detik};"""


def test_mode_cicil_tanpa_batas_waktu(tmp_path):
    hasil = _jalan(tmp_path, _WAKTU.replace("TOMBOL", "'tka-mulai'"))
    assert hasil == {"sisa": "", "habis": "", "sembunyi": True, "detik": 0}


def test_pilihan_ujian_tetap_ada_dan_waktunya_jalan(tmp_path):
    hasil = _jalan(tmp_path, _WAKTU.replace("TOMBOL", "'tka-ujian'"))
    assert hasil["detik"] >= 4500 and hasil["sisa"] == "Waktu habis" and hasil["sembunyi"] is False
    assert hasil["habis"].startswith("Waktu 75 menit sudah habis.")


def test_ujian_berakhir_seperti_dulu(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-ujian'));
const awal = [teks($('tka-posisi')), teks($('tka-sisa')), teks($('tka-maju')), $('tka-ruas').hidden];
jawabSoal();
klik($('tka-buka-daftar'));
const nomor = semua('button', $('tka-kisi')).length;
klik($('tka-selesai'));
const yakin = [teks($('tka-yakin-judul')), teks($('tka-sisa-soal')), teks($('tka-ya'))];
klik($('tka-ya'));
await tunggu();
return {awal: awal, nomor: nomor, yakin: yakin, layar: layarAktif(),
  permintaan: dunia.permintaan.map(p => p.alamat)};""")
    assert hasil == {"awal": ["Soal 1 dari 30", "Sisa 75 menit", "Berikutnya", True], "nomor": 30,
                     "yakin": ["Selesai sekarang?", "Masih ada 29 soal belum dijawab.", "Ya, lihat hasil"],
                     "layar": ["hasil"], "permintaan": ["/tka/kunci/1?s=0123456789ab"]}


@pytest.mark.parametrize("terisi,tuntas,tombol", (
    (tuple(range(1, 11)) + (12,), 1, "Lanjutkan bagian 2"),
    (tuple(range(11, 21)), 0, "Mulai bagian 1"),
    (tuple(range(1, 10)), 0, "Lanjutkan bagian 1"),
    (tuple(range(1, 31)), 3, "Lihat hasil lengkap"),
))
def test_pindah_dari_ujian_ke_cicil_tanpa_kehilangan_jawaban(tmp_path, terisi, tuntas, tombol):
    lama = _keadaan(_tepat(*terisi), ragu=(1, 12), detik=900, posisi=11)
    hasil = _jalan(tmp_path, """
klik($('tka-cicil'));
return {pembuka: buka(), simpan: simpanan(), permintaan: dunia.permintaan.length};""", lama)
    assert hasil["simpan"] == {**lama, "mode": "bagian", "tuntas": tuntas}
    assert hasil["pembuka"]["tombol"] == tombol and hasil["pembuka"]["jejak"] is True
    assert hasil["pembuka"]["cicil"] is False and hasil["permintaan"] == 0


def test_ulangi_kembali_ke_awal(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-ulangi')); klik($('tka-ulangi-ya'));
const pembuka = buka(), isiKartu = kartu(), simpan = simpanan();
klik($('tka-mulai'));
return {pembuka: pembuka, kartu: isiKartu, simpan: simpan, sesudah: simpanan()};""",
                   _keadaan(_tepat(*range(1, 31)), mode="bagian", tuntas=3, selesai=True))
    assert hasil["pembuka"]["tombol"] == "Mulai bagian 1" and hasil["pembuka"]["ujian"] is True
    assert hasil["kartu"][0][2] == "1" and hasil["simpan"] is None
    assert hasil["sesudah"] == _keadaan(mode="bagian", tuntas=0)


def test_halaman_lama_tidak_menimpa_kemajuan_dari_halaman_lain(tmp_path):
    baru = _keadaan(_tepat(*range(1, 11)), posisi=9, mode="bagian", tuntas=1)
    hasil = _jalan(tmp_path, """
dunia.simpanan.set(KUNCI_SIMPAN, JSON.stringify(%s));
document.visibilityState = 'hidden'; picu('visibilitychange'); picu('pagehide');
const tersimpan = simpanan();
document.visibilityState = 'visible'; picu('visibilitychange');
return {tersimpan: tersimpan, tombol: buka().tombol};""" % json.dumps(baru))
    assert hasil == {"tersimpan": baru, "tombol": "Lanjut bagian 2"}


def test_sisa_waktu_ujian_tetap_tersimpan_saat_halaman_ditutup(tmp_path):
    hasil = _jalan(tmp_path, "klik($('tka-ujian')); dunia.waktu += 3000; picu('pagehide'); return simpanan().detik;")
    assert hasil == 3


def test_kunci_macet_di_mode_cicil_kembali_ke_pembuka(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-mulai'));
await tunggu();
const macet = [layarAktif(), teks($('tka-muat-kembali'))];
klik($('tka-muat-kembali'));
return [macet, buka().layar, buka().tombol];""",
                   _keadaan(_tepat(*range(1, 31)), mode="bagian", tuntas=3), kunci={"kunci": []})
    assert hasil == [[["muat"], "Kembali"], ["buka"], "Lihat hasil lengkap"]


# --- mutasi: kedua penjagaan harus membuat skenarionya berubah bila dimatikan ------------

def _mutan(asli: str, ganti: str) -> str:
    assert SKRIP_TRYOUT.count(asli) == 1, "anchor mutasi tidak ditemukan tepat satu kali: " + asli
    return SKRIP_TRYOUT.replace(asli, ganti)


def test_mutasi_migrasi_simpanan_lama(tmp_path):
    rusak = _mutan("dimulai ? 'ujian' : null", "null")
    hasil = _jalan(tmp_path, _LANJUT_LAMA, LAMA, skrip=rusak)
    assert hasil != _harap_lanjut_lama() and hasil["pembuka"]["tombol"] != "Lanjutkan"


def test_mutasi_kunci_hanya_sesudah_tiga_bagian(tmp_path):
    skenario = "bagian(); klik($('tka-mulai')); return dunia.permintaan.length;"
    rusak = _mutan("keadaan.tuntas >= jumlahBagian()", "keadaan.tuntas >= 1")
    assert _jalan(tmp_path, skenario) == 0
    assert _jalan(tmp_path, skenario, skrip=rusak) == 1


def test_daftar_samping_mengikuti_jawaban_dan_ragu(tmp_path):
    """Daftar nomor di sebelah soal (layar lebar) selalu sama dengan keadaan terakhir."""
    hasil = _jalan(tmp_path, """
const nomor = () => semua('button', $('tka-kisi-samping'));
const ciri = i => [nomor()[i].className, nomor()[i].getAttribute('aria-current')];
klik($('tka-mulai'));
const awal = ciri(0);
jawabSoal();
const dijawab = ciri(0);
$('tka-ragu').checked = true;
$('tka-ragu').kirim('change');
const ragu = ciri(0);
klik(nomor()[4]);
const lompat = [teks($('tka-posisi')), ciri(4)[1], ciri(0)[1]];
const tombol = teks($('tka-selesai-samping'));
klik($('tka-selesai-samping'));
return {jumlah: nomor().length, awal: awal, dijawab: dijawab, ragu: ragu, lompat: lompat, tombol: tombol,
  layar: layarAktif()};""")
    assert hasil["jumlah"] == 10 and hasil["awal"] == ["tka-t-nomor", "step"]
    assert hasil["dijawab"][0] == "tka-t-nomor tka-t-terisi"
    assert hasil["ragu"][0] == "tka-t-nomor tka-t-terisi tka-t-diragukan"
    assert hasil["lompat"] == ["Bagian 1, soal 5 dari 30", "step", None]
    assert hasil["tombol"] == "Selesai bagian 1" and hasil["layar"] == ["yakin"]


# --- kembali mengerjakan soal yang kosong, layar "Selesai?", dan pita sinyal ---

_KOSONG = (5, 14, 22, 27, 29)
_SEMUA_LAIN = tuple(n for n in range(1, 31) if n not in _KOSONG)


def _hasil_dengan_kosong(**medan) -> dict:
    return _keadaan(_tepat(*_SEMUA_LAIN), detik=50, selesai=True, **medan)


_KERJAKAN = """
const tombol = !$('tka-isi-kosong').hidden;
dunia.simpanan.set(KUNCI_SIMPAN + '_hasil', '{}');
klik($('tka-isi-kosong'));
const dibuka = {layar: layarAktif(), posisi: teks($('tka-posisi')), simpan: simpanan(),
  ringkas: dunia.simpanan.has(KUNCI_SIMPAN + '_hasil'), nomor: semua('button', $('tka-kisi-samping')).length,
  selesai: teks($('tka-selesai-samping')), ruas: $('tka-ruas').hidden};
klik($('tka-selesai-samping'));
const yakin = {judul: teks($('tka-yakin-judul')), kosong: semua('button', $('tka-kosong-nomor')).map(teks),
  ket: !$('tka-kosong-ket').hidden};
klik($('tka-ya'));
await tunggu();
return {tombol: tombol, dibuka: dibuka, yakin: yakin, layar: layarAktif(),
  permintaan: dunia.permintaan.map(p => p.alamat)};"""


@pytest.mark.parametrize("medan", ({}, {"mode": "bagian", "tuntas": 3}, {"mode": "ujian", "tuntas": 0}))
def test_soal_kosong_bisa_dikerjakan_lagi_tanpa_kehilangan_jawaban(tmp_path, medan):
    lama = _hasil_dengan_kosong(**medan)
    hasil = _jalan(tmp_path, _KERJAKAN, lama)
    dibuka = hasil["dibuka"]
    assert hasil["tombol"] and dibuka["layar"] == ["kerja"] and dibuka["posisi"] == "Soal 5 dari 30"
    assert dibuka["simpan"]["jawab"] == lama["jawab"] and dibuka["simpan"]["selesai"] is False
    assert dibuka["ringkas"] is False and dibuka["nomor"] == 30 and dibuka["ruas"] is True
    assert dibuka["selesai"] == "Selesai mengerjakan"
    assert hasil["yakin"] == {"judul": "Selesai sekarang?", "kosong": [str(n) for n in _KOSONG], "ket": True}
    assert hasil["layar"] == ["hasil"]
    assert hasil["permintaan"] == ["/tka/kunci/1?s=0123456789ab&ulang=1"] * 2  # tidak dihitung sebagai selesai baru


def test_sesudah_muat_ulang_di_tengah_mengerjakan_lagi_jawaban_tetap_ada(tmp_path):
    sedang = _keadaan(_tepat(*_SEMUA_LAIN), posisi=4, mode="bagian", tuntas=3, pernah=True)
    hasil = _jalan(tmp_path, """
const pembuka = buka();
klik($('tka-mulai'));
await tunggu();
const tombol = !$('tka-isi-kosong').hidden;
klik($('tka-isi-kosong'));
return {pembuka: pembuka.tombol, tombol: tombol, posisi: teks($('tka-posisi')), simpan: simpanan(),
  permintaan: dunia.permintaan.map(p => p.alamat)};""", sedang)
    assert hasil["pembuka"] == "Lihat hasil lengkap" and hasil["tombol"]
    assert hasil["posisi"] == "Soal 5 dari 30" and hasil["simpan"]["jawab"] == sedang["jawab"]
    assert hasil["permintaan"] == ["/tka/kunci/1?s=0123456789ab&ulang=1"]


def test_tombol_soal_kosong_tersembunyi_bila_paling_banyak_tiga(tmp_path):
    lama = _keadaan(_tepat(*range(4, 31)), selesai=True)
    assert _jalan(tmp_path, "return $('tka-isi-kosong').hidden;", lama) is True


def test_layar_selesai_menyebut_nomor_kosong_yang_bisa_dibuka(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-mulai'));
kerjakan(2);
klik($('tka-selesai-samping'));
const tombol = semua('button', $('tka-kosong-nomor'));
const yakin = {nomor: tombol.map(teks), ket: teks($('tka-kosong-ket')), tampil: !$('tka-kosong-ket').hidden};
klik(tombol[1]);
return {yakin: yakin, layar: layarAktif(), posisi: teks($('tka-posisi'))};""")
    assert hasil["yakin"] == {"nomor": [str(n) for n in range(3, 11)], "tampil": True,
                              "ket": "Perkiraan nilai baru muncul kalau soal kosong paling banyak 3."}
    assert hasil["layar"] == ["kerja"] and hasil["posisi"] == "Bagian 1, soal 4 dari 30"


def test_soal_berganti_di_server_meminta_muat_ulang(tmp_path):
    hasil = _jalan(tmp_path, """
dunia.statusKunci = 409;
klik($('tka-mulai'));
await tunggu();
await tunggu();
return {layar: layarAktif(), judul: teks($('tka-muat-judul')), pesan: teks($('tka-muat-pesan')),
  coba: !$('tka-coba').hidden};""", _keadaan(_tepat(*range(1, 31)), mode="bagian", tuntas=3, posisi=29))
    assert hasil["layar"] == ["muat"] and hasil["judul"] == "Soalnya baru diperbarui" and hasil["coba"] is False
    assert "Muat ulang halaman ini" in hasil["pesan"]


def test_bagian_terakhir_menghitung_kosong_dari_semua_soal(tmp_path):
    def ket(tuntas, posisi, *kosong):
        isi = _tepat(*(n for n in range(1, 31) if n not in kosong))
        return _jalan(tmp_path, "klik($('tka-mulai')); klik($('tka-selesai-samping')); return !$('tka-kosong-ket').hidden;",
                      _keadaan(isi, mode="bagian", tuntas=tuntas, posisi=posisi))
    assert ket(2, 29, 1, 2, 11, 12) is True
    assert ket(2, 29, 1, 2, 11) is False
    assert ket(1, 19, 1, 2, 11, 12) is False


@pytest.mark.parametrize("dikerjakan,kalimat", ((7, False), (6, True)))
def test_kalimat_perkiraan_hanya_bila_lebih_dari_tiga_kosong(tmp_path, dikerjakan, kalimat):
    hasil = _jalan(tmp_path, """
klik($('tka-mulai'));
kerjakan(%d);
klik($('tka-selesai-samping'));
return !$('tka-kosong-ket').hidden;""" % dikerjakan)
    assert hasil is kalimat


def test_pita_sinyal_situs_disembunyikan_begitu_hasil_tampil(tmp_path):
    hasil = _jalan(tmp_path, """
const pita = document.createElement('div');
pita.id = 'banner-offline-jagomat';
badan.appendChild(pita);
klik($('tka-mulai'));
klik($('tka-selesai-samping'));
const sebelum = pita.hidden;
klik($('tka-ya'));
await tunggu();
return [sebelum, pita.hidden];""", _keadaan(mode="ujian", tuntas=0, detik=5))
    assert hasil == [False, True]


def test_mode_ujian_bilah_menempel_dan_waktu_berhenti_disebut(tmp_path):
    hasil = _jalan(tmp_path, """
const awal = $('tka-ujian-ket').hidden;
klik($('tka-ujian'));
const ujian = $('tka-bilah').className;
return [awal, ujian, teks($('tka-ujian-ket'))];""")
    assert hasil[0] is False and "tka-t-lekat" in hasil[1]
    assert hasil[2] == "Di mode ujian, waktu berhenti dulu bila halaman ditutup."
    cicil = _jalan(tmp_path, "klik($('tka-mulai')); return $('tka-bilah').className;")
    assert "tka-t-lekat" not in cicil
