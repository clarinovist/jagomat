"""DOM tiruan minimal untuk menjalankan skrip halaman TKA di Node, dibangun dari markup server yang asli.

Markup halaman diurai jadi pohon (id, kelas, data-*, hidden ikut apa adanya), lalu skrip dijalankan di `vm` dengan
`localStorage`, `fetch`, dan jam tiruan. Skenario ditulis dalam JS dan memakai pembantu `$`, `semua`, `teks`, `klik`,
`maju` (waktu berjalan), dan `picu` (peristiwa halaman seperti `pagehide`).
Hanya yang dipakai skrip TKA yang ditiru; selector: tag, .kelas, [atribut], [atribut="nilai"], dan keturunan (spasi).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

NODE = shutil.which("node")
_TANPA_ISI = frozenset(("area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"))


class _Pengurai(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.akar = {"tag": "body", "atribut": {}, "anak": []}
        self._tumpukan = [self.akar]

    def handle_starttag(self, tag, attrs):
        simpul = {"tag": tag, "atribut": {nama: nilai or "" for nama, nilai in attrs}, "anak": []}
        self._tumpukan[-1]["anak"].append(simpul)
        if tag not in _TANPA_ISI:
            self._tumpukan.append(simpul)

    def handle_endtag(self, tag):
        for urut in range(len(self._tumpukan) - 1, 0, -1):
            if self._tumpukan[urut]["tag"] == tag:
                del self._tumpukan[urut:]
                return

    def handle_data(self, data):
        self._tumpukan[-1]["anak"].append(data)


def pohon(isi: bytes) -> dict:
    """Badan halaman sebagai pohon; skrip yang dijalankan peramban dibuang, blok data JSON tetap ikut."""
    badan = isi.decode("utf-8").split("<body", 1)[1].split(">", 1)[1].rsplit("</body>", 1)[0]
    pengurai = _Pengurai()
    pengurai.feed(re.sub(r"<script>.*?</script>", "", badan, flags=re.S))
    pengurai.close()
    return pengurai.akar


_DOM_JS = r"""'use strict';
const vm = require('node:vm');
const assert = require('node:assert/strict');

class Teks {
  constructor(isi) { this.isi = String(isi); this.parentNode = null; }
  get textContent() { return this.isi; }
}

function cocokSatu(el, sel) {
  const m = /^([a-z0-9]*)((?:\.[\w-]+)*)((?:\[[\w-]+(?:="[^"]*")?\])*)$/.exec(sel);
  if (!m) throw new Error('selector tak didukung: ' + sel);
  if (m[1] && el.tagName !== m[1]) return false;
  const kelas = el.className.split(' ');
  if (!m[2].split('.').filter(Boolean).every(k => kelas.indexOf(k) >= 0)) return false;
  return Array.from(m[3].matchAll(/\[([\w-]+)(?:="([^"]*)")?\]/g)).every(a =>
    el.getAttribute(a[1]) !== null && (a[2] === undefined || el.getAttribute(a[1]) === a[2]));
}

class Elemen {
  constructor(tag) {
    this.tagName = tag;
    this.atribut = new Map();
    this.childNodes = [];
    this.parentNode = null;
    this.pendengar = {};
    this.style = {};
    this.checked = false;
    this.value = '';
    this.html = '';
  }
  get children() { return this.childNodes.filter(c => c instanceof Elemen); }
  get firstChild() { return this.childNodes[0] || null; }
  getAttribute(n) { return this.atribut.has(n) ? this.atribut.get(n) : null; }
  setAttribute(n, v) { this.atribut.set(n, String(v)); }
  get id() { return this.getAttribute('id') || ''; }
  set id(v) { this.setAttribute('id', v); }
  get className() { return this.getAttribute('class') || ''; }
  set className(v) { this.setAttribute('class', v); }
  get hidden() { return this.atribut.has('hidden'); }
  set hidden(v) { if (v) this.setAttribute('hidden', ''); else this.atribut.delete('hidden'); }
  get disabled() { return this.atribut.has('disabled'); }
  set disabled(v) { if (v) this.setAttribute('disabled', ''); else this.atribut.delete('disabled'); }
  get dataset() {
    const pasangan = Array.from(this.atribut).filter(p => p[0].indexOf('data-') === 0);
    return Object.fromEntries(pasangan.map(p => [p[0].slice(5), p[1]]));
  }
  get textContent() { return this.childNodes.map(c => c.textContent).join(''); }
  set textContent(v) {
    this.childNodes = [];
    this.html = '';
    if (String(v) !== '') this.appendChild(new Teks(v));
  }
  set innerHTML(v) { this.textContent = ''; this.html = String(v); }
  get innerHTML() { return this.html; }
  appendChild(anak) {
    anak.parentNode = this;
    this.childNodes = this.childNodes.concat(anak);
    return anak;
  }
  keturunan() { return this.children.reduce((h, c) => h.concat(c, c.keturunan()), []); }
  querySelectorAll(sel) {
    const bagian = sel.trim().split(/\s+(?![^\[]*\])/);
    const leluhurCocok = (el, sisa) => {
      if (!sisa.length) return true;
      for (let p = el.parentNode; p; p = p.parentNode) {
        if (cocokSatu(p, sisa[sisa.length - 1])) return leluhurCocok(p, sisa.slice(0, -1));
      }
      return false;
    };
    return this.keturunan().filter(el =>
      cocokSatu(el, bagian[bagian.length - 1]) && leluhurCocok(el, bagian.slice(0, -1)));
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  addEventListener(jenis, fungsi) { this.pendengar[jenis] = (this.pendengar[jenis] || []).concat(fungsi); }
  kirim(jenis) { (this.pendengar[jenis] || []).forEach(f => f({type: jenis, target: this})); }
  focus() { dunia.fokus = this; }
  scrollIntoView(opsi) { dunia.digulir = dunia.digulir.concat([{elemen: this, opsi: opsi}]); }
}

const dunia = {fokus: null, digulir: [], permintaan: [], simpanan: new Map(Object.entries(SIMPANAN)),
  waktu: 0, detak: [], pendengar: {}};

function bangun(simpul) {
  if (typeof simpul === 'string') return new Teks(simpul);
  const el = new Elemen(simpul.tag);
  Object.entries(simpul.atribut).forEach(p => el.setAttribute(p[0], p[1]));
  simpul.anak.forEach(a => el.appendChild(bangun(a)));
  return el;
}

const badan = bangun(POHON);
const document = {
  visibilityState: 'visible',
  getElementById: id => badan.keturunan().find(e => e.id === id) || null,
  querySelector: sel => badan.querySelector(sel),
  createElement: tag => new Elemen(tag),
  addEventListener: (jenis, fungsi) => dengar(jenis, fungsi)
};
const window = {
  localStorage: {
    getItem: k => dunia.simpanan.has(k) ? dunia.simpanan.get(k) : null,
    setItem: (k, v) => { dunia.simpanan.set(k, String(v)); },
    removeItem: k => { dunia.simpanan.delete(k); }
  },
  addEventListener: (jenis, fungsi) => dengar(jenis, fungsi),
  setInterval: fungsi => { dunia.detak = dunia.detak.concat(fungsi); },
  scrollTo() {}
};
function dengar(jenis, fungsi) { dunia.pendengar[jenis] = (dunia.pendengar[jenis] || []).concat(fungsi); }
const picu = jenis => (dunia.pendengar[jenis] || []).forEach(f => f({type: jenis}));
/* Majukan jam tiruan lalu jalankan detak, seperti `setInterval` di peramban. */
const maju = ms => { dunia.waktu += ms; dunia.detak.forEach(f => f()); };
async function fetch(alamat, opsi) {
  dunia.permintaan = dunia.permintaan.concat([{alamat: alamat, opsi: Object.keys(opsi)}]);
  const status = dunia.statusKunci || 200;
  return {redirected: false, ok: status === 200, status: status, headers: {get: () => 'application/json'},
    json: async () => JSON.parse(JSON.stringify(KUNCI))};
}

const $ = id => document.getElementById(id);
const semua = (sel, akar) => (akar || badan).querySelectorAll(sel);
const teks = el => el.textContent;
const klik = el => { assert.ok(el, 'elemen yang diklik tidak ada'); if (!el.disabled) el.kirim('click'); };
const tunggu = () => new Promise(selesai => setImmediate(selesai));
const layarAktif = () => semua('[data-layar]').filter(s => !s.hidden).map(s => s.dataset.layar);
"""


def jalankan(tmp_path: Path, isi: bytes, skrip: str, skenario: str, *, simpanan: dict, kunci: dict) -> object:
    """Jalankan `skrip` pada halaman `isi`, lalu badan `skenario` (boleh `await`); hasilnya nilai `return`-nya.

    `simpanan` = {kunci localStorage: nilai (diubah ke JSON)}; `kunci` = balasan JSON untuk `fetch`."""
    awal = {nama: json.dumps(nilai) for nama, nilai in simpanan.items()}
    program = "".join((
        "const POHON = %s;\n" % json.dumps(pohon(isi)),
        "const SIMPANAN = %s;\n" % json.dumps(awal),
        "const KUNCI = %s;\n" % json.dumps(kunci),
        _DOM_JS,
        "vm.runInNewContext(%s, {document, window, fetch, setTimeout, clearTimeout, Date: {now: () => dunia.waktu}});\n"
        % json.dumps(skrip),
        "(async () => {\nawait tunggu();\n%s\n})().then(h => console.log(JSON.stringify(h === undefined ? null : h)))"
        % skenario,
        ".catch(galat => { console.error(galat.stack || galat); process.exit(1); });\n",
    ))
    berkas = tmp_path / "skenario.cjs"
    berkas.write_text(program, encoding="utf-8")
    hasil = subprocess.run([NODE, str(berkas)], capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr[-4000:]
    return json.loads(hasil.stdout)
