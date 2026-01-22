# Apollo Filters – Engineer Presence & Regional Analysis

## Overview

This project analyzes **engineering presence by geography** for a list of companies using the **Apollo API**.

Given a CSV of company domains, the pipeline:
- identifies engineering-related employees using configurable job title filters
- segments them by geographic regions (UK, US, Europe, Middle East, SEA / Rest of World)
- outputs **estimated people counts per region** into a CSV file

The project is designed to be:
- **configuration-driven** (YAML, not hardcoded logic)
- **robust** against real-world data issues (CSV encodings, API slowness)
- **extensible** for future integrations (Cognism, CRM, enrichment)

---

## How It Works (High Level)

1. Load company domains from a CSV file  
2. Load job title and region filters from `filters.yaml`  
3. Query Apollo People Search for each domain  
4. Count engineers by region using Apollo’s `total_entries`  
5. Derive an `other_locations` bucket  
6. Save results to an output CSV  

> ⚠️ All counts are **estimates**, consistent with Apollo UI behavior.

---

```text
Apollo_filters/
├── main.py                 # Main pipeline entry point
├── config_loader.py        # YAML config loading & validation
│
├── config/
│   ├── auth.yaml           # Apollo auth config (no secrets)
│   └── filters.yaml        # Job titles & region definitions
│
├── apollo_client/
│   └── client.py           # Apollo API wrapper
│
├── utils/
│   └── csv_loader.py       # Robust CSV domain loader
│
├── tests/
│   └── run_tests.py        # Experiments / integration tests
│
└── README.md

