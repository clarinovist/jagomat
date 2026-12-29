"""Render murni halaman admin Penempatan & peserta (papan P6), urut seperti mockup "Admin Jagomat baru": kartu angka,
Perlu admin (form "Tempatkan manual" di balik details), Penempatan terbaru, dan peserta paket aktif (pindahan dari
`/admin/kelas`, F6). Murid baru, dan masukkan murid lama dengan cari serta aturan kode, dilipat dengan details.

Tidak membaca DB dan tidak membuat token: `admin_penempatan_http` menyerahkan dict (view-model) yang sudah berisi token
dan teks siap tampil. Semua nilai dari data di-escape. Nomor WhatsApp orang tua hanya masuk lewat tautan wa.me yang
dibentuk server untuk tombol "Kirim pilihan ke orang tua lewat WhatsApp" (jam penuh); tidak pernah dicetak sebagai teks. Nama orang tua dengan empat digit akhir (samar) hanya di kartu admin.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta
from urllib.parse import urlencode
from typing import List, Optional

import admin_pola
import admin_verifikasi_pages as vp
import kelas_admin_pages as kelas_ui
import kode_murid
import kontrol_slot
import jadwal_private_tawar_pages as tawar_ui

RUTE = "/admin/kelas/penempatan-murid"
RUTE_SISWA = "/admin?section=siswa"
RUTE_PAKET = "/admin/kelas"
AKSI_KUNCI, AKSI_TUTUP, AKSI_GANTI, AKSI_KODE = "kunci", "tutup", "ganti_guru", "kode"
CONTOH_CARI = ("k7p4qx", "Tara", "2290", "JM-P2X-7KB")
KODE_TERTERA = ("Tagihan dan bukti bayar", "Halaman orang tua", "Laporan Perkembangan", "Ruang Anak", "Panel Guru")
MAKS_CHIP_PILIHAN = 8
COPY_GANTI_TANPA_CALON = ("Ganti guru belum bisa: tidak ada guru lain yang cocok kelasnya dan kosong di semua pertemuan "
                          "yang tersisa. Periksa Ketersediaan guru dan izin guru.")
MAKS_JAM_CALON = 2  # jam per calon yang disebut; sisanya "+N lainnya" agar label calon tetap pendek
SATU_JUTA = 1000000
BULAN_SINGKAT = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
WIB_JAM = 7
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
NAMA_PAKET = {"private": "Private", "mini": "Mini Class"}
ASAL_TAB_LABEL = (("semua", "Semua"), ("otomatis", "Otomatis"), ("admin", "Oleh admin"))
STRIP_KOSONG = "—"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _form(token: Optional[dict], aksi: str, isi: str, tombol: str, sekunder: bool = False, kecil: bool = False) -> str:
    if token is None:
        return ""
    kelas = "admin-tombol admin-tombol-sekunder" if sekunder else "admin-tombol"
    if kecil:
        kelas += " admin-tombol-kecil"
    return ('<form method="post" action="%s?aksi=%s" class="admin-form-pendek">%s%s<button class="%s" type="submit">'
            '%s</button></form>' % (RUTE, aksi, vp._hidden(token["csrf"], token["tinjauan"]), isi, kelas, _e(tombol)))


def waktu_pendek(baku_utc: str) -> str:
    """Waktu UTC baku sebagai '28 Nov 13.21' (WIB)."""
    wib = datetime.strptime(baku_utc, FORMAT_BAKU) + timedelta(hours=WIB_JAM)
    return "%d %s %s" % (wib.day, BULAN_SINGKAT[wib.month - 1], wib.strftime("%H.%M"))


def _daftar_indonesia(butir: List[str]) -> str:
    """'a, b, dan c' untuk tiga butir atau lebih; 'a dan b' untuk dua butir."""
    if len(butir) <= 1:
        return "".join(butir)
    if len(butir) == 2:
        return " dan ".join(butir)
    return ", ".join(butir[:-1]) + ", dan " + butir[-1]


def ringkas_aturan() -> dict:
    """Angka aturan kode murid dari konstanta nyata (bukan angka mockup)."""
    alfabet = kode_murid.ALFABET
    kombinasi = len(alfabet) ** kode_murid.PANJANG_ACAK
    tanpa = sorted(set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ") - set(alfabet))
    return {"jumlah_karakter": len(alfabet), "tanpa": tanpa, "kombinasi": kombinasi,
            "juta": kombinasi // SATU_JUTA, "panjang": kode_murid.PANJANG_ACAK}


# --- kartu bulan ini -----------------------------------------------------------------------------

def label_awal_bulan(kini: str) -> str:
    """Tanggal 1 bulan berjalan (WIB) seperti mockup, "1 Des". `kini` = waktu UTC baku; jatuh di batas bulan dihitung WIB."""
    wib = datetime.strptime(kini, FORMAT_BAKU) + timedelta(hours=WIB_JAM)
    return "1 %s" % BULAN_SINGKAT[wib.month - 1]


def _stat(stat: dict) -> str:
    """Tiga kartu angka seperti mockup: ditempatkan bulan ini, otomatis, dan perlu admin."""
    kartu = [
        ("Ditempatkan bulan ini", str(stat["total"]), "sejak %s (WIB)" % stat["sejak"]),
        ("Otomatis", "%d%%" % stat["persen"], "tanpa disentuh admin"),
        ("Perlu admin", str(stat["antrean"]), "lunas, belum dapat jadwal" if stat["antrean"] else "semua beres"),
    ]
    return '<div class="pen-stat-kisi">%s</div>' % "".join(
        '<section class="pen-stat"><h2>%s</h2><strong>%s</strong><span>%s</span></section>' % (_e(a), _e(b), _e(c))
        for a, b, c in kartu)


_IKON_GEMBOK = ('<svg class="pen-banner-ikon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
                '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>')


def _banner() -> str:
    return ('<section class="pen-banner" aria-label="Aturan penempatan">' + _IKON_GEMBOK + '<p><b>Guru tidak bisa menambah murid sendiri.</b> '
            'Penempatan hanya dibuat oleh sistem atau admin, supaya kapasitas guru terkontrol dan semua murid tercatat '
            'di Jagomat.</p></section>')


# --- cari murid ----------------------------------------------------------------------------------

def _form_cari(q: str) -> str:
    return ('<form method="get" action="%s" class="admin-form-cari"><label>Cari murid<input type="search" name="q" '
            'maxlength="40" value="%s" autocomplete="off" placeholder="JM-K7P-4QX, nama, atau 4 digit akhir WhatsApp">'
            '</label><button class="admin-tombol" type="submit">Cari</button></form>' % (RUTE, _e(q)))


def _contoh_cari() -> str:
    chip = "".join('<a class="admin-chip" href="%s?q=%s"><code>%s</code></a>' % (RUTE, _e(c), _e(c)) for c in CONTOH_CARI)
    return '<p class="pen-contoh"><span class="admin-meta">Contoh:</span>%s</p>' % chip


def _petak(judul: str, utama: str, kecil: str = "") -> str:
    catatan = "<small>%s</small>" % _e(kecil) if kecil else ""
    return '<div class="pen-petak"><span class="pen-petak-judul">%s</span><strong>%s</strong>%s</div>' % (
        _e(judul), _e(utama), catatan)


def _aksi_murid(m: dict) -> str:
    isi = _form(m["token_kode"], AKSI_KODE, "", "Buat kode murid", sekunder=True)
    ganti = m["ganti"]
    if ganti is not None and not ganti["calon"]:
        isi += '<p class="admin-meta">%s</p>' % _e(COPY_GANTI_TANPA_CALON)
    elif ganti is not None:
        opsi = "".join('<option value="%s">%s</option>' % (_e(g), _e(nama)) for g, nama in ganti["calon"])
        isi += _form(ganti["token"], AKSI_GANTI,
                     '<label>Guru baru<select name="guru_id" required>%s</select></label>' % opsi,
                     "Ganti guru mulai sesi berikutnya")
    return '<div class="pen-aksi">%s</div>' % isi if isi else ""


def _riwayat(butir: List[str]) -> str:
    if not butir:
        return ""
    return '<ul class="pen-riwayat" aria-label="Riwayat">%s</ul>' % "".join("<li>%s</li>" % _e(b) for b in butir)


def _ortu_baris(ortu: str) -> str:
    return '<p class="admin-meta">Orang tua: %s</p>' % _e(ortu) if ortu else ""


def _kartu_murid(m: dict) -> str:
    kode = ('<span class="pen-kode">%s</span>' % _e(m["kode"]) if m["kode"]
            else '<span class="pen-kode pen-kode-kosong">Belum ada kode</span>')
    kepala = '<header class="pen-murid-kepala">%s<div><h3>%s</h3>%s</div></header>' % (
        kode, _e(m["nama"]), ('<p class="admin-meta">%s</p>' % _e(m["kelas"]) if m["kelas"] else "") + _ortu_baris(m.get("ortu", "")))
    petak = '<div class="pen-petak-baris">%s%s%s</div>' % (
        _petak("Paket", m["paket"] or "Tanpa paket aktif", m["sesi"]),
        _petak("Guru", m["guru"] or "Belum ditempatkan", m["guru_kelas"]),
        _petak("Jadwal", m["jadwal"] or "Belum berjadwal"))
    return '<article class="pen-murid">%s%s%s%s</article>' % (kepala, petak, _riwayat(m["riwayat"]), _aksi_murid(m))


def _hasil_cari(cari: dict) -> str:
    if not cari["q"]:
        return ""
    if not cari["hasil"]:
        return '<p class="admin-meta">Tidak ada murid yang cocok.</p>'
    return '<div class="pen-murid-daftar">%s</div>' % "".join(_kartu_murid(m) for m in cari["hasil"])


def _bagian_cari(cari: dict) -> str:
    return ('<section class="admin-kartu pen-kartu" aria-labelledby="h-cari"><h2 id="h-cari">Cari murid</h2>'
            '<p class="admin-meta">Ketik kode murid, nama anak, atau 4 angka terakhir WhatsApp orang tua. Huruf kecil '
            'dan tanpa strip tetap ketemu. Untuk mengganti guru Private, cari dulu muridnya.</p>%s%s%s</section>' % (_form_cari(cari["q"]), _contoh_cari(), _hasil_cari(cari)))


# --- antrean Perlu admin -------------------------------------------------------------------------

def _chip_pilihan(pilihan: List[dict]) -> str:
    if not pilihan:
        return ""
    potongan = []
    for p in pilihan[:MAKS_CHIP_PILIHAN]:
        if p["penuh"]:
            potongan.append('<span class="pen-chip pen-pilihan-penuh">%s (penuh)</span>' % _e(p["label"]))
        elif p["hampir"]:
            potongan.append('<span class="pen-chip">%s (hampir habis)</span>' % _e(p["label"]))
        else:
            potongan.append('<span class="pen-chip">%s</span>' % _e(p["label"]))
    sisa = len(pilihan) - MAKS_CHIP_PILIHAN
    if sisa > 0:
        potongan.append('<span class="admin-meta">+%d lainnya</span>' % sisa)
    return '<div class="pen-pilihan-baris"><span class="admin-meta">Jam yang masih ada (bacaan):</span>%s</div>' % (
        "".join(potongan))


def _label_kosong(menit: int) -> str:
    return "%g jam kosong pekan ini" % (menit / 60)


def _teks_jam_calon(jam: List[str]) -> str:
    """Jam kosong calon: dua pertama, sisanya diringkas "+N lainnya"."""
    sisa = len(jam) - MAKS_JAM_CALON
    return ", ".join(jam[:MAKS_JAM_CALON]) + (" +%d lainnya" % sisa if sisa > 0 else "")


def _baris_calon(c: dict) -> str:
    """Satu calon guru: nama, kelas yang diajar, dan jam kosong pekan ini (bagian kosong dilewati).

    Calon `belum_lembaga` (mockup) tampil sebagai radio mati dengan keterangan; tidak punya nilai untuk dikirim.
    """
    if c.get("belum_lembaga"):
        return ('<label class="pen-pilihan"><input type="radio" name="guru_id" disabled>'
                '<span><b>%s</b> · belum masuk lembaga</span></label>' % _e(c["nama"]))
    bagian = [_e(c["nama"])] + [_e(x) for x in (c.get("kelas"), _label_kosong(c["kosong_menit"])) if x]
    if c.get("jam"):
        bagian.append(_e(_teks_jam_calon(c["jam"])))
    return ('<label class="pen-pilihan"><input type="radio" name="guru_id" value="%s"><span>%s</span></label>'
            % (_e(c["id"]), " · ".join(bagian)))


def _pilih_guru_kunci(calon: List[dict]) -> str:
    """Calon guru sebagai radio (urut dari server). 'Pilih otomatis' dipilih secara bawaan dan tidak wajib diubah."""
    otomatis = ('<label class="pen-pilihan"><input type="radio" name="guru_id" value="" checked>'
                '<span><b>Pilih otomatis</b> · sistem memilih guru yang cocok<br>'
                '<span class="admin-meta">bila lebih dari satu, guru dengan jam kosong paling sedikit didahulukan</span>'
                '</span></label>')
    return ('<fieldset class="pen-calon"><legend class="admin-meta">Calon guru yang cocok kelasnya, '
            'diurutkan dari jam kosong terbanyak:</legend>%s%s</fieldset>'
            % (otomatis, "".join(_baris_calon(c) for c in calon)))


COPY_SLOT_PENUH = "Semua jam pilihan sudah penuh; tawarkan jam lain ke orang tua."
COPY_ANTREAN_KOSONG = "Tidak ada yang perlu admin"
RUTE_BUAT_KELOMPOK = "/admin/kelas?buat=1"  # layar Buat kelompok Mini (jadwal_admin_pages.RUTE_BUAT)


def _form_kunci(k: dict) -> str:
    """Form kunci Private (pil jam dan calon guru). Kasus yang tidak punya token kunci (mis. Mini) tidak punya form."""
    if k["tanpa_jam"]:
        return '<p class="admin-meta">Tidak ada jam guru kosong; isi jadwal tetap guru atau hubungi orang tua.</p>'
    if k["token_kunci"] is None:
        return ""
    slot = kontrol_slot.pilih_slot("pilihan", [p for p in k["pilihan"] if not p["penuh"]], legend="Hari & jam")
    if not slot:
        return '<p class="admin-meta">%s</p>' % _e(COPY_SLOT_PENUH)
    isi = slot + _pilih_guru_kunci(k["calon"])
    return _form(k["token_kunci"], AKSI_KUNCI, isi, "Tempatkan + buat 8 pertemuan")


def _teks_kelas_kelompok(k: dict) -> str:
    """'kelas 4' untuk kalimat kelompok penuh (mockup); 'kelas ini' bila kelas anak belum diisi."""
    return "kelas %s" % _e(k["kelas_angka"]) if k.get("kelas_angka") else "kelas ini"


def _aksi_kasus(k: dict) -> str:
    """Aksi di luar form kunci: tawar jam, tautan kelompok, WhatsApp orang tua, dan tandai selesai."""
    isi = ""
    if k.get("tawar_minta"):
        tm = k["tawar_minta"]
        isi += tawar_ui.form_tawar_minta(tm["id"], tm["pilihan"], tm["token"])
    if k["href_kelompok"]:
        isi += ('<p class="admin-meta">Mini Class ditempatkan ke kelompok, bukan ke guru. Semua kelompok %s penuh: '
                'masukkan ke daftar tunggu kelompok atau buat kelompok baru.</p>'
                '<a class="admin-tombol admin-tombol-kecil" href="%s">Tempatkan ke kelompok</a>'
                '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">+ Buat kelompok</a>'
                % (_teks_kelas_kelompok(k), _e(k["href_kelompok"]), RUTE_BUAT_KELOMPOK))
    if k.get("tawar_minta") or k.get("wa_pilihan"):
        isi += ('<p class="admin-meta">Jam pilihan orang tua penuh semua? Tawarkan jam lain, atau kirim pilihan yang ada '
                'lewat WhatsApp lalu tunggu balasan.</p>')
    if k.get("wa_pilihan"):
        isi += ('<a class="admin-tombol admin-tombol-sekunder" href="%s" target="_blank" rel="noopener noreferrer">'
                'Kirim pilihan ke orang tua lewat WhatsApp</a>' % _e(k["wa_pilihan"]))
    isi += ('<p class="admin-meta">Tandai selesai bila kasus sudah ditangani di luar aplikasi; anak keluar dari antrean ini.</p>'
            + _form(k["token_tutup"], AKSI_TUTUP, "", "Tandai selesai", sekunder=True, kecil=True))
    return '<div class="pen-aksi pen-aksi-lain">%s</div>' % isi if isi else ""

def _label_buka(k: dict) -> str:
    """Label tombol buka panel seperti mockup: Pilih kelompok untuk Mini, Tempatkan manual untuk yang lain."""
    return "Pilih kelompok" if k["paket"] == NAMA_PAKET["mini"] else "Tempatkan manual"


def _manual(k: dict) -> str:
    """Satu panel per kasus, tertutup secara bawaan: form kunci Private, tautan kelompok Mini, dan aksi lain.
    Tombol di kepala berganti label "Tutup" saat terbuka (lewat gaya admin)."""
    return ('<details class="pen-manual"><summary><span class="pen-buka">%s</span><span class="pen-tutup">Tutup</span>'
            '</summary><div class="pen-manual-isi">%s%s</div></details>'
            % (_e(_label_buka(k)), _form_kunci(k), _aksi_kasus(k)))



def _kartu_kasus(k: dict) -> str:
    kode = '<span class="pen-kode">%s</span>' % _e(k["kode"]) if k["kode"] else '<span class="admin-meta">tanpa kode</span>'
    kepala = ('<header class="pen-kasus-kepala"><span class="pen-jenis pen-jenis-%s">%s</span><h3>%s</h3>%s%s'
              '</header>' % (_e(k["jenis_kelas"]), _e(k["jenis_label"]), _e(k["nama"]),
                             '<span class="admin-meta">%s</span>' % _e(k["kelas"]) if k["kelas"] else "", kode))
    alasan = "<p>%s &middot; %s</p>" % (_e(k["paket"]), _e(k["alasan"]))
    batas = '<p class="admin-meta">Hubungi paling lambat %s</p>' % _e(k["batas"]) if k["batas"] else ""
    info = '<div class="pen-kasus-info">%s%s%s%s%s</div>' % (
        kepala, alasan, _ortu_baris(k.get("ortu", "")), _chip_pilihan(k["pilihan"]), batas)
    return '<article class="pen-kasus">%s%s</article>' % (info, _manual(k))


def _bagian_antrean(kasus: List[dict]) -> str:
    isi = "".join(_kartu_kasus(k) for k in kasus) or admin_pola.kosong(
        COPY_ANTREAN_KOSONG, "Semua anak yang lunas sudah ditempatkan otomatis.")
    return ('<section class="admin-kartu pen-kartu" id="perlu-admin" aria-labelledby="h-antre"><h2 id="h-antre">Perlu admin'
            '</h2><p class="admin-meta">terlama di atas</p>%s</section>' % isi)


# --- log penempatan ------------------------------------------------------------------------------

def _tautan_asal(nilai: str, q: str) -> str:
    kueri = urlencode({"asal": nilai, "q": q} if q else {"asal": nilai})
    return "%s?%s" % (RUTE, kueri)


def _tab_asal(asal: str, q: str) -> str:
    tautan = []
    for nilai, label in ASAL_TAB_LABEL:
        aktif = ' aria-current="true"' if nilai == asal else ""
        tautan.append('<a class="admin-chip" href="%s"%s>%s</a>' % (_e(_tautan_asal(nilai, q)), aktif, _e(label)))
    return '<nav class="pen-tab" aria-label="Filter asal penempatan">%s</nav>' % "".join(tautan)


KEPALA_LOG = ("Waktu", "Anak", "Paket", "Ke", "Oleh")
PENJELASAN_LOG = ("Kalau admin tidak memilih guru, sistem memilih guru yang kelas ajarnya cocok (bila kelas anak sudah diisi) dan "
                  "kosong di semua pertemuan. Kalau ada lebih dari satu, dipilih guru dengan jam kosong paling sedikit di "
                  "pekan pertama, supaya jam yang sudah padat terisi dulu dan guru yang jamnya longgar tetap tersedia.")
KOSONG_LOG_SEMUA = ("Belum ada penempatan bulan ini.", "")
KOSONG_LOG_ASAL = ("Tidak ada penempatan bulan ini dengan asal ini.", "Ganti filter asal penempatan atau unduh log.")


def _meta_ke(x: dict) -> str:
    """Jadwal dan kelas guru dalam satu baris kecil, seperti kolom Ke di mockup; bagian kosong dilewati."""
    return " · ".join(bagian for bagian in (x["jadwal"], x["guru_kelas"]) if bagian)


def _baris_log(x: dict) -> str:
    import guru_notifikasi_dasar as nd
    oleh = ('<span class="pen-oleh pen-oleh-otomatis">Otomatis</span>' if x["oleh_otomatis"]
            else '<span class="pen-oleh pen-oleh-admin">Oleh admin</span>')
    serah = (' <a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/kelas/serah-terima?order_id=%s">'
             'Serah terima</a>' % _e(x["order_id"]) if nd.aktif() and x.get("order_id") else "")
    anak = ('<b>%s</b><br><span class="pen-kode">%s</span> <span class="admin-meta">%s</span>'
            % (_e(x["nama"]), _e(x["kode"] or "—"), _e(x["kelas"] or "")))
    ke = '%s<br><span class="admin-meta">%s</span>' % (_e(x["guru"]), _e(_meta_ke(x)))
    sel = (_e(waktu_pendek(x["waktu"])), anak, _e(x["paket"]), ke, oleh + serah)
    return "<tr>%s</tr>" % "".join('<td data-l="%s">%s</td>' % (_e(label), isi)
                                    for label, isi in zip(KEPALA_LOG, sel))


def _bagian_log(log: dict, q: str, ganti: Optional[int]) -> str:
    """Kartu Penempatan terbaru: tab asal di kepala, tabel lima kolom, dan kaki (keterangan, ganti guru, unduh CSV)."""
    kepala = ('<section class="admin-kartu pen-kartu" aria-labelledby="h-log"><header class="pen-kartu-kepala">'
              '<h2 id="h-log">Penempatan terbaru</h2>%s</header>' % _tab_asal(log["asal"], q))
    isi = _tabel_log(log) if log["baris"] else _kosong_log(log["asal"])
    return kepala + isi + _kaki_log(log, ganti) + "</section>"


def _tabel_log(log: dict) -> str:
    baris = "".join(_baris_log(x) for x in log["baris"])
    return _tabel("Penempatan terbaru", KEPALA_LOG, baris, "admin-tabel pen-log admin-tabel-kartu")


def _tabel(judul: str, kepala: tuple, baris: str, kelas: str) -> str:
    """Tabel dengan geser untuk layar sempit; tiap sel membawa data-l supaya di HP tampil sebagai kartu."""
    kolom = "".join('<th scope="col">%s</th>' % _e(label) for label in kepala)
    return ('<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
            % (_e(judul), kelas, kolom, baris))


def _kosong_log(asal: str) -> str:
    judul, kalimat = KOSONG_LOG_SEMUA if asal == "semua" else KOSONG_LOG_ASAL
    if not kalimat:
        return '<p class="admin-meta pen-kosong">%s</p>' % _e(judul)
    return '<div class="pen-kosong"><b>%s</b><p class="admin-meta">%s</p></div>' % (_e(judul), _e(kalimat))


def _ganti_baris(ganti: Optional[int]) -> str:
    if ganti is None:
        return '<p class="admin-meta pen-ganti">Ganti guru bulan ini: riwayat belum terbaca.</p>'
    return '<p class="admin-meta pen-ganti">Ganti guru bulan ini, oleh admin: <strong>%s</strong></p>' % _e(ganti)


def _kaki_log(log: dict, ganti: Optional[int]) -> str:
    keterangan = ('<p class="admin-meta">Menampilkan %d dari %d penempatan bulan ini. '
                  'CSV memuat semua baris sesuai tab.</p>' % (len(log["baris"]), log["jumlah"])
                  if log["baris"] else "")
    tautan_csv = ('<a class="admin-tombol admin-tombol-sekunder" href="%s?csv=1&amp;asal=%s">'
                  'Unduh log (CSV, tanpa kontak)</a>' % (RUTE, _e(log["asal"])))
    return '<div class="pen-kaki">%s<p class="admin-meta">%s</p>%s%s</div>' % (
        keterangan, PENJELASAN_LOG, _ganti_baris(ganti), tautan_csv)


# --- murid lama, aturan kode ---------------------------------------------------------------------

def _langkah(nomor: int, judul: str, isi: str, tautan: str, label: str) -> str:
    return ('<li><span class="pen-langkah-no">%d</span><div><strong>%s</strong><p class="admin-meta">%s</p>'
            '<a class="admin-tautan" href="%s">%s</a></div></li>' % (nomor, _e(judul), _e(isi), _e(tautan), _e(label)))


def _bagian_murid_lama(cari: dict) -> str:
    langkah = "".join([
        _langkah(1, "Data anak", "Akun anak dibuat orang tua sendiri lewat Tambah anak di halaman Akun, dan nomor "
                 "WhatsApp diisi orang tua di akunnya; admin tidak bisa mengisi nomor itu di sini. Admin bisa membuat "
                 "login untuk anak yang sudah ada lewat Siswa. Cek daftar Siswa, lalu buat kode murid dari hasil cari di "
                 "atas.", RUTE_SISWA, "Buka daftar Siswa"),
        _langkah(2, "Paket dan jadwal", "Anak atau orang tua memilih paket di Paket belajar. Admin menyetujui bukti "
                 "transfer di sana; tagihan tidak dibuat dari halaman ini.", RUTE_PAKET, "Buka Paket belajar"),
        _langkah(3, "Sambungkan", "Setelah lunas dan belum berjadwal, kunci jadwalnya dari antrean Perlu admin.",
                 "#perlu-admin", "Ke antrean Perlu admin"),
    ])
    # Blok "Cari" dipindah ke dalam kartu ini: hasil carinya memuat aksi "Buat kode murid" dan "Ganti guru",
    # jadi aksinya tidak boleh hilang saat kartu cari terpisah dibuang (mockup tidak punya blok itu).
    isi = ('<p class="admin-meta">Untuk murid dari sebelum aplikasi ada, atau yang daftar lewat WhatsApp. Kode '
           'dibuat sistem, admin tidak mengetik kode sendiri.</p><p class="admin-meta">Cari kode murid, nama anak, '
           'atau 4 angka terakhir WhatsApp orang tua. Huruf kecil dan tanpa strip tetap ketemu.</p>%s%s'
           '<ol class="pen-langkah">%s</ol>%s'
           % (_form_cari(cari["q"]), _hasil_cari(cari), langkah, _bagian_aturan()))
    return _lipat("Masukkan murid lama", isi, buka=bool(cari["q"]))


def _bagian_aturan() -> str:
    a = ringkas_aturan()
    tanpa = _daftar_indonesia(a["tanpa"])
    kode_tertera = "".join('<span class="pen-chip">%s</span>' % _e(t) for t in KODE_TERTERA)
    return ('<section class="admin-kartu pen-kartu" aria-labelledby="h-aturan"><h2 id="h-aturan">Aturan kode murid</h2>'
            '<p class="pen-kode-contoh"><span class="pen-kode">JM-K7P-4QX</span> <span class="admin-meta">awalan JM, '
            'lalu %d karakter acak dibagi 3&ndash;3</span></p><ul class="pen-poin">'
            '<li><b>Acak, bukan berurutan.</b> JM-0001 dan JM-0002 mudah ditebak dan membocorkan jumlah murid; kode acak tidak.</li>'
            '<li><b>Alfabet tanpa huruf yang mirip angka.</b> Memakai %d karakter: angka 2&ndash;9 dan huruf A&ndash;Z, '
            'tanpa %s.</li>'
            '<li><b>Sekitar %d juta kombinasi.</b> Dihitung dari panjang dan alfabet kode, bukan perkiraan.</li>'
            '<li><b>Satu anak, satu kode, selamanya.</b> Dibuat saat cek gratis pertama dan tidak pernah diubah; '
            'kakak-adik mendapat kode masing-masing.</li>'
            '<li><b>Bukan kata sandi.</b> Kode hanya untuk mencari dan menyebut murid, bukan untuk masuk akun.</li>'
            '</ul><span class="admin-meta">Kode tertera di:</span><div class="pen-dipakai">%s</div></section>'
            % (a["panjang"], a["jumlah_karakter"], tanpa, a["juta"], kode_tertera))


def _lipat(judul: str, isi: str, buka: bool = False) -> str:
    """Bagian pendukung di luar mockup, dilipat dengan <details> supaya antrean dan log tetap di atas."""
    atribut = " open" if buka else ""
    return ('<details class="admin-kartu pen-kartu pen-lipat"%s><summary>%s</summary>'
            '<div class="pen-lipat-isi">%s</div></details>' % (atribut, _e(judul), isi))


def _bagian_murid_baru(vm: dict) -> str:
    """Kartu "Murid baru <bulan>, sudah bayar kelas": tidak ada di mockup, jadi dilipat."""
    if not vm or not vm.get("baris"):
        return ""
    baris = "".join(
        '<tr><td data-l="Anak">%s</td><td data-l="Kode"><span class="pen-kode">%s</span></td>'
        '<td data-l="Paket">%s</td><td data-l="Jadwal">%s</td></tr>' % (
            _e(x["nama"]), _e(x["kode"]), _e(x["paket"]), _e(x["jadwal"])) for x in vm["baris"])
    judul = "Murid baru %s, sudah bayar kelas (%d)" % (vm["bulan"], vm.get("jumlah", len(vm["baris"])))
    return _lipat(judul, _tabel(judul, ("Anak", "Kode", "Paket", "Jadwal"), baris, "admin-tabel admin-tabel-kartu"))


def _bagian_peserta(peserta, nama_anak, tempat, sesi, habis) -> str:
    """Peserta paket aktif: pindahan dari halaman Paket belajar (papan P6), tetap baca-saja; kolom Guru / kelompok dan Sesi."""
    return kelas_ui.blok_peserta(peserta, nama_anak=nama_anak, tempat=tempat, sesi=sesi, habis=habis)


def _bagian_kenapa() -> str:
    """Aturan kode murid dan langkah memasukkan murid lama dilipat supaya antrean tetap di atas."""
    return ('<details class="admin-kartu pen-kenapa"><summary>Kenapa?</summary>'
            '<p class="admin-meta">Aturan kode murid, tempat kode tertera, dan langkah memasukkan murid lama.</p>'
            '%s%s</details>' % (_bagian_murid_lama(), _bagian_aturan()))


def halaman(vm: dict) -> str:
    """HTML isi halaman Penempatan & peserta, urut seperti mockup; bagian di luar mockup dilipat."""
    return "".join([
        _stat(vm["stat"]),
        _bagian_antrean(vm["kasus"]),
        _bagian_log(vm["log"], vm["cari"]["q"], vm["stat"].get("ganti")),
        _bagian_peserta(vm.get("peserta") or (), vm.get("nama_peserta") or {}, vm.get("tempat_peserta") or {},
                        vm.get("sesi_peserta") or {}, vm.get("habis_peserta") or frozenset()),
        _bagian_murid_baru(vm.get("murid_baru") or {}),
        _bagian_murid_lama(vm["cari"]),
    ])
