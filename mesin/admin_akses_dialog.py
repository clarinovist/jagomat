"""Pop-up akses sekali tampil: sandi akun guru dan akun murid (anak).

Keputusan 15 Des 2026: hasil yang menampilkan sandi sekali tampil sebagai pop-up seperti saat mendapat API key, bukan
halaman baru. Dipakai untuk Buat akun guru, Reset sandi guru (halaman Guru), Buat login murid, Reset sandi login
murid, dan Sandi sementara anak. Akun orang tua lama tetap memakai kartu lama (`admin_pages.render_hasil_credential`).

Dialog dirender server dengan atribut `open` (tetap terbaca tanpa JS); skrip berhash CSP meng-upgrade ke
`showModal` dan menahan Esc supaya sandi tidak tertutup tanpa sengaja. Sandi muncul TEPAT SATU KALI di markup
(atribut value input); teks "Salin pesan" dirakit skrip dari nilai input saat tombol diklik, jadi tidak ada salinan
kedua di HTML, URL, atau tautan wa.me. Respons pemanggil tetap `no-store` tanpa redirect.
"""
from __future__ import annotations

from typing import NamedTuple

import brand
from admin_komponen import e as _e

ID_DIALOG = "dialog-akses"
ID_SANDI = "akses-sandi"
ID_ALIAS = "akses-alias"
ID_SALIN_SANDI = "akses-salin-sandi"
ID_SALIN_PESAN = "akses-salin-pesan"
ID_STATUS = "akses-salin-status"
ALAMAT_MASUK = brand.URL_SITUS + "/masuk"


class Penerima(NamedTuple):
    """Siapa yang menerima akses: menentukan label nama, tombol, dan isi pesan salinan."""
    tombol: str
    label_nama: str
    pembuka: str
    penutup: str
    kabar: str


GURU = Penerima(
    "Salin pesan untuk guru", "Nama pengguna", "Halo, ini akun Jagomat untuk mengajar.",
    "Setelah masuk, ganti sandinya di menu Ganti sandi.",
    "Pesan untuk guru sudah disalin. Tempel di WhatsApp guru.")
ORANG_TUA = Penerima(
    "Salin pesan untuk orang tua", "Nama login", "Halo Ayah/Bunda, ini akses masuk Jagomat untuk anak.",
    "Simpan baik-baik; admin tidak bisa melihat sandi ini lagi.",
    "Pesan untuk orang tua sudah disalin. Tempel di WhatsApp orang tua.")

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
  function atr(n) { return d.getAttribute('data-' + n) || ''; }
  var tSandi = document.getElementById('%(salin_sandi)s');
  if (tSandi) { tSandi.addEventListener('click', function() { salin(sandi.value, 'Sandi sudah disalin.'); }); }
  var tPesan = document.getElementById('%(salin_pesan)s');
  if (tPesan) {
    tPesan.addEventListener('click', function() {
      var teks = atr('pembuka') + '\\n' +
        'Alamat masuk: ' + atr('alamat') + '\\n' +
        atr('nama') + ': ' + (alias.textContent || '').trim() + '\\n' +
        atr('label') + ': ' + sandi.value + '\\n' + atr('penutup');
      salin(teks, atr('kabar'));
    });
  }
})();
"""
SKRIP_DIALOG_AKSES = _SKRIP % {
    "dialog": ID_DIALOG, "sandi": ID_SANDI, "alias": ID_ALIAS, "status": ID_STATUS,
    "salin_sandi": ID_SALIN_SANDI, "salin_pesan": ID_SALIN_PESAN,
}


def render(alias: str, sandi: str, *, kembali: str, judul: str, catatan: str, label: str,
           penerima: Penerima = GURU) -> str:
    """Dialog akses; sandi hanya di atribut value input (sekali). Pasang SKRIP_DIALOG_AKSES lewat skrip_tambahan."""
    return (
        '<dialog class="admin-dialog-akses" id="%s" open aria-labelledby="%s-judul" data-alamat="%s" data-label="%s"'
        ' data-nama="%s" data-pembuka="%s" data-penutup="%s" data-kabar="%s">'
        '<h2 id="%s-judul">%s</h2><p class="admin-meta">%s</p>'
        '<dl class="admin-rincian"><dt>%s</dt><dd><code id="%s">%s</code></dd>'
        '<dt>%s</dt><dd><input class="admin-akses-sandi" id="%s" type="text" spellcheck="false" '
        'autocomplete="off" readonly value="%s" aria-label="%s"></dd></dl>'
        '<div class="admin-aksi-baca">'
        '<button class="admin-tombol admin-tombol-sekunder" type="button" id="%s" autofocus>Salin sandi</button>'
        '<button class="admin-tombol admin-tombol-sekunder" type="button" id="%s">%s</button>'
        '</div><p class="admin-meta" id="%s" role="status" aria-live="polite"></p>'
        '<p class="admin-aksi-baca"><a class="admin-tombol" href="%s">Sudah saya simpan</a></p></dialog>'
    ) % (
        ID_DIALOG, ID_DIALOG, _e(ALAMAT_MASUK), _e(label), _e(penerima.label_nama), _e(penerima.pembuka),
        _e(penerima.penutup), _e(penerima.kabar), ID_DIALOG, _e(judul), _e(catatan),
        _e(penerima.label_nama), ID_ALIAS, _e(alias), _e(label), ID_SANDI, _e(sandi), _e(label),
        ID_SALIN_SANDI, ID_SALIN_PESAN, _e(penerima.tombol), ID_STATUS, _e(kembali),
    )


def render_sandi_awal(alias: str, sandi: str, *, kembali: str) -> str:
    return render(
        alias, sandi, kembali=kembali, judul="Sandi awal, catat sekarang",
        catatan="Sandi ini tidak akan tampil lagi. Salin dan kirim ke guru sebelum menutup.",
        label="Sandi awal",
    )


def render_sandi_baru(alias: str, sandi: str, *, kembali: str, penerima: Penerima = GURU) -> str:
    return render(
        alias, sandi, kembali=kembali, judul="Simpan akses sekarang",
        catatan="Sandi ini hanya ditampilkan sekali dan tidak dapat dibaca ulang.",
        label="Sandi baru", penerima=penerima,
    )


def render_sandi_sementara(alias: str, sandi: str, *, kembali: str) -> str:
    return render(
        alias, sandi, kembali=kembali, judul="Simpan sandi sementara sekarang",
        catatan="Sandi ini hanya ditampilkan sekali. Salin dan kirim ke orang tua sebelum menutup.",
        label="Sandi sementara", penerima=ORANG_TUA,
    )


def latar(teks: str, kembali: str) -> str:
    """Isi halaman di belakang dialog (terlihat redup, atau setelah dialog ditutup tanpa JS)."""
    return ('<section class="admin-kartu admin-catatan"><p>%s</p>'
            '<p><a class="admin-tautan" href="%s">Selesai</a></p></section>') % (_e(teks), _e(kembali))
