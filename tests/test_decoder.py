"""Tests for bmw-vin-decoder."""

from __future__ import annotations

import json

import pytest

from bmw_vin_decoder import (
    VinError,
    decode_vin,
    is_valid_vin,
    lookup_option,
    normalize_vin,
    search_options,
)
from bmw_vin_decoder.cli import main


def test_decode_eu_x5_g05() -> None:
    d = decode_vin("WBACV61030LK07915")
    assert d.is_bmw_group is True
    assert d.wmi == "WBA"
    assert d.type_code == "CV61"
    assert d.model_name == "BMW X5 xDrive30d"
    assert d.chassis == "G05"
    assert d.plant == "Spartanburg, SC (USA)"
    assert d.steering == "Left-hand drive (LHD)"
    assert d.check_digit_valid is None


def test_decode_china_lbv_g28() -> None:
    d = decode_vin("LBV51FH09PM589706")
    assert d.is_bmw_group is True
    assert d.country == "China"
    assert d.plant == "Shenyang (China)"
    assert d.model_name == "BMW 320Li"
    assert d.chassis == "G28 LCI"
    assert "2023" in d.model_year


def test_decode_us_5ux_with_iso_check_digit() -> None:
    d = decode_vin("5UXTR7C5XKLF26805")
    assert d.is_bmw_group is True
    assert d.country == "United States"
    assert d.plant == "Spartanburg, SC (USA)"
    assert d.model_name == "BMW X3 xDrive30i"
    assert d.chassis == "G01"
    assert d.check_digit_valid is True


def test_decode_rhd_f10_and_cyrillic_homoglyphs() -> None:
    # Cyrillic 'В', 'А', 'Х' automatically normalized to Latin
    d = decode_vin("WВАХG12020DW34364")
    assert d.vin == "WBAXG12020DW34364"
    assert d.model_name == "BMW 520i"
    assert d.chassis == "F10"
    assert d.steering == "Right-hand drive (RHD)"
    assert d.plant == "Dingolfing (Germany)"


def test_invalid_vins_raise_vin_error() -> None:
    assert is_valid_vin("WBACV61030LK07915") is True
    assert is_valid_vin("DW34364") is False
    assert normalize_vin(" wba-cv61 030lk07915 ") == "WBACV61030LK07915"

    with pytest.raises(VinError, match="17-character"):
        decode_vin("DW34364")
    with pytest.raises(VinError, match="illegal"):
        decode_vin("WBACV6103OLK07915")


def test_options_lookup_and_search() -> None:
    for variant in ("S337A", "0337", "337"):
        opt = lookup_option(variant)
        assert opt is not None
        assert opt.code == "S337A"
        assert opt.title_en == "M Sport Package"

    harman = search_options("Harman")
    assert any(o.code == "S688A" for o in harman)


def test_cli_json_and_option(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["--json", "WBACV61030LK07915"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["model_name"] == "BMW X5 xDrive30d"

    rc2 = main(["--option", "S337A"])
    assert rc2 == 0
    assert "M Sport Package" in capsys.readouterr().out
