"""Tryout TKA Bahasa Indonesia kelas 6, paket 2: 10 bacaan karangan sendiri (5 informasi, 4 cerita, 1 puisi), 30 soal.

Diperiksa agen AI, belum guru. Fakta pada teks informasi dirujuk di `rujukan`.
"""
from __future__ import annotations

from tka_bindo_soal import Soal, Teks

_TEKSTUAL = "Pemahaman tekstual"
_INFERENSIAL = "Pemahaman inferensial"
_EVALUASI = "Evaluasi dan apresiasi"

_KOSAKATA = "Arti kosakata umum dan khusus"
_KENALI = "Mengenali benda atau tokoh dari kata dalam teks"
_IKHTISAR = "Menyusun kembali isi teks (ikhtisar atau bagan)"
_TERTULIS = "Menemukan informasi yang tertulis"
_SIMPUL = "Menyimpulkan ide pokok, amanat, tokoh, dan peristiwa"
_UBAH = "Menyimpulkan perubahan tokoh, benda, atau latar"
_UNGKAPAN = "Menjelaskan makna ungkapan"
_SEHARI = "Menghubungkan isi teks dengan kehidupan sehari-hari"
_SESUAI = "Menilai kesesuaian antarbagian teks"
_PERASAAN = "Menyimpulkan perasaan terhadap isi cerita"

TEKS = (
    Teks("b2t01", "informasi", "Cahaya Kecil Kunang-Kunang", (
        "Pada malam hari, titik cahaya kecil kadang terlihat di dekat sawah. Cahaya itu berkelap-kelip seperti lampu "
        "kecil "
        "yang terbang. Itulah kunang-kunang. Kunang-kunang adalah sejenis kumbang. Tubuhnya kecil, tetapi cahayanya "
        "mudah dikenali.",
        "Cahaya kunang-kunang keluar dari bagian bawah perutnya. Di sana terjadi reaksi kimia. Reaksi itu "
        "menghasilkan cahaya yang hampir tidak panas. Karena itu, tubuh kunang-kunang tidak terbakar.",
        "Kunang-kunang berkedip untuk memberi isyarat. Dengan kedipan itu, jantan dan betina saling mencari. "
        "Setiap jenis punya pola kedipan sendiri. Ada yang berkedip cepat, ada pula yang lambat. Pola itu "
        "membantu mereka mengenali pasangan sejenis.",
        "Larva atau anak kunang-kunang juga bercahaya. Cahaya itu menjadi peringatan bagi pemangsa bahwa "
        "rasanya tidak enak. Banyak larva kunang-kunang memakan siput. Mereka hidup di tempat yang lembap.",
        "Kini kunang-kunang makin jarang terlihat di banyak tempat. Lampu yang terlalu terang mengganggu "
        "kedipan mereka. Tempat lembap banyak berubah menjadi bangunan. Racun serangga juga dapat membunuh "
        "mereka. Kita bisa membantu dengan mematikan lampu luar yang tidak diperlukan. Tanaman di tepi air juga "
        "sebaiknya tidak dihabiskan.",
    ), "Wikipedia bahasa Inggris, entri \"Firefly\" (cahaya dingin, larva bercahaya dan memakan siput, ancaman)."),
    Teks("b2t02", "fiksi", "Tongkat yang Jatuh", (
        "Hari ini kelasku ikut lomba estafet. Aku menjadi pelari terakhir. Bayu pelari pertama, Lina kedua, "
        "dan Made ketiga. Sejak pagi perutku terasa mulas. Aku takut membuat timku kalah.",
        "Peluit berbunyi. Bayu melesat seperti anak panah. Lina menerima tongkat dengan mulus. Aku melompat-lompat "
        "kecil supaya tidak tegang. "
        "Tim kami berada paling depan. Penonton bersorak kencang.",
        "Lalu Made berlari mendekatiku. Aku bergerak terlalu cepat. Ujung tongkat hanya menyentuh jariku. "
        "Tongkat itu jatuh ke tanah. Suara penonton seolah menghilang. Dua tim lain "
        "langsung menyusul. Wajahku terasa panas. Kakiku seperti "
        "tertanam di tanah.",
        "\"Ambil, Sinta! Masih bisa!\" teriak Made. Tidak ada nada marah dalam suaranya. Aku memungut tongkat, "
        "lalu berlari sekuat tenaga. Napasku terengah-engah, tetapi aku tidak "
        "berhenti. Aku berhasil melewati satu tim. Kami selesai di urutan kedua.",
        "Di tepi lapangan, aku menunduk. \"Maaf, aku yang salah,\" kataku. Lina menggeleng. \"Kita berlari "
        "bersama, jadi jatuh pun bersama,\" katanya. Bayu menyodorkan botol minum. Made mengajakku berlatih "
        "lagi besok sore. Dadaku terasa lega. Aku mengangguk sambil tersenyum.",
    )),
    Teks("b2t03", "informasi", "Noken, Tas dari Papua", (
        "Noken adalah tas khas dari Papua. Banyak orang mengenalnya sebagai lambang budaya Papua. Tas ini dibuat "
        "dengan cara dirajut atau dianyam. Bahannya berasal "
        "dari serat kayu atau daun. Talinya sering dikaitkan di kepala sehingga tas menggantung di punggung.",
        "Noken sangat berguna. Orang memakainya untuk membawa hasil kebun dan ikan tangkapan. Kayu bakar juga "
        "bisa dibawa dengan noken. Bahkan, bayi dapat dibawa di dalamnya. Di rumah, noken dipakai untuk "
        "menyimpan barang.",
        "Membuat noken tidak mudah. Pekerjaan ini membutuhkan kesabaran dan ketelitian. Mula-mula, batang, ranting, "
        "atau kulit kayu dari tanaman tertentu "
        "dipanaskan dan direndam. Setelah itu, seratnya dikeringkan. Serat kemudian dipintal menjadi benang "
        "yang kuat. Kadang benang diberi warna dari bahan alam. Terakhir, benang dirajut dengan tangan.",
        "Noken juga dipakai saat pesta adat. Tas ini dapat diberikan sebagai tanda perdamaian. UNESCO "
        "memasukkan noken ke daftar warisan budaya yang perlu segera dilindungi. Salah satu sebabnya, jumlah "
        "perajin noken makin sedikit. Tas buatan pabrik juga menjadi saingannya. Kita dapat ikut menjaganya "
        "dengan menghargai karya para perajin.",
    ), "UNESCO Intangible Cultural Heritage, \"Noken multifunctional knotted or woven bag\" (pembuatan, kegunaan, "
       "daftar perlindungan mendesak); Wikipedia Indonesia, \"Noken\" (tali digantung di kepala)."),
    Teks("b2t04", "fiksi", "Suara Pipi si Pipit", (
        "Di tepi hutan tinggal seekor burung pipit bernama Pipi. Setiap pagi ia bersembunyi di balik daun "
        "bambu. Di sana ia bernyanyi sangat pelan. Pipi malu karena suaranya kecil.",
        "\"Suaramu seperti bisikan semut,\" ejek Gagak pada suatu hari. Teman-temannya ikut tertawa. Sejak itu, "
        "Pipi tidak mau bernyanyi di depan siapa pun.",
        "Suatu sore, awan hitam berkumpul. Petir menyambar di kejauhan. Dari atas dahan, Pipi melihat air sungai "
        "meluap. Di dekat sungai, "
        "anak-anak kelinci masih asyik bermain. Pipi ingin memperingatkan mereka, tetapi tenggorokannya terasa "
        "kaku.",
        "Jantungnya berdegup kencang. Ia menarik napas panjang. \"Lari! Air naik!\" serunya sekuat tenaga. Ia "
        "mengulangnya berkali-kali "
        "sambil terbang rendah. Anak-anak kelinci mendengar, lalu melompat ke bukit. Tidak lama kemudian, air "
        "menutupi tempat mereka bermain.",
        "Malam itu, Ibu Kelinci mencari Pipi. \"Suaramu menyelamatkan anak-anakku,\" katanya. Gagak menunduk. "
        "\"Maaf, aku pernah mengejekmu,\" ucapnya. Esok paginya, Pipi hinggap di dahan paling tinggi. Ia "
        "bernyanyi dengan penuh percaya diri. Teman-teman yang dulu tertawa kini diam mendengarkan. Suaranya tetap kecil, "
        "tetapi ia tidak lagi bersembunyi.",
    )),
    Teks("b2t05", "informasi", "Pisang yang Matang Bersama", (
        "Coba perhatikan pisang di dapur. Pisang yang disimpan bergerombol sering menguning hampir bersamaan. "
        "Ternyata, buah ini mengeluarkan gas bernama etilena. Gas itu tidak dapat kita lihat.",
        "Etilena mendorong buah menjadi matang. Saat pisang matang, kulitnya berubah dari hijau menjadi kuning. "
        "Daging buahnya menjadi lunak. Rasanya juga makin manis karena pati di dalamnya berubah menjadi gula.",
        "Jika beberapa pisang berdekatan, gas dari satu buah mengenai buah lain. Buah yang terkena gas itu ikut "
        "matang. Saat mulai matang, ia mengeluarkan lebih banyak etilena. Akibatnya, gas di sekitar pisang "
        "makin banyak. Pematangan pun berlangsung makin cepat.",
        "Sifat ini bisa kita manfaatkan. Pisang mentah dapat dimasukkan ke kantong kertas. Kantong itu menahan "
        "gas di dekat buah, tetapi udara masih bisa lewat. Sebaliknya, jika ingin pisang hijau tidak cepat matang, "
        "jauhkan dari pisang yang sudah sangat matang. Dengan begitu, pisang hijau tidak banyak terkena gas dari "
        "buah yang matang. Pisang yang terlalu matang tidak perlu dibuang. Buah itu masih dapat diolah menjadi kue.",
    ), "Wikipedia bahasa Inggris, entri \"Ripening\" (etilena) dan \"Banana\" (pati menjadi gula); Harvard T.H. "
       "Chan, The Nutrition Source, \"Bananas\" (kantong kertas, etilena dari buah matang, kue)."),
    Teks("b2t06", "puisi", "Ibu di Pasar Pagi", (
        "Sebelum ayam ramai bersuara\nIbu sudah mengikat sayur\nKeranjangnya penuh bayam dan kangkung\n"
        "Dingin pagi tidak ia hiraukan",
        "Di pasar, suaranya ramah\n\"Segar, Bu, baru dipetik!\"\nTangannya lincah menghitung kembalian\n"
        "Senyumnya tidak pernah habis",
        "Matahari mulai meninggi\nKeringat menetes di dahinya\nKakinya pegal berdiri lama\n"
        "Namun ia tetap menyapa pembeli",
        "Di rumah, kupijat kakinya\nIbu tertawa dan mengusap rambutku\n\"Lelah Ibu sudah terbang,\" katanya\n"
        "Hatiku hangat seperti nasi baru matang",
    )),
    Teks("b2t07", "informasi", "Membuat Kompos di Ember", (
        "Sisa sayur dan kulit buah tidak harus langsung dibuang. Kita dapat mengubahnya menjadi kompos. Kompos "
        "adalah pupuk dari bahan alam yang telah terurai. Untuk membuatnya, siapkan ember bekas yang memiliki "
        "tutup. Cara ini juga mengurangi tumpukan sampah di rumah.",
        "Pertama, minta bantuan orang dewasa untuk melubangi dasar dan sisi ember. Lubang kecil itu berguna "
        "untuk aliran udara dan air. Letakkan alas di bawah ember, lalu simpan di tempat teduh.",
        "Kedua, masukkan selapis daun kering. Di atasnya, letakkan potongan sisa sayur dan kulit buah. Potongan "
        "yang kecil lebih cepat terurai. Tutup lagi dengan daun kering. Jangan masukkan daging, tulang, atau minyak "
        "karena dapat menimbulkan bau dan "
        "mengundang hewan.",
        "Ketiga, aduk isinya beberapa hari sekali. Jaga agar bahan tetap lembap seperti spons yang sudah "
        "diperas. Pakailah tongkat kayu untuk mengaduk agar tangan tetap bersih. Jika terlalu basah atau "
        "berbau, tambahkan daun kering lalu aduk.",
        "Setelah beberapa minggu atau bulan, kompos siap dipakai. Warnanya cokelat tua, bentuknya remah, dan "
        "baunya seperti tanah. Campurkan kompos itu dengan tanah di pot tanaman.",
    ), "US EPA, \"Composting at Home\"."),
    Teks("b2t08", "fiksi", "Surat untuk Tetangga Baru", (
        "Seminggu lalu, rumah di sebelahku mulai berpenghuni. Seorang anak seusiaku duduk di terasnya setiap "
        "sore. Namanya Tigor. Ia baru pindah dari Medan. Aku ingin mengajaknya bermain, tetapi lidahku selalu "
        "kelu saat melewati pagarnya.",
        "Malamnya, aku menulis surat. \"Halo, aku Raka. Rumahku di sebelah. Mau ikut bermain kasti di lapangan "
        "hari Minggu?\" Aku menggambar peta kecil menuju lapangan. Surat itu kuselipkan di pagar rumahnya.",
        "Dua hari berlalu tanpa balasan. Setiap pulang sekolah, aku melirik pagar itu. Tigor juga tidak terlihat di "
        "teras. Aku mulai berpikir ia tidak mau "
        "berteman denganku. \"Mungkin ia punya alasan,\" kata Ayah.",
        "Sabtu sore, ada ketukan di pintu. Jantungku berdebar saat membukanya. Tigor berdiri sambil memegang suratku. "
        "Ternyata, ia baru sembuh dari "
        "demam. \"Suratmu baru kubaca tadi,\" katanya. \"Aku mau ikut, tetapi aku belum bisa bermain kasti.\"",
        "\"Tenang saja, nanti aku ajari,\" jawabku. Wajah Tigor langsung cerah. Kami mencoba memukul bola "
        "plastik di halaman. Pukulannya meleset berkali-kali. Kami tertawa sampai Ayah memanggil kami untuk "
        "makan pisang goreng.",
    )),
    Teks("b2t09", "informasi", "Kereta Api Pertama di Indonesia", (
        "Sekarang banyak orang bepergian dengan kereta api. Tahukah kamu di mana jalur kereta api pertama di "
        "Indonesia? Jalur itu menghubungkan Semarang dengan Tanggung di Jawa Tengah. Kereta mulai melayani "
        "jalur itu pada tahun 1867.",
        "Saat itu, Indonesia masih dijajah Belanda. Jalur tersebut dibangun oleh sebuah perusahaan swasta "
        "Belanda. Para pekerja meratakan tanah, memasang bantalan, lalu menyusun rel. Pembangunannya memakan "
        "waktu beberapa tahun.",
        "Pada masa itu, hasil perkebunan dari pedalaman perlu dibawa ke pelabuhan Semarang. Sebelumnya, barang "
        "diangkut dengan gerobak yang ditarik hewan. Perjalanannya lama, apalagi saat jalan berlumpur. Kereta "
        "api dapat membawa lebih banyak barang dalam waktu lebih singkat. Orang juga dapat bepergian "
        "dengannya.",
        "Lokomotif masa itu digerakkan oleh tenaga uap. Air dipanaskan sampai menjadi uap. Uap itu lalu "
        "mendorong mesin. Asap mengepul dari cerobong lokomotif. Bunyi peluitnya "
        "terdengar nyaring dari jauh.",
        "Jalur pertama itu kemudian diperpanjang sampai Surakarta dan Yogyakarta. Setelah itu, jaringan rel "
        "terus berkembang di Pulau Jawa. Kini, kereta api menjadi salah satu angkutan penting bagi masyarakat.",
    ), "Kemendikbud, \"Jalur Kereta Api Pertama di Indonesia\"; Wikipedia Indonesia, \"Sejarah perkeretaapian di "
       "Indonesia\" (NIS, Semarang-Tanggung, dibuka 10 Agustus 1867)."),
    Teks("b2t10", "fiksi", "Lampu di Ujung Perahu", (
        "Ayahku seorang nelayan. Setiap sore ia pergi melaut dengan perahu kecil. Di ujung perahunya "
        "tergantung lampu berkaca hijau. Dari jendela kamar, aku bisa mengenali cahaya itu. Aku "
        "selalu menunggunya sebelum tidur.",
        "Suatu malam, angin bertiup kencang. Langit gelap tanpa bintang. Ombak menghantam batu di tepi pantai. "
        "Biasanya Ayah pulang pukul sembilan. Kini sudah pukul sepuluh, tetapi "
        "cahaya hijau belum juga terlihat. Ibu berkali-kali mengintip ke luar. Aku tidak bisa memejamkan mata.",
        "Aku teringat pesan Ayah, \"Rani, kalau Ayah terlambat, nyalakan lampu teras. Lampu itu membantu Ayah "
        "menemukan rumah.\" Aku segera menekan sakelar. Lalu aku duduk di teras bersama Ibu.",
        "Tidak lama kemudian, listrik padam. Dadaku berdebar. Ibu mengambil senter besar. Kami bergantian "
        "mengarahkan cahayanya ke laut sampai lengan kami pegal.",
        "Akhirnya, sebuah titik hijau muncul di kejauhan. Makin lama titik itu makin besar. Ayah turun dengan "
        "baju basah kuyup. \"Mesin perahu mati, jadi Ayah harus mendayung,\" katanya. \"Cahaya kalian "
        "menunjukkan arah.\" Aku memeluknya erat. Malam yang tadi terasa dingin kini menjadi hangat.",
    )),
)

SOAL = (
    Soal(1, "b2t01", _TERTULIS, _TEKSTUAL, "banyak",
         "Apa saja yang membuat kunang-kunang makin jarang terlihat? Pilih semua yang benar.",
         ("Lampu yang terlalu terang.",
          "Tempat lembap berubah menjadi bangunan.",
          "Larva terlalu banyak memakan siput.",
          "Racun serangga."),
         (0, 1, 3),
         "Lihat paragraf 5: lampu terang, bangunan di tempat lembap, dan racun serangga disebut di sana.",
         ("Lampu yang terlalu terang mengganggu kedipan mereka.",
          "Tempat lembap banyak berubah menjadi bangunan.",
          "Racun serangga juga dapat membunuh mereka."),
         {2: "Mengambil rincian tentang makanan larva di paragraf 4, padahal itu bukan penyebabnya."}),
    Soal(2, "b2t01", _SIMPUL, _INFERENSIAL, "pg",
         "Apa ide pokok paragraf 3?",
         ("Cahaya kunang-kunang berasal dari reaksi kimia di perutnya.",
          "Kunang-kunang berkedip untuk mencari dan mengenali pasangan.",
          "Setiap jenis kunang-kunang memiliki warna tubuh yang berbeda.",
          "Larva memakai cahaya untuk memberi peringatan kepada pemangsa."),
         (1,),
         "Lihat paragraf 3: semua kalimatnya membahas kedipan sebagai isyarat untuk mencari pasangan.",
         ("Dengan kedipan itu, jantan dan betina saling mencari.",
          "Pola itu membantu mereka mengenali pasangan sejenis."),
         {0: "Mengambil isi paragraf 2.",
          2: "Keliru membaca pola kedipan sebagai warna tubuh.",
          3: "Mengambil isi paragraf 4."}),
    Soal(3, "b2t01", _SEHARI, _EVALUASI, "pg",
         "Dina ingin membantu kunang-kunang di sekitar rumahnya. Tindakan mana yang paling sesuai?",
         ("Menangkap kunang-kunang lalu menyimpannya dalam stoples.",
          "Menyemprot halaman dengan racun agar serangga lain pergi.",
          "Menyalakan lampu kecil di halaman sepanjang malam agar kunang-kunang melihat jalan.",
          "Mematikan lampu halaman ketika tidak sedang diperlukan."),
         (3,),
         "Lihat paragraf 5: lampu terang mengganggu, jadi lampu luar yang tidak diperlukan sebaiknya dimatikan.",
         ("Kita bisa membantu dengan mematikan lampu luar yang tidak diperlukan.",),
         {0: "Mengira menolong berarti memelihara, padahal teks tidak menyarankannya.",
          1: "Lupa bahwa racun serangga juga dapat membunuh kunang-kunang.",
          2: "Mengira lampu kecil menolong, padahal lampu yang tidak diperlukan sebaiknya dimatikan."}),
    Soal(4, "b2t02", _IKHTISAR, _TEKSTUAL, "pg",
         "Urutan peristiwa yang sesuai dengan cerita adalah …",
         ("Tongkat jatuh → tim memimpin → Sinta memungut tongkat → tim finis kedua.",
          "Tim memimpin → Sinta memungut tongkat → tongkat jatuh → tim finis kedua.",
          "Tim memimpin → tongkat jatuh → Sinta memungut tongkat → tim finis kedua.",
          "Tim memimpin → tongkat jatuh → tim finis kedua → Sinta memungut tongkat."),
         (2,),
         "Lihat paragraf 2 sampai 4: tim memimpin, tongkat jatuh, dipungut, lalu finis kedua.",
         ("Tim kami berada paling depan.", "Tongkat itu jatuh ke tanah.", "Kami selesai di urutan kedua."),
         {0: "Menaruh jatuhnya tongkat sebelum tim memimpin.",
          1: "Menaruh tongkat dipungut sebelum jatuh.",
          3: "Menaruh garis akhir sebelum tongkat dipungut."}),
    Soal(5, "b2t02", _UBAH, _INFERENSIAL, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang perasaan Sinta.",
         ("Sebelum lomba, Sinta merasa cemas.",
          "Saat tongkat jatuh, Sinta merasa marah kepada Made.",
          "Di akhir cerita, Sinta merasa lebih tenang."),
         (0, 2),
         "Lihat paragraf 1 dan 5: Sinta takut di awal dan lega di akhir. Ia menyalahkan dirinya, bukan Made.",
         ("Aku takut membuat timku kalah.", "Wajahku terasa panas.", "Dadaku terasa lega."),
         {1: "Mengira wajah panas berarti marah, padahal Sinta merasa bersalah."}),
    Soal(6, "b2t02", _PERASAAN, _EVALUASI, "pg",
         "Tanggapan mana yang paling sesuai terhadap sikap teman-teman Sinta?",
         ("Kagum, karena mereka tetap mendukung Sinta yang berbuat salah.",
          "Kagum, karena mereka membuat tim tetap menjadi juara pertama.",
          "Kasihan, karena mereka ikut dimarahi penonton akibat kesalahan Sinta.",
          "Senang, karena mereka berpura-pura tidak melihat tongkat itu jatuh."),
         (0,),
         "Lihat paragraf 4 dan 5: teman-teman menyemangati, tidak menyalahkan, dan mengajak berlatih lagi.",
         ("Tidak ada nada marah dalam suaranya.", "Made mengajakku berlatih lagi besok sore."),
         {1: "Melewatkan bahwa tim selesai di urutan kedua.",
          2: "Mengartikan suara penonton yang seolah menghilang sebagai marah.",
          3: "Melewatkan teriakan Made dan ucapan Lina tentang jatuhnya tongkat."}),
    Soal(7, "b2t03", _KOSAKATA, _TEKSTUAL, "pg",
         "Apa arti kata \"dipintal\" pada paragraf 3?",
         ("Direndam supaya menjadi benang yang lunak.",
          "Dikeringkan supaya menjadi benang yang tipis.",
          "Diwarnai supaya menjadi benang yang indah.",
          "Diputar dan dipilin menjadi benang."),
         (3,),
         "Lihat paragraf 3: serat \"dipintal menjadi benang\", artinya dipilin hingga berbentuk benang.",
         ("Serat kemudian dipintal menjadi benang yang kuat.",),
         {0: "Mengambil langkah sebelumnya, yaitu merendam.",
          1: "Mengambil langkah pengeringan serat.",
          2: "Mengambil langkah pewarnaan pada kalimat berikutnya."}),
    Soal(8, "b2t03", _TERTULIS, _TEKSTUAL, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang noken.",
         ("Benang noken dirajut dengan mesin pabrik.",
          "Noken dapat dipakai untuk membawa bayi.",
          "Tali noken sering dikaitkan di kepala."),
         (1, 2),
         "Lihat paragraf 1, 2, dan 3: benang noken dirajut dengan tangan, bukan mesin.",
         ("benang dirajut dengan tangan", "bayi dapat dibawa di dalamnya", "Talinya sering dikaitkan di kepala"),
         {0: "Mencampur rincian tas buatan pabrik di paragraf 4 dengan cara membuat noken."}),
    Soal(9, "b2t03", _SESUAI, _EVALUASI, "pg",
         "Penulis menyatakan bahwa membuat noken tidak mudah. Rincian mana yang mendukung pernyataan itu?",
         ("Noken dapat dipakai untuk membawa kayu bakar dan hasil kebun.",
          "Seratnya harus melalui banyak tahap sebelum dirajut dengan tangan.",
          "Noken dipakai saat pesta adat dan menjadi tanda perdamaian.",
          "Tas buatan pabrik sekarang menjadi saingan bagi noken."),
         (1,),
         "Lihat paragraf 3: serat dipanaskan, direndam, dikeringkan, dipintal, lalu dirajut dengan tangan.",
         ("Membuat noken tidak mudah.", "Terakhir, benang dirajut dengan tangan."),
         {0: "Mengambil kegunaan noken di paragraf 2.",
          2: "Mengambil peran noken dalam adat di paragraf 4.",
          3: "Mengambil ancaman bagi noken, bukan kesulitan membuatnya."}),
    Soal(10, "b2t04", _KENALI, _TEKSTUAL, "pg",
         "Tokoh mana yang mula-mula mengejek Pipi, tetapi kemudian menyesal?",
         ("Semut.",
          "Ibu Kelinci.",
          "Gagak.",
          "Anak kelinci."),
         (2,),
         "Lihat paragraf 2 dan 5: Gagak mengejek suara Pipi, lalu meminta maaf.",
         ("\"Suaramu seperti bisikan semut,\" ejek Gagak", "Maaf, aku pernah mengejekmu"),
         {0: "Mengira semut tokoh yang berbicara karena disebut dalam ejekan.",
          1: "Menukar dengan tokoh yang berterima kasih di paragraf 5.",
          3: "Menukar dengan tokoh yang diselamatkan."}),
    Soal(11, "b2t04", _UBAH, _INFERENSIAL, "pg",
         "Bagaimana perubahan Pipi dari awal sampai akhir cerita?",
         ("Dari malu bernyanyi menjadi berani memperdengarkan suaranya.",
          "Dari bersuara kecil menjadi burung yang bersuara sangat keras.",
          "Dari berani bernyanyi menjadi burung yang suka bersembunyi.",
          "Dari gemar mengejek teman menjadi burung yang mau meminta maaf."),
         (0,),
         "Lihat paragraf 1 dan 5: Pipi tadinya malu dan bersembunyi, lalu bernyanyi di dahan paling tinggi.",
         ("Pipi malu karena suaranya kecil.", "Suaranya tetap kecil, tetapi ia tidak lagi bersembunyi."),
         {1: "Melewatkan kalimat bahwa suara Pipi tetap kecil.",
          2: "Membalik keadaan awal dan akhir.",
          3: "Menukar Pipi dengan Gagak."}),
    Soal(12, "b2t04", _SIMPUL, _INFERENSIAL, "banyak",
         "Amanat apa yang dapat diambil dari cerita itu? Pilih semua yang benar.",
         ("Suara kecil harus dilatih sampai keras sebelum dipakai menolong.",
          "Kekurangan diri tidak perlu menghalangi kita menolong.",
          "Kita sebaiknya menunggu diminta sebelum menolong teman.",
          "Ejekan dapat membuat orang lain kehilangan keberanian."),
         (1, 3),
         "Lihat paragraf 2 dan 4: ejekan membuat Pipi berhenti bernyanyi, tetapi suara kecilnya tetap bisa menolong.",
         ("Sejak itu, Pipi tidak mau bernyanyi di depan siapa pun.",
          "Anak-anak kelinci mendengar, lalu melompat ke bukit."),
         {0: "Mengira suara Pipi baru berguna setelah keras, padahal suaranya tetap kecil.",
          2: "Melewatkan bahwa Pipi memperingatkan tanpa diminta."}),
    Soal(13, "b2t05", _IKHTISAR, _TEKSTUAL, "pg",
         "Bagan mana yang sesuai dengan isi paragraf 3?",
         ("Gas keluar dari pisang → buah di dekatnya tetap mentah → gas makin banyak → pematangan berhenti.",
          "Gas keluar dari pisang → buah di dekatnya ikut matang → gas makin banyak → pematangan makin cepat.",
          "Buah di dekatnya ikut matang → gas keluar dari pisang → gas berkurang → pematangan makin cepat.",
          "Pematangan makin cepat → gas keluar dari pisang → buah di dekatnya ikut matang → gas menghilang."),
         (1,),
         "Lihat paragraf 3: gas mengenai buah lain, buah itu matang, gas bertambah, pematangan makin cepat.",
         ("Buah yang terkena gas itu ikut matang.", "Pematangan pun berlangsung makin cepat."),
         {0: "Keliru tentang akibat gas pada buah di dekatnya.",
          2: "Menukar sebab dan akibat serta mengira gas berkurang.",
          3: "Menaruh akibat terakhir di awal bagan."}),
    Soal(14, "b2t05", _SIMPUL, _INFERENSIAL, "pg",
         "Apa ide pokok seluruh teks?",
         ("Pisang yang matang rasanya manis dan dagingnya lunak.",
          "Semua jenis buah harus disimpan di dalam kantong kertas.",
          "Gas etilena berpengaruh pada cepat lambatnya pisang matang.",
          "Pisang yang terlalu matang masih dapat diolah menjadi kue."),
         (2,),
         "Lihat paragraf 1 sampai 4: semuanya membahas gas etilena dan pematangan pisang.",
         ("Etilena mendorong buah menjadi matang.", "Sifat ini bisa kita manfaatkan."),
         {0: "Terlalu sempit: hanya ciri pisang matang di paragraf 2.",
          1: "Terlalu luas dan tidak dikatakan teks.",
          3: "Hanya rincian di akhir teks."}),
    Soal(15, "b2t05", _SEHARI, _EVALUASI, "banyak",
         "Tono ingin mengatur kematangan pisang di rumahnya. Tindakan mana yang sesuai? Pilih semua yang benar.",
         ("Memasukkan pisang mentah ke kantong kertas agar lebih cepat matang.",
          "Menumpuk pisang yang sangat matang di atas pisang hijau agar awet.",
          "Membiarkan pisang tetap bergerombol agar lebih lama hijau.",
          "Menjauhkan pisang yang sangat matang dari pisang yang masih hijau."),
         (0, 3),
         "Lihat paragraf 3 dan 4: kantong kertas menahan gas, sedangkan buah yang berdekatan saling mempercepat "
         "pematangan.",
         ("Pisang mentah dapat dimasukkan ke kantong kertas.", "Jika beberapa pisang berdekatan",
          "jauhkan dari pisang yang sudah sangat matang."),
         {1: "Membalik akibat: gas dari pisang sangat matang mempercepat pematangan.",
          2: "Melewatkan paragraf 3: pisang yang berdekatan justru makin cepat matang."}),
    Soal(16, "b2t06", _UNGKAPAN, _INFERENSIAL, "pg",
         "Apa makna larik \"Senyumnya tidak pernah habis\"?",
         ("Dagangan Ibu selalu masih bersisa.",
          "Ibu tersenyum karena sayurnya sudah laku.",
          "Ibu hanya tersenyum ketika berada di rumah.",
          "Ibu terus bersikap ramah kepada pembeli."),
         (3,),
         "Lihat bait 2 dan 3: suara Ibu ramah dan ia tetap menyapa pembeli meskipun lelah.",
         ("Di pasar, suaranya ramah", "Namun ia tetap menyapa pembeli"),
         {0: "Mengartikan kata habis untuk dagangan, bukan untuk senyum.",
          1: "Menambah alasan yang tidak ada dalam puisi.",
          2: "Tertukar dengan suasana di rumah pada bait 4."}),
    Soal(17, "b2t06", _TERTULIS, _TEKSTUAL, "banyak",
         "Apa saja yang dilakukan Ibu menurut puisi itu? Pilih semua yang benar.",
         ("Mengikat sayur.",
          "Memasak nasi.",
          "Menghitung kembalian.",
          "Memijat kaki."),
         (0, 2),
         "Lihat bait 1 dan 2: Ibu mengikat sayur dan menghitung kembalian.",
         ("Ibu sudah mengikat sayur", "Tangannya lincah menghitung kembalian"),
         {1: "Mengira perumpamaan nasi baru matang sebagai perbuatan Ibu.",
          3: "Menukar pelaku: yang memijat adalah aku."}),
    Soal(18, "b2t06", _PERASAAN, _EVALUASI, "pg",
         "Perasaan \"aku\" kepada Ibu yang paling sesuai dengan puisi adalah …",
         ("sayang dan ingin meringankan lelah Ibu",
          "bangga dan ingin cepat ikut berjualan",
          "gembira karena Ibu membawa pulang banyak uang",
          "senang karena Ibu pulang membawa nasi hangat"),
         (0,),
         "Lihat bait 4: aku memijat kaki Ibu, lalu hatiku terasa hangat.",
         ("Di rumah, kupijat kakinya", "Hatiku hangat seperti nasi baru matang"),
         {1: "Menambah keinginan berjualan dari suasana pasar di bait 2.",
          2: "Menambah soal uang dari baris menghitung kembalian.",
          3: "Mengartikan nasi baru matang pada perumpamaan sebagai makanan sungguhan."}),
    Soal(19, "b2t07", _KOSAKATA, _TEKSTUAL, "pg",
         "Apa arti kata \"terurai\" pada paragraf 1?",
         ("Terlepas dan tergerai panjang.",
          "Sudah dijelaskan satu per satu.",
          "Sudah hancur menjadi bagian halus.",
          "Masih utuh, tetapi sudah kering."),
         (2,),
         "Lihat paragraf 1 dan 5: bahan alam yang terurai menjadi kompos yang remah seperti tanah.",
         ("Kompos adalah pupuk dari bahan alam yang telah terurai.", "bentuknya remah"),
         {0: "Memakai arti untuk rambut terurai, yang tidak cocok di sini.",
          1: "Tertukar dengan arti kata diuraikan dalam penjelasan.",
          3: "Tertukar dengan daun kering yang menjadi bahan."}),
    Soal(20, "b2t07", _SEHARI, _EVALUASI, "pg",
         "Isi ember kompos Wati sangat basah dan berbau. Apa yang sebaiknya Wati lakukan?",
         ("Menyiramnya dengan air, lalu menutup ember.",
          "Menambah daun kering, lalu mengaduknya.",
          "Memasukkan tulang, lalu mendiamkannya.",
          "Menambah kulit buah, lalu mengaduknya."),
         (1,),
         "Lihat paragraf 4: bahan yang terlalu basah atau berbau ditambah daun kering lalu diaduk.",
         ("Jika terlalu basah atau berbau, tambahkan daun kering lalu aduk.",),
         {0: "Lupa bahwa bahan hanya perlu lembap, bukan makin basah.",
          2: "Melupakan larangan memasukkan tulang di paragraf 3.",
          3: "Menukar daun kering dengan kulit buah."}),
    Soal(21, "b2t07", _SESUAI, _EVALUASI, "bs",
         "Tentukan benar atau salah setiap rencana: benar bila sejalan dengan petunjuk teks, salah bila tidak.",
         ("Meletakkan ember di halaman yang terkena terik matahari.",
          "Memasukkan potongan kulit pepaya di antara daun kering.",
          "Menuang minyak sisa gorengan agar bahan cepat terurai."),
         (1,),
         "Lihat paragraf 2 dan 3: ember disimpan di tempat teduh, kulit buah boleh, dan minyak dilarang.",
         ("simpan di tempat teduh", "letakkan potongan sisa sayur dan kulit buah",
          "Jangan masukkan daging, tulang, atau minyak"),
         {0: "Melewatkan petunjuk menyimpan ember di tempat teduh.",
          2: "Melewatkan larangan memasukkan minyak."}),
    Soal(22, "b2t08", _TERTULIS, _TEKSTUAL, "pg",
         "Bagaimana cara Raka menyampaikan suratnya kepada Tigor?",
         ("Menitipkannya kepada Ayah.",
          "Menyerahkannya langsung di teras.",
          "Memasukkannya lewat bawah pintu.",
          "Menyelipkannya di pagar rumah."),
         (3,),
         "Lihat paragraf 2: surat itu diselipkan di pagar rumah Tigor.",
         ("Surat itu kuselipkan di pagar rumahnya.",),
         {0: "Mengira Ayah ikut mengantar karena ia muncul di paragraf 3.",
          1: "Lupa bahwa Raka malu berbicara langsung.",
          2: "Tertukar dengan ketukan di pintu pada paragraf 4."}),
    Soal(23, "b2t08", _UNGKAPAN, _INFERENSIAL, "pg",
         "Apa maksud ungkapan \"lidahku selalu kelu\" pada paragraf 1?",
         ("Raka sulit mulai berbicara karena malu.",
          "Raka sakit sehingga lidahnya terasa pahit.",
          "Raka tidak mau berbicara karena sedang kesal.",
          "Raka berbicara terlalu banyak karena senang."),
         (0,),
         "Lihat paragraf 1 dan 2: Raka ingin mengajak Tigor, tetapi tidak berani, lalu memilih menulis surat.",
         ("Aku ingin mengajaknya bermain, tetapi lidahku selalu kelu saat melewati pagarnya.",),
         {1: "Mengartikan secara harfiah dan menukarnya dengan demam Tigor.",
          2: "Menambah rasa kesal, padahal Raka ingin berteman.",
          3: "Membalik makna: kelu berarti sulit berbicara."}),
    Soal(24, "b2t08", _SIMPUL, _INFERENSIAL, "banyak",
         "Kesimpulan mana yang sesuai dengan cerita itu? Pilih semua yang benar.",
         ("Tigor sengaja tidak mau membalas surat Raka.",
          "Raka berusaha mencari cara untuk berkenalan.",
          "Raka bersedia membantu Tigor belajar kasti.",
          "Ayah melarang Raka berteman dengan Tigor."),
         (1, 2),
         "Lihat paragraf 2 dan 5: Raka menulis surat dan berjanji mengajari Tigor.",
         ("Malamnya, aku menulis surat.", "Tenang saja, nanti aku ajari"),
         {0: "Percaya pada dugaan Raka di paragraf 3, padahal Tigor sakit.",
          3: "Salah membaca ucapan Ayah, yang justru menenangkan Raka."}),
    Soal(25, "b2t09", _TERTULIS, _TEKSTUAL, "bs",
         "Tentukan benar atau salah setiap pernyataan berdasarkan teks.",
         ("Lokomotif pada masa itu digerakkan oleh tenaga uap.",
          "Jalur pertama dibuka langsung dari Semarang sampai Yogyakarta.",
          "Jalur pertama dibangun oleh sebuah perusahaan swasta Belanda."),
         (0, 2),
         "Lihat paragraf 1, 2, 4, dan 5: jalur pertama sampai Tanggung, baru kemudian diperpanjang.",
         ("Lokomotif masa itu digerakkan oleh tenaga uap.", "Jalur pertama itu kemudian diperpanjang",
          "Jalur tersebut dibangun oleh sebuah perusahaan swasta Belanda."),
         {1: "Mencampur jalur pertama dengan perpanjangannya di paragraf 5."}),
    Soal(26, "b2t09", _SIMPUL, _INFERENSIAL, "banyak",
         "Apa yang dapat disimpulkan dari teks? Pilih semua yang benar.",
         ("Kereta api memudahkan pengangkutan hasil perkebunan.",
          "Kereta api pertama hanya boleh dinaiki orang Belanda.",
          "Gerobak hewan lebih cepat daripada kereta api.",
          "Jalur pertama menjadi awal jaringan rel yang lebih panjang."),
         (0, 3),
         "Lihat paragraf 3 dan 5: kereta mempercepat angkutan, lalu jalurnya diperpanjang dan jaringan berkembang.",
         ("Kereta api dapat membawa lebih banyak barang dalam waktu lebih singkat.",
          "jaringan rel terus berkembang di Pulau Jawa"),
         {1: "Memakai dugaan dari luar teks karena Belanda yang membangun.",
          2: "Membalik perbandingan di paragraf 3."}),
    Soal(27, "b2t09", _UBAH, _INFERENSIAL, "pg",
         "Apa perubahan pengangkutan barang setelah ada kereta api?",
         ("Barang hasil perkebunan tidak perlu lagi dibawa ke pelabuhan.",
          "Hewan yang dibutuhkan untuk menarik gerobak barang makin banyak.",
          "Barang dapat dibawa lebih banyak dalam waktu yang lebih singkat.",
          "Barang hanya dapat dikirim pada saat jalan di pedalaman kering."),
         (2,),
         "Lihat paragraf 3: sebelumnya lama dengan gerobak, lalu kereta membawa lebih banyak dan lebih cepat.",
         ("Perjalanannya lama, apalagi saat jalan berlumpur.",
          "Kereta api dapat membawa lebih banyak barang dalam waktu lebih singkat."),
         {0: "Lupa bahwa tujuan angkutan tetap pelabuhan Semarang.",
          1: "Mengira kereta menambah peran gerobak hewan.",
          3: "Tertukar dengan kesulitan gerobak saat jalan berlumpur."}),
    Soal(28, "b2t10", _KENALI, _TEKSTUAL, "pg",
         "Benda apa yang membuat Rani dapat mengenali perahu Ayah dari jendela kamar?",
         ("Lampu teras yang menyala terang.",
          "Lampu yang berkaca hijau.",
          "Senter besar yang dipegang Ibu.",
          "Layar perahu yang berwarna hijau."),
         (1,),
         "Lihat paragraf 1: Rani mengenali cahaya lampu berkaca hijau di ujung perahu.",
         ("Di ujung perahunya tergantung lampu berkaca hijau.",),
         {0: "Tertukar dengan lampu penunjuk arah pulang untuk Ayah.",
          2: "Tertukar dengan benda yang dipakai saat listrik padam.",
          3: "Menebak dari warna hijau tanpa membaca bahwa yang hijau adalah lampu."}),
    Soal(29, "b2t10", _TERTULIS, _TEKSTUAL, "bs",
         "Tentukan benar atau salah setiap pernyataan tentang kejadian malam itu.",
         ("Rani menyalakan lampu teras sesuai dengan pesan Ayah.",
          "Listrik sudah padam sebelum Rani menekan sakelar.",
          "Ayah pulang dengan mendayung karena mesin perahu mati."),
         (0, 2),
         "Lihat paragraf 3 sampai 5: lampu teras dinyalakan dulu, baru kemudian listrik padam.",
         ("Aku segera menekan sakelar.", "Tidak lama kemudian, listrik padam.",
          "Mesin perahu mati, jadi Ayah harus mendayung"),
         {1: "Menukar urutan antara menyalakan lampu dan listrik padam."}),
    Soal(30, "b2t10", _UNGKAPAN, _INFERENSIAL, "bs",
         "Tentukan benar atau salah setiap makna ungkapan dalam cerita.",
         ("\"Malam yang tadi terasa dingin kini menjadi hangat\" berarti udara di pantai berubah panas.",
          "\"Tidak bisa memejamkan mata\" berarti Rani tidak bisa tidur.",
          "\"Dadaku berdebar\" berarti Rani merasa cemas."),
         (1, 2),
         "Lihat paragraf 2, 4, dan 5: hangat di sini berarti perasaan lega dan bahagia karena Ayah pulang.",
         ("Aku tidak bisa memejamkan mata.", "Dadaku berdebar.",
          "Malam yang tadi terasa dingin kini menjadi hangat."),
         {0: "Mengartikan hangat secara harfiah sebagai suhu udara."}),
)
