"""Layar pilih kelas Latihan Harian (mockup Ruang Anak layar 2) dan layar "Latihan selesai": urutan bagian, kelas saran
plus tetangga untuk anak gratis, kartu Ulangi di antara kelas dan Tantangan tanpa <form> bersarang, serta ringkasan
saat jatah habis. Murni render, data sintetis."""
import re
from html.parser import HTMLParser

import pytest

import harian_latihan_store as hs
import harian_pages as P
import ulangi_pages as U
from types import SimpleNamespace


def _badan(isi) -> str:
    teks = isi.decode() if isinstance(isi, bytes) else isi
    return re.sub(r"<style\b.*?</style>", "", teks, flags=re.S)


def _bagian(isi: str, label: str) -> str:
    """Isi satu <section aria-label=...> (bagian Latihan baru / Tantangan)."""
    mulai = isi.index('<section aria-label="%s">' % label)
    return isi[mulai:isi.index("</section>", mulai)]


def _kelas_berurutan(isi: str) -> list:
    return re.findall(r"<b>Kelas (\d)</b>", _bagian(isi, P.COPY_BAGIAN_BARU))


class _PetaForm(HTMLParser):
    """Mencatat kedalaman form dan pemilik (id form) tiap input tingkat, tombol kirim, dan input tersembunyi."""

    def __init__(self):
        super().__init__()
        self.tumpukan, self.terdalam, self.pemilik = [], 0, []

    def handle_starttag(self, tag, atribut):
        a = dict(atribut)
        if tag == "form":
            self.tumpukan.append(a.get("id") or a.get("action"))
            self.terdalam = max(self.terdalam, len(self.tumpukan))
        elif tag in ("input", "button"):
            pemilik = a.get("form") or (self.tumpukan[-1] if self.tumpukan else None)
            self.pemilik.append((tag, a.get("name"), a.get("type"), a.get("value"), pemilik))

    def handle_endtag(self, tag):
        if tag == "form" and self.tumpukan:
            self.tumpukan.pop()


def _peta(isi: str) -> _PetaForm:
    peta = _PetaForm()
    peta.feed(isi)
    return peta


# --- kelas saran + tetangga (anak gratis) -------------------------------------------------------------

@pytest.mark.parametrize("saran,urutan", [("t1", ["1", "2"]), ("t4", ["4", "3", "5"]), ("t6", ["6", "5"])])
def test_gratis_saran_paling_atas_lalu_hanya_tetangga(saran, urutan):
    pilih = _badan(P.halaman_beranda(None, False, saran, None, batasi_saran=True))

    assert _kelas_berurutan(pilih) == urutan
    baru = _bagian(pilih, P.COPY_BAGIAN_BARU)
    assert baru.count("hr-baris saran") == 1 and baru.index("hr-baris saran") < baru.index("hr-baris hr-plus")
    assert baru.count('class="hr-baris hr-plus" aria-disabled="true"') == len(urutan) - 1
    assert baru.count('class="hr-chip plus">Jagoan Plus<') == len(urutan) - 1
    assert baru.count('type="hidden" name="tingkat" value="%s"' % saran) == 1 and 'type="radio"' not in baru


def test_gratis_kelas_selain_tetangga_tidak_ditampilkan_dan_tantangan_tetap_terkunci():
    pilih = _badan(P.halaman_beranda(None, False, "t4", None, batasi_saran=True))

    for n in (1, 2, 6):
        assert "Kelas %d<" % n not in pilih
    tantangan = _bagian(pilih, P.COPY_BAGIAN_TANTANGAN)
    assert tantangan.count('aria-disabled="true"') == 2 and "<input" not in tantangan
    assert "Tantangan OSN Pemula" in tantangan and "Tantangan OSN Lanjut" in tantangan


@pytest.mark.parametrize("batasi,saran", [(False, "t4"), (False, None), (True, None), (True, "t9"), (True, "osn-pemula")])
def test_enam_kelas_berurutan_dan_bisa_dipilih_bila_tidak_dibatasi(batasi, saran):
    pilih = _badan(P.halaman_beranda(None, False, saran, None, batasi_saran=batasi))

    assert _kelas_berurutan(pilih) == ["1", "2", "3", "4", "5", "6"]
    assert pilih.count('type="radio" name="tingkat"') == 8 and "hr-plus" not in pilih


def test_saran_osn_tidak_membatasi_di_daftar_tingkat_langsung():
    """`_daftar_tingkat` sendiri aman bila dipanggil dengan batasi dan saran yang bukan kelas: semua kelas tampil."""
    isi = P._daftar_tingkat("osn-pemula", None, batasi=True)

    assert _kelas_berurutan(isi) == ["1", "2", "3", "4", "5", "6"] and "hr-plus" not in isi


# --- judul Tantangan ----------------------------------------------------------------------------------

def test_judul_bagian_osn_menjadi_tantangan_tanpa_mengubah_nama_tingkat():
    pilih = _badan(P.halaman_beranda(None, False, "t4", None))

    assert "<h2>Tantangan</h2>" in pilih and "<h2>Tantangan OSN</h2>" not in pilih
    assert "Tantangan OSN Pemula" in pilih and P.COPY_BAGIAN_TANTANGAN == "Tantangan"
    assert "Tantangan OSN · soal tipe olimpiade" in P.kartu_tantangan_osn()  # kartu beranda tidak berubah


# --- posisi kartu Ulangi dan form ---------------------------------------------------------------------

def test_ulangi_pelanggan_di_antara_kelas_dan_tantangan_tanpa_form_bersarang():
    pilih = _badan(P.halaman_beranda(None, False, "t4", "t3", kartu_ulangi=U.kartu_layar_awal(4, None, True)))

    assert pilih.index(P.COPY_BAGIAN_BARU) < pilih.index('id="judul-ulangi"') < pilih.index(P.COPY_BAGIAN_TANTANGAN)
    assert pilih.index(P.COPY_BAGIAN_TANTANGAN) < pilih.rindex(P.COPY_MULAI_SOAL)
    assert pilih.count('id="judul-ulangi"') == 1 and pilih.count("hr-form-kelas") == 1
    peta = _peta(pilih)
    assert peta.terdalam == 1 and pilih.count("<form") == 2


def test_radio_tombol_dan_input_tersembunyi_tetap_terkirim_ke_form_pilih_kelas():
    for batasi in (False, True):
        pilih = _badan(P.halaman_beranda(None, False, "t4", None, batasi_saran=batasi,
                                         kartu_ulangi=U.kartu_layar_awal(4, None, True)))
        peta = _peta(pilih)
        tingkat = [p for p in peta.pemilik if p[1] == "tingkat"]
        mulai = [p for p in peta.pemilik if p[0] == "button" and p[4] == P.ID_FORM_PILIH]

        assert tingkat and all(p[4] == P.ID_FORM_PILIH for p in tingkat)
        assert len(tingkat) == (1 if batasi else 8) and len(mulai) == 1
        ulangi = [p for p in peta.pemilik if p[1] == "mulai"]
        assert ulangi == [("input", "mulai", "hidden", "1", U.ALAMAT_MULAI)]  # form Ulangi tetap miliknya sendiri
        assert '<form method="post" action="%s" id="%s">' % (P.ALAMAT_MULAI, P.ID_FORM_PILIH) in pilih
        # di luar elemen form: tombol Mulai, plus dua radio Tantangan bila tidak dibatasi (dibatasi = Tantangan terkunci)
        assert pilih.count('form="%s"' % P.ID_FORM_PILIH) == (1 if batasi else 3)


def test_tanpa_kartu_ulangi_tetap_satu_form_dan_tombol_terikat():
    pilih = _badan(P.halaman_beranda(None, False, "t4", None))

    assert pilih.count("<form") == 1 and _peta(pilih).terdalam == 1
    assert pilih.index(P.COPY_BAGIAN_TANTANGAN) < pilih.index('type="submit"')


def test_ulangi_berjalan_pelanggan_berupa_tautan_tetap_di_antara_kelas_dan_tantangan():
    berjalan = SimpleNamespace(id=9, nomor_berikut=3, terjawab=2, jumlah_soal=5)
    pilih = _badan(P.halaman_beranda(None, False, "t4", None, kartu_ulangi=U.kartu_layar_awal(5, berjalan, True)))

    assert pilih.index(P.COPY_BAGIAN_BARU) < pilih.index("Lanjutkan") < pilih.index(P.COPY_BAGIAN_TANTANGAN)


def test_gratis_urutan_akhir_kelas_ulangi_tantangan_kalimat_plus_lalu_tombol():
    pilih = _badan(P.halaman_beranda(None, False, "t4", None, batasi_saran=True,
                                     kartu_ulangi=U.kartu_layar_awal(4, None, False)))
    teks = P.COPY_PLUS_KELAS

    assert pilih.index("maskot") < pilih.index(P.COPY_BAGIAN_BARU) < pilih.index('id="judul-ulangi"')
    assert pilih.index('id="judul-ulangi"') < pilih.index(P.COPY_BAGIAN_TANTANGAN) < pilih.index(teks)
    assert pilih.index(teks) < pilih.index(P.COPY_PLUS_TAUTAN) < pilih.index('type="submit"')
    assert pilih.count(P.COPY_PLUS_KELAS) == 1 and "4 soal menunggu" in pilih
    assert pilih.index(P.COPY_PLUS_TAUTAN) < pilih.rindex(P.COPY_MULAI_SOAL)


def test_gratis_dibatasi_tidak_menampilkan_kalimat_ulangi_terkunci_ganda():
    pilih = _badan(P.halaman_beranda(None, False, "t4", None, batasi_saran=True,
                                     kartu_ulangi=U.kartu_layar_awal(4, None, False)))

    assert U.COPY_PLUS_ISI not in pilih and "hr-ulangi-plus" not in pilih
    # chip: 2 tetangga + 2 Tantangan + baris Ulangi; ditambah satu kalimat umum Jagoan Plus (`_info_plus`)
    assert pilih.count("Jagoan Plus") == 2 + 2 + 1 + 1


@pytest.mark.parametrize("rakit", [
    lambda: P.halaman_beranda(None, False, None, None, kartu_ulangi=U.kartu_layar_awal(4, None, False)),
    lambda: P.halaman_beranda(None, False, "t4", None, batasi_saran=False, kartu_ulangi=U.kartu_layar_awal(4, None, False)),
    lambda: P.halaman_beranda(None, False, "t4", None, batasi_saran=True, kunci="t5",
                              kartu_ulangi=U.kartu_layar_awal(4, None, False)),
    lambda: P.halaman_beranda(None, True, "t4", None, batasi_saran=True, kartu_ulangi=U.kartu_layar_awal(4, None, False)),
    lambda: P.halaman_beranda(hs.SesiRingkas(7, "t4", "berjalan", 10, 2, 0, None), False, "t4", None, batasi_saran=True,
                              kartu_ulangi=U.kartu_layar_awal(4, None, False)),
], ids=["tanpa-saran", "tanpa-batas", "terkunci-guru", "jatah-habis", "sesi-berjalan"])
def test_kalimat_ulangi_terkunci_tetap_tampil_di_keadaan_lain(rakit):
    isi = _badan(rakit())

    assert isi.count(U.COPY_PLUS_ISI) == 1


def test_keadaan_selain_pilih_kelas_menaruh_kartu_ulangi_sesudah_badan():
    isi = _badan(P.halaman_beranda(None, True, "t4", None, kartu_ulangi=U.kartu_layar_awal(4, None, False)))

    assert isi.index(P.COPY_HABIS_JUDUL) < isi.index('id="judul-ulangi"') and P.COPY_BAGIAN_TANTANGAN not in isi


# --- ringkasan: jatah habis dan kalimat Ulangi ----------------------------------------------------------

RINGKAS = hs.RingkasanSesi("t3", 10, 8)
TOMBOL_UTAMA = '<a class="hr-tombol" href="/murid">Kembali ke beranda</a>'
TOMBOL_SEKUNDER = '<a class="hr-tombol sekunder" href="/murid">Kembali ke beranda</a>'


def test_ringkasan_jatah_habis_tanpa_latihan_lagi_dan_beranda_jadi_tombol_utama():
    isi = _badan(P.halaman_ringkasan(RINGKAS, jatah_habis=True))

    assert "Latihan lagi" not in isi and TOMBOL_UTAMA in isi and TOMBOL_SEKUNDER not in isi


def test_ringkasan_jatah_belum_habis_tetap_dua_tombol():
    isi = _badan(P.halaman_ringkasan(RINGKAS))

    assert 'href="%s">Latihan lagi</a>' % P.ALAMAT_AWAL in isi and TOMBOL_SEKUNDER in isi
    assert isi == _badan(P.halaman_ringkasan(RINGKAS, jatah_habis=False))


def test_kalimat_ulangi_dua_versi_pelanggan_dan_bukan_pelanggan():
    pelanggan = _badan(P.halaman_ringkasan(RINGKAS, ulangi_aktif=True, boleh_ulangi=True))
    gratis = _badan(P.halaman_ringkasan(RINGKAS, ulangi_aktif=True, boleh_ulangi=False))

    assert "2 soal yang belum tepat masuk ke <b>Ulangi soal salah</b>. Coba lagi besok dengan angka baru." in pelanggan
    assert ("2 soal yang belum tepat disimpan di <b>Ulangi soal salah</b>. "
            "Bisa dibuka setelah Ayah/Bunda berlangganan Latihan Harian.") in gratis
    assert "Coba lagi besok" not in gratis and "Rp" not in gratis and "—" not in gratis


def test_kalimat_ulangi_gratis_tanpa_salah_tetap_kosong():
    assert "Ulangi soal salah" not in _badan(P.halaman_ringkasan(hs.RingkasanSesi("t3", 10, 10), ulangi_aktif=True,
                                                                boleh_ulangi=False))
