"""Tryout TKA Bahasa Indonesia kelas 6, paket 3: 10 bacaan karangan sendiri dan 30 soal. Diperiksa agen AI, belum guru."""
from tka_bindo_soal import KELOMPOK, Soal, Teks

_TEKSTUAL, _INFERENSIAL, _EVALUASI = KELOMPOK
_KOSAKATA = "Arti kosakata umum dan khusus"
_BENDA = "Mengenali benda atau tokoh dari kata dalam teks"
_SUSUN = "Menyusun kembali isi teks (ikhtisar atau bagan)"
_TERTULIS = "Menemukan informasi yang tertulis"
_SIMPULAN = "Menyimpulkan ide pokok, amanat, tokoh, dan peristiwa"
_PERUBAHAN = "Menyimpulkan perubahan tokoh, benda, atau latar"
_UNGKAPAN = "Menjelaskan makna ungkapan"
_KESEHARIAN = "Menghubungkan isi teks dengan kehidupan sehari-hari"
_KESESUAIAN = "Menilai kesesuaian antarbagian teks"
_PERASAAN = "Menyimpulkan perasaan terhadap isi cerita"

TEKS = (
    Teks(
        "penyu", "informasi", "Penyu Bertelur di Pantai",
        (
            "Penyu hidup di laut. Namun, penyu betina bertelur di darat. Biasanya, ia naik ke pantai pada malam "
            "hari. Saat itu, pantai sepi dan udara sejuk. Tubuhnya berat, sehingga ia merayap pelan di atas pasir.",
            "Penyu mencari tempat yang tidak terkena air pasang. Di sana, ia menggali lubang dengan sirip "
            "belakangnya. Setelah lubang siap, ia bertelur. Jumlah telurnya bisa puluhan, bahkan lebih dari seratus "
            "butir. Bentuknya bulat seperti bola pingpong. Cangkangnya lentur, tidak keras seperti telur ayam.",
            "Selesai bertelur, penyu menimbun lubang itu dengan pasir. Lalu, ia kembali ke laut. Ia tidak menjaga "
            "telurnya. Pasir yang hangat membantu telur menetas. Sekitar dua bulan kemudian, anak penyu keluar dari "
            "sarang. Anak penyu disebut tukik.",
            "Tukik biasanya muncul pada malam hari. Mereka bergerak menuju arah yang paling terang. Di pantai alami, "
            "arah itu adalah laut. Permukaan laut memantulkan cahaya bulan dan bintang. Lampu di dekat pantai dapat "
            "membuat tukik salah arah. Karena itu, lampu di sekitar sarang penyu sebaiknya dimatikan.",
        ),
        "NOAA Fisheries, 'Green Turtle' (bersarang malam hari, telur menetas sekitar dua bulan) dan 'Loggerhead "
        "Turtle' (tukik menuju cakrawala paling terang, lampu pantai membingungkan); National Park Service, "
        "Everglades, 'Sea Turtles' (tukik umumnya keluar malam hari); SeaWorld, 'Sea Turtles: Reproduction' (telur "
        "bulat seperti bola pingpong, cangkang lunak).",
    ),
    Teks(
        "kunci", "fiksi", "Kunci Kelas yang Hilang",
        (
            "Minggu ini aku bertugas memegang kunci kelas. Bu Ratna menitipkannya kepadaku pada hari Senin. Kunci "
            "itu kecil dan berwarna perak. \"Jaga baik-baik, ya, Beni,\" pesannya. Aku mengangguk dengan bangga. "
            "Sejak itu, aku selalu datang paling awal.",
            "Pagi ini, aku merogoh saku tas. Kosong! Aku memeriksa saku celana. Tidak ada juga. Semua buku "
            "kukeluarkan dari tas, tetapi hasilnya sama. Teman-teman mulai berkumpul di depan pintu. Jantungku "
            "berdebar kencang. Tanganku terasa dingin.",
            "\"Coba ingat lagi. Kemarin kamu melakukan apa?\" tanya Tiur. Aku memejamkan mata. Kemarin aku mengunci "
            "pintu. Lalu, aku membantu Pak Darto menyiram tanaman. Tanganku sibuk memegang selang. Kunci itu kutaruh "
            "di dekat pot.",
            "Kami berlari ke taman. Aku berjongkok di samping deretan pot. Di bawah daun pakis, ada benda berkilat. "
            "Itu kunci kelas! Aku segera kembali dan membuka pintu. Teman-teman bersorak lega.",
            "Tidak lama kemudian, Bu Ratna datang. Aku menceritakan semuanya dengan jujur. Beliau tidak marah. "
            "Beliau memintaku lebih berhati-hati, lalu memberiku seutas tali. \"Kalungkan di lehermu,\" katanya. "
            "Sekarang, kunci itu selalu tergantung di leherku.",
        ),
    ),
    Teks(
        "es", "informasi", "Mengapa Es Batu Mengapung?",
        (
            "Coba masukkan es batu ke dalam segelas air. Es itu tidak tenggelam. Ia mengapung di permukaan. Padahal, "
            "es juga terbuat dari air. Mengapa bisa begitu?",
            "Air tersusun dari butiran yang sangat kecil. Butiran itu disebut molekul. Pada air cair, molekul terus "
            "bergerak dan bisa saling berdekatan. Ketika air membeku, molekul tersusun teratur. Susunan itu memiliki "
            "lebih banyak ruang kosong.",
            "Akibatnya, es memakan tempat lebih besar daripada air asalnya. Namun, beratnya tetap sama. Jadi, es "
            "lebih ringan daripada air yang volumenya sama. Itulah sebabnya es mengapung. Namun, hanya sebagian kecil es "
            "yang muncul di atas permukaan air.",
            "Sifat ini dapat dilihat di dapur. Botol berisi air penuh bisa menggembung di dalam pembeku. Botol kaca "
            "bahkan bisa pecah. Karena itu, jangan mengisi botol sampai penuh sebelum membekukannya.",
            "Sifat ini juga berguna di alam. Di daerah yang sangat dingin, danau membeku dari bagian atas. Lapisan "
            "es menjadi seperti selimut. Air di bawahnya tetap cair. Ikan pun bisa bertahan hidup.",
        ),
        "USGS Water Science School, 'Water Density' (es kurang padat daripada air); Iowa DNR, 'Why don't fish freeze "
        "in the winter?' (es terbentuk di permukaan lebih dulu, ikan bertahan di bawahnya).",
    ),
    Teks(
        "nasigoreng", "fiksi", "Nasi Goreng untuk Ibu",
        (
            "Hari Sabtu, Ibu bekerja sampai sore. Aku ingin memasak untuknya. \"Ayah, ajari aku membuat nasi "
            "goreng,\" pintaku. Ayah tersenyum. Ia mengikatkan kain lebar di pinggangku. Sekarang, bajuku aman dari "
            "cipratan minyak.",
            "Mula-mula, aku mengupas bawang merah. Mataku terasa perih. Ayah menunjukkan cara memegang pisau dengan "
            "aman. Lalu, ia memanaskan wajan. \"Tumis bawang sampai harum,\" katanya. Aku mengaduknya dengan "
            "hati-hati. Sebentar saja, dapur sudah wangi.",
            "Setelah itu, nasi kumasukkan terlalu cepat. Sebagian butirannya berhamburan keluar wajan. Aku juga "
            "menuang garam terlalu banyak. Saat kucicipi, rasanya asin sekali. Bahuku langsung lemas. Aku hampir "
            "angkat tangan. \"Ayah saja yang memasak,\" kataku.",
            "Ayah menggeleng. \"Masakan ini masih bisa diperbaiki,\" katanya. Ia menyuruhku menambahkan sepiring "
            "nasi dan irisan tomat. Aku mengaduk lagi pelan-pelan. Kali ini tidak ada nasi yang tumpah. Rasanya pun "
            "pas.",
            "Sore itu, Ibu makan dengan lahap. \"Enak sekali! Siapa yang memasak?\" tanya Ibu. Aku menunjuk diriku "
            "sendiri. Ibu memelukku erat, lalu menambah nasinya lagi. Ayah mengedipkan mata. Dadaku terasa hangat.",
        ),
    ),
    Teks(
        "subak", "informasi", "Subak, Pengatur Air Sawah di Bali",
        (
            "Di Bali, banyak sawah berada di lereng. Sawah itu dibuat bertingkat-tingkat. Dari jauh, sawah itu "
            "tampak seperti anak tangga raksasa. Setiap petak padi memerlukan air. Lalu, bagaimana air dibagi? "
            "Petani Bali memiliki cara yang disebut subak.",
            "Subak adalah perkumpulan petani yang mengatur pengairan. Anggotanya memakai air dari sumber yang sama. "
            "Contohnya sungai atau mata air. Pemimpinnya disebut pekaseh. Para anggota bermusyawarah untuk membuat "
            "aturan. Air dialirkan melalui saluran dan terowongan. Setiap petani mendapat bagian secara adil.",
            "Subak juga mengatur jadwal tanam. Petani dalam satu wilayah menanam pada waktu yang hampir bersamaan. "
            "Cara ini membantu mengurangi serangan hama, seperti tikus dan wereng. Jika saluran rusak, para anggota "
            "memperbaikinya bersama-sama.",
            "Bagi petani Bali, air adalah anugerah. Karena itu, subak memiliki pura dan upacara. Mereka menjaga "
            "hubungan baik dengan Tuhan, sesama manusia, dan alam. Pandangan hidup ini disebut Tri Hita Karana. Cara "
            "hidup itu diwariskan turun-temurun. UNESCO mengakui subak sebagai bagian dari warisan dunia.",
        ),
        "UNESCO World Heritage, Cultural Landscape of Bali Province: the Subak System (pekaseh, Tri Hita Karana).",
    ),
    Teks(
        "mangga", "puisi", "Pohon Mangga di Halaman Sekolah",
        (
            "Kau berdiri di sudut halaman\nsejak aku kelas satu.\nDulu batangmu muat dalam pelukanku,\n"
            "kini dua tanganku tak lagi bertemu.",
            "Saat matahari garang di kepala,\nkau bentangkan payung hijau.\nKami duduk berbagi cerita,\n"
            "angin singgah, hati pun sejuk.",
            "Pada musim yang manis,\nkau gantungkan lampu-lampu kecil kekuningan.\nKami menunggu dengan sabar,\n"
            "tak melempar, tak mematahkan dahan.",
            "Tahun depan aku pergi\ndengan tas dan seragam baru.\nJagalah teduhmu, sahabat yang diam,\n"
            "untuk adik-adik sesudahku.",
        ),
    ),
    Teks(
        "hemat", "informasi", "Cara Menghemat Air di Rumah",
        (
            "Air bersih tidak boleh dibuang percuma. Kita bisa berhemat mulai dari rumah. Caranya mudah. Semua "
            "anggota keluarga dapat melakukannya. Tidak perlu alat yang mahal.",
            "Pertama, hemat air saat menyikat gigi. Isi satu gelas dengan air untuk berkumur. Basahi sikat, lalu "
            "tutup keran. Sikatlah gigi sampai bersih. Buka keran lagi hanya untuk membilas sikat. Dengan cara ini, "
            "air tidak mengalir sia-sia.",
            "Kedua, jangan buang air cucian beras. Tampung air itu di dalam ember. Gunakan untuk menyiram tanaman. "
            "Siramlah tanaman pada pagi atau sore hari. Saat udara tidak terlalu panas, air tidak cepat menguap.",
            "Ketiga, periksa kebocoran jika rumahmu memakai meteran air. Matikan semua keran. Pastikan tidak ada "
            "yang sedang memakai air. Lalu, lihat angka pada meteran. Jika angkanya masih bergerak, mungkin ada pipa "
            "yang bocor. Segera beri tahu orang tua agar bisa diperbaiki.",
            "Terakhir, cucilah piring dengan hemat. Buang dulu sisa makanan. Jangan biarkan keran mengalir selama "
            "menyabuni piring. Bilas semua piring sekaligus. Kebiasaan kecil ini besar manfaatnya jika dilakukan "
            "setiap hari.",
        ),
        "US EPA WaterSense, anjuran hemat air di rumah (tutup keran, waktu menyiram, cek kebocoran lewat meteran).",
    ),
    Teks(
        "kurakura", "fiksi", "Kura-Kura Penjaga Kolam",
        (
            "Di tepi hutan, ada sebuah kolam yang jernih. Kiko, kura-kura tua, tinggal di sana. Setiap pagi, ia "
            "memeriksa tepi kolam. Jalannya lambat, tetapi matanya teliti. Loli, si katak, sering menertawakannya. "
            "\"Untuk apa berkeliling selambat itu?\" ejeknya.",
            "Suatu hari, angin kencang bertiup. Banyak daun jatuh ke dalam kolam. Daun itu menumpuk dan membusuk. "
            "Air menjadi keruh dan berbau. Ikan-ikan mulai sulit bernapas. Bunga teratai pun layu. Loli panik. "
            "\"Kita pindah saja!\" serunya.",
            "Kiko tidak ikut panik. Ia menggigit sehelai daun. Pelan-pelan, ia menyeretnya ke darat. Lalu, ia "
            "kembali mengambil daun yang lain. Loli hanya melihat dari atas batu. \"Percuma! Daunnya terlalu "
            "banyak,\" kata katak itu.",
            "Sampai sore, Kiko belum berhenti. Lama-lama, Loli merasa malu. Ia melompat ke air dan ikut membantu. "
            "Ikan-ikan pun mendorong daun ke tepi. Tiga hari kemudian, kolam kembali jernih.",
            "\"Maafkan aku, Kiko,\" kata Loli. \"Kerjamu pelan, tetapi tidak pernah berhenti.\" Kiko hanya "
            "tersenyum. Sejak itu, Loli tidak pernah mengejek Kiko lagi.",
        ),
    ),
    Teks(
        "batik", "informasi", "Batik dan Canting",
        (
            "Batik adalah kain bergambar yang dibuat dengan cara khusus. Kain ini banyak dipakai orang Indonesia. "
            "Banyak daerah mempunyai corak sendiri. Pada batik tulis, gambar dikerjakan dengan tangan. Alat utamanya "
            "bernama canting.",
            "Canting berukuran kecil. Gagangnya biasanya dari bambu atau kayu. Perajin memegangnya seperti memegang "
            "pena. Di ujung gagang ada wadah dari tembaga. Wadah itu diisi lilin panas yang disebut malam. Malam "
            "mengalir keluar melalui cucuk, yaitu saluran kecil seperti paruh.",
            "Mula-mula, perajin menggambar pola pada kain. Kemudian, ia menorehkan malam mengikuti pola itu. "
            "Sesekali, ia meniup ujung cucuk agar malam mengalir lancar. Setelah itu, kain dicelup ke dalam pewarna. "
            "Bagian yang tertutup malam tidak terkena warna. Terakhir, kain direbus agar malam terlepas. Gambarnya "
            "pun terlihat.",
            "Membuat batik tulis memerlukan waktu lama. Perajin harus teliti dan sabar. Tetesan malam di tempat yang "
            "salah sulit dihilangkan. Pada tahun 2009, UNESCO mengakui batik Indonesia sebagai warisan budaya "
            "takbenda. Kita dapat ikut menjaganya. Kenali cara pembuatannya dan pakailah dengan bangga.",
        ),
        "UNESCO Intangible Cultural Heritage, Indonesian Batik (2009); uraian umum alat canting dan proses batik "
        "tulis.",
    ),
    Teks(
        "perpustakaan", "fiksi", "Buku di Perpustakaan Tua",
        (
            "Perpustakaan di ujung desaku sudah tua. Jarang ada orang datang ke sana. Lantainya berdebu dan "
            "jendelanya buram. Sore itu, aku berteduh di dalamnya karena hujan. Di rak paling bawah, sebuah buku "
            "bersinar redup.",
            "Kubuka buku itu. Halamannya hampir kosong. Hanya tersisa beberapa huruf yang pudar. Tiba-tiba, seekor "
            "rusa kecil muncul dari gambar. \"Tolong,\" bisiknya. \"Cerita kami memudar karena tidak pernah "
            "dibaca.\" Aku terpaku. Mulutku menganga dan kakiku tidak bisa digerakkan.",
            "Kemudian, aku duduk di lantai dan mulai membaca. Mula-mula, suaraku bergetar. Satu kalimat muncul, lalu "
            "satu lagi. Pohon-pohon mulai tergambar. Sungai biru mengalir di halaman itu. Rusa kecil melompat gembira.",
            "Namun, bukunya tebal sekali. Aku tidak mungkin selesai sendirian. Besoknya, aku mengajak tiga teman. "
            "Awalnya, mereka tidak percaya ceritaku. Kami membaca bergantian setiap sore. Seminggu kemudian, semua "
            "halaman penuh kembali.",
            "Sekarang, perpustakaan itu tidak sepi lagi. Pintunya sering berderit karena anak-anak keluar masuk. "
            "Kadang-kadang, aku melihat rusa kecil mengedipkan mata dari sampul buku.",
        ),
    ),
)

SOAL = (
    Soal(1, "penyu", _TERTULIS, _TEKSTUAL, "banyak",
         "Manakah keterangan tentang telur penyu yang sesuai dengan bacaan? Pilih semua yang benar.",
         ("Bentuknya bulat seperti bola pingpong.", "Cangkangnya keras seperti telur ayam.",
          "Jumlahnya bisa lebih dari seratus butir.", "Telurnya menetas sesudah dua hari."),
         (0, 2),
         "Lihat paragraf 2 dan 3: perhatikan bentuk, cangkang, jumlah, dan lama menetas.",
         ("bahkan lebih dari seratus butir", "Bentuknya bulat seperti bola pingpong."),
         {1: "Terbalik: cangkangnya tidak keras seperti telur ayam.",
          3: "Salah baca waktu: telur menetas sekitar dua bulan kemudian."}),
    Soal(2, "penyu", _SUSUN, _TEKSTUAL, "pg",
         "Urutan kegiatan penyu betina yang sesuai dengan bacaan adalah …",
         ("Naik ke pantai → bertelur → menggali lubang → kembali ke laut",
          "Naik ke pantai → menggali lubang → menimbun pasir → bertelur",
          "Naik ke pantai → menggali lubang → bertelur → menimbun pasir",
          "Naik ke pantai → bertelur → menimbun pasir → menggali lubang"),
         (2,),
         "Lihat paragraf 2 dan 3: lubang digali dulu, lalu diisi telur, kemudian ditimbun.",
         ("Setelah lubang siap, ia bertelur.", "Selesai bertelur, penyu menimbun lubang itu dengan pasir."),
         {0: "Menukar urutan: lubang harus digali sebelum bertelur.",
          1: "Menukar urutan: pasir ditimbun setelah telur ada di lubang.",
          3: "Menaruh kegiatan menggali di akhir."}),
    Soal(3, "penyu", _SIMPULAN, _INFERENSIAL, "pg",
         "Ide pokok paragraf keempat adalah …",
         ("Tukik mencari jalan menuju laut dengan bantuan cahaya.",
          "Bulan dan bintang bersinar terang di atas laut.",
          "Pantai perlu diterangi lampu agar tukik selamat.",
          "Penyu betina memilih pantai yang sepi untuk bertelur."),
         (0,),
         "Lihat paragraf 4: seluruh kalimatnya membahas tukik, cahaya, dan arah menuju laut.",
         ("Mereka bergerak menuju arah yang paling terang.", "Lampu di dekat pantai dapat membuat tukik salah arah."),
         {1: "Hanya mengambil satu rincian, bukan pokok seluruh paragraf.",
          2: "Terbalik: lampu justru membuat tukik salah arah.",
          3: "Mengambil isi paragraf lain."}),
    Soal(4, "kunci", _TERTULIS, _TEKSTUAL, "pg",
         "Di mana Beni menemukan kunci kelas?",
         ("Di dalam saku tasnya.", "Di dalam saku celananya.", "Di depan pintu kelas.", "Di bawah daun pakis."),
         (3,),
         "Lihat paragraf 4: benda berkilat di bawah daun pakis adalah kunci kelas.",
         ("Di bawah daun pakis, ada benda berkilat. Itu kunci kelas!",),
         {0: "Itu tempat pertama yang dicari, tetapi kosong.",
          1: "Saku celana sudah diperiksa dan tidak ada.",
          2: "Di depan pintu adalah tempat teman-teman berkumpul."}),
    Soal(5, "kunci", _PERUBAHAN, _INFERENSIAL, "pg",
         "Perubahan apa yang terjadi pada Beni setelah peristiwa itu?",
         ("Ia tidak lagi datang paling awal ke sekolah.",
          "Ia menyimpan kunci dengan cara yang lebih aman.",
          "Ia tidak mau lagi membantu Pak Darto menyiram.",
          "Ia menyerahkan tugas memegang kunci kepada Tiur."),
         (1,),
         "Lihat paragraf 5: kunci sekarang dikalungkan di leher, bukan ditaruh di sembarang tempat.",
         ("Sekarang, kunci itu selalu tergantung di leherku.",),
         {0: "Tidak ada di cerita; datang paling awal justru disebut sebagai kebiasaannya.",
          2: "Menyalahkan kegiatan menyiram, padahal cerita tidak menyebut ia berhenti membantu.",
          3: "Menukar tokoh: Tiur hanya membantu mengingat."}),
    Soal(6, "kunci", _PERASAAN, _EVALUASI, "pg",
         "Bagaimana perasaan Beni ketika teman-teman berkumpul di depan pintu?",
         ("Cemas karena pintu kelas belum bisa dibuka.",
          "Marah karena teman-temannya datang terlalu cepat.",
          "Bangga karena ia dipercaya memegang kunci.",
          "Bosan karena harus menunggu Bu Ratna datang."),
         (0,),
         "Lihat paragraf 2: kuncinya tidak ada, jantungnya berdebar kencang, dan tangannya dingin.",
         ("Jantungku berdebar kencang. Tanganku terasa dingin.",),
         {1: "Cerita tidak menunjukkan Beni marah kepada temannya.",
          2: "Itu perasaannya saat baru menerima kunci, di paragraf 1.",
          3: "Beni sibuk mencari kunci, bukan menunggu Bu Ratna."}),
    Soal(7, "es", _KOSAKATA, _TEKSTUAL, "pg",
         "Arti kata \"volume\" dalam \"air yang volumenya sama\" pada paragraf 3 adalah …",
         ("keras atau lemahnya bunyi yang terdengar", "berat suatu benda saat ditimbang",
          "urutan buku dalam satu seri bacaan", "besarnya ruang yang ditempati benda"),
         (3,),
         "Lihat paragraf 3: yang dibandingkan adalah tempat yang dipakai es dan air.",
         ("es memakan tempat lebih besar daripada air asalnya", "air yang volumenya sama"),
         {0: "Arti volume untuk suara, tidak cocok di sini.",
          1: "Mencampur volume dengan berat; bacaan membedakan keduanya.",
          2: "Arti volume untuk buku, tidak cocok di sini."}),
    Soal(8, "es", _SIMPULAN, _INFERENSIAL, "pg",
         "Gagasan utama bacaan tersebut adalah …",
         ("Botol yang penuh berisi air bisa pecah di dalam pembeku.",
          "Ikan dapat bertahan hidup di danau yang permukaannya beku.",
          "Es mengapung karena susunan molekulnya lebih renggang.",
          "Air yang membeku menjadi lebih berat daripada air asalnya."),
         (2,),
         "Lihat judul serta paragraf 2 dan 3: bacaan menjelaskan mengapa es mengapung.",
         ("Susunan itu memiliki lebih banyak ruang kosong.", "Itulah sebabnya es mengapung."),
         {0: "Terlalu sempit: hanya contoh di paragraf 4.",
          1: "Terlalu sempit: hanya akibat di paragraf 5.",
          3: "Melewatkan kalimat bahwa beratnya tetap sama."}),
    Soal(9, "es", _KESEHARIAN, _EVALUASI, "banyak",
         "Kejadian mana yang disebabkan air memakan tempat lebih besar setelah membeku? Pilih semua yang benar.",
         ("Es krim meleleh saat dibawa berjalan pada siang hari.",
          "Permukaan es di cetakan lebih tinggi daripada airnya tadi.",
          "Baju yang basah menjadi kering setelah dijemur.",
          "Plastik es lilin yang terisi penuh menggembung saat beku."),
         (1, 3),
         "Lihat paragraf 3 dan 4: setelah beku, es memakan tempat lebih besar, jadi permukaannya naik dan wadahnya menggembung.",
         ("es memakan tempat lebih besar daripada air asalnya", "bisa menggembung di dalam pembeku"),
         {0: "Itu es mencair karena panas, bukan air membeku.",
          2: "Itu air menguap, tidak ada yang membeku."}),
    Soal(10, "nasigoreng", _BENDA, _TEKSTUAL, "pg",
         "\"Kain lebar\" yang diikatkan Ayah di pinggang \"aku\" adalah …",
         ("serbet", "celemek", "taplak", "selimut"),
         (1,),
         "Lihat paragraf 1: kain itu diikat di pinggang agar baju tidak terkena minyak.",
         ("Ia mengikatkan kain lebar di pinggangku.", "bajuku aman dari cipratan minyak"),
         {0: "Serbet dipakai untuk mengelap, bukan diikat untuk melindungi baju.",
          2: "Taplak adalah penutup meja.",
          3: "Selimut dipakai saat tidur."}),
    Soal(11, "nasigoreng", _UNGKAPAN, _INFERENSIAL, "pg",
         "Arti ungkapan \"angkat tangan\" pada paragraf 3 adalah …",
         ("menyerah karena merasa tidak mampu", "mengacungkan tangan untuk bertanya",
          "mengangkat wajan dari atas kompor", "menolak memakan masakan yang asin"),
         (0,),
         "Lihat paragraf 3: setelah salah dua kali, \"aku\" meminta Ayah saja yang memasak.",
         ("Aku hampir angkat tangan. \"Ayah saja yang memasak,\" kataku.",),
         {1: "Arti harfiah seperti di kelas, tidak cocok dengan kalimat sesudahnya.",
          2: "Menebak dari suasana dapur; tidak ada wajan yang diangkat.",
          3: "Terpengaruh kata asin, padahal yang dibicarakan berhenti memasak."}),
    Soal(12, "nasigoreng", _SIMPULAN, _INFERENSIAL, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang tokoh dan peristiwa dalam cerita.",
         ("\"Aku\" memasak untuk menyambut Ayah pulang kerja.",
          "Ayah membimbing \"aku\" dengan sabar.",
          "\"Aku\" sempat keliru, lalu berhasil memperbaiki masakannya."),
         (1, 2),
         "Lihat paragraf 1, 3, dan 4: masakan itu untuk Ibu, dan Ayah membantu memperbaikinya.",
         ("Aku ingin memasak untuknya.", "\"Masakan ini masih bisa diperbaiki,\" katanya.", "Rasanya pun pas."),
         {0: "Menukar tokoh: yang bekerja dan disuguhi masakan adalah Ibu."}),
    Soal(13, "subak", _KOSAKATA, _TEKSTUAL, "pg",
         "Arti kata \"hama\" pada paragraf 3 adalah …",
         ("rumput liar di pematang sawah", "penyakit yang diderita para petani",
          "makhluk pengganggu yang merusak tanaman", "lumpur yang menyumbat saluran air"),
         (2,),
         "Lihat paragraf 3: tikus dan wereng disebut sebagai contoh hama di sawah.",
         ("membantu mengurangi serangan hama, seperti tikus dan wereng",),
         {0: "Rumput liar bukan contohnya; bacaan menyebut tikus dan wereng.",
          1: "Menganggap yang diserang adalah petani.",
          3: "Mencampur dengan kalimat tentang saluran rusak."}),
    Soal(14, "subak", _KESESUAIAN, _EVALUASI, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang hubungan antarbagian bacaan.",
         ("Kerja sama di paragraf 3 sejalan dengan musyawarah di paragraf 2.",
          "Jadwal tanam di paragraf 3 menunjukkan petani boleh menanam sesukanya.",
          "Paragraf 4 memberi alasan mengapa subak memiliki pura dan upacara."),
         (0, 2),
         "Lihat paragraf 2 sampai 4: anggota memutuskan dan bekerja bersama, dan air dipandang sebagai anugerah.",
         ("Para anggota bermusyawarah untuk membuat aturan.", "para anggota memperbaikinya bersama-sama",
          "air adalah anugerah. Karena itu, subak memiliki pura dan upacara."),
         {1: "Terbalik: petani menanam pada waktu yang hampir bersamaan."}),
    Soal(15, "subak", _SIMPULAN, _INFERENSIAL, "pg",
         "Kesimpulan yang paling tepat tentang subak adalah …",
         ("Subak adalah nama saluran dan terowongan air di sawah.",
          "Subak mengatur air lewat kerja sama para petani.",
          "Subak dibuat terutama untuk membasmi tikus dan wereng.",
          "Subak adalah upacara yang diadakan petani di dalam pura."),
         (1,),
         "Lihat paragraf 2: subak adalah perkumpulan petani yang mengatur pengairan bersama.",
         ("Subak adalah perkumpulan petani yang mengatur pengairan.",),
         {0: "Terlalu sempit: saluran hanya sarana, subak adalah perkumpulan.",
          2: "Mengira manfaat sampingan jadwal tanam sebagai tujuan utama subak.",
          3: "Terlalu sempit: upacara hanya salah satu kegiatan di paragraf 4."}),
    Soal(16, "mangga", _UNGKAPAN, _INFERENSIAL, "pg",
         "Arti ungkapan \"payung hijau\" pada bait kedua adalah …",
         ("payung hijau milik siswa yang dibawa ke sekolah", "atap sekolah yang baru saja dicat hijau",
          "rumput yang menutupi seluruh halaman", "daun pohon yang rimbun dan meneduhi"),
         (3,),
         "Lihat bait 2: saat panas terik, pohon itu melindungi anak-anak yang duduk di bawahnya.",
         ("Saat matahari garang di kepala, kau bentangkan payung hijau.",),
         {0: "Arti harfiah; yang membentangkan payung adalah pohon.",
          1: "Puisi berbicara kepada pohon, bukan tentang atap.",
          2: "Rumput ada di bawah, tidak dapat menaungi dari matahari."}),
    Soal(17, "mangga", _BENDA, _TEKSTUAL, "pg",
         "Benda yang disebut \"lampu-lampu kecil kekuningan\" pada bait ketiga adalah …",
         ("buah mangga yang mulai masak", "lampu hias untuk acara sekolah",
          "bunga matahari di dekat pagar", "daun kering yang siap berguguran"),
         (0,),
         "Lihat bait 3: benda itu digantung pohon pada musim yang manis dan ditunggu anak-anak.",
         ("kau gantungkan lampu-lampu kecil kekuningan", "tak melempar, tak mematahkan dahan"),
         {1: "Arti harfiah kata lampu.",
          2: "Bunga matahari tidak digantung oleh pohon mangga.",
          3: "Daun kering tidak ditunggu pada musim yang manis."}),
    Soal(18, "mangga", _PERASAAN, _EVALUASI, "banyak",
         "Perasaan atau sikap mana yang sesuai dengan puisi tersebut? Pilih semua yang benar.",
         ("Sayang kepada pohon yang menemani sejak kelas satu.",
          "Nyaman saat berteduh dan bercerita bersama teman.",
          "Kesal karena buah mangga terlalu lama masak.",
          "Berharap adik kelas tetap dapat berteduh di sana."),
         (0, 1, 3),
         "Lihat bait 1, 2, dan 4. Pada bait 3, anak-anak justru menunggu dengan sabar.",
         ("sejak aku kelas satu", "angin singgah, hati pun sejuk", "Kami menunggu dengan sabar",
          "untuk adik-adik sesudahku"),
         {2: "Terbalik: puisi menyebut mereka menunggu dengan sabar."}),
    Soal(19, "hemat", _SUSUN, _TEKSTUAL, "pg",
         "Urutan cara memeriksa kebocoran menurut bacaan adalah …",
         ("Lihat meteran → matikan semua keran → beri tahu orang tua",
          "Beri tahu orang tua → matikan semua keran → lihat meteran",
          "Matikan semua keran → beri tahu orang tua → lihat meteran",
          "Matikan semua keran → lihat meteran → beri tahu orang tua"),
         (3,),
         "Lihat paragraf 4: keran dimatikan, meteran dilihat, baru orang tua diberi tahu.",
         ("Matikan semua keran.", "lihat angka pada meteran", "Segera beri tahu orang tua"),
         {0: "Meteran dilihat saat keran masih mungkin menyala.",
          1: "Memberi tahu sebelum memeriksa.",
          2: "Menukar dua langkah terakhir."}),
    Soal(20, "hemat", _TERTULIS, _TEKSTUAL, "bs",
         "Tentukan benar atau salah setiap pernyataan berdasarkan bacaan.",
         ("Air cucian beras dapat dipakai untuk menyiram tanaman.",
          "Keran dibuka lagi untuk membilas sikat gigi.",
          "Tanaman sebaiknya disiram saat udara sedang sangat panas."),
         (0, 1),
         "Lihat paragraf 2 dan 3: tanaman disiram pada pagi atau sore hari.",
         ("Gunakan untuk menyiram tanaman.", "Buka keran lagi hanya untuk membilas sikat.",
          "Siramlah tanaman pada pagi atau sore hari."),
         {2: "Terbalik: saat panas, air cepat menguap."}),
    Soal(21, "hemat", _KESEHARIAN, _EVALUASI, "banyak",
         "Perilaku mana yang sesuai dengan saran dalam bacaan? Pilih semua yang benar.",
         ("Sinta menutup keran selagi menyabuni piring kotor.",
          "Bayu menyikat gigi sambil membiarkan keran mengalir.",
          "Lusi menyiram bunga sore hari dengan air cucian beras.",
          "Joko segera melapor kepada ibunya saat ada pipa bocor."),
         (0, 2, 3),
         "Lihat paragraf 2 sampai 5: keran ditutup saat tidak dipakai, air ditampung, dan kebocoran dilaporkan.",
         ("Basahi sikat, lalu tutup keran.", "Gunakan untuk menyiram tanaman.", "Segera beri tahu orang tua",
          "Jangan biarkan keran mengalir selama menyabuni piring."),
         {1: "Bertentangan dengan paragraf 2: keran harus ditutup saat menyikat gigi."}),
    Soal(22, "kurakura", _TERTULIS, _TEKSTUAL, "banyak",
         "Apa akibat daun yang membusuk di kolam? Pilih semua yang benar.",
         ("Tepi kolam menjadi longsor.", "Air menjadi keruh dan berbau.",
          "Ikan-ikan mulai sulit bernapas.", "Kiko tidak bisa lagi berjalan."),
         (1, 2),
         "Lihat paragraf 2: air menjadi keruh dan ikan sulit bernapas.",
         ("Air menjadi keruh dan berbau. Ikan-ikan mulai sulit bernapas.",),
         {0: "Tidak ada tanah longsor dalam cerita.",
          3: "Terpengaruh gerak Kiko yang lambat; ia tetap bisa berjalan."}),
    Soal(23, "kurakura", _PERUBAHAN, _INFERENSIAL, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang perubahan dalam cerita.",
         ("Kiko yang mula-mula tenang berubah menjadi panik.",
          "Loli yang semula hanya melihat akhirnya ikut bekerja.",
          "Kolam yang keruh tetap kotor sampai cerita berakhir."),
         (1,),
         "Lihat paragraf 3 dan 4: Kiko tetap tenang, Loli ikut membantu, dan kolam kembali jernih.",
         ("Kiko tidak ikut panik.", "Ia melompat ke air dan ikut membantu.", "kolam kembali jernih"),
         {0: "Menukar tokoh: yang panik adalah Loli.",
          2: "Melewatkan akhir cerita: kolam kembali jernih."}),
    Soal(24, "kurakura", _SIMPULAN, _INFERENSIAL, "pg",
         "Amanat yang paling sesuai dengan cerita tersebut adalah …",
         ("Segeralah pindah jika tempat tinggalmu menjadi kotor.",
          "Perkataan hewan yang lebih tua sebaiknya diturut.",
          "Usaha yang tekun dapat membantu menyelesaikan masalah.",
          "Pekerjaan berat sebaiknya diserahkan kepada yang paling tua."),
         (2,),
         "Lihat paragraf 4 dan 5: Kiko terus bekerja sampai teman-temannya ikut dan kolam bersih.",
         ("Sampai sore, Kiko belum berhenti.", "Kerjamu pelan, tetapi tidak pernah berhenti."),
         {0: "Itu usul Loli saat panik, bukan pelajaran cerita.",
          1: "Melihat Kiko yang tua, padahal ia tidak menyuruh siapa pun menurutinya.",
          3: "Mengira Kiko diberi tugas karena tua; kolam bersih berkat kerja bersama."}),
    Soal(25, "batik", _BENDA, _TEKSTUAL, "pg",
         "Yang dimaksud dengan \"malam\" dalam bacaan tersebut adalah …",
         ("waktu sesudah matahari terbenam", "lilin panas penutup bagian kain",
          "pewarna untuk mencelup seluruh kain", "kain polos yang belum diberi pola"),
         (1,),
         "Lihat paragraf 2: lilin panas di dalam wadah canting disebut malam.",
         ("Wadah itu diisi lilin panas yang disebut malam.",),
         {0: "Arti yang umum, tetapi tidak cocok dengan isi wadah canting.",
          2: "Mencampur dengan pewarna di paragraf 3.",
          3: "Menganggap malam sebagai kain yang digambari."}),
    Soal(26, "batik", _SUSUN, _TEKSTUAL, "pg",
         "Urutan pembuatan batik tulis yang sesuai dengan bacaan adalah …",
         ("Menggambar pola → menorehkan malam → mencelup kain → merebus kain",
          "Menggambar pola → mencelup kain → menorehkan malam → merebus kain",
          "Menorehkan malam → menggambar pola → mencelup kain → merebus kain",
          "Menggambar pola → menorehkan malam → merebus kain → mencelup kain"),
         (0,),
         "Lihat paragraf 3: perhatikan kata mula-mula, kemudian, setelah itu, dan terakhir.",
         ("Mula-mula, perajin menggambar pola pada kain.", "Terakhir, kain direbus agar malam terlepas."),
         {1: "Kain dicelup sebelum ada malam, sehingga pola tidak terlindung.",
          2: "Malam ditorehkan sebelum ada pola.",
          3: "Malam dilepas sebelum kain diberi warna."}),
    Soal(27, "batik", _KESESUAIAN, _EVALUASI, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang hubungan antarbagian bacaan.",
         ("Paragraf 2 menjelaskan cara membuat canting dari bambu dan tembaga.",
          "Paragraf 3 menunjukkan bahwa malam dipakai untuk memberi warna pada kain.",
          "Banyaknya tahapan di paragraf 3 membantu menjelaskan mengapa membatik butuh waktu lama."),
         (2,),
         "Lihat paragraf 2 sampai 4: paragraf 2 menjelaskan bagian canting, bukan cara membuatnya; malam menahan "
         "warna; dan tahapnya banyak.",
         ("Gagangnya biasanya dari bambu atau kayu.", "Bagian yang tertutup malam tidak terkena warna.",
          "Membuat batik tulis memerlukan waktu lama."),
         {0: "Menyamakan uraian bagian canting dengan cara membuatnya.",
          1: "Tertukar antara malam dan pewarna."}),
    Soal(28, "perpustakaan", _UNGKAPAN, _INFERENSIAL, "pg",
         "Arti kata \"terpaku\" dalam kalimat \"Aku terpaku\" pada paragraf 2 adalah …",
         ("terluka karena menginjak paku", "mengantuk karena terlalu lama membaca",
          "diam tidak bergerak karena sangat heran", "gembira karena mendapat teman bermain"),
         (2,),
         "Lihat paragraf 2: sesudah rusa muncul, mulutnya menganga dan kakinya tidak bisa digerakkan.",
         ("Aku terpaku. Mulutku menganga dan kakiku tidak bisa digerakkan.",),
         {0: "Arti harfiah dari kata paku.",
          1: "Saat itu \"aku\" belum membaca dan tidak mengantuk.",
          3: "Tidak cocok dengan mulut menganga dan kaki yang kaku."}),
    Soal(29, "perpustakaan", _PERUBAHAN, _INFERENSIAL, "banyak",
         "Perubahan apa yang terjadi dari awal sampai akhir cerita? Pilih semua yang benar.",
         ("Halaman buku yang hampir kosong menjadi penuh.",
          "Perpustakaan yang ramai menjadi jarang dikunjungi.",
          "Rusa kecil yang semula gembira menjadi memudar.",
          "Perpustakaan yang sepi menjadi sering didatangi."),
         (0, 3),
         "Bandingkan paragraf 1 dan 2 dengan paragraf 4 dan 5.",
         ("Halamannya hampir kosong.", "semua halaman penuh kembali", "perpustakaan itu tidak sepi lagi"),
         {1: "Urutan perubahannya terbalik.",
          2: "Terbalik: rusa meminta tolong, lalu melompat gembira."}),
    Soal(30, "perpustakaan", _PERASAAN, _EVALUASI, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang perasaan tokoh.",
         ("Rusa kecil cemas karena cerita di bukunya memudar.",
          "\"Aku\" kesal karena teman-temannya ikut membaca buku itu.",
          "Rusa kecil senang ketika ceritanya mulai muncul lagi."),
         (0, 2),
         "Lihat paragraf 2 sampai 4: rusa meminta tolong, lalu melompat gembira. \"Aku\" sendiri yang mengajak teman.",
         ("\"Tolong,\" bisiknya.", "Rusa kecil melompat gembira.", "aku mengajak tiga teman"),
         {1: "Terbalik: \"aku\" yang mengajak teman-temannya."}),
)
