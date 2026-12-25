# INTERLIS Model Cache

A daily, versioned archive of INTERLIS repository data for reliable and reproducible CI.

Independent research project; not an official INTERLIS, KGK or TEKSI service.

**35 upstream URLs · Daily sync · Up to 3 retries · Last known good**

[![Daily sync](https://github.com/Johnny-Kao/interlis-model-cache/actions/workflows/daily.yml/badge.svg)](https://github.com/Johnny-Kao/interlis-model-cache/actions/workflows/daily.yml)

<!-- sync-status:start -->
**Last checked:** 2026-12-25 10:40 UTC · [Run #51771315323](https://github.com/Johnny-Kao/interlis-model-cache/actions/runs/51771315323)

| Model index sources reachable | XML indexes archived | Model sources without archive |
| ---: | ---: | ---: |
| 20/35 | 63/70 | 3 |
<!-- sync-status:end -->

## How it works

```mermaid
flowchart TD
    A[35 upstream URLs] --> B[Daily fetch and validation]
    B --> C{Result}
    C -->|Changed| D[Commit new index version]
    C -->|Unchanged| E[Skip data update]
    C -->|Failed| F[Keep last valid copy]
```

## Status

| Feature | Status |
| --- | --- |
| Daily index synchronization | Active |
| Persistent XML index archive | Active |
| SHA-256 checks and retry | Active |
| Complete validated model snapshots | Planned |

The current archive contains public XML indexes, not a complete offline `.ili` model repository.

## Repository

| Path | Purpose |
| --- | --- |
| [`archive/indexes/`](archive/indexes/) | Versioned XML indexes |
| [`config/sources.json`](config/sources.json) | Source inventory |
| [`state/indexes.json`](state/indexes.json) | Fingerprints and validators |
| [`scripts/`](scripts/) | Synchronization logic |
| [Actions](https://github.com/Johnny-Kao/interlis-model-cache/actions) | Sync runs and reports |

<details>
<summary>Technical details</summary>

- Scope: `ilimodels.xml` and `ilisite.xml` from 35 observed repository URLs; no arbitrary discovery, datasets or private endpoints. HTTP/HTTPS aliases remain separate until equivalence is confirmed.
- Schedule: 03:17 UTC daily (04:17 CET / 05:17 CEST), manual runs and relevant main-branch changes. GitHub scheduling is best effort.
- Fetch: ETag first, otherwise Last-Modified, when a verified archived copy exists. Record Cache-Control; responses marked private/no-store are fetched afresh. Archive public index versions independently of HTTP validator reuse.
- Validation: expected INTERLIS XML structure and SHA-256; reject invalid XML and DTD/entity declarations. This is not native compiler validation.
- Limits: four host groups in parallel, sequential requests within each group; 10-second socket timeout, 8 MiB per index, 25-minute job timeout. Same-host redirects only, no HTTPS downgrade.
- Retry: initial request plus up to three retries for network errors and HTTP 408/429/500/502/503/504. Exponential backoff and jitter; respect short numeric Retry-After, defer longer or dated values.
- Persistence: keep valid archived files on failure, commit only changed archive/state content; refresh the README status on every completed check. Retain per-run JSON reports for 30 days. Each archive directory uses SHA-256 of its repository base URL. Upstream failures are warnings; infrastructure and test failures fail the job.

| Report status | Meaning |
| --- | --- |
| changed | Valid index with new fingerprint |
| unchanged | HTTP 304 or identical content |
| stale | Failed check; previous fingerprint retained |
| unavailable | Failed check; no prior fingerprint |
| optional_missing | `ilisite.xml` returned 404; model index handled independently |

A retained fingerprint alone does not prove an archived copy exists; see `archive_available` in the report. Missing topology is not a missing model index, as confirmed by the [Valais diagnostic](https://github.com/Johnny-Kao/interlis-model-cache/actions/runs/49589197191) and [ili2c repository traversal](https://github.com/claeis/ili2c/blob/cbccff35fc98fdfa370e42e3bb39bb4edd70a658/src/main/java/ch/interlis/ilirepository/impl/RepositoryVisitor.java#L104-L129).

### Planned model snapshots

Resolve changed model files from index metadata, review source rights, download permitted deltas, verify declared checksums and dependencies, then validate locally with native INTERLIS tools. Publish only complete immutable snapshots; retain the previous valid version on failure. Reconcile files periodically when upstream checksums or update guarantees are insufficient. Downstream CI should pin a validated snapshot revision without live-network fallback. Keep source namespaces separate; identical hashes do not prove repository equivalence. Do not publish restricted files, including through public Actions artifacts. Full model publication is not enabled.

</details>

<details>
<summary>Maintenance</summary>

- Run manually: Actions → Daily INTERLIS index sync → Run workflow.
- CLI: `gh workflow run daily.yml`.
- Tests: `python3 -m unittest discover -s tests -v`.
- Review warnings and the index-sync-report artifact; investigate persistent failures with the upstream operator or [Solothurn Repo Checker](https://geo.so.ch/repochecker).
- Update the source configuration through reviewed commits. Disable the workflow in Actions to pause requests. Avoid increasing concurrency or retry frequency without evidence.

</details>

<details>
<summary>Research & references</summary>

| Earlier TEKSI experiments | Result |
| --- | --- |
| Metadata availability | 153/175 successful checks |
| Offline six-model fixture | 319s → 80s |
| Conditional GET | 93.2% less response-body data across 26 endpoints |

These limited experiments are not service-level guarantees. The six-model fixture covers Units, Base_LV95, SIA405_Base_Abwasser_1_LV95, SIA405_ABWASSER_2020_1_LV95, DSS_2020_1_LV95 and VSA_KEK_2020_1_LV95; it does not establish coverage of every downstream test.

- [TEKSI Wastewater issue #1289](https://github.com/teksi/wastewater/issues/1289)
- [Availability experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49572914520)
- [HTTP cache experiment](https://github.com/Johnny-Kao/teksi-wastewater-research/actions/runs/49574718601)
- [INTERLIS repository documentation](https://geostandards-ch.github.io/doc_ilirepo/)
- [INTERLIS compiler](https://www.interlis.ch/en/downloads/ili2c)
- [Solothurn Repo Checker](https://geo.so.ch/repochecker)
- [KGK Action 42](https://www.kgk-cgc.ch/application/files/1617/7635/3423/Aktionsplan2026_2027_DE.pdf)
- [FSDI terms of use](https://www.geo.admin.ch/en/general-terms-of-use-fsdi)

</details>

## Upstream sources & rights

The 35 URLs originate from the [TEKSI CI log](https://github.com/teksi/wastewater/actions/runs/48353802712/job/148481550031). Third-party material remains subject to its original rights and terms. If you believe any archived material infringes your rights, please [contact the maintainer](https://github.com/Johnny-Kao/interlis-model-cache/issues/new) with the relevant source and details for review and removal where appropriate. This notice does not grant redistribution rights.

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
