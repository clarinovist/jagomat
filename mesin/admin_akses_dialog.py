"""Pop-up akses sekali tampil untuk akun guru: sandi awal (Buat akun guru) dan sandi baru (Reset sandi guru).

Keputusan 15 Des 2026: hasil buat/reset akun guru tampil sebagai pop-up seperti saat mendapat API key, bukan halaman
baru. Dialog dirender server dengan atribut `open` (tetap terbaca tanpa JS); skrip berhash CSP meng-upgrade ke
`showModal` dan menahan Esc supaya sandi tidak tertutup tanpa sengaja. Sandi muncul TEPAT SATU KALI di markup
(atribut value input); teks "Salin pesan untuk guru" dirakit skrip dari nilai input saat tombol diklik, jadi tidak ada
salinan kedua di HTML, URL, atau tautan wa.me. Respons pemanggil tetap `no-store` tanpa redirect.
"""
from __future__ import annotations

import brand
from admin_komponen import e as _e

ID_DIALOG = "dialog-akses"
ID_SANDI = "akses-sandi"
ID_ALIAS = "akses-alias"
ID_SALIN_SANDI = "akses-salin-sandi"
ID_SALIN_PESAN = "akses-salin-pesan"
ID_STATUS = "akses-salin-status"
ALAMAT_MASUK = brand.URL_SITUS + "/masuk"

_SKRIP = """\
(function(){
  var d = document.getElementById('%(dialog)s');
  var sandi = document.getElementById('%(sandi)s');
  var alias = document.getElementById('%(alias)s');
  var status = document.getElementById('%(status)s');
  if (!d || !sandi || !alias) { return; }
  if (typeof d.showModal === 'function' && d.open) { d.close(); d.showModal(); }
  d.addEventListener('cancel', function(ev) { ev.preventDefault(); });
  function kabar(teks) { if (status) { status.textContent = teks; } }
  function salin(teks, pesanOk) {
    function gagal() {
      sandi.focus(); sandi.select();
      kabar('Browser tidak mengizinkan salin otomatis. Sandi sudah dipilih; salin dengan Ctrl+C atau Cmd+C.');
    }
    if (!navigator.clipboard || !navigator.clipboard.writeText) { gagal(); return; }
    navigator.clipboard.writeText(teks).then(function() { kabar(pesanOk); }, gagal);
  }
  var tSandi = document.getElementById('%(salin_sandi)s');
  if (tSandi) { tSandi.addEventListener('click', function() { salin(sandi.value, 'Sandi sudah disalin.'); }); }
  var tPesan = document.getElementById('%(salin_pesan)s');
  if (tPesan) {
    tPesan.addEventListener('click', function() {
      var teks = 'Halo, ini akun Jagomat untuk mengajar.\\n' +
        'Alamat masuk: ' + d.getAttribute('data-alamat') + '\\n' +
        'Nama pengguna: ' + (alias.textContent || '').trim() + '\\n' +
        d.getAttribute('data-label') + ': ' + sandi.value + '\\n' +
        'Setelah masuk, ganti sandinya di menu Ganti sandi.';
      salin(teks, 'Pesan untuk guru sudah disalin. Tempel di WhatsApp guru.');
    });
  }
})();
"""
SKRIP_DIALOG_AKSES = _SKRIP % {
    "dialog": ID_DIALOG, "sandi": ID_SANDI, "alias": ID_ALIAS, "status": ID_STATUS,
    "salin_sandi": ID_SALIN_SANDI, "salin_pesan": ID_SALIN_PESAN,
}


def render(alias: str, sandi: str, *, kembali: str, judul: str, catatan: str, label: str) -> str:
    """Dialog akses; sandi hanya di atribut value input (sekali). Pasang SKRIP_DIALOG_AKSES lewat skrip_tambahan."""
    return (
        '<dialog class="admin-dialog-akses" id="%s" open aria-labelledby="%s-judul" data-alamat="%s" data-label="%s">'
        '<h2 id="%s-judul">%s</h2><p class="admin-meta">%s</p>'
        '<dl class="admin-rincian"><dt>Nama pengguna</dt><dd><code id="%s">%s</code></dd>'
        '<dt>%s</dt><dd><input class="admin-akses-sandi" id="%s" type="text" readonly spellcheck="false" '
        'autocomplete="off" value="%s" aria-label="%s"></dd></dl>'
        '<div class="admin-aksi-baca">'
        '<button class="admin-tombol admin-tombol-sekunder" type="button" id="%s" autofocus>Salin sandi</button>'
        '<button class="admin-tombol admin-tombol-sekunder" type="button" id="%s">Salin pesan untuk guru</button>'
        '</div><p class="admin-meta" id="%s" role="status" aria-live="polite"></p>'
        '<p class="admin-aksi-baca"><a class="admin-tombol" href="%s">Sudah saya simpan</a></p></dialog>'
    ) % (
        ID_DIALOG, ID_DIALOG, _e(ALAMAT_MASUK), _e(label), ID_DIALOG, _e(judul), _e(catatan),
        ID_ALIAS, _e(alias), _e(label), ID_SANDI, _e(sandi), _e(label),
        ID_SALIN_SANDI, ID_SALIN_PESAN, ID_STATUS, _e(kembali),
    )


def render_sandi_awal(alias: str, sandi: str, *, kembali: str) -> str:
    return render(
        alias, sandi, kembali=kembali, judul="Sandi awal, catat sekarang",
        catatan="Sandi ini tidak akan tampil lagi. Salin dan kirim ke guru sebelum menutup.",
        label="Sandi awal",
    )


def render_sandi_baru(alias: str, sandi: str, *, kembali: str) -> str:
    return render(
        alias, sandi, kembali=kembali, judul="Simpan akses sekarang",
        catatan="Sandi ini hanya ditampilkan sekali dan tidak dapat dibaca ulang.",
        label="Sandi baru",
    )


def latar(teks: str, kembali: str) -> str:
    """Isi halaman di belakang dialog (terlihat redup, atau setelah dialog ditutup tanpa JS)."""
    return ('<section class="admin-kartu admin-catatan"><p>%s</p>'
            '<p><a class="admin-tautan" href="%s">Selesai</a></p></section>') % (_e(teks), _e(kembali))
