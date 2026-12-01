# HélioSud Data Lake Metadata Catalog (Task 3.6)
- **Last Synced (UTC):** `2026-12-01T10:50:42Z`

## Inverter Telemetry (Raw) (`ds_telemetry_raw`)
- **Zone / Prefix:** `s3://raw/telemetry/`
- **Source:** SolarTech & Voltaris Inverter Stream (Redpanda)
- **Data Owner:** Grid Operations & Predictive Maintenance Lead
- **Ingestion Mode:** Real-time / micro-batch
- **Sensitivity:** Internal / Operational
- **Description:** Unmodified JSON telemetry payloads from solar inverters (power, DC voltage, temperature, status/faults).
- **Key Columns:**
  - `device_id / inverter.id`: Inverter identifier (e.g., SITE-01-INV-001)
  - `ts / time`: UTC ISO-8601 (SolarTech) or local time (Voltaris)
  - `p_ac_w / power_kw`: AC active power in W (SolarTech) or kW (Voltaris)
  - `status_code / fault`: Vendor status or fault code (null/0 = normal)
- **Live Objects in Bucket:** 13

## Inverter Telemetry (Harmonized Staging) (`ds_telemetry_staging`)
- **Zone / Prefix:** `s3://staging/telemetry/`
- **Source:** scripts/transform_raw_to_staging.py
- **Data Owner:** Data Engineering Team
- **Ingestion Mode:** Scheduled / micro-batch transformation
- **Sensitivity:** Internal / Operational
- **Description:** Deduplicated, UTC-normalized Parquet dataset with unified power_w, dc_voltage_v, temperature_c, and status.
- **Key Columns:**
  - `timestamp_utc`: Normalized UTC ISO-8601 timestamp
  - `power_w`: Unified AC active power in Watts (>= 0)
  - `dc_voltage_v`: DC input voltage in Volts
  - `temperature_c`: Inverter temperature in Celsius
  - `status`: OK or FAULT_<code>
- **Live Objects in Bucket:** 1

## Inverter Telemetry Hourly Curated (`ds_telemetry_curated_hourly`)
- **Zone / Prefix:** `s3://curated/telemetry_hourly/`
- **Source:** scripts/transform_staging_to_curated.py
- **Data Owner:** Analytics & Energy Forecasting Lead
- **Ingestion Mode:** Hourly/batch aggregation
- **Sensitivity:** Internal / Analytics
- **Description:** Hourly per-device and per-vendor power, voltage, temperature, fault count, and estimated energy (kWh).
- **Key Columns:**
  - `hour_utc`: UTC hour bucket
  - `avg_power_w / max_power_w`: Mean and peak active power in Watts
  - `estimated_energy_kwh`: Estimated energy output in kilowatt-hours
  - `fault_readings_count`: Count of non-OK readings in the hour
- **Live Objects in Bucket:** 1

## Smart Meter Load Curves (30-min) (`ds_household_load_curves`)
- **Zone / Prefix:** `s3://raw/load_curves/`
- **Source:** Household Smart Meters (CSV)
- **Data Owner:** Customer Energy & GDPR Compliance Officer
- **Ingestion Mode:** Daily batch
- **Sensitivity:** Personal Data / GDPR (Sensitive usage habits)
- **Description:** 30-minute household consumption and self-production curves across 12,000 installations.
- **Key Columns:**
  - `meter_id / household_id`: Pseudonymized/linked household meter key
  - `timestamp`: 30-minute interval timestamp
  - `consumption_wh / production_wh`: Energy consumption and production in Wh

## Household Contracts & PII (`ds_household_contracts`)
- **Zone / Prefix:** `s3://raw/contracts/`
- **Source:** CRM / Contract Management (CSV)
- **Data Owner:** Customer Operations & Data Protection Officer (DPO)
- **Ingestion Mode:** Daily batch / delta
- **Sensitivity:** Restricted PII / GDPR
- **Description:** Household contract metadata and subscriber details; strictly restricted by RBAC.
- **Key Columns:**
  - `contract_id`: Unique contract identifier
  - `client_id`: Subscriber identifier (restricted access)
  - `site_type`: Self-consumption installation metadata
