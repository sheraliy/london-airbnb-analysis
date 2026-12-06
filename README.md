# London Airbnb: Price, Distance to Tube and Borough

![dbt CI](https://github.com/sheraliy/london-airbnb-analysis/actions/workflows/dbt-ci.yml/badge.svg)

An end-to-end data pipeline (Python, PostgreSQL, dbt, BigQuery, Looker Studio) that asks:
**what drives Airbnb prices in London, distance to the nearest Tube station or the area?**

Dashboard (PDF, 4 pages): [docs/dashboard.pdf](docs/dashboard.pdf)

## Findings
- **Zone drives price more than distance.** Median price per guest (entire homes, 0-250 m
  from a Tube station): about £80 in Zone 1, £60 in Zone 2, £48 in Zone 3.
- **Within a zone, distance matters only beyond ~1 km.** Zone 1: £80 (0-250 m) to £65.7
  (1-2 km). Zone 2: £60.5 to £48.4 (2 km+). Within 500 m, differences are small and
  inconsistent in direction.
- **Borough medians** (entire homes with a listed price) range from £141.5 (Sutton) to
  £302 (Westminster); sample sizes range from 196 (Sutton) to 6,248 (Westminster).
- **Ratings barely differ between boroughs** (4.65-4.83, entire homes with 10+ reviews).
  No clear link between price and rating is visible; correlation was not computed.

## Data
- Inside Airbnb, London listings: 91,954 rows, 90 columns. Source: <https://insideairbnb.com/get-the-data/>
  (check the site's license before reuse).
- London Underground stations (272 rows, with fare zone): <https://zenodo.org/records/18313509>.

Neither file is stored in this repository.

## Pipeline
```
listings.csv.gz -> Parquet -> PostgreSQL (raw) -> dbt (bronze/silver/gold + tests) -> BigQuery -> Looker Studio
                  \_______ orchestrated by an Airflow DAG (Docker) _______/      CI: GitHub Actions (dbt build)
```
1. `ingestion/extract_to_parquet.py`: converts the source CSV to Parquet (all columns kept
   as text).
2. `ingestion/load_raw_to_postgres.py`: loads the Parquet into `raw.listings` (no type
   changes, so raw stays an exact copy of the source). The load is idempotent: it truncates
   and appends instead of dropping the table, because dbt views depend on it.
3. `ingestion/compute_station_distance.py`: nearest Tube station per listing with
   scikit-learn `BallTree` (haversine metric). 91,954 listings x 272 stations.
4. dbt: **bronze** (types, renaming), **silver** (filters, join with distance),
   **gold** (aggregates by borough, zone and distance band).
5. `gcp/load_to_bigquery.py`: loads the gold tables to BigQuery; the dashboard is built in
   Looker Studio on top of them.

**Orchestration.** `airflow/` runs the five steps above as one DAG
(`london_airbnb_pipeline`, manual trigger, one active run at a time) on Airflow in Docker.
The pipeline's Python dependencies live in a separate virtualenv inside the image, because
Airflow pins SQLAlchemy 1.x while the pipeline uses SQLAlchemy 2 and pandas 3.

**CI.** `.github/workflows/dbt-ci.yml` runs `dbt build` (models and tests) on every push
against a Postgres service container loaded with 40 synthetic rows (`ci/sample_raw.sql`,
no real Inside Airbnb data). It also checks the price filters: 35 of the 40 rows must
survive `clean_listings`. CI does not run the BigQuery step or the full dataset.

## Data quality
- 91,954 listings in source, 58,923 analysed. Dropped: 32,049 without a price, 982 priced
  above £1000 per night (outlier cap).
- dbt: 6 models, 9 tests (not null, unique, accepted values), all passing.
- The join with the distance table keeps all 58,923 rows.

## Limitations
- 34.9% of listings have no price, and the share varies by borough (17.8% to 50.7%). The
  cause was not established, so price results cover only listings that show a price.
- Distance is straight-line (haversine), not walking distance.
- Station data covers London Underground only (no Elizabeth line, Overground, DLR or rail),
  so distance to transport is overstated in areas such as Lewisham and Greenwich.
- Zone is the zone of the nearest station, a proxy for the listing's own zone.
- The scatter chart's Y axis is truncated (4.6-4.9), which visually exaggerates small
  rating differences.
- Descriptive analysis only: no confidence intervals and no causal claims.

## How to run
Put the two source files in `data/raw/listings.csv.gz` and
`data/reference/london_underground_metadata.csv` first.

**Step by step (virtualenv with the packages from `airflow/requirements-pipeline.txt`):**
```bash
docker compose up -d
python ingestion/extract_to_parquet.py
python ingestion/load_raw_to_postgres.py
python ingestion/compute_station_distance.py
cd dbt_project && dbt build && cd ..
python gcp/load_to_bigquery.py   # set PROJECT in the script to your GCP project ID
```

**With Airflow** (the project's Postgres from `docker compose up -d` must be running):
```bash
cd airflow && docker compose up -d --build
```
Open <http://localhost:8080> (local login `admin` / `admin`), unpause
`london_airbnb_pipeline` and trigger it once. The BigQuery task mounts
`~/.config/gcloud` read-only, so it needs `gcloud auth application-default login` first.
The first image build takes several minutes.

Local credentials (Postgres `airbnb`/`airbnb`, Airflow `admin`/`admin`, the Airflow secret
key) are for local development only.

## Notes
- BigQuery tables were created in the sandbox (no billing), so they expire after 60 days.
  Reload them with `python gcp/load_to_bigquery.py`; the dashboard PDF in `docs/` keeps
  the result.
- The Airflow DAG has been run end to end once successfully; it has no scheduled runs and
  no retry policy.
