# bmw-vin-decoder

Zero-dependency Python library and CLI for decoding 17-character **BMW, MINI, Rolls-Royce, and BMW Motorrad** VINs (ISO 3779) and factory BMW option **S-codes** (`S337A` / `0337`).

Works **100% offline** using verified BMW Group WMI prefixes, assembly plant tables, *Typschlüssel* model/chassis codes (EU, US `5UX`/`5YM`, Korea, China Brilliance `LBV`, Mexico `3MW`, South Africa `NC0`, Russia `X4X`), and ISO 3779 check-digit validation — with an optional online lookup helper backed by the free [BMWAIR Public REST API](https://airbmw.ru/api).

## Installation

```bash
pip install bmw-vin-decoder
```

## Quick Start (Python)

```python
from bmw_vin_decoder import decode_vin, lookup_option, search_options

info = decode_vin("WBACV61030LK07915")
print(info.summary_line)
# BMW X5 xDrive30d (G05) · B57 (3.0L, diesel) · Plant: Spartanburg, SC (USA)

print(info.brand_label, info.country, info.plant)
# BMW Germany Spartanburg, SC (USA)

print(info.model_name, info.chassis, info.engine, info.steering)
# BMW X5 xDrive30d G05 B57 (3.0L, diesel) Left-hand drive (LHD)

# China Brilliance LBV & US Spartanburg 5UX builds are supported out of the box
cn = decode_vin("LBV51FH09PM589706")
print(cn.model_name, cn.chassis, cn.plant, cn.model_year)
# BMW 320Li G28 LCI Shenyang (China) 2023 model year

# Factory BMW option S-codes (accepts S337A, 0337, or 337)
opt = lookup_option("S337A")
print(opt.code, opt.air_code, opt.title_en)
# S337A 0337 M Sport Package

# Search options by keyword
for item in search_options("Harman"):
    print(item.code, item.title_en)
```

### Optional Live API Call (NHTSA vPIC Enrichment)

For North American builds (`5UX`, `5YM`, `4US`, `WBA` US-spec), you can optionally call the free, zero-auth [BMWAIR REST API](https://airbmw.ru/api) (which adds cached NHTSA vPIC horsepower & trim enrichment):

```python
from bmw_vin_decoder import decode_via_api

data = decode_via_api("5UXTR7C5XKLF26805", lang="en")
print(data["summary_line"])
```

## CLI Usage

```bash
# Decode a 17-character VIN
bmw-vin WBACV61030LK07915

# JSON output
bmw-vin --json LBV51FH09PM589706

# Lookup a BMW S-code or 4-digit AIR code
bmw-vin --option S337A
bmw-vin --option 0688

# Search S-codes by keyword
bmw-vin --search "Laser"

# Online call via https://airbmw.ru/api/vin/decode
bmw-vin --online 5UXTR7C5XKLF26805
```

## Supported BMW Group WMI Prefixes

| WMI | Brand / Plant | Region |
|---|---|---|
| `WBA`, `WBS`, `WBY`, `WBX`, `WBW` | BMW / BMW M / BMW i / BMW X | Germany / Austria |
| `WB1` | BMW Motorrad | Berlin-Spandau (Germany) |
| `WMW`, `WMZ` | MINI | Oxford (UK) / Graz / Born |
| `SCA` | Rolls-Royce | Goodwood (UK) |
| `5UX`, `5YM`, `5UM`, `4US` | BMW / BMW X / BMW M | Spartanburg, SC (USA) |
| `LBV` | BMW Brilliance | Shenyang (China) |
| `3MW` | BMW Mexico | San Luis Potosi (Mexico) |
| `X4X` | BMW Avtotor | Kaliningrad (Russia) |
| `NC0`, `MMF`, `98M` | BMW Regional Plants | South Africa / Thailand / Brazil |

## Related Resources

- **Public REST API Docs:** [https://airbmw.ru/api](https://airbmw.ru/api) (Auth: `No`, CORS: `Yes`)
- **Interactive Web Decoder:** [https://airbmw.ru/rasshifrovka-vin-bmw](https://airbmw.ru/rasshifrovka-vin-bmw)
- **BMW S-Codes Directory:** [https://airbmw.ru/kody-opcij-bmw](https://airbmw.ru/kody-opcij-bmw)
- **Open Reference Repo (WMI, CBS Icons, S-Codes):** [AntonioTimas/bmw-vin-reference](https://github.com/AntonioTimas/bmw-vin-reference)
- **Official BMW AIR Dealer History Reports:** [https://airbmw.ru](https://airbmw.ru)

## Disclaimer

This package is an independent open-source project and is not affiliated with, endorsed by, or connected to BMW AG. It decodes public ISO 3779 VIN structures and open community reference codes.

## License

MIT License — see [LICENSE](LICENSE).
