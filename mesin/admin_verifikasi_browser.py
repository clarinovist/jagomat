"""Skrip kecil berhash CSP untuk tiga halaman verifikasi bukti (kunci Setujui, 2 Des 2026; sandi, 5 Des 2026).

Skrip menonaktifkan Setujui sampai centang "nominal sama persis" dicentang dan sandi terisi (atau jendela
sandi sah); Tolak sampai sandi terisi (atau jendela sah). Form yang tidak punya centang maupun kolom sandi
tidak disentuh. Tanpa jaringan, tanpa penyimpanan. Form tetap native: centang `required` dan sandi masih
diverifikasi server bila jendela sandi tidak sah. Skrip juga membuka form Tolak dari tombol "Tolak bukti…"
dan mengganti teks bantu di bawah Setujui sesuai centang dan sandi (hanya teks, tidak ada aturan baru).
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
    var bantu = form.querySelector('[data-bantu-setujui]');
    if (!tombol || (!sandi && !kotak)) { return; }
    function perbarui() {
      var sandiSiap = !!form.querySelector('[data-jendela]') || (!!sandi && sandi.value !== '');
      var cocok = !kotak || kotak.checked;
      tombol.disabled = !(sandiSiap && cocok);
      if (bantu) {
        bantu.hidden = sandiSiap && cocok;
        bantu.textContent = !cocok && !sandiSiap ? bantu.dataset.cekSandi : (!cocok ? bantu.dataset.cek : bantu.dataset.sandi);
      }
    }
    form.addEventListener('input', perbarui);
    form.addEventListener('change', perbarui);
    perbarui();
  });
  document.querySelectorAll('[data-buka-tolak]').forEach(function(tombol){
    tombol.addEventListener('click', function(){
      var form = tombol.parentNode.querySelector('form');
      form.hidden = !form.hidden;
      tombol.setAttribute('aria-expanded', String(!form.hidden));
    });
  });
})();
"""
HASH_KUNCI_SETUJU = base64.b64encode(
    hashlib.sha256(SKRIP_KUNCI_SETUJU.encode("utf-8")).digest()).decode("ascii")
