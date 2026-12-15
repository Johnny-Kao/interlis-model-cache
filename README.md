# INTERLIS Model Cache

Independent research prototype for reliable and reproducible INTERLIS dependencies in automated testing. Not an official KGK, INTERLIS or TEKSI service.

## Motivation

A failing upstream model repository should not invalidate unrelated downstream code tests. Keep dependency synchronization and upstream health checks separate from ordinary PR CI. Production behavior is outside this project's scope.

Previous TEKSI experiments: 153/175 successful metadata checks across 35 observed URLs; 5 sources showed failures; an offline six-model fixture reduced test runtime from 319s to 80s. Conditional requests reduced measured response-body bytes by 93.2% across 26 tested endpoints. These are limited experiments, not service-level guarantees.

## Current status

**Active:** daily index change detection and availability reporting for 35 configured repository URLs, including both `ilisite.xml` and `ilimodels.xml`. The workflow archives validated anonymous public index XML under `archive/indexes/`, with source-linked fingerprints. HTTP cache directives are recorded separately; restrictive responses are fetched afresh rather than using their HTTP validators. Full `.ili` model files are not published by this workflow.

**Not yet active:** a downloadable, validated model snapshot. Redistribution and cache policy reviews remain pending. A fingerprint is not a cached model, and cannot replace a model repository for CI. No production integration or upstream changes have been made.

## Target architecture

```mermaid
flowchart TD
    A[35 configured upstream URLs] --> B[Daily index check]
    B --> C{Index changed?}
    C -->|No| D[Keep current snapshot]
    C -->|Yes| E[Resolve changed models]
    E --> F[Check rights and HTTP policies]
    F --> G[Download permitted delta]
    G --> H[Validate checksums and dependency closure]
    H --> I[Native INTERLIS validation]
    I -->|Pass| J[Publish immutable snapshot atomically]
    I -->|Fail| D
    B -->|Unavailable| D
    J --> K[Downstream CI pins snapshot]
    D --> K
```

The active workflow implements index checking, fingerprint state and persistent index archives. Complete model snapshots, native validation and publication are subsequent implementation gates.

## Source inventory and scope

- `config/sources.json`: exactly the 35 URLs observed in the 2026-12-09 TEKSI CI log. HTTP and HTTPS aliases are intentionally retained until equivalence is confirmed. No automatic crawling or discovery of arbitrary destinations.
- Both public indexes are checked; `ilidata.xml`, arbitrary datasets, private endpoints and production fallback behavior are excluded.
- Same-host redirects are permitted, including HTTP to HTTPS. Cross-host redirects and HTTPS downgrades require review.
- For initial TEKSI validation, six models were sufficient: Units, Base_LV95, SIA405_Base_Abwasser_1_LV95, SIA405_ABWASSER_2020_1_LV95, DSS_2020_1_LV95 and VSA_KEK_2020_1_LV95. This is not proof of coverage of all downstream tests.

## Daily workflow

Runs at 03:17 UTC (04:17 CET / 05:17 CEST), on manual dispatch, and on main changes to workflow/config/code/tests. GitHub schedules are best effort. One concurrent run, up to four host groups in parallel, with sequential requests within each host group.

1. Run offline regression tests.
2. Fetch the two anonymous public XML indexes. Use ETag or Last-Modified when a verified archived copy and permitted validator exist; otherwise fetch the full response.
3. HTTP 304 retains the previous fingerprint. HTTP 200 is parsed, checked for the expected INTERLIS index type and hashed with SHA-256. Unchanged bytes do not change the tracked state.
4. Transient HTTP 408/429/5xx (500, 502, 503, 504), network and timeout failures get up to three retries after the initial attempt, with exponential backoff and jitter. Respect short numeric Retry-After values; defer long or date-form Retry-After responses. Other HTTP errors and invalid XML are not retried.
5. Preserve the previous permitted fingerprint on failure. A 404 for the optional `ilisite.xml` topology index is `optional_missing`, not a model-index failure; continue checking `ilimodels.xml` independently. Other failures remain `stale` or `unavailable`. A retained fingerprint is not a usable snapshot. Recheck optional indexes on every run.
6. Commit changed validated index files and fingerprint state only, without daily timestamps. Keep the previous valid archived file when the current request fails. The archive is versioned source material, not a transparent HTTP cache. Upload the per-run JSON status report as a 30-day Actions artifact. Upstream issues produce warnings; script/test/infrastructure failures fail the job.

Each HTTP request has a 10-second socket timeout and each index is limited to 8 MiB. The job has a 25-minute hard timeout. No credentials or non-public endpoints are used.

### State and report semantics

| Status | Meaning |
| --- | --- |
| changed | Valid-looking index, new fingerprint |
| unchanged | 304 or identical hash |
| stale | Check failed, previous permitted fingerprint retained |
| unavailable | Check failed, no permitted previous fingerprint |
| optional_missing | `ilisite.xml` returned HTTP 404; no topology information available, model index handled independently |

For example, Valais (VS) returned HTTP 404 for `ilisite.xml` but a valid `ilimodels.xml` with nine model records in the [compatibility diagnostic](https://github.com/Johnny-Kao/interlis-model-cache/actions/runs/49589197191). The distinction follows [ili2c repository traversal](https://github.com/claeis/ili2c/blob/cbccff35fc98fdfa370e42e3bb39bb4edd70a658/src/main/java/ch/interlis/ilirepository/impl/RepositoryVisitor.java#L104-L129). A previous topology fingerprint retained after a 404 is historical, not proof of current availability.

The XML checks are structural sanity checks, not schema or compiler validation. Upstream HTTP success alone does not establish model correctness. Cache-Control headers are recorded; `private` and `no-store` disable HTTP validator reuse but do not by themselves determine whether publicly provided index metadata can be archived. Each report indicates whether a verified archived copy exists. The report itself contains no response bodies.

## Model snapshot design / publication gate

1. Review the terms for each repository and each relevant model; record the permission, source URL, attribution and any restrictions. Public HTTP access alone does not grant redistribution rights. Do not publish restricted files or cache them in public Actions artifacts.
2. Read the official index metadata (model name/version, file path, declared checksum and dependencies). Keep repository namespaces and paths separate; identical hashes alone do not establish interchangeable repositories. Do not assume index stability guarantees file stability; reconcile periodically where checksums or publisher contracts are insufficient.
3. Download only permitted new/changed model files. Verify declared checksums and record SHA-256. Stage a complete dependency-consistent candidate; use the official INTERLIS compiler/repository validation tools against local files without upstream fallback.
4. Publish only a fully validated immutable snapshot; if any required file, policy or dependency check fails, retain the last known good snapshot. A source that has never succeeded has no fallback. Preserve prior immutable versions for pinned consumers.
5. Expose freshness and upstream failure status separately. Downstream tests select a fixed snapshot revision; an explicit dependency-update job can test newer candidates before adoption. No live-network fallback in ordinary reproducible CI.

Do not use a snapshot from this repository until this gate is implemented and a validated snapshot exists. No model snapshot is published at present.

## Maintenance

| Path | Purpose |
| --- | --- |
| `config/sources.json` | Source inventory and redistribution review status |
| `scripts/sync_indexes.py` | Standard-library index check, validators, retry, fingerprint |
| `tests/test_sync_indexes.py` | Offline regression tests |
| `state/indexes.json` | Generated index fingerprints keyed by source URL |
| `archive/indexes/` | Versioned public XML indexes, namespaced by SHA-256 of the repository base URL |
| `.github/workflows/daily.yml` | Schedule, tests, publication of state and status artifact |

Local tests: `python3 -m unittest discover -s tests -v`.

Manual run: Actions → Daily INTERLIS index sync → Run workflow. Or use `gh workflow run daily.yml` in this repository. The run summary/log and index-sync-report artifact contain failures and statuses. Inspect persistent failures with the upstream operator or Solothurn Repo Checker before changing the inventory. For permanent source changes, update the configuration in a reviewed commit. To pause requests, disable the workflow in Actions. Do not increase concurrency or retry frequency without evidence.

## References

- [TEKSI Wastewater issue #1289](https://github.com/teksi/wastewater/issues/1289)
- [Availability experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49572914520)
- [HTTP cache experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49574718601)
- [INTERLIS repository documentation](https://geostandards-ch.github.io/doc_ilirepo/)
- [INTERLIS compiler](https://www.interlis.ch/en/downloads/ili2c)
- [Solothurn Repo Checker](https://geo.so.ch/repochecker)
- [KGK Action 42](https://www.kgk-cgc.ch/application/files/1617/7635/3423/Aktionsplan2026_2027_DE.pdf)
- [FSDI terms of use](https://www.geo.admin.ch/en/general-terms-of-use-fsdi)

## Upstream repository URLs (35)

The initial source inventory is based on the repository URLs observed in the TEKSI Wastewater CI log. Inclusion does not imply an official affiliation or redistribution permission. The machine-readable inventory is in [`config/sources.json`](config/sources.json).

All third-party material remains subject to its original rights and terms. If you believe any archived material infringes your rights or should not be redistributed, please [contact the maintainer](https://github.com/Johnny-Kao/interlis-model-cache/issues/new) with the source URL and relevant details so it can be reviewed and, where appropriate, removed. This notice does not replace the applicable license or grant redistribution rights.

<details>
<summary>View all 35 upstream repository URLs</summary>

1. <http://models.geo.admin.ch/>
2. <http://models.geo.kgk-cgc.ch/>
3. <http://models.geo.zh.ch/>
4. <http://models.ilitools.ch/>
5. <http://models.interlis.ch/>
6. <https://405.sia.ch/models/>
7. <https://data.geo.so.ch/>
8. <https://evd.vd.ch/geo/>
9. <https://geo.so.ch/datahub/>
10. <https://geo.so.ch/models/>
11. <https://geo.so.ch/usabilityhub/>
12. <https://models.geo.admin.ch/>
13. <https://models.geo.ag.ch/>
14. <https://models.geo.ai.ch/>
15. <https://models.geo.ar.ch/>
16. <https://models.geo.be.ch/>
17. <https://models.geo.bl.ch/>
18. <https://models.geo.bs.ch/>
19. <https://models.geo.gl.ch/>
20. <https://models.geo.gr.ch/>
21. <https://models.geo.kgk-cgc.ch/>
22. <https://models.geo.llv.li/>
23. <https://models.geo.lu.ch/>
24. <https://models.geo.sg.ch/>
25. <https://models.geo.sh.ch/>
26. <https://models.geo.sz.ch/>
27. <https://models.geo.tg.ch/>
28. <https://models.geo.ti.ch/>
29. <https://models.geo.vs.ch/>
30. <https://models.geo.zg.ch/>
31. <https://models.gis-daten.ch/nw-ow/>
32. <https://models.interlis.ch/>
33. <https://models.kgk-cgc.ch/>
34. <https://models.lisag.ch/ur/>
35. <https://vsa.ch/models/>

</details>
