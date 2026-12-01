import io
import json
from datetime import datetime, timezone
import boto3
from botocore.config import Config
import pandas as pd

S3_ENDPOINT = "http://localhost:8333"
BUCKETS = ["raw", "staging", "curated", "archive"]
CATALOG_JSON = "catalog/heliosud_catalog.json"
CATALOG_MD = "docs/data_catalog.md"


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id="any",
        aws_secret_access_key="any",
        config=Config(s3={"addressing_style": "path"}),
        region_name="us-east-1",
    )


def inspect_bucket_assets(s3):
    assets = {}
    for bucket in BUCKETS:
        try:
            resp = s3.list_objects_v2(Bucket=bucket)
            objs = resp.get("Contents", [])
        except Exception as exc:
            assets[bucket] = {"status": "unreachable", "error": str(exc), "objects": []}
            continue

        obj_summaries = []
        sample_columns = None
        for o in objs:
            key = o["Key"]
            obj_summaries.append({"key": key, "size_bytes": o["Size"]})
            if sample_columns is None and key.endswith(".parquet"):
                body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
                df = pd.read_parquet(io.BytesIO(body), engine="pyarrow")
                sample_columns = {col: str(dtype) for col, dtype in df.dtypes.items()}

        assets[bucket] = {
            "status": "accessible",
            "object_count": len(obj_summaries),
            "sample_parquet_schema": sample_columns,
            "objects": obj_summaries,
        }
    return assets


def build_catalog():
    s3 = get_s3_client()
    bucket_state = inspect_bucket_assets(s3)
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    entries = [
        {
            "dataset_id": "ds_telemetry_raw",
            "name": "Inverter Telemetry (Raw)",
            "zone": "raw",
            "s3_prefix": "s3://raw/telemetry/",
            "source_system": "SolarTech & Voltaris Inverter Stream (Redpanda)",
            "data_owner": "Grid Operations & Predictive Maintenance Lead",
            "ingestion_mode": "Real-time / micro-batch",
            "sensitivity": "Internal / Operational",
            "description": "Unmodified JSON telemetry payloads from solar inverters (power, DC voltage, temperature, status/faults).",
            "key_columns": {
                "device_id / inverter.id": "Inverter identifier (e.g., SITE-01-INV-001)",
                "ts / time": "UTC ISO-8601 (SolarTech) or local time (Voltaris)",
                "p_ac_w / power_kw": "AC active power in W (SolarTech) or kW (Voltaris)",
                "status_code / fault": "Vendor status or fault code (null/0 = normal)",
            },
            "storage_metrics": bucket_state.get("raw", {}),
        },
        {
            "dataset_id": "ds_telemetry_staging",
            "name": "Inverter Telemetry (Harmonized Staging)",
            "zone": "staging",
            "s3_prefix": "s3://staging/telemetry/",
            "source_system": "scripts/transform_raw_to_staging.py",
            "data_owner": "Data Engineering Team",
            "ingestion_mode": "Scheduled / micro-batch transformation",
            "sensitivity": "Internal / Operational",
            "description": "Deduplicated, UTC-normalized Parquet dataset with unified power_w, dc_voltage_v, temperature_c, and status.",
            "key_columns": {
                "timestamp_utc": "Normalized UTC ISO-8601 timestamp",
                "power_w": "Unified AC active power in Watts (>= 0)",
                "dc_voltage_v": "DC input voltage in Volts",
                "temperature_c": "Inverter temperature in Celsius",
                "status": "OK or FAULT_<code>",
            },
            "storage_metrics": bucket_state.get("staging", {}),
        },
        {
            "dataset_id": "ds_telemetry_curated_hourly",
            "name": "Inverter Telemetry Hourly Curated",
            "zone": "curated",
            "s3_prefix": "s3://curated/telemetry_hourly/",
            "source_system": "scripts/transform_staging_to_curated.py",
            "data_owner": "Analytics & Energy Forecasting Lead",
            "ingestion_mode": "Hourly/batch aggregation",
            "sensitivity": "Internal / Analytics",
            "description": "Hourly per-device and per-vendor power, voltage, temperature, fault count, and estimated energy (kWh).",
            "key_columns": {
                "hour_utc": "UTC hour bucket",
                "avg_power_w / max_power_w": "Mean and peak active power in Watts",
                "estimated_energy_kwh": "Estimated energy output in kilowatt-hours",
                "fault_readings_count": "Count of non-OK readings in the hour",
            },
            "storage_metrics": bucket_state.get("curated", {}),
        },
        {
            "dataset_id": "ds_household_load_curves",
            "name": "Smart Meter Load Curves (30-min)",
            "zone": "raw -> staging -> curated",
            "s3_prefix": "s3://raw/load_curves/",
            "source_system": "Household Smart Meters (CSV)",
            "data_owner": "Customer Energy & GDPR Compliance Officer",
            "ingestion_mode": "Daily batch",
            "sensitivity": "Personal Data / GDPR (Sensitive usage habits)",
            "description": "30-minute household consumption and self-production curves across 12,000 installations.",
            "key_columns": {
                "meter_id / household_id": "Pseudonymized/linked household meter key",
                "timestamp": "30-minute interval timestamp",
                "consumption_wh / production_wh": "Energy consumption and production in Wh",
            },
            "storage_metrics": {"note": "Retention: 6 months active horizon (GDPR)"},
        },
        {
            "dataset_id": "ds_household_contracts",
            "name": "Household Contracts & PII",
            "zone": "raw -> staging",
            "s3_prefix": "s3://raw/contracts/",
            "source_system": "CRM / Contract Management (CSV)",
            "data_owner": "Customer Operations & Data Protection Officer (DPO)",
            "ingestion_mode": "Daily batch / delta",
            "sensitivity": "Restricted PII / GDPR",
            "description": "Household contract metadata and subscriber details; strictly restricted by RBAC.",
            "key_columns": {
                "contract_id": "Unique contract identifier",
                "client_id": "Subscriber identifier (restricted access)",
                "site_type": "Self-consumption installation metadata",
            },
            "storage_metrics": {"note": "Retention: active until contract termination"},
        },
    ]

    catalog_doc = {
        "catalog_name": "HélioSud Data Lake Catalog",
        "updated_at_utc": updated_at,
        "datasets": entries,
    }

    with open(CATALOG_JSON, "w", encoding="utf-8") as f:
        json.dump(catalog_doc, f, indent=2, ensure_ascii=False)

    lines = [
        "# HélioSud Data Lake Metadata Catalog (Task 3.6)",
        f"- **Last Synced (UTC):** `{updated_at}`",
        "",
    ]
    for item in entries:
        lines.append(f"## {item['name']} (`{item['dataset_id']}`)")
        lines.append(f"- **Zone / Prefix:** `{item['s3_prefix']}`")
        lines.append(f"- **Source:** {item['source_system']}")
        lines.append(f"- **Data Owner:** {item['data_owner']}")
        lines.append(f"- **Ingestion Mode:** {item['ingestion_mode']}")
        lines.append(f"- **Sensitivity:** {item['sensitivity']}")
        lines.append(f"- **Description:** {item['description']}")
        lines.append("- **Key Columns:**")
        for col, desc in item["key_columns"].items():
            lines.append(f"  - `{col}`: {desc}")
        if "object_count" in item.get("storage_metrics", {}):
            lines.append(f"- **Live Objects in Bucket:** {item['storage_metrics']['object_count']}")
        lines.append("")

    with open(CATALOG_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[SUCCESS] Catalog updated at {CATALOG_JSON} and {CATALOG_MD}")
    for item in entries:
        cnt = item.get("storage_metrics", {}).get("object_count", "N/A (policy entry)")
        print(f" - {item['dataset_id']} | zone={item['zone']} | sensitivity={item['sensitivity']} | objects={cnt}")


if __name__ == "__main__":
    build_catalog()
