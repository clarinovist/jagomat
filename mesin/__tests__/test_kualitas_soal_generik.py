"""G1–G4: cakupan eksplisit dan lantai regresi, bukan skor kualitas pedagogis.

Cek-blueprint (29 Nov 2026, tujuh jenis P4 untuk blueprint cek kelas 4, di balik OSN_CEK_BLUEPRINT): diukur lewat
_ukur pada kedua versi katalog (sama); semua >= 150 tanda tangan, lembar 7 soal tujuh jenis.
Revisi isi Pemilik (29 Nov 2026 sore), diukur ulang kedua katalog (sama): satuan_baku_ingat 194 -> 92 tanda tangan
(batas 10.000, ALASAN_RUANG), pecahan_jumlah_cerita 284 -> 285, rata_rata_nilai_hilang 3 -> 24 kerangka (nama bergilir).
Blueprint kelas 5 (29 Nov 2026): cek-blueprint P5 diukur lewat _ukur pada kedua versi katalog (sama): satuan_baku_ingat 8/158,
pecahan_jumlah_cerita 32/276, hitung_dua_langkah_cerita 4/300, pecahan_dari_jumlah_cerita 8/184, desimal_persen_ingat 3/16
(domain 16, ALASAN_RUANG); lembar P5 5 jenis, konsentrasi terukur 1,00.
Blueprint kelas 3 (30 Nov 2026, Fase D sisa mockup): cek-blueprint P3 = empat jenis lama berdomain kelas 3 + enam jenis baru,
diukur lewat _ukur pada kedua versi katalog (sama); lembar P3 10 jenis, konsentrasi terukur 1,00.
Blueprint kelas 2 (30 Nov 2026, Fase D): cek-blueprint P2 = delapan jenis baru (batas 100), diukur lewat _ukur pada kedua
versi katalog (sama); bangun_gabung_awal 4/12 = seluruh domain (ALASAN_RUANG); lembar P2 8 jenis.
Blueprint kelas 1 (30 Nov 2026, Fase D): cek-blueprint P1 = sembilan jenis baru (operasi <= 20, membilang <= 100), diukur lewat
_ukur pada kedua versi katalog (sama); pola_bangun_awal domain 168 (ALASAN_RUANG); lembar P1 9 jenis.
Blueprint kelas 6 (29 Nov 2026): cek-blueprint P6 = sampler P5 apa adanya; baseline P6 disalin dari angka P5
(sampler identik), lantai G1-G3 tetap diperiksa untuk P6.

Baseline sintetis: SHA a96a7e16c0c427f20c014339ced46b3c4b939055, Python 3.9.6,
writer matematika v2, seed soal 0..299 dan lembar 0..99. Batch 1 menambah
8 pasangan terpilih tanpa menurunkan lantai lama; komposisi P4/P5 diperketat.
Bilangan-dasar (30 Okt 2026): tambah_dasar P1/P2 hitung murni; seed 0..299
menghasilkan 45/133 tanda tangan, dari domain eksplisit 45/145 pasangan.
Batch 2 (6 Nov 2026): kurang_dasar 55/96 (domain 55/100) dan bilangan_hilang
155/231 dengan 4 bentuk (domain 180/580), nilai_tempat 20/176 (domain 20/237),
bandingkan_bilangan 168/241 (domain 218/695), diukur dari kode.
Bilangan-sekolah (20 Nov 2026): lima jenis, 10 soal per lembar (dua per jenis).
Tahap A nilai_tempat_besar P3 4/283, P4 5/299, P5 12/300 dengan tiga bentuk;
Tahap B urutkan_bilangan, tambah_kurang_bersusun, kali_bagi_sekolah (P3 fakta
domain sah 161 -> 144 teramati), dan kalimat_matematika (empat bentuk per level).
Konsentrasi kerangka lembar terukur 1,90/1,90/1,93 (di bawah 2,1), jadi
UTANG_LEMBAR Tahap A dilunasi dan dihapus.
Matematika-awal, sepuluh jenis (21 Nov 2026): baris `matematika-awal` di _DATA/_LEMBAR/ALASAN_RUANG
diukur lewat jalur asli (_ukur seed 0..299, lembar 0..99) pada kedua versi katalog dan sama.
Konsentrasi lembar P3 2,90 dan P6 2,49 (satu jenis per level) di atas 2,1: UTANG_LEMBAR bertulis alasan.
Gelombang 1 (21 Nov 2026, sembilan jenis lagi, 19 jenis, P1-P6): baris baru diukur lewat jalur yang sama
pada kedua versi katalog (hasil sama). Konsentrasi lembar terukur P1 1,22, P2 1,10, P3 1,90, P4 2,01,
P5 1,80 (di bawah 2,1) dan P6 2,25: UTANG_LEMBAR P3 dihapus, P6 tersisa. Tanda tangan di bawah 150 hanya
bilang_benda_awal (107), unsur_bangun_datar (57): masing-masing ALASAN_RUANG.
Perluasan v2 (21 Nov 2026): keliling_gabungan P5 (9 varian), ciri_komposisi_bangun P4 (11 varian),
pecahan_bilangan_asli_desimal P6 (12 varian) diukur lewat _ukur pada kedua versi katalog (sama):
P5 59/270, P4 68/172, P6 22/272. ciri_komposisi_bangun kini 172 tanda tangan (>= 150), jadi
ALASAN_RUANG-nya dihapus. Konsentrasi lembar P4 2,00, P5 1,24, P6 1,86 (semua di bawah 2,1), jadi
UTANG_LEMBAR P6 dilunasi dan dihapus.
kenali_bangun_awal P1/P2 (21 Nov 2026, jenis ke-20, empat varian: datar_gambar, ruang_gambar, benda_ruang, hitung_bentuk): diukur lewat _ukur
pada kedua versi katalog (sama): P1 102 kerangka/159 tanda tangan, P2 113/172 (>= 150, tanpa ALASAN_RUANG); lembar P1 kini 6 jenis dan P2 8 jenis.
Diukur ulang 22 Nov 2026 setelah persegi panjang masuk himpunan datar P1 (K1 B4 segiempat): P1 106 kerangka/165 tanda tangan (kedua versi katalog sama), P2 tetap 113/172.
baca_jam_awal P2 (21 Nov 2026, jenis ke-21, empat varian: baca_penuh, baca_setengah, jam_kemudian, kegiatan_selesai): diukur lewat _ukur
pada kedua versi katalog (sama): 7 kerangka/123 tanda tangan (< 150, jadi ALASAN_RUANG); lembar P2 kini 9 jenis.
ukur_sudut_awal P5 (21 Nov 2026, jenis ke-22, lima varian: baca_dari_nol, baca_geser, jenis_sudut, banding, selisih_dua): diukur lewat _ukur
pada kedua versi katalog (sama): 9 kerangka/248 tanda tangan (>= 150, tanpa ALASAN_RUANG); lembar P5 kini 3 jenis, konsentrasi lembar P5 terukur 1,37 (di bawah 2,1).
tampak_kubus_awal P6 (21 Nov 2026, jenis ke-23, empat varian: banyak_kubus, banyak_persegi_atas, banyak_persegi_depan, banyak_persegi_samping): diukur
lewat _ukur pada kedua versi katalog (sama): 15 kerangka/290 tanda tangan (>= 150, tanpa ALASAN_RUANG); lembar P6 kini 3 jenis, konsentrasi lembar P6 terukur 1,67 (di bawah 2,1).
piktogram_lima_awal P5 (22 Nov 2026, jenis ke-24, lima varian: baca_nilai, terbanyak_selisih, total, rata_rata, berapa_ikon): diukur lewat _ukur pada
kedua versi katalog (sama): 292 kerangka/292 tanda tangan (>= 150, tanpa ALASAN_RUANG; domain 5712); lembar P5 kini 4 jenis, konsentrasi lembar P5 terukur 1,16 (di bawah 2,1).
pecahan_campur_awal P6 (21 Nov 2026, lima varian bilangan campur): diukur lewat _ukur pada kedua versi katalog (sama): P6 8/294 (domain 3762);
konsentrasi lembar P6 kini 3 jenis dan terukur 1,64 (di bawah 2,1), jenis minimum lembar P6 naik 2 -> 3.
baca_diagram_gambar P2 (21 Nov 2026, skala 1 atau 2): diukur lewat _ukur pada kedua versi katalog (sama): P2 299/299
tanda tangan (domain P2 20160, skala 1 jumlah 5..12, skala 2 jumlah 1..8) dengan empat varian; lembar P2 kini 7 jenis, konsentrasi lembar P2 terukur 1,00 (di bawah 2,1).
Awalnya (kerangka): kenali_bentuk P1 18/19 dan P2 26/26 tanda tangan dengan
tiga bentuk, sama dengan domain enumerator eksplisit 19/26 (P1 18 kerangka karena dua
kalimat ciri, "punya 3 sisi dan 3 sudut" dan "punya 4 sisi dan 4 sudut", hanya beda angka). Lembar 10 soal satu jenis; konsentrasi kerangka
terukur 1,34/1,00 (di bawah 2,1), jadi tanpa UTANG_LEMBAR.
Angka batch diukur lewat ukur_batch_fase3.py (artefak lokal). Tidak membutuhkan
artefak docs/plan yang di-ignore. Kebenaran kunci/malrule tetap solver domain.
G1 numerik ada di test_question_position; registry di sini menolak kelompok
baru tanpa triage. Belum berarti semua template diaudit bias posisi.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
import random
import re

import pytest

import generator
import topics
from generator_version import versi_generator_baru
from test_question_position import (
    test_keterbagian_posisi_seimbang_dengan_solver_independen as _cek_keterbagian,
    test_modus_posisi_mengikuti_frekuensi_data as _cek_modus,
)

# topik template level:bentuk:tanda_tangan:varian (nilai per level, bukan gabungan).
# Lantai = observasi seed tetap, bukan target kualitas atau ukuran seluruh support.
_DATA = """
bilangan-dasar tambah_dasar P1:1:45:- P2:1:133:-
bilangan-dasar kurang_dasar P1:1:55:- P2:1:96:-
bilangan-dasar bilangan_hilang P1:4:155:- P2:4:231:-
bilangan-dasar nilai_tempat P1:2:20:- P2:3:176:-
bilangan-dasar bandingkan_bilangan P1:1:168:- P2:1:241:-
bilangan-sekolah nilai_tempat_besar P3:4:283:lengkapi_panjang,nilai_angka,susun_panjang P4:5:299:lengkapi_panjang,nilai_angka,susun_panjang P5:12:300:lengkapi_panjang,nilai_angka,susun_panjang
bilangan-sekolah urutkan_bilangan P3:2:300:terbesar,terkecil P4:2:300:terbesar,terkecil P5:2:300:terbesar,terkecil
bilangan-sekolah tambah_kurang_bersusun P3:2:300:kurang,tambah P4:2:300:kurang,tambah P5:2:300:kurang,tambah
bilangan-sekolah kali_bagi_sekolah P3:2:144:bagi,kali P4:2:262:bagi,kali P5:2:300:bagi,kali
bilangan-sekolah kalimat_matematika P3:4:292:kurang_akhir,kurang_awal,tambah_akhir,tambah_awal P4:4:300:kurang_akhir,kurang_awal,tambah_akhir,tambah_awal P5:4:267:bagi_akhir,bagi_awal,kali_akhir,kali_awal
matematika-awal kenali_bentuk P1:18:19:banyak_sisi,benda,dari_ciri P2:26:26:banyak_sisi,benda,dari_ciri
matematika-awal kenali_bangun_awal P1:106:165:benda_ruang,datar_gambar,hitung_bentuk,ruang_gambar P2:113:172:benda_ruang,datar_gambar,hitung_bentuk,ruang_gambar
matematika-awal baca_jam_awal P2:7:123:baca_penuh,baca_setengah,jam_kemudian,kegiatan_selesai
matematika-awal ukur_sudut_awal P5:9:248:baca_dari_nol,baca_geser,banding,jenis_sudut,selisih_dua
matematika-awal tampak_kubus_awal P6:15:290:banyak_kubus,banyak_persegi_atas,banyak_persegi_depan,banyak_persegi_samping
matematika-awal piktogram_lima_awal P5:292:292:baca_nilai,berapa_ikon,rata_rata,terbanyak_selisih,total
matematika-awal ukur_satuan_tak_baku P1:36:277:banding,sambung,selisih
matematika-awal baca_diagram_gambar P1:295:295:baca,jumlah,selisih,terbanyak P2:299:299:baca,jumlah,selisih,terbanyak
matematika-awal pola_posisi P2:108:116:atas_bawah,kiri_kanan,pola,urutan
matematika-awal pecahan_setengah P2:18:83:potong_sama,separuh,seperempat,sisa
matematika-awal waktu_berat_awal P2:16:240:banding_berat,jam_penuh_setelah,jumlah_berat,lama_kegiatan
matematika-awal turus_gambar_awal P2:288:288:baca,jumlah,selisih,terbanyak
matematika-awal ukur_konversi_awal P3:10:92:cm_ke_m,g_ke_kg,jumlah_campur,kg_ke_g,m_ke_cm,sisa_potong
matematika-awal bandingkan_ciri_bangun P5:38:38:banyak_sudut_siku,pasang_sejajar,selisih_ciri,sumbu_simetri
matematika-awal peluang_dasar P6:22:103:banyak_hasil,kepastian,lebih_mungkin,peluang_pecahan
matematika-awal bilang_benda_awal P1:75:107:angka_ke_kata,antara,hitung,kata_ke_angka,sama_banyak,satu_kurang,satu_lebih
matematika-awal tambah_kurang_20 P1:10:250:cerita_kurang,cerita_tambah,kurang,lengkapi,tambah
matematika-awal tambah_kurang_100 P2:12:296:cerita,kurang,lengkapi,tambah
matematika-awal unsur_bangun_datar P3:57:57:banyak_sisi,banyak_sudut,istilah,pasang_sejajar,pasang_tegak_lurus,sudut_siku
matematika-awal pecahan_senilai_desimal P4:8:172:bagian_dari,desimal_ke_pecahan,ke_desimal,ke_persen,senilai_isi,senilai_sederhana
matematika-awal luas_petak_volume_kubus P4:4:214:luas_bandingkan,luas_petak,tambah_kubus,volume_kubus_satuan
matematika-awal ciri_komposisi_bangun P4:68:172:ciri,ciri_empat_sisi_lain,ciri_segitiga,ciri_trapesium,dua_persegi,susun_dua_cara,susun_gabung,susun_persegi,uraikan_banyak,uraikan_nama,uraikan_segi_banyak
matematika-awal keliling_gabungan P5:59:270:bentuk_L,bentuk_T_U_tangga,dua_persegipanjang,jajar_genjang_belah_ketupat,lingkaran,persegi_persegipanjang,segitiga,segitiga_sama_sisi_di_persegi,trapesium
matematika-awal pecahan_bilangan_asli_desimal P6:22:272:asli_kali,bagi_asli,bagi_asli_tak_wajar,campur_ke_biasa,cerita,cerita_kali_bagi_pecahan,desimal_ke_pecahan,desimal_ke_persen_pecahan,kali_asli,kali_asli_tak_wajar,ke_desimal,ke_desimal_berulang_dibulatkan
matematika-awal pecahan_campur_awal P6:8:294:bagi_campur_asli,campur_kali_asli,campur_ke_tak_wajar,kali_asli_campur,tak_wajar_ke_campur
cek-blueprint pecahan_baca_penyebut P3:2:106:pembilang,penyebut P4:2:190:pembilang,penyebut
cek-blueprint satuan_baku_ingat P3:5:87:- P4:8:92:- P5:8:158:- P6:8:158:-
cek-blueprint pecahan_jumlah_cerita P3:32:268:- P4:32:285:- P5:32:276:- P6:32:276:-
cek-blueprint hitung_dua_langkah_cerita P3:4:300:tambah_kurang P4:4:297:- P5:4:300:- P6:4:300:-
cek-blueprint lama_kegiatan_cerita P3:40:299:-
cek-blueprint data_jumlah_selisih_p3 P3:48:300:-
cek-blueprint pecahan_bandingkan_cerita P3:32:272:-
cek-blueprint ukur_campuran_cerita P3:3:284:-
cek-blueprint data_agar_sama_banyak P3:284:290:-
cek-blueprint keliling_sisi_hilang P3:4:249:-
cek-blueprint pecahan_bagian_sama P2:56:300:-
cek-blueprint pecahan_dari_kumpulan_awal P2:78:185:-
cek-blueprint ukur_panjang_baku_awal P2:47:296:-
cek-blueprint data_selisih_awal P2:24:300:-
cek-blueprint pecahan_cerita_sisa_awal P2:61:176:-
cek-blueprint lama_jam_penuh_awal P2:40:236:-
cek-blueprint data_cerita_dua_langkah_awal P2:24:300:-
cek-blueprint bangun_gabung_awal P2:4:12:-
cek-blueprint lebih_panjang_berat_awal P1:266:300:-
cek-blueprint turus_baca_awal P1:299:300:-
cek-blueprint urut_kejadian_waktu_awal P1:164:164:-
cek-blueprint data_terbanyak_awal P1:6:299:-
cek-blueprint posisi_benda_awal P1:286:286:-
cek-blueprint cerita_tambah_kurang_awal P1:63:297:kurang_tambah,tambah_kurang
cek-blueprint ukur_tak_baku_cerita P1:12:172:-
cek-blueprint data_selisih_gambar_awal P1:291:298:-
cek-blueprint pola_bangun_awal P1:137:137:-
cek-blueprint pecahan_dari_jumlah_cerita P4:8:238:- P5:8:184:- P6:8:184:-
cek-blueprint rata_rata_nilai_hilang P4:24:300:-
cek-blueprint keliling_luas_persegi_panjang_cerita P4:4:257:-
cek-blueprint desimal_persen_ingat P5:3:16:desimal_persen,pecahan_persen,persen_pecahan P6:3:16:desimal_persen,pecahan_persen,persen_pecahan
berhitung-sekolah nilai_tempat_ribuan P3:2:257:nilai_angka,selisih_nilai P4:4:298:nilai_angka,selisih_nilai
berhitung-sekolah pecahan_bagian_dasar P3:6:162:jumlah_sama_penyebut,selisih_sama_penyebut,sisa_bagian P4:6:204:jumlah_sama_penyebut,selisih_sama_penyebut,sisa_bagian
berhitung-sekolah pembagian_dasar P3:5:204:bagi_rata,operasi P4:5:254:bagi_rata,operasi
berhitung-sekolah perkalian_dasar P3:5:233:cerita,hitung P4:5:272:cerita,hitung
aritmatika-lanjut debit P5:3:285:cari_debit,cari_volume,cari_waktu P6:3:285:cari_debit,cari_volume,cari_waktu
aritmatika-lanjut kecepatan_jarak_waktu P5:3:280:cari_s,cari_t,cari_v P6:3:280:cari_s,cari_t,cari_v
aritmatika-lanjut kerja_bersama P5:5:227:- P6:5:227:-
aritmatika-lanjut perbandingan_berbalik P5:5:239:- P6:5:239:-
aritmatika-lanjut perbandingan_senilai P5:5:278:- P6:5:278:-
aritmatika-lanjut persen_diskon P5:5:300:-
aritmatika-lanjut satuan_konversi P5:8:297:g_ke_kg,jam_ke_menit,kg_ke_g,km_ke_m,liter_ke_ml,m_ke_km,menit_ke_jam,ml_ke_liter P6:8:297:g_ke_kg,jam_ke_menit,kg_ke_g,km_ke_m,liter_ke_ml,m_ke_km,menit_ke_jam,ml_ke_liter
aritmatika-lanjut berpapasan P6:25:297:-
aritmatika-lanjut menyusul P6:25:293:-
aritmatika-lanjut persen_bertingkat P6:5:300:-
aritmatika-lanjut persen_untung_rugi P6:10:299:-
aritmetika-dasar fpb_dua_bilangan P5:1:231:- P6:1:229:-
aritmetika-dasar operasi_berkurung P5:1:299:- P6:1:299:-
aritmetika-dasar pecahan_kali_bagi P5:2:231:- P6:2:271:-
aritmetika-dasar pecahan_operasi_campuran P5:1:199:- P6:1:288:-
aritmetika-dasar pembulatan_taksiran P5:4:299:- P6:4:300:-
aritmetika-dasar urut_pecahan_desimal_persen P5:1:275:- P6:1:290:-
aritmetika-dasar urutan_operasi_1 P5:1:285:- P6:1:294:-
geometri-datar keliling_luas_datar P3:5:167:keliling P4:10:283:balik_luas,keliling P5:10:283:balik_luas,keliling P6:10:283:balik_luas,keliling
geometri-datar luas_kotak_satuan P3:12:235:-
geometri-datar simetri_bangun P3:48:258:-
geometri-datar jumlah_sudut_segitiga P4:9:167:dua_sudut,perbandingan P5:9:167:dua_sudut,perbandingan
geometri-datar luas_segitiga_jajargenjang P4:10:293:jajargenjang,segitiga P5:10:293:jajargenjang,segitiga P6:10:293:jajargenjang,segitiga
geometri-datar sudut_pelurus_berpenyiku P4:5:189:balik_pelurus,balik_penyiku,pelurus,penyiku,tiga_kali P5:5:189:balik_pelurus,balik_penyiku,pelurus,penyiku,tiga_kali
geometri-datar lingkaran_keliling_luas P5:4:177:keliling,luas P6:4:177:keliling,luas
geometri-datar luas_arsiran P5:2:196:jalan_pinggir,persegi_titik_tengah P6:2:196:jalan_pinggir,persegi_titik_tengah
geometri-datar luas_segiempat_lain P5:3:281:balik_diagonal,ketupat_layang,trapesium P6:3:281:balik_diagonal,ketupat_layang,trapesium
geometri-datar sudut_luar_segitiga P5:5:273:- P6:5:273:-
geometri-datar juring P6:4:225:keliling_juring,luas_juring
geometri-datar perbandingan_ukuran P6:3:201:keliling,luas,volume
geometri-ruang luas_permukaan P5:7:213:balok_LP,balok_cari_p,kubus_LP,kubus_cari_s,tabung_LP,tabung_cari_t P6:7:213:balok_LP,balok_cari_p,kubus_LP,kubus_cari_s,tabung_LP,tabung_cari_t
geometri-ruang unsur_bangun P5:36:135:- P6:36:135:-
geometri-ruang volume_kubus_balok P5:4:176:balok_cari_V,balok_cari_p,kubus_cari_V,kubus_cari_s P6:4:176:balok_cari_V,balok_cari_p,kubus_cari_V,kubus_cari_s
geometri-ruang volume_prisma_tabung P5:6:290:prisma_V,prisma_balik,tabung_V,tabung_balik P6:6:290:prisma_V,prisma_balik,tabung_V,tabung_balik
geometri-ruang jaring_jaring P6:1:297:-
geometri-ruang kubus_dicat P6:8:160:-
geometri-ruang perbandingan_volume P6:3:205:balok_V_baru,cari_V_baru,cari_k
kombinatorik aturan_kali P5:5:199:-
kombinatorik aturan_tambah P5:5:247:-
kombinatorik inklusi_eksklusi_2 P5:5:300:- P6:5:300:-
kombinatorik jabat_tangan P5:5:179:-
kombinatorik susun_bilangan P5:6:224:dengan_nol,tanpa_nol
kombinatorik susun_bilangan_syarat P5:4:237:genap,lebih_dari P6:4:237:genap,lebih_dari
kombinatorik jalur_petak P6:1:186:-
kombinatorik kombinasi_pilih P6:299:300:-
kombinatorik permutasi_blok P6:300:300:-
kombinatorik permutasi_urutan P6:300:300:-
kombinatorik sarang_merpati P6:1:250:-
logika benar_salah_pengandaian P3:292:300:bekal,warna P5:293:300:bekal,warna P6:293:300:bekal,warna
logika soal_uang P3:2:174:- P5:2:242:- P6:2:242:-
logika soal_umur P3:2:161:- P6:2:227:-
logika tabel_penalaran P3:233:233:- P5:236:236:- P6:236:236:-
logika jumlah_selisih P5:2:268:- P6:2:268:-
logika dua_besaran_selisih P6:2:234:-
pengukuran jam_menit_detik P4:8:298:detik_ke_jam,detik_ke_menit,durasi_ke_detik,durasi_ke_menit,jam_ke_detik,jam_ke_menit,menit_ke_detik,menit_ke_jam P5:8:298:detik_ke_jam,detik_ke_menit,durasi_ke_detik,durasi_ke_menit,jam_ke_detik,jam_ke_menit,menit_ke_detik,menit_ke_jam P6:8:298:detik_ke_jam,detik_ke_menit,durasi_ke_detik,durasi_ke_menit,jam_ke_detik,jam_ke_menit,menit_ke_detik,menit_ke_jam
pengukuran jam_selesai P4:3:300:cari_durasi,cari_mulai,cari_selesai P5:3:300:cari_durasi,cari_mulai,cari_selesai P6:3:300:cari_durasi,cari_mulai,cari_selesai
pengukuran satuan_kuantitas P4:30:242:- P5:30:275:- P6:30:275:-
pengukuran satuan_waktu_lama P4:10:246:abad_ke_dasawarsa,abad_ke_tahun,dasawarsa_ke_tahun,lustrum_ke_tahun,tahun_ke_abad,tahun_ke_dasawarsa,tahun_ke_lustrum,tahun_ke_windu,windu_ke_lustrum,windu_ke_tahun P5:10:246:abad_ke_dasawarsa,abad_ke_tahun,dasawarsa_ke_tahun,lustrum_ke_tahun,tahun_ke_abad,tahun_ke_dasawarsa,tahun_ke_lustrum,tahun_ke_windu,windu_ke_lustrum,windu_ke_tahun P6:10:246:abad_ke_dasawarsa,abad_ke_tahun,dasawarsa_ke_tahun,lustrum_ke_tahun,tahun_ke_abad,tahun_ke_dasawarsa,tahun_ke_lustrum,tahun_ke_windu,windu_ke_lustrum,windu_ke_tahun
pengukuran tangga_satuan_campuran P4:16:299:- P5:78:300:- P6:78:300:-
pengukuran satuan_luas_volume P5:13:258:- P6:14:266:-
pengukuran skala_peta P5:3:252:cari_peta,cari_sebenarnya,cari_skala P6:3:252:cari_peta,cari_sebenarnya,cari_skala
pola-bilangan deret_aritmetika P3:1:55:- P4:1:66:- P5:1:75:- P6:1:95:-
pola-bilangan deret_aritmetika_turun P3:2:69:- P4:2:80:-
pola-bilangan deret_bertingkat P3:2:163:- P4:2:163:- P5:2:163:- P6:2:175:-
pola-bilangan deret_geometri P3:2:24:- P4:2:24:- P5:3:24:- P6:4:14:-
pola-bilangan deret_terbalik_aritmetika P3:1:147:- P4:1:194:- P5:1:215:- P6:1:233:-
pola-bilangan deret_terbalik_geometri P3:1:22:- P4:1:22:- P5:1:22:- P6:1:13:-
pola-bilangan jumlah_siklus P3:2:283:- P5:2:292:- P6:2:295:-
pola-bilangan korek_api P3:1:153:- P4:1:215:- P5:1:232:-
pola-bilangan siklus_hari P3:7:49:- P4:7:49:- P6:7:42:-
pola-bilangan siklus_huruf P3:32:213:- P4:32:244:- P5:32:268:-
pola-bilangan siklus_warna P3:282:299:-
pola-bilangan titik_segitiga P3:1:7:- P4:1:9:- P5:1:11:- P6:1:14:-
pola-bilangan sisa_bagi_siklus P4:61:287:- P5:61:292:- P6:61:298:-
pola-bilangan suku_ke_n P4:1:184:- P5:1:202:- P6:1:230:-
pola-bilangan pola_pecahan P5:1:36:- P6:1:36:-
pola-bilangan jumlah_deret P6:1:119:-
statistika diagram_batang_garis P3:3:300:baca,jumlah,selisih P4:9:300:baca,jumlah,selisih P5:9:300:baca,jumlah,selisih P6:9:300:baca,jumlah,selisih
statistika jangkauan_data P3:6:300:jangkauan,terbesar,terkecil P4:12:300:jangkauan,terbesar,terkecil
statistika median_modus P3:3:280:modus P4:13:300:median,modus P5:13:300:median,modus P6:13:300:median,modus
statistika piktogram P3:17:292:baca,selisih,total P4:17:299:baca,selisih,total
statistika tabel_turus P3:24:300:baca,jumlah,terbanyak P4:24:300:baca,jumlah,terbanyak
statistika rata_rata P4:12:300:cari_data_ke_n,cari_rata P5:12:300:cari_data_ke_n,cari_rata P6:12:300:cari_data_ke_n,cari_rata
statistika diagram_lingkaran P5:2:268:cari_nilai,cari_sudut P6:2:268:cari_nilai,cari_sudut
statistika rata_rata_gabungan P5:1:300:- P6:1:300:-
teori-bilangan keterbagian P4:1:299:- P5:1:300:- P6:1:300:-
teori-bilangan paritas P4:2:185:- P5:2:185:-
teori-bilangan sisa_pembagian P4:1:293:- P5:1:293:- P6:1:293:-
teori-bilangan gauss_deret P5:1:185:- P6:1:185:-
teori-bilangan kpk_dua_bilangan P5:5:299:- P6:5:299:-
teori-bilangan prima_faktorisasi P5:1:276:- P6:1:290:-
teori-bilangan angka_satuan_pangkat P6:1:220:-
teori-bilangan fpb_kpk_hubungan P6:1:299:-
teori-bilangan banyak_kelipatan P4:1:300:- P5:1:300:-
teori-bilangan sisa_operasi P4:2:251:jumlah,kali P5:2:283:jumlah,kali
teori-bilangan banyak_prima P4:1:264:- P5:1:292:-
teori-bilangan jumlah_kelipatan P4:1:279:- P5:1:294:-
"""

# topik level panjang_bawaan jenis_minimum. Tidak mengubah komposisi yang disetujui.
_LEMBAR = """
bilangan-dasar P1 10 1
bilangan-dasar P2 10 1
bilangan-sekolah P3 10 5
bilangan-sekolah P4 10 5
bilangan-sekolah P5 10 5
matematika-awal P1 10 6
matematika-awal P2 10 9
matematika-awal P3 10 2
matematika-awal P4 10 3
matematika-awal P5 10 4
matematika-awal P6 10 3
cek-blueprint P1 9 9
cek-blueprint P2 8 8
cek-blueprint P3 10 10
cek-blueprint P4 7 7
cek-blueprint P5 5 5
cek-blueprint P6 5 5
berhitung-sekolah P3 8 4
berhitung-sekolah P4 8 4
aritmatika-lanjut P5 10 7
aritmatika-lanjut P6 10 10
aritmetika-dasar P5 10 7
aritmetika-dasar P6 10 7
geometri-datar P3 8 3
geometri-datar P4 8 4
geometri-datar P5 10 8
geometri-datar P6 10 8
geometri-ruang P5 10 4
geometri-ruang P6 10 7
kombinatorik P5 10 6
kombinatorik P6 10 7
logika P3 10 4
logika P5 10 4
logika P6 10 6
pengukuran P4 10 5
pengukuran P5 10 7
pengukuran P6 10 7
pola-bilangan P3 12 12
pola-bilangan P4 12 12
pola-bilangan P5 12 12
pola-bilangan P6 12 12
statistika P3 10 5
statistika P4 10 6
statistika P5 10 5
statistika P6 10 5
teori-bilangan P4 10 7
teori-bilangan P5 10 10
teori-bilangan P6 10 7
"""

# Keputusan existing README dan test_latar_teori_bilangan; bukan izin baru
# untuk menyebut semua satu-bentuk sah. Lantai numerik tetap dijaga per level.
HITUNG_MURNI = frozenset({
    "tambah_dasar",  # Penjumlahan teks saja, keputusan pengguna 30 Okt 2026.
    "kurang_dasar", "bilangan_hilang",  # Batch 2 (6 Nov 2026): hitung murni teks saja.
    "nilai_tempat", "bandingkan_bilangan",  # Batch 2 tahap 2: teks saja.
    "fpb_dua_bilangan", "operasi_berkurung", "pecahan_kali_bagi",
    "pecahan_operasi_campuran", "urut_pecahan_desimal_persen", "urutan_operasi_1",
    "keterbagian", "sisa_pembagian", "paritas", "prima_faktorisasi",
    "gauss_deret", "angka_satuan_pangkat", "fpb_kpk_hubungan",
    # Empat jenis hitung murni dipilih pemilik untuk Batch 1, bukan utang bentuk.
    "banyak_kelipatan", "sisa_operasi", "banyak_prima", "jumlah_kelipatan",
})
# Semua nama lain memakai lantai provisional, bukan otomatis UTANG_BENTUK.
# Keputusan pemilik untuk klasifikasi tambahan/target baru tetap diperlukan.
ALASAN_RUANG = {
    "tambah_dasar": "Domain sah P1=45/P2=145; >=90% dalam 500 seed diuji enumerator, bukan variasi nama/benda.",
    "kurang_dasar": "Domain sah P1=55/P2=100; seed 0..299 mengukur 55/96; diuji enumerator, bukan variasi nama/benda.",
    "nilai_tempat": "Domain sah P1=20/P2=237 (bilangan 11..99 menurut bentuk); seed 0..299 mengukur 20/176; diuji enumerator.",
    "titik_segitiga": "Batas gambar per level terdokumentasi; jangan perlebar demi hitungan.",
    "deret_geometri": "Rasio/awal dan plafon nilai membatasi support; README.",
    "deret_terbalik_geometri": "Posisi dan plafon 4000 membatasi awal; README.",
    "pola_pecahan": "Pembilang 1..4, beda 1..3, penyebut terbatas menjaga pecahan sejati.",
    "unsur_bangun": "Separuh undian ke 18 kombinasi dasar; 135 sampel bukan kardinalitas support.",
    "deret_aritmetika": "Awal 2..12 dikali pool beda; jumlah isian/tampil tetap per level.",
    "deret_aritmetika_turun": "Pool beda x panjang 4/5 x tujuh pengali awal.",
    "deret_terbalik_aritmetika": "Awal/beda/posisi terbatas; 147 sampel bukan batas matematis.",
    "siklus_hari": "Tujuh hari dikali pool 6/7 jarak hari; support 42/49.",
    "jumlah_deret": "P6 awal 1..9 x empat beda x empat panjang; 119 sampel dari support 144.",
    "kenali_bentuk": "Domain sah P1=19/P2=26 (ciri, benda, banyak sisi per himpunan bangun); seed 0..299 menutup seluruh domain; diuji enumerator, bukan variasi nama/benda.",
    "pola_posisi": "Domain sah P2=124 (pola 40, urutan 24, kiri_kanan 36, atas_bawah 24: himpunan kata, antrean, dan benda per varian); seed 0..299 menutup sebagian besar domain; diuji enumerator, bukan variasi nama/benda.",
    "pecahan_setengah": "Domain sah P2=84 (jumlah benda genap 6..20 untuk separuh, kelipatan 4 sampai 40 untuk seperempat, tiga cerita, dua pecahan x tiga benda untuk potong_sama); seed 0..299 mengukur 83; diuji enumerator, angka tidak diperlebar demi hitungan.",
    "ukur_konversi_awal": "Domain sah P3=198 (m/cm/kg/g kecil, 9 nilai per varian; sisa_potong 9x3 benda; jumlah_campur 5x9x3 benda); sampler memilih varian seragam, seed 0..299 mengukur 92; angka tidak dilebarkan demi hitungan; diuji enumerator.",
    "bandingkan_ciri_bangun": "Domain sah P5=38 (fakta bangun datar baku: sumbu 5, sisi sejajar 6, sudut siku 4, selisih 23 pasang); sampler memilih varian seragam, seed 0..299 menutup seluruh domain; fakta terbatas jumlah bangun yang tak diperdebatkan; diuji enumerator.",
    "peluang_dasar": "Domain sah P6=109 (36 urutan jumlah bola x arah, 24 kepastian, 21 syarat dadu/kartu, 28 pasangan jumlah bola berpecahan sederhana); seed 0..299 mengukur 103; diuji enumerator, bukan variasi nama/benda.",
    "bilang_benda_awal": "Domain sah P1=166 (bilangan 1..10 saja; hitung 10x4, sama_banyak 10x2x4, tujuh varian); sampler memilih varian seragam, seed 0..299 mengukur 107 tanda tangan; angka tidak dilebarkan demi hitungan (bab K1 B1 hanya sampai 10); diuji enumerator.",
    "unsur_bangun_datar": "Domain sah P3=57 (sisi 5x3, sudut 5x3, sudut siku 3x3, pasang sejajar 2x3, pasang tegak lurus 2x3, istilah 2x3 gaya kalimat); sampler memilih varian seragam, seed 0..299 menutup seluruh domain; fakta bangun datar baku terbatas dan tak diperdebatkan; diuji enumerator.",
    "baca_jam_awal": "Domain sah P2=244 (jam penuh 12, setengah jam 12, jam kemudian 11 jam mulai x 4 lama, kegiatan selesai 4 kegiatan x 11 x 4; jam mulai 12 dikeluarkan dari dua varian hitung karena kunci akan sama dengan lama yang tertulis); sampler memilih varian seragam, seed 0..299 mengukur 123 tanda tangan; jam hanya 1..12 dan jam penuh/setengah (CP K2); diuji enumerator.",
    "pecahan_baca_penyebut": "Domain sah P3=120 (kelas 3: penyebut 3..12, pembilang 1..q-1, q != 2p, dua varian); seed 0..299 mengukur 106; P4 190; disetujui Pemilik 30 Nov 2026; angka tidak dilebarkan demi hitungan; diuji test_parameter_variants.",
    "satuan_baku_ingat": "Domain sah P3=103 (batas 1.000 kelas 3, pasangan m-cm, jam-menit, menit-detik, hari-jam, tahun-bulan, pengecoh kali sepuluh diganti faktor saja; keputusan Pemilik 30 Nov 2026); seed 0..299 mengukur 87. Domain sah P4=125 (kunci dan semua pengecoh <= 10.000, batas bilangan kelas 4: km/kg/liter hanya n=1, m-cm 10, jam-menit dan menit-detik 16, hari-jam dan tahun-bulan 40); revisi isi Pemilik 29 Nov 2026; seed 0..299 mengukur 92; angka tidak dilebarkan demi hitungan; diuji test_cek_blueprint.",
    "desimal_persen_ingat": "Domain sah P5=16 (tiga varian atas tabel pecahan baku 1/2, 1/4, 3/4, 1/5, 2/5, 1/10; 1/10 hanya di varian desimal karena pengecohnya bertabrakan); tingkat 1 Mengingat memang hafalan fakta baku, disetujui Pemilik 29 Nov 2026; diuji test_cek_blueprint.",
    "pola_bangun_awal": "Domain sah P1=168 (24 urutan empat bangun fase A x panjang tampil 5..11); seed 0..299 mengukur 137 tanda tangan; jenis disetujui Pemilik 30 Nov 2026; bangun tidak ditambah demi hitungan; diuji test_parameter_variants.",
    "bangun_gabung_awal": "Domain sah P2=12 (empat susunan bangun x n 2..5, dikurangi pasangan yang membuat dua jawaban sama; kunci sampai 20 lewat penjumlahan berulang, tanpa perkalian fase B); seed 0..299 menutup seluruh domain; jenis disetujui Pemilik 30 Nov 2026; angka tidak dilebarkan demi hitungan; diuji test_parameter_variants.",
    "kali_bagi_sekolah": "Fakta P3 kali 2..10 x 2..10 dan bagi padanannya: domain sah 161; seed 0..299 mengukur 144; diuji enumerator.",
}
# Utang lama P4 tetap lunas. Matematika-awal P6 (2,25 -> 1,86 setelah perluasan v2) dilunasi dan dihapus.
UTANG_LEMBAR = {
    ("bilangan-dasar", "P1"): (10.0, "writer bawaan (OSN_DASAR_LENGKAP=0) hanya tambah_dasar; campuran menyusul"),
    ("bilangan-dasar", "P2"): (10.0, "writer bawaan (OSN_DASAR_LENGKAP=0) hanya tambah_dasar; campuran menyusul"),
}
POLA_ANGKA = re.compile(r"\d+(?:[.,]\d+)?")


def _baseline():
    hasil = {}
    for baris in _DATA.strip().splitlines():
        topik, tid, *level = baris.split()
        for kolom in level:
            lv, bentuk, tanda, varian = kolom.split(":")
            kunci = (topik, lv, tid)
            assert kunci not in hasil, ("baseline duplikat", kunci)
            hasil[kunci] = (int(bentuk), int(tanda), frozenset(varian.split(",")))
    return hasil


BASELINE = _baseline()
LEMBAR = {(t, lv): (int(n), int(j)) for t, lv, n, j in (b.split() for b in _LEMBAR.strip().splitlines())}
# Per kelompok yang memiliki varian, status yang sama berlaku pada tiap varian.
# Mapping hasil triage administratif bukan audit semantik terhadap 91 template lain.
POSISI_TERUJI = {("keterbagian", "-"), ("median_modus", "modus")}


def _kerangka(teks):
    return " ".join(POLA_ANGKA.sub("#", teks).split())


def _pasangan():
    for nama in topics.daftar_topik():
        if nama == "campuran":
            continue
        paket = topics.ambil(nama)
        for level, urutan in paket.komposisi.items():
            for tid in sorted(set(urutan)):
                yield (nama, level, tid), paket


def _ukur(paket, level, tid):
    bentuk, tanda, varian = set(), set(), set()
    for seed in range(300):
        soal = generator._soal_layak(paket, tid, random.Random(seed), level)
        bentuk.add(_kerangka(soal.teks))
        tanda.add(soal.tanda_tangan)
        varian.add(str(soal.parameter.get("varian", "-")))
    return len(bentuk), len(tanda), frozenset(varian)


def _ukur_katalog():
    return {k: _ukur(paket, k[1], k[2]) for k, paket in _pasangan()}


@pytest.fixture(autouse=True)
def _sakelar_bilangan_sekolah_hidup(monkeypatch):
    """Baseline menyapu semua topik terdaftar; pembuatan lembar bilangan-sekolah di balik sakelar."""
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "1")
    monkeypatch.setenv("OSN_CEK_BLUEPRINT", "1")


@pytest.fixture(scope="module", params=("1", "2"))
def pengukuran(request):
    assert versi_generator_baru() == 2, "baseline hanya untuk writer matematika v2"
    # Baseline struktural yang sama wajib ditahan pada writer warisan DAN
    # koreksi katalog; tidak menurunkan lantai saat aturan palsu dibuang.
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("OSN_KATALOG_VERSI", request.param)
        return _ukur_katalog()


def test_g1_katalog_dan_varian_wajib_tercatat(pengukuran):
    assert set(pengukuran) == set(BASELINE), "kelompok baru/hilang memerlukan triage baseline"
    for k, (_, _, varian) in pengukuran.items():
        assert varian == BASELINE[k][2], ("varian baru/hilang memerlukan triage", k)
    # Selain struktur berikut statusnya masih pending; jangan sebut audit lengkap.
    assert all(any(k[2] == tid and varian in b[2] for k, b in BASELINE.items()) for tid, varian in POSISI_TERUJI)


@pytest.mark.parametrize("level", ("P4", "P5", "P6"))
def test_g1_posisi_keterbagian(level):
    _cek_keterbagian(level)


@pytest.mark.parametrize("level", ("P3", "P4", "P5", "P6"))
def test_g1_posisi_modus(level):
    _cek_modus(level)


def test_g2_bentuk_tidak_turun(pengukuran):
    assert HITUNG_MURNI <= {k[2] for k in BASELINE}
    for k, (bentuk, _, _) in pengukuran.items():
        assert bentuk >= BASELINE[k][0], ("bentuk turun", k, bentuk, BASELINE[k][0])


def test_g2_jumlah_jenis_per_level_tidak_turun():
    aktual = {(nama, level): paket for (nama, level, _), paket in _pasangan()}
    assert set(aktual) == set(LEMBAR), "topik/level baru memerlukan triage lembar"
    for k, paket in aktual.items():
        assert len(set(paket.komposisi_untuk(k[1]))) >= LEMBAR[k][1], ("jenis turun", k)


def test_g3_ruang_parameter_tidak_turun(pengukuran):
    sempit = {k[2] for k, (_, n, _) in BASELINE.items() if n < 150}
    assert sempit == set(ALASAN_RUANG), "triage seluruh baseline <150, bukan hanya 14 hasil cetak pertama"
    assert all(alasan.strip() for alasan in ALASAN_RUANG.values())
    for k, (_, tanda, _) in pengukuran.items():
        assert tanda >= BASELINE[k][1], ("ruang parameter turun", k, tanda, BASELINE[k][1])


def test_g4_konsentrasi_lembar_bawaan():
    for (nama, level), (panjang, _) in LEMBAR.items():
        maksimum = []
        for seed in range(100):
            soal = generator.buat_lembar(seed, level=level, topik=nama).soal
            assert len(soal) == panjang, ("panjang lembar berubah", nama, level)
            maksimum.append(max(Counter(_kerangka(s.teks) for s in soal).values()))
        nilai = sum(maksimum) / len(maksimum)
        batas = UTANG_LEMBAR.get((nama, level), (2.1, ""))[0]
        assert nilai <= batas, ("konsentrasi naik", nama, level, nilai, batas)
    for k, (batas, alasan) in UTANG_LEMBAR.items():
        assert k in LEMBAR and alasan.strip() and batas > 2.1


# Mutation in-memory melalui jalur generator sungguhan; monkeypatch memulihkan
# sesudah setiap test. Tidak menulis source, DB, ataupun memanggil provider.
def test_mutation_g1_rotasi_nol_dengan_kunci_tetap_sah(monkeypatch):
    paket = topics.ambil("teori-bilangan")
    asli = paket.parameter_untuk

    def rusak(tid, rng, level):
        p = asli(tid, rng, level)
        if tid == "keterbagian":
            nilai = [p[k] for k in ("a", "b", "c")]
            nilai = nilai[p["jawab"]:] + nilai[:p["jawab"]]
            p.update(zip(("a", "b", "c"), nilai))
            p["jawab"] = 0
        return p

    monkeypatch.setitem(topics.PAKET, paket.id, replace(paket, parameter_untuk=rusak))
    with pytest.raises(AssertionError, match="Counter"):
        test_g1_posisi_keterbagian("P4")


def test_mutation_g1_modus_tanpa_shuffle(monkeypatch):
    monkeypatch.setattr(random.Random, "shuffle", lambda self, data: None)
    with pytest.raises(AssertionError, match="P3"):
        test_g1_posisi_modus("P3")


def test_mutation_g1_template_baru_tanpa_baseline(monkeypatch):
    paket = topics.ambil("teori-bilangan")
    fn, param = paket.templates["keterbagian"], paket.parameter_untuk
    baru = "baru_tanpa_triage"
    paket = replace(
        paket,
        templates={**paket.templates, baru: lambda **p: replace(fn(**p), template_id=baru)},
        komposisi={**paket.komposisi, "P4": paket.komposisi["P4"] + (baru,)},
        parameter_untuk=lambda tid, rng, lv: param("keterbagian" if tid == baru else tid, rng, lv),
    )
    monkeypatch.setitem(topics.PAKET, paket.id, paket)
    # Template sintetis benar-benar menghasilkan soal sah; yang gagal adalah
    # coverage, bukan import, sampler tidak dikenal, atau struktur fixture.
    k = (paket.id, "P4", baru)
    aktual = _ukur_katalog()
    assert k in aktual and aktual[k][0] == 1
    with pytest.raises(AssertionError, match="kelompok baru/hilang"):
        test_g1_katalog_dan_varian_wajib_tercatat(aktual)


def test_g2_satu_bentuk_hitung_murni_tetap_diterima(pengukuran):
    k = ("teori-bilangan", "P4", "keterbagian")
    assert k[2] in HITUNG_MURNI and pengukuran[k][0] == 1
    test_g2_bentuk_tidak_turun({k: pengukuran[k]})


def test_mutation_g2_bentuk_kpk_runtuh(monkeypatch):
    import topic_number_theory
    monkeypatch.setattr(topic_number_theory, "putar", lambda pilihan, *angka: pilihan[0])
    k = ("teori-bilangan", "P5", "kpk_dua_bilangan")
    aktual = {k: _ukur(topics.ambil(k[0]), k[1], k[2])}
    with pytest.raises(AssertionError, match="bentuk turun"):
        test_g2_bentuk_tidak_turun(aktual)


def test_mutation_g3_sampler_runtuh(monkeypatch):
    paket = topics.ambil("teori-bilangan")
    asli = paket.parameter_untuk
    paket = replace(paket, parameter_untuk=lambda tid, rng, lv: asli(tid, random.Random(0), lv))
    monkeypatch.setitem(topics.PAKET, paket.id, paket)
    k = (paket.id, "P4", "keterbagian")
    with pytest.raises(AssertionError, match="ruang parameter turun"):
        test_g3_ruang_parameter_tidak_turun({k: _ukur(paket, k[1], k[2])})


def test_mutation_g2_jenis_turun_dan_g4_terkonsentrasi(monkeypatch):
    paket = topics.ambil("teori-bilangan")
    monkeypatch.setitem(paket.komposisi, "P4", ("keterbagian",) * 10)
    with pytest.raises(AssertionError, match="jenis turun"):
        test_g2_jumlah_jenis_per_level_tidak_turun()
    with pytest.raises(AssertionError, match="konsentrasi naik"):
        test_g4_konsentrasi_lembar_bawaan()


def test_mutation_g4_panjang_lembar_tidak_boleh_dipangkas(monkeypatch):
    asli = generator.buat_lembar

    def pangkas(*args, **kwargs):
        lembar = asli(*args, **kwargs)
        return replace(lembar, soal=lembar.soal[:1])

    monkeypatch.setattr(generator, "buat_lembar", pangkas)
    with pytest.raises(AssertionError, match="panjang lembar berubah"):
        test_g4_konsentrasi_lembar_bawaan()
