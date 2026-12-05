"""Skrip kecil berhash CSP untuk tiga halaman verifikasi bukti (kunci Setujui, 2 Des 2026; sandi, 5 Des 2026).

Skrip menonaktifkan Setujui sampai centang "nominal sama persis" dicentang dan sandi terisi (atau jendela
sandi sah); Tolak sampai sandi terisi (atau jendela sah). Form yang tidak punya centang maupun kolom sandi
tidak disentuh. Tanpa jaringan, tanpa penyimpanan, tanpa perubahan isi halaman. Form tetap
native: centang `required` dan sandi masih diverifikasi server bila jendela sandi tidak sah.
"""
from __future__ import annotations

import base64
import hashlib

SKRIP_KUNCI_SETUJU = """\
(function(){
  document.querySelectorAll('form[data-konfirmasi]').forEach(function(form){
    var tombol = form.querySelector('button[type=submit]');
    var sandi = form.querySelector('input[name=reauth]');
    var kotak = form.querySelector('.admin-cek-nominal input[type=checkbox]');
    if (!tombol || (!sandi && !kotak)) { return; }
    function perbarui() {
      var sandiSiap = !!form.querySelector('[data-jendela]') || (!!sandi && sandi.value !== '');
      var cocok = !kotak || kotak.checked;
      tombol.disabled = !(sandiSiap && cocok);
    }
    form.addEventListener('input', perbarui);
    form.addEventListener('change', perbarui);
    perbarui();
  });
})();
"""
HASH_KUNCI_SETUJU = base64.b64encode(
    hashlib.sha256(SKRIP_KUNCI_SETUJU.encode("utf-8")).digest()).decode("ascii")
