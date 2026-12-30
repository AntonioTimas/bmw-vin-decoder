"""Core ISO 3779 VIN validator, BMW Group decoder, and S-codes lookup."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any

from bmw_vin_decoder.data import (
    BMW_WMI,
    CLASSIC_PREFIXES,
    EURO_BMW_PLANTS,
    EXACT_MODELS,
    MINI_PLANTS,
    MODEL_YEARS,
    OPTION_CODES,
)

_ILLEGAL = frozenset("IOQ")
_VIN17_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")
_CYRILLIC_HOMOGLYPHS = str.maketrans(
    "АВЕКМНОРСТХУ",
    "ABEKMHOPCTXY",
)

_TRANSLITERATION: dict[str, int] = {
    **{str(d): d for d in range(10)},
    "A": 1,
    "B": 2,
    "C": 3,
    "D": 4,
    "E": 5,
    "F": 6,
    "G": 7,
    "H": 8,
    "J": 1,
    "K": 2,
    "L": 3,
    "M": 4,
    "N": 5,
    "P": 7,
    "R": 9,
    "S": 2,
    "T": 3,
    "U": 4,
    "V": 5,
    "W": 6,
    "X": 7,
    "Y": 8,
    "Z": 9,
}
_WEIGHTS: tuple[int, ...] = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)


class VinError(ValueError):
    """Raised when a supplied string is not a valid 17-character ISO 3779 VIN."""


@dataclass(frozen=True, slots=True)
class DecodedVin:
    """Decoded 17-character BMW Group VIN."""

    vin: str
    wmi: str
    vds: str
    vis: str
    serial: str
    type_code: str
    plant_code: str
    year_code: str
    is_bmw_group: bool
    brand_label: str
    manufacturer: str
    country: str
    plant: str | None
    model_year: str
    market_hint: str
    check_digit_valid: bool | None
    summary_line: str
    model_name: str | None = None
    chassis: str | None = None
    body_style: str | None = None
    engine: str | None = None
    drive: str | None = None
    steering: str | None = None
    generation_years: str | None = None
    source_note: str = "ISO 3779 / WMI"

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class OptionCode:
    """Factory BMW Group option code (S-code / 4-char AIR code)."""

    code: str
    air_code: str
    title_en: str
    title_ru: str
    category: str
    popular: bool = False

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


_OPTIONS: tuple[OptionCode, ...] = tuple(OptionCode(*row) for row in OPTION_CODES)


def normalize_vin(raw: str) -> str:
    """Normalize input: uppercase, map Cyrillic homoglyphs, drop spaces/punctuation."""
    cleaned = raw.strip().upper().translate(_CYRILLIC_HOMOGLYPHS)
    return re.sub(r"[^A-Z0-9]", "", cleaned)


def is_valid_vin(raw: str) -> bool:
    """Return True if raw string is a syntactically valid 17-character ISO 3779 VIN."""
    vin = normalize_vin(raw)
    return len(vin) == 17 and bool(_VIN17_RE.match(vin))


def _check_digit_ok(vin: str) -> bool:
    total = sum(_TRANSLITERATION[ch] * w for ch, w in zip(vin, _WEIGHTS, strict=True))
    remainder = total % 11
    expected = "X" if remainder == 10 else str(remainder)
    return vin[8] == expected


def _lookup_model(
    vin: str,
) -> tuple[str, str, str, str, str, str, str | None] | None:
    type_code = vin[3:7]
    exact = EXACT_MODELS.get(type_code)
    if exact is not None:
        return exact
    prefix = CLASSIC_PREFIXES.get(vin[3:6])
    if prefix is None:
        return None
    market_char = vin[6]
    if market_char in {"1", "3", "5", "7", "9"}:
        steering: str | None = "Left-hand drive (LHD)"
    elif market_char in {"2", "6"}:
        steering = "Right-hand drive (RHD)"
    else:
        steering = None
    return (*prefix, steering)


def decode_vin(raw: str) -> DecodedVin:
    """Decode a 17-character ISO 3779 VIN offline for BMW, MINI, Rolls-Royce, and Motorrad."""
    vin = normalize_vin(raw)
    if not vin:
        raise VinError("VIN is empty")
    if len(vin) == 7:
        raise VinError(
            "A full 17-character ISO 3779 VIN is required (short 7-character serials lack WMI/plant)."
        )
    if len(vin) != 17:
        raise VinError(f"VIN must be 17 characters, got {len(vin)}")
    illegal = set(vin) & _ILLEGAL
    if illegal:
        raise VinError(f"VIN cannot contain illegal letters: {''.join(sorted(illegal))}")
    if not _VIN17_RE.match(vin):
        raise VinError("VIN may contain only Latin letters (excluding I, O, Q) and digits")

    wmi = vin[:3]
    vds = vin[3:9]
    vis = vin[9:]
    serial = vin[-7:]
    type_code = vin[3:7]
    year_code = vin[9]
    plant_code = vin[10]

    wmi_info = BMW_WMI.get(wmi)
    plant: str | None
    if wmi_info is not None:
        brand_label, manufacturer, country, market_hint, fixed_plant = wmi_info
        is_bmw_group = True
        if fixed_plant is not None:
            plant = fixed_plant
        elif wmi in ("WMW", "WMZ"):
            plant = MINI_PLANTS.get(plant_code)
        else:
            plant = EURO_BMW_PLANTS.get(plant_code)
    else:
        is_bmw_group = False
        brand_label = "Non-BMW Group / Unknown WMI"
        manufacturer = f"WMI {wmi} is not in the BMW Group plant table"
        country = "Unknown"
        market_hint = "Non-BMW Group"
        plant = None

    if year_code == "0":
        model_year = "ECE format (0) — exact production date in BMW AIR"
        check_valid: bool | None = None
        if is_bmw_group and wmi in ("WBA", "WBS", "WBY", "WBX", "WBW", "WMW", "WMZ"):
            market_hint = "Europe / Korea / Global (ECE VIN format)"
    elif year_code in MODEL_YEARS:
        model_year = f"{MODEL_YEARS[year_code]} model year"
        check_valid = _check_digit_ok(vin)
    else:
        model_year = "Not encoded in VIN position 10"
        check_valid = None

    spec = _lookup_model(vin) if is_bmw_group else None
    model_name = spec[0] if spec else None
    chassis = spec[1] if spec else None
    body_style = spec[2] if spec else None
    engine = spec[3] if spec else None
    drive = spec[4] if spec else None
    generation_years = spec[5] if spec else None
    steering = spec[6] if spec else None
    source_note = f"BMW Typschlüssel ({type_code})" if spec else "ISO 3779 / WMI"

    parts: list[str] = []
    if model_name:
        parts.append(f"{model_name} ({chassis})" if chassis else model_name)
    else:
        parts.append(brand_label)
    if engine:
        parts.append(engine)
    if year_code in MODEL_YEARS:
        parts.append(f"MY {MODEL_YEARS[year_code]}")
    if plant:
        parts.append(f"Plant: {plant}")
    elif is_bmw_group:
        parts.append(country)

    return DecodedVin(
        vin=vin,
        wmi=wmi,
        vds=vds,
        vis=vis,
        serial=serial,
        type_code=type_code,
        plant_code=plant_code,
        year_code=year_code,
        is_bmw_group=is_bmw_group,
        brand_label=brand_label,
        manufacturer=manufacturer,
        country=country,
        plant=plant,
        model_year=model_year,
        market_hint=market_hint,
        check_digit_valid=check_valid,
        summary_line=" · ".join(parts),
        model_name=model_name,
        chassis=chassis,
        body_style=body_style,
        engine=engine,
        drive=drive,
        steering=steering,
        generation_years=generation_years,
        source_note=source_note,
    )


def lookup_option(code: str) -> OptionCode | None:
    """Look up a BMW factory option by S-code (e.g. 'S337A') or AIR code ('0337', '337')."""
    target = normalize_vin(code)
    if not target:
        return None
    for opt in _OPTIONS:
        candidates = {opt.code.upper(), opt.air_code.upper(), opt.air_code.upper().lstrip("0")}
        if target in candidates:
            return opt
    return None


def search_options(query: str = "", *, category: str | None = None) -> list[OptionCode]:
    """Search factory BMW option codes by English/Russian title, code, or category."""
    q = query.strip().lower()
    cat = category.strip().lower() if category else None
    results: list[OptionCode] = []
    for opt in _OPTIONS:
        if cat and opt.category.lower() != cat:
            continue
        if q:
            hay = f"{opt.code} {opt.air_code} {opt.title_en} {opt.title_ru}".lower()
            if q not in hay:
                continue
        results.append(opt)
    return results


def decode_via_api(
    vin: str,
    *,
    lang: str = "en",
    base_url: str = "https://airbmw.ru",
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Call the free public BMWAIR REST API (includes cached NHTSA vPIC enrichment for US VINs)."""
    clean = normalize_vin(vin)
    qs = urllib.parse.urlencode({"vin": clean, "lang": lang})
    url = f"{base_url.rstrip('/')}/api/vin/decode?{qs}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "bmw-vin-decoder-python/0.1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
        return data
