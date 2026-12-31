"""Teks publik tentang akun orang tua: Kebijakan Privasi, Syarat Penggunaan, Lupa sandi, dan landing.

Tiap pasangan berisi teks lama dan penggantinya. Halaman memakai teks lama persis selama akun orang tua belum dikenal
(`akun_ortu_gate.dikenal`), jadi janji publik berubah bersamaan dengan fiturnya.
"""

# Satu teks, bukan pasangan: tidak bergantung pada akun orang tua maupun ID Meta Pixel (keputusan Pemilik 30 Des 2026).
TANGGAL_KEBIJAKAN = "Diperbarui 31 Desember 2026 (email orang tua untuk kabar layanan; Meta Pixel untuk pengunjung dari iklan). Termasuk Tryout TKA."
PANTAUAN = {
    False: "",
    True: """<p>Untuk akun Ayah/Bunda, pilihan tujuan belajar, sumber tautan saat datang, dan tanggal anak mulai cek
disimpan bersama pengenal akun acak Ayah/Bunda. Ketiganya tidak tampil ke anak dan dihapus paling lama 2 hari setelah
akunnya dihapus. Salinan di cadangan harian terhapus otomatis paling lama 30 hari; cadangan khusus sebelum pembaruan
besar disimpan terpisah sampai dihapus pengelola.</p>
""",
}
NOMOR = {
    False: """<li>Nomor WhatsApp orang tua pada pendaftaran akun anak dan jalur cek kemampuan.
Nomor WhatsApp orang tua disimpan untuk penagihan dan dukungan, tidak tampil
ke anak, dan tidak dipakai untuk iklan.</li>""",
    True: """<li>Nomor WhatsApp Ayah/Bunda pada pendaftaran. Nomor ini dipakai untuk masuk ke akun,
penagihan, dan dukungan. Nomor WhatsApp orang tua tidak tampil ke anak dan tidak dipakai untuk iklan.</li>
<li>PIN 4 angka untuk kembali dari mode anak (disimpan sebagai hash).</li>""",
}
DATA_ANAK = {
    False: """<p>Akun anak hanya bisa dibuat oleh orang tua/guru atau pengelola dari dalam
aplikasi — anak tidak pernah mendaftar sendiri. Anak hanya melihat""",
    True: """<p>Akun dibuat oleh Ayah/Bunda, guru, atau pengelola. Anak tidak pernah mendaftar sendiri. Satu akun
Ayah/Bunda bisa memuat beberapa anak. Anak belajar lewat mode anak di perangkat Ayah/Bunda, atau dengan
login sendiri bila Ayah/Bunda membuatkannya. Anak hanya melihat""",
}
SIMPAN = {
    False: "",
    True: """<p>Nomor WhatsApp untuk masuk dan PIN disimpan selama akun Ayah/Bunda ada, lalu dihapus saat akunnya
dihapus. Catatan kapan seorang anak disambungkan ke atau dilepas dari akun tetap disimpan dengan pengenal acak, tanpa
nomor, selama data anaknya masih ada. Nomor kontak untuk penagihan yang tercatat pada akun anak dihapus paling
lama 12 bulan sejak aktivitas terakhir.</p>
""",
}
SYARAT = {
    False: "",
    True: " Akun Ayah/Bunda dipakai satu keluarga. Jaga sandi dan PIN-nya, karena keduanya membuka hasil dan tagihan "
          "anak.",
}
LUPA_SANDI = {
    False: "",
    True: """<section class="lupa-jalur-st" aria-labelledby="lupa-ortu">
<h2 id="lupa-ortu">Untuk akun Ayah/Bunda</h2>
{form}<ol>
<li><b>Chat admin</b> Kirim dari nomor WhatsApp yang dipakai untuk masuk.</li>
<li><b>Admin memastikan itu Ayah/Bunda</b> Kalau belum cocok, reset ditahan dulu.</li>
<li><b>Admin membuat sandi baru</b> Masuk lagi dengan nomor yang sama, lalu ganti sandinya di beranda.</li>
</ol>
<p>Lupa PIN? Buka dengan sandi akun di layar PIN, lalu ganti PIN di beranda.</p>
</section>
""",
}
# Mengisi `{form}` di `LUPA_SANDI[True]` hanya bila pengiriman email terpasang; selain itu kosong.
LUPA_SANDI_FORM = """<form class="masuk-form-st" method="post" action="/surel/lupa-sandi">
<div class="masuk-field-st"><label for="lupa-wa">Nomor WhatsApp</label>
<input type="tel" id="lupa-wa" name="wa" autocomplete="tel" required></div>
<button type="submit" class="masuk-tombol-st">Kirim tautan ke email</button>
</form>
<p>Khusus email yang sudah dikonfirmasi. Kalau belum, chat admin.</p>
"""
# (subjudul, paragraf pembuka) halaman Lupa sandi; True = form email tampil.
LUPA_PEMBUKA = {
    False: ("""Tidak apa-apa. Sandi bisa disetel ulang oleh admin Jagomat,
tidak lewat email.""", """Sandi tidak pernah dikirim lewat email. Yang menyetel ulang
selalu manusia, setelah mencocokkan dulu."""),
    True: ("""Tidak apa-apa. Akun Ayah/Bunda bisa membuat sandi baru lewat tautan di email.
Akun lain disetel ulang oleh admin Jagomat.""", """Sandi tidak pernah dikirim lewat email; yang dikirim hanya tautan untuk membuat sandi baru.
Akun anak, guru, dan admin disetel ulang oleh manusia, setelah dicocokkan dulu."""),
}
LANGKAH_DAFTAR = ("Daftarkan anak",
                  "Isi nomor WhatsApp dan sandi Bunda, lalu nama dan kelas anak. Setujui sebagai orang tua atau wali.")
FAQ_DATA_ANAK = ("Kami menyimpan data yang Bunda isi saat daftar, jawaban cek anak, serta tanggal mulai cek dan asal "
                 "tautan saat Bunda datang. Hasil anak tampil di akun Bunda dan hanya dilihat tim Jagomat. Saat anak "
                 "belajar, halaman Bunda tertutup PIN.")
