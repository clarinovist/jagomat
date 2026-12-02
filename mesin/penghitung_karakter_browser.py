"""Penghitung karakter textarea Panel Guru v2 (P6 6d; JS bebas, keputusan Pemilik 2 Des 2026).

`<textarea data-hitung="id-span" maxlength="N">`: skrip mengisi `<span id="id-span">` dengan jumlah karakter saat ini.
Hanya tampilan: server tetap memvalidasi panjang. Tanpa JS, penghitung tetap menampilkan angka awal dari server.
Skrip berhash CSP dan disisipkan hanya pada halaman yang memuat penanda (`assistant_browser.lengkapi_respons`).
"""
from __future__ import annotations

import base64
import hashlib
import re


def _hash(skrip: str) -> str:
    return base64.b64encode(hashlib.sha256(skrip.encode("utf-8")).digest()).decode("ascii")


def memiliki_hitung(isi: bytes) -> bool:
    """Deteksi textarea bertanda nyata, bukan teks pengguna atau stylesheet."""
    return bool(re.search(rb'<textarea\b[^>]*\bdata-hitung="[A-Za-z0-9_-]+"', isi))


SKRIP_HITUNG = r"""(function () {
'use strict';
var kolom = document.querySelectorAll('textarea[data-hitung]');
Array.prototype.forEach.call(kolom, function (area) {
  var tujuan = document.getElementById(area.getAttribute('data-hitung'));
  if (!tujuan) return;
  function perbarui() { tujuan.textContent = String(Array.from(area.value).length); }
  area.addEventListener('input', perbarui);
  perbarui();
});
})();"""

HASH_HITUNG = _hash(SKRIP_HITUNG)
