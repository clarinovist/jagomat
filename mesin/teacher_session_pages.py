"""Detail dan tinjauan sesi untuk permukaan orang tua/guru."""
from __future__ import annotations

import html

import brand
import database
import design_tokens as T
import question_views
import parent_help
import share_links
import tugas_lampiran
from font_lokal import tag_font_lokal, tanpa_impor_font_cdn
from diagnosis import diagnosa, Usulan
from generator import LEVEL_BAWAAN
from question_context import label_profil_parameter as label_kelas
from template_labels import nama_tipe_soal as _nama_template
from teacher_corrections import (
    KODE_PILIHAN, pilihan_tersimpan, cara_untuk_form, cara_dari_form,
    label_penilaian,
)
from teacher_shell import _halaman, _topbar_stitch, kelas_shell
from offline_browser import SKRIP_OFFLINE
from teacher_style import SKRIP_MATA_SANDI, SKRIP_CEGAH_KIRIM_GANDA
from teacher_workspace import _ambil, _tanggal_ringkas


def _soal_dari_baris(baris):
    return question_views.soal_dari_baris(baris)


def _badge_mode(baris) -> str:
    """Badge Latihan Cepat untuk sesi drill; kosong untuk diagnostik."""
    if _ambil(baris, "mode", "diagnostik") == "drill":
        return '<span class="badge-mode">Latihan Cepat</span>'
    return ""


def _rincian_triase(wajib: int, cek_dugaan: int, tanya_cara: int, *, cek_penguasaan: bool) -> str:
    """Ringkasan sisa tinjauan yang membedakan wajib dari yang boleh dikerjakan bila sempat."""
    bagian = []
    if wajib:
        bagian.append(f'{wajib} soal wajib Anda putuskan sebelum Konfirmasi hasil.')
    else:
        bagian.append('Tidak ada soal yang wajib diputuskan; hasil siap dikonfirmasi.')
    if cek_dugaan:
        bagian.append(f'{cek_dugaan} soal memakai dugaan Jagomat; cek bila sempat.')
    if tanya_cara:
        bagian.append(
            f'{tanya_cara} soal benar: tanyakan caranya. Tanpa penjelasan, jawaban benar belum cukup untuk lulus.'
            if cek_penguasaan else
            f'{tanya_cara} soal benar: tanyakan caranya bila sempat, tidak wajib untuk konfirmasi.'
        )
    return ' '.join(bagian)


def _pil_sesi_stitch(kon, sesi_id: int, aktif: str) -> str:
    """Pil navigasi sesi versi Stitch."""
    n_lamp = tugas_lampiran.jumlah_bukan_coretan(kon, sesi_id)  # papan coret punya tempat sendiri di Tinjau
    def _a(kunci: str, label: str, href: str) -> str:
        cls = "aktif" if kunci == aktif else ""
        kini = ' aria-current="page"' if kunci == aktif else ''
        return f'<a class="{cls}" href="{href}"{kini}>{label}</a>'
    # Cetak dikembalikan (2026-11-02): lembar soal/kunci hanya terjangkau lewat
    # /sesi/<id>/cetak, jadi pil-nya wajib tampil di setiap tab sesi.
    return (
        '<nav class="pil-sesi-st" aria-label="Alat sesi">'
        + _a("koreksi", "Koreksi", f"/sesi/{sesi_id}")
        + _a("cetak", "Cetak", f"/sesi/{sesi_id}/cetak")
        + _a("lampiran", f"Lampiran ({n_lamp})", f"/sesi/{sesi_id}/lampiran")
        + "</nav>"
    )

def _label_tahap_sesi(tujuan: str, *, riwayat: bool = False) -> str:
    """Label tahap ramah; sesi nonaktif ditandai sebagai riwayat."""
    label = {
        "pemetaan": "Pemetaan",
        "pengenalan": "Pelajari bersama",
        "latihan_terbimbing": "Latihan terbimbing",
        "penguatan": "Coba mandiri",
        "evaluasi": "Evaluasi setelah jeda",
        "checkpoint": "Cek kembali pemahaman",
        "maintenance": "Latihan campuran",
        "bebas": "Latihan pilihan sendiri",
    }.get(tujuan, "Sesi belajar")
    return f"Riwayat {label.lower()}" if riwayat else label

def _jejak_profil_v2(profil: str, nama: str) -> str:
    """Jejak kembali ke tab Latihan & Diagnosis di Panel Guru v2 (pengganti "Semua sesi" di shell v2)."""
    return (
        f'<div class="sesi-jejak-st"><a href="{html.escape(profil)}?tab=diagnosis">&larr; '
        f'{html.escape(nama)} &middot; Latihan &amp; Diagnosis</a></div>'
    )


def _kartu_arti_kode() -> str:
    """Lipatan Arti kode untuk guru; teks diambil dari KAMUS_ORTU (satu sumber)."""
    from reports import KAMUS_ORTU  # impor lokal: reports memuat teacher_pages

    baris = "".join(
        f"<li><b>{html.escape(kode)}</b> · {html.escape(sebutan)} — {html.escape(arti)}</li>"
        for kode, sebutan, arti in KAMUS_ORTU
    )
    return (
        '<details class="koreksi-opsi-st koreksi-arti-kode-st">'
        "<summary>Arti kode</summary>"
        f'<ul class="koreksi-catatan-st">{baris}</ul></details>'
    )


def _isi_tinjau_v2(data: dict) -> str:
    """Isi layar Tinjau sesi v2 (Panel Guru); kamus Arti kode dari KAMUS_ORTU yang sama dengan lipatan lama."""
    import guru_diagnosis_style
    import guru_v2_tinjau
    from reports import KAMUS_ORTU  # impor lokal: reports memuat teacher_pages

    return guru_diagnosis_style.GAYA_TINJAU + guru_v2_tinjau.isi_halaman({**data, "kamus": KAMUS_ORTU})


def _tautan_papan_lama(lampiran_id, nomor: int) -> str:
    """Tautan papan coret anak di kartu Tinjau lama (sakelar Panel Guru v2 mati atau admin); kosong bila tanpa coretan."""
    if lampiran_id is None:
        return ""
    return (f'<p class="koreksi-catatan-st"><a href="/lampiran/berkas/{int(lampiran_id)}">'
            f'Lihat papan coret soal {int(nomor)}</a></p>')


def halaman_sesi_stitch(
    kon, sesi_id: int, pesan: str = "", peran: str = "guru",
    pengguna: str = "", bantuan: str = "", bantuan_nomor: int | None = None,
    draf_koreksi=None,
    privat: bool = False,
    masalah_konfirmasi=(),
    soal_dari_baris=None,
    bungkus_v2=None,
    profil_v2: str = "",
) -> bytes:
    """Detail sesi versi Stitch: pratinjau lalu koreksi setelah dikirim."""
    privat = privat or (peran == 'guru' and bool(pengguna))
    soal_dari_baris = soal_dari_baris or _soal_dari_baris
    from style_stitch import gaya_stitch, CSS_SESI

    info = kon.execute(
        """SELECT s.id, s.tanggal, s.seed, s.level, s.topik, s.mode,
                  s.jenis, s.sumber_sesi_id,
                  s.mulai, s.selesai, s.direview, s.dikonfirmasi_guru,
                  s.fingerprint_konfirmasi,
                  s.tujuan, s.putaran_id, s.dibatalkan,
                  (SELECT COUNT(*) FROM sesi_soal ss
                   WHERE ss.sesi_id = s.id) AS jumlah_soal,
                  (SELECT COUNT(*) FROM sesi_soal ss
                   JOIN jawaban j ON j.sesi_soal_id = ss.id
                   WHERE ss.sesi_id = s.id) AS terisi,
                  w.nama, w.id AS siswa_id, w.tingkat AS level_aktif
           FROM sesi s JOIN siswa w ON w.id = s.siswa_id WHERE s.id = ?""",
        (sesi_id,),
    ).fetchone()
    if not info:
        return _halaman("Tidak ada", "<h1>Sesi tidak ditemukan</h1>", stitch=True)

    sudah_dikirim = bool(info["selesai"])
    drill = info["mode"] == "drill"
    sesi_dibatalkan = info["dibatalkan"] is not None
    # Form tinjauan enhanced selalu dikirim dengan CSP privat, juga bagi admin.
    privat = privat or (sudah_dikirim and not sesi_dibatalkan)
    sesi_terpandu = info["putaran_id"] is not None and info["tujuan"] != "bebas"
    from learning_cycle import OutcomeSiklus, _putaran_aktif, rencana_berikutnya
    import mapping_results
    bukti_siklus = database.muat_bukti_siklus(kon, int(info["siswa_id"]))
    putaran_aktif = _putaran_aktif(bukti_siklus)
    putaran_aktif_id = putaran_aktif.id if putaran_aktif is not None else None
    sesi_terpandu_aktif = (
        sesi_terpandu
        and int(info["putaran_id"]) == putaran_aktif_id
        and info["level"] == info["level_aktif"]
        and not sesi_dibatalkan
    )
    from skill_pilot_store import daftar_pilot
    sesi_pilot = sesi_id in daftar_pilot(kon, int(info['siswa_id']))[0]
    if sesi_pilot:
        sesi_terpandu_aktif = not sesi_dibatalkan
    sesi_terpandu_riwayat = sesi_terpandu and not sesi_terpandu_aktif
    tautan_aktif = (
        not sesi_dibatalkan
        and not sudah_dikirim
        and share_links.aktif(kon, sesi_id)
    )
    snapshot_terakhir = {}
    opt_in_pemetaan_aktif = False
    konfirmasi_masih_aktif = False
    konfirmasi_terakhir = kon.execute(
        """SELECT id, fingerprint FROM konfirmasi_hasil
           WHERE sesi_id = ? ORDER BY nomor_urut DESC, id DESC LIMIT 1""",
        (sesi_id,),
    ).fetchone()
    pernah_dikonfirmasi = konfirmasi_terakhir is not None
    if konfirmasi_terakhir is not None:
        snapshot_terakhir = {
            int(baris["sesi_soal_id"]): baris
            for baris in kon.execute(
                """SELECT sesi_soal_id, nomor, template_id, jawaban, benar,
                          kode_final, malrule_id, dilewati, cek_pemahaman
                   FROM snapshot_outcome WHERE konfirmasi_id = ?""",
                (konfirmasi_terakhir["id"],),
            ).fetchall()
        }
        konfirmasi_masih_aktif = (
            info["dikonfirmasi_guru"] is not None
            and info["fingerprint_konfirmasi"] == konfirmasi_terakhir["fingerprint"]
        )
        opt_in_pemetaan_aktif = konfirmasi_masih_aktif and kon.execute(
            """SELECT 1 FROM kejadian_belajar
               WHERE sesi_id = ? AND konfirmasi_id = ?
                 AND jenis = 'sertakan_pemetaan' LIMIT 1""",
            (sesi_id, konfirmasi_terakhir["id"]),
        ).fetchone() is not None
    pesan_masalah = {
        "provenance": "Periksa sumber koreksi dan versi tinjauan. Catatan asli tidak boleh ditimpa hasil bantuan; pengalaman anak perlu dipastikan guru. Jika tab lain sudah berubah, muat ulang sebelum menyimpan.",
        "kosong": "Belum ada jawaban atau cara yang bisa dinilai. Catat yang benar-benar dikerjakan anak; bila tidak dikerjakan, buka Lewati soal ini dari penilaian.",
        "penilaian": "Penilaian belum ditentukan. Tanyakan cara anak, lalu pilih penilaian yang sesuai. Jangan menebak penilaian hanya agar bisa lanjut.",
        "tidak_konsisten": "Penilaian tersimpan belum konsisten. Periksa jawaban dan cara anak, lalu pilih kembali penilaian yang sesuai.",
    }
    masalah_per_butir = {sid: pesan_masalah.get(alasan, alasan) for sid, _, alasan in masalah_konfirmasi}
    import answer_marks
    import review_store
    import review_pages
    from choice_store import daftar_pilihan
    from choice_pages import select_guru, ringkas_opsi, pertanyaan
    pilihan_pg = daftar_pilihan(kon, sesi_id)
    tinjauan_sesi = review_store.muat(kon, sesi_id)
    pengiriman_sesi = review_store.pengiriman(kon, sesi_id)
    import tugas_lampiran
    ada_foto = tugas_lampiran.jumlah_bukan_coretan(kon, sesi_id) > 0  # papan coret bukan foto jawaban
    from review_navigation import (
        KATEGORI_TINJAUAN, PERLU_DIPERIKSA, TANYAKAN_CARA,
        TINJAUAN_TERCATAT, klasifikasi_tinjauan, tindakan_tinjauan,
        render_progres,
    )
    kartu_perlu_diperiksa = []
    kartu_tanyakan_cara = []
    kartu_tercatat = []
    ada_tambah_foto = False
    antrean_tinjauan = []
    outcome_tampilan = []
    wajib_diputuskan = 0
    cek_dugaan = 0
    gaya_playbook = ''
    gaya_pancingan = ''
    butir_sesi = database.isi_sesi(kon, sesi_id)
    coretan_sesi_ini = tugas_lampiran.daftar(kon, sesi_id)["coretan"]  # papan coret per nomor (tugas + sesi guru)
    nomor_v2 = {}
    jumlah_benar_v2 = 0
    butir_diagnostik = []
    ada_jawaban_di_sesi = any(b["jawaban_id"] is not None for b in butir_sesi)
    for b in butir_sesi:
        soal = soal_dari_baris(b)
        sudah = b["jawaban_id"] is not None
        kode = b["kode_final"]
        benar = b["benar"]

        draf_butir = draf_koreksi.untuk(int(b["sesi_soal_id"])) if draf_koreksi else None
        jawaban_tampil = draf_butir.jawaban if draf_butir else (b["jawaban"] or "")
        pg_butir = pilihan_pg.get(b['sesi_soal_id'])
        teks_pertanyaan = pertanyaan(question_views.penyajian_dari_baris(b), pg_butir, b['template_id'], 'guru', str(b['nomor']))
        label_jawaban = next((o.label + ' — ' + o.teks for o in pg_butir.opsi if o.nilai == jawaban_tampil), jawaban_tampil) if pg_butir else jawaban_tampil
        input_jawaban = (select_guru(pg_butir, jawaban_tampil) if pg_butir else
                         f'<input type="text" class="koreksi-input-st" id="jwb-{b["sesi_soal_id"]}" name="jwb_{b["sesi_soal_id"]}"\n               value="{html.escape(jawaban_tampil)}">')
        kode_tampil = draf_butir.kode if draf_butir else pilihan_tersimpan(b)
        cara_tampil = cara_untuk_form(draf_butir.cara if draf_butir else b["cara"] or "")
        tinjauan_butir = tinjauan_sesi.get(int(b['sesi_soal_id']), {})
        sumber_asli, pertanyaan_tinjauan, kosong_asli = review_pages.sumber_html(
            pengiriman_sesi.get(int(b['sesi_soal_id'])), b, ada_foto,
        )
        belum_terpilih = (
            draf_butir.belum_pernah if draf_butir else bool(b["belum_pernah"])
        )
        cara_diagnosis = cara_dari_form(cara_tampil.strip(), b["cara"] or "")
        if drill:
            from students import AWALAN_DRILL
            cara_diagnosis = AWALAN_DRILL + cara_diagnosis
        if pg_butir:
            from choice_assessment import nilai_pilihan
            rekomendasi = nilai_pilihan(b['kunci'], jawaban_tampil)
        else:
            rekomendasi = diagnosa(
                b["kunci"], jawaban_tampil, cara_diagnosis, b["restatement"] or "",
                belum_terpilih, database.malrule_soal(kon, b["soal_id"]), soal.minta_restatement,
                soal=soal,
            )
        if (sudah and b["benar"] is not None and not b["manual"]
                and jawaban_tampil.strip() == (b["jawaban"] or "")
                and cara_dari_form(cara_tampil.strip(), b["cara"] or "") == (b["cara"] or "")
                and belum_terpilih == bool(b["belum_pernah"])):
            # Diagnosis warisan yang tak diedit tetap dipakai oleh jalur no-op.
            rekomendasi = Usulan(bool(benar), kode, b["malrule_id"], b["alasan"] or "", bool(benar or kode))
        # Status dan disclosure memakai penilaian efektif, bukan lencana DB
        # sebelum draf. Ini hanya presentasi; konfirmasi tetap menilai ulang.
        benar_tampil = kode_tampil == "benar" if kode_tampil else rekomendasi.benar
        kode_efektif = None if benar_tampil else (kode_tampil or rekomendasi.kode)
        kelas_isi = "sudah" if benar_tampil or kode_efektif else ""
        bulat_cls = "benar" if benar_tampil else (kode_efektif or "N")
        lencana = (
            '<span class="kode benar">BENAR</span>' if benar_tampil
            else f'<span class="kode {bulat_cls}">{kode_efektif or "?"}</span>'
        )
        bulat_label = "Tepat" if benar_tampil else {
            "K": "Salah konsep", "B": "Salah baca", "H": "Salah hitung",
            "E": "Salah tulis", "T": "Perlu pengenalan", "N": "Menebak",
        }.get(kode_efektif, "Belum dinilai")
        status = (
            f'<span class="koreksi-status-st {bulat_cls}">{lencana}'
            f'<span class="koreksi-status-label-st">{bulat_label}</span></span>'
        ) if sudah or draf_butir else ""
        label_usulan = label_penilaian("benar" if rekomendasi.benar else rekomendasi.kode)
        belum_dinilai = not rekomendasi.benar and not rekomendasi.kode
        judul_usulan = (
            "Jagomat belum dapat mengusulkan penilaian." if belum_dinilai else
            f"Usulan Jagomat: {label_usulan}"
        )
        usulan = (
            f'<div class="usulan-st"><b>{html.escape(judul_usulan)}</b>'
            f'<p class="koreksi-catatan-st"><b>Alasan:</b> {html.escape(rekomendasi.alasan)}</p>'
            '<p class="koreksi-catatan-st">Dugaan ini dari isian saat halaman dibuka. '
            'Kalau jawaban atau cara anak diubah, Jagomat menilai ulang saat disimpan.</p></div>'
        )
        label_otomatis = (
            "Belum yakin — perlu ditinjau" if belum_dinilai else f"Usulan: {label_usulan}"
        )
        pilihan_kode = [v for v, _ in KODE_PILIHAN if not (drill and v == "N")]
        if "T" not in pilihan_kode:
            pilihan_kode.append("T")  # Pengalaman anak saja tidak menentukan kode ini.
        pilih = "".join(
            f'<option value="{v}"{" selected" if v == kode_tampil else ""}>'
            f'{html.escape(label_otomatis if not v else dict(KODE_PILIHAN).get(v, "Perlu pengenalan").split(" — ")[-1].capitalize())}</option>'
            for v in pilihan_kode
        )

        masalah_butir = masalah_per_butir.get(int(b["sesi_soal_id"]))
        petunjuk_masalah = ""
        atribut_penilaian = ""
        sid = int(b["sesi_soal_id"])
        atribut_kartu = f' id="tinjau-soal-{sid}" tabindex="-1" aria-label="Soal {int(b["nomor"])}"'
        if masalah_butir:
            atribut_penilaian = f' aria-invalid="true" aria-describedby="masalah-soal-{sid}"'
            petunjuk_masalah = (
                f'<p class="koreksi-masalah-st" id="masalah-soal-{sid}">'
                f'<b>Perlu ditinjau.</b> {html.escape(masalah_butir)}</p>'
            )
            status = '<span class="koreksi-status-st">Perlu ditinjau</span>'
            kelas_isi = ""
            if not kode_tampil:
                pilih = pilih.replace(label_otomatis, "Belum yakin — perlu ditinjau")

        nomor = f'<span class="koreksi-nomor-st">{b["nomor"]}</span>'
        tipe = (
            f'<span class="koreksi-tipe-st">'
            f'{html.escape(_nama_template(b["template_id"]))}</span>'
        )

        pembahasan_html = ""
        if getattr(soal, "pembahasan", ""):
            pembahasan_html = (
                '<div class="pembahasan-soal-st">'
                f'<b>Pembahasan soal {int(b["nomor"])}:</b> <p>{html.escape(soal.pembahasan)}</p>'
                '</div>'
            )

        if not sudah_dikirim:
            kartu_perlu_diperiksa.append(f"""
<div class="koreksi-kartu-st pratinjau">
  <div class="koreksi-isi-st">
    <div class="koreksi-kepala-st">{nomor}{tipe}</div>
    <div class="teks-soal-st">{teks_pertanyaan}</div>
    {ringkas_opsi(pg_butir, b['template_id'])}
    <div class="kunci-baris-st">Kunci: <span class="kunci-val">{html.escape(b["kunci"])}</span></div>
  </div>
</div>""")
            continue

        cara_html = ""
        if not drill or pg_butir:
            cara_html = (
                f'<label class="koreksi-label-st" for="cara-{b["sesi_soal_id"]}">{"Catatan pekerjaan sebagian" if kosong_asli else "Bagaimana anak mendapatkan jawabannya?"}</label>'
                f'<textarea class="koreksi-textarea-st" id="cara-{b["sesi_soal_id"]}" name="cara_{b["sesi_soal_id"]}" '
                f'aria-describedby="cara-info-{b["sesi_soal_id"]}" placeholder="Catat penjelasan anak, jika ada.">'
                f'{html.escape(cara_tampil)}</textarea>'
                f'<p class="koreksi-catatan-st" id="cara-info-{b["sesi_soal_id"]}">'
                'Pilihan anak bukan penjelasan lengkap. Ganti catatan hanya setelah mendengar caranya; '
                'jangan isi dengan cara dari kunci.</p>'
            )

        snapshot_butir = snapshot_terakhir.get(int(b["sesi_soal_id"]))
        pemahaman_terpilih = (
            draf_butir.pemahaman if draf_butir else
            tinjauan_butir['pemahaman'] if tinjauan_butir else
            snapshot_butir["cek_pemahaman"] if snapshot_butir is not None else None
        )
        tidak_dikerjakan = answer_marks.tidak_dikerjakan_bawaan(
            sudah_dikirim=sudah_dikirim, dibatalkan=sesi_dibatalkan,
            jawaban_id=b["jawaban_id"], ada_jawaban_di_sesi=ada_jawaban_di_sesi,
        )
        dilewati_terpilih = (
            draf_butir.dilewati if draf_butir else
            bool(tinjauan_butir['dilewati']) if tinjauan_butir else
            bool(snapshot_butir is not None and snapshot_butir["dilewati"])
            or tidak_dikerjakan
        )
        # Persetujuan hanya untuk outcome yang cocok dengan snapshot aktif.
        # Draf/diagnosis mutable saja bukan bukti keputusan yang sudah disahkan.
        penilaian_disahkan = bool(
            konfirmasi_masih_aktif and not sesi_dibatalkan
            and draf_koreksi is None and not masalah_konfirmasi
            and snapshot_butir is not None and not dilewati_terpilih
            and not snapshot_butir["dilewati"]
            and snapshot_butir["nomor"] == b["nomor"]
            and snapshot_butir["template_id"] == b["template_id"]
            and snapshot_butir["jawaban"] == (b["jawaban"] or "")
            and snapshot_butir["benar"] == b["benar"]
            and snapshot_butir["kode_final"] == b["kode_final"]
            and snapshot_butir["malrule_id"] == b["malrule_id"]
        )
        sumber_penilaian = "Pilihan sendiri" if kode_tampil else "Usulan Jagomat"
        if sesi_dibatalkan:
            status_persetujuan = "Sesi dibatalkan · Penilaian tidak aktif."
        elif draf_koreksi is not None:
            status_persetujuan = "Belum disimpan · Periksa draf lalu konfirmasikan hasil sesi."
        elif dilewati_terpilih:
            status_persetujuan = (
                f"{answer_marks.LABEL_TIDAK_DIKERJAKAN} · dilewati dari penilaian. Centang dapat dilepas bila anak sebenarnya mengerjakan."
                if tidak_dikerjakan and not draf_butir else
                "Dilewati dari penilaian · Bukan persetujuan atas usulan diagnosis."
            )
        elif penilaian_disahkan:
            status_persetujuan = sumber_penilaian + (
                " · Ditetapkan saat konfirmasi sesi" if kode_tampil else
                " · Disetujui saat konfirmasi sesi"
            )
        else:
            status_persetujuan = (
                "Belum ada penilaian" if belum_dinilai and not kode_tampil else sumber_penilaian
            ) + " · Belum dikonfirmasi"
        penilaian_status = (
            f'<p class="koreksi-catatan-st" id="penilaian-status-{sid}">'
            f'<b>Penilaian saat halaman dimuat: {html.escape(label_penilaian("benar" if benar_tampil else kode_efektif))}</b>'
            f'<br>{html.escape(status_persetujuan)}</p>'
        )
        if answer_marks.ditandai_benar(b):
            penilaian_status += (
                '<p class="koreksi-catatan-st koreksi-ditandai-benar-st">Ditandai benar dari lembar oleh guru, '
                'tanpa mengetik jawaban anak. Minta anak menjelaskan caranya saat sesi.</p>'
            )
        # Proyeksi pekerjaan bukan palang konfirmasi. Semua nilai form tetap
        # dikirim, termasuk saat kartu dilipat; server memvalidasi ulang.
        sumber_tampil = review_pages.nilai(tinjauan_butir, draf_butir, 'provenance')
        awal = pengiriman_sesi.get(sid)
        koreksi_jawaban = bool(awal and jawaban_tampil.strip() != awal['jawaban'].strip())
        koreksi_cara = bool(awal and cara_dari_form(cara_tampil.strip(), b['cara'] or '').strip() != awal['cara'].strip())
        sumber_perlu_diperiksa = (
            (benar_tampil and not jawaban_tampil.strip())
            or sumber_tampil == 'setelah_bantuan'
            or koreksi_jawaban and not (sumber_tampil == 'koreksi_transkripsi'
                and review_pages.nilai(tinjauan_butir, draf_butir, 'catatan_tinjauan').strip())
            or koreksi_cara and sumber_tampil not in {'penjelasan_asli', 'koreksi_transkripsi'}
        )
        parameter_tinjauan = dict(
            benar=benar_tampil, kode=kode_efektif, pilihan=kode_tampil,
            pemahaman=pemahaman_terpilih, dilewati=dilewati_terpilih,
            masalah=bool(masalah_butir),
            sumber_perlu_diperiksa=sumber_perlu_diperiksa,
            terkonfirmasi=konfirmasi_masih_aktif and draf_butir is None,
            draf=draf_koreksi is not None,
            tidak_konsisten=bool(masalah_butir),
        )
        kategori_tinjauan = klasifikasi_tinjauan(**parameter_tinjauan)
        if kategori_tinjauan not in KATEGORI_TINJAUAN:
            kategori_tinjauan = PERLU_DIPERIKSA
        butir_wajib = butir_dugaan = False
        if sudah_dikirim and not sesi_dibatalkan:
            from review_navigation import hanya_cek_dugaan, wajib_sebelum_konfirmasi
            butir_wajib = wajib_sebelum_konfirmasi(**parameter_tinjauan)
            butir_dugaan = (not butir_wajib and kategori_tinjauan == PERLU_DIPERIKSA
                            and hanya_cek_dugaan(**parameter_tinjauan))
            wajib_diputuskan += butir_wajib
            cek_dugaan += butir_dugaan
        tindakan = tindakan_tinjauan(**parameter_tinjauan)
        if kategori_tinjauan == PERLU_DIPERIKSA:
            antrean_tinjauan.append((sid, int(b['nomor'])))
        buka_kartu = bool(
            kategori_tinjauan in {PERLU_DIPERIKSA, TANYAKAN_CARA}
            or masalah_butir
            or (sumber_perlu_diperiksa and not dilewati_terpilih)
            or bantuan_nomor == int(b['nomor'])
        )
        outcome_tampilan.append(OutcomeSiklus(
            b["template_id"], benar_tampil, kode_efektif,
            dilewati=dilewati_terpilih,
        ))
        # Nilai efektif yang dipakai kartu (termasuk draf koreksi) menjadi
        # masukan agregator pasangan; bukan baris DB mentah sebelum tinjauan.
        butir_diagnostik.append({
            "template_id": b["template_id"],
            "benar": int(bool(benar_tampil)),
            "kode_final": kode_efektif,
            "kode_usulan": getattr(rekomendasi, "kode", None),
            "alasan": b["alasan"] or "",
            "belum_pernah": int(bool(belum_terpilih)),
            "dilewati": int(bool(dilewati_terpilih)),
        })
        pilihan_pemahaman = "".join(
            '<div class="koreksi-pilihan-paham-st">'
            f'<input type="radio" id="paham-{b["sesi_soal_id"]}-{nilai or "kosong"}" '
            f'name="cek_pemahaman_{b["sesi_soal_id"]}" value="{nilai}"'
            f'{" checked" if nilai == (pemahaman_terpilih or "") else ""}>'
            f'<label for="paham-{b["sesi_soal_id"]}-{nilai or "kosong"}">{label}</label></div>'
            for nilai, label in (
                ("", "Belum dicatat (boleh dilewati)"),
                ("bisa_menjelaskan", "Bisa menjelaskan"),
                ("ragu", "Belum lancar menjelaskan"),
                ("menghafal", "Hafal hasil, tak bisa menjelaskan cara"),
            )
        )
        cek_penguasaan = info["tujuan"] in {"evaluasi", "checkpoint"}
        petunjuk_pemahaman = (
            '<p class="koreksi-catatan-st">Di sesi evaluasi dan cek ulang, yang dinilai adalah '
            'apakah anak bisa menjelaskan caranya. Jawaban benar saja belum cukup. '
            'Isi setelah mendengar anak.</p>'
            if cek_penguasaan else ""
        )
        label_tindakan = (
            'Tanyakan cara anak' if kategori_tinjauan == TANYAKAN_CARA
            else 'Cek dugaan Jagomat bila sempat' if butir_dugaan
            else tindakan or 'Tidak perlu dibuka lagi'
        )
        # Penanda per kartu selaras dengan ringkasan: wajib vs dugaan yang boleh disetujui.
        penanda_wajib = (
            '<p class="koreksi-catatan-st koreksi-status-wajib-st"><b>Wajib diputuskan sebelum konfirmasi.</b></p>'
            if butir_wajib else
            '<p class="koreksi-catatan-st koreksi-status-dugaan-st">Dugaan Jagomat. Boleh disetujui apa adanya saat konfirmasi.</p>'
            if butir_dugaan else ''
        )
        tambah_foto = (
            '<p class="koreksi-catatan-st">'
            + ('Minta anak menulis caranya di kertas, lalu foto. ' if kategori_tinjauan == TANYAKAN_CARA else '')
            + f'<a href="/sesi/{sesi_id}/lampiran">Tambah foto</a></p>'
            if peran == 'guru' and not sesi_dibatalkan and (not pilihan_pg or ada_foto) else ''
        )
        ada_tambah_foto = ada_tambah_foto or bool(tambah_foto)
        kontrol_tinjauan = review_pages.kontrol(kon, sid, tinjauan_butir, draf_butir)
        ada_catatan = bool(
            cara_tampil.strip() or belum_terpilih or koreksi_jawaban
            or any(review_pages.nilai(tinjauan_butir, draf_butir, nama).strip()
                   for nama in ('catatan_tinjauan', 'provenance', 'jawaban_bantuan'))
        )
        ringkasan_hasil = (
            f'{answer_marks.LABEL_TIDAK_DIKERJAKAN} · dilewati'
            if dilewati_terpilih and tidak_dikerjakan and not draf_butir else
            'Dilewati dari penilaian'
        ) if dilewati_terpilih else (
            'Jawaban tepat' if benar_tampil else bulat_label if kode_efektif else 'Belum yakin'
        )
        label_pemahaman = {
            'bisa_menjelaskan': 'Bisa menjelaskan', 'ragu': 'Belum lancar menjelaskan',
            'menghafal': 'Hafal hasil, tak bisa menjelaskan cara',
        }
        sinyal = []
        if pemahaman_terpilih:
            sinyal.append(label_pemahaman[pemahaman_terpilih])
        cara_asli = cara_dari_form(cara_tampil.strip(), b['cara'] or '')
        if cara_asli.startswith('[pilihan] hitung_kertas'):
            sinyal.append('Anak menghitung di kertas coretan')
        if cara_asli.startswith('[pilihan] tebak'):
            sinyal.append('Anak menandai menebak')
        if cara_asli.startswith('[pilihan] bingung'):
            sinyal.append('Anak menandai bingung')
        if belum_terpilih:
            sinyal.append('Belum pernah melihat soal seperti ini')
        if sinyal and not dilewati_terpilih:
            ringkasan_hasil += ' · ' + ' · '.join(sinyal)
        penanda_catatan = (
            'Periksa catatan' if masalah_butir or sumber_perlu_diperiksa else
            'Ada catatan — belum disimpan' if ada_catatan and draf_butir else 'Ada catatan'
        )
        petunjuk_penilaian = (
            'Sesi dibatalkan; penilaian ini hanya untuk melihat riwayat.' if sesi_dibatalkan else
            'Simpan tinjauan: pilihan tersimpan, hasil belum final. Konfirmasi hasil: penilaian jadi final, termasuk dugaan Jagomat yang dipakai.'
        )
        dampak_lewati = 'Saat dikonfirmasi, soal ini dicatat sebagai dilewati: bukan benar, bukan salah, dan tidak dihitung sebagai bukti. Jawaban dan catatan anak tetap tersimpan.'
        playbook = ''
        if sudah_dikirim and not sesi_dibatalkan and not dilewati_terpilih and kode_efektif:
            import teaching_playbook
            # Jangan gabungkan kode pilihan guru dengan malrule usulan kode lain.
            malrule_playbook = rekomendasi.malrule_id if rekomendasi.kode == kode_efektif else None
            playbook = teaching_playbook.render(
                (b['template_id'], kode_efektif, malrule_playbook), info['level'], peran=peran,
            )
            if playbook:
                gaya_playbook = teaching_playbook.GAYA
        # Jawaban salah tanpa dugaan ("Belum yakin"): jangan diam. Pancingan umum per
        # topik supaya guru tetap punya satu tindakan; bukan diagnosis, bukan bukti.
        pancingan = ''
        if (sudah_dikirim and not sesi_dibatalkan and not dilewati_terpilih
                and belum_dinilai and not kode_tampil and not benar_tampil
                and jawaban_tampil.strip() and not belum_terpilih):
            import probe_questions
            pancingan = probe_questions.render(b['template_id'], info['topik'] or '', peran=peran)
            if pancingan:
                gaya_pancingan = probe_questions.GAYA
        kartu_html = f"""
<article class="koreksi-kartu-st koreksi-lipat-st status-{bulat_cls} kategori-{kategori_tinjauan}"{atribut_kartu} data-tindakan="{html.escape(label_tindakan)}" data-kartu-tinjauan data-prioritas="{2 if masalah_butir or bantuan_nomor == int(b['nomor']) else 1 if buka_kartu else 0}">
  <h3 class="koreksi-judul-kartu-st">
    <button type="button" class="koreksi-ringkas-st" id="buka-soal-{sid}" aria-expanded="true" aria-controls="isi-soal-{sid}" disabled data-buka-kartu>
      <span class="koreksi-ringkas-kepala-st">{nomor}{tipe}</span>
      <span class="koreksi-ringkas-hasil-st">{html.escape(ringkasan_hasil)}</span>
      <span class="koreksi-penanda-st" data-penanda-catatan{'' if ada_catatan or masalah_butir or sumber_perlu_diperiksa else ' hidden'}>{penanda_catatan}</span>
      <span class="koreksi-chevron-st" aria-hidden="true">⌄</span>
    </button>
  </h3>
  <div class="koreksi-isi-st {kelas_isi}" id="isi-soal-{sid}" aria-labelledby="buka-soal-{sid}" data-isi-kartu>
    {petunjuk_masalah}
    <div class="teks-soal-st">{teks_pertanyaan}</div>
    {ringkas_opsi(pg_butir, b['template_id'])}
    {'<p>Pilihan ganda · latihan manual, bukan bukti penguasaan.</p>' if pg_butir else ''}
    {review_pages.jawaban_utama(label_jawaban, dikoreksi=koreksi_jawaban)}
    {_tautan_papan_lama(coretan_sesi_ini.get(int(b['nomor'])), int(b['nomor']))}
    <details class="koreksi-opsi-st koreksi-kunci-st" id="pembahasan-soal-{sid}">
      <summary>Lihat kunci &amp; pembahasan soal {int(b['nomor'])}</summary>
      <p class="koreksi-catatan-st">Untuk guru. Dengarkan cara anak dulu, baru beri petunjuk. Jawaban setelah dibantu tidak dihitung sebagai jawaban sendiri.</p>
      <div class="kunci-baris-st">Kunci: <span class="kunci-val">{html.escape(b['kunci'])}</span></div>
      {pembahasan_html or '<p class="koreksi-catatan-st">Pembahasan belum tersedia untuk soal ini.</p>'}
    </details>
    {playbook}
    {pancingan}
    <fieldset class="koreksi-pemahaman-st">
      <legend>Tinjau bersama anak</legend>
      <p class="koreksi-tanya-st">Tanyakan: “{html.escape(pertanyaan_tinjauan)}”</p>
      {tambah_foto}
      <fieldset class="koreksi-radio-paham-st">
        <legend>Apakah anak bisa menjelaskan caranya?</legend>
        <div class="koreksi-pilihan-paham-grid-st">{pilihan_pemahaman}</div>
      </fieldset>
      <p class="koreksi-catatan-st">Boleh dikosongkan dulu. Isi setelah anak menjelaskan.</p>
      {petunjuk_pemahaman}
    </fieldset>
    <section class="koreksi-penilaian-st" aria-labelledby="label-kode-{sid}">
      <p class="koreksi-tache-st">{html.escape(label_tindakan)}</p>
      {penanda_wajib}
      {usulan}
      {penilaian_status}
      <label class="koreksi-label-st" id="label-kode-{sid}" for="kode-{sid}">Penilaian yang dipakai saat disimpan <span class="koreksi-wajib-st">Wajib untuk konfirmasi, kecuali dilewati</span></label>
      <select class="koreksi-select-st" id="kode-{sid}" name="kode_{sid}"{atribut_penilaian}>{pilih}</select>
      <p class="koreksi-catatan-st">{petunjuk_penilaian}</p>
    </section>
    <details class="koreksi-opsi-st koreksi-tambahan-st" data-catatan-tambahan>
      <summary>Catatan tambahan</summary>
      <div class="koreksi-tambahan-isi-st">
        {sumber_asli}
        <div class="koreksi-bukti-st koreksi-bukti-tunggal-st">
          <div><label class="koreksi-label-st" for="jwb-{sid}">Jawaban anak (perbaiki salinannya bila salah ketik)</label>{input_jawaban}</div>
        </div>
        <div class="koreksi-centang-st">
          <input type="hidden" name="hadir_belum_{sid}" value="1">
          <input type="checkbox" id="bp{sid}" name="belum_{sid}" value="1"{' checked' if belum_terpilih else ''} aria-describedby="belum-info-{sid}">
          <label for="bp{sid}"><span class="info-anak-label-st">Dari anak:</span> Belum pernah melihat soal seperti ini</label>
        </div>
        <p class="koreksi-catatan-st" id="belum-info-{sid}">Centang hanya jika anak mengatakannya, bukan karena ia bingung. Ini catatan dari anak. Pilih “Perlu pengenalan” di penilaian hanya setelah Anda memastikannya.</p>
        {cara_html}
        {kontrol_tinjauan}
      </div>
    </details>
    <div class="koreksi-lewati-st">
      <input type="hidden" name="hadir_dilewati_{sid}" value="1">
      <div class="koreksi-lewati-native-st" data-lewati-native>
        <input type="checkbox" id="lewati-{sid}" name="dilewati_{sid}" value="1"{' checked' if dilewati_terpilih else ''} aria-describedby="lewati-info-{sid}">
        <label for="lewati-{sid}">Jangan sertakan soal ini dalam penilaian</label>
        <p class="koreksi-catatan-st" id="lewati-info-{sid}">{dampak_lewati}</p>
      </div>
      <button type="button" class="koreksi-lewati-tombol-st" data-lewati-tombol data-konfirmasi="{dampak_lewati}" hidden>{'Sertakan kembali soal ini' if dilewati_terpilih else 'Lewati soal ini'}</button>
      <span class="koreksi-catatan-st" data-status-lewati role="status">{'Dilewati dari penilaian' if dilewati_terpilih else ''}</span>
    </div>
  </div>
</article>"""
        if bungkus_v2 is not None:
            import guru_v2_tinjau
            kartu_html = guru_v2_tinjau.kartu_soal({
                "sid": sid, "nomor": int(b["nomor"]), "kategori": kategori_tinjauan, "atribut_kartu": atribut_kartu,
                "petunjuk_masalah": petunjuk_masalah, "teks_pertanyaan": teks_pertanyaan,
                "opsi": ringkas_opsi(pg_butir, b["template_id"]), "jawaban": label_jawaban,
                "ada_jawaban": bool(jawaban_tampil.strip()), "benar": bool(benar_tampil), "kunci": b["kunci"],
                "dikoreksi": koreksi_jawaban, "cara_anak": cara_asli, "usul_benar": bool(rekomendasi.benar),
                "usul_kode": rekomendasi.kode, "atribut_penilaian": atribut_penilaian, "pilih": pilih,
                "coretan_id": coretan_sesi_ini.get(int(b["nomor"])),
                "penanda_wajib": penanda_wajib, "penilaian_status": penilaian_status,
                "buka_rinci": bool(masalah_butir or sumber_perlu_diperiksa or (
                    cek_penguasaan and kategori_tinjauan != TINJAUAN_TERCATAT)),
                "rinci": guru_v2_tinjau.rinci_dari_kartu_lama(kartu_html, usulan),
            })
            nomor_v2.setdefault(kategori_tinjauan, []).append((int(b["nomor"]), bool(benar_tampil)))
            jumlah_benar_v2 += 1 if benar_tampil else 0
        kelompok_kartu = {
            PERLU_DIPERIKSA: kartu_perlu_diperiksa,
            TANYAKAN_CARA: kartu_tanyakan_cara,
            TINJAUAN_TERCATAT: kartu_tercatat,
        }.get(kategori_tinjauan, kartu_perlu_diperiksa)
        kelompok_kartu.append(kartu_html)

    # Ringkasan pasangan diagnostik: hanya sesi baterai yang sudah ada jawaban,
    # hanya permukaan guru/admin. Modul menjaga guard komposisi dan peran.
    hasil_diagnostik = ""
    if sudah_dikirim and ada_jawaban_di_sesi and not drill:
        import diagnostic_summary
        hasil_diagnostik = diagnostic_summary.ringkasan(
            butir_diagnostik, _ambil(info, "level", LEVEL_BAWAAN), peran
        )

    kabar = f'<div class="pesan-st" role="status">{html.escape(pesan)}</div>' if pesan else ""
    if masalah_konfirmasi:
        tautan_masalah = "".join(
            f'<li><a href="#tinjau-soal-{sid}">Tinjau soal {nomor}</a></li>'
            for sid, nomor, _ in masalah_konfirmasi
        )
        kabar += (
            '<section class="koreksi-galat-st" role="alert" aria-labelledby="judul-galat">'
            f'<h2 id="judul-galat">Ada {len(masalah_konfirmasi)} soal yang perlu ditinjau</h2>'
            '<p>Isian Anda tetap ditampilkan di bawah, tetapi perubahan ini <b>belum disimpan</b>. '
            'Tinjau soal berikut, lalu konfirmasikan kembali.</p>'
            f'<ul>{tautan_masalah}</ul></section>'
        )
    badge_mode = _badge_mode(info)
    badge_remedial = (
        '<span class="st-badge latihan">Remedial</span>'
        if info["jenis"] == "remedial" else ""
    )
    pil = _pil_sesi_stitch(kon, sesi_id, "koreksi")
    # Satu nama di semua tab dan semua state: tab yang sama tidak boleh
    # berganti nama tergantung sudah/belum dikirim (2026-10-04).
    pil = pil.replace(">Koreksi</a>", ">Soal &amp; kunci</a>")


    if sudah_dikirim:
        sudah_dikonfirmasi = konfirmasi_masih_aktif
        perlu_diperiksa = len(kartu_perlu_diperiksa)
        perlu_tanya = len(kartu_tanyakan_cara)
        tercatat = len(kartu_tercatat)
        pekerjaan_tersisa = perlu_diperiksa + perlu_tanya
        if pekerjaan_tersisa:
            rincian_tercatat = (
                f' {tercatat} soal tidak perlu dibuka lagi.' if tercatat else ''
            )
            pengantar_triase = _rincian_triase(
                wajib_diputuskan, cek_dugaan, perlu_tanya,
                cek_penguasaan=info["tujuan"] in {"evaluasi", "checkpoint"},
            ) + f'{rincian_tercatat} Semua hasil tetap disahkan bersama saat Konfirmasi hasil.'
        else:
            pengantar_triase = (
                f'Tinjauan {tercatat} soal sudah tercatat; tidak perlu membuka kartu '
                'satu per satu. Semua hasil tetap disahkan bersama saat Konfirmasi hasil.'
            )
        status_sesi = (
            '<div class="status-sesi-st selesai">'
            f'{review_pages.ikon_status("batal")}'
            '<div><b>Sesi dibatalkan</b>'
            '<p>Sesi dibatalkan. Riwayat tetap tersimpan dan hasilnya tidak aktif dalam rencana.</p>'
            '</div></div>'
            if sesi_dibatalkan
            else (
                '<div class="status-sesi-st selesai">'
                f'{review_pages.ikon_status("selesai")}'
                '<div><b>Hasil sudah dikonfirmasi</b>'
                '<p>Hasil ini sudah final dan tercatat dalam perjalanan belajar anak.</p>'
                + '</div></div>'
                if sudah_dikonfirmasi
                else (
                    '<div class="status-sesi-st koreksi-pengantar-st">'
                    f'<div><b>{"Koreksi berubah — konfirmasi ulang diperlukan" if pernah_dikonfirmasi else "Tinjau bersama anak"}</b>'
                    f'<p>{pengantar_triase}</p>'
                    '</div></div>'
                )
            )
        )
        if masalah_konfirmasi:
            catatan_lama = " Hasil sebelumnya tetap tersimpan." if konfirmasi_masih_aktif else ""
            status_sesi = (
                '<div class="status-sesi-st"><div><b>Konfirmasi perubahan belum berhasil</b>'
                f'<p>Yang ditampilkan adalah isian untuk ditinjau, bukan hasil baru yang sah.{catatan_lama}</p>'
                '</div></div>'
            )
        opsi_pemetaan = ""
        if (
            not sesi_dibatalkan
            and info["mode"] == "diagnostik"
            and not pilihan_pg
            and info["tujuan"] == "bebas"
        ):
            pilihan_pemetaan_draf = draf_koreksi.sertakan_pemetaan if draf_koreksi else opt_in_pemetaan_aktif
            centang_pemetaan = " checked" if pilihan_pemetaan_draf else ""
            status_pemetaan = (
                '<span class="sub">Aktif — hasil terkonfirmasi ini ikut pemetaan.</span>'
                if opt_in_pemetaan_aktif
                else '<span class="sub">Opsional — hanya berlaku untuk konfirmasi ini.</span>'
            )
            if draf_koreksi:
                status_pemetaan = '<span class="sub">Pilihan ini belum disimpan; berlaku setelah konfirmasi berhasil.</span>'
            opsi_pemetaan = (
                '<label class="koreksi-persetujuan-st">'
                f'<input type="checkbox" name="sertakan_pemetaan" value="1"{centang_pemetaan}> '
                'Sertakan dalam pemetaan</label>'
                f'{status_pemetaan}'
            )
        aksi_konfirmasi = ""
        if not sesi_dibatalkan:
            label_konfirmasi = "Konfirmasi ulang hasil" if pernah_dikonfirmasi else "Konfirmasi hasil"
            aksi_konfirmasi = (
                f'<button type="submit" formaction="/sesi/{sesi_id}/konfirmasi">'
                f'{label_konfirmasi}</button>'
            )
        kumpulan_kartu = ''
        if kartu_perlu_diperiksa:
            kumpulan_kartu += (
                '<section class="kelompok-tinjauan-st perlu-diperiksa-st" '
                'aria-labelledby="judul-perlu-diperiksa">'
                '<h2 id="judul-perlu-diperiksa">Perlu diperiksa</h2>'
                '<p class="koreksi-catatan-st">Soal bertanda wajib harus diputuskan sebelum Konfirmasi hasil. '
                'Dugaan Jagomat boleh disetujui apa adanya.</p>'
                + ''.join(kartu_perlu_diperiksa) + '</section>'
            )
        if kartu_tanyakan_cara:
            kumpulan_kartu += (
                '<section class="kelompok-tinjauan-st tanyakan-cara-st" '
                'aria-labelledby="judul-tanyakan-cara">'
                '<h2 id="judul-tanyakan-cara">Tanyakan cara anak</h2>'
                '<p class="koreksi-catatan-st">Ajukan pertanyaan yang tertulis di tiap soal, lalu catat apakah anak bisa menjelaskan.</p>'
                + ''.join(kartu_tanyakan_cara) + '</section>'
            )
        if kartu_tercatat:
            kumpulan_kartu += (
                '<section class="kelompok-tinjauan-st koreksi-tercatat-st" id="tinjauan-tercatat">'
                f'<h2>Tinjauan tercatat · {len(kartu_tercatat)} soal tidak perlu dibuka lagi</h2>'
                '<p class="koreksi-catatan-st">Termasuk jawaban salah yang sudah diperiksa. '
                'Semuanya ikut final saat Konfirmasi hasil. Buka lagi kalau perlu mengubah.</p>'
                + ''.join(kartu_tercatat) + '</section>'
            )
        if sesi_dibatalkan:
            blok_isi = kumpulan_kartu
        else:
            # Tidak ada disable berbasis proyeksi UI. Palang Enter tersembunyi
            # hanya memastikan konfirmasi dipilih eksplisit; server tetap otoritatif.
            urutan_aksi = (
                f'<p class="koreksi-sisa-st"><b>{f"{wajib_diputuskan} wajib diputuskan" if wajib_diputuskan else "Sudah dikonfirmasi" if konfirmasi_masih_aktif and draf_koreksi is None else "Siap dikonfirmasi"}</b></p>'
                '<div class="koreksi-aksi-sesi-st">'
                f'<button type="submit" class="sekunder" formaction="/sesi/{sesi_id}/tinjauan">Simpan tinjauan</button>'
                f'{aksi_konfirmasi}</div>'
            )
            catatan_foto = (
                '<p class="koreksi-catatan-st">Tambah foto membuka Lampiran; simpan tinjauan dulu agar pilihan yang belum tersimpan tidak hilang.</p>'
                if ada_tambah_foto else ''
            )
            penjelasan_aksi = (
                '<div class="koreksi-penjelasan-aksi-st">'
                '<p class="koreksi-catatan-st">Berlaku untuk seluruh sesi. '
                'Simpan tinjauan kalau mau lanjut nanti; hasil belum final.</p>'
                '<p class="koreksi-catatan-st">Konfirmasi menyimpan semua isian dan mengesahkan hasil sesi. '
                'Jagomat memeriksa kelengkapannya dan menandai bagian yang masih kurang.</p>'
                f'{catatan_foto}</div>'
            )
            from review_navigation import render_antrean
            navigasi_tinjauan = (
                render_antrean(antrean_tinjauan, draf=draf_koreksi is not None)
                if not masalah_konfirmasi and (not konfirmasi_masih_aktif or draf_koreksi is not None)
                else ''
            )
            legenda_penilaian = (
                '<details class="koreksi-opsi-st koreksi-legenda-st">'
                '<summary>Panduan memilih penilaian</summary>'
                '<ul class="koreksi-catatan-st">'
                '<li><b>Salah baca:</b> anak memahami pertanyaan berbeda dari yang dimaksud.</li>'
                '<li><b>Salah konsep:</b> ada pemahaman konsep yang keliru dalam cara anak.</li>'
                '<li><b>Salah hitung:</b> langkah sesuai, tetapi hitungannya keliru.</li>'
                '<li><b>Salah tulis akhir:</b> hasil pengerjaan berbeda dari jawaban yang ditulis.</li>'
                + ('' if drill else '<li><b>Menebak:</b> periksa cara anak, bukan hanya jawaban akhirnya.</li>')
                + '</ul><p class="koreksi-catatan-st">Pilihan pertama memakai dugaan Jagomat. Pilihan lain berarti Anda menetapkan sendiri.</p>'
                '<p class="koreksi-catatan-st">Setuju dengan dugaan Jagomat? Tidak perlu mengubah pilihan. '
                'Konfirmasi hasil berarti Anda menyetujui semua penilaian, termasuk dugaan yang dipakai. '
                'Simpan tinjauan belum membuat hasil final.</p>'
                '<p class="koreksi-catatan-st">Pilihan dropdown baru disimpan setelah menekan Simpan tinjauan atau Konfirmasi hasil. '
                'Ringkasan di atas baru berubah setelah disimpan.</p>'
                '<p class="koreksi-catatan-st">Belum yakin? Lihat cara anak dulu. Jangan menebak penilaian hanya supaya bisa lanjut.</p>'
                '</details>'
            )
            form_hasil = (
                f'<form id="form-koreksi-{sesi_id}" method="post" action="/sesi/{sesi_id}" data-tinjauan-ringkas>'
                f'<div class="koreksi-simpan-st">{urutan_aksi}</div>{penjelasan_aksi}{legenda_penilaian}{_kartu_arti_kode()}{navigasi_tinjauan}'
                f'{kumpulan_kartu}<input type="hidden" name="hadir_sertakan_pemetaan" value="1">{opsi_pemetaan}'
                '</form>'
            )
            blok_isi = (
                '<section class="panduan-edit-hasil-st">'
                '<h2>Koreksi hasil — perlu konfirmasi ulang bila diubah</h2>'
                '<p class="sub">Hasil saat ini sudah sah. Jika koreksi diubah, '
                'periksa kembali lalu konfirmasikan ulang.</p>'
                f'{form_hasil}</section>'
                if konfirmasi_masih_aktif and not masalah_konfirmasi else form_hasil
            )
    else:
        sudah_mulai = bool(info["mulai"] or info["terisi"])
        if sesi_dibatalkan:
            status_sesi = (
                '<div class="status-sesi-st selesai">'
                f'{review_pages.ikon_status("batal")}'
                '<div><b>Sesi dibatalkan</b>'
                '<p>Sesi dibatalkan. Riwayat tetap tersimpan dan hasilnya tidak aktif dalam rencana.</p>'
                '</div></div>'
            )
            blok_isi = "".join(kartu_perlu_diperiksa)
        elif sesi_terpandu_riwayat:
            keterangan_riwayat = (
                "Sesi level lama ini tidak mengubah rencana level aktif."
                if info["level"] != info["level_aktif"] else
                "Sesi ini tersimpan sebagai riwayat dan tidak mengubah rencana level aktif."
            )
            status_sesi = (
                '<div class="status-sesi-st">'
                f'{review_pages.ikon_status("riwayat")}'
                '<div><b>Riwayat sesi terpandu</b>'
                f'<p>{keterangan_riwayat}</p></div></div>'
            )
            blok_isi = (
                '<details class="panduan-pratinjau-st">'
                '<summary>Pratinjau soal &amp; kunci untuk guru</summary>'
                f'{"".join(kartu_perlu_diperiksa)}</details>'
            )
        else:
            label_status = (
                "Sedang dikerjakan · giliran anak"
                if sudah_mulai else
                "Sesi siap — berikut cara anak mengerjakan"
            )
            ikon_status = (
                '<svg class="ikon-status-sesi-st" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'aria-hidden="true" focusable="false">'
                '<circle cx="12" cy="12" r="8.5"/>'
                '<path d="M12 7.5V12l3 2"/></svg>'
                if sudah_mulai else
                '<svg class="ikon-status-sesi-st" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'aria-hidden="true" focusable="false">'
                '<path d="M4 12 20 4l-5 16-3-6-8-2Z"/>'
                '<path d="m12 14 4-6"/></svg>'
            )
            penjelasan_status = (
                f'Terisi {info["terisi"]} dari {info["jumlah_soal"]}. '
                'Tunggu anak menekan “Selesai &amp; kirim” sebelum meninjau.'
                if sudah_mulai else
                'Bagikan tautan sesi, lalu biarkan anak mencoba dengan caranya sendiri.'
            )
            label_bagikan = (
                "Buat kode baru untuk HP anak (tautan lama berhenti)" if tautan_aktif else
                "Mulai di HP anak"
            )
            kelas_aksi = (
                "panduan-aksi-sekunder-st" if sudah_mulai else
                "panduan-aksi-utama-st"
            )
            marker_status_lama = (
                "" if sudah_mulai else
                '<span class="marker-status-lama-st">Menunggu anak</span>'
            )
            status_sesi = (
                '<section class="status-sesi-st panduan-sesi-st">'
                f'{ikon_status}'
                f'<div><b>{label_status}</b>{marker_status_lama}'
                f'<p>{penjelasan_status}</p>'
                '<div class="blok-bagikan-st">'
                f'<form class="{kelas_aksi}" method="post" '
                f'action="/sesi/{sesi_id}/bagikan" '
                f'data-bagikan-aktif="{1 if tautan_aktif else 0}">'
                f'<button type="submit"><span data-label-bagikan>{label_bagikan}</span>'
                '</button></form>'
                + (f'<details class="tautan-sesi-opsi"><summary>Kelola tautan anak</summary>'
                   '<p>Membuat tautan baru akan menonaktifkan tautan sebelumnya. '
                   'Mencabut tautan menutup akses melalui tautan itu.</p>'
                   f'<form method="post" action="/sesi/{sesi_id}/cabut-tautan">'
                   '<button type="submit" class="tombol-kecil-st" aria-label="Cabut tautan sesi">'
                   'Cabut tautan</button></form></details>' if tautan_aktif else '')
                + '<span class="kabar-bagikan-st" role="status" aria-live="polite"></span>'
                '</div></div></section>'
            )
            blok_isi = (
                '<details class="panduan-pratinjau-st">'
                '<summary>Pratinjau soal &amp; kunci untuk guru</summary>'
                '<p class="sub">Bagian ini untuk guru, bukan halaman yang dibagikan kepada anak.</p>'
                f'{"".join(kartu_perlu_diperiksa)}</details>'
            )

    sesi_manual_berbukti = pernah_dikonfirmasi and not sesi_dibatalkan
    if sesi_dibatalkan:
        tombol_hapus = ""
        keterangan_bahaya = (
            "Sesi ini sudah dibatalkan. Histori dan bukti tetap tersimpan."
        )
    elif sesi_terpandu or sesi_manual_berbukti:
        tombol_hapus = (
            f'<form method="post" action="/sesi/{sesi_id}/batalkan" '
            'class="form-pembatalan-st" '
            'onsubmit="return confirm(\'Batalkan sesi ini? Sesi dan bukti tetap '
            'tersimpan dalam histori, tetapi tidak lagi aktif dalam siklus belajar.\')">'
            '<label for="alasan-batal">Alasan pembatalan <span>(opsional)</span></label>'
            '<input id="alasan-batal" type="text" name="alasan" maxlength="300" '
            'placeholder="Tulis alasan">'
            '<button type="submit" class="tombol-kecil-st">'
            'Batalkan sesi</button></form>'
        )
        keterangan_bahaya = "Pembatalan menjaga histori dan bukti sesi."
    else:
        tombol_hapus = (
            f'<form method="get" action="/sesi/{sesi_id}/hapus" '
            f'style="margin:.4rem 0">'
            f'<button type="submit" class="tombol-kecil-st">'
            f"Hapus sesi</button></form>"
        )
        keterangan_bahaya = "Zona bahaya — hapus tidak bisa dibatalkan."

    tahap_ramah = _label_tahap_sesi(
        info["tujuan"], riwayat=sesi_terpandu_riwayat
    )
    if sesi_dibatalkan or sesi_terpandu_riwayat:
        orientasi_peran = "tidak aktif"
    elif sudah_dikirim:
        orientasi_peran = "hasil sah" if konfirmasi_masih_aktif and not masalah_konfirmasi else "giliran guru"
    elif info["mulai"] or info["terisi"]:
        orientasi_peran = "giliran anak"
    else:
        orientasi_peran = "giliran guru"
    hasil_pemetaan = ""
    rencana_pemetaan = ""
    pemetaan_aktif = mapping_results.sesi_pemetaan_aktif(bukti_siklus, sesi_id)
    if pemetaan_aktif is not None:
        if konfirmasi_masih_aktif and not masalah_konfirmasi:
            hasil_pemetaan = mapping_results.render_hasil(bukti_siklus, sesi_id)
            if hasil_pemetaan:
                from learning_cycle_ui import render_rencana
                rencana_pemetaan = render_rencana(
                    rencana_berikutnya(bukti_siklus, int(info["siswa_id"])),
                    bukti_siklus, int(info["siswa_id"]),
                )
        else:
            hasil_pemetaan = (
                '<details class="koreksi-opsi-st koreksi-ringkasan-sesi-st">'
                '<summary>Ringkasan jawaban &amp; cara penilaian</summary>'
                + mapping_results.render_sementara(
                    outcome_tampilan, draf_gagal=bool(masalah_konfirmasi),
                ) + '</details>'
            )
    if hasil_pemetaan:
        label_tab = "Hasil pemetaan" if rencana_pemetaan else "Ringkasan &amp; tinjauan"
        pil = pil.replace(">Koreksi</a>", f">{label_tab}</a>")
    tautan_rencana = f'/anak/{info["siswa_id"]}?section=rencana'
    tautan_riwayat = f'/anak/{info["siswa_id"]}?section=riwayat'
    aksi_rencana = (
        f'<a class="panduan-rencana-st" href="{tautan_rencana}">Lihat rencana berikutnya</a>'
        if konfirmasi_masih_aktif and not sesi_dibatalkan and not masalah_konfirmasi
        and not rencana_pemetaan else ""
    )
    jejak = (
        "" if aksi_rencana else
        _jejak_profil_v2(profil_v2, info["nama"]) if bungkus_v2 is not None else
        f'<div class="sesi-jejak-st"><a href="{tautan_riwayat}">&larr; '
        f'Semua sesi {html.escape(info["nama"])}</a></div>'
    )

    batang = _topbar_stitch(pengguna, peran) if pengguna else ""
    aksi_bahaya_tampil = (
        '<p class="sub">Tutup bantuan untuk membuka aksi pembatalan atau hapus.</p>'
        if bantuan else tombol_hapus
    )
    if privat and not bantuan and "onsubmit=" in aksi_bahaya_tampil:
        # Fallback native tanpa inline handler: konsekuensi terlihat dan checkbox
        # required mencegah submit tak sengaja. Handler ownership tetap otoritatif.
        aksi_bahaya_tampil = (
            f'<form method="post" action="/sesi/{sesi_id}/batalkan" class="form-pembatalan-st">'
            '<p class="sub">Sesi dan bukti tetap tersimpan dalam histori, tetapi tidak lagi aktif dalam siklus belajar.</p>'
            '<label for="alasan-batal">Alasan pembatalan <span>(opsional)</span></label>'
            '<input id="alasan-batal" type="text" name="alasan" maxlength="300" placeholder="Tulis alasan">'
            '<label class="koreksi-persetujuan-st"><input type="checkbox" required> '
            'Saya memahami sesi ini akan dibatalkan.</label>'
            '<button type="submit" class="tombol-kecil-st">Batalkan sesi</button></form>'
        )
    palang_enter = (
        f'<button type="submit" form="form-koreksi-{sesi_id}" hidden disabled aria-hidden="true"></button>'
        if sudah_dikirim and not sesi_dibatalkan else ""
    )
    progres_tinjauan = (
        render_progres(len(outcome_tampilan), len(kartu_tercatat),
                       draf=draf_koreksi is not None)
        if sudah_dikirim and not sesi_dibatalkan and not konfirmasi_masih_aktif else ''
    )
    isi = (
        f'<main class="sesi-badan-st" aria-labelledby="judul-koreksi">'
        f'{jejak}'
        f'<header class="editorial-kepala-st"><p class="editorial-alis-st">{html.escape(tahap_ramah)} · {orientasi_peran}</p>'
        f'<h1 class="sesi-judul-st" id="judul-koreksi">{html.escape(info["nama"])} — Sesi #{sesi_id}</h1>'
        f'<p class="sesi-sub-st">{_tanggal_ringkas(info["tanggal"])} &middot; '
        f'{html.escape(label_kelas(_ambil(info, "level", LEVEL_BAWAAN)))} &middot; '
        f'{int(info["jumlah_soal"])} soal {badge_mode} {badge_remedial}</p></header>'
        f"{kabar}"
        f"{palang_enter}{pil}"
        f'<section class="koreksi-misi-st" aria-label="Misi tinjauan">{status_sesi}{progres_tinjauan}</section>'
        f"{hasil_pemetaan}{rencana_pemetaan}{hasil_diagnostik}"
        + (__import__('skill_pilot_ui').materi_sesi(kon,sesi_id,int(info['siswa_id'])) if sesi_pilot else '') +
        f"{aksi_rencana}"
        f"{blok_isi}"
        + (parent_help.kartu_pendampingan() if sudah_dikirim and not sesi_dibatalkan else '')
        + f'<div class="danger-zone-st">'
        f'<p class="sub">{keterangan_bahaya}</p>'
        f'{aksi_bahaya_tampil}</div>'
        f"</main>"
        + (__import__("penghubung_form").hubungkan_form(
            bantuan, f"form-koreksi-{sesi_id}",
        ) if bantuan else "")
    )
    if bungkus_v2 is not None and sudah_dikirim and not sesi_dibatalkan:
        isi = _isi_tinjau_v2({
            "sesi_id": sesi_id, "info": info, "tanggal": _tanggal_ringkas(info["tanggal"]),
            "jejak": _jejak_profil_v2(profil_v2, info["nama"]), "kabar": kabar, "palang_enter": palang_enter,
            "tambahan_atas": (hasil_pemetaan + rencana_pemetaan + hasil_diagnostik + aksi_rencana
                              + (__import__('skill_pilot_ui').materi_sesi(kon, sesi_id, int(info['siswa_id']))
                                 if sesi_pilot else '')),
            "kartu_perlu": kartu_perlu_diperiksa, "kartu_lain": kartu_tanyakan_cara + kartu_tercatat,
            "info_lain": nomor_v2.get(TANYAKAN_CARA, []) + nomor_v2.get(TINJAUAN_TERCATAT, []),
            "buka_lain": bool(masalah_konfirmasi), "legenda": legenda_penilaian,
            "masalah": bool(masalah_konfirmasi), "wajib": wajib_diputuskan, "dikonfirmasi": konfirmasi_masih_aktif,
            "ada_draf": draf_koreksi is not None, "tinjauan_tersimpan": bool(tinjauan_sesi),
            "pernah_dikonfirmasi": pernah_dikonfirmasi, "opsi_pemetaan": opsi_pemetaan,
            "jumlah_foto": tugas_lampiran.jumlah_bukan_coretan(kon, sesi_id),
            "boleh_tambah_foto": ada_tambah_foto, "jumlah_benar": jumlah_benar_v2, "jumlah_soal": len(butir_sesi),
            "bawah": (parent_help.kartu_pendampingan() + f'<div class="danger-zone-st"><p class="sub">'
                      f'{keterangan_bahaya}</p>{aksi_bahaya_tampil}</div>'),
            "penghubung": (__import__("penghubung_form").hubungkan_form(bantuan, f"form-koreksi-{sesi_id}")
                           if bantuan else ""),
        })
    skrip_extra = f"<script>{SKRIP_OFFLINE}</script>"
    if not (bantuan or privat):
        skrip_extra += (
            f"<script>{SKRIP_MATA_SANDI}</script>"
            f"<script>{SKRIP_CEGAH_KIRIM_GANDA}</script>"
        )
    gaya_sesi = tanpa_impor_font_cdn(gaya_stitch())
    gaya_tag = (
        f"<style>{gaya_sesi}{CSS_SESI}{gaya_playbook}{gaya_pancingan}"
        f"{parent_help.GAYA}{mapping_results.GAYA_HASIL if hasil_pemetaan else ''}</style>"
    )
    if bungkus_v2 is not None:
        hasil_v2 = bungkus_v2(
            f"Sesi #{sesi_id}",
            f'{gaya_tag}<div class="pendamping-editorial-st koreksi-editorial-st">{isi}</div>{skrip_extra}',
        )
        if hasil_v2 is not None:
            return hasil_v2
    return (
        f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(f"Sesi #{sesi_id}"))}</title>
{brand.tag_kepala(cetak=bool(bantuan or privat))}
{tag_font_lokal()}{'' if (bantuan or privat) else '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined&display=swap" rel="stylesheet">'}
{gaya_tag}</head>
<body class="st"><div class="{kelas_shell("pendamping-editorial-st koreksi-editorial-st")}">{batang}{isi}</div>{skrip_extra}</body></html>"""
    ).encode()
