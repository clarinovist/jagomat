"""Render murni halaman Harga admin (admin_harga_pages): escape, baca-saja, tanpa form saat skema belum, teks tegas.

Tanpa I/O dan tanpa DB. Data SINTETIS.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_harga_baca as baca  # noqa: E402
import admin_harga_pages as ui  # noqa: E402
import harga  # noqa: E402
import admin_rekening_pages as rekening_ui  # noqa: E402
import harga_aturan  # noqa: E402

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")


def _produk(diubah=""):
    return (
        baca.BarisProduk("private", "Private", 640_000, True, diubah, 591_000),
        baca.BarisProduk("mini", "Mini Class", 300_000, True, "", 251_000),
        baca.BarisProduk("peta", "Peta Kemampuan", 49_000, False),
    )


def _tampilan(*, terpasang=True, produk=None, riwayat=()):
    return baca.Tampilan(
        terpasang=terpasang, produk=produk or _produk(), riwayat=riwayat,
        harian=(baca.BarisHarian("bulanan", "Bulanan", 39_000), baca.BarisHarian("tahunan", "Tahunan", 299_000)))


def _tokens():
    return {"private": TOKEN, "mini": TOKEN}


def test_halaman_memuat_produk_harian_dan_teks_tagihan_baru():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    for teks in ("Private", "Mini Class", "Peta Kemampuan", "Bulanan", "Tahunan", "belum bisa diatur dari admin", "Rp640.000",
                 "Rp591.000", "Rp251.000", "Rp49.000", "tetap", ui.COPY_TAGIHAN_BARU):
        assert teks in isi, teks


def test_form_hanya_untuk_produk_yang_boleh_diubah_dan_field_kode_terikat():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    assert isi.count('name="harga_baru"') == 2
    assert 'name="kode" value="private"' in isi and 'name="kode" value="mini"' in isi
    assert 'value="peta"' not in isi and 'value="harian"' not in isi


def test_input_harga_teks_numerik_bukan_type_number_dengan_pola_dari_konstanta():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    assert 'type="number"' not in isi and 'inputmode="numeric"' in isi
    assert 'pattern="%s"' % ui.pola_isian_harga() in isi


def test_pola_dan_rentang_tampil_dari_konstanta_harga_aturan(monkeypatch):
    monkeypatch.setattr(harga_aturan, "HARGA_MAKS", 12_345_678)
    monkeypatch.setattr(harga_aturan, "KELIPATAN", 500)
    assert ui.pola_isian_harga() == "[0-9]{1,8}"
    isi = ui.halaman(_tampilan(), _tokens(), None)
    assert "Rp12.345.678" in isi and "Rp500" in isi


def test_tanpa_tokens_tampil_baca_saja_tanpa_form():
    isi = ui.halaman(_tampilan(), None, None)
    assert ui.COPY_TANPA_SESI in isi and "<form" not in isi and 'name="harga_baru"' not in isi


def test_skema_belum_terpasang_tanpa_form_dan_catatan_belum_dipasang():
    isi = ui.halaman(_tampilan(terpasang=False), None, None)
    assert ui.COPY_BELUM_DIPASANG in isi and "<form" not in isi and 'name="harga_baru"' not in isi
    # Peringatan "belum dipasang" tidak boleh dibarengi ajakan "masuk melalui formulir" yang bertentangan.
    assert ui.COPY_TANPA_SESI not in isi and ui.COPY_TAGIHAN_BARU not in isi


def test_sumber_diubah_admin_menampilkan_waktu():
    produk = (baca.BarisProduk("private", "Private", 700_000, True, "2026-11-25T08:00:00", 651_000),) + _produk()[1:]
    isi = ui.halaman(_tampilan(produk=produk), _tokens(), None)
    assert '<time datetime="2026-11-25T08:00:00">25 Nov 2026</time>' in isi


def test_riwayat_tampil_sesuai_urutan_masukan_dan_nilai_dinamis_di_escape():
    riwayat = (
        harga.RiwayatHarga(2, "mini", 300_000, 320_000, "<img src=x>", "2026-11-25T09:00:00"),
        harga.RiwayatHarga(1, "private", None, 700_000, "admin-sintetis", "2026-11-25T08:00:00"),
    )
    isi = ui.halaman(_tampilan(riwayat=riwayat), _tokens(), None)
    assert "&lt;img src=x&gt;" in isi and "<img src=x>" not in isi
    assert isi.index("2026-11-25T09:00:00") < isi.index("2026-11-25T08:00:00")


def test_hasil_hanya_dari_kode_dikenal():
    assert 'role="status"' in ui.halaman(_tampilan(), _tokens(), "tersimpan")
    assert 'role="status"' not in ui.halaman(_tampilan(), _tokens(), "sembarang")


def test_galat_isian_di_escape_sekali():
    isi = ui.galat_isian("<b>x</b>")
    assert "&lt;b&gt;x&lt;/b&gt;" in isi and "<b>x</b>" not in isi


def test_galat_belum_dipasang_dan_layanan_tanpa_detail_internal():
    assert ui.COPY_BELUM_DIPASANG in ui.galat_belum_dipasang()
    galat = ui.galat_layanan()
    assert "Tidak ada yang diubah" in galat
    assert "sqlite" not in galat.lower() and "harga_riwayat" not in galat


def test_tautan_pengaturan_menunjuk_rute_harga():
    assert 'href="%s"' % ui.RUTE in ui.tautan_pengaturan()


# --- Ikut mockup (4 Des 2026): tata letak Harga & rekening -----------------------------------------

KEADAAN_TERISI = {"status": rekening_ui.KEADAAN_TERISI, "nama_bank": "Bank Contoh", "nomor": "1234567890",
                  "atas_nama": "Jagomat Contoh", "revisi": 2, "diperbarui": "2026-11-25T08:00:00",
                  "actor": "admin-sintetis"}


def test_tabel_harga_memakai_kolom_mockup_dan_tanpa_judul_kartu_ganda():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    for kepala in ("<th>Produk</th>", "<th data-angka>Harga aktif</th>", "<th>Diubah</th>", "<th>Aksi</th>"):
        assert kepala in isi, kepala
    assert "Berlaku sejak" not in isi and "<h2>Harga produk</h2>" not in isi
    assert 'aria-label="Harga produk"' in isi


def test_baca_saja_memakai_chip_per_baris_dan_satu_kalimat_di_bawah_tabel():
    isi = ui.halaman(_tampilan(), None, None)
    assert isi.count('<span class="admin-chip admin-chip-netral">baca-saja</span>') == 5
    assert isi.count(ui.COPY_TANPA_SESI) == 1
    assert "Belum bisa diatur" not in isi


def test_ubah_harga_berupa_baris_terbuka_dan_produk_satu_baris_berinfo_deposit():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    assert isi.count('href="#ubah-') == 2  # Private dan Mini; harian tanpa isian
    assert "Rentang Rp10.000–Rp" in isi and "perlu centang" in isi and "Saya yakin" in isi
    assert "8 pertemuan · potongan deposit Peta Rp49.000" in isi


def test_kartu_rekening_harga_baca_saja_satu_baris_dengan_tautan_ubah():
    isi = rekening_ui.kartu_harga_baca(KEADAAN_TERISI, sakelar_aktif=True)
    assert 'class="admin-kartu admin-rekening-baris" id="rekening"' in isi
    assert "******7890" in isi and "a.n. Jagomat Contoh" in isi
    assert '<a class="admin-tombol admin-tombol-sekunder" href="%s">Ubah rekening</a>' % rekening_ui.RUTE_REKENING in isi
    assert "<form" not in isi and "1234567890" not in isi


def test_kartu_rekening_dengan_form_terlipat_dan_halaman_rekening_terbuka():
    token = ("csrf-sintetis", "tinjauan-sintetis")
    lipat = rekening_ui.kartu_ubah(KEADAAN_TERISI, token)
    assert '<details class="admin-rekening-ubah">' in lipat and 'name="nomor_rekening"' in lipat
    assert '<details class="admin-rekening-ubah" open>' in rekening_ui.halaman(KEADAAN_TERISI, token)


def test_kartu_rekening_kosong_menunjukkan_belum_diisi_tanpa_nomor():
    kosong = dict(KEADAAN_TERISI, status=rekening_ui.KEADAAN_KOSONG)
    isi = rekening_ui.kartu_harga_baca(kosong, sakelar_aktif=False)
    assert "Belum diisi" in isi and "******" not in isi


def test_keterangan_private_dan_mini_ikut_mockup_dengan_angka_deposit_dari_aturan():
    isi = ui.halaman(_tampilan(), _tokens(), None)
    minus = chr(0x2212)  # tanda minus di rumus mockup: "harga − Rp49.000"
    assert "8 pertemuan · potongan deposit Peta Rp49.000" in isi
    assert "8 pertemuan · maks 5 anak<" in isi and "maks 5 anak · potongan" not in isi
    assert "Tagihan setelah potongan deposit Peta = harga " + minus + " Rp49.000." in isi
    assert isi.count("Tagihan setelah potongan deposit Peta =") == 1  # rumus hanya di lipatan Private
    assert "Tagihan setelah potongan deposit: Rp251.000" in isi and "Tagihan setelah potongan deposit: Rp591.000" in isi
    # Keputusan Pemilik 4 Des 2026: tagihan bersih di lipatan Ubah, bukan di baris tabel (selama form tersedia).
    for tagihan in ("Tagihan setelah potongan deposit: Rp591.000", "Tagihan setelah potongan deposit: Rp251.000"):
        assert isi.index('class="admin-ubah-baris"') < isi.index(tagihan)
    baca_saja = ui.halaman(_tampilan(), None, None)
    assert "Tagihan setelah potongan deposit: Rp591.000" in baca_saja and "<details" not in baca_saja


def test_form_harian_memakai_label_harga_baru_dan_rentang_seperti_mockup():
    import html as html_lib
    from types import SimpleNamespace

    import admin_harga_pages as ui

    baris = SimpleNamespace(medan="harga_harian_bulanan", label="Latihan Harian per bulan")
    isian = SimpleNamespace(nilai={"harga_harian_bulanan": "19000"})

    form = ui._form_harian(baris, isian, ("csrf-x", "tinjauan-x"))

    assert "Harga baru (Rp, tanpa titik)" in form
    assert html_lib.escape(ui._rentang_teks(), quote=True) in form
    assert "Latihan Harian per bulan (Rp" not in form
