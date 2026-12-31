"""Halaman HTTP publik tanpa data keluarga.

Modul ini memilih renderer publik dan proyeksi konfigurasi dukungan minimum.
Primitive respons dan keputusan identitas tetap milik ``web.Penangan``.
"""
from __future__ import annotations


def tangani_get(penangan, jalur: str) -> bool:
    """Tangani landing, laporan riset, privasi, dan panduan lupa sandi."""
    # Impor modul menjaga monkeypatch renderer publik pada lookup runtime.
    import landing

    if jalur in ("/riset/mulai", "/riset/mulai.pdf"):
        import bootstrap_research

        if jalur.endswith(".pdf"):
            bootstrap_research.kirim_pdf(penangan)
        else:
            penangan._kirim(bootstrap_research.halaman())
        return True

    if jalur in ("/riset", "/riset/", "/riset/laporan-bisnis-2026.pdf"):
        import business_research

        if jalur.endswith(".pdf"):
            business_research.kirim_pdf(penangan)
        else:
            penangan._kirim(business_research.halaman())
        return True

    if jalur in (
        "/riset/persaingan-bimbel-2026",
        "/riset/persaingan-bimbel-2026.pdf",
    ):
        import competitive_research

        if jalur.endswith(".pdf"):
            competitive_research.kirim_pdf(penangan)
        else:
            penangan._kirim(competitive_research.halaman())
        return True

    if jalur == "/":
        ident = penangan._identitas()
        if ident and ident[1] in ("guru", "admin"):
            return False
        import funnel_http

        # Funnel hidup -> landing Cek Kemampuan jadi beranda; mati -> landing lama.
        if funnel_http.tangani_beranda(penangan):
            return True
        import admin_store
        import support_settings

        penangan._kirim(landing.halaman_landing(
            dukungan=support_settings.baca_publik(admin_store.BAWAAN)
        ))
        return True

    if jalur == "/aset" or jalur.startswith("/aset/"):
        # Penangan mempertahankan allow-list, MIME, cache, dan header transport.
        nama = jalur[len("/aset/"):] if len(jalur) > 5 else ""
        penangan._kirim_aset(nama)
        return True

    if jalur == '/syarat-penggunaan':
        import akun_ortu_gate
        import policy_terms
        penangan._kirim(policy_terms.halaman(akun_ortu=akun_ortu_gate.dikenal()))
        return True

    if jalur == "/kebijakan-privasi":
        import admin_store
        import akun_ortu_gate
        import support_settings

        penangan._kirim(landing.halaman_kebijakan(
            dukungan=support_settings.baca_publik(admin_store.BAWAAN), akun_ortu=akun_ortu_gate.dikenal()
        ))
        return True

    if jalur == "/lupa-sandi":
        import admin_store
        import akun_ortu_gate
        import support_settings
        import surel_ortu_kirim

        penangan._kirim(landing.halaman_lupa_sandi(
            dukungan=support_settings.baca_publik(admin_store.BAWAAN), akun_ortu=akun_ortu_gate.dikenal(),
            reset_email=surel_ortu_kirim.kunci_terpasang()
        ))
        return True

    return False
