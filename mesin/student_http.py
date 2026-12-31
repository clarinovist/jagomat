"""Permukaan HTTP murid; parsing, palang akun, dan pemetaan respons.

Modul ini sengaja tidak diimpor balik oleh ``students`` atau ``student_pages``.
``web.Penangan`` tetap memiliki primitive respons, identitas, dan provider foto;
rute di sini hanya mengatur alur HTTP murid di atas primitive tersebut.
"""
from __future__ import annotations

import html
import urllib.parse

import akun_ortu_http
import attachments as lampiran_mod
import auth
import database
import sessions
from support_pages import halaman_pesan_murid as _halaman

PESAN_SESI_HABIS = ("Sesi kamu sudah habis atau akun lain masuk di perangkat ini. "
                    "Masuk lagi dengan nama & sandimu, ya.")



def _kode_murid_beranda(kon, siswa_id: int) -> str:
    """Kode murid anak (K-C, bukan rahasia) di beranda Ruang Anak; belum dibuat = "" (halaman tidak berubah)."""
    import html as _html
    import kode_murid
    kode = kode_murid.ambil(kon, siswa_id)
    return '<p class="kode-murid-anak">Kode murid kamu: <strong>%s</strong></p>' % _html.escape(kode) if kode else ""

def alamat_masuk_murid(penangan) -> str:
    """Tujuan 303 saat murid belum sah: pesan sesi habis hanya bila ada kuki sesi.

    Anak yang belum pernah masuk (tanpa kuki/Basic) cukup melihat form /masuk polos;
    kredensial yang ada tetapi tidak sah untuk murid (kedaluwarsa, akun lain, peran
    bukan murid) tetap diberi tahu alasannya. Status dan palang tidak berubah.

    Sesi orang tua yang masih sah (tombol kembali sesudah PIN) diarahkan ke halamannya sendiri, bukan "sesi habis".
    """
    token = penangan._ambil_token()
    if not token and not penangan.headers.get("Authorization"):
        return "/masuk"
    principal = sessions.ambil_principal(token) if token else None
    if principal is not None and principal.peran == auth.PERAN_ORANG_TUA:
        return akun_ortu_http.halaman.RUTE_BERANDA
    return "/masuk?" + urllib.parse.urlencode({"galat": PESAN_SESI_HABIS})


def _id_akun(pengguna: str):
    """`id_akun` akun murid ini (None bila akun warisan tanpa id)."""
    akun = auth.cari_akun(pengguna)
    return None if akun is None else akun.get("id_akun")


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """Tangani seluruh GET ``/murid``; False bila jalur bukan milik modul."""
    if jalur != "/murid" and not jalur.startswith("/murid/"):
        return False
    try:
        with database.buka() as kon:
            _get(penangan, kon, jalur, jalur_penuh)
    except (ValueError, IndexError):
        penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
    return True


def _get_akun_siap(penangan, kon, nama_login: str, siswa_id: int) -> bool:
    """Layar "Akun siap" sesudah daftar (Pintu Masuk F4). Sakelar DAFTAR_AKUN_ANAK mati = False (jatuh ke 404 biasa).

    Baca-saja; identitas hanya dari sesi. Tidak menampilkan sandi, kontak orang tua, atau kode murid.
    """
    import akun_siap_pages
    import cek_murid
    import cek_status
    import daftar_anak_gate
    if not daftar_anak_gate.aktif() or akun_ortu_http.akun_internal(nama_login):
        return False  # akun internal tidak punya nama login yang bisa dicatat
    baris = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    penangan._kirim_privat(akun_siap_pages.halaman(
        nama_login=nama_login, nama_lengkap=baris["nama"] if baris else None,
        kelas=cek_status.kelas_anak(kon, siswa_id), cek_aktif=cek_murid.gerbang_aktif()))
    return True


def _get(penangan, kon, jalur: str, jalur_penuh: str) -> None:
    """Rute GET murid dengan koneksi yang sudah dibuka caller dispatch."""
    import student_pages
    import students

    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        penangan.send_response(303)
        penangan.send_header("Location", alamat_masuk_murid(penangan))
        penangan.send_header("Content-Length", "0")
        penangan.end_headers()
        return

    siswa_id = students.siswa_dari_akun(kon, kredensial[0])
    if siswa_id is None:
        sapaan = "" if akun_ortu_http.akun_internal(kredensial[0]) else ", " + html.escape(kredensial[0])
        penangan._kirim(_halaman(
            "Belum terhubung",
            f"<h1>Halo{sapaan}</h1>"
            "<p>Akunmu belum dihubungkan ke daftar siswa. "
            "Minta gurumu menyiapkannya.</p>",
        ))
        return

    import orang_tua_http
    if jalur == orang_tua_http.RUTE and orang_tua_http.tangani_get(penangan, kon, siswa_id):
        return
    if jalur == orang_tua_http.RUTE_PETA and orang_tua_http.tangani_get_peta(penangan, kon, siswa_id):
        return
    if jalur == orang_tua_http.RUTE_PETA_PDF and orang_tua_http.tangani_get_pdf(penangan, kon, siswa_id):
        return

    if jalur == "/murid":
        sesi_selesai = None
        if jalur_penuh:
            q = urllib.parse.parse_qs(
                urllib.parse.urlparse(jalur_penuh).query
            )
            try:
                sesi_selesai = int(q.get("selesai", ["0"])[0]) or None
            except (ValueError, TypeError):
                sesi_selesai = None
        import beranda_anak
        import cek_murid
        import contest_gate
        import contest_http
        import domain_clock
        import guru_tugas_kartu
        import harian_http
        import jadwal_anak_kartu
        import pesanan_alur
        import tema_anak
        import tka_kartu_anak
        akun_id = _id_akun(kredensial[0])
        mode_anak = akun_ortu_http.mode_anak_aktif(penangan)
        ada_ortu = orang_tua_http.tersedia() and not mode_anak  # mode anak: tanpa ajakan halaman orang tua
        kini_les = pesanan_alur.waktu_sekarang()
        kartu_cek, sembunyikan_sesi = cek_murid.untuk_beranda(kon, akun_id, siswa_id)
        kartu_les, kelas_buka = jadwal_anak_kartu.kartu_beranda_dan_buka(akun_id, siswa_id, sekarang=kini_les)
        kartu_jadwal = _kode_murid_beranda(kon, siswa_id) + kartu_les
        kartu_tugas, sembunyi_tugas = guru_tugas_kartu.tugas_beranda_untuk(
            kon, siswa_id, domain_clock.hari_wib(), akun_id=akun_id)
        sembunyi_tugas = sembunyi_tugas | _sembunyi_cek_ulang(kon, siswa_id)
        ada_paket = jadwal_anak_kartu.ada_paket_aktif(akun_id, siswa_id, sekarang=kini_les)
        info_les = jadwal_anak_kartu.info_paket_topbar(akun_id, siswa_id, sekarang=kini_les) if ada_paket else ""
        kartu_belajar = beranda_anak.kartu_belajar_bareng(ada_paket=ada_paket, ada_ortu=ada_ortu)
        kartu_harian = (harian_http.kartu_ringkas_les(kon, siswa_id) if ada_paket
                        else harian_http.kartu_beranda_untuk(kon, siswa_id))
        penangan._kirim_privat(student_pages.halaman_daftar_sesi_baru(
            kon, siswa_id, akun_ortu_http.nama_tampil(kon, kredensial[0], siswa_id), sesi_selesai,
            lomba_aktif=contest_gate.aktif_untuk(kon, siswa_id),
            sekarang=contest_http._sekarang(), orang_tua=ada_ortu,
            kartu_cek=kartu_cek, sembunyikan_sesi=sembunyikan_sesi | sembunyi_tugas,
            kartu_harian=kartu_harian, kartu_jadwal=kartu_jadwal,
            kartu_tugas=kartu_tugas, promo_langganan=harian_http.promo_beranda_untuk(kon, siswa_id, ada_ortu),
            kartu_peta=beranda_anak.kartu_peta(kon, siswa_id, ada_halaman_orang_tua=ada_ortu),
            kartu_lencana=beranda_anak.kartu_lencana(kon, siswa_id), kartu_belajar=kartu_belajar,
            ada_paket=ada_paket, info_les=info_les,
            kini_buka=kini_les if (ada_paket and kelas_buka) else "",
            tema=tema_anak.baca(penangan.headers.get("Cookie", "")), mode_anak=mode_anak,
            kartu_tka=tka_kartu_anak.kartu_beranda(kon, siswa_id),
        ))
        return

    if jalur == "/murid/akun-siap" and _get_akun_siap(penangan, kon, kredensial[0], siswa_id):
        return

    bagian = jalur.split("/")
    if len(bagian) >= 4 and bagian[2] == "hasil":
        try:
            sesi_id_hasil = int(bagian[3])
        except ValueError:
            penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
            return
        isi = _isi_hasil(kon, kredensial, siswa_id, sesi_id_hasil)
        if isi is None:
            penangan._kirim(
                _halaman(
                    "Belum ada hasil",
                    "<h1>Belum ada hasil</h1><p>Sesi ini belum selesai "
                    "diperiksa gurumu. Coba lagi nanti, ya.</p>"
                    '<p><a href="/murid">Kembali ke daftar sesi</a></p>',
                ),
                404,
            )
            return
        penangan._kirim(isi)
        return

    if jalur == "/murid/kelas/masuk":
        _get_masuk_kelas(penangan, _id_akun(kredensial[0]), siswa_id)
        return

    if jalur == "/murid/paket-selesai":
        _get_paket_selesai(penangan, kon, _id_akun(kredensial[0]), siswa_id)
        return

    if jalur == "/murid/cek-ulang":
        import cek_ulang_http
        cek_ulang_http.tangani_get(penangan, kon, _id_akun(kredensial[0]), siswa_id,
                                   _halaman("404", "<h1>Halaman tidak ada</h1>"))
        return

    import les_materi_anak
    cocok_materi = les_materi_anak.POLA_RUTE.fullmatch(jalur)
    if cocok_materi:
        daftar_tugas, kelas_anak = les_materi_anak.siapkan(kon, siswa_id)
        isi = les_materi_anak.halaman(_id_akun(kredensial[0]), siswa_id, int(cocok_materi.group(1)),
                                      daftar_tugas=daftar_tugas, kelas=kelas_anak)
        if isi is None:
            penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
            return
        penangan._kirim(isi)
        return

    import tugas_lampiran_anak
    cocok_lampiran = tugas_lampiran_anak.POLA_RUTE.fullmatch(jalur)
    if cocok_lampiran:
        tugas_lampiran_anak.tangani_get(
            penangan, kon, siswa_id, int(cocok_lampiran.group(1)), int(cocok_lampiran.group(2)),
            _halaman("404", "<h1>Halaman tidak ada</h1>"))
        return

    if len(bagian) == 5 and bagian[2] == "tugas":
        kode_foto = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query).get("foto", [""])[0]
        _get_tugas(penangan, kon, siswa_id, bagian[3], bagian[4], pesan_foto=KODE_FOTO.get(kode_foto),
                   foto_tersimpan=kode_foto == KODE_FOTO_TERSIMPAN)
        return

    if len(bagian) >= 3 and bagian[2] == "kerjakan":
        tersimpan = 0
        if jalur_penuh:
            q = urllib.parse.parse_qs(
                urllib.parse.urlparse(jalur_penuh).query
            )
            try:
                tersimpan = max(0, min(99, int(q.get("tersimpan", ["0"])[0])))
            except (ValueError, TypeError):
                tersimpan = 0
        sesi_id_kerja = int(bagian[3])
        kabar_foto = ""
        foto_galat = False
        if jalur_penuh:
            q_foto = urllib.parse.parse_qs(
                urllib.parse.urlparse(jalur_penuh).query
            )
            kabar_foto = (q_foto.get("foto", [""])[0] or "")[:200]
            foto_galat = q_foto.get("foto_galat", [""])[0] == "1"
        if students.sesi_murid(kon, siswa_id, sesi_id_kerja):
            database.tandai_mulai(kon, sesi_id_kerja)
            kon.commit()
        tugas_kirim = _tugas_aktif(siswa_id, sesi_id_kerja)
        ekstra = _keadaan_tugas_kerja(kon, sesi_id_kerja) if tugas_kirim else _keadaan_papan_kerja(kon, siswa_id, sesi_id_kerja)
        isi = student_pages.halaman_kerja_baru(
            kon, siswa_id, sesi_id_kerja, tersimpan,
            kabar_foto=kabar_foto, foto_galat=foto_galat,
            tugas_kirim=tugas_kirim, sapaan=_sapaan_guru(kredensial, siswa_id) if not tugas_kirim else "", **ekstra,
        )
        if isi is None:
            penangan._kirim(
                _halaman("404", "<h1>Sesi tidak ada</h1>"), 404
            )
            return
        penangan._kirim(isi)
        return

    penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)


def _sapaan_guru(kredensial, siswa_id: int) -> str:
    """"Kak <nama>" dari penempatan aktif anak atau "gurumu" (gagal-diam). Dipakai layar "Soal dari ..." (P5 5d-ii) dan hasil
    non-tugas. Catatan: guru PENEMPATAN, bisa berbeda dari guru yang membuat sesi."""
    import les_materi_anak
    import pesanan_alur
    return les_materi_anak._sapaan_guru_paket(_id_akun(kredensial[0]), siswa_id, pesanan_alur.waktu_sekarang())


def _isi_hasil(kon, kredensial, siswa_id: int, sesi_id: int):
    """Isi `/murid/hasil/<id>`, atau None (404 yang sama untuk bukan milik anak dan belum direview).

    Sesi TUGAS guru: tampilan hasil lama (O1). Sesi non-tugas (latihan/diagnostik buatan guru, P5 5d, keputusan Pemilik
    KP-5/KP-7): anak hanya melihat bahwa jawabannya sudah diperiksa dan dibahas di les; skor, benar/salah, jawaban benar, dan
    pembahasan TIDAK dirender dan TIDAK dibaca (`students.hasil_tersedia` tidak menyentuh kunci).
    """
    import student_pages
    import students
    if _tugas_aktif(siswa_id, sesi_id):
        return student_pages.halaman_hasil_murid(kon, siswa_id, sesi_id)
    if not students.hasil_tersedia(kon, siswa_id, sesi_id):
        return None
    return student_pages.halaman_terkirim_non_tugas(_sapaan_guru(kredensial, siswa_id))


def _tugas_aktif(siswa_id: int, sesi_id: int) -> bool:
    """Gerbang tugas guru menyala DAN sesi ini tugas guru milik anak ini (alur Kirim/Terkirim)."""
    import guru_tugas_aturan
    import tugas_anak_baca
    return guru_tugas_aturan.guru_tugas_aktif() and tugas_anak_baca.adalah_tugas(siswa_id, sesi_id)


def _papan_coret_aktif(kon, siswa_id: int, sesi_id: int) -> bool:
    """Papan coret untuk sesi non-tugas: bukan sesi tugas dan sesinya boleh berpapan. Kepemilikan dicek pemanggil."""
    import coretan_sesi
    return not _tugas_aktif(siswa_id, sesi_id) and coretan_sesi.boleh_papan(kon, sesi_id)


def _papan_untuk_anak(kon, siswa_id: int, sesi_id: int) -> bool:
    """Sesi ini milik anak ini, belum dibatalkan atau dikirim, dan boleh berpapan coret."""
    import students
    info = students.sesi_murid(kon, siswa_id, sesi_id)
    if not info or info.get("dibatalkan") or info.get("selesai"):
        return False
    return _papan_coret_aktif(kon, siswa_id, sesi_id)


BATAS_ISIAN = 1_000_000
BATAS_FIELD_KERJA = 4_000   # form kerjakan +-8 field/soal; membatasi parse_qs pada body 8 MB
BATAS_ISIAN_TUGAS = 8_000_000   # coretan papan coret (PNG base64, +-300 KB/soal saat padat) ikut form native tugas


def _batas_isian(pengguna: str, jalur: str, panjang: int) -> int:
    """Batas body POST kerjakan. Di atas 1 MB hanya untuk sesi tugas guru, atau papan coret sesi milik anak ini."""
    if panjang <= BATAS_ISIAN or panjang > BATAS_ISIAN_TUGAS:
        return BATAS_ISIAN
    import students
    try:
        sesi_id = int(jalur.split("/")[3])
        with database.buka() as kon:
            siswa_id = students.siswa_dari_akun(kon, pengguna)
            boleh_besar = siswa_id is not None and (
                _tugas_aktif(siswa_id, sesi_id) or _papan_untuk_anak(kon, siswa_id, sesi_id))
    except (ValueError, IndexError):
        return BATAS_ISIAN
    return BATAS_ISIAN_TUGAS if boleh_besar else BATAS_ISIAN


def _keadaan_tugas_kerja(kon, sesi_id: int) -> dict:
    """Tanda ragu tersimpan dan nomor soal yang sudah punya coretan, untuk halaman kerjakan sesi tugas."""
    import tugas_lampiran
    import tugas_ragu
    return {"ragu": tugas_ragu.ragu_per_soal(kon, sesi_id),
            "coretan_ada": frozenset(tugas_lampiran.daftar(kon, sesi_id)["coretan"])}


def _keadaan_papan_kerja(kon, siswa_id: int, sesi_id: int) -> dict:
    """Papan coret sesi non-tugas milik anak ini untuk halaman kerjakan; {} bila tidak berlaku."""
    if not _papan_untuk_anak(kon, siswa_id, sesi_id):
        return {}
    import tugas_lampiran
    return {"papan_coret": True, "coretan_ada": frozenset(tugas_lampiran.daftar(kon, sesi_id)["coretan"])}


AWALAN_CORETAN = "coretan_"


def _pisah_coretan(data: dict) -> tuple:
    """(isian sisa, isian coretan): field coretan_ tidak pernah sampai ke penyimpan jawaban generik."""
    coretan = {k: v for k, v in data.items() if k.startswith(AWALAN_CORETAN)}
    sisa = {k: v for k, v in data.items() if k not in coretan}
    return sisa, coretan


def _pisah_isian_tugas(data: dict) -> tuple:
    """(isian jawaban, isian ragu, isian coretan): field tugas tidak pernah sampai ke penyimpan jawaban generik."""
    import tugas_ragu
    ragu = tugas_ragu.ambil_dari_form(data)
    sisa, coretan = _pisah_coretan({k: v for k, v in data.items() if k not in ragu})
    return sisa, ragu, coretan


def _simpan_isian_tugas(kon, sesi_id: int, ragu: dict, coretan: dict) -> None:
    """Tanda ragu + coretan sesi tugas, di transaksi yang sama dengan jawaban. Butir asing = ValueError (400)."""
    import tugas_ragu
    tugas_ragu.simpan_dari_form(kon, sesi_id, ragu)
    _simpan_coretan(kon, sesi_id, coretan)


def _simpan_coretan(kon, sesi_id: int, coretan: dict) -> None:
    """Coretan per soal. Butir asing = ValueError (400).

    Coretan yang ditolak (terlalu besar/rusak) dilewati supaya jawaban tetap tersimpan; layar Kirim menampilkan
    coretan mana yang benar-benar tersimpan.
    """
    import logging
    import tugas_lampiran
    nomor = {str(b[0]): int(b[1]) for b in kon.execute("SELECT id, nomor FROM sesi_soal WHERE sesi_id=?", (sesi_id,))}
    if any(nama[len(AWALAN_CORETAN):] not in nomor for nama in coretan):
        raise ValueError("Butir bukan milik sesi ini.")   # sebelum berkas apa pun ditulis
    for nama, nilai in coretan.items():
        ssid = nama[len(AWALAN_CORETAN):]
        try:
            tugas_lampiran.simpan_coretan(kon, sesi_id, nomor[ssid], nilai)
        except tugas_lampiran.LampiranDitolak as galat:
            logging.getLogger(__name__).warning("coretan dilewati: %s", type(galat).__name__)


def _alihkan(penangan, tujuan: str) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


TEKS_KELAS_BELUM = ("<h1>Kelas belum bisa dimasuki</h1><p>Tombol Masuk kelas aktif 10 menit sebelum les "
                    "dimulai sampai les selesai. Kalau sudah waktunya tetapi masih begini, kabari Ayah/Bunda.</p>"
                    '<p><a href="/murid">Kembali ke beranda</a></p>')


def _get_masuk_kelas(penangan, akun_id, siswa_id: int) -> None:
    """GET /murid/kelas/masuk: 303 ke tautan meeting hanya dalam jendela waktu; selain itu halaman netral tanpa tautan.

    Gerbang tugas guru atau sakelar paket mati = 404 identik. Anak, akun, dan pertemuan hanya dari sesi murid.
    """
    import admin_store
    import admin_store_core
    import guru_tugas_aturan
    import jadwal_store
    import masuk_kelas
    import paket_belajar_gate
    import pesanan_alur
    import sqlite3

    if not guru_tugas_aturan.guru_tugas_aktif() or not paket_belajar_gate.aktif():
        penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
        return
    tujuan = None
    if akun_id is not None:
        try:
            with jadwal_store.buka(admin_store.BAWAAN) as kon:
                tujuan = masuk_kelas.tujuan(kon, akun_id, siswa_id, pesanan_alur.waktu_sekarang())
        except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError):
            tujuan = None
    if tujuan is None:
        penangan._kirim(_halaman("Kelas belum bisa dimasuki", TEKS_KELAS_BELUM))
        return
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _get_paket_selesai(penangan, kon, akun_id, siswa_id: int) -> None:
    """GET /murid/paket-selesai. Gerbang mati, akun warisan, tanpa paket, paket belum selesai, galat = 404 identik.

    Gerbang mati: tidak membaca DB jadwal dan tidak menulis lencana.
    """
    import admin_store_core
    import guru_tugas_aturan
    import logging
    import orang_tua_http
    import paket_belajar_gate
    import paket_selesai_pages
    import pesanan_alur
    import sqlite3

    isi = None
    if akun_id is not None and guru_tugas_aturan.guru_tugas_aktif() and paket_belajar_gate.aktif():
        try:
            ada_ortu = orang_tua_http.tersedia()
            isi = paket_selesai_pages.halaman(kon, akun_id, siswa_id, pesanan_alur.waktu_sekarang(),
                                              cek_ulang_href=_cek_ulang_href(kon, akun_id, siswa_id),
                                              orang_tua=ada_ortu)
        except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError) as galat:
            logging.getLogger(__name__).warning("paket selesai dilewati: %s", type(galat).__name__)
    if isi is None:
        penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
        return
    penangan._kirim(isi)


def _sembunyi_cek_ulang(kon, siswa_id: int) -> frozenset:
    """Sesi cek ulang (gerbang hidup): dinilai bila sudah dikumpulkan, lalu disembunyikan dari daftar latihan beranda."""
    import cek_ulang
    import cek_ulang_aturan
    import logging
    import sqlite3
    if not cek_ulang_aturan.aktif():
        return frozenset()
    try:
        cek_ulang.selesaikan_jika_siap(kon, siswa_id)
        return cek_ulang.sesi_cek_ulang(kon, siswa_id)
    except Exception as galat:  # blok tambahan: galat apa pun tidak boleh menjatuhkan beranda anak
        logging.getLogger(__name__).warning("cek ulang di beranda dilewati: %s", type(galat).__name__)
        return frozenset()


def _cek_ulang_href(kon, akun_id: str, siswa_id: int):
    """Tautan cek ulang gratis setelah paket (Fase 2), atau None bila gerbang mati / syarat tidak terpenuhi."""
    import cek_ulang_http
    return cek_ulang_http.href_untuk(kon, akun_id, siswa_id)


def _get_tugas(penangan, kon, siswa_id: int, sesi_teks: str, layar: str, pesan_foto=None,
               foto_tersimpan: bool = False) -> None:
    """GET /murid/tugas/<sesi>/kirim|terkirim. Gerbang mati, id rusak, bukan tugas anak ini = 404 identik."""
    import guru_tugas_aturan
    import tugas_anak_pages
    tidak_ada = _halaman("404", "<h1>Halaman tidak ada</h1>")
    if not guru_tugas_aturan.guru_tugas_aktif() or not sesi_teks.isascii() or not sesi_teks.isdigit():
        penangan._kirim(tidak_ada, 404)
        return
    sesi_id = int(sesi_teks)
    if layar == "terkirim":
        isi = tugas_anak_pages.halaman_terkirim(kon, siswa_id, sesi_id)
    elif layar == "kirim":
        isi = tugas_anak_pages.halaman_kirim(kon, siswa_id, sesi_id, pesan_foto=pesan_foto, foto_tersimpan=foto_tersimpan)
        if isi is None and tugas_anak_pages.halaman_terkirim(kon, siswa_id, sesi_id) is not None:
            _alihkan(penangan, f"/murid/tugas/{sesi_id}/terkirim")
            return
    else:
        isi = None
    if isi is None:
        penangan._kirim(tidak_ada, 404)
        return
    penangan._kirim(isi)


KODE_FOTO_TERSIMPAN = "ok"
KODE_FOTO = {KODE_FOTO_TERSIMPAN: "Foto tersimpan.", "kosong": "Belum ada foto yang dipilih.",
             "besar": "Fotonya terlalu besar (maksimal 8 MB).", "jenis": "Foto harus berupa gambar JPEG atau PNG.",
             "rusak": "Fotonya tidak bisa dibaca. Coba foto ulang, ya.", "batas": "Fotonya sudah cukup untuk tugas ini."}
_POLA_FOTO_TUGAS = __import__("re").compile(r"/murid/tugas/([0-9]{1,12})/foto")


def _post_foto_tugas(penangan, sesi_id: int) -> None:
    """POST /murid/tugas/<sesi>/foto: foto kertas tugas TANPA AI. Bukan tugas anak ini / sudah dikirim / gerbang mati = 404."""
    import students
    import tugas_lampiran
    tidak_ada = _halaman("404", "<h1>Halaman tidak ada</h1>")
    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        penangan._kirim(_halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401)
        return
    try:
        panjang = int(penangan.headers.get("Content-Length", 0) or 0)
    except ValueError:
        panjang = -1
    if panjang < 0 or panjang > tugas_lampiran.BATAS_FOTO * 2:
        penangan._kirim(_halaman("Terlalu besar", "<h1>Fotonya terlalu besar</h1>"), 413)
        return
    tubuh = penangan.rfile.read(panjang)
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_id = students.siswa_dari_akun(kon, kredensial[0])
        info = students.sesi_murid(kon, siswa_id, sesi_id) if siswa_id is not None else None
        if not info or info.get("dibatalkan") or info.get("selesai") or not _tugas_aktif(siswa_id, sesi_id):
            penangan._kirim(tidak_ada, 404)
            return
        m = __import__("re").search(r'boundary="?([^";]+)"?', penangan.headers.get("Content-Type", ""))
        terurai = lampiran_mod._parsing_multipart(tubuh, m.group(1)) if m else None
        try:
            tugas_lampiran.simpan_foto(kon, sesi_id, terurai[2] if terurai else b"")
            kode = KODE_FOTO_TERSIMPAN
        except tugas_lampiran.LampiranDitolak as galat:
            kode = galat.kode if galat.kode in KODE_FOTO else "rusak"
    _alihkan(penangan, f"/murid/tugas/{sesi_id}/kirim?foto={kode}#cara-mengerjakan")


def _post_tampilan(penangan) -> None:
    """POST /murid/tampilan: simpan pilihan Ikut HP/Terang/Gelap di kuki, lalu kembali ke beranda. Tanpa DB.

    Penjaganya sama dengan rute POST murid lain (`_sesi_atau_basic(peran_wajib="murid")`, 401 bila bukan murid);
    cek asal-sama sudah dilakukan router. Isian harus tepat satu kolom `tema` dengan nilai di `tema_anak.PILIHAN`.
    """
    import tema_anak
    from kontak_http import _baca_form

    if not penangan._sesi_atau_basic(peran_wajib="murid"):
        penangan._kirim(_halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401)
        return
    isian = _baca_form(penangan)
    if isian is None or set(isian) != {"tema"} or isian["tema"] not in tema_anak.PILIHAN:
        penangan._tolak_isian()
        return
    penangan.send_response(303)
    penangan.send_header("Location", "/murid")
    penangan.send_header("Set-Cookie", tema_anak.header_cookie(isian["tema"], penangan._di_https()))
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def tangani_post(penangan, jalur: str) -> bool:
    """Tangani POST jawaban/foto murid; False untuk jalur lain."""
    if jalur == "/murid/tampilan":
        _post_tampilan(penangan)
        return True
    if jalur == "/murid/cek-ulang/mulai":
        import cek_ulang_http
        if cek_ulang_http.tangani_post(penangan, _id_akun, _halaman("404", "<h1>Halaman tidak ada</h1>")):
            return True
    cocok_foto = _POLA_FOTO_TUGAS.fullmatch(jalur)
    if cocok_foto:
        _post_foto_tugas(penangan, int(cocok_foto.group(1)))
        return True
    if jalur.startswith("/murid/kerjakan/"):
        _post_kerjakan(penangan, jalur)
        return True
    if jalur.startswith("/murid/foto/"):
        _post_foto(penangan, jalur)
        return True
    import orang_tua_tautan_http
    if orang_tua_tautan_http.tangani_post(penangan, jalur):
        return True
    import orang_tua_http
    return orang_tua_http.tangani_post(penangan, jalur)


def _post_kerjakan(penangan, jalur: str) -> None:
    import students

    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        penangan._kirim(
            _halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401
        )
        return
    panjang = int(penangan.headers.get("Content-Length", 0))
    if panjang < 0 or panjang > _batas_isian(kredensial[0], jalur, panjang):
        penangan._kirim(
            _halaman("Isian terlalu besar", "<h1>Isian terlalu besar</h1>"),
            413,
        )
        return
    mentah = penangan.rfile.read(panjang).decode("utf-8")
    try:
        pasangan = urllib.parse.parse_qs(mentah, keep_blank_values=True, max_num_fields=BATAS_FIELD_KERJA)
    except ValueError:
        penangan._kirim(_halaman("Isian tidak sah", "<h1>Isian terlalu banyak</h1>"), 400)
        return
    if any(len(nilai) != 1 for nilai in pasangan.values()):
        penangan._kirim(
            _halaman("Isian tidak sah", "<h1>Isian ganda tidak diizinkan</h1>"),
            400,
        )
        return
    data = {nama: nilai[0] for nama, nilai in pasangan.items()}
    sesi_id = int(jalur.split("/")[3])
    aksi = data.get("aksi", "simpan")
    if aksi not in ("simpan", "selesai", "kirim_latihan", "kembali", "tinjau"):
        aksi = "simpan"

    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_id = students.siswa_dari_akun(kon, kredensial[0])
        info_sesi = (
            students.sesi_murid(kon, siswa_id, sesi_id)
            if siswa_id is not None else None
        )
        if not info_sesi or info_sesi.get("dibatalkan"):
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        if info_sesi.get("selesai"):
            penangan._kirim(
                _halaman(
                    "Sudah dikirim",
                    "<h1>Jawaban sudah dikirim</h1>"
                    "<p>Sesi ini tidak dapat diubah lagi.</p>",
                ),
                409,
            )
            return

        import student_submissions as kiriman
        tugas = _tugas_aktif(siswa_id, sesi_id)
        isian_ragu, isian_coretan = {}, {}
        if tugas:
            data, isian_ragu, isian_coretan = _pisah_isian_tugas(data)
        elif _papan_coret_aktif(kon, siswa_id, sesi_id):
            data, isian_coretan = _pisah_coretan(data)
        try:
            kiriman.validasi_versi(kon, sesi_id, data)
            if aksi in ("kirim_latihan", "kembali"):
                kiriman.simpan_refleksi(kon, sesi_id, data)
                hasil = 0
            else:
                hasil = students.simpan_jawaban_murid(
                    kon, siswa_id, sesi_id, data
                )
            # Sesudah jawaban lolos validasi: berkas coretan baru ditulis hanya bila tidak ada ValueError jawaban.
            if tugas and aksi in ("simpan", "selesai", "tinjau") and (isian_ragu or isian_coretan):
                _simpan_isian_tugas(kon, sesi_id, isian_ragu, isian_coretan)
            elif not tugas and aksi in ("simpan", "selesai") and isian_coretan:
                _simpan_coretan(kon, sesi_id, isian_coretan)
        except ValueError as galat:
            kon.rollback()
            penangan._kirim(
                _halaman(
                    "Belum tersimpan",
                    f"<h1>Belum tersimpan</h1><p>{html.escape(str(galat))}</p>"
                    f'<p><a href="/murid/kerjakan/{sesi_id}">Buka kembali latihan</a></p>',
                ),
                getattr(galat, "status", 400),
            )
            return
        if aksi == "selesai" and kiriman.perlu_refleksi(kon, info_sesi, data):
            from submission_pages import halaman_refleksi
            isi = halaman_refleksi(
                kon, siswa_id, sesi_id, f"/murid/kerjakan/{sesi_id}"
            )
            kon.commit()
            if hasil:
                import sensor_http
                sensor_http.sesi(sesi_id, 'pekerjaan_disimpan')
            penangan._kirim_privat(isi)
            return

        selesai = aksi in ("selesai", "kirim_latihan")
        if hasil:
            database.tandai_mulai(kon, sesi_id)
        if selesai:
            from reports import diagnosa_murid
            kiriman.arsipkan(kon, sesi_id, "akun")
            diagnosa_murid(kon, sesi_id)
            database.tandai_mulai(kon, sesi_id)
            database.tandai_selesai(kon, sesi_id)

    if hasil is None:
        penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
        return
    import sensor_http
    if hasil:
        sensor_http.sesi(sesi_id, 'pekerjaan_disimpan')
    if selesai:
        sensor_http.sesi(sesi_id, 'dikirim')
        tujuan = f"/murid?selesai={sesi_id}"
        if _tugas_aktif(siswa_id, sesi_id):
            tujuan = f"/murid/tugas/{sesi_id}/terkirim"
        _alihkan(penangan, tujuan)
        return
    if aksi == "tinjau" and _tugas_aktif(siswa_id, sesi_id):
        _alihkan(penangan, f"/murid/tugas/{sesi_id}/kirim")
        return
    penangan.send_response(303)
    penangan.send_header(
        "Location", f"/murid/kerjakan/{sesi_id}?tersimpan={hasil}"
    )
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _post_foto(penangan, jalur: str) -> None:
    import students

    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        penangan._kirim(
            _halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401
        )
        return
    try:
        sesi_id = int(jalur.split("/")[3])
    except (ValueError, IndexError):
        penangan._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)
        return

    content_type = penangan.headers.get("Content-Type", "")
    panjang = int(penangan.headers.get("Content-Length", 0) or 0)
    if panjang > lampiran_mod.BATAS_UKURAN * 2:
        penangan._kirim(
            _halaman("Terlalu besar", "<h1>Fotonya terlalu besar</h1>"), 400
        )
        return
    tubuh = penangan.rfile.read(panjang)
    with database.buka() as kon:
        siswa_id = students.siswa_dari_akun(kon, kredensial[0])
        if siswa_id is None or not students.sesi_murid(
            kon, siswa_id, sesi_id
        ) or _tugas_aktif(siswa_id, sesi_id):
            # Sesi tugas guru: foto TIDAK lewat jalur ini (berujung AI vision); foto tugas tanpa AI menyusul (1c).
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        terjaga = lampiran_mod.penegakan_foto()
        if not terjaga:
            _lid, pesan = lampiran_mod.proses_upload_murid(
                kon, sesi_id, content_type, tubuh
            )
    if terjaga:
        _lid, pesan = penangan._proses_foto_terjaga(
            sesi_id, content_type=content_type, tubuh=tubuh
        )
        if pesan == "not_found":
            penangan._kirim(
                _halaman("404", "<h1>Halaman tidak ada</h1>"), 404
            )
            return
        if _lid is None:
            pesan = lampiran_mod.PESAN_FOTO_TERTAHAN
    qs = urllib.parse.urlencode({"foto": pesan, **({"foto_galat": "1"} if _lid is None else {})})
    penangan.send_response(303)
    penangan.send_header("Location", f"/murid/kerjakan/{sesi_id}?{qs}#kabar-foto")
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
