"""Renderer HTML halaman admin cetakan soal berpola (tanpa DB, tanpa I/O; satu skrip inline untuk pratinjau langsung): daftar per bab,
form baru, dan periksa (pola, 10 contoh soal, uji kelayakan, riwayat, aksi menurut status).

Form hanya membawa csrf, tinjauan, sandi ulang, dan isian cetakan; target (kelas/bab atau id/revisi) hidup di
tinjauan bertanda tangan, bukan di field. SEMUA nilai dinamis (judul, teks, pembahasan, ekspresi, soal hasil,
pesan galat, nama pelaku) di-escape: isi cetakan nanti juga datang dari draf AI (C3), jadi anggap stored-XSS.
"""
from __future__ import annotations

from typing import Dict, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import admin_kurikulum_cetakan_form as form
import admin_labels
import admin_pola
import cetakan_pola as pola
import nama_akun
import cetakan_store as store
import kurikulum_kelas as kk
from admin_komponen import e
from admin_kurikulum_tab import TAB_KURIKULUM, tab_kurikulum
from kontrol_pil import pil

RUTE = "/admin/kurikulum/cetakan"
RUTE_BARU = RUTE + "/baru"
RUTE_PRATINJAU = RUTE_BARU + "/pratinjau"  # POST dari form baru yang sama; tanpa tulis store
RUTE_PRATINJAU_FRAGMEN = RUTE_BARU + "/pratinjau-fragmen"  # POST pratinjau langsung (JS): hanya panel, tanpa tulis
ID_WADAH_PRATINJAU = "kur-pratinjau-langsung"
ATRIBUT_CONTOH = "data-pratinjau-contoh"  # penanda panel pratinjau; JS hanya mengganti panel bertanda ini
BANYAK_PRATINJAU = 3  # contoh soal pada pratinjau form baru (KP-39)
RUTE_PERIKSA = RUTE + "/periksa"
RUTE_UBAH = RUTE + "/ubah"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_NONAKTIFKAN = RUTE + "/nonaktifkan"
RUTE_AKTIFKAN = RUTE + "/aktifkan"
RUTE_KURIKULUM = "/admin/kurikulum"
AKSI_BUAT = "buat_cetakan_soal"
AKSI_UBAH = "ubah_cetakan_soal"
AKSI_SETUJUI = "setujui_cetakan_soal"
AKSI_NONAKTIFKAN = "nonaktifkan_cetakan_soal"
AKSI_AKTIFKAN = "aktifkan_cetakan_soal"
FIELD_BUAT = form.FIELD_ISI
FIELD_UBAH = form.FIELD_ISI
JUDUL_DAFTAR = "Cetakan soal"
def subjudul_daftar(bab: kk.Bab) -> str:
    return "%s · cetakan berpola: draf diperiksa dulu, baru disetujui." % bab.judul
JUDUL_PERIKSA = "Periksa cetakan soal"
SUBJUDUL_PERIKSA = "Pola, 10 contoh soal beserta kunci yang dihitung mesin, dan riwayat. Kunci tidak pernah ditulis tangan."

LABEL_STATUS = {store.STATUS_DRAF: "Draf", store.STATUS_AKTIF: "Aktif", store.STATUS_NONAKTIF: "Nonaktif"}
LABEL_SUMBER = {"manual": "Ditulis manual", "ai": "Draf AI"}
NADA_STATUS = {store.STATUS_DRAF: "perhatian", store.STATUS_AKTIF: "baik", store.STATUS_NONAKTIF: "netral"}
COPY_DAFTAR_BAB = "Semua status ikut tampil. Cetakan aktif ikut tabel Kurikulum dan Buat soal."
LABEL_AKSI = {"buat": "dibuat", "ubah": "diubah", "setujui": "disetujui", "nonaktifkan": "dinonaktifkan",
              "aktifkan": "diaktifkan kembali"}
COPY_HASIL = {
    "dibuat": "Cetakan draf tersimpan. Periksa contoh soalnya, lalu setujui bila sudah benar.",
    "tersimpan": "Perubahan draf tersimpan. Contoh soal di bawah dihitung ulang dari isi terbaru.",
    "disetujui": "Cetakan disetujui dan sekarang aktif: ikut tabel Kurikulum Merdeka dan Buat soal.",
    "dinonaktifkan": "Cetakan dinonaktifkan dan tidak lagi tampil di tabel maupun Buat soal. Riwayat tetap ada.",
    "diaktifkan": "Cetakan diaktifkan kembali.",
}
KODE_HASIL = frozenset(COPY_HASIL)
COPY_GALAT_KONFLIK = (
    "Cetakan ini sudah diubah sejak halaman dibuka. Buka ulang halaman periksa, lihat nilai terbaru, "
    "lalu coba lagi. Tidak ada yang diubah."
)
COPY_GALAT_ISIAN = "Isian tidak sah. Tidak ada yang diubah."
COPY_TIDAK_SIAP = (
    "Database cetakan tidak dapat diubah atau tidak dapat dibaca di server ini. "
    "Tidak ada yang diubah. Operator perlu memeriksa berkas cetakan."
)
COPY_PETUNJUK = (
    "Tulis teks soal dengan placeholder seperti {a} atau {nama}, isi variabel beserta rentangnya, dan rumus "
    "kunci dari variabel itu (angka, variabel, + - * // % dan kurung). Syarat (misalnya a + b <= 99) "
    "membatasi nilai yang boleh keluar. Kunci selalu dihitung mesin dari rumus; pembahasan boleh memakai {kunci}."
)
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah cetakan."
CONTOH_TEKS = "{nama} punya {a} kelereng. Ia diberi {b} kelereng lagi. Berapa kelereng {nama} sekarang?"
PLACEHOLDER = {
    "judul": "Penjumlahan dua angka dalam soal cerita", "teks": CONTOH_TEKS, "kunci": "a + b",
    "pembahasan": "{a} + {b} = {kunci}", "syarat_1": "a + b <= 99",
    "var_1_nama": "a", "var_1_min": "10", "var_1_max": "50",
    "var_2_nama": "b", "var_2_min": "1", "var_2_max": "40",
}

Token = Tuple[str, str]
Tokens = Optional[Dict[str, Token]]


def url_daftar(kelas: int, bab: int) -> str:
    return "%s?%s" % (RUTE, urlencode({"kelas": kelas, "bab": bab}))


def url_periksa(id_cetakan: int, hasil: Optional[str] = None) -> str:
    kueri = {"id": id_cetakan}
    if hasil is not None:
        kueri["hasil"] = hasil
    return "%s?%s" % (RUTE_PERIKSA, urlencode(kueri))


def _hidden(csrf: str, tinjauan: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(csrf), e(tinjauan)))


def _sandi() -> str:
    # Sandi tidak pernah diisi ulang oleh server (juga saat galat); selalu kosong.
    return ('<label>Sandi admin saat ini<input type="password" name="reauth" value="" required '
            'autocomplete="current-password"></label>')


def _atribut_placeholder(nama: str) -> str:
    return ' placeholder="%s"' % e(PLACEHOLDER[nama]) if nama in PLACEHOLDER else ""


def _teks(nama: str, label: str, nilai: Dict[str, str], *, wajib: bool = True) -> str:
    return '<label>%s<input type="text" name="%s" value="%s"%s%s></label>' % (
        e(label), nama, e(nilai[nama]), _atribut_placeholder(nama), " required" if wajib else "")


def _area(nama: str, label: str, nilai: Dict[str, str], *, wajib: bool = True) -> str:
    return '<label>%s<textarea name="%s" rows="3"%s%s>%s</textarea></label>' % (
        e(label), nama, _atribut_placeholder(nama), " required" if wajib else "", e(nilai[nama]))


def _pilih_nama(nilai: Dict[str, str]) -> str:
    opsi = tuple((v, v) for v in form.PILIHAN_NAMA)
    return pil("nama", opsi, nilai["nama"], legend="Pakai nama anak ({nama}) di teks")


def _baris_isian(nama: str, isi: str, label_hapus: str, *, tersembunyi: bool = False) -> str:
    """Satu baris daftar (variabel/syarat) dengan tombol × yang dimunculkan skrip. Baris tersembunyi tetap terkirim
    (isiannya kosong) sehingga tanpa skrip form berperilaku seperti N+1 baris."""
    return ('<li data-baris="%s"%s>%s<button class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" '
            'type="button" data-hapus-baris style="display:none" aria-label="%s">&times;</button></li>'
            % (nama, " hidden" if tersembunyi else "", isi, e(label_hapus)))


def _daftar(nama: str, label: str, isi: str, tambah: str) -> str:
    """Daftar baris beserta tombol "+ Tambah …" yang disembunyikan sampai skrip menemukan baris tersembunyi."""
    return ('<ul class="kurikulum-daftar" aria-label="%s" data-daftar="%s">%s</ul>'
            '<button class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" type="button" '
            'data-tambah-baris="%s" style="display:none">%s</button>'
            % (e(label), nama, isi, nama, e(tambah)))


def _baris_variabel(no: int, nilai: Dict[str, str], *, tersembunyi: bool = False) -> str:
    kolom = "".join(_teks("var_%d_%s" % (no, b), label, nilai, wajib=False)
                    for b, label in (("nama", "Variabel %d (satu huruf kecil)" % no), ("min", "Terkecil"),
                                     ("max", "Terbesar")))
    return _baris_isian("variabel", kolom, "Hapus variabel %d" % no, tersembunyi=tersembunyi)


def _maks_variabel(nilai: Dict[str, str]) -> int:
    """Indeks variabel terakhir yang terisi (0 bila kosong): dasar render N+1."""
    terpakai = [no for no in range(1, form.BANYAK_VARIABEL + 1)
                if any(nilai["var_%d_%s" % (no, b)].strip() for b in ("nama", "min", "max"))]
    return max(terpakai) if terpakai else 0


def _maks_syarat(nilai: Dict[str, str]) -> int:
    terpakai = [no for no in range(1, form.BANYAK_SYARAT + 1) if nilai["syarat_%d" % no].strip()]
    return max(terpakai) if terpakai else 0


def _bidang_isi(nilai: Dict[str, str]) -> str:
    """Isian form cetakan. Hanya N+1 baris yang tampil tanpa skrip; sisanya tersembunyi (tetap terkirim, kosong).
    Skrip kecil di dalam form memunculkan baris dan tombol × / + Tambah (validasi tetap di server)."""
    tampil_var = min(_maks_variabel(nilai) + 1, form.BANYAK_VARIABEL)
    variabel = "".join(_baris_variabel(no, nilai, tersembunyi=no > tampil_var)
                       for no in range(1, form.BANYAK_VARIABEL + 1))
    tampil_syarat = min(_maks_syarat(nilai) + 1, form.BANYAK_SYARAT)
    syarat_lanjut = "".join(
        _baris_isian("syarat", _teks("syarat_%d" % no, "Syarat %d" % no, nilai, wajib=False),
                      "Hapus syarat %d" % no, tersembunyi=no > tampil_syarat)
        for no in range(2, form.BANYAK_SYARAT + 1))
    rumus_dan_syarat_1 = '<div class="admin-form-baris">%s%s</div>' % (
        _teks("kunci", "Rumus kunci jawaban", nilai), _teks("syarat_1", "Syarat 1", nilai, wajib=False))
    return (
        _teks("judul", "Judul", nilai) + _area("teks", "Teks soal", nilai) + _pilih_nama(nilai)
        + _daftar("variabel", "Variabel", variabel, "+ Tambah variabel")
        + rumus_dan_syarat_1
        + _daftar("syarat", "Syarat", syarat_lanjut, "+ Tambah syarat")
        + _area("pembahasan", "Pembahasan (boleh kosong)", nilai, wajib=False)
        + "<script>%s</script>" % SKRIP_DAFTAR_BARIS)


def _form_isi(aksi_url: str, token: Token, nilai: Dict[str, str], tombol: str, tambahan: str = "") -> str:
    return (
        '<form class="admin-form-bagian" method="post" action="%s">%s%s%s'
        '<button class="admin-tombol" type="submit">%s</button>%s</form>'
        % (aksi_url, _hidden(*token), _bidang_isi(nilai), _sandi(), e(tombol), tambahan))


def _form_pindah(aksi_url: str, token: Token, catatan: str, tombol: str) -> str:
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s'
        '<p class="admin-meta">%s</p>%s<button class="admin-tombol" type="submit">%s</button></form>'
        % (aksi_url, _hidden(*token), e(catatan), _sandi(), e(tombol)))


form_pindah = _form_pindah  # dipakai juga form draf AI (C3): csrf + tinjauan + sandi ulang, tanpa isian lain


def _umpan_balik(hasil: Optional[str], galat: Optional[str]) -> str:
    teks = ""
    if galat:
        teks += '<p class="admin-kartu admin-galat" role="alert">%s</p>' % e(galat)
    if hasil in COPY_HASIL:
        teks += '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])
    return teks


def _kepala_bab(kelas: int, bab: kk.Bab) -> str:
    sub = "".join("<li>%s</li>" % e(x) for x in bab.sub_materi)
    return '<h2>Kelas %d · Bab %d: %s</h2><ul>%s</ul>' % (kelas, bab.nomor, e(bab.judul), sub)


def _balik(teks: str, href: str) -> str:
    return '<p><a href="%s">&larr; %s</a></p>' % (e(href), e(teks))


def _baris_daftar(item: store.ItemCetakan) -> str:
    """Baris cetakan seperti baris antre (mockup): judul, revisi dan tanggal, chip status, tombol kecil Periksa."""
    return (
        '<li class="admin-baris-cetakan"><div><strong>%s</strong>'
        '<span class="admin-meta">revisi %d · diperbarui %s</span></div>'
        '<div class="admin-aksi-baca">%s %s</div></li>'
        % (e(item.cetakan.judul), item.revisi, e(admin_labels.tanggal(item.diperbarui)),
           admin_pola.chip(LABEL_STATUS[item.status], NADA_STATUS[item.status]),
           admin_pola.tombol_baris("Periksa", url_periksa(item.id))))


def halaman_daftar(kelas: int, bab: kk.Bab, items: Sequence[store.ItemCetakan], *, atas: str = "",
                   ai: str = "", token: Optional[Token] = None, nilai: Optional[Dict[str, str]] = None,
                   galat: Optional[str] = None, pratinjau: Optional[Sequence[pola.SoalCetakan]] = None) -> str:
    """Satu layar cetakan per bab (mockup): tab, jejak, kepala bab, daftar cetakan, lalu form kiri dan pratinjau kanan.

    Dipakai daftar (GET), /baru, dan semua render ulang POST, supaya layarnya sama. `atas` = ringkasan permintaan
    draf AI (C3) dan `ai` = kartu tombol draf AI (HTML dari renderer sendiri, sudah di-escape). `token` None = sesi
    tanpa kuki (baca-saja, tanpa form)."""
    return (
        tab_kurikulum(TAB_KURIKULUM)
        + '<p class="admin-jejak"><a href="%s">Kurikulum</a> › Cetakan</p>' % e(RUTE_KURIKULUM) + atas
        + '<section class="admin-kartu">%s</section>' % _kepala_bab(kelas, bab) + ai
        + _bagian_daftar(items)
        + _umpan_balik(None, galat)
        + _bagian_baru_dan_pratinjau(token, nilai, pratinjau))


def _bagian_daftar(items: Sequence[store.ItemCetakan]) -> str:
    """Daftar cetakan satu bab; kosong = keadaan kosong bermaskot (mockup), bukan satu baris teks."""
    if not items:
        return admin_pola.kosong("Belum ada cetakan", "Belum ada cetakan untuk bab ini.")
    return ('<section class="admin-kartu"><h2>Cetakan bab ini</h2><p class="admin-meta">%s</p><ul class="kurikulum-daftar" '
            'aria-label="Cetakan bab ini">%s</ul></section>' % (e(COPY_DAFTAR_BAB), "".join(_baris_daftar(i) for i in items)))


def _tombol_pratinjau() -> str:
    """Tombol sekunder pada form baru: POST ke rute pratinjau (token sama), bukan simpan."""
    return ('<button class="admin-tombol admin-tombol-sekunder" type="submit" formaction="%s">'
            'Pratinjau %d soal</button>' % (RUTE_PRATINJAU, BANYAK_PRATINJAU))


def _bagian_baru(token: Optional[Token], nilai: Optional[Dict[str, str]]) -> str:
    if token is None:
        return '<section class="admin-kartu"><p class="admin-meta">%s</p></section>' % e(COPY_TANPA_SESI)
    return '<section class="admin-kartu"><h2>Cetakan baru</h2><p class="admin-meta">%s</p>%s</section>' % (
        e(COPY_PETUNJUK), _form_isi(RUTE_BARU, token, nilai if nilai is not None else form.kosong(),
                                    "Simpan sebagai draf", _tombol_pratinjau()))


def _pratinjau_baru(contoh: Sequence[pola.SoalCetakan]) -> str:
    """Contoh dari isian form yang BELUM disimpan; kunci dihitung mesin, tidak pernah ditulis tangan."""
    if not contoh:
        isi = '<p class="admin-meta">Tidak ada contoh soal yang bisa dibuat dari isian ini.</p>'
    else:
        isi = '<ol class="kur-soal-daftar">%s</ol>' % "".join("<li>%s</li>" % baris_soal(s, "Kunci") for s in contoh)
    return ('<section class="admin-kartu" %s><h2>Pratinjau %d soal dari cetakan ini</h2><p class="admin-meta">Dihitung mesin '
            'dari isian di bawah dan belum disimpan; kunci tidak ditulis tangan.</p>%s</section>' % (ATRIBUT_CONTOH, len(contoh), isi))


def _wadah_langsung(isi: str = "") -> str:
    """Tempat pratinjau langsung yang diisi JS lewat fragmen. Tanpa isi = tersembunyi sampai pembaruan pertama."""
    return '<div id="%s" data-url="%s"%s>%s</div>' % (
        ID_WADAH_PRATINJAU, e(RUTE_PRATINJAU_FRAGMEN), "" if isi else " hidden", isi)


def fragmen_pratinjau(contoh: Sequence[pola.SoalCetakan]) -> str:
    """Fragmen pembaruan langsung: panel yang sama persis dengan panel di halaman penuh."""
    return _pratinjau_baru(contoh)


def fragmen_galat(pesan: str) -> str:
    """Fragmen galat untuk isian belum sah; memakai penanda panel yang sama agar JS menggantinya.
    "Coba lagi" menuju wadah, bukan muat ulang, supaya isian yang sedang diketik tidak hilang."""
    return '<div %s>%s</div>' % (ATRIBUT_CONTOH, admin_pola.galat_kartu(
        "Pratinjau belum bisa dibuat", pesan, "#" + ID_WADAH_PRATINJAU))


# Skrip kecil daftar variabel/syarat (satu blok <script> polos di dalam form; hash CSP otomatis dari web.py).
# Menampilkan tombol × dan + Tambah, mengosongkan isian baris yang dihapus, lalu memicu "input" agar pratinjau ikut.
SKRIP_DAFTAR_BARIS = """(function(){
var skrip=document.currentScript,form=skrip&&skrip.closest('form');
if(!form){return;}
function barisDi(daftar){return Array.prototype.filter.call(daftar.children,function(li){return li.hasAttribute('data-baris');});}
function perbarui(daftar){
var baris=barisDi(daftar);
baris.forEach(function(li){var x=li.querySelector('[data-hapus-baris]');if(x){x.style.display=li.hidden?'none':'';}});
var tambah=form.querySelector('[data-tambah-baris="'+daftar.getAttribute('data-daftar')+'"]');
if(tambah){tambah.style.display=baris.some(function(li){return li.hidden;})?'':'none';}
}
function daftarBernama(nama){return form.querySelector('[data-daftar="'+nama+'"]');}
Array.prototype.forEach.call(form.querySelectorAll('[data-daftar]'),perbarui);
form.addEventListener('click',function(ev){
var sasaran=ev.target;
if(!(sasaran instanceof Element)){return;}
var hapus=sasaran.closest('[data-hapus-baris]'),tambah=sasaran.closest('[data-tambah-baris]');
if(hapus&&form.contains(hapus)){
var li=hapus.closest('li[data-baris]');
Array.prototype.forEach.call(li.querySelectorAll('input'),function(i){i.value='';});
li.hidden=true;perbarui(li.parentNode);
form.dispatchEvent(new Event('input',{bubbles:true}));
return;
}
if(tambah&&form.contains(tambah)){
var daftar=daftarBernama(tambah.getAttribute('data-tambah-baris'));
var sisa=barisDi(daftar).filter(function(li){return li.hidden;});
if(sisa.length){sisa[0].hidden=false;var isian=sisa[0].querySelector('input');if(isian){isian.focus();}}
perbarui(daftar);
}
});
})();"""


# Skrip pratinjau langsung (satu-satunya skrip inline form baru; hashnya masuk CSP halaman itu saja).
# Sandi dikirim hanya bila terisi. Respons tanpa panel (sandi salah, tinjauan kedaluwarsa, galat server)
# menghentikan pembaruan sampai kolom sandi diubah, supaya pembatas reauth tidak terkuras oleh debounce.
SKRIP_PRATINJAU_LANGSUNG = """(function(){
var wadah=document.getElementById('kur-pratinjau-langsung');
if(!wadah||!window.fetch||!window.DOMParser){return;}
var bungkus=wadah.parentNode,form=bungkus.querySelector('form');
var sandi=form&&form.querySelector('input[type=password]');
if(!sandi){return;}
var TUNDA_MS=400,tunda=null,giliran=0,terhenti=false;
var GALAT='Pratinjau langsung berhenti. Ubah kolom sandi admin untuk mencoba lagi.';
function tampil(simpul){wadah.replaceChildren(simpul);wadah.hidden=false;bungkus.classList.remove('kur-cetakan-satu');}
function catat(pesan){
var kartu=document.createElement('section'),teks=document.createElement('p');
kartu.className='admin-kartu';teks.className='admin-meta';teks.textContent=pesan;
kartu.appendChild(teks);tampil(kartu);
}
function muat(){
if(terhenti){return;}
if(!sandi.value){catat('Ketik sandi admin untuk melihat pratinjau langsung, atau tekan Pratinjau 3 soal.');return;}
var nomor=++giliran;
fetch(wadah.getAttribute('data-url'),{method:'POST',credentials:'same-origin',body:new URLSearchParams(new FormData(form))})
.then(function(r){return r.text();})
.then(function(teks){
if(nomor!==giliran){return;}
var panel=new DOMParser().parseFromString(teks,'text/html').querySelector('[data-pratinjau-contoh]');
if(panel){tampil(panel);return;}
terhenti=true;catat(GALAT);
},function(){
if(nomor===giliran){terhenti=true;catat(GALAT);}
});
}
function jadwal(){clearTimeout(tunda);tunda=setTimeout(muat,TUNDA_MS);}
sandi.addEventListener('change',function(){terhenti=false;jadwal();});
form.addEventListener('input',function(e){if(e.target!==sandi){jadwal();}});
form.addEventListener('change',function(e){if(e.target!==sandi){jadwal();}});
})();"""


def _bagian_baru_dan_pratinjau(token: Optional[Token], nilai: Optional[Dict[str, str]],
                              pratinjau: Optional[Sequence[pola.SoalCetakan]]) -> str:
    """Isian baru dan pratinjau 3 soal berdampingan (mockup): isian kiri, contoh kanan; satu kolom di HP.
    Tanpa pratinjau, kolom kanan disiapkan kosong untuk pembaruan langsung; kelas kur-cetakan-satu menahan
    isian satu kolom sampai pembaruan pertama."""
    if pratinjau is not None:
        return '<div class="kur-cetakan-dua">%s%s</div>' % (
            _bagian_baru(token, nilai), _wadah_langsung(_pratinjau_baru(pratinjau)))
    if token is None:
        return _bagian_baru(token, nilai)
    return '<div class="kur-cetakan-dua kur-cetakan-satu">%s%s</div>' % (
        _bagian_baru(token, nilai), _wadah_langsung())


def _daftar_pola(c: pola.Cetakan) -> str:
    variabel = ", ".join("%s: %d sampai %d" % v for v in c.variabel)
    syarat = "; ".join(c.syarat) or "tanpa syarat"
    return (
        '<dl class="admin-rincian"><dt>Teks soal</dt><dd>%s</dd><dt>Variabel</dt><dd>%s</dd>'
        '<dt>Nama anak</dt><dd>%s</dd><dt>Syarat</dt><dd>%s</dd><dt>Rumus kunci</dt><dd><code>%s</code></dd>'
        '<dt>Pembahasan</dt><dd>%s</dd></dl>' % (
            e(c.teks), e(variabel), "ya" if c.nama else "tidak", e(syarat), e(c.kunci), e(c.pembahasan or "-")))


def _kepala_item(item: store.ItemCetakan) -> str:
    return (
        '<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">Kelas %d · Bab %d · %s · %s · revisi %d · '
        'diperbarui %s</p>%s</section>' % (
            e(item.cetakan.judul), item.kelas, item.bab, e(LABEL_STATUS[item.status]), e(LABEL_SUMBER[item.sumber]),
            item.revisi, e(admin_labels.tanggal(item.diperbarui)), _daftar_pola(item.cetakan)))


def _tampil_angka(teks: str) -> str:
    return pola.ribuan(int(teks)) if teks.isdigit() else teks


def baris_soal(soal: pola.SoalCetakan, label_kunci: str = "Kunci jawaban:") -> str:
    """Soal cetakan satu blok: teks, kunci (titik ribuan), pembahasan; semua di-escape. `label_kunci` ikut halaman pemanggil."""
    pembahasan = ('<p class="admin-meta">Pembahasan: %s</p>' % e(soal.pembahasan)) if soal.pembahasan else ""
    return ('<div class="kur-soal"><p>%s</p></div><p class="kur-kunci"><strong>%s</strong> %s</p>%s'
            % (e(soal.teks), e(label_kunci), e(_tampil_angka(soal.kunci)), pembahasan))


def _contoh(contoh: Sequence[pola.SoalCetakan]) -> str:
    if not contoh:
        isi = '<p class="admin-meta">Tidak ada contoh soal yang bisa dibuat dari pola ini.</p>'
    else:
        isi = '<ol class="kur-soal-daftar">%s</ol>' % "".join("<li>%s</li>" % baris_soal(s) for s in contoh)
    return ('<section class="admin-kartu"><h2>%d contoh soal</h2><p class="admin-meta">Dihitung mesin dari isi '
            'tersimpan; kunci tidak ditulis tangan.</p>%s</section>' % (pola.BANYAK_CONTOH, isi))


def _kelayakan(hasil: pola.HasilKelayakan) -> str:
    if hasil.lolos:
        isi = "Lolos uji kelayakan: %d soal unik dari %d seed (minimal %d)." % (
            hasil.jumlah_unik, pola.JUMLAH_SAMPEL, pola.MIN_UNIK)
    else:
        isi = "Belum lolos uji kelayakan: %s." % "; ".join(hasil.alasan)
    return '<section class="admin-kartu"><h2>Uji kelayakan</h2><p>%s</p></section>' % e(isi)


def _entri_riwayat(r: store.RiwayatCetakan, peta_nama: Mapping[str, str]) -> str:
    perubahan = ""
    if r.aksi not in ("buat", "ubah") and r.lama and r.baru:
        perubahan = " · %s → %s" % (r.lama, r.baru)
    return '<li><p class="kurikulum-kepala">Revisi %d · %s</p><p class="admin-meta">%s · %s%s</p></li>' % (
        r.revisi, e(LABEL_AKSI.get(r.aksi, r.aksi)), e(admin_labels.tanggal(r.dibuat)),
        e(nama_akun.nama(r.actor_id, peta_nama)), e(perubahan))


def _riwayat(daftar: Sequence[store.RiwayatCetakan], peta_nama: Mapping[str, str]) -> str:
    if not daftar:
        isi = '<p class="admin-meta">Belum ada riwayat terbaca untuk cetakan ini.</p>'
    else:
        isi = '<ul class="kurikulum-daftar" aria-label="Riwayat">%s</ul>' % "".join(
            _entri_riwayat(r, peta_nama) for r in daftar)
    return '<section class="admin-kartu"><h2>Riwayat terakhir</h2>%s</section>' % isi


def _aksi(item: store.ItemCetakan, tokens: Tokens, nilai: Optional[Dict[str, str]]) -> str:
    if tokens is None:
        return '<section class="admin-kartu"><p class="admin-meta">%s</p></section>' % e(COPY_TANPA_SESI)
    if item.status == store.STATUS_DRAF:
        awal = nilai if nilai is not None else form.dari_cetakan(item.cetakan)
        return (
            '<section class="admin-kartu"><h2>Ubah draf</h2><p class="admin-meta">%s</p>%s</section>'
            '<section class="admin-kartu"><h2>Setujui</h2>%s</section>' % (
                e(COPY_PETUNJUK), _form_isi(RUTE_UBAH, tokens[AKSI_UBAH], awal, "Simpan perubahan"),
                _form_pindah(RUTE_SETUJUI, tokens[AKSI_SETUJUI],
                             "Setuju berarti cetakan ini aktif dan ikut tabel Kurikulum Merdeka dan Buat soal. "
                             "Isi yang tersimpan diuji kelayakannya lagi saat disetujui.", "Setujui")))
    if item.status == store.STATUS_AKTIF:
        return '<section class="admin-kartu"><h2>Nonaktifkan</h2>%s</section>' % _form_pindah(
            RUTE_NONAKTIFKAN, tokens[AKSI_NONAKTIFKAN],
            "Cetakan langsung hilang dari tabel dan Buat soal. Riwayat tetap ada dan bisa diaktifkan kembali.",
            "Nonaktifkan")
    return '<section class="admin-kartu"><h2>Aktifkan kembali</h2>%s</section>' % _form_pindah(
        RUTE_AKTIFKAN, tokens[AKSI_AKTIFKAN],
        "Isi diuji kelayakannya lagi; bila lolos cetakan aktif kembali.", "Aktifkan kembali")


def halaman_periksa(item: store.ItemCetakan, *, contoh: Sequence[pola.SoalCetakan], kelayakan: pola.HasilKelayakan,
                    riwayat: Sequence[store.RiwayatCetakan], tokens: Tokens, hasil: Optional[str] = None,
                    galat: Optional[str] = None, nilai: Optional[Dict[str, str]] = None,
                    peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Isi halaman periksa. `tokens` None = sesi tanpa kuki (baca-saja). `nilai` = isian form edit yang
    diketik sebelumnya (dipertahankan); contoh dan uji kelayakan selalu atas isi TERSIMPAN."""
    return (
        tab_kurikulum(TAB_KURIKULUM) + _balik("Kembali ke daftar cetakan bab", url_daftar(item.kelas, item.bab))
        + _umpan_balik(hasil, galat) + _kepala_item(item) + _contoh(contoh) + _kelayakan(kelayakan)
        + _aksi(item, tokens, nilai) + _riwayat(riwayat, peta_nama or {}))
