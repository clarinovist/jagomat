"""Format teks Ringkasan Serah Terima Murid: lima bagian berlabel tetap (satu sumber).

Teks tersimpan berbentuk lima baris "<Label>: <isi>" berurutan. Isi boleh kosong.
Teks lama yang tidak berbentuk begitu tetap utuh; `urai` mengembalikan None untuknya.
"""
from __future__ import annotations

from typing import Mapping, Optional

LABEL = ("Sudah dikuasai", "Perlu latihan", "Kesulitan anak", "Cara yang efektif", "Rekomendasi")
KUNCI = ("kuasai", "latih", "sulit", "cara", "lanjut")
PASANGAN = tuple(zip(KUNCI, LABEL))
MAKS_BAGIAN = 1000  # = batas catatan sesi guru (guru_catatan_aturan.MAKS_CATATAN), sumber draf "Cara yang efektif"
_PEMISAH = ":"


def padatkan(isi) -> str:
    """Pangkas dan ubah setiap rangkaian spasi (termasuk baris baru) menjadi satu spasi."""
    return " ".join(str(isi or "").split())


def gabung(bagian: Mapping[str, str]) -> str:
    """Lima baris berlabel tetap. Bagian kosong ditulis '<Label>:' tanpa spasi di ujung."""
    return "\n".join(
        f"{label}{_PEMISAH} {padatkan(bagian.get(kunci))}".rstrip()
        for kunci, label in PASANGAN
    )


def urai(teks: Optional[str]) -> Optional[dict]:
    """Bagian per kunci bila teks persis lima baris berlabel urut; None untuk teks bebas."""
    baris = (teks or "").split("\n")
    if len(baris) != len(PASANGAN) or not all(
        isi.startswith(label + _PEMISAH) for isi, (_, label) in zip(baris, PASANGAN)
    ):
        return None
    return {
        kunci: padatkan(isi[len(label) + len(_PEMISAH):])
        for isi, (kunci, label) in zip(baris, PASANGAN)
    }


def periksa_bagian(bagian: Mapping[str, str]) -> None:
    """Minimal satu bagian berisi; tiap bagian (setelah dipadatkan) tidak lebih dari MAKS_BAGIAN karakter."""
    dipadatkan = {kunci: padatkan(bagian.get(kunci)) for kunci in KUNCI}
    if not any(dipadatkan.values()):
        raise ValueError("Isi minimal satu bagian ringkasan.")
    for kunci, label in PASANGAN:
        if len(dipadatkan[kunci]) > MAKS_BAGIAN:
            raise ValueError(f"Bagian '{label}' maksimal {MAKS_BAGIAN} karakter.")


def ringkas(teks: Optional[str]) -> str:
    """Satu baris untuk pratinjau pendek: bagian berisi "Label: isi" dipisah " · "; teks bebas dipadatkan apa adanya."""
    bagian = urai(teks)
    if bagian is None:
        return padatkan(teks)
    return " · ".join(f"{label}{_PEMISAH} {bagian[kunci]}" for kunci, label in PASANGAN if bagian[kunci])


def bagian_untuk_form(teks: str) -> dict:
    """Nilai awal form admin: bagian dari teks berformat; teks lama utuh di bagian pertama."""
    return urai(teks) or {kunci: (teks if kunci == KUNCI[0] else "") for kunci in KUNCI}
