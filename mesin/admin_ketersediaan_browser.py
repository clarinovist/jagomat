"""Skrip berhash CSP untuk grid ketersediaan guru admin (K7, disetujui Pemilik 2 Des 2026).

Skrip hanya mengubah checkbox yang sudah ada di grid: klik atau seret dengan tetikus untuk menandai banyak sel.
Tanpa jaringan, tanpa penyimpanan, tanpa simpan otomatis. Formulir native (checkbox + Simpan) tetap utuh bila
skrip tidak jalan; validasi server tetap otoritatif.
"""
from __future__ import annotations

import base64
import hashlib

SKRIP_KETERSEDIAAN = """\
(function(){
  var tabel = document.querySelector('[data-grid-ketersediaan]');
  if (!tabel) { return; }
  var seret = null;
  function inputDi(target) {
    var sel = target && target.closest ? target.closest('td') : null;
    return sel ? sel.querySelector('input[type=checkbox]') : null;
  }
  function tandai(kotak, nilai) {
    if (kotak && !kotak.disabled) { kotak.checked = nilai; }
  }
  tabel.addEventListener('pointerdown', function(e) {
    if (e.pointerType !== 'mouse' || e.button !== 0) { return; }
    var kotak = inputDi(e.target);
    if (!kotak || kotak.disabled) { return; }
    seret = { nilai: !kotak.checked };
    tandai(kotak, seret.nilai);
    e.preventDefault();
  });
  tabel.addEventListener('pointerover', function(e) {
    if (!seret) { return; }
    tandai(inputDi(e.target), seret.nilai);
  });
  document.addEventListener('pointerup', function() { seret = null; });
  document.addEventListener('pointercancel', function() { seret = null; });
})();
"""
HASH_KETERSEDIAAN = base64.b64encode(
    hashlib.sha256(SKRIP_KETERSEDIAAN.encode("utf-8")).digest()).decode("ascii")
