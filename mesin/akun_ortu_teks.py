"""Teks publik tentang akun orang tua: Kebijakan Privasi, Syarat Penggunaan, Lupa sandi, dan landing.

Tiap pasangan berisi teks lama dan penggantinya. Halaman memakai teks lama persis selama akun orang tua belum dikenal
(`akun_ortu_gate.dikenal`), jadi janji publik berubah bersamaan dengan fiturnya.
"""

TANGGAL_KEBIJAKAN = {
    False: "Diperbarui 17 Desember 2026 (tombol salin pertanyaan untuk AI dan tombol Tonton caranya di halaman orang "
           "tua, hasil Latihan Lomba, dan Belajar jenis soal).",
    True: "Diperbarui 24 Desember 2026 (akun Ayah/Bunda dan mode anak).",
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
<ol>
<li><b>Chat admin</b> Kirim dari nomor WhatsApp yang dipakai untuk masuk.</li>
<li><b>Admin memastikan itu Ayah/Bunda</b> Kalau belum cocok, reset ditahan dulu.</li>
<li><b>Admin membuat sandi baru</b> Masuk lagi dengan nomor yang sama, lalu ganti sandinya di beranda.</li>
</ol>
<p>Lupa PIN? Buka dengan sandi akun di layar PIN, lalu ganti PIN di beranda.</p>
</section>
""",
}
LANGKAH_DAFTAR = ("Daftarkan anak",
                  "Isi nomor WhatsApp dan sandi Bunda, lalu nama dan kelas anak. Setujui sebagai orang tua atau wali.")
FAQ_DATA_ANAK = ("Kami hanya menyimpan data yang Bunda isi sendiri saat daftar, ditambah jawaban cek anak. Hasil anak "
                 "tampil di akun Bunda dan hanya dilihat tim Jagomat. Saat anak belajar, halaman Bunda tertutup PIN.")
