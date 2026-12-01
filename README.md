# HélioSud Data Lake — E7 Operations & Governance

Data lake architecture, ingestion pipelines, data catalog, monitoring/alerting, GDPR compliance, and access governance built for the **HélioSud** solar energy project (RNCP E7 certification deliverable)[cite: 2].

## Architecture Overview & Decision Rationale

The data lake runs in Docker on a single-host setup and follows a 4-zone Medallion layout with Hive-style partitioning (`year=YYYY/month=MM/day=DD/`) to balance throughput, low overhead, and governance[cite: 2]:

* **Storage (`SeaweedFS` S3 on `localhost:8333` & `localhost:8888`):** Chosen over HDFS and MinIO because HDFS carries a heavy Java daemon footprint unsuitable for a single host, whereas SeaweedFS offers native S3 API compatibility, low memory overhead, and strong handling of both small files and binary blobs (such as intervention PDFs and thermal JPEG imagery).
* **Streaming Broker (`Redpanda` on `localhost:9092`):** Chosen over RabbitMQ and JVM-heavy Kafka clusters because Redpanda provides a Kafka-compatible commit log with replayable streams and zero JVM overhead, making it ideal for buffering high-frequency SolarTech and Voltaris inverter telemetry before micro-batching to object storage.
* **Processing & Automation (`Python 3.11`):** Chosen with `boto3`, `kafka-python-ng`, `pandas`, and `pyarrow` to keep pipelines lightweight, reproducible, and easy to run without heavy cluster overhead—migrating to `kafka-python-ng` to resolve Python 3.11 compatibility issues with legacy `kafka-python`.
* **Data Catalog (`catalog_manager.py` → `catalog/` & `docs/data_catalog.md`):** Chosen over heavy external catalog platforms (such as Apache Atlas or DataHub) to keep metadata synchronized directly with S3 buckets, schemas, owners, and sensitivity tags in a lightweight, version-controlled format suited to local operations.

### Data Zones & Lifecycle

* **`raw/`**: Immutable landing zone storing unmodified raw payloads (inverter JSON streams, CSVs, PDFs, JPEGs) as the single source of truth for replay and auditing.
* **`staging/`**: Schema-harmonized and deduplicated Parquet datasets (`power_w` normalized to watts, UTC ISO-8601 timestamps, and null-safe handling where `"fault": null` maps to `0`).
* **`curated/`**: Aggregated analytics datasets (`avg_power_w`, `max_power_w`, `estimated_energy_kwh`, `fault_readings_count`) in Parquet for forecasting and maintenance.
* **`archive/`**: Cold storage and retention governance (`docs/data_lifecycle.md`: 13 months for inverter telemetry and weather, 6 months for household load curves, 3 years for intervention reports, contract duration for household contracts, and versioned replacement for reference data).

## Project Structure

```text
DataLake_Heliosud_ops_E7/
├── catalog/
├── data/
├── demos/
│   └── 15_monitoring_outage_alert_demo.mov
├── docker/
├── docs/
│   ├── data_catalog_files/
│   ├── access_governance.md
│   ├── architecture_and_analysis.md
│   ├── data_catalog.md
│   ├── data_lifecycle.md
│   ├── Livrable E7 - PERNEBAY - Architecture, Implémentation et Gouvernance du Data Lake HélioSud.pdf
│   └── rgpd_compliance.md
├── generation/
│   ├── referentiel.py
│   └── simulateur_onduleurs.py
├── LIVRABLE_E7/
├── logs/
│   └── alerts.log
├── monitoring/
├── screenshots/
├── scripts/
│   ├── catalog_manager.py
│   ├── consume_telemetry_to_raw.py
│   ├── init_storage.py
│   ├── monitor_and_alert.py
│   ├── transform_raw_to_staging.py
│   └── transform_staging_to_curated.py
├── .gitignore
└── README.md
```
[cite: 2]

## Setup & Execution

1. **Start infrastructure containers & initialize S3 buckets:**
   ```bash
   docker compose -f docker/docker-compose.yml up -d
   docker ps
   python scripts/init_storage.py
   ```

2. **Generate & ingest streaming telemetry (`Redpanda` → `raw`):**
   ```bash
   python generation/simulateur_onduleurs.py
   python scripts/consume_telemetry_to_raw.py
   ```

3. **Transform & aggregate data (`raw` → `staging` → `curated`):**
   ```bash
   python scripts/transform_raw_to_staging.py
   python scripts/transform_staging_to_curated.py
   ```

4. **Sync the data catalog:**
   ```bash
   python scripts/catalog_manager.py
   ```

5. **Run hardware & service health checks:**
   ```bash
   python scripts/monitor_and_alert.py
   ```

## Governance, GDPR & Demo Evidence

* **Architecture & Final Report:** See `docs/architecture_and_analysis.md` and `docs/Livrable E7 - PERNEBAY - Architecture, Implémentation et Gouvernance du Data Lake HélioSud.pdf`[cite: 2].
* **GDPR & Retention:** See `docs/rgpd_compliance.md` and `docs/data_lifecycle.md` for personal data register entries (`load_curves` and `contracts`), sorting/minimization cadence, and deletion rules[cite: 2].
* **Access Control (RBAC):** See `docs/access_governance.md` for group-based permissions (`data_engineers`, `data_analysts_ml`, `grid_ops_maintenance`, `dpo_compliance`, `storage_admins`), least privilege, and update procedures[cite: 2].
* **Outage & Alert Demo:** Stopping `heliosud-redpanda` triggers an alert logged to `logs/alerts.log` (captured in `screenshots/` and `demos/15_monitoring_outage_alert_demo.mov`)[cite: 2].