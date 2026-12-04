"""Bukti payload: select lama (HEAD) vs pil/kartu radio baru untuk field yang dikonversi.

Markup LAMA adalah hasil render HEAD untuk input sintetis yang sama, disalin sebagai literal sebelum kode diedit.
Tiap kasus membuktikan: nama field tidak berubah, payload form (serialisasi ala browser) sama dengan payload
select lama, payload itu sama dengan nilai bawaan select lama (opsi terpilih, atau opsi pertama bila tidak ada
yang cocok), dan teks opsi sama persis. Data sintetis saja.
"""
import re
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace as NS

import pytest

import admin_daftar_pages as D
import admin_kurikulum_cetakan_pages as KUR
import admin_labels as L
import admin_pages as P
import admin_research_pages as RP
import admin_serah_terima_http as SERAH
import research_instrument
from form_serial_kit import nama_kontrol, serialisasi_form
from test_admin_pages import _keluarga

SEKARANG = datetime(2026, 9, 16, 12, tzinfo=L.WIB)
FORM_KELUARGA = "form-cari-keluarga"
POLA_PESAN = r'<div class="admin-bagian"><fieldset.*?</fieldset></div>'
POLA_PANEL_KELUARGA = r'<div class="admin-grup-cari">.*?</details>'
POLA_RISET = r'<fieldset class="pil-grup"><legend>Status (?:jawaban|klarifikasi)</legend>.*?</fieldset>'
POLA_RADIO = r'<input type="radio"[^>]*>'

# Markup LAMA: hasil render HEAD (sebelum konversi), disalin apa adanya.
PESAN_LAMA = {
    "standard": (
        "<div class=\"admin-bagian\"><label>Pesan saat ditutup<select name=\"pesan_kode\"><option value=\"clos"
        "ed_standard\" selected>Pendaftaran baru sedang ditutup</option><option value=\"closed_maintenance\""
        ">Pendaftaran sementara ditutup untuk pemeliharaan</option></select></label></div>"
    ),
    "maintenance": (
        "<div class=\"admin-bagian\"><label>Pesan saat ditutup<select name=\"pesan_kode\"><option value=\"clos"
        "ed_standard\">Pendaftaran baru sedang ditutup</option><option value=\"closed_maintenance\" selected"
        ">Pendaftaran sementara ditutup untuk pemeliharaan</option></select></label></div>"
    ),
    "lain": (
        "<div class=\"admin-bagian\"><label>Pesan saat ditutup<select name=\"pesan_kode\"><option value=\"clos"
        "ed_standard\">Pendaftaran baru sedang ditutup</option><option value=\"closed_maintenance\">Pendafta"
        "ran sementara ditutup untuk pemeliharaan</option></select></label></div>"
    ),
}

NAMA_LAMA = {
    "ya": (
        "<label>Pakai nama anak ({nama}) di teks<select name=\"nama\"><option value=\"ya\" selected>ya</optio"
        "n><option value=\"tidak\">tidak</option></select></label>"
    ),
    "tidak": (
        "<label>Pakai nama anak ({nama}) di teks<select name=\"nama\"><option value=\"ya\">ya</option><option"
        " value=\"tidak\" selected>tidak</option></select></label>"
    ),
    "asing": (
        "<label>Pakai nama anak ({nama}) di teks<select name=\"nama\"><option value=\"ya\">ya</option><option"
        " value=\"tidak\">tidak</option></select></label>"
    ),
}

KELUARGA_LAMA = {
    "umum": (
        "<div class=\"admin-grup-cari\"><form id=\"form-cari-keluarga\" class=\"admin-form-cari\" method=\"post\""
        " action=\"/admin\"><input type=\"hidden\" name=\"mode\" value=\"cari\"><input type=\"hidden\" name=\"sectio"
        "n\" value=\"keluarga\"><input type=\"hidden\" name=\"csrf\" value=\"CSRF\"><input type=\"hidden\" name=\"sta"
        "tus\" value=\"semua\"><input type=\"hidden\" name=\"memiliki_anak\" value=\"semua\"><label class=\"admin-c"
        "ari\"><span class=\"admin-sr\">Cari alias akun</span><input name=\"cari\" maxlength=\"80\" value=\"\" aut"
        "ocomplete=\"off\" placeholder=\"Cari alias akun\"></label><button class=\"admin-tombol admin-tombol-s"
        "ekunder\" type=\"submit\">Cari</button></form><a class=\"admin-tautan admin-tautan-kecil\" href=\"/adm"
        "in/tinjau?aksi=account_teacher_create\">Buat akun guru</a></div><!--/kepala-cari--><details class"
        "=\"admin-filter-lanjutan\" open><summary>Filter lanjutan</summary><div><label>Kategori akun<select"
        " form=\"form-cari-keluarga\" name=\"kategori\"><option value=\"semua\">Semua</option><option value=\"or"
        "ang_tua\" selected>Orang tua</option><option value=\"pemilik_tanpa_akun\">Belum punya akun</option>"
        "</select></label><label>Aktivitas terakhir<select form=\"form-cari-keluarga\" name=\"aktivitas\"><op"
        "tion value=\"kapan_saja\">Kapan saja</option><option value=\"7_hari\" selected>7 hari terakhir</opti"
        "on><option value=\"30_hari\">30 hari terakhir</option><option value=\"belum_pernah\">Belum pernah</o"
        "ption></select></label><button class=\"admin-tombol admin-tombol-sekunder\" type=\"submit\" form=\"fo"
        "rm-cari-keluarga\">Terapkan</button></div></details>"
    ),
    "cari": (
        "<div class=\"admin-grup-cari\"><form id=\"form-cari-keluarga\" class=\"admin-form-cari\" method=\"post\""
        " action=\"/admin\"><input type=\"hidden\" name=\"mode\" value=\"cari\"><input type=\"hidden\" name=\"sectio"
        "n\" value=\"keluarga\"><input type=\"hidden\" name=\"csrf\" value=\"CSRF\"><label class=\"admin-cari\"><spa"
        "n class=\"admin-sr\">Cari alias akun</span><input name=\"cari\" maxlength=\"80\" value=\"x\" autocomplet"
        "e=\"off\" placeholder=\"Cari alias akun\"></label><button class=\"admin-tombol admin-tombol-sekunder\""
        " type=\"submit\">Cari</button></form><a class=\"admin-tautan admin-tautan-kecil\" href=\"/admin/tinja"
        "u?aksi=account_teacher_create\">Buat akun guru</a></div><!--/kepala-cari--><details class=\"admin-"
        "filter-lanjutan\" open><summary>Filter lanjutan</summary><div><label>Kategori akun<select form=\"f"
        "orm-cari-keluarga\" name=\"kategori\"><option value=\"semua\">Semua</option><option value=\"orang_tua\""
        ">Orang tua</option><option value=\"pemilik_tanpa_akun\" selected>Belum punya akun</option></select"
        "></label><label>Aktivitas terakhir<select form=\"form-cari-keluarga\" name=\"aktivitas\"><option val"
        "ue=\"kapan_saja\">Kapan saja</option><option value=\"7_hari\">7 hari terakhir</option><option value="
        "\"30_hari\">30 hari terakhir</option><option value=\"belum_pernah\" selected>Belum pernah</option></"
        "select></label><label>Kondisi<select form=\"form-cari-keluarga\" name=\"status\"><option value=\"semu"
        "a\">Semua</option><option value=\"perlu_perhatian\" selected>Perlu perhatian</option><option value="
        "\"normal\">Normal</option></select></label><label>Memiliki siswa<select form=\"form-cari-keluarga\" "
        "name=\"memiliki_anak\"><option value=\"semua\">Semua</option><option value=\"ya\" selected>Memiliki si"
        "swa</option><option value=\"tidak\">Belum ada siswa</option></select></label><button class=\"admin-"
        "tombol admin-tombol-sekunder\" type=\"submit\" form=\"form-cari-keluarga\">Terapkan</button></div></d"
        "etails>"
    ),
    "asing": (
        "<div class=\"admin-grup-cari\"><form id=\"form-cari-keluarga\" class=\"admin-form-cari\" method=\"post\""
        " action=\"/admin\"><input type=\"hidden\" name=\"mode\" value=\"cari\"><input type=\"hidden\" name=\"sectio"
        "n\" value=\"keluarga\"><input type=\"hidden\" name=\"csrf\" value=\"CSRF\"><label class=\"admin-cari\"><spa"
        "n class=\"admin-sr\">Cari alias akun</span><input name=\"cari\" maxlength=\"80\" value=\"x\" autocomplet"
        "e=\"off\" placeholder=\"Cari alias akun\"></label><button class=\"admin-tombol admin-tombol-sekunder\""
        " type=\"submit\">Cari</button></form><a class=\"admin-tautan admin-tautan-kecil\" href=\"/admin/tinja"
        "u?aksi=account_teacher_create\">Buat akun guru</a></div><!--/kepala-cari--><details class=\"admin-"
        "filter-lanjutan\" open><summary>Filter lanjutan</summary><div><label>Kategori akun<select form=\"f"
        "orm-cari-keluarga\" name=\"kategori\"><option value=\"semua\">Semua</option><option value=\"orang_tua\""
        ">Orang tua</option><option value=\"pemilik_tanpa_akun\">Belum punya akun</option></select></label>"
        "<label>Aktivitas terakhir<select form=\"form-cari-keluarga\" name=\"aktivitas\"><option value=\"kapan"
        "_saja\" selected>Kapan saja</option><option value=\"7_hari\">7 hari terakhir</option><option value="
        "\"30_hari\">30 hari terakhir</option><option value=\"belum_pernah\">Belum pernah</option></select></"
        "label><label>Kondisi<select form=\"form-cari-keluarga\" name=\"status\"><option value=\"semua\">Semua<"
        "/option><option value=\"perlu_perhatian\">Perlu perhatian</option><option value=\"normal\">Normal</o"
        "ption></select></label><label>Memiliki siswa<select form=\"form-cari-keluarga\" name=\"memiliki_ana"
        "k\"><option value=\"semua\">Semua</option><option value=\"ya\">Memiliki siswa</option><option value=\""
        "tidak\">Belum ada siswa</option></select></label><button class=\"admin-tombol admin-tombol-sekunde"
        "r\" type=\"submit\" form=\"form-cari-keluarga\">Terapkan</button></div></details>"
    ),
}

RISET_LAMA = {
    "kosong": [
        (
            "<label>Status jawaban<select name=\"status_jawaban\"><option value=\"dijawab\" selected>Dijawab</opt"
            "ion><option value=\"tidak_dibahas\">Tidak dibahas</option><option value=\"tidak_tahu\">Responden tid"
            "ak tahu</option><option value=\"menolak\">Responden tidak ingin menjawab</option></select></label>"
        ),
        (
            "<label>Status klarifikasi<select name=\"status_klarifikasi\"><option value=\"tidak_perlu\" selected>"
            "Tidak perlu klarifikasi</option><option value=\"sudah\">Sudah diklarifikasi</option><option value="
            "\"ambigu\">Masih ambigu</option></select></label>"
        ),
    ],
    "terisi": [
        (
            "<label>Status jawaban<select name=\"status_jawaban\"><option value=\"dijawab\">Dijawab</option><opti"
            "on value=\"tidak_dibahas\">Tidak dibahas</option><option value=\"tidak_tahu\">Responden tidak tahu</"
            "option><option value=\"menolak\" selected>Responden tidak ingin menjawab</option></select></label>"
        ),
        (
            "<label>Status klarifikasi<select name=\"status_klarifikasi\"><option value=\"tidak_perlu\">Tidak per"
            "lu klarifikasi</option><option value=\"sudah\">Sudah diklarifikasi</option><option value=\"ambigu\" "
            "selected>Masih ambigu</option></select></label>"
        ),
    ],
    "readonly": [
        (
            "<label>Status jawaban<select name=\"status_jawaban\" disabled><option value=\"dijawab\">Dijawab</opt"
            "ion><option value=\"tidak_dibahas\">Tidak dibahas</option><option value=\"tidak_tahu\" selected>Resp"
            "onden tidak tahu</option><option value=\"menolak\">Responden tidak ingin menjawab</option></select"
            "></label>"
        ),
        (
            "<label>Status klarifikasi<select name=\"status_klarifikasi\" disabled><option value=\"tidak_perlu\">"
            "Tidak perlu klarifikasi</option><option value=\"sudah\" selected>Sudah diklarifikasi</option><opti"
            "on value=\"ambigu\">Masih ambigu</option></select></label>"
        ),
    ],
}

SERAH_LAMA = (
    "<label>Tindakan<select name=\"terbit\"><option value=\"0\">Simpan sebagai draf</option><option value"
    "=\"1\" selected>Terbitkan ke guru tujuan</option></select></label>"
)


def _kawasan(html, pola):
    cocok = re.search(pola, html, re.S)
    assert cocok, pola
    return cocok.group(0)


def _label_lama(lama, nama):
    blok = re.search(r'<select[^>]* name="%s"[^>]*>(.*?)</select>' % nama, lama, re.S).group(1)
    return re.findall(r'<option[^>]*>(.*?)</option>', blok)


def _label_baru(baru, legend):
    blok = re.search(r'<legend>%s</legend>(.*?)</fieldset>' % re.escape(legend), baru, re.S).group(1)
    return re.findall(r'class="(?:pil-isi|kartu-radio-judul)">(.*?)</span>', blok)


@pytest.mark.parametrize("kasus, status, payload", [
    ("standard", NS(dibuka=False, pesan_kode="closed_standard"), [("pesan_kode", "closed_standard")]),
    ("maintenance", NS(dibuka=True, pesan_kode="closed_maintenance"), [("pesan_kode", "closed_maintenance")]),
    ("lain", NS(dibuka=False, pesan_kode="hubungi admin bebas"), [("pesan_kode", "closed_standard")]),
])
def test_pesan_pendaftaran_sama_dengan_select_lama(kasus, status, payload):
    lama = PESAN_LAMA[kasus]
    baru = _kawasan(P._form_pendaftaran(status, "CSRF", "TOKEN"), POLA_PESAN)
    assert "<select" not in baru
    assert serialisasi_form(lama) == serialisasi_form(baru) == payload
    assert nama_kontrol(lama) == nama_kontrol(baru) == {"pesan_kode"}
    assert _label_baru(baru, "Pesan saat ditutup") == _label_lama(lama, "pesan_kode")


@pytest.mark.parametrize("nilai, payload", [
    ("ya", [("nama", "ya")]),
    ("tidak", [("nama", "tidak")]),
    ("asing", [("nama", "ya")]),
])
def test_pakai_nama_anak_sama_dengan_select_lama(nilai, payload):
    lama = NAMA_LAMA[nilai]
    baru = KUR._pilih_nama({"nama": nilai})
    assert "<select" not in baru
    assert serialisasi_form(lama) == serialisasi_form(baru) == payload
    assert nama_kontrol(lama) == nama_kontrol(baru) == {"nama"}
    assert _label_baru(baru, "Pakai nama anak ({nama}) di teks") == _label_lama(lama, "nama")


def _panel_keluarga(**kwargs):
    return D.render_keluarga(replace(_keluarga(), **kwargs), csrf="CSRF", sekarang=SEKARANG)


@pytest.mark.parametrize("kasus, kwargs, payload", [
    ("umum", dict(cari="", kategori="orang_tua", aktivitas="7_hari"),
     [("mode", "cari"), ("section", "keluarga"), ("csrf", "CSRF"), ("status", "semua"),
      ("memiliki_anak", "semua"), ("cari", ""), ("kategori", "orang_tua"), ("aktivitas", "7_hari")]),
    ("cari", dict(cari="x", kategori="pemilik_tanpa_akun", aktivitas="belum_pernah",
                  status="perlu_perhatian", memiliki_anak="ya"),
     [("mode", "cari"), ("section", "keluarga"), ("csrf", "CSRF"), ("cari", "x"),
      ("kategori", "pemilik_tanpa_akun"), ("aktivitas", "belum_pernah"),
      ("status", "perlu_perhatian"), ("memiliki_anak", "ya")]),
    ("asing", dict(cari="x", kategori="asing", aktivitas="kapan_saja", status="asing", memiliki_anak="asing"),
     [("mode", "cari"), ("section", "keluarga"), ("csrf", "CSRF"), ("cari", "x"),
      ("kategori", "semua"), ("aktivitas", "kapan_saja"), ("status", "semua"), ("memiliki_anak", "semua")]),
])
def test_panel_keluarga_sama_dengan_select_lama(kasus, kwargs, payload):
    lama = KELUARGA_LAMA[kasus]
    baru = _kawasan(_panel_keluarga(**kwargs), POLA_PANEL_KELUARGA)
    assert serialisasi_form(lama, FORM_KELUARGA) == serialisasi_form(baru, FORM_KELUARGA) == payload
    assert nama_kontrol(lama) == nama_kontrol(baru)
    radio = re.findall(POLA_RADIO, baru)
    assert radio and all('form="%s"' % FORM_KELUARGA in t for t in radio)
    assert '<select form="%s" name="aktivitas">' % FORM_KELUARGA in baru
    assert _label_baru(baru, "Kategori akun") == _label_lama(lama, "kategori")
    if "status" in kwargs:
        assert _label_baru(baru, "Kondisi") == _label_lama(lama, "status")
        assert _label_baru(baru, "Memiliki siswa") == _label_lama(lama, "memiliki_anak")


def _formulir_riset(jawaban, readonly):
    detail = dict(DETAIL_RISET, jawaban={"Q1": jawaban} if jawaban else {})
    return RP.formulir_pertanyaan(detail, "Q1", csrf="sintetis", token="sintetis", readonly=readonly)


DETAIL_RISET = dict(id="sintetis", instrumen=research_instrument.snapshot(), jawaban={}, revisi=0)
KONTROL_RISET = (
    ("status_jawaban", "Status jawaban"),
    ("status_klarifikasi", "Status klarifikasi"),
)


@pytest.mark.parametrize("kasus, jawaban, readonly, bawaan", [
    ("kosong", {}, False, ([("status_jawaban", "dijawab")], [("status_klarifikasi", "tidak_perlu")])),
    ("terisi", {"status_jawaban": "menolak", "status_klarifikasi": "ambigu"}, False,
     ([("status_jawaban", "menolak")], [("status_klarifikasi", "ambigu")])),
    ("readonly", {"status_jawaban": "tidak_tahu", "status_klarifikasi": "sudah"}, True, ([], [])),
])
def test_status_jawaban_dan_klarifikasi_sama_dengan_select_lama(kasus, jawaban, readonly, bawaan):
    baru = re.findall(POLA_RISET, _formulir_riset(jawaban, readonly), re.S)
    lama = RISET_LAMA[kasus]
    assert len(baru) == len(lama) == len(KONTROL_RISET)
    for frag_lama, frag_baru, payload, (nama, legend) in zip(lama, baru, bawaan, KONTROL_RISET):
        assert serialisasi_form(frag_lama) == serialisasi_form(frag_baru) == payload
        assert nama_kontrol(frag_lama) == nama_kontrol(frag_baru) == {nama}
        assert _label_baru(frag_baru, legend) == _label_lama(frag_lama, nama)
        if readonly:
            assert all("disabled" in t for t in re.findall(POLA_RADIO, frag_baru))


def test_terbit_serah_terima_sama_dengan_select_lama():
    baru = SERAH._tindakan_terbit()
    assert "<select" not in baru
    assert serialisasi_form(SERAH_LAMA) == serialisasi_form(baru) == [("terbit", "1")]
    assert nama_kontrol(SERAH_LAMA) == nama_kontrol(baru) == {"terbit"}
    assert _label_baru(baru, "Tindakan") == _label_lama(SERAH_LAMA, "terbit")
