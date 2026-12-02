"""Penghitung anak yang dicentang di halaman Lembaga Panel Guru v2 (P6 6b; JS bebas, keputusan Pemilik 2 Des 2026).

`<button data-hitung-centang="id-form">`: skrip menulis "Pindahkan yang dicentang (N)" dengan N = jumlah kotak centang
yang terkait form itu (atribut `form`). Hanya tampilan; server tetap otoritatif (maksimal, kepemilikan, sesi berjalan).
Tanpa JS label tetap "Pindahkan yang dicentang". Skrip berhash CSP (`assistant_browser.lengkapi_respons`).
"""
from __future__ import annotations

import base64
import hashlib
import re


def _hash(skrip: str) -> str:
    return base64.b64encode(hashlib.sha256(skrip.encode("utf-8")).digest()).decode("ascii")


def memiliki_hitung_centang(isi: bytes) -> bool:
    """Deteksi tombol bertanda nyata, bukan teks pengguna atau stylesheet."""
    return bool(re.search(rb'<button\b[^>]*\bdata-hitung-centang="[A-Za-z0-9_-]+"', isi))


SKRIP_HITUNG_CENTANG = r"""(function () {
'use strict';
var tombol = document.querySelectorAll('button[data-hitung-centang]');
Array.prototype.forEach.call(tombol, function (btn) {
  var idForm = btn.getAttribute('data-hitung-centang');
  var dasar = btn.getAttribute('data-label-dasar') || btn.textContent;
  var kotak = Array.prototype.filter.call(document.querySelectorAll('input[type="checkbox"][form]'), function (c) {
    return c.getAttribute('form') === idForm;
  });
  function perbarui() {
    var n = kotak.filter(function (c) { return c.checked; }).length;
    btn.textContent = dasar + ' (' + n + ')';
  }
  kotak.forEach(function (c) { c.addEventListener('change', perbarui); });
  perbarui();
});
})();"""

HASH_HITUNG_CENTANG = _hash(SKRIP_HITUNG_CENTANG)
