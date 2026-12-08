"""Baris antrean WA ikut mockup (P6b): `.antre`, gelembung pesan, dan kartu "Pesan ke guru" dengan "Isi nomor guru".

Render murni (tanpa basis data): aturan tampilan saja. Handler POST tidak disentuh.
"""
from __future__ import annotations

import wa_antrean
import wa_antrean_admin_http as wah

NOMOR_SINTETIS = "6281312345678"
TOKEN_SINTETIS = {"csrf": "csrf_sintetis", "tinjauan": "tinjauan_sintetis"}


def _butir(**ubah):
    tautan = wa_antrean.tautan_wa(NOMOR_SINTETIS, "Halo")
    butir = {"kunci": "daftar:1", "momen": wa_antrean.DAFTAR, "siswa_id": 1, "nama": "Anak Contoh Satu",
             "wa": NOMOR_SINTETIS, "tautan_wa": tautan, "url": "https://jagomat.id/ortu/tes", "teks": "Halo Ayah/Bunda",
             "waktu": "2026-12-08T10:00:00"}
    return {**butir, **ubah}


def test_baris_antrean_memakai_kelas_antre_dengan_pesan_dan_tandai_terkirim():
    html = wah._antre(_butir(), TOKEN_SINTETIS)
    assert html.startswith('<div class="antre">')
    assert '<details class="antre-pesan">' in html and '<div class="gelembung">Halo Ayah/Bunda</div>' in html
    assert "Buka WhatsApp" in html and "Tandai terkirim" in html
    assert "+62 ••• 5678" in html and NOMOR_SINTETIS not in html.replace(wa_antrean.tautan_wa(NOMOR_SINTETIS, "Halo"), "")


def test_baris_antrean_tertahan_tanpa_nomor_tanpa_tandai_terkirim():
    html = wah._antre(_butir(wa=None, tautan_wa=None), TOKEN_SINTETIS)
    assert "Tertahan" in html and "Tandai terkirim" not in html and "Buka WhatsApp" not in html


def test_pesan_ke_guru_tanpa_nomor_menawarkan_isi_nomor_guru_ke_detail_guru():
    butir = {"kunci": "tawar:1", "momen": "Tawaran pengganti", "guru_id": "akun_guru a", "nama_guru": "Guru Contoh",
             "wa": None, "tautan_wa": None, "teks": "Halo Kak Guru Contoh"}
    html = wah._antre_guru(butir, TOKEN_SINTETIS)
    assert 'href="/admin?section=guru&amp;id=akun_guru%20a"' in html and "Isi nomor guru" in html
    assert "Tandai terkirim" not in html and "Tertahan: Nomor WhatsApp guru belum ada." in html


def test_kartu_pesan_ke_guru_tanpa_butir_menyebut_tidak_ada_yang_menunggu():
    html = wah._bagian_guru([], {})
    assert "Pesan ke guru" in html and "Tidak ada pesan guru yang menunggu." in html


def test_terkirim_kosong_jadi_kartu_kosong_bermaskot_seperti_mockup():
    html = wah._tabel_terkirim([], 14, {})
    assert 'admin-kosong-kartu' in html and "Belum ada pesan terkirim" in html
    assert "Pesan yang ditandai terkirim muncul di sini selama 14 hari." in html
    assert "<table" not in html


def test_pratinjau_templat_berbentuk_gelembung_chat():
    html = wah._pratinjau("Halo {nama}, tagihan sudah terbit.")
    assert '<div class="admin-pratinjau" aria-label="Pratinjau pesan"><div class="gelembung">' in html


def test_buka_whatsapp_tombol_kecil_sekunder_seperti_tandai_di_baris():
    html = wah._antre(_butir(), TOKEN_SINTETIS)
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="' in html
    assert "Buka WhatsApp</a>" in html and 'class="admin-tombol admin-tombol-kecil" type="submit">Tandai terkirim' in html


def test_lihat_pesan_berganti_tutup_dan_gelembung_melebar_saat_dibuka():
    """G2-46 (mockup): tombol "Lihat pesan" <-> "Tutup"; kolom aksi melebar penuh saat pesan dibuka."""
    import admin_style_features
    import design_tokens as T
    import wa_antrean_admin_http as wa_http_g246
    isi = wa_http_g246._sel_pesan("Halo, pesan sintetis.")
    assert '<span class="admin-label-tertutup">Lihat pesan</span><span class="admin-label-terbuka">Tutup</span>' in isi
    css = admin_style_features.gaya_fitur(T)
    assert ".antre-pesan:not([open]) .admin-label-terbuka, .antre-pesan[open] .admin-label-tertutup" in css
    assert ".admin-kartu .antre-aksi:has(.antre-pesan[open]) {{ flex: 1 1 100%; }}".replace("{{", "{").replace("}}", "}") in css
