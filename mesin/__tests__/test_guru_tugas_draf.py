"""Draf Buat tugas v2 (butir 2 "Simpan draf"): tombol dan atribut dari server, peta label, dan logika skrip Draf.

Draf hanya tersimpan di localStorage perangkat (tanpa skema atau tabel baru). Logika skrip diuji di node dengan DOM tiruan
minimal (dilewati bila node tidak ada); tidak membuka browser.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

import guru_panel_v2_browser as br
import guru_tugas_buat as gtb
import guru_v2_shell as S
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_tugas_penilaian_v2 import _hidden, berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

KINI = "2026-11-24T01:55:00"
RUTE_BUAT = "/guru/tugas-penilaian?tab=buat"
RUTE_SEMUA = "/guru/tugas-penilaian?tab=semua"
RUTE_KIRIM = "/guru/tugas-penilaian/buat"
TOMBOL_DRAF = '<button class="%st %st-garis" type="button" id="bt-draf">Simpan draf</button>' % (S.P, S.P)
NODE = shutil.which("node")
butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada; logika skrip Draf dilewati")

AKUN_UJI = "akun-guru-uji"
KUNCI = "jagomat:draf-tugas:" + AKUN_UJI
KUNCI_KIRIM = "jagomat:kirim-tugas:" + AKUN_UJI
OPSI = {
    "untuk": [["privat:ord_a", "Private: Anak Satu"], ["kelompok:kls_x", "Mini Class: Kelas X"]],
    "topik": [["bilangan", "Bilangan"], ["pecahan", "Pecahan"]],
    "kompetensi": [["tmpl_bil", "bilangan", "Nama bilangan"], ["tmpl_pec", "pecahan", "Nama pecahan"]],
}
PETA = {
    "untuk": {"privat:ord_a": "Private: Anak Satu", "kelompok:kls_x": "Mini Class: Kelas X"},
    "topik": {"bilangan": "Bilangan", "pecahan": "Pecahan"},
    "kompetensi": {"tmpl_bil": "bilangan", "tmpl_pec": "pecahan"},
}
DRAF = {"untuk": "privat:ord_a", "topik": "pecahan", "kompetensi": "tmpl_pec", "kesulitan": "sulit",
        "jumlah": "15", "tenggat": "2026-12-10", "waktu": 1}
ISI_DRAF = {"untuk": "privat:ord_a", "topik": "pecahan", "kompetensi": "tmpl_pec", "kesulitan": "sulit",
            "jumlah": "15", "tenggat": "2026-12-10"}
KONTROL_BAWAAN = {"untuk": "privat:ord_a", "topik": "bilangan", "kompetensi": "", "kesulitan": "sedang",
                  "jumlah": "8", "tenggat": ""}
TEKS_TERSIMPAN = "Draf tersimpan di perangkat ini."
TEKS_GAGAL = "Draf tidak bisa disimpan di perangkat ini."
TANPA_TUGAS = [{"sel": ["Belum ada tugas."], "href": None}]
BARIS_DRAF = [{"sel": ["Pecahan", "Private: Anak Satu", "–", "10 Des", "Draf", "–", "Lanjutkan"],
               "href": "/guru/tugas-penilaian?tab=buat&draf=1"}]
BASI = [
    ({"untuk": "privat:ord_hilang"}, "untuk tidak ada di opsi"),
    ({"topik": "matematika"}, "topik tidak ada di opsi"),
    ({"topik": "bilangan", "kompetensi": "tmpl_pec"}, "kompetensi milik topik lain"),
    ({"kesulitan": "campur"}, "tingkat kesulitan tidak sah"),
    ({"jumlah": "12"}, "jumlah soal tidak sah"),
    ({"tenggat": "10-12-2026"}, "format tenggat salah"),
]
HARNESS_JS = r"""'use strict';
const fs = require('fs');
const vm = require('vm');

class Penyimpanan {
  constructor(awal) {
    this.isi = new Map(Object.entries(awal));
    this.gagal = false;
  }
  getItem(kunci) { return this.isi.has(kunci) ? this.isi.get(kunci) : null; }
  setItem(kunci, nilai) {
    if (this.gagal) throw new Error('kuota penuh');
    this.isi.set(kunci, String(nilai));
  }
  removeItem(kunci) { this.isi.delete(kunci); }
}

class Event {
  constructor(tipe) { this.type = tipe; }
}

function cocok(el, sel) {
  const m = /^([a-zA-Z]*)((?:\[[\w-]+(?:="[^"]*")?\])*)$/.exec(sel);
  if (!m) throw new Error('selector tak didukung: ' + sel);
  if (m[1] && el.tagName !== m[1]) return false;
  return [...m[2].matchAll(/\[([\w-]+)(?:="([^"]*)")?\]/g)].every(function (a) {
    const nilai = el.getAttribute(a[1]);
    return a[2] === undefined ? nilai !== null : nilai === a[2];
  });
}

function turunan(akar) {
  return akar.children.reduce(function (hasil, c) { return hasil.concat([c], turunan(c)); }, []);
}

class Elemen {
  constructor(tag, atribut, isi) {
    this.tagName = tag;
    this.attrs = Object.assign({}, atribut || {});
    this.children = [];
    this.parentNode = null;
    this.listeners = {};
    this.teks = '';
    this.nilai = undefined;
    this.checked = false;
    this.content = null;
    if (Array.isArray(isi)) isi.forEach((c) => this.tambah(c));
    else this.teks = isi === undefined ? '' : isi;
  }
  tambah(c) {
    if (c.parentNode) c.parentNode.lepas(c);
    c.parentNode = this;
    this.children.push(c);
    return c;
  }
  lepas(c) {
    this.children = this.children.filter((x) => x !== c);
    c.parentNode = null;
  }
  get firstChild() { return this.children[0] || null; }
  get textContent() {
    return this.children.length ? this.children.map((c) => c.textContent).join('') : this.teks;
  }
  set textContent(v) {
    this.children.forEach((c) => { c.parentNode = null; });
    this.children = [];
    this.teks = String(v);
  }
  get options() { return this.children.filter((c) => c.tagName === 'option'); }
  get value() {
    if (this.nilai !== undefined) return this.nilai;
    if (this.tagName === 'select') return this.options.length ? this.options[0].value : '';
    return this.attrs.value === undefined ? '' : this.attrs.value;
  }
  set value(v) {
    if (this.tagName === 'select') this.nilai = this.options.some((o) => o.value === v) ? v : '';
    else this.nilai = String(v);
  }
  getAttribute(n) {
    return Object.prototype.hasOwnProperty.call(this.attrs, n) ? this.attrs[n] : null;
  }
  addEventListener(tipe, fn) { (this.listeners[tipe] = this.listeners[tipe] || []).push(fn); }
  dispatchEvent(ev) {
    ev.target = this;
    (this.listeners[ev.type] || []).forEach((fn) => fn(ev));
    return true;
  }
  cloneNode(dalam) {
    const salinan = new Elemen(this.tagName, this.attrs, this.teks);
    salinan.nilai = this.nilai;
    if (dalam) this.children.forEach((c) => salinan.tambah(c.cloneNode(true)));
    return salinan;
  }
  querySelectorAll(sel) { return turunan(this).filter((el) => cocok(el, sel)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  getElementById(id) { return byId(this, id); }
  removeChild(c) { this.lepas(c); return c; }
  insertBefore(baru, ref) {
    if (baru.parentNode) baru.parentNode.lepas(baru);
    baru.parentNode = this;
    const i = ref ? this.children.indexOf(ref) : -1;
    if (i < 0) this.children.push(baru);
    else this.children.splice(i, 0, baru);
    return baru;
  }
}

function byId(doc, id) {
  return turunan(doc).find((el) => el.getAttribute('id') === id) || null;
}

function opsi(nilai, atribut, label) {
  return new Elemen('option', Object.assign({ value: nilai }, atribut), label);
}

function radio(nama, nilai, terpilih) {
  const r = new Elemen('input', { type: 'radio', name: nama, value: nilai });
  r.checked = nilai === terpilih;
  return r;
}

function bangunBuat(rencana) {
  const o = rencana.opsi;
  const formEl = new Elemen('form', { method: 'post', 'data-draf-akun': rencana.akun }, [
    new Elemen('select', { name: 'untuk' }, o.untuk.map((p) => opsi(p[0], {}, p[1]))),
    new Elemen('select', { name: 'topik' }, o.topik.map((p) => opsi(p[0], {}, p[1]))),
    new Elemen('select', { name: 'kompetensi' }, [opsi('', {}, 'Semua kompetensi')]
      .concat(o.kompetensi.map((p) => opsi(p[0], { 'data-topik': p[1] }, p[2])))),
    ['mudah', 'sedang', 'sulit'].map((v) => radio('kesulitan', v, 'sedang')),
    ['5', '8', '10', '15', '20', '30'].map((v) => radio('jumlah', v, '8')),
    new Elemen('input', { type: 'date', name: 'tenggat' }),
    new Elemen('button', { type: 'button', id: 'bt-draf' }, 'Simpan draf'),
    new Elemen('p', { id: 'bt-draf-status', 'aria-live': 'polite' }),
    new Elemen('button', { type: 'submit', name: 'aksi', value: 'pratinjau' }, 'Pratinjau soal'),
    new Elemen('button', { type: 'submit', name: 'aksi', value: 'kirim' }, 'Kirim tugas'),
  ].reduce((hasil, n) => hasil.concat(Array.isArray(n) ? n : [n]), []));
  return new Elemen('#document', {}, [formEl]);
}

function bangunSemua(rencana) {
  const kosong = new Elemen('tr', { 'data-tanpa-tugas': '' }, [new Elemen('td', { colspan: '7' }, 'Belum ada tugas.')]);
  const tabel = new Elemen('table', { 'data-draf-akun': rencana.akun }, [new Elemen('tbody', {}, [kosong])]);
  const tpl = new Elemen('template', { id: 'draf-tugas-baris' });
  tpl.content = new Elemen('#fragment', {}, [new Elemen('tr', {}, [
    new Elemen('td', {}, ''), new Elemen('td', {}, ''), new Elemen('td', {}, '–'), new Elemen('td', {}, ''),
    new Elemen('td', {}, [new Elemen('span', { class: 'pg-chip pg-c-netral' }, '')]),
    new Elemen('td', {}, '–'),
    new Elemen('td', {}, [new Elemen('a', { href: '/guru/tugas-penilaian?tab=buat&draf=1' }, 'Lanjutkan')]),
  ])]);
  const peta = new Elemen('script', { type: 'application/json', id: 'draf-tugas-peta' }, JSON.stringify(rencana.peta));
  return new Elemen('#document', {}, [tabel, tpl, peta]);
}

function setKendali(formEl, nama, nilai) {
  const radios = formEl.querySelectorAll('input[name="' + nama + '"][type="radio"]');
  if (radios.length) {
    radios.forEach((r) => { r.checked = r.getAttribute('value') === nilai; });
    return;
  }
  formEl.querySelector('[name="' + nama + '"]').value = nilai;
}

function jalankanAksi(doc, aksi) {
  const formEl = doc.querySelector('form');
  Object.entries(aksi.isi || {}).forEach((p) => setKendali(formEl, p[0], p[1]));
  if (aksi.draf) byId(doc, 'bt-draf').dispatchEvent(new Event('click'));
  if (aksi.kirim || aksi.pratinjau) {
    const nilai = aksi.kirim ? 'kirim' : 'pratinjau';
    const submitter = formEl.querySelector('[name="aksi"][value="' + nilai + '"]');
    formEl.dispatchEvent(Object.assign(new Event('submit'), { submitter: submitter }));
  }
}

function kontrolForm(formEl) {
  const nilai = (n) => formEl.querySelector('[name="' + n + '"]').value;
  const aktif = (n) => {
    const r = formEl.querySelectorAll('input[name="' + n + '"]').find((x) => x.checked);
    return r ? r.getAttribute('value') : null;
  };
  return {
    untuk: nilai('untuk'), topik: nilai('topik'), kompetensi: nilai('kompetensi'),
    kesulitan: aktif('kesulitan'), jumlah: aktif('jumlah'), tenggat: nilai('tenggat'),
  };
}

function ambilHasil(doc, lokal, sesi) {
  const formEl = doc.querySelector('form');
  const tabel = doc.querySelector('table');
  const status = byId(doc, 'bt-draf-status');
  return {
    kontrol: formEl ? kontrolForm(formEl) : null,
    status: status ? status.textContent : null,
    baris: tabel ? tabel.querySelector('tbody').querySelectorAll('tr').map((tr) => {
      const a = tr.querySelector('a');
      return { sel: tr.querySelectorAll('td').map((td) => td.textContent), href: a ? a.getAttribute('href') : null };
    }) : null,
    lokal: Object.fromEntries(lokal.isi),
    sesi: Object.fromEntries(sesi.isi),
  };
}

const skrip = fs.readFileSync(process.argv[2], 'utf8');
const rencana = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const lokal = new Penyimpanan(rencana.awal.lokal);
const sesi = new Penyimpanan(rencana.awal.sesi);

function jalankanLangkah(langkah) {
  lokal.gagal = Boolean(langkah.gagal_lokal);
  const doc = langkah.halaman === 'semua' ? bangunSemua(rencana) : bangunBuat(rencana);
  const konteks = {
    document: doc, localStorage: lokal, sessionStorage: sesi,
    location: { search: langkah.url }, URLSearchParams: URLSearchParams, Event: Event,
  };
  konteks.window = konteks;
  vm.createContext(konteks);
  vm.runInContext(skrip, konteks);
  (langkah.aksi || []).forEach((aksi) => jalankanAksi(doc, aksi));
  return ambilHasil(doc, lokal, sesi);
}

process.stdout.write(JSON.stringify(rencana.langkah.map(jalankanLangkah)));
"""


def _asal(server_uji) -> dict:
    return {"Origin": server_uji.alamat, "Sec-Fetch-Site": "same-origin"}


def _form(isi: str) -> str:
    cocok = re.search(r'<form method="post" action="/guru/tugas-penilaian/buat"[^>]*>(.*?)</form>', isi, re.S)
    assert cocok, "form buat tugas v2 tidak ada"
    return cocok.group(1)


def test_form_bawaan_punya_simpan_draf_tanpa_name_sebelum_kirim(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    kode, isi, _ = minta_mentah(server, RUTE_BUAT, AKUN_A)
    assert kode == 200
    form = _form(isi)
    assert form.count(TOMBOL_DRAF) == 1
    assert form.index(TOMBOL_DRAF) < form.index(">Kirim tugas</button>")
    assert 'id="bt-draf-status" aria-live="polite"' in form
    assert 'type="button" disabled' not in form  # Campur dibuang (Pemilik 7 Des 2026)


def test_kartu_pratinjau_punya_simpan_draf_sebelum_kirim_tugas_ini(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _, isi, _ = minta_mentah(server, RUTE_BUAT, AKUN_A)
    topik = gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"]))[0][0]
    data = {"token": _hidden(isi, "token"), "untuk": "privat:" + jadwal["ord_beta"], "topik": topik,
            "jumlah": "5", "tenggat": "", "kesulitan": "sedang", "aksi": "pratinjau"}
    kode, pratinjau, _ = minta_mentah(server, RUTE_KIRIM, AKUN_A, data=data, headers=_asal(server))
    assert kode == 200 and 'name="seed"' in pratinjau
    assert pratinjau.count(TOMBOL_DRAF) == 1
    assert pratinjau.index(TOMBOL_DRAF) < pratinjau.index(">Kirim tugas ini</button>")


def test_skrip_draf_berhash_csp_di_tab_buat_dan_semua(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    for jalur in (RUTE_BUAT, RUTE_SEMUA):
        kode, isi, hdr = minta_mentah(server, jalur, AKUN_A)
        assert kode == 200 and 'data-draf-akun="' in isi
        assert br.SKRIP_DRAF_TUGAS in isi
        assert "'sha256-%s'" % br.HASH_DRAF_TUGAS in hdr.get("Content-Security-Policy", "")


def test_id_di_skrip_sama_dengan_markup_server():
    for id_markup in ("bt-draf", "bt-draf-status", "draf-tugas-peta", "draf-tugas-baris"):
        assert "'%s'" % id_markup in br.SKRIP_DRAF_TUGAS


def test_peta_tab_semua_hanya_opsi_milik_guru_dan_aman_di_script(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _, isi, _ = minta_mentah(server, RUTE_SEMUA, AKUN_A)
    cocok = re.search(r'<script type="application/json" id="draf-tugas-peta">(.*?)</script>', isi, re.S)
    assert cocok, "blok peta draf tidak ada"
    blok = cocok.group(1)
    assert not re.search(r"[<>&]", blok) and "</" not in blok
    peta = json.loads(blok)
    assert set(peta) == {"untuk", "topik", "kompetensi"}
    assert "privat:" + jadwal["ord_beta"] in peta["untuk"]
    assert "privat:" + jadwal["ord_delta"] not in peta["untuk"]
    assert jadwal["ord_delta"] not in blok


def test_kirim_form_normal_tetap_303_ke_tab_semua_dibuat(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _, isi, _ = minta_mentah(server, RUTE_BUAT, AKUN_A)
    topik = gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"]))[0][0]
    data = {"token": _hidden(isi, "token"), "untuk": "privat:" + jadwal["ord_beta"], "topik": topik,
            "jumlah": "5", "tenggat": "", "kesulitan": "sedang", "kompetensi": "", "aksi": "kirim"}
    kode, _, hdr = minta_mentah(server, RUTE_KIRIM, AKUN_A, data=data, headers=_asal(server))
    assert kode == 303
    assert hdr.get("Location", "").endswith("/guru/tugas-penilaian?tab=semua&pesan=dibuat")
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 1


def _jalankan(tmp_path, langkah, awal_lokal=None, awal_sesi=None):
    skrip = tmp_path / "skrip-draf.js"
    harness = tmp_path / "harness-draf.js"
    rencana = tmp_path / "rencana-draf.json"
    skrip.write_text(br.SKRIP_DRAF_TUGAS, encoding="utf-8")
    harness.write_text(HARNESS_JS, encoding="utf-8")
    data = {"akun": AKUN_UJI, "opsi": OPSI, "peta": PETA, "langkah": langkah,
            "awal": {"lokal": awal_lokal or {}, "sesi": awal_sesi or {}}}
    rencana.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    proses = subprocess.run([NODE, str(harness), str(skrip), str(rencana)], capture_output=True, text=True,
                            encoding="utf-8", timeout=60, check=False)
    assert proses.returncode == 0, proses.stderr
    return json.loads(proses.stdout)


@butuh_node
def test_simpan_lalu_pulihkan_hanya_nilai_kontrol(tmp_path):
    langkah = [
        {"halaman": "buat", "url": "?tab=buat", "aksi": [{"isi": ISI_DRAF}, {"draf": True}]},
        {"halaman": "buat", "url": "?tab=buat&draf=1"},
    ]
    simpan, pulih = _jalankan(tmp_path, langkah)
    assert simpan["status"] == TEKS_TERSIMPAN
    assert pulih["kontrol"] == ISI_DRAF
    tersimpan = simpan["lokal"][KUNCI]
    assert set(json.loads(tersimpan)) == {"untuk", "topik", "kompetensi", "kesulitan", "jumlah", "tenggat", "waktu"}
    assert "Anak Satu" not in tersimpan and "Nama pecahan" not in tersimpan


@butuh_node
def test_simpan_gagal_menampilkan_pesan_tanpa_melempar(tmp_path):
    langkah = [{"halaman": "buat", "url": "?tab=buat", "gagal_lokal": True,
                "aksi": [{"isi": ISI_DRAF}, {"draf": True}]}]
    (hasil,) = _jalankan(tmp_path, langkah)
    assert hasil["status"] == TEKS_GAGAL and KUNCI not in hasil["lokal"]


@butuh_node
def test_tanpa_draf1_form_bawaan_dan_draf_tetap(tmp_path):
    (hasil,) = _jalankan(tmp_path, [{"halaman": "buat", "url": "?tab=buat"}],
                         awal_lokal={KUNCI: json.dumps(DRAF)})
    assert hasil["kontrol"] == KONTROL_BAWAAN and KUNCI in hasil["lokal"]


@butuh_node
@pytest.mark.parametrize("ubah, alasan", BASI, ids=[alasan for _, alasan in BASI])
def test_draf_basi_dibuang_saat_pulihkan_dan_form_tetap_bawaan(tmp_path, ubah, alasan):
    awal = {**DRAF, **ubah}
    (hasil,) = _jalankan(tmp_path, [{"halaman": "buat", "url": "?tab=buat&draf=1"}],
                         awal_lokal={KUNCI: json.dumps(awal)})
    assert hasil["kontrol"] == KONTROL_BAWAAN and KUNCI not in hasil["lokal"], alasan


@butuh_node
def test_tab_semua_menampilkan_baris_draf_dengan_label_dan_lanjutkan(tmp_path):
    (hasil,) = _jalankan(tmp_path, [{"halaman": "semua", "url": "?tab=semua"}],
                         awal_lokal={KUNCI: json.dumps(DRAF)})
    assert hasil["baris"] == BARIS_DRAF


@butuh_node
def test_tab_semua_membuang_draf_basi_tanpa_baris(tmp_path):
    awal = {**DRAF, "topik": "matematika"}
    (hasil,) = _jalankan(tmp_path, [{"halaman": "semua", "url": "?tab=semua"}],
                         awal_lokal={KUNCI: json.dumps(awal)})
    assert hasil["baris"] == TANPA_TUGAS and KUNCI not in hasil["lokal"]


@butuh_node
def test_tab_semua_draf_hanya_tampil_di_filter_semua(tmp_path):
    (hasil,) = _jalankan(tmp_path, [{"halaman": "semua", "url": "?tab=semua&status=dikirim"}],
                         awal_lokal={KUNCI: json.dumps(DRAF)})
    assert hasil["baris"] == TANPA_TUGAS and KUNCI in hasil["lokal"]


@butuh_node
def test_tab_semua_draf_tampil_di_filter_draf(tmp_path):
    (hasil,) = _jalankan(tmp_path, [{"halaman": "semua", "url": "?tab=semua&status=draf"}],
                         awal_lokal={KUNCI: json.dumps(DRAF)})
    assert hasil["baris"] == BARIS_DRAF and KUNCI in hasil["lokal"]


def test_chip_filter_draf_seperti_mockup_dan_tanpa_baris_server(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    kode, isi, _ = minta_mentah(server, "/guru/tugas-penilaian?tab=semua&status=draf", AKUN_A)
    assert kode == 200
    chip = re.findall(r'status=(\w+)" aria-pressed="(\w+)">([^<]+)<', isi)
    assert [c[0] for c in chip][:3] == ["semua", "draf", "dikirim"]
    assert ("draf", "true", "Draf") in chip
    assert "data-tanpa-tugas" in isi and "Anak Sintetis Beta" not in isi.split("<tbody>", 1)[1].split("</tbody>", 1)[0]


@butuh_node
def test_draf_dihapus_hanya_setelah_kirim_berhasil_dengan_sidik_sama(tmp_path):
    langkah = [
        {"halaman": "buat", "url": "?tab=buat&draf=1", "aksi": [{"kirim": True}]},
        {"halaman": "semua", "url": "?tab=semua&pesan=dibuat"},
    ]
    kirim, hasil = _jalankan(tmp_path, langkah, awal_lokal={KUNCI: json.dumps(DRAF)})
    assert json.loads(kirim["sesi"][KUNCI_KIRIM]) == ISI_DRAF
    assert KUNCI not in hasil["lokal"] and KUNCI_KIRIM not in hasil["sesi"]
    assert hasil["baris"] == TANPA_TUGAS


@butuh_node
def test_kirim_setelah_isian_berubah_mempertahankan_draf(tmp_path):
    langkah = [
        {"halaman": "buat", "url": "?tab=buat&draf=1", "aksi": [{"isi": {"jumlah": "10"}}, {"kirim": True}]},
        {"halaman": "semua", "url": "?tab=semua&pesan=dibuat"},
    ]
    kirim, hasil = _jalankan(tmp_path, langkah, awal_lokal={KUNCI: json.dumps(DRAF)})
    assert json.loads(kirim["sesi"][KUNCI_KIRIM])["jumlah"] == "10"
    assert KUNCI in hasil["lokal"] and hasil["baris"] == BARIS_DRAF


@butuh_node
def test_pratinjau_dan_halaman_tanpa_pesan_tidak_menghapus_draf(tmp_path):
    langkah = [
        {"halaman": "buat", "url": "?tab=buat&draf=1", "aksi": [{"pratinjau": True}]},
        {"halaman": "buat", "url": "?tab=buat&draf=1", "aksi": [{"kirim": True}]},
        {"halaman": "buat", "url": "?tab=buat"},
    ]
    pratinjau, kirim, tanpa_pesan = _jalankan(tmp_path, langkah, awal_lokal={KUNCI: json.dumps(DRAF)})
    assert KUNCI_KIRIM not in pratinjau["sesi"]
    assert KUNCI_KIRIM in kirim["sesi"]
    assert KUNCI_KIRIM not in tanpa_pesan["sesi"] and KUNCI in tanpa_pesan["lokal"]


@butuh_node
def test_pesan_dibuat_tanpa_sidik_tidak_menghapus_draf(tmp_path):
    (hasil,) = _jalankan(tmp_path, [{"halaman": "semua", "url": "?tab=semua&pesan=dibuat"}],
                         awal_lokal={KUNCI: json.dumps(DRAF)})
    assert KUNCI in hasil["lokal"] and hasil["baris"] == BARIS_DRAF
