# Trace one city record back to its sources

This tutorial walks a single, real catalog record — the Los Angeles city
projection — from the CLI query, through the evidence types each capability
carries, to the exact source artifacts and their manifests. It uses committed
public-data records only; nothing is invented.

Prerequisite: the local setup from the README (`python -m venv .venv`,
`pip install -e '.[api]'`).

## 1. Query one city record

The `catalog city` command prints one validated highest-tier city projection as
JSON. Los Angeles is a committed city record:

```bash
civicdecision catalog city us.ca.los-angeles
```

The top-level document has eight sections. The ones this tutorial follows are
`capabilities`, `provenance`, `source_ids`, and `source_artifact_ids`:

```json
{
  "capabilities": [ ... ],
  "city": { "name": "Los Angeles", "city_id": "us.ca.los-angeles", ... },
  "provenance": {
    "bundle_id": "tierd.us.ca.los-angeles.bundle.v1",
    "reference_period_start": "2025-04-01",
    "reference_period_end_exclusive": "2025-10-01"
  },
  "source_ids": [ "census-acs5-2024-b01003-population", ... ],
  "source_artifact_ids": [ "census-acs5-2024-b01003-5d4036737b5e", ... ]
}
```

## 2. Read the evidence types from a capability

Each capability lists `evidence_refs` — the artifact ids that back it. For
example, the `suite.public-service-operations` capability references:

```text
us.ca.los-angeles.daily-category.853bebf75ecf
us.ca.los-angeles.daily-area.a1994f9f3e6b
us.ca.los-angeles.category-status.16a4caac65a2
us.ca.los-angeles.area-status.7f905235a604
```

These are **observed** records: aggregated, published LA 311 service-request
counts retrieved from the city's open-data portal. Every capability also
carries its `limitations` list, which states explicitly what the record cannot
establish (for example, that a service request is not a verified incident or an
outcome). Catalog presence is not a causal or policy recommendation.

## 3. Locate the source reference for an artifact

Each `evidence_ref` has an entry in the committed sources index,
`catalog/product/sources/index.json`, keyed by `artifact_id`. For the
daily-category artifact:

```bash
python - <<'EOF'
import json

with open("catalog/product/sources/index.json") as f:
    index = json.load(f)

target = "us.ca.los-angeles.daily-category.853bebf75ecf"
for item in index["items"]:
    if item["artifact_id"] == target:
        print(json.dumps(item, indent=2))
        break
EOF
```

The entry names the publisher, license, temporal scope, retrieval time, record
count, and content hash:

```json
{
  "artifact_id": "us.ca.los-angeles.daily-category.853bebf75ecf",
  "content_hash": "sha256:4dd1edd3097a406f2f7a663f22c3dff0ebfb530eece1911ec3d19997d6686290",
  "geographic_scope": "Los Angeles",
  "license": "No dataset-specific license is displayed; use is subject to City of Los Angeles open-data terms",
  "name": "Los Angeles service requests: daily-category",
  "publisher": "City of Los Angeles Information Technology Agency",
  "record_count": 326,
  "retrieved_at": "2026-08-13T01:30:03.083110Z",
  "source_id": "los-angeles-open-data-my311-2025-aggregate",
  "temporal_scope": "[2025-04-01, 2025-10-01)"
}
```

The artifact manifest next to the downloaded data carries the same identity —
query, retrieval time, source URL, license, hash, count, geographic scope,
temporal scope, and limitations — so a record can always be traced from the
city projection back to the exact bytes that were downloaded.

## 4. Map evidence to source ids

`source_ids` lists the connectors' logical source id that fed the projection;
`source_artifact_ids` lists the concrete retrieved artifacts (one source can
produce several artifacts):

| Section | Example value | What it identifies |
|---|---|---|
| `source_ids` | `census-acs5-2024-b01003-population` | Logical source (connector + query contract) |
| `source_artifact_ids` | `census-acs5-2024-b01003-5d4036737b5e` | One retrieved, hashed artifact from that source |

The `provenance` block adds the bundle identity and the reference period, so a
record's effective date window is known even after later catalog revisions.

## 5. Reproduce a bounded download (optional)

The `sources` command group contains the bounded fetch for documented public
connectors, and every implemented connector has one. For example:

```bash
civicdecision sources nyc-311 --help        # NYC 311 public-service request page
civicdecision sources cdc-places --help     # CDC PLACES 2025 census-tract artifact
civicdecision sources nasa-power --help     # NASA POWER daily gridded point data
```

Each fetcher writes a small lawful sample plus a `SourceManifest` beside the
artifact and is the same code path that produced the committed artifacts above.
Use them to verify a hash or refresh a bounded page exactly as documented —
never to bulk-download third-party data. (The ACS population estimate behind
`census-acs5-2024-b01003-population` is fetched by the `census_places`
connector; see `src/civicdecision/connectors/census_places.py` and the
connectors catalog `catalog/connectors.json`.)

## Summary

- `civicdecision catalog city us.ca.los-angeles` returns one validated record.
- `capabilities[].evidence_refs` names the observed artifacts behind each claim.
- `catalog/product/sources/index.json` resolves every artifact to its publisher,
  license, scope, hash, retrieval time, and source id.
- Catalog presence is evidence of *what was retrieved and verified*, not of
  causal effect, municipal approval, or real-world impact.