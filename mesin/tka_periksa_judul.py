"""Mencocokkan judul catatan keliru dengan operasi pada hitungannya, sejauh pasti."""

import re

# pengecualian: judul menyebut hanya sebagian yang terlewat, jadi operasinya masih muncul
SEBAGIAN = r"\b[Ss]atu\b|[Ss]udut k|terisi|[Ll]ebar|[Tt]ebal|[Bb]alok|[Pp]embilang|[Pp]enyebut"
# (pola judul, pola isi yang wajib ada, pola isi yang terlarang)
ATURAN_JUDUL = (
    (r"(?:[Bb]elum|[Ll]upa|[Tt]idak)(?: [a-z]+)? (?:dikurang|dikurangkan|dikurangi)\b", "", "−"),
    (r"(?:[Ll]upa|[Tt]idak)(?: [a-z]+)? (?:dikali|dikalikan)\b", "", r"× (?!1\b)"),
    (r"(?:[Ll]upa|[Bb]elum)(?: [a-z]+)? dibagi\b", "", "÷"),
    (r"[Ll]upa ditambahkan", "", r"\+"),
    (r"(?<!lupa )(?<!bukan )(?<!ikut )\b[Dd]ibagi\b", r"÷", ""),
    # "dijumlah" boleh tertulis sebagai dua pengurangan berturut-turut
    (r"\b(?<!bukan )(?:[Dd]ijumlah(?:kan)?|[Dd]itambah(?:kan)?)\b", r"\+|−.*−", ""),
    (r"^(?:Dikalikan|Hanya dikalikan)\b|(?<!bukan )\bdikali (?:semua|ke|angka)\b|ikut dikali\b",
     "×", ""),
    (r"[Dd]ikurangkan(?:,| utuh|$)|malah dikurangkan|saling dikurangkan|dengan kurang", "−", ""),
    (r"dengan tambah", r"\+", "−"),
    (r"sebagai kali", "×", "÷"),
)
NEGASI = re.compile(r"[Ll]upa|[Tt]idak|[Bb]elum|bukan (?:di)?[a-z]+$")


def _hitungan(isi):
    return bool(re.search(r"\d.*=|= .*\d", isi)) and "dibaca" not in isi


def _berlaku(pola, judul, wajib):
    if not re.search(pola, judul):
        return False
    if wajib:
        return not NEGASI.search(judul.split(",")[0])
    return not re.search(SEBAGIAN, judul)


def judul_sesuai(judul, isi):
    """Salah bila judul menyebut operasi yang berlawanan dengan isi hitungannya."""
    if not _hitungan(isi):
        return True
    for pola, wajib, larang in ATURAN_JUDUL:
        if not _berlaku(pola, judul, wajib):
            continue
        if (wajib and not re.search(wajib, isi)) or (larang and re.search(larang, isi)):
            return False
    return True
