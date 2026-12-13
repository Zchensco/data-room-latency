---
license: cc-by-4.0
pretty_name: Data Room Latency
language:
- en
tags:
- virtual data room
- latency
- web performance
- due diligence
- M&A
- vendor statements
configs:
- config_name: signin-time
  data_files: data/signin_time.csv
- config_name: signin-measurements
  data_files: data/signin_measurements.csv
- config_name: vendor-statements
  data_files: data/vendor_statements.csv
---

# Data Room Latency dataset

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24415851.svg)](https://doi.org/10.5281/zenodo.24415851)

Archived on Zenodo: https://doi.org/10.5281/zenodo.24415851 (all versions). The Zenodo copy currently holds data version 2026.11.20; this repository holds 2026.12.06, the version on the site.

Sign-in page load times for virtual data rooms measured from six continents, plus vendor statements on access, apps, uploads, permissions, languages, support and translation, each quoted word for word with its source page and read date.

Source site: https://dataroomlatency.com/ (the method, the reading rules and the update log are published there). Version 2026.12.06.

## Files

- `data/signin_time.csv`: One row per vendor and measurement round: median sign-in page time from each of six continents, redirect hops and probe outcomes. 76 rows. Columns: basis, started_utc, vendor, redirect_hops, north_america_ms, europe_ms, asia_ms, south_america_ms, oceania_ms, africa_ms, mean_of_six_continents_ms, probes_timed, probes_blocked, probes_failed, blocked_share.
- `data/signin_measurements.csv`: Every public measurement id behind signin_time.csv, so each figure can be traced to its raw probe results. 186 rows. Columns: round, half, vendor, hop, url, measurement_id, public_url.
- `data/vendor_statements.csv`: One row per vendor and field: status, value, verbatim quote, source URL and read date. 3,570 rows. Columns: vendor, field, status, value, quote, source_url, plan_note, read.
- `data/recompute.py`: Script that recomputes signin_time.csv from the raw probe results in the release zip.
- `data/situations.json`: Buying situations and the conditions each is checked against, with the vendors whose statements meet them.
- `data/dataroomlatency-dataset-2026.12.06.zip`: Full release: the CSV files plus every raw probe result as JSON.

## How it was collected

Sign-in times come from public Globalping probes on six continents; every measurement id is listed so any figure can be rechecked, and recompute.py rebuilds the table from the raw results. Every vendor statement is a verbatim quote from a page the vendor published, stored with the address and the date it was read, and checked against the saved page text by a script before release. A blank or "not stated" entry means the pages read did not say it; it is not a finding that the product lacks it. Vendors are in alphabetical order. Nothing in the data is a score, a ranking or a recommendation.

## Licence

Creative Commons Attribution 4.0 International (CC BY 4.0). Please credit Data Room Latency and link to https://dataroomlatency.com/.

## Citation

Data Room Latency (2026). Data Room Latency dataset, version 2026.12.06. https://dataroomlatency.com/
