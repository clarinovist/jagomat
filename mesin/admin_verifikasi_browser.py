"""Skrip kecil berhash CSP untuk tiga halaman verifikasi bukti (kunci Setujui, 2 Des 2026).

Skrip hanya menonaktifkan tombol Setujui sampai centang "nominal sama persis" dicentang, lalu
mengaktifkannya kembali. Tanpa jaringan, tanpa penyimpanan, tanpa perubahan isi halaman. Form tetap
native: centang `required` dan sandi masih diverifikasi server bila jendela sandi tidak sah.
"""
from __future__ import annotations

import base64
import hashlib

SKRIP_KUNCI_SETUJU = """\
(function(){
  document.querySelectorAll('form[data-konfirmasi]').forEach(function(form){
    var kotak = form.querySelector('.admin-cek-nominal input[type=checkbox]');
    if (!kotak) { return; }
    var tombol = form.querySelector('button[type=submit]');
    if (!tombol) { return; }
    function perbarui() { tombol.disabled = !kotak.checked; }
    kotak.addEventListener('change', perbarui);
    perbarui();
  });
})();
"""
HASH_KUNCI_SETUJU = base64.b64encode(
    hashlib.sha256(SKRIP_KUNCI_SETUJU.encode("utf-8")).digest()).decode("ascii")
