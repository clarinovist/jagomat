"""Render admin jadwal Paket Belajar: daftar kelompok, detail kelompok, penempatan, dan 8 pertemuan.

Murni render (tanpa DB/HTTP). Semua nilai dinamis di-escape; tidak ada nama anak, kontak, atau isi berkas.
Token CSRF/tinjauan disuntik pemanggil per aksi; tanpa sandi ulang karena ini penjadwalan, bukan aksi uang.
"""
from __future__ import annotations

import html
from datetime import datetime
from typing import Dict, Iterable, Mapping, Optional, Sequence

import admin_labels as L
import admin_pola
import admin_verifikasi_pages as vp
import jadwal_dasar as jd
import jadwal_libur as libur
import jadwal_mini_pola as pola
from pesanan_transfer_pages import waktu_wib

RUTE_KELOMPOK = "/admin/kelas/kelompok"
# Halaman daftar kelompok = butir menu "Kelompok Mini".
RUTE_DAFTAR = "/admin/kelas"
JUDUL_DAFTAR = "Kelompok Mini"
# Jadwal ringkas (hari & jam WIB) dan kotak kursi masuk tabel supaya satu kelompok terbaca tanpa membuka detail.
KEPALA_DAFTAR = ("Kelompok", "Guru", "Jadwal", "Kursi", "Pertemuan berikut", "Aksi")
HARI_WIB = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
COPY_JADWAL_KOSONG = "Belum dijadwalkan"
COPY_KE_BERIKUT = "pertemuan ke-%d"
COPY_KELAS = "kelas %s"
COPY_PRATINJAU = "Pratinjau pertemuan"
# Filter GET daftar kelompok; hanya yang datanya memang sudah dibaca (terisi/kuota dan daftar tunggu).
FILTER_MINI = (("semua", "Semua"), ("kursi", "Ada kursi"), ("penuh", "Penuh"),
               ("tunggu", "Ada daftar tunggu"))
FILTER_MINI_SAH = frozenset(kode for kode, _label in FILTER_MINI)
COPY_KOSONG = "Belum ada kelompok Mini"
COPY_KOSONG_SARING = "Tidak ada kelompok di filter ini"
COPY_KOSONG_LANGKAH = "Buat kelompok pertama supaya anak Mini Class bisa ditempatkan."
COPY_GANTI_FILTER = "Ganti filter."
COPY_BUAT_TOMBOL = "+ Buat kelompok"
RUTE_BUAT = RUTE_DAFTAR + "?buat=1"
JUDUL_BUAT = "Buat kelompok Mini"
SUBJUDUL_BUAT = "8 pertemuan dibuat otomatis, dua kali seminggu selama empat minggu."
KUOTA_PILIHAN = (5, 4, 3)
KUOTA_BAWAAN = 5
COPY_MENUNGGU = "%d menunggu"
SUBJUDUL_DAFTAR = "Kelompok Mini Class: maksimal 5 anak, satu guru, 8 pertemuan dua kali seminggu."
COPY_TANPA_GURU = "Belum ada akun guru aktif. Tambah akun guru dulu sebelum menjadwalkan."
COPY_KUOTA_PENUH = ("Semua kelompok sudah penuh, selesai, atau ditutup (pendaftaran ditutup setelah dua pertemuan "
                    "mulai); buat kelompok baru atau lepaskan anggota.")
COPY_BENTROK_SESI = "Bentrok dengan jadwal guru lain"
COPY_BENTROK_PERINGATAN = ("Guru ini punya pertemuan lain di jam yang sama; periksa dan geser bila perlu. "
                           "Penyimpanan tidak diblokir.")
COPY_BENTROK_KOLOM = "Bentrok jadwal guru: %d pertemuan"
COPY_LUAR_JAM_SESI = "Di luar jam tetap guru"
COPY_LUAR_JAM_PERINGATAN = ("Ada pertemuan di luar jam tetap guru. "
                            "Jadwal tetap hanya acuan; penyimpanan tidak diblokir.")
RUTE_TUNGGU_HAPUS = RUTE_KELOMPOK + "/tunggu/hapus"
RUTE_PINDAH = "/admin/kelas/penempatan/pindah"
COPY_PINDAH_RINGKAS = "Pindah kelompok…"
COPY_PINDAH_PILIH = "Pilih kelompok tujuan"
COPY_PINDAH_TOMBOL = "Pindahkan"
COPY_PINDAH_KONFIRMASI = ("Pindahkan anak ini ke kelompok terpilih? Sisa pertemuan mengikuti kelompok baru; pertemuan yang "
                          "sudah berlangsung tetap tercatat. Pesan untuk orang tua masuk antrean Pesan WhatsApp.")
COPY_PINDAH_CATATAN = "Sisa sesi ikut pindah; orang tua mendapat pesan. Hanya kelompok dengan kursi kosong yang tampil."
COPY_PINDAH_KOSONG = "Tidak ada kelompok lain yang masih punya kursi."
COPY_TEMPATKAN_TUNGGU = "Tempatkan"
COPY_TEMPATKAN_KONFIRMASI = ("Tempatkan anak ini ke kelompok terpilih sekarang? Penempatan langsung dilakukan admin; "
                             "anak tidak lagi ditawari kursi dari daftar tunggu.")
COPY_TEMPATKAN_CATATAN = ("Kursi kosong ditawarkan ke urutan pertama secara otomatis lewat antrean WA. Bila tidak dijawab "
                          "dalam 24 jam, tawaran pindah ke urutan berikutnya. Admin tetap bisa menawarkan manual.")
COPY_TUNGGU_JUDUL = "Daftar tunggu Mini Class"
KOLOM_TUNGGU = ("Urutan", "Anak", "Keadaan", "Aksi")
COPY_LIHAT_TAGIHAN = "Lihat tagihan"
RUTE_PESAN_WA = "/admin/kelas/pesan-wa"
COPY_TAWARKAN_KURSI = "Tawarkan kursi lain"
COPY_KEMAJUAN_SELESAI = "selesai"
COPY_KEMAJUAN_BERIKUT = "berikutnya"
COPY_KEMAJUAN_TERJADWAL = "terjadwal"
COPY_LAPORAN_TERKIRIM = "laporan terkirim"
COPY_TUNGGU_KOSONG_JUDUL = "Daftar tunggu kosong"
COPY_TUNGGU_KOSONG = "Anak masuk daftar tunggu bila memilih kelompok yang penuh."
COPY_TUNGGU_GAGAL = "Daftar tunggu belum bisa dibaca. Muat ulang halaman; penempatan tetap bisa dilakukan dari antrean."
COPY_HAPUS_TUNGGU = ("Hapus anak ini dari daftar tunggu? Orang tua harus masuk daftar lagi bila masih mau menunggu "
                     "kursi di kelompok ini.")
COPY_TUNGGU_DITEMPATKAN = "sudah ditempatkan"
COPY_TUNGGU_ANTRE = "menunggu kursi"
COPY_TAWARAN_BELUM = "Belum ditawarkan"
COPY_TAWARAN_DITAWARKAN = "Ditawarkan %s, batas %s"
COPY_TAWARAN_LEWAT = "Lewat batas"
# Kode keadaan tawaran sama dengan jadwal_tunggu_mini.KEADAAN_* (renderer tidak mengimpor modul DB).
TAWARAN_DITAWARKAN, TAWARAN_LEWAT = "ditawarkan", "lewat"
KUNCI_LUAR_JAM = "luar_jam"
STRIP = "—"
COPY_TANPA_KELOMPOK = "Belum ada kelompok Mini Class. Buat kelompok dulu di halaman antrean."
COPY_SESI_KOSONG = "Belum ada pertemuan."
COPY_TANPA_ANGGOTA = "Belum ada anggota."
COPY_TUGAS_BELUM = "tugas %d belum dikirim"
COPY_TUGAS_LENGKAP = "tugas lengkap"
COPY_TUGAS_KOSONG = "belum ada tugas"
COPY_BELUM_AKTIF = "Jadwal bisa dibuat setelah bukti transfer disetujui (paket aktif)."
COPY_LEPAS = ("Lepas penempatan anak ini? Private hanya bisa dilepas sebelum pertemuan pertama; sesinya ikut dihapus. "
              "Mini Class bisa dilepas kapan saja; sesi kelompok tetap milik kelompok. "
              "Perpanjangan tidak perlu dilepas dulu: penempatan lama yang aksesnya sudah berakhir dipensiunkan otomatis.")
COPY_BATAL = "Batalkan pertemuan ini? Pertemuan tetap tercatat sebagai dibatalkan dan bisa diaktifkan lagi."
COPY_BATAL_DETAIL = "Batalkan pertemuan"
COPY_AKTIFKAN = "Aktifkan lagi pertemuan yang dibatalkan ini?"
RUTE_JURNAL = "/admin/jadwal/jurnal/%d"
COPY_TAUTAN_JURNAL = "Jurnal dan kehadiran"
FORMAT_WAKTU_BAKU = "%Y-%m-%dT%H:%M:%S"

# Checker isian jadwal: hanya memberi masukan lebih awal. Aturan tetap yang dijalankan server
# (jadwal_tautan.periksa_tautan_meeting + jadwal_dasar.pertemuan_pertama + jadwal_store).
# Skrip ini digabung ke skrip berhash admin lewat `skrip_tambahan`, tanpa pustaka/SKRIP eksternal.
SKRIP_CEK_JADWAL = r"""
(function () {
  var pesan = {
    nama: "Nama kelompok wajib diisi, maksimal 80 karakter.",
    lokasi: "Tautan harus https://meet.google.com/kode atau https://...zoom.us/... tanpa spasi, port, atau tanda kutip.",
    guru: "Pilih guru yang masih aktif.",
    kuota: "Kuota harus bilangan bulat 1 sampai 5.",
    tanggal: "Tanggal mulai tidak sah (YYYY-MM-DD).",
    hari: "Pilih dua hari pertemuan yang berbeda.",
    tanggalHari: "Tanggal mulai harus jatuh pada Hari 1 atau Hari 2.",
    jam: "Jam mulai tidak sah (HH.MM).",
    lewat: "Waktu mulai sudah lewat. Pilih tanggal dan jam yang akan datang.",
    jauh: "Tanggal mulai terlalu jauh, maksimal 366 hari dari hari ini."
  };
  function tautanSah(teks) {
    if (!teks || teks.length > 200 || /[^\x21-\x7e]/.test(teks) || /[<>"'`\\]/.test(teks)) return false;
    var cocok = /^https:\/\/([^\/?#]+)([^\?#]*)/.exec(teks);
    if (!cocok) return false;
    var host = cocok[1].toLowerCase();
    if (host.indexOf("@") >= 0 || host.indexOf(":") >= 0) return false;
    if (host === "meet.google.com") return cocok[2].replace(/^\/+|\/+$/g, "").length > 0;
    return /^[a-z0-9.-]*zoom\.us$/.test(host) && /^[a-z0-9.-]+$/.test(host);
  }
  var NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"];
  var NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
  function hariKe(tgl) { return (tgl.getUTCDay() + 6) % 7; }
  function libur(form) {
    var peta = {};
    (form.getAttribute("data-libur-tetap") || "").split(";").forEach(function (butir) {
      var bagian = butir.split("=");
      if (bagian.length === 2) peta[bagian[0]] = bagian[1];
    });
    return peta;
  }
  function polaSah(form) {
    var h1 = form.querySelector('[name="hari1"]'), h2 = form.querySelector('[name="hari2"]');
    if (!h1 || !h2) return null;
    if (!/^[0-6]$/.test(h1.value) || !/^[0-6]$/.test(h2.value) || h1.value === h2.value) return false;
    return [Number(h1.value), Number(h2.value)];
  }
  function tanggalPertemuan(awal, pola) {
    var hasil = [], tgl = new Date(awal.getTime());
    while (hasil.length < 8) {
      if (pola.indexOf(hariKe(tgl)) >= 0) hasil.push(new Date(tgl.getTime()));
      tgl.setUTCDate(tgl.getUTCDate() + 1);
    }
    return hasil;
  }
  function pratinjau(form, nilai) {
    var daftar = form.querySelector("[data-pratinjau-jadwal]");
    if (!daftar) return null;
    var kartu = form.querySelector("[data-kartu-pratinjau]");
    while (daftar.firstChild) daftar.removeChild(daftar.firstChild);
    var pola = polaSah(form), awal = new Date(nilai + "T00:00:00Z");
    var sah = pola && !isNaN(awal.getTime()) && pola.indexOf(hariKe(awal)) >= 0;
    if (kartu) kartu.hidden = !sah;
    if (!sah) return [];
    var tanda = libur(form), teks = form.getAttribute("data-teks-libur") || "Libur nasional · cek ulang";
    var tanggalnya = tanggalPertemuan(awal, pola);
    tanggalnya.forEach(function (tgl, urut) {
      var iso = tgl.toISOString().slice(0, 10), nama = tanda[iso.slice(5)];
      var butir = document.createElement("li");
      butir.textContent = NAMA_HARI[hariKe(tgl)] + ", " + tgl.getUTCDate() + " " + NAMA_BULAN[tgl.getUTCMonth()] +
        " " + tgl.getUTCFullYear() + (nama ? " · " + teks + " (" + nama + ")" : "");
      if (nama) butir.className = "admin-pratinjau-libur";
      daftar.appendChild(butir);
    });
    return tanggalnya;
  }
  function ringkas(form) {
    var sasaran = form.querySelector("[data-ringkas-jadwal]");
    var tanggal = form.querySelector('[name="tanggal"]');
    if (!sasaran || !tanggal) return;
    var nilai = tanggal.value.trim();
    if (!/^\d{4}-\d{2}-\d{2}$/.test(nilai)) { sasaran.textContent = ""; pratinjau(form, nilai); return; }
    var daftar = pratinjau(form, nilai);
    var akhir = new Date(nilai + "T00:00:00Z");
    if (daftar && daftar.length) akhir = daftar[daftar.length - 1];
    else if (daftar === null) akhir.setUTCDate(akhir.getUTCDate() + 24);
    else { sasaran.textContent = ""; return; }
    sasaran.textContent = "Delapan pertemuan: " + nilai + " s.d. " + akhir.toISOString().slice(0, 10) +
      ". Pastikan semuanya masuk masa akses paket.";
  }
  var WIB_SELISIH_MS = 7 * 60 * 60 * 1000;
  var JAM_SAH = /^([01]\d|2[0-3]):[0-5]\d$/;
  function tanggalMulai(form) {
    var tanggal = form.querySelector('[name="tanggal"]'), pola = polaSah(form);
    if (!tanggal || !pola || !/^\d{4}-\d{2}-\d{2}$/.test(tanggal.value.trim())) return [];
    var awal = new Date(tanggal.value.trim() + "T00:00:00Z");
    return pola.indexOf(hariKe(awal)) >= 0 ? tanggalPertemuan(awal, pola) : [];
  }
  function sibukSemua(form) {
    var teks = form.getAttribute("data-sibuk");
    if (teks === null) return null;
    try { return JSON.parse(teks); } catch (galat) { return null; }
  }
  function bentrokSesi(tgl, jam, menit, sibuk) {
    var bagian = jam.split(":"), awal = Date.UTC(tgl.getUTCFullYear(), tgl.getUTCMonth(), tgl.getUTCDate(),
      Number(bagian[0]), Number(bagian[1])) - WIB_SELISIH_MS, akhir = awal + menit * 60000;
    return sibuk.some(function (rentang) {
      return Date.parse(rentang[0] + "Z") < akhir && awal < Date.parse(rentang[1] + "Z");
    });
  }
  function statusGuru(form) {
    var sasaran = form.querySelector("[data-status-guru]"), guru = form.querySelector('[name="guru_id"]');
    var jam = form.querySelector('[name="jam"]'), daftar = tanggalMulai(form);
    if (!sasaran || !guru || !jam) return;
    if (!guru.value || !daftar.length || !JAM_SAH.test(jam.value.trim())) { sasaran.textContent = ""; return; }
    var peta = sibukSemua(form), menit = Number(form.getAttribute("data-menit"));
    if (!peta || !(menit > 0)) { sasaran.textContent = "Jadwal guru belum bisa dicek. Muat ulang halaman."; return; }
    var sibuk = peta[guru.value] || [], nama = guru.options[guru.selectedIndex].textContent;
    var bentrok = daftar.filter(function (tgl) { return bentrokSesi(tgl, jam.value.trim(), menit, sibuk); }).length;
    sasaran.textContent = bentrok ? "Guru " + nama + " bentrok di " + bentrok + " dari " + daftar.length + " pertemuan."
      : "Guru " + nama + " kosong di semua jam ini.";
  }
  function periksa(form) {
    var galat = [], rusak = [];
    function tandai(field, pesanGalat) { if (field) { rusak.push(field); galat.push(pesanGalat); } }
    var nama = form.querySelector('[name="nama"]');
    if (nama && (!nama.value.trim() || nama.value.trim().length > 80)) tandai(nama, pesan.nama);
    var lokasi = form.querySelector('[name="lokasi"]');
    if (lokasi && !tautanSah(lokasi.value.trim())) tandai(lokasi, pesan.lokasi);
    var guru = form.querySelector('[name="guru_id"]');
    if (guru && !guru.value) tandai(guru, pesan.guru);
    var kuota = form.querySelector('[name="kuota"]');
    if (kuota && !/^[1-5]$/.test(kuota.value.trim())) tandai(kuota, pesan.kuota);
    var pola = polaSah(form);
    if (pola === false) tandai(form.querySelector('[name="hari2"]'), pesan.hari);
    var tanggal = form.querySelector('[name="tanggal"]');
    var jam = form.querySelector('[name="jam"]');
    var kini = form.getAttribute("data-sekarang") || "";
    if (tanggal) {
      var t = tanggal.value.trim();
      if (!/^\d{4}-\d{2}-\d{2}$/.test(t)) tandai(tanggal, pesan.tanggal);
      else if (kini && t < kini.slice(0, 10)) tandai(tanggal, pesan.lewat);
      else if (kini) {
        var batas = new Date(kini.slice(0, 10) + "T00:00:00Z");
        batas.setUTCDate(batas.getUTCDate() + 366);
        if (t > batas.toISOString().slice(0, 10)) tandai(tanggal, pesan.jauh);
      }
    }
    if (pola && tanggal && /^\d{4}-\d{2}-\d{2}$/.test(tanggal.value.trim()) &&
        pola.indexOf(hariKe(new Date(tanggal.value.trim() + "T00:00:00Z"))) < 0) tandai(tanggal, pesan.tanggalHari);
    if (jam && !/^([01]\d|2[0-3]):[0-5]\d$/.test(jam.value.trim())) tandai(jam, pesan.jam);
    if (tanggal && jam && kini && /^\d{4}-\d{2}-\d{2}$/.test(tanggal.value.trim()) &&
        /^([01]\d|2[0-3]):[0-5]\d$/.test(jam.value.trim()) && tanggal.value.trim() === kini.slice(0, 10) &&
        jam.value.trim() < kini.slice(11, 16)) tandai(jam, pesan.lewat);
    form.querySelectorAll("[aria-invalid]").forEach(function (field) { field.removeAttribute("aria-invalid"); });
    rusak.forEach(function (field) { field.setAttribute("aria-invalid", "true"); });
    var kotak = form.querySelector("[data-galat-jadwal]");
    if (!kotak) {
      kotak = document.createElement("p");
      kotak.setAttribute("data-galat-jadwal", "");
      kotak.className = "admin-kartu admin-galat";
      kotak.setAttribute("role", "alert");
      form.appendChild(kotak);
    }
    kotak.textContent = galat.length ? "Periksa isian: " + galat.join(" ") : "";
    kotak.hidden = !galat.length;
    return galat.length === 0;
  }
  document.querySelectorAll("form[data-cek-jadwal]").forEach(function (form) {
    ringkas(form);
    statusGuru(form);
    form.addEventListener("change", function () { ringkas(form); statusGuru(form); periksa(form); });
    form.addEventListener("submit", function (acara) {
      if (!periksa(form)) {
        acara.preventDefault();
        var pertama = form.querySelector('[aria-invalid="true"]');
        if (pertama) pertama.focus();
      }
    });
  });
})();
"""


def _data_sekarang(kini: str) -> str:
    """Waktu server dalam WIB untuk atribut `data-sekarang`; kosong bila pemanggil tidak menyediakannya."""
    if not kini:
        return ""
    tanggal, jam = jd.tanggal_jam_wib(kini)
    return tanggal + "T" + jam


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _opsi_guru(guru: Mapping[str, str], terpilih: str = "") -> str:
    opsi = ['<option value="">Pilih guru</option>']
    for akun, nama in sorted(guru.items(), key=lambda x: x[1].casefold()):
        opsi.append('<option value="%s"%s>%s</option>'
                    % (_e(akun), " selected" if akun == terpilih else "", _e(nama)))
    if terpilih and terpilih not in guru:
        opsi.append('<option value="%s" selected>Akun guru tidak aktif</option>' % _e(terpilih))
    return "".join(opsi)


def _hidden(token) -> str:
    return vp._hidden(token["csrf"], token["tinjauan"])


def _waktu(baku: Optional[str]) -> str:
    return STRIP if not baku else waktu_wib(baku)


def _peringatan_kelompok(kelompok: Mapping) -> str:
    """Teks peringatan bentrok per kelompok (angka dipaksa int); strip bila tidak ada."""
    jumlah = int(kelompok.get("bentrok", 0))
    return COPY_BENTROK_KOLOM % jumlah if jumlah > 0 else STRIP


def _peringatan_chip(kelompok: Mapping) -> str:
    """Chip peringatan bentrok di sel nama (kolom Peringatan dilebur ke sini, mockup L.mini); kosong bila tidak bentrok."""
    if int(kelompok.get("bentrok", 0)) <= 0:
        return ""
    return " " + admin_pola.chip(_peringatan_kelompok(kelompok), "perhatian")


def _opsi_hari() -> str:
    """Pilihan hari Senin..Minggu (nilai 0..6, sama dengan `date.weekday()`)."""
    return '<option value="">Pilih hari</option>' + "".join(
        '<option value="%d">%s</option>' % (nilai, _e(nama)) for nilai, nama in enumerate(pola.NAMA_HARI))


def _opsi_kuota() -> str:
    return "".join('<option value="%d"%s>%d</option>' % (nilai, " selected" if nilai == KUOTA_BAWAAN else "", nilai)
                   for nilai in KUOTA_PILIHAN)


def _jejak_buat() -> str:
    return '<p class="admin-meta"><a class="admin-tautan" href="%s">%s</a> &rsaquo; Buat kelompok</p>' % (
        RUTE_DAFTAR, _e(JUDUL_DAFTAR))


def _atribut_sibuk(sibuk_json: Optional[str]) -> str:
    """Atribut jam sibuk guru untuk skrip pratinjau; None = data tak terbaca (pratinjau bilang belum bisa dicek)."""
    return "" if sibuk_json is None else ' data-sibuk="%s"' % _e(sibuk_json)


def halaman_buat(token, guru: Mapping[str, str], kini: str = "", sibuk_json: Optional[str] = None,
                 menit: int = 0) -> str:
    """Layar penuh "Buat kelompok Mini" (mockup L.miniBaru): jejak, form di kiri, pratinjau 8 pertemuan di kanan.

    Field dan action sama dengan POST `/admin/kelas/kelompok`; pratinjau dan status guru diisi skrip cek jadwal.
    `sibuk_json`: jam sibuk per guru (JSON, baca saja); `menit`: lama satu pertemuan Mini.
    """
    if not guru:
        return _jejak_buat() + admin_pola.kosong(JUDUL_BUAT, COPY_TANPA_GURU)
    sekarang = _data_sekarang(kini)
    return _jejak_buat() + (
        '<form method="post" action="%s" class="admin-form-dua" data-cek-jadwal="1" data-sekarang="%s" '
        'data-libur-tetap="%s" data-teks-libur="%s" data-menit="%d"%s>%s'
        '<div class="admin-kartu admin-form-pendek">'
        '<label>Nama kelompok<input type="text" name="nama" required maxlength="80" autocomplete="off"></label>'
        '<div class="admin-form-baris"><label>Guru<select name="guru_id" required>%s</select></label>'
        '<label>Kuota<select name="kuota" required>%s</select></label></div>'
        '<label>Tautan Zoom atau Google Meet<input type="url" inputmode="url" name="lokasi" required maxlength="200" '
        'autocomplete="off" placeholder="https://..."></label>'
        '<div class="admin-form-baris"><label>Hari 1<select name="hari1" required>%s</select></label>'
        '<label>Hari 2<select name="hari2" required>%s</select></label>'
        '<label>Jam (WIB)<input type="time" name="jam" required></label>'
        '<label>Mulai<input type="date" name="tanggal" min="%s" required></label></div>'
        '<p class="admin-meta" data-ringkas-jadwal></p>'
        '<button class="admin-tombol" type="submit">Buat kelompok + 8 pertemuan</button></div>'
        '<section class="admin-kartu" data-kartu-pratinjau><h3>%s</h3>'
        '<ol class="admin-pratinjau" data-pratinjau-jadwal></ol>'
        '<p class="admin-meta" data-status-guru></p><p class="admin-meta">%s</p></section>'
        '</form>'
        % (RUTE_KELOMPOK, _e(sekarang), _e(libur.atribut_data()), _e(libur.COPY_LIBUR), menit,
           _atribut_sibuk(sibuk_json), _hidden(token),
           _opsi_guru(guru), _opsi_kuota(), _opsi_hari(), _opsi_hari(), _e(sekarang[:10]), _e(COPY_PRATINJAU),
           _e(libur.COPY_LIBUR_CATATAN)))



def _alamat_filter(kode: str) -> str:
    """Alamat chip filter daftar kelompok (GET, tanpa JS)."""
    return RUTE_DAFTAR if kode == "semua" else "%s?mini=%s" % (RUTE_DAFTAR, kode)


def _cocok_filter(kelompok: Mapping, kode: str, tunggu: Mapping) -> bool:
    if kode == "kursi":
        return kelompok["terisi"] < kelompok["kuota"]
    if kode == "penuh":
        return kelompok["terisi"] >= kelompok["kuota"]
    if kode == "tunggu":
        return int(tunggu.get(kelompok["id"], 0)) > 0
    return True


def _chip_filter(kode: str, label: str, jumlah: int, aktif: bool) -> str:
    return '<a class="admin-chip"%s href="%s">%s<span class="admin-cnt">%d</span></a>' % (
        ' aria-current="true"' if aktif else "", _e(_alamat_filter(kode)), _e(label), jumlah)


def _baris_saring(daftar: Sequence[Mapping], tunggu: Mapping, filter: str) -> str:
    """Chip Semua / Ada kursi / Penuh / Ada daftar tunggu; jumlah dihitung atas seluruh kelompok."""
    chip = "".join(_chip_filter(kode, label, sum(1 for b in daftar if _cocok_filter(b, kode, tunggu)), kode == filter)
                   for kode, label in FILTER_MINI)
    return '<nav class="admin-chip-baris" aria-label="Saring kelompok">%s</nav>' % chip


def jadwal_ringkas(kelompok: Mapping) -> str:
    """Hari dan jam WIB pertemuan kelompok (mis. "Sen & Kam 16.00"), dari pertemuan pertama yang sudah dibaca.

    Delapan pertemuan Mini selalu 2x seminggu, jadi dua pertemuan aktif pertama cukup untuk meringkas jadwal
    (`mulai_kedua`; tanpa itu dipakai offset lama 3 hari). Data tak terbaca = strip, bukan tebakan.
    """
    awal = kelompok.get("mulai_awal")
    if not awal:
        return STRIP
    try:
        _tanggal, jam = jd.tanggal_jam_wib(awal)
        hari = jd.tanggal_wib(awal).weekday()
        kedua = kelompok.get("mulai_kedua") or jd.delapan_pertemuan(awal)[1]
        hari_kedua = jd.tanggal_wib(kedua).weekday()
    except (ValueError, TypeError, KeyError, IndexError):
        return STRIP
    return "%s &amp; %s %s" % (HARI_WIB[hari], HARI_WIB[hari_kedua], jam.replace(":", "."))


def kotak_kursi(terisi, kuota) -> str:
    """Kotak kursi visual (CSS, tanpa JS) plus angka terisi/kuota; angka tetap terbaca pembaca layar."""
    try:
        isi, batas = max(0, int(terisi)), max(0, int(kuota))
    except (TypeError, ValueError):
        return STRIP
    kotak = "".join('<span class="admin-kursi%s"></span>' % (" admin-kursi-isi" if n < isi else "")
                    for n in range(batas))
    return ('<span class="admin-kursi-baris" aria-hidden="true">%s</span>'
            '<span class="admin-kursi-angka">%d/%d</span>' % (kotak, isi, batas))


def _ke_berikut(kelompok: Mapping, berikut_ke: Optional[Mapping[str, int]]) -> str:
    """Label "pertemuan ke-N" di bawah tanggal pertemuan berikut (mockup L.mini); kosong bila nomornya tak diketahui."""
    ke = (berikut_ke or {}).get(kelompok["id"])
    return '<small class="admin-kelompok-kecil">%s</small>' % _e(COPY_KE_BERIKUT % ke) if ke else ""


def label_kelas(tingkat: Iterable[Optional[int]]) -> str:
    """Label kelas anggota: satu kelas jadi "kelas 3", beragam jadi "kelas 4–5" (min–maks); kosong bila tak diketahui."""
    angka = sorted({t for t in tingkat if t is not None})
    if not angka:
        return ""
    rentang = str(angka[0]) if len(angka) == 1 else "%d–%d" % (angka[0], angka[-1])
    return COPY_KELAS % rentang


def _kelas_kecil(kelompok: Mapping, kelas_kelompok: Optional[Mapping[str, str]]) -> str:
    """Baris "kelas X" di bawah nama kelompok (mockup L.mini); kosong bila kelas anggota tidak diketahui."""
    label = (kelas_kelompok or {}).get(kelompok["id"])
    return '<small class="admin-kelompok-kecil">%s</small>' % _e(label) if label else ""


def _baris_kelompok(kelompok: Mapping, guru: Mapping[str, str], tunggu: Mapping,
                    berikut_ke: Optional[Mapping[str, int]] = None,
                    kelas_kelompok: Optional[Mapping[str, str]] = None) -> str:
    """Satu baris tabel kelompok dengan `data-l` (jadi kartu di lebar HP lewat `admin-tabel-kartu`)."""
    menunggu = int(tunggu.get(kelompok["id"], 0))
    kursi = kotak_kursi(kelompok["terisi"], kelompok["kuota"])
    if menunggu:
        kursi += " " + admin_pola.chip(COPY_MENUNGGU % menunggu, "perhatian")
    kursi = '<span class="admin-kursi-sisa">%s</span>' % kursi
    tautan = "%s?id=%s" % (RUTE_KELOMPOK, _e(kelompok["id"]))
    sel = (
        '<a class="admin-tautan admin-kelompok-nama" href="%s">%s</a>%s%s'
        % (tautan, _e(kelompok["nama"]), _kelas_kecil(kelompok, kelas_kelompok), _peringatan_chip(kelompok)),
        _e(guru.get(kelompok["guru_id"], "Akun guru tidak aktif")),
        jadwal_ringkas(kelompok),
        kursi,
        _e(_waktu(kelompok["berikut"])) + _ke_berikut(kelompok, berikut_ke),
        '<a class="admin-tombol admin-tombol-sekunder" href="%s">Buka</a>' % tautan,
    )
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (_e(label), isi)
                                    for label, isi in zip(KEPALA_DAFTAR, sel))


def _tabel_kelompok(baris: str) -> str:
    """Tabel daftar Mini tanpa judul kartu dan tanpa petunjuk geser (mockup L.mini); wrap tetap bisa digulir lewat keyboard."""
    kepala = "".join('<th scope="col">%s</th>' % _e(label) for label in KEPALA_DAFTAR)
    return ('<section class="admin-kartu admin-kartu-tabel">'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            '</div></section>' % (_e(JUDUL_DAFTAR), kepala, baris))


def _kelompok_kosong(guru: Mapping[str, str], filter: str) -> str:
    """Keadaan kosong (mockup L.mini): filter kosong hanya minta ganti filter; daftar kosong menawarkan buat kelompok."""
    if filter != "semua":
        return admin_pola.kosong(COPY_KOSONG_SARING, COPY_GANTI_FILTER)
    if not guru:
        return admin_pola.kosong(COPY_KOSONG, COPY_TANPA_GURU)
    tombol = '<a class="admin-tombol admin-tombol-kecil" href="%s">%s</a>' % (RUTE_BUAT, _e(COPY_BUAT_TOMBOL))
    return admin_pola.kosong(COPY_KOSONG, COPY_KOSONG_LANGKAH, tombol)


def aksi_kepala(guru: Mapping[str, str]) -> str:
    """Aksi kepala "+ Buat kelompok": tautan ke layar buat (GET ?buat=1); tanpa guru aktif tidak ada tombol."""
    if not guru:
        return ""
    return '<a class="admin-tombol" href="%s">%s</a>' % (RUTE_BUAT, _e(COPY_BUAT_TOMBOL))


def umpan_hasil(pesan: str) -> str:
    """Banner hasil PRG Setujui/Tolak (Kelompok Mini dan Jadwal Private); antrean bukti tetap di Kotak masuk."""
    if not pesan:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % _e(pesan)


def blok_daftar(daftar: Sequence[Mapping], guru: Mapping[str, str], token, *, filter: str = "semua",
                tunggu: Optional[Mapping] = None, berikut_ke: Optional[Mapping[str, int]] = None,
                kelas_kelompok: Optional[Mapping[str, str]] = None) -> str:
    """Daftar kelompok (chip filter GET) dan tabelnya; tombol buat kelompok ada di kepala halaman.

    `tunggu` = {kelompok_id: jumlah anak menunggu kursi} (`jadwal_tunggu_mini.hitung_per_kelompok`); `None`
    berarti belum/tidak terbaca, jadi chip "Ada daftar tunggu" menghitung 0 tanpa mengarang angka.
    """
    filter = filter if filter in FILTER_MINI_SAH else "semua"
    peta_tunggu = tunggu or {}
    tampil = [b for b in daftar if _cocok_filter(b, filter, peta_tunggu)]
    baris = "".join(_baris_kelompok(b, guru, peta_tunggu, berikut_ke, kelas_kelompok) for b in tampil)
    tabel = _tabel_kelompok(baris) if tampil else _kelompok_kosong(guru, filter)
    catatan = "<p class=\"admin-meta\">%s</p>" % _e(COPY_TANPA_GURU) if tampil and not guru else ""
    return "%s%s%s" % (_baris_saring(daftar, peta_tunggu, filter), tabel, catatan)


def _aksi_sesi(sesi: Mapping, token_ubah, token_batal, *, rinci: bool = False, kini: str = "") -> str:
    """Dua form aksi satu pertemuan (simpan waktu, batalkan/aktifkan) dalam satu baris.

    `rinci=True` membungkus keduanya dalam `<details>` "Ubah" dan menaruh pembatalan di kotak bahaya; field,
    action, token, dan teks konfirmasi tidak berubah.
    """
    dibatalkan = bool(sesi["dibatalkan"])
    tanggal, jam = jd.tanggal_jam_wib(sesi["mulai"])
    kelas_tombol = "admin-tombol" if dibatalkan else "admin-tombol admin-bahaya"
    ubah = (
        '<form method="post" action="/admin/kelas/pertemuan" class="admin-form-baris" '
        'data-cek-jadwal="1" data-sekarang="%s">%s'
        '<input type="hidden" name="pertemuan_id" value="%d">'
        '<input type="date" name="tanggal" value="%s" required>'
        '<input type="time" name="jam" value="%s" required>'
        '<button class="admin-tombol" type="submit">Simpan</button></form>'
        % (_e(_data_sekarang(kini)), _hidden(token_ubah), sesi["id"], _e(tanggal), _e(jam)))
    batal = (
        '<form method="post" action="/admin/kelas/pertemuan/batal" class="admin-form-baris" '
        'data-konfirmasi="%s">%s'
        '<input type="hidden" name="pertemuan_id" value="%d">'
        '<input type="hidden" name="batal" value="%d">'
        '<button class="%s" type="submit">%s</button></form>'
        % (_e(COPY_AKTIFKAN if dibatalkan else COPY_BATAL), _hidden(token_batal), sesi["id"],
           0 if dibatalkan else 1, kelas_tombol, "Aktifkan" if dibatalkan else "Batalkan"))
    if not rinci:
        return '<div class="admin-aksi-sesi-baris">%s%s</div>' % (ubah, batal)
    return ('<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder">Ubah</summary>'
            '<div class="admin-aksi-sesi-baris">%s%s</div></details>'
            % (ubah, admin_pola.zona_bahaya(COPY_BATAL_DETAIL, batal)))


def _waktu_baku(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_WAKTU_BAKU)


def _tautan_jurnal(sesi: Mapping, kini: Optional[str]) -> str:
    """Tautan koreksi untuk pertemuan yang sudah mulai dan tidak dibatalkan; kosong bila tidak berlaku."""
    if kini is None or bool(sesi["dibatalkan"]) or _waktu_baku(sesi["mulai"]) > _waktu_baku(kini):
        return ""
    return '<a class="admin-tautan" href="%s">%s</a>' % (RUTE_JURNAL % int(sesi["id"]), _e(COPY_TAUTAN_JURNAL))


def _sudah_mulai_aktif(sesi: Mapping, kini: Optional[str]) -> bool:
    """Pertemuan aktif yang sudah mulai: Ubah disembunyikan di detail kelompok (mockup); tautan jurnal tetap tampil."""
    return kini is not None and not bool(sesi["dibatalkan"]) and _waktu_baku(sesi["mulai"]) <= _waktu_baku(kini)


def _nada_status(status: str) -> str:
    if status.startswith(COPY_KEMAJUAN_SELESAI):
        return "baik"
    if status.startswith(COPY_KEMAJUAN_BERIKUT):
        return "teal"
    return "netral"


def _chip_status(status: str) -> str:
    """Chip status pertemuan (mockup): "selesai" hijau, "berikutnya" teal, lainnya netral."""
    return admin_pola.chip(status, _nada_status(status))


def _teks_hadir(info: Optional[Mapping]) -> str:
    """Kolom Hadir: "hadir/jumlah" dari jurnal pertemuan; tanpa catatan atau tak terbaca = strip (tidak mengarang)."""
    if not info or not info.get("jumlah"):
        return STRIP
    return "%d/%d" % (info["hadir"], info["jumlah"])


def _kemajuan_sesi(sesi: Sequence[Mapping], kini: Optional[str], kehadiran: Mapping) -> Dict[int, str]:
    """Label kemajuan tiap pertemuan aktif (kunci = nomor pertemuan) relatif ke `kini`.

    "berikutnya" = pertemuan aktif pertama yang belum mulai; yang sudah lewat "selesai", dan "laporan terkirim" hanya
    bila kehadiran membuktikan catatan sesi terkirim. Tanpa `kini` tidak ada label.
    """
    if kini is None:
        return {}
    sekarang = _waktu_baku(kini)
    aktif = [s for s in sesi if not s["dibatalkan"]]
    berikut = next((s["ke"] for s in aktif if _waktu_baku(s["mulai"]) >= sekarang), None)
    hasil = {}
    for s in aktif:
        if s["ke"] == berikut:
            hasil[s["ke"]] = COPY_KEMAJUAN_BERIKUT
        elif _waktu_baku(s["mulai"]) < sekarang:
            laporan = (kehadiran.get(s["ke"]) or {}).get("laporan") is True
            hasil[s["ke"]] = COPY_KEMAJUAN_SELESAI + (" · " + COPY_LAPORAN_TERKIRIM if laporan else "")
        else:
            hasil[s["ke"]] = COPY_KEMAJUAN_TERJADWAL
    return hasil


def _baris_sesi(sesi: Sequence[Mapping], token_ubah, token_batal, *, bisa_ubah: bool,
                kini: Optional[str] = None, rinci: bool = False, kehadiran: Optional[Mapping] = None) -> str:
    """Delapan pertemuan. `rinci=True` (detail kelompok): tiap baris jadi kartu di HP dan form ubah/batal ada di balik
    `<details>` "Ubah" per baris; kolom Hadir dan kemajuan (selesai/berikutnya/terjadwal) ikut tampil."""
    kehadiran = kehadiran or {}
    kemajuan = _kemajuan_sesi(sesi, kini, kehadiran) if rinci else {}
    baris = []
    for s in sesi:
        status = "Dibatalkan" if s["dibatalkan"] else kemajuan.get(s["ke"], "Aktif")
        if s.get("bentrok"):
            status += " · " + COPY_BENTROK_SESI
        if s.get(KUNCI_LUAR_JAM):
            status += " · " + COPY_LUAR_JAM_SESI
        if rinci and not s["dibatalkan"]:
            nama_libur = libur.nama_libur(jd.tanggal_jam_wib(s["mulai"])[0])
            if nama_libur:
                status += " · %s (%s)" % (libur.COPY_LIBUR, nama_libur)
        sudah_mulai = rinci and _sudah_mulai_aktif(s, kini)
        aksi = ("" if sudah_mulai else _aksi_sesi(s, token_ubah, token_batal, rinci=rinci, kini=kini or "")
                if bisa_ubah else "") + _tautan_jurnal(s, kini)
        if rinci:
            baris.append('<tr><td data-l="Ke">%d</td><td data-l="Waktu (WIB)">%s</td><td data-l="Status">%s</td>'
                         '<td data-l="Hadir">%s</td><td data-l="Aksi">%s</td></tr>'
                         % (s["ke"], _e(_waktu(s["mulai"])), _chip_status(status),
                            _e(_teks_hadir(kehadiran.get(s["ke"]))), aksi))
        else:
            baris.append("<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                         % (s["ke"], _e(_waktu(s["mulai"])), _e(status), aksi))
    peringatan = ('<p class="admin-catatan" role="note">%s</p>' % _e(COPY_BENTROK_PERINGATAN)
                  if any(s.get("bentrok") for s in sesi) else "")
    peringatan_luar = ('<p class="admin-catatan" role="note">%s</p>' % _e(COPY_LUAR_JAM_PERINGATAN)
                       if any(s.get(KUNCI_LUAR_JAM) for s in sesi) else "")
    kolom = (("Ke", "Waktu (WIB)", "Status", "Hadir", "Aksi") if rinci
             else ("Ke", "Waktu (WIB)", "Status", "Aksi"))
    return peringatan + peringatan_luar + vp._tabel("Delapan pertemuan", kolom, "".join(baris), COPY_SESI_KOSONG,
                                                    kartu=rinci)


def _form_pindah(token, opsi: str, tombol_ringkas: str = COPY_PINDAH_RINGKAS) -> str:
    """Form pindah satu anggota (dilipat). `opsi` kosong = tidak ada kelompok tujuan, tampil catatan saja."""
    if not opsi:
        return '<span class="admin-meta">%s</span>' % _e(COPY_PINDAH_KOSONG)
    return ('<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder">%s</summary>'
            '<form method="post" action="%s" data-konfirmasi="%s">%s'
            '<label>Pindah ke<select name="kelompok_id" required><option value="">%s</option>%s</select></label>'
            '<button class="admin-tombol" type="submit">%s</button></form>'
            '<p class="admin-meta">%s</p></details>'
            % (_e(tombol_ringkas), RUTE_PINDAH, _e(COPY_PINDAH_KONFIRMASI), _hidden(token),
               _e(COPY_PINDAH_PILIH), opsi, _e(COPY_PINDAH_TOMBOL), _e(COPY_PINDAH_CATATAN)))


def _form_tempatkan_tunggu(token, opsi: str) -> str:
    """Tempatkan entri antre ke kelompok berkursi lewat rute penempatan Mini yang sudah ada."""
    if not opsi:
        return '<span class="admin-meta">%s</span>' % _e(COPY_PINDAH_KOSONG)
    return ('<form method="post" action="/admin/kelas/penempatan" data-konfirmasi="%s">%s'
            '<label>Tempatkan ke<select name="kelompok_id" required><option value="">%s</option>%s</select></label>'
            '<button class="admin-tombol" type="submit">%s</button></form>'
            % (_e(COPY_TEMPATKAN_KONFIRMASI), _hidden(token), _e(COPY_PINDAH_PILIH), opsi,
               _e(COPY_TEMPATKAN_TUNGGU)))


def _teks_tawaran(keadaan: str, ditawarkan: Optional[str], batas: Optional[str]) -> str:
    """Keterangan penawaran kursi untuk satu entri antre (keadaan turunan dari data; tidak ada tulis)."""
    if keadaan == TAWARAN_DITAWARKAN:
        return COPY_TAWARAN_DITAWARKAN % (_waktu(ditawarkan), _waktu(batas))
    if keadaan == TAWARAN_LEWAT:
        return COPY_TAWARAN_LEWAT
    return COPY_TAWARAN_BELUM


def _sel_anak_tunggu(order_id: str, siswa: Optional[Mapping[str, int]], nama_anak: Optional[Mapping[int, str]]) -> str:
    """Nama anak pemesan; kode order ringkas hanya bila anaknya tidak terbaca (order lama/hilang)."""
    siswa_id = (siswa or {}).get(order_id)
    if siswa_id is None:
        return L.referensi_pendek(order_id)
    return _e(_label_anak(siswa_id, nama_anak))


def _tautan_tawarkan_kursi() -> str:
    """Tawarkan kursi lain: belum ada aksi tawaran manual untuk Mini; tautan ke antrean Pesan WhatsApp tempat tawaran kursi terbit."""
    return ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">%s</a>'
            % (RUTE_PESAN_WA, _e(COPY_TAWARKAN_KURSI)))


def _baris_tunggu(entri, token: Optional[Mapping], token_tempatkan: Optional[Mapping] = None,
                  opsi_tempatkan: str = "", tawaran: Optional[Mapping] = None, anak: str = "",
                  kelas: Optional[int] = None) -> str:
    """Satu baris daftar tunggu. Hapus dan tempatkan hanya untuk entri yang masih antre dan punya token (sesi cookie)."""
    aksi = ""
    if token_tempatkan is not None and not entri.sudah_ditempatkan:
        aksi += _form_tempatkan_tunggu(token_tempatkan, opsi_tempatkan)
    if token is not None and not entri.sudah_ditempatkan:
        aksi += ('<form method="post" action="%s" data-konfirmasi="%s">%s'
                '<button class="admin-tombol admin-bahaya" type="submit">Hapus dari daftar tunggu</button></form>'
                 % (RUTE_TUNGGU_HAPUS, _e(COPY_HAPUS_TUNGGU), _hidden(token)))
    if not entri.sudah_ditempatkan:
        aksi += _tautan_tawarkan_kursi()
    urutan = STRIP if entri.urutan is None else str(entri.urutan)
    keadaan = COPY_TUNGGU_DITEMPATKAN if entri.sudah_ditempatkan else COPY_TUNGGU_ANTRE
    if tawaran and entri.id in tawaran and not entri.sudah_ditempatkan:
        keadaan += " · " + _teks_tawaran(*tawaran[entri.id])
    nada = "perhatian" if tawaran and entri.id in tawaran and not entri.sudah_ditempatkan else "netral"
    masuk = '<span class="admin-meta">%s</span>' % _e(_teks_masuk(entri.dibuat, kelas))
    sel = (_e(urutan), (anak or L.referensi_pendek(entri.order_id)) + "<br>" + masuk,
           admin_pola.chip(keadaan, nada), aksi)
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (_e(label), isi) for label, isi in zip(
        KOLOM_TUNGGU, sel))


def blok_tunggu(entri: Optional[Sequence], token_hapus: Mapping[int, Mapping],
                token_tempatkan: Optional[Mapping[int, Mapping]] = None, kelompok: Sequence[Mapping] = (),
                tawaran: Optional[Mapping] = None, siswa: Optional[Mapping[str, int]] = None,
                nama_anak: Optional[Mapping[int, str]] = None,
                kelas_anak: Optional[Mapping[int, int]] = None) -> str:
    """Daftar tunggu kelompok: urutan, nama anak (`siswa` = {order_id: siswa_id}), tanggal masuk, keadaan, tempatkan, dan hapus. `entri` None = tak terbaca.

    `token_tempatkan` + `kelompok` (hasil `jadwal_mini_aksi.daftar_kelompok`) menambah form "Tempatkan ke" per entri antre;
    tanpa keduanya blok tampil seperti semula.
    """
    if entri is None:
        return ('<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">%s</p></section>'
                % (_e(COPY_TUNGGU_JUDUL), _e(COPY_TUNGGU_GAGAL)))
    if not entri:
        return admin_pola.kosong(COPY_TUNGGU_KOSONG_JUDUL, COPY_TUNGGU_KOSONG)
    tempatkan = token_tempatkan or {}
    opsi = _sisa_kelompok(kelompok) if tempatkan else ""
    baris = "".join(_baris_tunggu(x, token_hapus.get(x.id), tempatkan.get(x.id), opsi, tawaran,
                                  _sel_anak_tunggu(x.order_id, siswa, nama_anak),
                                  _kelas_tunggu(x.order_id, siswa, kelas_anak)) for x in entri)
    catatan = '<p class="admin-meta">%s</p>' % _e(COPY_TEMPATKAN_CATATAN) if tempatkan and entri else ""
    return vp._tabel(COPY_TUNGGU_JUDUL, KOLOM_TUNGGU, baris,
                     COPY_TUNGGU_KOSONG, kartu=True) + catatan


TAB_KELOMPOK = ("pertemuan", "anggota", "tunggu")
TAB_KELOMPOK_SAH = frozenset(TAB_KELOMPOK)
JUDUL_DETAIL_KELOMPOK = ("Kelompok Mini Class: maksimal 5 anak, satu guru, delapan pertemuan dua kali seminggu "
                         "selama empat pekan.")
COPY_TAB_PERTEMUAN = "Pertemuan"
COPY_TAB_ANGGOTA = "Anggota (%d)"
COPY_TAB_TUNGGU = "Daftar tunggu (%d)"
COPY_TAB_TUNGGU_GAGAL = "Daftar tunggu"
COPY_JEJAK_DAFTAR = "Kelompok Mini"
COPY_UBAH_RINGKAS = "Ubah kelompok"
JUDUL_DAFTAR_ANGGOTA = "Anggota"


def _tab_kelompok(kid: str, tab: str, jumlah_anggota: int, jumlah_tunggu) -> str:
    """Tiga tab GET (chip bertaut, tetap bisa dipakai di HP): Pertemuan / Anggota (n) / Daftar tunggu (n)."""
    label = {
        "pertemuan": COPY_TAB_PERTEMUAN,
        "anggota": COPY_TAB_ANGGOTA % jumlah_anggota,
        "tunggu": (COPY_TAB_TUNGGU_GAGAL if jumlah_tunggu is None else COPY_TAB_TUNGGU % jumlah_tunggu),
    }
    tab_html = []
    for nilai in TAB_KELOMPOK:
        alamat = "%s?id=%s" % (RUTE_KELOMPOK, _e(kid)) + ("" if nilai == "pertemuan" else "&amp;tab=" + nilai)
        tab_html.append('<a class="admin-tab"%s href="%s">%s</a>' % (
            ' aria-current="page"' if nilai == tab else "", alamat, _e(label[nilai])))
    return '<nav class="admin-tab-baris" aria-label="Bagian kelompok">%s</nav>' % "".join(tab_html)


def _kelas_tunggu(order_id: str, siswa: Optional[Mapping[str, int]], kelas_anak: Optional[Mapping[int, int]]) -> Optional[int]:
    """Kelas sekolah anak pemesan (baca-saja); None bila anaknya tidak terbaca atau kelasnya belum diisi."""
    siswa_id = (siswa or {}).get(order_id)
    return None if siswa_id is None else (kelas_anak or {}).get(siswa_id)


def _teks_masuk(dibuat: str, kelas: Optional[int]) -> str:
    """'kelas 4 · masuk 28 Nov 2026' seperti mockup; tanpa kelas hanya tanggal masuk."""
    masuk = "masuk %s" % _tanggal_ringkas(dibuat)
    return masuk if kelas is None else "kelas %d · %s" % (kelas, masuk)


def _label_anak(siswa_id: int, nama_anak: Optional[Mapping[int, str]] = None) -> str:
    nama = (nama_anak or {}).get(siswa_id)
    return nama if nama else "Anak #%d" % siswa_id


def _aksi_pindah(anggota: Mapping, asal: Mapping, tokens: Mapping, kelompok_lain: Sequence[Mapping]) -> str:
    """Aksi pindah satu anggota; kosong bila tidak ada token (bukan sesi cookie) atau versi penempatan tak terbaca."""
    token = (tokens.get("pindah") or {}).get(anggota["order_id"])
    if token is None:
        return ""
    return _form_pindah(token, _sisa_kelompok([x for x in kelompok_lain if x["id"] != asal["id"]],
                                              anggota.get("berakhir")))


def aksi_ubah_kelompok(token, kelompok: Mapping, guru: Mapping[str, str], kini: Optional[str] = None) -> str:
    """Aksi kepala "Ubah kelompok" (mockup L.miniD): lipatan form nama, guru, kuota, dan tautan; field dan action sama."""
    return ('<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder">%s</summary>'
            '<section class="admin-kartu admin-form-pendek"><h2>%s</h2>'
            '<form method="post" action="%s/ubah" data-cek-jadwal="1" data-sekarang="%s">%s'
            '<label>Nama kelompok<input type="text" name="nama" value="%s" required maxlength="80"></label>'
            '<label>Tautan Zoom atau Google Meet<input type="url" inputmode="url" name="lokasi" value="%s" required '
            'maxlength="200" placeholder="https://..."></label>'
            '<label>Guru<select name="guru_id" required>%s</select></label>'
            '<label>Kuota<input type="number" name="kuota" min="1" max="5" value="%d" required></label>'
            '<button class="admin-tombol" type="submit">Simpan perubahan</button></form></section></details>'
            % (_e(COPY_UBAH_RINGKAS), _e(COPY_UBAH_RINGKAS), RUTE_KELOMPOK, _e(_data_sekarang(kini)), _hidden(token),
               _e(kelompok["nama"]), _e(kelompok["lokasi"]), _opsi_guru(guru, kelompok["guru_id"]),
               kelompok["kuota"]))


def _meta_hadir(status: Optional[Mapping]) -> str:
    """"hadir x/y" untuk satu anggota (y = pertemuan yang sudah mulai); jurnal tak terbaca = strip, tidak mengarang."""
    if not status or status.get("hadir") is None:
        return "hadir %s" % STRIP
    return "hadir %d/%d" % (status["hadir"], status["jumlah"])


def _meta_tugas(status: Optional[Mapping]) -> str:
    """"tugas lengkap" / "tugas n belum dikirim" untuk satu anggota (mockup L.miniD)."""
    if not status or status.get("tugas") is None:
        return "tugas %s" % STRIP
    if status["belum"]:
        return COPY_TUGAS_BELUM % status["belum"]
    return COPY_TUGAS_LENGKAP if status["tugas"] else COPY_TUGAS_KOSONG


def _baris_anggota(anggota: Mapping, asal: Mapping, tokens: Mapping, kelompok_lain: Sequence[Mapping],
                   nama_anak: Optional[Mapping[int, str]], status: Optional[Mapping]) -> str:
    """Satu anggota sebagai baris daftar (mockup L.miniD): nama, "hadir x/y · tugas", tautan tagihan, dan pindah."""
    tagihan = '<a class="admin-tautan" href="/admin/kelas/verifikasi?order=%s">%s</a>' % (
        _e(anggota["order_id"]), _e(COPY_LIHAT_TAGIHAN))
    meta = " · ".join([_e(_meta_hadir(status)), _e(_meta_tugas(status))]) + " · " + tagihan
    return ('<li class="admin-antrean-item"><div class="admin-antrean-isi"><b>%s</b>'
            '<span class="admin-meta">%s</span></div>%s</li>'
            % (_e(_label_anak(anggota["siswa_id"], nama_anak)), meta,
               _aksi_pindah(anggota, asal, tokens, kelompok_lain)))


def _daftar_anggota(asal: Mapping, anggota: Sequence[Mapping], tokens: Mapping, kelompok_lain: Sequence[Mapping],
                    nama_anak: Optional[Mapping[int, str]], status_anggota: Optional[Mapping]) -> str:
    """Tab Anggota: daftar baris, atau keadaan kosong bila belum ada anak yang ditempatkan."""
    if not anggota:
        return '<section class="admin-kartu"><p class="admin-meta">%s</p></section>' % _e(COPY_TANPA_ANGGOTA)
    baris = "".join(_baris_anggota(a, asal, tokens, kelompok_lain, nama_anak, (status_anggota or {}).get(a["order_id"]))
                    for a in anggota)
    return '<section class="admin-kartu"><ul class="admin-antrean">%s</ul></section>' % baris


def subjudul_kelompok(kelompok: Mapping, guru: Mapping[str, str], terisi: int, jadwal: str) -> str:
    """Subjudul kepala detail (mockup L.miniD): "guru · jadwal · terisi/kuota anak". Kelas belum tersimpan di kelompok."""
    nama_guru = guru.get(kelompok["guru_id"], "Akun guru tidak aktif")
    return _e("%s · %s · %d/%d anak" % (nama_guru, jadwal, terisi, kelompok["kuota"]))


def halaman_kelompok(detail: Mapping, guru: Mapping[str, str], tokens: Mapping, *,
                     kini: Optional[str] = None, tunggu: Optional[Sequence] = (),
                     nama_anak: Optional[Mapping[int, str]] = None, tab: str = "pertemuan",
                     kelompok_lain: Sequence[Mapping] = (), tawaran: Optional[Mapping] = None,
                     siswa_tunggu: Optional[Mapping[str, int]] = None,
                     kehadiran: Optional[Mapping] = None, status_anggota: Optional[Mapping] = None,
                     kelas_anak: Optional[Mapping[int, int]] = None) -> str:
    """Detail kelompok: jejak dan tiga tab GET (Pertemuan/Anggota/Daftar tunggu). Nama, jadwal, dan terisi ada di
    subjudul kepala (`subjudul_kelompok`); "Ubah kelompok" ada di kepala halaman (`aksi_ubah_kelompok`).

    `kehadiran` = {ke: {hadir, jumlah, laporan}} dari jadwal_kehadiran_baca. `status_anggota` = {order_id: {hadir,
    jumlah, tugas, belum}} dari jadwal_admin_baca.status_anggota.
    `tunggu` = entri daftar tunggu (`jadwal_tunggu_mini.daftar_admin`); None = berkas tak terbaca (pesan jujur, halaman
    utuh). Tab tidak dikenal jatuh ke Pertemuan supaya tautan lama tetap menampilkan sesuatu.
    """
    tab = tab if tab in TAB_KELOMPOK_SAH else "pertemuan"
    b = detail["kelompok"]
    jumlah_tunggu = None if tunggu is None else len([x for x in tunggu if not x.sudah_ditempatkan])
    if tab == "pertemuan":
        isi = _baris_sesi(detail["sesi"], tokens["sesi_ubah"], tokens["sesi_batal"], bisa_ubah=True, kini=kini,
                          rinci=True, kehadiran=kehadiran)
    elif tab == "anggota":
        isi = _daftar_anggota(b, detail["anggota"], tokens, kelompok_lain, nama_anak, status_anggota)
    else:
        isi = blok_tunggu(tunggu, tokens.get("hapus_tunggu", {}), tokens.get("tempatkan_tunggu"), kelompok_lain,
                          tawaran=tawaran, siswa=siswa_tunggu, nama_anak=nama_anak, kelas_anak=kelas_anak)
    return (
        '<p class="admin-meta"><a class="admin-tautan" href="%s">%s</a> &rsaquo; %s</p>'
        % (RUTE_DAFTAR, _e(COPY_JEJAK_DAFTAR), _e(b["nama"]))
        + _tab_kelompok(b["id"], tab, detail["terisi"], jumlah_tunggu) + isi)


def _tanggal_ringkas(baku: str) -> str:
    tgl, _ = jd.tanggal_jam_wib(baku)
    tahun, bulan, hari = (int(x) for x in tgl.split("-"))
    return "%d %s %d" % (hari, L.BULAN[bulan - 1], tahun)


def _label_kelompok(b: Mapping, sisa: int, berakhir: Optional[str]) -> str:
    label = "%s — sisa %d anak" % (b["nama"], sisa)
    awal, akhir = b.get("mulai_awal"), b.get("terakhir")
    if awal and akhir:
        label += " (%s – %s)" % (_tanggal_ringkas(awal), _tanggal_ringkas(akhir))
    elif akhir:
        label += " (selesai %s)" % _tanggal_ringkas(akhir)
    if berakhir and akhir and akhir > berakhir:
        label += " · selesai melewati masa akses"
    return label


def _sisa_kelompok(daftar: Sequence[Mapping], berakhir: Optional[str] = None) -> str:
    """Opsi kelompok yang masih bisa dimasuki: belum penuh, belum selesai, dan belum ditutup (`terbuka`)."""
    opsi = []
    for b in daftar:
        sisa = b["kuota"] - b["terisi"]
        if sisa > 0 and b.get("berikut") and b.get("terbuka", True):
            opsi.append('<option value="%s">%s</option>' % (_e(b["id"]), _e(_label_kelompok(b, sisa, berakhir))))
    return "".join(opsi)


def blok_penempatan(order: Mapping, ringkas: Optional[Mapping], kelompok: Sequence[Mapping],
                    guru: Mapping[str, str], bisa_tempatkan: bool, tokens: Mapping, *,
                    kini: Optional[str] = None) -> str:
    """Kartu di detail order: penempatan, ringkasan, dan jadwal Private."""
    if ringkas is None:
        if not bisa_tempatkan:
            return ('<section class="admin-kartu"><h2>Penempatan & jadwal</h2><p class="admin-meta">%s</p></section>'
                    % _e(COPY_BELUM_AKTIF))
        if order["paket"] == "mini":
            if not kelompok:
                return ('<section class="admin-kartu"><h2>Penempatan & jadwal</h2><p class="admin-meta">%s</p>'
                        '<p><a class="admin-tautan" href="/admin/kelas">Buka antrean & kelompok</a></p></section>'
                        % _e(COPY_TANPA_KELOMPOK))
            opsi = _sisa_kelompok(kelompok, order.get("berakhir"))
            if not opsi:
                return ('<section class="admin-kartu"><h2>Penempatan & jadwal</h2><p class="admin-meta">%s</p>'
                        '<p><a class="admin-tautan" href="/admin/kelas">Buka antrean & kelompok</a></p></section>'
                        % _e(COPY_KUOTA_PENUH))
            return (
                '<section class="admin-kartu admin-form-pendek"><h2>Penempatan & jadwal</h2>'
                '<form method="post" action="/admin/kelas/penempatan">%s'
                '<label>Kelompok Mini Class<select name="kelompok_id" required>%s</select></label>'
                '<button class="admin-tombol" type="submit">Tempatkan ke kelompok</button></form></section>'
                % (_hidden(tokens["tempatkan"]), opsi))
        return (
            '<section class="admin-kartu admin-form-pendek"><h2>Penempatan & jadwal Private</h2>'
            '<form method="post" action="/admin/kelas/penempatan">%s'
            '<label>Guru<select name="guru_id" required>%s</select></label>'
            '<label>Tanggal mulai<input type="date" name="tanggal" required></label>'
            '<label>Jam mulai (WIB)<input type="time" name="jam" required></label>'
            '<button class="admin-tombol" type="submit">Buat 8 pertemuan Private</button></form></section>'
            % (_hidden(tokens["tempatkan"]), _opsi_guru(guru)))
    if ringkas["kelompok_id"]:
        sesi = _baris_sesi(ringkas["sesi"], None, None, bisa_ubah=False, kini=kini)
        isi = ('<p>Kelompok <a class="admin-tautan" href="%s?id=%s">%s</a> · Tautan: %s · Guru %s</p>'
               % (RUTE_KELOMPOK, _e(ringkas["kelompok_id"]), _e(ringkas["kelompok_nama"]),
                  _e(ringkas["kelompok_lokasi"]), _e(guru.get(ringkas["kelompok_guru"], "Akun guru tidak aktif"))))
    else:
        sesi = _baris_sesi(ringkas["sesi"], tokens["sesi_ubah"], tokens["sesi_batal"], bisa_ubah=True, kini=kini)
        isi = ('<p>Private · %s · Guru %s</p>'
               % (_e(ringkas["lokasi"]), _e(guru.get(ringkas["guru_id"], "Akun guru tidak aktif"))))
    lepas = ('<form method="post" action="/admin/kelas/penempatan/lepas" data-konfirmasi="%s">%s'
             '<button class="admin-tombol admin-bahaya" type="submit">Lepas penempatan</button></form>'
             % (_e(COPY_LEPAS), _hidden(tokens["lepas"])))
    return ('<section class="admin-kartu"><h2>Penempatan & jadwal</h2>%s%s%s</section>'
            % (isi, sesi, lepas))
