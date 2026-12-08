"""Komponen bersama kartu langkah 3 "pilih jadwal" di /murid/paket (Mini dan Private; mockup 8 Des 2026).

Modul daun: tidak mengimpor `kelas_pages` atau `kelas_private_pages` (hindari siklus impor, dan jaga batas 800 baris).
Isinya: info hijau "pembayaran terverifikasi", kotak admin, dan skrip statis `SKRIP_PILIH_JADWAL` (tanpa data dinamis;
hash-nya didaftarkan di `web._kirim_privat` hanya bila markup kartu ada). Semua nilai dinamis di-escape.
"""
from __future__ import annotations

import html
from typing import Optional

COPY_INFO_PILIH = "Pembayaran terverifikasi. Sekarang pilih jadwal."
_IKON_CENTANG = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" '
                 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def info_hijau(teks: str) -> str:
    """Info hijau di atas kartu pilih; gaya `.by-info-hijau` ikut dari `pembayaran_style` di halaman paket."""
    return f'<p class="by-info by-info-hijau">{_IKON_CENTANG}<span>{_e(teks)}</span></p>'


def kotak_admin(judul: str, kalimat: str, tautan_admin: Optional[str], teks_tautan: str) -> str:
    """Kotak di luar pilihan: judul tebal, satu kalimat, dan tautan ke admin bila tersedia (tanpa tautan = teks saja)."""
    tautan = (f'<p><a class="lg-tautan" href="{_e(tautan_admin)}" target="_blank" rel="noopener noreferrer">'
              f"{_e(teks_tautan)}</a></p>") if tautan_admin else ""
    return f'<div class="lg-admin"><p><b>{_e(judul)}</b></p><p>{_e(kalimat)}</p>{tautan}</div>'


SKRIP_PILIH_JADWAL = """<script>(function(){
function semua(sel,akar){return Array.prototype.slice.call(akar.querySelectorAll(sel));}
function kelompok(f){
  f.addEventListener('change',function(e){
    var t=e.target;
    if(t.name==='kelompok'&&t.getAttribute('data-token')){f.querySelector('input[name=token]').value=t.getAttribute('data-token');}
  });
}
function privat(f){
  var chipHari=semua('.lg-chips[data-peran=hari] button',f);
  var chipJam=semua('.lg-chips[data-peran=jam] button',f);
  var saran=semua('.lg-saran button',f);
  var pilih=f.querySelector('input[name=pilihan]');
  var ket=f.querySelector('.lg-slot-ket');
  var kunci=f.querySelector('button[type=submit]');
  var hari=chipHari.filter(function(c){return c.getAttribute('aria-pressed')==='true';})
    .map(function(c){return Number(c.getAttribute('data-hari'));}).sort(function(a,b){return a-b;});
  function namaHari(n){
    var hasil='';
    chipHari.forEach(function(c){if(Number(c.getAttribute('data-hari'))===n){hasil=c.getAttribute('data-nama');}});
    return hasil;
  }
  function jamTerlihat(){return chipJam.filter(function(c){return !c.hidden;});}
  function teksKet(){
    if(hari.length<2){return 'Pilih 2 hari dulu untuk melihat jam yang tersedia.';}
    if(jamTerlihat().length===0){return 'Belum ada guru yang kosong di kedua hari ini. Coba saran di atas, pasangan hari lain, atau atur dengan admin.';}
    var pasangan=namaHari(hari[0])+' & '+namaHari(hari[1]);
    return 'Hanya jam yang masih ada gurunya yang ditampilkan untuk '+pasangan+'.'+(pilih.value?' Guru dipilihkan sistem setelah jadwal dikunci.':' Pilih salah satu jam.');
  }
  function segarkan(){
    var pasangan=hari.length===2?hari[0]+'-'+hari[1]:'';
    chipHari.forEach(function(c){c.setAttribute('aria-pressed',hari.indexOf(Number(c.getAttribute('data-hari')))>=0?'true':'false');});
    chipJam.forEach(function(c){c.hidden=!(pasangan!==''&&c.getAttribute('data-pasangan')===pasangan);});
    if(jamTerlihat().every(function(c){return c.getAttribute('data-kode')!==pilih.value;})){pilih.value='';}
    chipJam.forEach(function(c){c.setAttribute('aria-pressed',c.getAttribute('data-kode')===pilih.value?'true':'false');});
    saran.forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-kode')===pilih.value?'true':'false');});
    kunci.disabled=pilih.value==='';
    ket.textContent=teksKet();
  }
  chipHari.forEach(function(c){
    c.addEventListener('click',function(){
      if(c.disabled){return;}
      var n=Number(c.getAttribute('data-hari'));
      var i=hari.indexOf(n);
      if(i>=0){hari.splice(i,1);}else{hari.push(n);if(hari.length>2){hari.shift();}}
      hari.sort(function(a,b){return a-b;});
      segarkan();
    });
  });
  chipJam.forEach(function(c){
    c.addEventListener('click',function(){
      if(c.hidden){return;}
      pilih.value=c.getAttribute('data-kode');
      segarkan();
    });
  });
  saran.forEach(function(b){
    b.addEventListener('click',function(){
      var kode=b.getAttribute('data-kode');
      var bagian=kode.split('-');
      hari=[Number(bagian[0]),Number(bagian[1])];
      pilih.value=kode;
      segarkan();
    });
  });
  segarkan();
}
semua('form.lg-kel-form',document).forEach(kelompok);
semua('form.lg-jp',document).forEach(privat);
})();</script>"""
