"""Zero-dependency BMW, MINI, Rolls-Royce, and BMW Motorrad VIN & S-codes decoder."""

from __future__ import annotations

from bmw_vin_decoder.decoder import (
    DecodedVin,
    OptionCode,
    VinError,
    decode_via_api,
    decode_vin,
    is_valid_vin,
    lookup_option,
    normalize_vin,
    search_options,
)

__version__ = "0.1.0"

__all__ = [
    "DecodedVin",
    "OptionCode",
    "VinError",
    "__version__",
    "decode_via_api",
    "decode_vin",
    "is_valid_vin",
    "lookup_option",
    "normalize_vin",
    "search_options",
]
