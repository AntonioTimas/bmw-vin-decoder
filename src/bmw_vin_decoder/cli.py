"""Command-line interface for bmw-vin-decoder."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from bmw_vin_decoder.decoder import (
    VinError,
    decode_via_api,
    decode_vin,
    lookup_option,
    search_options,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bmw-vin",
        description="Decode 17-character BMW/MINI/Rolls-Royce VINs and factory S-codes offline.",
    )
    parser.add_argument("vin", nargs="?", help="17-character BMW Group VIN")
    parser.add_argument("--json", action="store_true", help="Output result as formatted JSON")
    parser.add_argument(
        "--online",
        action="store_true",
        help="Query https://airbmw.ru/api/vin/decode (adds NHTSA vPIC enrichment for US VINs)",
    )
    parser.add_argument(
        "--lang",
        default="en",
        choices=("en", "ru"),
        help="Language for --online API responses (default: en)",
    )
    parser.add_argument("--option", metavar="CODE", help="Lookup a BMW S-code (e.g. S337A or 0337)")
    parser.add_argument("--search", metavar="QUERY", help="Search BMW S-codes by keyword")
    args = parser.parse_args(argv)

    if args.option:
        opt = lookup_option(args.option)
        if opt is None:
            print(f"Option code not found: {args.option}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(opt.as_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"{opt.code} ({opt.air_code}) — {opt.title_en} [{opt.category}]")
        return 0

    if args.search is not None:
        items = search_options(args.search)
        if args.json:
            print(json.dumps([i.as_dict() for i in items], ensure_ascii=False, indent=2))
        else:
            for item in items:
                print(f"{item.code} ({item.air_code})  {item.title_en}")
        return 0

    if not args.vin:
        parser.print_help()
        return 2

    if args.online:
        try:
            payload = decode_via_api(args.vin, lang=args.lang)
        except (OSError, ValueError) as exc:
            print(f"API error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(payload.get("summary_line", payload))
        return 0

    try:
        decoded = decode_vin(args.vin)
    except VinError as exc:
        print(f"Invalid VIN: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(decoded.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(decoded.summary_line)
        print(f"  VIN:          {decoded.vin}")
        print(f"  Brand / WMI:  {decoded.brand_label} ({decoded.wmi})")
        print(f"  Manufacturer: {decoded.manufacturer}")
        print(f"  Country:      {decoded.country}")
        if decoded.plant:
            print(f"  Plant:        {decoded.plant}")
        print(f"  Model Year:   {decoded.model_year}")
        if decoded.model_name:
            print(f"  Model:        {decoded.model_name} ({decoded.chassis or '-'})")
        if decoded.engine:
            print(f"  Engine:       {decoded.engine}")
        if decoded.drive:
            print(f"  Drive:        {decoded.drive}")
        if decoded.steering:
            print(f"  Steering:     {decoded.steering}")
        if decoded.check_digit_valid is not None:
            print(f"  ISO Check:    {'valid' if decoded.check_digit_valid else 'invalid'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
