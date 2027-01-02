"""Tryout TKA Bahasa Indonesia 1: sepuluh bacaan dan tiga puluh soal karangan sendiri. Diperiksa agen AI, belum guru.

Bentuk data dan pemeriksaannya ada di `tka_bindo_soal`.
"""
from tka_bindo_soal import Soal, Teks

_TEKSTUAL = "Pemahaman tekstual"
_INFERENSIAL = "Pemahaman inferensial"
_EVALUASI = "Evaluasi dan apresiasi"

_KOSAKATA = "Arti kosakata umum dan khusus"
_BENDA = "Mengenali benda atau tokoh dari kata dalam teks"
_IKHTISAR = "Menyusun kembali isi teks (ikhtisar atau bagan)"
_TERSURAT = "Menemukan informasi yang tertulis"
_SIMPULAN = "Menyimpulkan ide pokok, amanat, tokoh, dan peristiwa"
_PERUBAHAN = "Menyimpulkan perubahan tokoh, benda, atau latar"
_UNGKAPAN = "Menjelaskan makna ungkapan"
_KEHIDUPAN = "Menghubungkan isi teks dengan kehidupan sehari-hari"
_KESESUAIAN = "Menilai kesesuaian antarbagian teks"
_PERASAAN = "Menyimpulkan perasaan terhadap isi cerita"

TEKS = (
    Teks(
        kode="capung", jenis="informasi", judul="Capung di Sawah",
        isi=(
            "Pada pagi hari, sawah sering ramai oleh capung. Tubuhnya ramping dan matanya besar. Warna tubuhnya "
            "bermacam-macam. Sayapnya ada empat, umumnya bening. Dengan sayap itu, capung terbang lincah sekali. Ia "
            "bisa diam "
            "di udara. Ia juga bisa berbelok tiba-tiba.",
            "Capung tidak langsung bisa terbang. Induknya bertelur di air atau di dekat air. Telur itu menetas menjadi "
            "nimfa, yaitu capung muda. Nimfa hidup di dalam air. Bentuknya belum seindah induknya. Ia memangsa jentik "
            "nyamuk dan hewan air kecil. Setelah cukup besar, nimfa memanjat batang tanaman. Kulit lamanya terbuka. "
            "Lalu keluarlah capung bersayap.",
            "Capung dewasa juga pemburu. Ia menangkap nyamuk, lalat, dan wereng. Wereng adalah hama yang mengisap "
            "cairan batang padi. Saat berburu, kaki capung membantu menangkap mangsa. Karena itu, capung menjadi teman "
            "petani.",
            "Banyak jenis nimfa capung peka terhadap air kotor. Jika air tercemar, mereka sulit bertahan hidup. Jadi, "
            "banyaknya capung bisa menjadi tanda bahwa air di sekitarnya masih baik. Jika capung makin jarang, warga "
            "perlu memeriksa keadaan airnya. Sawah yang sehat perlu dijaga bersama.",
        ),
        rujukan="Pengetahuan IPA tentang daur hidup capung dan capung sebagai penanda mutu air; antara lain "
                "sumberdayaair.malangkab.go.id, 'Capung Bio Indikator Air Bersih'.",
    ),
    Teks(
        kode="sepeda", jenis="fiksi", judul="Rantai yang Putus",
        isi=(
            "Sore itu, Ibu menyuruhku mengantar sayur ke rumah Nenek. Ban sepedaku sedang kempis. Aku lalu meminjam "
            "sepeda Tigor. \"Pakai saja,\" katanya. \"Hati-hati, ya.\" Aku mengangguk mantap.",
            "Sayur sampai dengan selamat. Dalam perjalanan pulang, jalan mulai menanjak. Aku berdiri dan mengayuh "
            "sekuat tenaga. Tiba-tiba terdengar bunyi \"krak\". Kakiku berputar tanpa beban. Rantai sepeda itu putus "
            "dan menjuntai ke tanah.",
            "Jantungku berdebar keras. Bagaimana kalau Tigor marah? Aku menuntun sepeda itu pelan-pelan. Di depan "
            "rumahnya, aku berhenti. Pagarnya terbuka dan halamannya sepi. Aku bisa saja menaruh sepeda itu, lalu "
            "pergi diam-diam. Tanganku sudah memegang pagar. Namun, hatiku tidak mengizinkan.",
            "Akhirnya, aku mengetuk pintu. \"Rantai sepedamu putus,\" kataku lirih. \"Aku mau ikut memperbaikinya. Aku "
            "punya tabungan.\" Tigor memeriksa rantai itu. Ternyata ada bagian yang sudah berkarat. \"Rantai ini memang "
            "sudah tua,\" katanya sambil tersenyum.",
            "Kami pun menuntun sepeda ke bengkel Pak Yosef. Biayanya kami bayar berdua. Dadaku yang tadi sesak kini "
            "terasa lapang. Di jalan pulang, kami bercanda seperti biasa.",
        ),
    ),
    Teks(
        kode="gunting", jenis="informasi", judul="Cara Kerja Gunting Kuku",
        isi=(
            "Gunting kuku adalah alat kecil yang ada di banyak rumah. Bentuknya sederhana. Namun, cara kerjanya "
            "cerdik. Alat ini dapat memotong kuku yang keras hanya dengan tekanan jari.",
            "Gunting kuku punya beberapa bagian. Ada dua bilah logam, yaitu bilah atas dan bilah bawah. Ujung "
            "belakang keduanya menyatu. Di ujung depan terdapat mata potong yang tajam. Lalu ada tuas, yaitu pegangan "
            "pipih yang kita tekan. Sebuah pasak kecil menghubungkan tuas dengan kedua bilah.",
            "Sebelum dipakai, tuas diputar ke posisi siap. Kemudian, kuku diletakkan di antara mata potong. Ketika "
            "tuas ditekan, kedua bilah saling mendekat. Mata potongnya bertemu dan kuku pun terpotong.",
            "Tuas bekerja sebagai pengungkit. Pengungkit mengubah tekanan jari menjadi tenaga yang lebih besar pada "
            "mata potong. Itulah sebabnya kita tidak perlu menekan sekuat tenaga.",
            "Saat tuas dilepas, mata potong membuka lagi. Hal itu terjadi karena bilah logamnya lentur seperti pegas. "
            "Bilah itu kembali ke bentuk semula. Agar awet, gunting kuku sebaiknya dibersihkan dan disimpan di tempat "
            "kering.",
        ),
        rujukan="Susunan gunting kuku (dua bilah lentur, pasak, tuas pengungkit): paten US2739379A, 'Nail clipper'.",
    ),
    Teks(
        kode="belalang", jenis="fiksi", judul="Belalang Daun yang Diam",
        isi=(
            "Di kebun jambu, hiduplah Semut Hitam. Ia rajin sekali. Setiap pagi, ia mengangkut remah makanan. Di "
            "ranting dekat sarangnya, tinggallah Belalang Daun. Tubuhnya hijau dan pipih, mirip daun. Sepanjang hari, "
            "ia hampir tidak bergerak.",
            "\"Dasar pemalas!\" ejek Semut Hitam. \"Aku sudah sepuluh kali bolak-balik. Kamu masih di situ!\" Belalang "
            "Daun hanya tersenyum. \"Diam juga caraku menjaga diri,\" jawabnya. Semut Hitam mendengus tidak percaya.",
            "Suatu siang, seekor burung hinggap di dahan. Matanya sibuk mencari mangsa. Semut Hitam sedang memikul "
            "remah roti yang besar. Ia tidak sempat lari. \"Cepat, sembunyi di bawahku!\" bisik Belalang Daun. Semut "
            "Hitam menurut. Ia meringkuk di bawah perut tetangganya. Kakinya "
            "gemetar.",
            "Belalang Daun tetap tenang. Ketika angin bertiup, tubuhnya bergoyang seperti daun. Burung itu menoleh ke "
            "kiri dan ke kanan. Akhirnya, ia terbang pergi.",
            "Semut Hitam keluar dengan pipi memerah. \"Maafkan aku,\" katanya pelan. \"Ternyata diammu berguna sekali.\" "
            "Sejak hari itu, Semut Hitam tidak lagi mengejek cara hidup tetangganya.",
        ),
    ),
    Teks(
        kode="hujan", jenis="puisi", judul="Hujan Sore",
        isi=(
            "Awan kelabu berkumpul di atas atap,\n"
            "langit menarik selimutnya rapat.\n"
            "Angin mengetuk jendela kamarku,\n"
            "seakan berbisik, \"Hujan datang.\"",
            "Lalu hujan turun berlari-lari,\n"
            "menari di genting, di daun, di jalan.\n"
            "Tanah yang haus meneguk air,\n"
            "harum basahnya sampai ke halaman.",
            "Ibu bergegas mengangkat jemuran,\n"
            "Adik melipat kapal dari kertas.\n"
            "Di parit kecil kapal itu berlayar,\n"
            "membawa tawa yang lepas.",
            "Saat hujan reda, langit tersenyum,\n"
            "pelangi melengkung di ujung desa.\n"
            "Duhai hujan, datanglah besok,\n"
            "singgahlah lagi di sore yang sama.",
        ),
    ),
    Teks(
        kode="lokbaintan", jenis="informasi", judul="Pasar Terapung Lok Baintan",
        isi=(
            "Di Kabupaten Banjar, Kalimantan Selatan, ada pasar yang unik. Pasar itu tidak berdiri di atas tanah. Para "
            "pedagangnya berjualan di Sungai Martapura. Orang mengenalnya sebagai Pasar Terapung Lok Baintan. "
            "Suasananya ramai dan penuh warna.",
            "Pedagang di sana memakai jukung. Jukung adalah perahu kayu khas Banjar. Di dalamnya tersusun buah, sayur, "
            "dan kue. Banyak pedagangnya perempuan. Mereka biasa disapa \"acil\", artinya bibi. Di kepala mereka sering "
            "terlihat tanggui. Tanggui adalah topi lebar dari daun nipah. Topi itu melindungi wajah dari panas.",
            "Pasar ini ramai sejak pagi sekali. Para pedagang datang sambil mendayung jukung. Ada yang membawa hasil "
            "kebun dari kampungnya. Makin siang, perahu makin berkurang. Karena itu, pengunjung sebaiknya "
            "datang lebih awal. Pembeli dapat naik perahu lalu mendekati pedagang. Perahu pembeli dan pedagang pun "
            "saling merapat. Tawar-menawar terjadi di atas air.",
            "Kadang-kadang, sesama pedagang juga bertukar barang. Misalnya, pisang ditukar dengan sayur. Cara ini "
            "disebut barter. Pasar terapung bukan sekadar tempat jual beli. Pasar ini juga bagian dari budaya warga "
            "yang hidup dekat sungai. Banyak orang datang untuk melihatnya.",
        ),
        rujukan="id.wikipedia.org 'Pasar Terapung Lok Baintan' (jukung, tanggui, barter, Sungai Martapura); "
                "indonesiakaya.com 'Geliat Pagi di Pasar Terapung Lok Baintan' (ramai sejak pagi); detik.com "
                "'Uniknya Tanggui, Penutup Kepala Tradisional Khas Orang Banjar' (anyaman pucuk nipah).",
    ),
    Teks(
        kode="bazar", jenis="fiksi", judul="Lapak di Pojok",
        isi=(
            "Hari itu ada bazar di sekolah. Aku dan Made menjual bakwan jagung buatan kami. Resepnya dari Ayah. "
            "Sejak subuh, aku ikut mengiris daun bawang sampai mataku perih. Aku yakin bakwan kami akan laris.",
            "Ternyata lapak kami berada di pojok, dekat tempat parkir. Satu jam berlalu. Orang-orang lewat tanpa menoleh. "
            "Hanya seorang guru yang mampir. Bakwan di nampan masih menggunung. Aku duduk lesu. \"Kita pulang saja, "
            "yuk,\" kataku.",
            "Made menggeleng. \"Orang belum tahu rasanya,\" katanya. Ia memotong beberapa bakwan menjadi kecil-kecil. "
            "Lalu ia menulis di kardus bekas: BAKWAN JAGUNG, BOLEH DICICIPI. Tulisan itu dipasang di depan lapak. "
            "Huruf-hurufnya dibuat besar agar mudah dibaca.",
            "Aku membawa piring cicipan ke dekat panggung. Awalnya suaraku hampir tidak terdengar. Lama-lama, aku "
            "berani menawarkan dengan lantang. Seorang kakak kelas mencicipi. \"Enak!\" serunya. Ia pun mengajak "
            "teman-temannya ke lapak kami.",
            "Menjelang siang, nampan itu sudah kosong. Made dan aku saling menepuk tangan. Kami menghitung uang hasil "
            "jualan bersama. Sesampai di rumah, aku langsung bercerita kepada Ayah. Aku bercerita dengan penuh "
            "semangat.",
        ),
    ),
    Teks(
        kode="garam", jenis="informasi", judul="Mengapa Garam Dibuat di Pantai?",
        isi=(
            "Garam dipakai di hampir setiap dapur. Banyak garam dibuat di daerah pantai. Alasannya sederhana. Bahan "
            "utamanya adalah air laut. Air laut mengandung garam yang larut. Karena itu, garamnya tidak terlihat. "
            "Namun, rasanya tetap asin "
            "di lidah.",
            "Petani garam membuat petak-petak tanah yang datar. Petak itu berjajar tidak jauh dari laut. Tanahnya "
            "dipadatkan agar air tidak cepat meresap. Lalu, "
            "air laut dialirkan ke dalam petak. Lapisan airnya dibuat dangkal.",
            "Matahari memanaskan air itu. Angin membantu mengeringkannya. Air pelan-pelan menguap, tetapi garamnya "
            "tidak ikut menguap. Lama-lama, air yang tersisa menjadi sangat asin. Kemudian muncul butiran putih di "
            "dasar petak.",
            "Petani mengumpulkan butiran itu dengan penggaruk kayu. Garam lalu ditumpuk agar sisa airnya menetes. "
            "Setelah agak kering, garam dimasukkan ke dalam karung. Semua itu memerlukan tenaga dan kesabaran.",
            "Pekerjaan ini paling lancar pada musim kemarau. Saat hujan turun, air tawar masuk ke petak. Air asin "
            "menjadi encer lagi. Butiran garam yang sudah terbentuk bisa larut. Tidak heran, petani garam selalu "
            "memperhatikan langit. Awan gelap membuat mereka waspada.",
        ),
        rujukan="Pengetahuan IPA tentang penguapan dan pembuatan garam di tambak; petanidigital.id 'Mengapa Petani "
                "Garam Sangat Tergantung pada Keadaan Cuaca?'.",
    ),
    Teks(
        kode="jam", jenis="fiksi", judul="Jam Dinding Kakek",
        isi=(
            "Di rumah Kakek ada jam dinding tua. Kotaknya terbuat dari kayu. Bandulnya bergoyang ke kiri dan ke kanan. "
            "Jam itu tergantung di ruang tengah. Tiap satu jam, terdengar dentangnya. Kata Kakek, suara itu sudah "
            "menemaninya sejak muda.",
            "Suatu pagi pada hari libur, rumah terasa sunyi. Jarum jam berhenti di angka lima. Biasanya, Kakek bersiul "
            "sambil menyapu teras. Kali ini tidak. Kakek duduk di kursi "
            "sambil memandangi jam itu. Kopinya dibiarkan dingin. \"Mungkin sudah rusak,\" gumamnya.",
            "Aku teringat kunci kecil di laci. Dulu, Kakek memakainya untuk memutar pegas jam setiap Minggu. "
            "Belakangan, tangan Kakek sering gemetar. Mungkin sudah lama jam itu tidak diputar. \"Boleh aku coba, Kek?\" "
            "tanyaku.",
            "Kakek mengangguk ragu. Aku naik ke bangku yang kukuh. Kakek memegangi kakiku. Pelan-pelan, aku memasukkan "
            "kunci ke lubang jam. Aku memutarnya sesuai petunjuk Kakek. Lalu, kudorong bandulnya sedikit. Tik, tok, "
            "tik, tok! Kakek kemudian memutar jarum jam ke waktu yang tepat.",
            "Wajah Kakek langsung cerah. Ia menyeruput kopi dinginnya sambil tertawa. \"Mulai sekarang, ini tugasmu,\" "
            "katanya. Aku mengangguk. Hatiku terasa hangat.",
        ),
    ),
    Teks(
        kode="mobilbaca", jenis="informasi", judul="Pengumuman Mobil Baca Desa Harapan",
        isi=(
            "Warga Desa Harapan, ada kabar gembira. Mobil Baca akan datang setiap hari Rabu. Mobil itu berhenti di "
            "lapangan depan balai desa. Di dalamnya ada buku cerita, buku pengetahuan, dan majalah anak. Layanan dibuka "
            "pukul 14.00 sampai 16.00. Jika hujan deras, layanan pindah ke "
            "dalam balai desa.",
            "Siapa saja boleh membaca di tempat. Namun, hanya anggota yang boleh membawa buku pulang. Untuk menjadi "
            "anggota, datanglah bersama orang tua atau wali. Isilah formulir, lalu kartu anggota akan diberikan. Petugas "
            "siap membantu jika ada kesulitan. Tidak ada biaya pendaftaran.",
            "Setiap anggota boleh meminjam paling banyak dua buku. Buku harus dikembalikan pada hari Rabu berikutnya. "
            "Jika belum selesai membaca, pinjaman boleh diperpanjang satu kali. Sampaikan hal itu kepada petugas sambil "
            "membawa bukunya.",
            "Mari menjaga buku bersama. Cuci tangan sebelum membaca. Jangan makan atau minum di dekat rak buku. Jangan "
            "melipat halaman, tetapi gunakan pembatas. Jika ada buku yang robek, jangan diperbaiki sendiri. Serahkan "
            "kepada petugas. Buku yang terawat dapat dibaca banyak orang. Terima kasih sudah ikut menjaganya.",
        ),
        rujukan="Pengumuman rekaan untuk latihan membaca; bukan aturan lembaga atau desa yang nyata.",
    ),
)

SOAL = (
    Soal(
        no=1, teks="capung", materi=_TERSURAT, kelompok=_TEKSTUAL, bentuk="banyak",
        tanya="Hewan apa saja yang ditangkap capung dewasa menurut bacaan? Pilih semua yang benar.",
        opsi=("Wereng", "Jentik nyamuk", "Lalat", "Ikan kecil"),
        kunci=(0, 2),
        bahas="Lihat paragraf 3: capung dewasa menangkap nyamuk, lalat, dan wereng. Jentik nyamuk dimangsa nimfa.",
        bukti=("Ia menangkap nyamuk, lalat, dan wereng.",),
        pengecoh={
            1: "Tertukar: jentik nyamuk adalah makanan nimfa di paragraf 2.",
            3: "Memakai pengetahuan luar: ikan kecil tidak disebut sebagai tangkapan capung dewasa.",
        },
    ),
    Soal(
        no=2, teks="capung", materi=_SIMPULAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Apa ide pokok paragraf kedua?",
        opsi=(
            "Jenis hewan yang dimakan oleh nimfa capung.",
            "Tempat yang dipilih capung untuk meletakkan telurnya.",
            "Perkembangan capung dari telur sampai bersayap.",
            "Manfaat capung dewasa bagi para petani padi.",
        ),
        kunci=(2,),
        bahas="Lihat paragraf 2: isinya berurutan dari telur, menjadi nimfa, lalu menjadi capung bersayap.",
        bukti=("Telur itu menetas menjadi nimfa, yaitu capung muda.", "Lalu keluarlah capung bersayap."),
        pengecoh={
            0: "Terlalu sempit: makanan nimfa hanya satu rincian.",
            1: "Terlalu sempit: tempat bertelur hanya disebut di satu kalimat.",
            3: "Mengambil isi paragraf 3.",
        },
    ),
    Soal(
        no=3, teks="capung", materi=_KEHIDUPAN, kelompok=_EVALUASI, bentuk="bs",
        tanya="Rani ingin capung tetap banyak di sawah dekat rumahnya. Tentukan benar atau salah setiap pernyataan "
              "berikut.",
        opsi=(
            "Rani sebaiknya menyemprotkan racun ke parit agar jentik nyamuk hilang.",
            "Jika capung makin jarang, Rani dapat mengajak warga memeriksa air parit.",
            "Agar nimfa mudah tumbuh, Rani sebaiknya mencabuti tanaman di tepi parit.",
        ),
        kunci=(1,),
        bahas="Lihat paragraf 2 dan 4: nimfa hidup di air, memanjat batang tanaman sebelum bersayap, dan banyak yang "
              "peka terhadap air kotor.",
        bukti=("Nimfa hidup di dalam air.", "Setelah cukup besar, nimfa memanjat batang tanaman.",
               "Jika capung makin jarang, warga perlu memeriksa keadaan airnya."),
        pengecoh={
            0: "Hanya ingat jentik dimangsa, lupa bahwa nimfa di air yang sama peka terhadap air kotor.",
            2: "Lupa bahwa nimfa memerlukan batang tanaman untuk keluar dari air.",
        },
    ),
    Soal(
        no=4, teks="sepeda", materi=_BENDA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Pada kalimat \"Di depan rumahnya, aku berhenti\", rumah siapa yang dimaksud?",
        opsi=("Rumah Nenek", "Rumah Tigor", "Rumah Pak Yosef", "Rumah tokoh aku"),
        kunci=(1,),
        bahas="Lihat paragraf 3: aku takut Tigor marah, lalu menuntun sepedanya. Kata \"rumahnya\" berarti rumah Tigor.",
        bukti=("Bagaimana kalau Tigor marah?", "Di depan rumahnya, aku berhenti."),
        pengecoh={
            0: "Mengambil rumah yang dituju pada awal cerita.",
            2: "Mengambil tempat dari paragraf 5.",
            3: "Mengira aku langsung pulang ke rumah sendiri.",
        },
    ),
    Soal(
        no=5, teks="sepeda", materi=_PERUBAHAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Bagaimana perasaan tokoh aku berubah dari paragraf 3 ke paragraf 5?",
        opsi=(
            "Dari gembira menjadi kesal.",
            "Dari lega menjadi cemas.",
            "Dari kesal menjadi bangga.",
            "Dari cemas menjadi lega.",
        ),
        kunci=(3,),
        bahas="Lihat paragraf 3 dan 5: jantung berdebar menunjukkan cemas. Dada yang terasa lapang menunjukkan lega.",
        bukti=("Jantungku berdebar keras.", "Dadaku yang tadi sesak kini terasa lapang."),
        pengecoh={
            0: "Mengambil suasana awal cerita dan menambah rasa kesal yang tidak ada.",
            1: "Urutannya terbalik.",
            2: "Tidak ada bukti aku kesal.",
        },
    ),
    Soal(
        no=6, teks="sepeda", materi=_PERASAAN, kelompok=_EVALUASI, bentuk="pg",
        tanya="Tanggapan mana yang paling sesuai terhadap tindakan tokoh aku di paragraf 4?",
        opsi=(
            "Kagum, karena aku berani jujur walaupun takut.",
            "Kagum, karena aku mampu memperbaiki rantai itu sendirian.",
            "Kasihan, karena aku harus menanggung biaya perbaikan sendiri.",
            "Kecewa, karena aku menaruh sepeda itu lalu pergi diam-diam.",
        ),
        kunci=(0,),
        bahas="Lihat paragraf 3 dan 4: aku takut dimarahi, tetapi tetap mengetuk pintu dan berkata terus terang.",
        bukti=("Akhirnya, aku mengetuk pintu.", "\"Rantai sepedamu putus,\" kataku lirih."),
        pengecoh={
            1: "Melewatkan bahwa sepeda itu dibawa ke bengkel Pak Yosef.",
            2: "Melewatkan bahwa biayanya dibayar berdua.",
            3: "Mengira niat yang sempat muncul di paragraf 3 benar-benar dilakukan.",
        },
    ),
    Soal(
        no=7, teks="gunting", materi=_IKHTISAR, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Ikhtisar mana yang sesuai dengan urutan isi paragraf 2 sampai paragraf 5?",
        opsi=(
            "Cara memakai → bagian alat → kerja pengungkit → alat membuka lagi",
            "Bagian alat → cara memakai → kerja pengungkit → alat membuka lagi",
            "Bagian alat → kerja pengungkit → alat membuka lagi → cara memakai",
            "Kerja pengungkit → bagian alat → cara memakai → alat membuka lagi",
        ),
        kunci=(1,),
        bahas="Lihat awal tiap paragraf: bagian alat, persiapan memakai, tuas sebagai pengungkit, lalu mata potong "
              "membuka lagi.",
        bukti=("Gunting kuku punya beberapa bagian.", "Sebelum dipakai, tuas diputar ke posisi siap.",
               "Tuas bekerja sebagai pengungkit.", "Saat tuas dilepas, mata potong membuka lagi."),
        pengecoh={
            0: "Menukar paragraf 2 dan 3.",
            2: "Menaruh cara memakai di akhir.",
            3: "Mendahulukan pengungkit yang baru dibahas di paragraf 4.",
        },
    ),
    Soal(
        no=8, teks="gunting", materi=_KOSAKATA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Apa arti kata \"lentur\" pada paragraf kelima?",
        opsi=(
            "mudah patah jika ditekan",
            "sangat tajam pada ujungnya",
            "dapat melengkung lalu kembali",
            "berat dan sulit digerakkan",
        ),
        kunci=(2,),
        bahas="Lihat paragraf 5: bilahnya seperti pegas dan kembali ke bentuk semula setelah tuas dilepas.",
        bukti=("bilah logamnya lentur seperti pegas. Bilah itu kembali ke bentuk semula.",),
        pengecoh={
            0: "Kebalikan dari sifat lentur.",
            1: "Tertukar dengan sifat mata potong.",
            3: "Tidak cocok dengan bilah yang bergerak seperti pegas.",
        },
    ),
    Soal(
        no=9, teks="gunting", materi=_KESESUAIAN, kelompok=_EVALUASI, bentuk="bs",
        tanya="Tentukan benar atau salah setiap pernyataan tentang hubungan antarbagian bacaan.",
        opsi=(
            "Paragraf 4 menjelaskan mengapa tekanan jari saja cukup, seperti disebut pada paragraf 1.",
            "Paragraf 5 bertentangan dengan paragraf 3 karena mata potong tidak bisa membuka lagi.",
            "Tuas yang dikenalkan pada paragraf 2 muncul lagi dalam cara memakai di paragraf 3.",
        ),
        kunci=(0, 2),
        bahas="Paragraf 4 menjawab pernyataan di paragraf 1. Tuas muncul di paragraf 2 dan 3. Paragraf 5 "
              "menyatakan mata potong membuka lagi.",
        bukti=("hanya dengan tekanan jari.", "Itulah sebabnya kita tidak perlu menekan sekuat tenaga.",
               "Saat tuas dilepas, mata potong membuka lagi."),
        pengecoh={1: "Salah membaca paragraf 5, yang justru menyebut mata potong membuka lagi."},
    ),
    Soal(
        no=10, teks="belalang", materi=_SIMPULAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Amanat yang paling sesuai dengan cerita tersebut adalah …",
        opsi=(
            "Jangan meremehkan teman yang caranya berbeda.",
            "Diam lebih berguna daripada bekerja keras setiap hari.",
            "Orang yang rajin bekerja akan terhindar dari bahaya.",
            "Makanan perlu dikumpulkan sebelum musim sulit tiba.",
        ),
        kunci=(0,),
        bahas="Lihat paragraf 2 dan 5: Semut Hitam mengejek diamnya Belalang Daun, lalu sadar bahwa diam itu berguna.",
        bukti=("\"Ternyata diammu berguna sekali.\"",),
        pengecoh={
            1: "Melebar dari cerita: diam berguna untuk bersembunyi, tidak dibandingkan dengan bekerja keras.",
            2: "Berlawanan dengan cerita: semut yang rajin justru hampir tertangkap.",
            3: "Memakai amanat dongeng lain yang tidak ada di teks ini.",
        },
    ),
    Soal(
        no=11, teks="belalang", materi=_UNGKAPAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Apa makna \"pipi memerah\" pada paragraf terakhir?",
        opsi=("merasa kepanasan", "sedang marah besar", "baru saja terluka", "merasa sangat malu"),
        kunci=(3,),
        bahas="Lihat paragraf 5: Semut Hitam langsung meminta maaf. Ia malu karena sudah mengejek.",
        bukti=("Semut Hitam keluar dengan pipi memerah. \"Maafkan aku,\" katanya pelan.",),
        pengecoh={
            0: "Mengartikan dari waktu kejadian, yaitu siang hari.",
            1: "Memakai arti merah yang tidak cocok dengan permintaan maaf.",
            2: "Mengira semut dilukai burung.",
        },
    ),
    Soal(
        no=12, teks="belalang", materi=_PERASAAN, kelompok=_EVALUASI, bentuk="banyak",
        tanya="Pernyataan mana yang sesuai dengan sikap dan perasaan tokoh? Pilih semua yang benar.",
        opsi=(
            "Semut Hitam memandang rendah Belalang Daun pada awal cerita.",
            "Semut Hitam merasa takut ketika burung ada di dekatnya.",
            "Belalang Daun dendam sehingga membiarkan Semut Hitam sendirian.",
            "Semut Hitam tetap bangga akan ejekannya setelah burung pergi.",
        ),
        kunci=(0, 1),
        bahas="Lihat paragraf 2, 3, dan 5: semut mengejek, lalu meringkuk saat ada burung. Belalang Daun menolongnya "
              "dan semut meminta maaf.",
        bukti=("\"Dasar pemalas!\" ejek Semut Hitam.", "Ia meringkuk di bawah perut tetangganya.", "Kakinya gemetar."),
        pengecoh={
            2: "Berlawanan dengan teks: Belalang Daun justru menolong.",
            3: "Berlawanan dengan paragraf 5: semut meminta maaf.",
        },
    ),
    Soal(
        no=13, teks="hujan", materi=_BENDA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Pada bait pertama, benda apa yang disebut sebagai \"selimut\" langit?",
        opsi=("angin kencang", "awan kelabu", "atap rumah", "tirai jendela"),
        kunci=(1,),
        bahas="Lihat bait 1: awan kelabu berkumpul, lalu langit seperti menarik selimut.",
        bukti=("Awan kelabu berkumpul di atas atap, langit menarik selimutnya rapat.",),
        pengecoh={
            0: "Mengambil angin dari baris ketiga.",
            2: "Mengambil kata atap yang ada di baris pertama.",
            3: "Menghubungkan selimut dengan kain di jendela.",
        },
    ),
    Soal(
        no=14, teks="hujan", materi=_UNGKAPAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Apa makna \"Tanah yang haus meneguk air\"?",
        opsi=(
            "Tanah yang kering menyerap air hujan.",
            "Orang di halaman ingin minum air hujan.",
            "Air hujan menggenang dan tidak meresap.",
            "Tanah di parit hanyut terbawa aliran.",
        ),
        kunci=(0,),
        bahas="Lihat bait 2: tanah digambarkan seperti orang haus. Artinya air hujan masuk ke tanah yang kering.",
        bukti=("Tanah yang haus meneguk air,",),
        pengecoh={
            1: "Mengartikan haus dan meneguk secara harfiah pada orang.",
            2: "Kebalikan dari meneguk.",
            3: "Mengambil parit dari bait 3.",
        },
    ),
    Soal(
        no=15, teks="hujan", materi=_PERASAAN, kelompok=_EVALUASI, bentuk="banyak",
        tanya="Perasaan mana yang tergambar dalam puisi? Pilih semua yang benar.",
        opsi=(
            "Tokoh aku takut mendengar angin di jendela.",
            "Adik gembira bermain dengan kapal kertas.",
            "Ibu sedih karena hujan turun pada sore hari.",
            "Tokoh aku senang jika hujan datang lagi.",
        ),
        kunci=(1, 3),
        bahas="Lihat bait 3 dan 4: ada tawa yang lepas saat kapal berlayar, dan aku mengajak hujan datang lagi.",
        bukti=("membawa tawa yang lepas.", "Duhai hujan, datanglah besok,"),
        pengecoh={
            0: "Angin hanya seakan menyapa; tidak ada tanda aku takut.",
            2: "Ibu bergegas karena jemuran, bukan bersedih.",
        },
    ),
    Soal(
        no=16, teks="lokbaintan", materi=_TERSURAT, kelompok=_TEKSTUAL, bentuk="bs",
        tanya="Tentukan benar atau salah setiap pernyataan berdasarkan bacaan.",
        opsi=(
            "Pedagang meletakkan dagangan di dalam jukung.",
            "Tanggui adalah perahu kayu khas Banjar.",
            "Perahu makin banyak ketika hari makin siang.",
        ),
        kunci=(0,),
        bahas="Lihat paragraf 2 dan 3: tanggui adalah topi, dan perahu berkurang saat hari makin siang.",
        bukti=("Di dalamnya tersusun buah, sayur, dan kue.", "Tanggui adalah topi lebar dari daun nipah.",
               "Makin siang, perahu makin berkurang."),
        pengecoh={
            1: "Menukar arti tanggui dengan jukung.",
            2: "Membalik keterangan waktu di paragraf 3.",
        },
    ),
    Soal(
        no=17, teks="lokbaintan", materi=_KOSAKATA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Apa arti kata \"barter\" pada bacaan tersebut?",
        opsi=(
            "menawar harga agar lebih murah",
            "menjual barang dari atas perahu",
            "membeli barang dengan uang",
            "menukar barang dengan barang",
        ),
        kunci=(3,),
        bahas="Lihat paragraf 4: contohnya pisang ditukar dengan sayur.",
        bukti=("Misalnya, pisang ditukar dengan sayur. Cara ini disebut barter.",),
        pengecoh={
            0: "Tertukar dengan tawar-menawar di paragraf 3.",
            1: "Itu cara berjualan di pasar ini, bukan arti barter.",
            2: "Itu jual beli biasa, bukan tukar-menukar.",
        },
    ),
    Soal(
        no=18, teks="lokbaintan", materi=_SIMPULAN, kelompok=_INFERENSIAL, bentuk="bs",
        tanya="Tentukan benar atau salah setiap kesimpulan berikut.",
        opsi=(
            "Sungai penting bagi kehidupan warga di sekitar pasar itu.",
            "Semua jual beli di pasar itu berlangsung tanpa uang.",
            "Pengunjung yang datang tengah hari mungkin tidak melihat banyak perahu.",
        ),
        kunci=(0, 2),
        bahas="Lihat paragraf 3 dan 4: warga hidup dekat sungai dan perahu berkurang saat siang. Barter hanya "
              "terjadi kadang-kadang.",
        bukti=("Makin siang, perahu makin berkurang.", "Kadang-kadang, sesama pedagang juga bertukar barang.",
               "Pasar ini juga bagian dari budaya warga yang hidup dekat sungai."),
        pengecoh={1: "Terlalu luas: barter hanya kadang-kadang dilakukan antarpedagang."},
    ),
    Soal(
        no=19, teks="bazar", materi=_IKHTISAR, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Bagan mana yang menunjukkan urutan kejadian yang benar?",
        opsi=(
            "Bakwan dicicipi → lapak sepi → tulisan dibuat → bakwan habis",
            "Lapak sepi → bakwan habis → tulisan dibuat → bakwan dicicipi",
            "Lapak sepi → tulisan dibuat → bakwan dicicipi → bakwan habis",
            "Tulisan dibuat → lapak sepi → bakwan dicicipi → bakwan habis",
        ),
        kunci=(2,),
        bahas="Ikuti paragraf 2 sampai 5: lapak sepi, Made menulis, orang mencicipi, lalu nampan kosong.",
        bukti=("Hanya seorang guru yang mampir.", "Lalu ia menulis di kardus bekas",
               "Seorang kakak kelas mencicipi.", "Menjelang siang, nampan itu sudah kosong."),
        pengecoh={
            0: "Mendahulukan cicipan sebelum lapak sepi.",
            1: "Menaruh bakwan habis sebelum usaha dilakukan.",
            3: "Mengira tulisan sudah dipasang sejak awal.",
        },
    ),
    Soal(
        no=20, teks="bazar", materi=_PERUBAHAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Bagaimana perubahan tokoh aku pada paragraf keempat?",
        opsi=(
            "Dari berani menjadi makin ragu-ragu.",
            "Dari malu-malu menjadi lebih berani.",
            "Dari gembira menjadi lesu kembali.",
            "Dari yakin menjadi ingin pulang.",
        ),
        kunci=(1,),
        bahas="Lihat paragraf 4: awalnya suara aku hampir tidak terdengar, lalu ia berani menawarkan dengan lantang.",
        bukti=("Awalnya suaraku hampir tidak terdengar. Lama-lama, aku berani menawarkan dengan lantang.",),
        pengecoh={
            0: "Urutannya terbalik.",
            2: "Mengambil rasa lesu dari paragraf 2.",
            3: "Mengambil perubahan dari paragraf 1 ke paragraf 2.",
        },
    ),
    Soal(
        no=21, teks="bazar", materi=_SIMPULAN, kelompok=_INFERENSIAL, bentuk="banyak",
        tanya="Apa saja yang dapat disimpulkan tentang Made? Pilih semua yang benar.",
        opsi=(
            "Made tidak mudah menyerah.",
            "Made ingin segera pulang.",
            "Made pandai mencari jalan keluar.",
            "Made mendapat resep dari gurunya.",
        ),
        kunci=(0, 2),
        bahas="Lihat paragraf 2 dan 3: aku yang mengajak pulang. Made menolak, lalu membuat cicipan dan tulisan.",
        bukti=("Made menggeleng.", "Ia memotong beberapa bakwan menjadi kecil-kecil."),
        pengecoh={
            1: "Menukar tokoh: yang mengajak pulang adalah aku.",
            3: "Mencampur rincian: resepnya dari Ayah, sedangkan guru hanya mampir.",
        },
    ),
    Soal(
        no=22, teks="garam", materi=_IKHTISAR, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Bagan mana yang sesuai dengan cara pembuatan garam pada bacaan?",
        opsi=(
            "Air dialirkan → butiran digaruk → air menguap → garam ditumpuk",
            "Air menguap → air dialirkan → butiran digaruk → garam ditumpuk",
            "Air dialirkan → air menguap → garam ditumpuk → butiran digaruk",
            "Air dialirkan → air menguap → butiran digaruk → garam ditumpuk",
        ),
        kunci=(3,),
        bahas="Ikuti paragraf 2 sampai 4: air dialirkan, menguap, butiran dikumpulkan dengan penggaruk, lalu ditumpuk.",
        bukti=("air laut dialirkan ke dalam petak.", "Petani mengumpulkan butiran itu dengan penggaruk kayu.",
               "Garam lalu ditumpuk agar sisa airnya menetes."),
        pengecoh={
            0: "Mengumpulkan butiran sebelum airnya menguap.",
            1: "Menguapkan air sebelum air dialirkan.",
            2: "Menumpuk garam sebelum butirannya dikumpulkan.",
        },
    ),
    Soal(
        no=23, teks="garam", materi=_SIMPULAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Apa ide pokok paragraf kelima?",
        opsi=(
            "Cuaca sangat memengaruhi pembuatan garam.",
            "Air hujan yang tawar dapat masuk ke dalam petak.",
            "Petani garam senang memandang langit setiap hari.",
            "Butiran garam terbentuk di dasar petak yang datar.",
        ),
        kunci=(0,),
        bahas="Lihat paragraf 5: kemarau membuat pekerjaan lancar, sedangkan hujan mengganggunya.",
        bukti=("Pekerjaan ini paling lancar pada musim kemarau.", "Saat hujan turun, air tawar masuk ke petak."),
        pengecoh={
            1: "Terlalu sempit: itu hanya satu akibat hujan.",
            2: "Mengartikan kalimat terakhir secara harfiah.",
            3: "Mengambil isi paragraf 3.",
        },
    ),
    Soal(
        no=24, teks="garam", materi=_KESESUAIAN, kelompok=_EVALUASI, bentuk="banyak",
        tanya="Pernyataan mana yang tepat tentang hubungan antarbagian bacaan? Pilih semua yang benar.",
        opsi=(
            "Paragraf 5 mendukung pendapat bahwa musim hujan cocok untuk membuat garam.",
            "Paragraf 2 sejalan dengan paragraf 1 karena memakai air laut sebagai bahan.",
            "Paragraf 4 bertentangan dengan paragraf 3 karena garamnya masih berupa air laut.",
            "Paragraf 3 mendukung paragraf 1 karena garam yang larut akhirnya tampak.",
        ),
        kunci=(1, 3),
        bahas="Paragraf 1 menyebut air laut dan garam yang tidak terlihat. Paragraf 2 memakai air itu, dan paragraf 3 "
              "memunculkan butiran putih.",
        bukti=("Bahan utamanya adalah air laut.", "air laut dialirkan ke dalam petak.",
               "Kemudian muncul butiran putih di dasar petak."),
        pengecoh={
            0: "Kebalikan dari isi paragraf 5.",
            2: "Tidak membaca bahwa di paragraf 4 garam sudah berupa butiran.",
        },
    ),
    Soal(
        no=25, teks="jam", materi=_BENDA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Pada kalimat \"Dulu, Kakek memakainya untuk memutar pegas jam\", benda apa yang dipakai Kakek?",
        opsi=("laci meja", "bandul jam", "kunci kecil", "bangku kayu"),
        kunci=(2,),
        bahas="Lihat paragraf 3: akhiran \"-nya\" menunjuk kunci kecil pada kalimat sebelumnya.",
        bukti=("Aku teringat kunci kecil di laci. Dulu, Kakek memakainya untuk memutar pegas jam setiap Minggu.",),
        pengecoh={
            0: "Mengambil kata benda terdekat, padahal laci hanya tempat menyimpan.",
            1: "Mengambil bagian jam dari paragraf lain.",
            3: "Mengambil benda dari paragraf 4.",
        },
    ),
    Soal(
        no=26, teks="jam", materi=_PERUBAHAN, kelompok=_INFERENSIAL, bentuk="bs",
        tanya="Tentukan benar atau salah setiap pernyataan tentang perubahan dalam cerita.",
        opsi=(
            "Rumah yang tadinya sunyi kembali diisi bunyi jam.",
            "Kakek yang tadinya murung menjadi gembira.",
            "Tangan Kakek yang tadinya gemetar menjadi kuat lagi.",
        ),
        kunci=(0, 1),
        bahas="Lihat paragraf 2, 4, dan 5: jam berbunyi lagi dan wajah Kakek cerah. Tidak ada cerita tangannya pulih.",
        bukti=("rumah terasa sunyi.", "Tik, tok, tik, tok!", "Wajah Kakek langsung cerah."),
        pengecoh={2: "Mengira semua keadaan membaik, padahal yang memutar jam adalah aku."},
    ),
    Soal(
        no=27, teks="jam", materi=_UNGKAPAN, kelompok=_INFERENSIAL, bentuk="pg",
        tanya="Apa makna \"Hatiku terasa hangat\" pada akhir cerita?",
        opsi=("badanku terasa panas", "aku merasa bahagia", "ruangan mulai panas", "aku merasa cemas"),
        kunci=(1,),
        bahas="Lihat paragraf 5: Kakek gembira dan mempercayakan tugas kepada aku, jadi aku merasa bahagia.",
        bukti=("\"Mulai sekarang, ini tugasmu,\" katanya.", "Hatiku terasa hangat."),
        pengecoh={
            0: "Mengartikan hangat sebagai suhu tubuh.",
            2: "Mengartikan hangat sebagai suhu ruangan.",
            3: "Tidak cocok dengan suasana akhir yang gembira.",
        },
    ),
    Soal(
        no=28, teks="mobilbaca", materi=_TERSURAT, kelompok=_TEKSTUAL, bentuk="banyak",
        tanya="Keterangan mana yang sesuai dengan pengumuman? Pilih semua yang benar.",
        opsi=(
            "Warga yang bukan anggota boleh membaca di tempat.",
            "Anggota boleh meminjam tiga buku sekaligus.",
            "Mendaftar menjadi anggota tidak dipungut biaya.",
            "Mobil Baca batal datang jika hujan deras.",
        ),
        kunci=(0, 2),
        bahas="Lihat paragraf 1 sampai 3: semua boleh membaca, pendaftaran gratis, paling banyak dua buku, dan saat "
              "hujan layanan pindah.",
        bukti=("Siapa saja boleh membaca di tempat.", "Tidak ada biaya pendaftaran."),
        pengecoh={
            1: "Salah jumlah: paling banyak dua buku.",
            3: "Mengira pindah tempat sama dengan batal.",
        },
    ),
    Soal(
        no=29, teks="mobilbaca", materi=_KEHIDUPAN, kelompok=_EVALUASI, bentuk="bs",
        tanya="Tentukan benar atau salah: apakah tindakan anak berikut sesuai dengan pengumuman?",
        opsi=(
            "Lani menaruh pembatas di halaman terakhir yang dibacanya.",
            "Wayan menempel sendiri halaman yang robek, lalu mengembalikan bukunya.",
            "Pada Rabu yang hujan deras, Nurul mengembalikan buku di dalam balai desa.",
        ),
        kunci=(0, 2),
        bahas="Lihat paragraf 1 dan 4: pakai pembatas, serahkan buku robek kepada petugas, dan saat hujan layanan ada "
              "di balai desa.",
        bukti=("layanan pindah ke dalam balai desa.", "gunakan pembatas.", "jangan diperbaiki sendiri."),
        pengecoh={1: "Mengira memperbaiki sendiri sudah termasuk menjaga buku."},
    ),
    Soal(
        no=30, teks="mobilbaca", materi=_KOSAKATA, kelompok=_TEKSTUAL, bentuk="pg",
        tanya="Apa arti \"pinjaman boleh diperpanjang\" pada paragraf ketiga?",
        opsi=(
            "halaman buku boleh ditambah",
            "jumlah buku yang dipinjam ditambah",
            "jam layanan mobil diperlama",
            "waktu meminjam buku ditambah",
        ),
        kunci=(3,),
        bahas="Lihat paragraf 3: buku yang belum selesai dibaca boleh dipinjam lebih lama.",
        bukti=("Jika belum selesai membaca, pinjaman boleh diperpanjang satu kali.",),
        pengecoh={
            0: "Mengartikan panjang sebagai tebal buku.",
            1: "Tertukar dengan batas jumlah buku.",
            2: "Tertukar dengan jam layanan di paragraf 1.",
        },
    ),
)
