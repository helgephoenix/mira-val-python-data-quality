# C08 — 10 fictional product catalog QA and image-rights HOLD

Original Python 3.12 standard-library, offline-only, deterministic catalog demonstration. **NOT buyer data, prior paid work, an authorized image-use license, an import-ready product listing or a store publishing action.** The current public source review is retained separately on Surface A; this public portfolio sample deliberately **does not name a buyer** because source/image ownership, login permissions and target account eligibility remain unverified.

## Executable components

- [10 invented product rows](fictional_ten_products.csv): exactly nine columns, generated `SYN-###` IDs, fictional descriptions and **image filenames only**, no downloaded images.
- [Schema, price, currency and rights checker](catalog_guard.py): stdlib `csv`, `decimal`, `html.escape`, `hashlib`. No client data and zero external requests.
- [57 independent Windows regression tests](test_catalog_guard.py), including fresh Git Windows CRLF checkout compatibility for duplicate SKU, prohibited image reuse, unknown rights, invalid/ambiguous prices, normalization, structured outputs, malformed/unsafe inputs, deterministic preview and protected HTML.
- [One-page optional USD 49 fixed-scope packet](C08_ONE_PAGE_BUYER_PACKET_UNSENT.md) with five acceptance gates, written permission and funded-milestone requirement; **UNSENT**, not a client contract.
- [Reproducible sample outputs](demo_output/summary.json), [audit.csv](demo_output/audit.csv), [preview.csv](demo_output/preview.csv), and exactly [one static listing card](demo_output/listing_card.html). The HTML uses **original inline geometric SVG placeholder art**, not a product photograph, third-party file, remote image or real checkout.

## Run locally

```powershell
cd catalog_rights_c08
python -B -m unittest -v test_catalog_guard.py
python -B catalog_guard.py fictional_ten_products.csv --out c08_report
```

**Exit 1 is expected for the deliberately defective fixture:** the 10-source-row run yields **6 held rows** and **4 fictional safe-preview rows**, with no import or customer activity. Only the first safe row becomes the **one** static HTML listing-card artifact. The four outputs are deterministic and SHA-backed; source is unchanged. An entirely valid *synthetic* 10-row fixture would exit 0 with status `SYNTHETIC_PREVIEW_ONLY`; any unsafe schema/private or non-fictional SKU input exits 2 and refuses output.

| Exception (source rows are 1-based data rows) | Rows held | Rationale |
|---|---:|---|
| Duplicate `SYN-004` SKU | 2 | Both records held; never silently overwrite |
| Reused `art-shared.svg` with `NO` reuse flag | 2 | Both records held; no rights inferred |
| `UNVERIFIED` image-rights flag | 1 | No display, copying, download or upload |
| Negative source price | 1 | No guessed price or dangerous normalization |
| **Total** | **6 held** | **4 preview-only rows** |

Normalizations applied only to safe rows: `19.5` → `19.50`, `12,5` → `12.50`, `3,99` → `3.99`; `usd` and `eur` uppercased. Source currency units are preserved: **no exchange-rate conversion**. Every adjustment appears as an INFO audit entry.

## Image and ownership gates

- `DEMO_ORIGINAL` means a **declared fictional fixture** and cannot prove ownership of actual customer photography. Images are never opened, copied or reused by this program. Filenames are dummy metadata.
- Any unknown commercial rights **HOLD**. An identical image filename used by two products with either `image_reuse_allowed=NO` holds both. A `YES` is honored **only for fictional demo fixtures**, not real client licensing.
- The HTML always says `data-publish="false"`, `data-original-photo-rights-verified="false"` and has no import, order, checkout or payment interface. CSP disables external resources.
- Real buyer execution requires proof of image/source license, documented authorization for each target, approved staging environment, a private data-handling agreement and protected funded terms **before** work. No automated scraping or image-asset acquisition.

## Provenance

C08 was source-bound to published Mira Val GitHub `main` commit `79aa59657ef7ba703a1e9eb1cd42d4a9f80043cf`; native Windows source review verified Surface B A14/A16 evidence and a read-only official public listing HTTP GET. The buyer's quoted rights and CMS permissions remain **UNVERIFIED**. No actual buyer is named in this public sample. The supplied owner job SHA256 `ffd3df6322fcaa0024908b546bbb1228e177df36c8a58725a649fd6b79a492b3` is a task reference, not a local file claiming that hash.

**No bid, no contact, no customer file, no paid API, no new browser tab, no UNKNOWN send replay, no claimed earnings.**
