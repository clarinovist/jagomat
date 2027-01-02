"""Skrip `/tka` dijalankan di Node terhadap markup asli halaman, dengan DOM tiruan kecil."""
from __future__ import annotations

import json
import shutil
import subprocess
from html.parser import HTMLParser

import pytest

import tka_landing_pages as L
from tka_landing_browser import SKRIP_TKA

_TAG_KOSONG = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source"})


class _Pohon(HTMLParser):
    """Markup server menjadi pohon {tag, atr, anak} yang bisa dikirim ke Node."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.akar = {"tag": "#akar", "atr": {}, "anak": []}
        self._tumpuk = [self.akar]

    def _tambah(self, tag, atribut) -> dict:
        simpul = {"tag": tag, "atr": {k: v or "" for k, v in atribut}, "anak": []}
        self._tumpuk[-1]["anak"].append(simpul)
        return simpul

    def handle_starttag(self, tag, attrs):
        simpul = self._tambah(tag, attrs)
        if tag not in _TAG_KOSONG:
            self._tumpuk.append(simpul)

    def handle_startendtag(self, tag, attrs):
        self._tambah(tag, attrs)

    def handle_endtag(self, tag):
        for posisi in range(len(self._tumpuk) - 1, 0, -1):
            if self._tumpuk[posisi]["tag"] == tag:
                del self._tumpuk[posisi:]
                return

    def handle_data(self, data):
        if self._tumpuk[-1]["tag"] not in ("script", "style") and data.strip():
            self._tumpuk[-1]["anak"].append(data)


_DOM = r"""
const vm=require('node:vm');
const assert=require('node:assert/strict');
function cocok(el,pemilih){
  if(pemilih[0]==='.')return el.kelas().includes(pemilih.slice(1));
  const m=pemilih.match(/^\[([a-z-]+)(?:="([^"]*)")?\]$/);
  if(!m)throw new Error('pemilih tak didukung: '+pemilih);
  return m[1] in el.atr && (m[2]===undefined || el.atr[m[1]]===m[2]);
}
let aktif=null;
function buat(simpul,induk){
  const el={tag:simpul.tag,atr:{...simpul.atr},induk,dengar:[]};
  el.anak=simpul.anak.map(a=>typeof a==='string'?a:buat(a,el));
  el.kelas=()=>(el.atr.class||'').split(' ').filter(Boolean);
  el.semuaTurunan=()=>el.anak.filter(a=>typeof a!=='string').flatMap(a=>[a,...a.semuaTurunan()]);
  el.querySelectorAll=p=>el.semuaTurunan().filter(a=>cocok(a,p));
  el.querySelector=p=>el.querySelectorAll(p)[0]||null;
  el.getAttribute=n=>n in el.atr?el.atr[n]:null;
  el.setAttribute=(n,v)=>{el.atr[n]=String(v);};
  el.addEventListener=(nama,fn)=>{if(nama==='click')el.dengar.push(fn);};
  el.click=()=>{if(!el.disabled)el.dengar.forEach(fn=>fn({target:el}));};
  el.focus=()=>{aktif=el;};
  el.getBoundingClientRect=()=>({bottom:el.bawah||0});el.offsetHeight=el.tinggi||0;
  el.classList={
    toggle:(k,pakai)=>{const lain=el.kelas().filter(v=>v!==k);el.atr.class=(pakai?lain.concat(k):lain).join(' ');},
    contains:k=>el.kelas().includes(k)};
  for(const nama of ['hidden','disabled'])Object.defineProperty(el,nama,{
    get:()=>nama in el.atr,set:v=>{if(v)el.atr[nama]='';else delete el.atr[nama];}});
  Object.defineProperty(el,'textContent',{
    get:()=>el.anak.map(a=>typeof a==='string'?a:a.textContent).join(''),set:v=>{el.anak=[String(v)];}});
  return el;
}
const akar=buat(POHON,null);
const semua=p=>akar.querySelectorAll(p);
const satu=p=>semua(p)[0];
const id=n=>akar.semuaTurunan().find(e=>e.atr.id===n)||null;
const document={querySelector:p=>satu(p)||null,getElementById:id};
const riwayat=[{state:null,url:''}];let posisi=0;const popstate=[];const gulir=[];
const history={scrollRestoration:'auto',
  get state(){return riwayat[posisi].state;},
  pushState(state,_,url){riwayat.splice(posisi+1);riwayat.push({state,url});posisi++;},
  replaceState(state,_,url){riwayat[posisi]={state,url};},
  back(){if(posisi===0)return;posisi--;popstate.forEach(fn=>fn({state:history.state}));},
  forward(){posisi++;popstate.forEach(fn=>fn({state:history.state}));}};
const lompat=[];
const window={innerHeight:740,scrollBy:(x,y)=>lompat.push([x,y]),location:{hash:HASH},scrollTo:(x,y)=>gulir.push([x,y]),addEventListener:(n,fn)=>{if(n==='popstate')popstate.push(fn);}};
vm.runInNewContext(SKRIP,{document,window,history,Array,Number,String});

// ---- pembantu skenario ----
const layar=()=>['depan','kuis','hasil'].filter(n=>!id('tka-'+n).hidden).join(',');
const kartu=semua('[data-tka-soal]');
const lembar=semua('[data-tka-lembar]');
const terbuka=()=>kartu.findIndex(k=>!k.hidden);
const tombol=(n,nilai)=>kartu[terbuka()].querySelectorAll('[data-tka-pilih="'+n+'"]')
  .find(t=>nilai===undefined||t.atr['data-nilai']===String(nilai));
const tekan=(n,nilai)=>tombol(n,nilai).click();
const periksa=()=>kartu[terbuka()].querySelector('[data-tka-periksa]');
const lanjut=()=>lembar[terbuka()].querySelector('[data-tka-lanjut]').click();
const kabar=()=>lembar[terbuka()].querySelector('[data-tka-kabar]').textContent;
const tanda=t=>['tka-benar','tka-keliru','tka-samar'].filter(k=>t.classList.contains(k)).join(',');
const teks=p=>satu(p).textContent;
const rupa=n=>id('tka-'+n).querySelectorAll('[data-tka-rupa]').filter(g=>!g.hidden).map(g=>g.atr['data-tka-rupa']);
function jawab(benar){
  const i=terbuka();
  if(i===0)tekan(benar?1:0);
  if(i===1)tekan(benar?1:3);
  if(i===2){(benar?[0,2,3]:[1]).forEach(n=>tekan(n));periksa().click();}
  if(i===3)tekan(benar?1:0);
  if(i===4){[1,benar?0:1,1].forEach((v,n)=>tekan(n,v));periksa().click();}
}
function main(hasil){satu('[data-tka-coba]').click();hasil.forEach(b=>{jawab(b);lanjut();});}
"""


def _jalankan(tmp_path, skenario: str, skrip: str = SKRIP_TKA, jangkar: str = ""):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node tidak tersedia; gate browser wajib sebelum rilis.")
    pohon = _Pohon()
    pohon.feed(L.halaman(None, {"mini": 300_000}).decode("utf-8"))
    berkas = tmp_path / "kuis.cjs"
    kepala = f"const POHON={json.dumps(pohon.akar)};\nconst SKRIP={json.dumps(skrip)};\nconst HASH={json.dumps(jangkar)};\n"
    berkas.write_text(kepala + _DOM + skenario, encoding="utf-8")
    return subprocess.run([node, str(berkas)], capture_output=True, text=True, timeout=30)


def _lolos(tmp_path, skenario: str, jangkar: str = "") -> None:
    hasil = _jalankan(tmp_path, skenario, jangkar=jangkar)
    assert hasil.returncode == 0, hasil.stderr


_DEPAN_KELIRU = r"""
assert.equal(layar(),'depan');
satu('[data-tka-coba]').click();tekan(0);
assert.equal(layar(),'kuis');assert.equal(terbuka(),0);
assert.equal(lembar[0].hidden,false);assert.equal(kabar(),'Jawabannya Rp120.000');
assert.equal(tanda(tombol(0)),'tka-keliru');assert.equal(tanda(tombol(1)),'tka-benar');
assert.equal(tanda(tombol(2)),'tka-samar');assert.equal(tombol(0).atr['aria-pressed'],'true');
assert.ok([0,1,2,3].every(n=>tombol(n).disabled));
assert.ok(lembar[0].classList.contains('tka-keliru'));
assert.equal(teks('[data-tka-balon]'),'Tidak apa-apa, kita lihat caranya.');
assert.deepEqual(rupa('kuis'),['ayo']);
assert.equal(riwayat.length,2);assert.equal(riwayat[1].url,'#kuis');
assert.equal(aktif,lembar[0].querySelector('[data-tka-lanjut]'));
assert.deepEqual(gulir.at(-1),[0,0]);
"""


def test_tautan_kuis_membuka_soal_1_dan_menilai_langsung(tmp_path):
    _lolos(tmp_path, _DEPAN_KELIRU)


def test_penjaga_penilaian_langsung_terbukti_menggigit(tmp_path):
    rusak = SKRIP_TKA.replace("if (jenis(i) === 'pg') periksa(); else gambarSoal();", "gambarSoal();")
    assert rusak != SKRIP_TKA
    hasil = _jalankan(tmp_path, _DEPAN_KELIRU, rusak)
    assert hasil.returncode == 1 and "AssertionError" in hasil.stderr


def test_alur_lima_soal_sampai_hasil(tmp_path):
    _lolos(tmp_path, r"""
satu('[data-tka-coba]').click();tekan(1);
assert.equal(kabar(),'Tepat!');assert.deepEqual(rupa('kuis'),['hore']);
lanjut();
assert.equal(terbuka(),1);assert.equal(lembar[1].hidden,true);
assert.equal(aktif.textContent,'Soal 2 dari 5');assert.deepEqual(rupa('kuis'),['pikir']);
tekan(3);assert.equal(kabar(),'Jawabannya 40 meter');lanjut();
assert.equal(periksa().disabled,true);
tekan(0);tekan(2);tekan(1);tekan(1);
assert.equal(tombol(1).atr['aria-pressed'],'false');assert.equal(lembar[2].hidden,true);
tekan(3);assert.equal(periksa().disabled,false);periksa().click();
assert.equal(kabar(),'Tepat!');assert.equal(periksa().hidden,true);lanjut();
tekan(1);lanjut();
tekan(0,1);tekan(1,0);assert.equal(periksa().disabled,true);
tekan(2,0);assert.equal(periksa().disabled,false);periksa().click();
assert.equal(kabar(),'Belum tepat');
assert.equal(tanda(tombol(2,1)),'tka-benar');assert.equal(tanda(tombol(2,0)),'tka-keliru');
assert.equal(lembar[4].querySelector('[data-tka-lanjut]').textContent,'Lihat hasil');
const ruas=semua('[data-tka-ruas]').map(r=>r.classList.contains('tka-r-tepat')?1:r.classList.contains('tka-r-belum')?0:-1);
assert.deepEqual(ruas,[1,0,1,1,0]);
lanjut();
assert.equal(layar(),'hasil');assert.equal(teks('[data-tka-skor]'),'3 dari 5');
assert.equal(teks('[data-tka-pujian]'),'Awal yang bagus!');
assert.equal(teks('[data-tka-saran-label]'),'Bisa dilatih dulu');
assert.equal(teks('[data-tka-saran]'),'Keliling dan Membaca data');
assert.deepEqual(semua('[data-tka-cap]').map(c=>c.textContent),['Tepat','Belum tepat','Tepat','Tepat','Belum tepat']);
assert.deepEqual(rupa('hasil'),['medali']);assert.equal(satu('[data-tka-kertas]').hidden,false);
assert.equal(aktif,satu('[data-tka-skor]'));
assert.equal(riwayat.length,2);assert.equal(riwayat[1].url,'#hasil');
""")


def test_hasil_semua_tepat_dan_semua_belum(tmp_path):
    _lolos(tmp_path, r"""
main([true,true,true,true,true]);
assert.equal(teks('[data-tka-skor]'),'5 dari 5');assert.equal(teks('[data-tka-pujian]'),'Semua tepat!');
assert.equal(teks('[data-tka-saran-label]'),'Siap untuk');assert.equal(teks('[data-tka-saran]'),'tryout 30 soal');
satu('[data-tka-ulang]').click();
[false,false,false,false,false].forEach(b=>{jawab(b);lanjut();});
assert.equal(teks('[data-tka-skor]'),'0 dari 5');assert.equal(teks('[data-tka-pujian]'),'Sudah berani mencoba!');
assert.equal(teks('[data-tka-saran]'),'Persen dan Keliling');
assert.deepEqual(rupa('hasil'),['ayo']);assert.equal(satu('[data-tka-kertas]').hidden,true);
""")


def test_ulangi_mulai_lagi_dari_soal_1_tanpa_tanda(tmp_path):
    _lolos(tmp_path, r"""
main([false,true,false,true,false]);
satu('[data-tka-ulang]').click();
assert.equal(layar(),'kuis');assert.equal(terbuka(),0);assert.equal(lembar[0].hidden,true);
assert.ok([0,1,2,3].every(n=>!tombol(n).disabled && tanda(tombol(n))==='' && tombol(n).atr['aria-pressed']==='false'));
assert.ok(semua('[data-tka-ruas]').every(r=>!r.classList.contains('tka-r-tepat') && !r.classList.contains('tka-r-belum')));
jawab(true);lanjut();jawab(true);lanjut();
assert.equal(periksa().disabled,true);
assert.equal(riwayat.length,2);
history.back();assert.equal(layar(),'depan');
""")


def test_tombol_keluar_dan_kembali_pulang_ke_depan(tmp_path):
    _lolos(tmp_path, r"""
satu('[data-tka-coba]').click();
assert.equal(layar(),'kuis');assert.equal(aktif.textContent,'Soal 1 dari 5');
satu('[data-tka-keluar]').click();
assert.equal(layar(),'depan');assert.equal(aktif.atr.id,'tka-judul');assert.deepEqual(gulir.at(-1),[0,0]);
assert.equal(satu('.tka-halaman').atr['data-layar'],'depan');
history.forward();assert.equal(layar(),'kuis');
history.back();assert.equal(layar(),'depan');
satu('[data-tka-coba]').click();tekan(1);
assert.equal(riwayat.length,2);assert.equal(kabar(),'Tepat!');
history.back();
main([true,true,true,true,true]);history.back();assert.equal(layar(),'depan');
history.forward();assert.equal(layar(),'hasil');
""")


def test_tautan_untuk_anak_langsung_membuka_kuis(tmp_path):
    _lolos(tmp_path, r"""
assert.equal(layar(),'kuis');assert.equal(terbuka(),0);assert.equal(lembar[0].hidden,true);
satu('[data-tka-keluar]').click();assert.equal(layar(),'depan');
""", jangkar="#kuis")


@pytest.mark.parametrize("jangkar", ("", "#hasil", "#lain"))
def test_jangkar_lain_tetap_di_halaman_depan(tmp_path, jangkar):
    _lolos(tmp_path, "assert.equal(layar(),'depan');assert.equal(riwayat.length,1);", jangkar=jangkar)


def test_menekan_materi_menampilkan_bahannya(tmp_path):
    _lolos(tmp_path, r"""
const tampil=()=>semua('[data-tka-bahan]').filter(b=>!b.hidden).map(b=>b.atr['data-tka-bahan']).join(',');
const ditekan=()=>semua('[data-tka-kelompok]').map(b=>b.atr['aria-pressed']);
assert.equal(tampil(),'1');assert.deepEqual(ditekan(),['false','true','false']);
semua('[data-tka-kelompok]')[2].click();
assert.equal(tampil(),'2');assert.deepEqual(ditekan(),['false','false','true']);assert.equal(layar(),'depan');
""")


_TANDA = "const tanda_teks=(n,nilai)=>tombol(n,nilai).querySelector('[data-tka-tanda]').textContent;"


def test_pilihan_ganda_lebih_dari_satu_dibedakan_dengan_teks(tmp_path):
    _lolos(tmp_path, _TANDA + r"""
satu('[data-tka-coba]').click();jawab(true);lanjut();jawab(true);lanjut();
assert.deepEqual([0,1,2,3].map(n=>tanda_teks(n)),['','','','']);
tekan(0);tekan(1);periksa().click();
assert.deepEqual([0,1,2,3].map(n=>tanda_teks(n)),
  ['Kamu pilih, benar','Kamu pilih, belum tepat','Terlewat','Terlewat']);
""")


def test_benar_salah_dibedakan_dengan_teks(tmp_path):
    _lolos(tmp_path, _TANDA + r"""
satu('[data-tka-coba]').click();for(let i=0;i<4;i++){jawab(true);lanjut();}
jawab(false);
assert.deepEqual([tanda_teks(1,1),tanda_teks(1,0)],['Kamu pilih, belum tepat','Yang tepat']);
assert.deepEqual([tanda_teks(0,1),tanda_teks(0,0)],['Kamu pilih, benar','']);
""")


def test_halaman_digulir_supaya_pilihan_anak_di_atas_lembar(tmp_path):
    _lolos(tmp_path, r"""
satu('[data-tka-coba]').click();jawab(true);lanjut();
lembar[1].offsetHeight=300;tombol(0).bawah=600;
tekan(0);
assert.deepEqual(lompat.at(-1),[0,600+12-(740-300)]);
const sebelum=lompat.length;lanjut();
lembar[2].offsetHeight=300;tombol(1).bawah=200;
tekan(1);periksa().click();
assert.equal(lompat.length,sebelum);
""")
