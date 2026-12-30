"""Rute HTTP login dan logout.

Modul ini memiliki renderer login, parsing, autentikasi, sesi, cookie, dan redirect.
Façade ``web.Penangan`` tetap tersedia agar API pemanggil lama bertahan.
"""
from __future__ import annotations

import html
import http.cookies
import logging
import sqlite3
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import auth
import brand
import database
import design_tokens as T
import funnel_flag
import ip_klien
import kontak_akun
import laju_masuk
import sessions
import surel_ortu_alamat

RUTE_LANJUT_MULAI = "/cek-kemampuan/mulai"
RUTE_LANJUT_HASIL = "/cek-kemampuan/hasil"
# Dua tujuan cek persis; hanya berlaku saat sakelar funnel hidup dan hanya
# diikuti untuk peran guru (lihat `proses_masuk`). Bukan prefiks, bukan URL bebas.
TUJUAN_LANJUT_CEK = frozenset({RUTE_LANJUT_MULAI, RUTE_LANJUT_HASIL})

# Beranda tiap peran, dipakai pengalihan login dan tombol "Kembali ke beranda".
BERANDA_PER_PERAN = {"admin": "/admin", "guru": "/guru", "murid": "/murid", "orang_tua": "/orang-tua"}


def beranda_peran(peran: str | None) -> str:
    """Beranda untuk peran ini; anonim atau peran tanpa pemetaan ke "/", bukan ruang guru."""
    return BERANDA_PER_PERAN.get(peran, "/")


# Penanda tetap (tidak memantulkan masukan apa pun) untuk pesan "Kamu sudah keluar" di /masuk.
RUTE_SESUDAH_KELUAR = "/masuk?keluar=1"
COPY_KELUAR_JUDUL = "Kamu sudah keluar"
COPY_KELUAR_ISI = "Sampai jumpa lagi. Masuk lagi kapan saja dengan nama dan sandimu."
COPY_PETUNJUK_NAMA = "Nama login anak, atau nama pengguna guru dan admin."
COPY_LABEL_NAMA = "Nama pengguna"
# Dipakai saat akun orang tua dikenal (`akun_ortu_gate.dikenal`).
COPY_LABEL_NOMOR = "Nomor WhatsApp atau nama login"
COPY_PETUNJUK_NOMOR = (
    "Ayah/Bunda memakai nomor WhatsApp. Anak yang punya login sendiri memakai nama loginnya."
)
# Netral untuk anak, guru, dan admin; tautan "Lupa sandi?" sudah ada di bawah form.
COPY_SANDI_SALAH = "Nama atau sandi belum cocok. Coba lagi."
COPY_BELUM_PUNYA = "Belum punya akun?"
COPY_TAUTAN_DAFTAR = "Daftarkan anak, cek kemampuan gratis"
COPY_CATATAN_ORTU = (
    "Ayah/Bunda tidak perlu akun. Halaman Ayah/Bunda dibuka dari tautan WhatsApp dari tim Jagomat "
    "atau dari akun anak."
)


def tujuan_lanjut(nilai: str) -> str:
    """Tujuan lanjut login: hanya dua rute cek persis (funnel hidup); selain itu kosong.

    Fallback Pendamping dilepas (P10 Fase 4 tahap A): login tidak pernah mengarah ke
    `/pendamping`, dan tujuan bebas tetap ditolak (kosong = redirect bawaan).
    """
    if type(nilai) is str and nilai in TUJUAN_LANJUT_CEK and funnel_flag.funnel_aktif():
        return nilai
    return ""


def _sapaan_masuk() -> str:
    """Judul kartu login; satu sapaan untuk anak, guru, dan admin (varian serah ke orang tua dipensiunkan 3 Des)."""
    return f"""<div class="masuk-sapaan-st">
        <p class="masuk-alis-st">AKUN BELAJARMU</p>
        <h1 class="masuk-judul-st" id="judul-masuk">Selamat datang kembali</h1>
        <p class="masuk-sub-st">{html.escape(T.TAGLINE)}</p>
      </div>"""


def _pintu_daftar(akun_ortu: bool) -> str:
    """Tautan daftar, hanya saat sakelar DAFTAR_AKUN_ANAK hidup; catatan orang tua hanya tanpa akun orang tua."""
    import daftar_anak_gate
    try:
        hidup = daftar_anak_gate.aktif()
    except Exception:  # sakelar tak terbaca: tutup (fail-closed), login tetap jalan
        _log.warning("sakelar DAFTAR_AKUN_ANAK tidak terbaca; tautan daftar disembunyikan")
        hidup = False
    if not hidup:
        return ""
    catatan = "" if akun_ortu else f'<p class="masuk-petunjuk-st">{html.escape(COPY_CATATAN_ORTU)}</p>'
    return (
        '<div class="masuk-daftar-st">'
        f'<p>{html.escape(COPY_BELUM_PUNYA)}</p>'
        f'<a class="masuk-daftar-tautan-st" href="/daftar">{html.escape(COPY_TAUTAN_DAFTAR)} '
        '<span aria-hidden="true">→</span></a>'
        f'{catatan}</div>'
    )


def halaman_masuk(galat: str = "", *, lanjut: str = "", keluar: bool = False, panel: str = "") -> bytes:
    """Render form masuk editorial; façade lama tetap berada di ``web``."""
    from font_lokal import tag_font_lokal, tanpa_impor_font_cdn
    from style_stitch import gaya_stitch
    from offline_browser import SKRIP_OFFLINE
    from teacher_style import SKRIP_MATA_SANDI

    lanjut = tujuan_lanjut(lanjut)
    tujuan = f"/{panel}/masuk" if panel else "/masuk"
    sapaan = _sapaan_masuk()
    import akun_ortu_gate
    akun_ortu = not panel and akun_ortu_gate.dikenal()
    label = COPY_LABEL_NOMOR if akun_ortu else COPY_LABEL_NAMA
    petunjuk = COPY_PETUNJUK_NOMOR if akun_ortu else COPY_PETUNJUK_NAMA
    if panel:
        petunjuk = f"Gunakan nama pengguna akun {panel}."
        sapaan = sapaan.replace("AKUN BELAJARMU", "PANEL " + panel.upper())
        sapaan += '<p class="masuk-petunjuk-st">Sesi panel terpisah. Keluar dari tiap panel sebelum menyerahkan perangkat.</p>'
    isian_lanjut = (
        f'<input type="hidden" name="lanjut" value="{html.escape(lanjut)}">'
        if lanjut else ""
    )
    kabar = (
        '<div class="masuk-galat-st" id="galat-masuk" role="alert" aria-atomic="true">'
        '<b>Periksa kembali</b>'
        f'<p>{html.escape(galat)}</p></div>' if galat else ""
    )
    if keluar and not galat:
        kabar = (
            '<div class="masuk-info-st" role="status" aria-atomic="true">'
            f'<b>{html.escape(COPY_KELUAR_JUDUL)}</b><p>{html.escape(COPY_KELUAR_ISI)}</p></div>'
        )
    deskripsi_galat = ' aria-describedby="galat-masuk"' if galat else ""
    body = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul("Masuk"))}</title>
{brand.tag_kepala()}
{tag_font_lokal()}<style>{tanpa_impor_font_cdn(gaya_stitch())}</style></head>
<body class="st">
<main class="masuk-badan-st" aria-labelledby="judul-masuk">
  <div class="masuk-kepala-st">
    <a class="masuk-brand-st" href="/" aria-label="{html.escape(T.NAMA_PRODUK)} — kembali ke beranda">
      {brand.mark("topbar", kelas="ik-owl")}
      <span class="nama-brand">{html.escape(T.NAMA_PRODUK)}</span>    </a>
  </div>
  <div class="masuk-panel-st">
    <div class="masuk-catatan-st" aria-hidden="true">
      <p class="masuk-alis-st">LEMBAR BARU, SEMANGAT BARU</p>
      <p class="masuk-pesan-st">Mulai lagi,<br><span>dengan caramu.</span></p>
      <div class="masuk-buku-st">
        <span class="masuk-coret-st">✳</span>
        <img class="masuk-maskot-st" src="/aset/maskot-menyapa-v3-240.png"
             width="240" height="240" alt="">
        <span class="masuk-catatan-kecil-st">Satu langkah dulu.</span>
      </div>
    </div>
    <section class="masuk-kartu-st" aria-labelledby="judul-masuk">
      {sapaan}
      {kabar}
      <form class="masuk-form-st" method="post" action="{tujuan}"{deskripsi_galat}>
        {isian_lanjut}
        <div class="masuk-field-st">
          <label for="nama">{html.escape(label)}</label>
          <input type="text" id="nama" name="nama" autocomplete="username"
                 aria-describedby="petunjuk-nama" required>
          <p class="masuk-petunjuk-st" id="petunjuk-nama">{html.escape(petunjuk)}</p>
        </div>
        <div class="masuk-field-st">
          <label for="sandi">Kata sandi</label>
          <input type="password" id="sandi" name="sandi" autocomplete="current-password" required>
        </div>
        <button class="masuk-tombol-st" type="submit">
          Masuk <span aria-hidden="true">→</span>
        </button>
      </form>
      <p class="masuk-link-st"><a href="/lupa-sandi">Lupa sandi?</a></p>{"" if panel else _pintu_daftar(akun_ortu)}
    </section>
  </div>
</main>
<script>{SKRIP_MATA_SANDI}</script><script>{SKRIP_OFFLINE}</script>
</body></html>"""
    return body.encode()


def tangani_get(penangan, jalur: str) -> bool:
    """Render GET /masuk dengan tujuan lanjut yang sudah dikanonkan."""
    if jalur != "/masuk":
        return False
    galat = ""
    q = urllib.parse.parse_qs(
        urllib.parse.urlparse(penangan.path).query,
        keep_blank_values=True,
    )
    if q.get("galat"):
        galat = q["galat"][0]
    nilai_lanjut = q.get("lanjut", [])
    lanjut = tujuan_lanjut(nilai_lanjut[0]) if len(nilai_lanjut) == 1 else ""
    if q.get("keluar") == ["1"]:
        penangan._kirim(halaman_masuk(galat, lanjut=lanjut, keluar=True, panel=getattr(penangan, "panel", "")))
        return True
    penangan._kirim(
        penangan._halaman_masuk_stitch(galat=galat, lanjut=lanjut)
    )
    return True


_log = logging.getLogger(__name__)
# Login tidak boleh tertahan oleh penulisan aktivitas (mis. DB sibuk saat registrasi).
TIMEOUT_AKTIVITAS_DETIK = 0.5


def _pemegang_kontak(kon, principal) -> tuple:
    """Akun yang barisnya memuat nomor penagihan: akun itu sendiri, atau akun murid semua anak milik orang tua."""
    if principal.peran != auth.PERAN_ORANG_TUA:
        return (principal.id_akun,)
    import akun_ortu_store
    import students
    return tuple(students.id_akun_murid_banyak(kon, akun_ortu_store.anak_dari(kon, principal.id_akun)).values())


def _catat_aktivitas_surel(principal) -> None:
    """Retensi alamat email orang tua dihitung dari aktivitas; terpisah dari kontak dan fail-open."""
    try:
        if principal.peran != auth.PERAN_ORANG_TUA:
            return
        waktu = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        surel_ortu_alamat.sentuh_aktivitas(principal.id_akun, waktu, timeout=TIMEOUT_AKTIVITAS_DETIK)
    except Exception as galat:  # noqa: BLE001 - fail-open disengaja
        _log.warning("Catat aktivitas email gagal: %s", type(galat).__name__)


def catat_aktivitas(principal) -> None:
    """Majukan `aktivitas_terakhir` kontak akun yang baru login atau memulai mode anak (fail-open).

    Hanya akun yang sudah punya baris kontak yang ditulis, maksimal sekali per
    hari. Kegagalan apa pun (DB sibuk, berkas hilang, galat lain) tidak boleh
    menggagalkan login; hanya jenis galatnya yang dicatat, tanpa nomor atau
    id_akun. Akun orang tua juga memajukan aktivitas alamat emailnya.
    """
    _catat_aktivitas_surel(principal)
    try:
        uri = Path(database.BAWAAN).resolve().as_uri() + "?mode=rw"
        waktu = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        kon = sqlite3.connect(uri, uri=True, timeout=TIMEOUT_AKTIVITAS_DETIK)
        kon.row_factory = sqlite3.Row  # dipakai `students`
        try:
            for id_akun in _pemegang_kontak(kon, principal):
                kontak_akun.sentuh_aktivitas(kon, id_akun, waktu)
            kon.commit()
        finally:
            kon.close()
    except Exception as galat:  # noqa: BLE001 - fail-open disengaja
        _log.warning("Catat aktivitas login gagal: %s", type(galat).__name__)


def proses_masuk(penangan, data: dict) -> None:
    """Autentikasi dan buat sesi, dengan rate limit serta redirect per peran.

    Di pintu umum isian boleh nomor WhatsApp orang tua (`identitas_masuk`); panel admin/guru memakai isian apa adanya.
    """
    nama = (data.get("nama") or "").strip()
    sandi = data.get("sandi") or ""
    lanjut = tujuan_lanjut(data.get("lanjut", ""))
    ip = ip_klien.ip_klien(penangan.headers, penangan.client_address)
    if not nama or not sandi:
        penangan._kirim(
            penangan._halaman_masuk_stitch(
                "Nama dan sandi wajib diisi.", lanjut=lanjut
            )
        )
        return
    import akun_ortu_layanan
    panel = getattr(penangan, "panel", "")
    nama_akun, kunci = (nama, nama) if panel else akun_ortu_layanan.identitas_masuk(nama)
    if laju_masuk.sedang_diblokir(kunci, ip):
        penangan._kirim(
            penangan._halaman_masuk_stitch(
                "Terlalu banyak percobaan. Coba lagi 15 menit lagi.",
                lanjut=lanjut,
            ),
            429,
        )
        return
    principal = auth.autentikasi(nama_akun, sandi)
    if principal is None or (panel and principal.peran != panel):
        laju_masuk.catat_gagal(kunci, ip)
        penangan._kirim(
            penangan._halaman_masuk_stitch(
                COPY_SANDI_SALAH,
                lanjut=lanjut,
            )
        )
        return
    token = sessions.buat_dari_principal(principal)
    if token is None:
        laju_masuk.catat_gagal(kunci, ip)
        penangan._kirim(
            penangan._halaman_masuk_stitch(
                "Akun berubah saat masuk. Coba lagi.", lanjut=lanjut
            ),
            409,
        )
        return
    laju_masuk.catat_berhasil(kunci, ip)
    laju_masuk.catat_berhasil(principal.pengguna, ip)
    catat_aktivitas(principal)
    tujuan = beranda_peran(principal.peran)
    if principal.peran == "guru" and lanjut:
        tujuan = lanjut
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Set-Cookie", penangan._set_cookie(token))
    # Jangan biarkan akun lama dengan peran sama muncul kembali setelah keluar.
    if panel:
        # Penanda tanpa token agar /masuk hanya menghapus kuki panel yang pernah dipasang.
        penangan.send_header("Set-Cookie", f"panel_{panel}=1; Path=/; Max-Age={sessions.TTL_DETIK}; HttpOnly; SameSite=Lax")
        try:
            lama = http.cookies.SimpleCookie(penangan.headers.get("Cookie", "")).get("osn_sesi")
        except http.cookies.CookieError:
            lama = None
        utama = sessions.ambil_principal(lama.value) if lama else None
        if utama and utama.peran == panel:
            penangan.send_header("Set-Cookie", "osn_sesi=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
    elif principal.peran in ("admin", "guru") and f"panel_{principal.peran}=1" in penangan.headers.get("Cookie", ""):
        peran = principal.peran
        penangan.send_header("Set-Cookie", f"osn_{peran}=; Path=/{peran}; Max-Age=0; HttpOnly; SameSite=Lax")
        penangan.send_header("Set-Cookie", f"panel_{peran}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def tangani_post(penangan, jalur: str) -> bool:
    """Tangani POST login/logout tanpa mengambil rute akun lain."""
    if jalur == "/masuk":
        tubuh = penangan._baca_tubuh(8192)
        if tubuh is None:
            penangan._tolak_isian(413)
            return True
        try:
            mentah = tubuh.decode("utf-8", "strict")
        except UnicodeDecodeError:
            penangan._tolak_isian(400)
            return True
        bidang = urllib.parse.parse_qs(
            mentah, keep_blank_values=True, max_num_fields=32
        )
        data = {kunci: nilai[0] for kunci, nilai in bidang.items()}
        if len(bidang.get("lanjut", [])) != 1:
            data.pop("lanjut", None)
        penangan._handle_masuk(data)
        return True
    if jalur != "/keluar":
        return False

    token = penangan._ambil_token()
    if token:
        sessions.hapus(token)
        # Jendela sandi admin 15 menit tidak boleh hidup setelah keluar.
        import admin_reauth_jendela
        admin_reauth_jendela.tutup(token)
        import tirai_orang_tua
        tirai_orang_tua.tutup_sesi(token)
    penangan.send_response(303)
    panel = getattr(penangan, "panel", "")
    penangan.send_header("Location", ("/" + panel if panel else "") + RUTE_SESUDAH_KELUAR)
    penangan.send_header("Set-Cookie", penangan._set_cookie(None))
    if panel:
        penangan.send_header("Set-Cookie", f"panel_{panel}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
    return True
