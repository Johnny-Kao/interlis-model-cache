# INTERLIS Model Cache

Research prototype for a reliable, reproducible INTERLIS dependency distribution layer for automated testing. This is an independent project, not an official INTERLIS, KGK or TEKSI service.

## Scope

The initial source inventory contains the 35 repository URLs observed in the TEKSI Wastewater CI log. Production model resolution is outside the scope. No third-party model files are distributed at this stage.

## Proposed design

1. Synchronize metadata daily using standard HTTP validators where permitted.
2. Compare metadata and declared checksums; retrieve only necessary changed models. Reconcile when metadata does not reliably reflect file changes.
3. Respect cache policies and source-specific redistribution permissions. Do not treat a publicly accessible URL as a redistribution license.
4. Use existing INTERLIS tools for model and metadata validation; preserve repository semantics and dependency consistency.
5. Retry transient failures at most three times with backoff; respect Retry-After. Do not repeatedly request permanent errors.
6. Publish a new immutable snapshot only after consistency checks. Preserve the last known good snapshot on failures; mark never-synchronized sources as unavailable.
7. Keep upstream health reporting separate from downstream CI. CI can select a pinned snapshot.
8. Avoid commits when content is unchanged. Keep status records separate from content revisions.

## Current state

- Initial inventory and design only.
- Synchronization implementation and automated schedule not yet enabled.
- Source permissions, complete model footprint, and full dependency coverage remain to be verified.
- Identical metadata hashes do not establish interchangeable repository URLs.

## Research references

- [TEKSI Wastewater issue #1289](https://github.com/teksi/wastewater/issues/1289)
- [CI availability experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49572914520)
- [HTTP cache evidence experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49574718601)
- [Solothurn Repo Checker](https://geo.so.ch/repochecker)
- [KGK Action Plan 2026–2027, Action 42](https://www.kgk-cgc.ch/application/files/1617/7635/3423/Aktionsplan2026_2027_DE.pdf)
