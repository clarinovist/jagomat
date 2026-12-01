"""Renderer murni halaman admin sakelar fitur: satu tabel per area (fitur + Pengaturan les), escape, status,
sumber, form per baris, baca-saja, dan prasyarat.

F12: kartu per sakelar diganti satu tabel per area; kontrak form tidak berubah (sakelar fitur tetap
csrf/tinjauan/reauth ke /admin/sakelar, sakelar Pengaturan les tetap form penuh ke rutenya).
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_sakelar_pages as ui  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import sakelar_registry as reg  # noqa: E402
from admin_rekening_pages import KEADAAN_BELUM_DIPASANG, KEADAAN_TERISI  # noqa: E402

XSS = '"><script>alert(1)</script>'


def _daftar(**ganti):
    dasar = {nama: fs.Sakelar(nama, False, 0, "env") for nama in fs.NAMA_SAKELAR}
    dasar.update(ganti)
    return tuple(dasar[nama] for nama in fs.NAMA_SAKELAR)


def _nilai_les(**ganti):
    dasar = {kunci: data[1] for kunci, data in pl.DEFINISI.items()}
    dasar.update(ganti)
    return dasar


def _tokens(*nama):
    return {n: ("csrf-" + n, "tinjauan-" + n) for n in nama}


AREA_FITUR = tuple(id_area for id_area, _judul, anggota in ui.AREA
                   if any(nama in fs.NAMA_SAKELAR for nama in anggota))


def _token_area():
    """Satu tinjauan per area, seperti yang diterbitkan `admin_sakelar_http._token_area`."""
    return {id_area: ("csrf-" + id_area, "tinjauan-" + id_area) for id_area, _judul, _anggota in ui.AREA}


def _semua(daftar, tokens, *, les=None, token_les=None, **kw):
    """Seluruh isi bagian sakelar (umpan balik, catatan, galat les, tabel, catatan teknis)."""
    if tokens is not None and "token_area" not in kw:
        kw["token_area"] = _token_area()
    b = ui.bagian(daftar, tokens, les=_nilai_les() if les is None else les,
                  token_les=token_les, **kw)
    return b.umpan_balik + b.catatan + b.galat_les + b.tabel + b.catatan_teknis


def _baris(isi, sid):
    return isi.split('id="%s"' % sid, 1)[1].split("</tr>", 1)[0]


def _kartu(isi, nama):
    return _baris(isi, ui.id_kartu(nama))


def _forms(isi, aksi):
    return re.findall(r'<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(aksi), isi, re.S)


def test_setiap_sakelar_punya_label_status_sumber_revisi_dan_dampak():
    daftar = _daftar(OSN_CETAK_RINGKAS=fs.Sakelar("OSN_CETAK_RINGKAS", True, 3, "db"))
    isi = _semua(daftar, None)
    for nama in fs.NAMA_SAKELAR:
        assert reg.info(nama).label in isi and reg.info(nama).dampak in isi
    hidup_bawaan = {kunci for kunci, data in pl.DEFINISI.items() if data[0] == pl.BOOL and data[1] is True}
    assert len(hidup_bawaan) == 4  # Ruang Anak les, cek ulang, jadwal tetap, antrean WA
    assert isi.count('admin-badge admin-status-besar bien">Hidup<') == 1 + len(hidup_bawaan)
    assert isi.count('admin-badge admin-status-besar">Mati<') == len(ui.URUTAN) - 1 - len(hidup_bawaan)
    # Sumber dan revisi hanya di lipatan "Kenapa?", bukan di baris status.
    assert "diatur admin di halaman ini. Revisi 3." in _kartu(isi, "OSN_CETAK_RINGKAS")
    assert isi.count("nilai bawaan server, belum pernah diubah di sini. Revisi 0.") == len(fs.NAMA_SAKELAR) - 1
    for jargon in ("Admin (DB)", "Env (belum diatur admin)", "Sumber:"):
        assert jargon not in isi


def test_satu_tabel_per_area_memuat_semua_sakelar_sekali():
    """S2: satu tabel per area (bukan satu tabel panjang) supaya halaman lebih pendek dan mudah dipindai."""
    isi = _semua(_daftar(), _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t"))
    assert isi.count("<table") == len(ui.AREA) and isi.count("<tbody>") == len(ui.AREA)
    assert tuple(nama for _i, _j, daftar in ui.AREA for nama in daftar) == ui.URUTAN
    assert len(set(ui.URUTAN)) == len(ui.URUTAN) == len(fs.NAMA_SAKELAR) + len(ui.KUNCI_LES)
    for id_area, judul, _anggota in ui.AREA:
        assert 'id="%s"' % id_area in isi and judul in isi
    for nama in fs.NAMA_SAKELAR:
        assert isi.count('id="%s"' % ui.id_kartu(nama)) == 1
    for kunci in ui.KUNCI_LES:
        assert isi.count('id="%s"' % ui.id_baris(kunci)) == 1
    # Urutan baris mengikuti urutan area, bukan urutan registri saja.
    posisi = [isi.index('id="%s"' % ui.id_baris(nama)) if nama in ui.KUNCI_LES
              else isi.index('id="%s"' % ui.id_kartu(nama)) for nama in ui.URUTAN]
    assert posisi == sorted(posisi)


def test_tanpa_token_tampilan_baca_saja_tanpa_form():
    isi = _semua(_daftar(), None)
    assert "<form" not in isi and "baca-saja" in isi.lower()
    assert "<button" not in isi and 'name="reauth"' not in isi
    assert "Masuk melalui formulir untuk mengubah" in isi


def test_form_baris_hanya_untuk_sakelar_hidup_dan_form_area_untuk_yang_mati():
    """S3: mematikan tetap form baris (konfirmasi); menyalakan dikumpulkan satu form per area."""
    daftar = _daftar(OSN_BANK_KALIMAT=fs.Sakelar("OSN_BANK_KALIMAT", True, 2, "db"))
    isi = _semua(daftar, _tokens(*fs.NAMA_SAKELAR), token_les=("csrf-les", "tinjauan-les"))
    formulir = _forms(isi, ui.RUTE)
    mati = [f for f in formulir if "Matikan</button>" in f]
    area = [f for f in formulir if 'name="aksi" value="%s"' % ui.AKSI_AREA in f]
    assert len(mati) == 1 and "Hidupkan</button>" not in "".join(formulir)
    assert len(area) == len(AREA_FITUR)
    for f in mati:
        assert sorted(re.findall(r'name="(\w+)"', f)) == ["csrf", "reauth", "tinjauan"]
    for f in area:
        assert sorted(re.findall(r'name="(\w+)"', f)) == ["aksi", "csrf", "reauth", "tinjauan"]
    # Sakelar Pengaturan les tetap satu form per baris ke handler lamanya, dengan semua kunci DEFINISI.
    les = _forms(isi, ui.RUTE_LES)
    assert len(les) == len(ui.KUNCI_LES)
    for f in les:
        assert sorted(re.findall(r'name="(\w+)"', f)) == sorted(
            ["csrf", "tinjauan"] + list(pl.DEFINISI))


def test_sakelar_les_mengirim_nilai_lain_apa_adanya_dan_membalik_baris_ini():
    les = _nilai_les(wa_antrean_aktif=True, jendela_wa_hari=7)
    isi = _semua(_daftar(), _tokens(*fs.NAMA_SAKELAR), les=les, token_les=("csrf-les", "tinjauan-les"))
    form = next(f for f in _forms(isi, ui.RUTE_LES) if 'name="wa_antrean_aktif" value="0"' in f)
    assert '<input type="hidden" name="jendela_wa_hari" value="7">' in form
    assert '<input type="hidden" name="guru_tugas_aktif" value="1">' in form
    assert 'name="wa_antrean_aktif" value="0"' in form and ">Matikan</button>" in form
    baris = _baris(isi, ui.id_baris("xp_level_aktif"))
    assert 'name="xp_level_aktif" value="1"' in baris and ">Hidupkan</button>" in baris


def test_sandi_hanya_di_dalam_details_yang_terlipat():
    daftar = _daftar(FUNNEL_AKTIF=fs.Sakelar("FUNNEL_AKTIF", True, 2, "db"))
    isi = _semua(daftar, _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t"))
    kartu = _kartu(isi, ui.FUNNEL)
    assert re.search(r'<details class="admin-aksi-ubah"><summary class="admin-tombol">Matikan fitur ini…</summary>'
                     r'<form[^>]*>.*name="reauth".*</form></details>', kartu, re.S)
    assert "<details class=\"admin-aksi-ubah\" open" not in isi  # terlipat bawaan
    # Sandi di luar form baris hanya milik form simpan area (satu sandi per area).
    sisa = re.sub(r'<details class="admin-aksi-ubah">.*?</details>', "", isi, flags=re.S)
    area = re.findall(r'<form class="admin-area-simpan".*?</form>', sisa, re.S)
    assert len(area) == len(AREA_FITUR) and all(f.count('name="reauth"') == 1 for f in area)
    assert sisa.count('name="reauth"') == len(area)


def test_mematikan_fitur_aktif_tetap_memakai_konfirmasi_tanpa_gaya_bahaya():
    daftar = _daftar(FUNNEL_AKTIF=fs.Sakelar("FUNNEL_AKTIF", True, 4, "db"))
    isi = _semua(daftar, _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t"))
    kartu = _kartu(isi, ui.FUNNEL)
    info = reg.info("FUNNEL_AKTIF")
    form = re.search(r"<form[^>]*>", kartu).group(0)
    konfirmasi = html.unescape(re.search(r'data-konfirmasi="([^"]*)"', form).group(1))
    assert konfirmasi == "Matikan %s? %s" % (info.label, info.akibat_mati)
    assert "belum dibuka" in konfirmasi and "semua pengunjung" in konfirmasi
    assert '<button class="admin-tombol" type="submit">Matikan</button>' in kartu
    assert html.escape(info.akibat_mati) in kartu  # akibat juga terbaca sebelum form dibuka sandinya
    # Tombol netral: tidak ada kelas bahaya di seluruh tabel, termasuk mematikan.
    assert "admin-bahaya" not in isi
    mati = _kartu(_semua(_daftar(), _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t")), ui.FUNNEL)
    assert "data-konfirmasi" not in mati


def test_setiap_sakelar_punya_akibat_mati_dan_kelompok_di_registri():
    for nama in fs.NAMA_SAKELAR:
        info = reg.info(nama)
        assert info.akibat_mati.strip().endswith(".") and info.kelompok in reg.KELOMPOK
    assert set(reg.nama_kelompok(reg.KELOMPOK_PENJUALAN)) == {ui.FUNNEL, ui.TRANSFER, "DAFTAR_AKUN_ANAK", "PAKET_BELAJAR",
                                                                         "DAFTAR_GURU"}


def test_status_hidup_mati_menonjol_dan_istilah_teknis_hilang():
    isi = _semua(_daftar(), _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t"))
    for jargon in ("runtime produksi", "funnel", "Funnel", "env", "Perubahan pertama menyimpan nilai env"):
        assert jargon not in re.sub(r'(name|id|value)="[^"]*"', "", isi), jargon


def test_nama_dan_target_tidak_pernah_menjadi_field_form():
    isi = _semua(_daftar(), _tokens(*fs.NAMA_SAKELAR), token_les=("c", "t"))
    for terlarang in ('name="nama"', 'name="aktif"', 'name="revisi"', 'name="target_id"'):
        assert terlarang not in isi


def test_prasyarat_belum_terpenuhi_tanpa_form_dan_tombol_nyalakan_nonaktif():
    isi = _semua(_daftar(), _tokens(*(n for n in fs.NAMA_SAKELAR if n != "PESANAN_TRANSFER_AKTIF")),
                 prasyarat={"PESANAN_TRANSFER_AKTIF": ("Funnel harus aktif.", ui.COPY_BELUM_REKENING)})
    baris = _kartu(isi, "PESANAN_TRANSFER_AKTIF")
    assert reg.info("PESANAN_TRANSFER_AKTIF").label in baris
    assert "Funnel harus aktif." in baris and ui.COPY_BELUM_REKENING in baris
    assert 'href="/admin/pesanan/rekening"' in baris  # prasyarat rekening memberi tautan
    assert "disabled" in baris and "<form" not in baris
    assert 'name="PESANAN_TRANSFER_AKTIF"' not in isi  # tanpa centang untuk yang prasyaratnya belum
    assert len(_forms(isi, ui.RUTE)) == len(AREA_FITUR)  # satu form simpan per area bersakelar fitur


def test_nilai_dinamis_di_escape():
    isi = _semua(_daftar(), {"FUNNEL_AKTIF": (XSS, XSS)}, token_les=(XSS, XSS),
                 prasyarat={"PESANAN_TRANSFER_AKTIF": (XSS,)}, hasil="tersimpan")
    assert "<script>" not in isi and "&lt;script&gt;" in isi


def test_hasil_tak_dikenal_tidak_menampilkan_umpan_balik():
    assert 'role="status"' not in _semua(_daftar(), None, hasil=XSS)
    assert 'role="status"' in _semua(_daftar(), None, hasil="tersimpan")


def test_les_tak_terbaca_jujur_tanpa_menebak_mati():
    b = ui.bagian(_daftar(), None, les=None)
    assert ui.COPY_LES_TIDAK_TERBACA in b.galat_les and 'role="alert"' in b.galat_les
    assert "admin-galat" not in b.tabel
    assert b.tabel.count("Tidak bisa dibaca") == len(ui.KUNCI_LES)  # data tak terbaca bukan "Mati"
    assert ui.COPY_LES_TIDAK_TERBACA not in _semua(_daftar(), None) and b.galat_les != ""


def _checklist(rekening, qris_tutup, transfer_aktif):
    return ui.checklist_transfer(rekening=rekening, qris_tutup=qris_tutup, transfer_aktif=transfer_aktif)


def _status_langkah(isi):
    """[(kelas status, teks)] per langkah bernomor."""
    return [(m.group(1), m.group(2)) for m in re.finditer(
        r'<li class="admin-langkah-item (\S+)"><div class="admin-langkah-isi"><strong>(.*?)</strong>', isi)]


def test_checklist_transfer_semua_belum():
    isi = _checklist("kosong", False, False)
    assert isi.count('<li class="admin-langkah-item') == 3 and "<ol" in isi
    assert [s for s, _t in _status_langkah(isi)] == ["belum", "belum", "belum"]
    assert 'href="/admin/pesanan/rekening">Isi di halaman rekening</a>' in isi
    assert 'href="#pembayaran">Pembayaran QRIS</a>' in isi
    assert 'href="#%s">Pembayaran transfer rekening</a>' % ui.id_kartu(ui.TRANSFER) in isi
    assert "<form" not in isi and "<button" not in isi


def test_checklist_transfer_sebagian_selesai():
    isi = _checklist(KEADAAN_TERISI, False, False)
    assert [s for s, _t in _status_langkah(isi)] == ["selesai", "belum", "belum"]
    assert "Lihat atau ubah rekening" in isi and "QRIS masih terbuka" in isi


def test_checklist_transfer_semua_selesai():
    isi = _checklist(KEADAAN_TERISI, True, True)
    assert [s for s, _t in _status_langkah(isi)] == ["selesai", "selesai", "selesai"]
    assert isi.count('admin-badge bien">Selesai<') == 3 and "QRIS sudah tertutup" in isi and "Sudah menyala" in isi


def test_checklist_transfer_skema_rekening_belum_dipasang_jujur_dan_tanpa_tautan():
    isi = _checklist(KEADAAN_BELUM_DIPASANG, True, False)
    assert _status_langkah(isi)[0][0] == "belum"
    assert "belum dipasang operator" in isi and 'href="/admin/pesanan/rekening"' not in isi


def test_checklist_transfer_status_tak_terbaca_bukan_selesai():
    isi = _checklist(None, None, False)
    assert [s for s, _t in _status_langkah(isi)] == ["tak-tahu", "tak-tahu", "belum"]
    assert isi.count("Belum bisa diperiksa") == 2


def test_halaman_galat_jujur_tanpa_form_dan_tanpa_path():
    isi = ui.halaman_galat()
    assert 'role="alert"' in isi and "<form" not in isi and "/data/" not in isi and ".db" not in isi


def test_registry_seed_env_memetakan_semua_nama_ke_bool_dan_env_tak_sah_jadi_false(monkeypatch):
    monkeypatch.setenv("OSN_CETAK_RINGKAS", "1")
    monkeypatch.setenv("OSN_BANK_KALIMAT", "bukan-nol-satu")
    monkeypatch.setenv("FUNNEL_AKTIF", " 1 ")
    monkeypatch.setenv("OSN_CEK_BLUEPRINT", "1")
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "bukan-nol-satu")
    monkeypatch.setenv("OSN_MATEMATIKA_AWAL", "bukan-nol-satu")
    monkeypatch.delenv("PESANAN_TRANSFER_AKTIF", raising=False)
    monkeypatch.delenv("OSN_LOMBA", raising=False)
    monkeypatch.delenv("DAFTAR_AKUN_ANAK", raising=False)
    monkeypatch.delenv("LATIHAN_HARIAN", raising=False)
    monkeypatch.delenv("PAKET_BELAJAR", raising=False)
    monkeypatch.delenv("DAFTAR_GURU", raising=False)
    monkeypatch.delenv("OSN_MATERI_DASAR", raising=False)
    seed = reg.seed_env()
    assert set(seed) == set(fs.NAMA_SAKELAR) and all(type(v) is bool for v in seed.values())
    assert seed == {"FUNNEL_AKTIF": True, "PESANAN_TRANSFER_AKTIF": False,
                    "OSN_CETAK_RINGKAS": True, "OSN_BANK_KALIMAT": False, "OSN_LOMBA": False,
                    "DAFTAR_AKUN_ANAK": False, "LATIHAN_HARIAN": False, "PAKET_BELAJAR": False,
                    "DAFTAR_GURU": False, "OSN_CEK_BLUEPRINT": True, "OSN_DASAR_LENGKAP": True,
                    "OSN_BILANGAN_SEKOLAH": False, "OSN_MATEMATIKA_AWAL": False, "OSN_MATERI_DASAR": False}


def test_navigasi_admin_memuat_sakelar_fitur_di_grup_sistem():
    import admin_pages
    assert ("operasional", "Pengaturan layanan", "/admin/sakelar") in admin_pages.SECTION
    assert ("sakelar", "Sakelar fitur", "/admin/sakelar") in admin_pages.SECTION
    assert "sakelar" in dict(admin_pages.GRUP_SECTION)["Sistem"]
    assert "operasional" not in [sid for _g, daftar in admin_pages.GRUP_SECTION for sid in daftar]
    assert "sakelar" in admin_pages.SECTION_LOKAL
    # Id lama "operasional" tetap sah dan menyorot butir Sakelar fitur.
    for section in ("sakelar", "operasional"):
        isi = admin_pages.halaman_admin(section, "", pengguna="Pengelola").decode()
        assert isi.count('<a href="/admin/sakelar" aria-current="page">') == 2  # desktop + seluler
        assert '<strong>Sakelar fitur</strong>' in isi


def test_registry_info_lengkap_dan_nama_asing_ditolak():
    for nama in fs.NAMA_SAKELAR:
        info = reg.info(nama)
        assert info.label.strip() and info.dampak.strip().endswith(".")
    with pytest.raises(KeyError):
        reg.info("PENDAMPING_AKTIF")
