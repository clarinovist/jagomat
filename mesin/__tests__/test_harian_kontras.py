"""Kontras mode terang halaman Latihan Harian (hasil audit 17 Des 2026): bingkai kontrol, tombol teal, baris nonaktif."""
import re

import pytest

import design_roles as R
import design_tokens as T
import harian_style as G


def _aturan(selektor: str) -> dict:
    """Deklarasi aturan tingkat atas (di luar @media) yang selektornya persis `selektor`."""
    luar = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", G.GAYA_HARIAN)
    cocok = [isi for daftar, isi in re.findall(r"([^{}]+)\{([^{}]*)\}", luar)
             if selektor in [" ".join(s.split()) for s in daftar.split(",")]]
    assert len(cocok) == 1, (selektor, cocok)
    return {k.strip(): v.strip() for k, v in (d.split(":", 1) for d in cocok[0].split(";") if d.strip())}


def _campur(depan: str, belakang: str, opasitas: float) -> str:
    def kanal(h):
        h = h.lstrip("#")
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join("%02x" % round(d * opasitas + b * (1 - opasitas)) for d, b in zip(kanal(depan), kanal(belakang)))


@pytest.mark.parametrize("selektor", [".hr-pilih", ".hr-baris"])
def test_bingkai_pilihan_dan_baris_kelas_lolos_batas_grafis(selektor):
    assert _aturan(selektor)["border"] == "2px solid " + T.BORDER_KONTROL
    for latar in (T.LATAR_MURID, T.LATAR_KARTU):
        assert R.rasio_kontras(T.BORDER_KONTROL, latar) >= R.MIN_GRAFIS


@pytest.mark.parametrize("kelas,token", [("benar", "ANAK_BAIK_TEKS"), ("salah", "TEKS_GALAT")])
def test_bingkai_benar_salah_terlihat_di_latar_halaman(kelas, token):
    aturan = _aturan(".hr-pilih." + kelas)

    assert aturan["border-color"] == getattr(T, token)
    assert R.rasio_kontras(getattr(T, token), T.LATAR_MURID) >= R.MIN_GRAFIS
    assert R.rasio_kontras(getattr(T, token), aturan["background"]) >= R.MIN_GRAFIS


def test_tombol_teal_berteks_putih_lolos_kontras_teks():
    assert _aturan(".hr-tombol.teal")["background"] == T.AKSEN_TEAL_TUA
    assert R.rasio_kontras(T.TEKS_PUTIH, T.AKSEN_TEAL_TUA) >= R.MIN_TEKS


def test_baris_jagoan_plus_tetap_terbaca_walau_diredupkan():
    opasitas = float(_aturan("div.hr-baris.hr-plus")["opacity"])
    keterangan = _campur(T.TEKS_VARIAN, T.LATAR_KARTU, opasitas)
    chip_latar = _campur(T.ANAK_ABU_HANGAT, T.LATAR_KARTU, opasitas)

    assert opasitas < 1  # masih tampak nonaktif
    assert R.rasio_kontras(keterangan, T.LATAR_KARTU) >= R.MIN_TEKS
    assert R.rasio_kontras(keterangan, chip_latar) >= R.MIN_TEKS
    assert R.rasio_kontras(_campur(T.TEKS_JUDUL, T.LATAR_KARTU, opasitas), T.LATAR_KARTU) >= R.MIN_TEKS
    assert R.rasio_kontras(_campur(T.BORDER_KONTROL, T.LATAR_MURID, opasitas), T.LATAR_MURID) >= R.MIN_GRAFIS
    assert _aturan("div.hr-baris.hr-plus:hover") == {"border-color": T.BORDER_KONTROL}  # nonaktif: tanpa efek hover
