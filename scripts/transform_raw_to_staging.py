import json
import io
from datetime import datetime, timezone
import boto3
from botocore.config import Config
import pandas as pd

# Configuration
S3_ENDPOINT = 'http://localhost:8333'
RAW_BUCKET = 'raw'
STAGING_BUCKET = 'staging'

def get_s3_client():
    return boto3.client(
        's3',
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id='any',
        aws_secret_access_key='any',
        config=Config(s3={'addressing_style': 'path'}),
        region_name='us-east-1'
    )

def normalize_record(payload: dict) -> dict | None:
    """Harmonizes SolarTech and Voltaris JSON payloads into a unified schema."""
    try:
        # Case 1: SolarTech schema
        if 'device_id' in payload:
            dt = datetime.fromisoformat(payload['ts'].replace('Z', '+00:00')).astimezone(timezone.utc)
            status_raw = str(payload.get('status_code', 'OK')).upper()
            return {
                'device_id': str(payload['device_id']),
                'vendor': 'solartech',
                'timestamp_utc': dt.isoformat(),
                'power_w': float(payload['p_ac_w']),
                'dc_voltage_v': float(payload['v_dc']),
                'temperature_c': float(payload['temp_c']),
                'status': 'OK' if status_raw in ('OK', '0', 'NORMAL') else f"FAULT_{status_raw}"
            }

        # Case 2: Voltaris schema
        elif 'inverter' in payload:
            dt = datetime.fromisoformat(payload['time']).astimezone(timezone.utc)
            raw_fault = payload.get('fault')
            fault_code = 0 if raw_fault is None else int(raw_fault)
            return {
                'device_id': str(payload['inverter']['id']),
                'vendor': 'voltaris',
                'timestamp_utc': dt.isoformat(),
                'power_w': float(payload['power_kw']) * 1000.0,  # Convert kW to W
                'dc_voltage_v': float(payload['dc_voltage_v']),
                'temperature_c': float(payload['temperature']),
                'status': 'OK' if fault_code == 0 else f"FAULT_{fault_code}"
            }
    except Exception as e:
        print(f"[WARN] Rejected malformed record: {e}")
        return None
    return None

def main():
    s3 = get_s3_client()
    print("--- Reading raw telemetry files from SeaweedFS ---")

    response = s3.list_objects_v2(Bucket=RAW_BUCKET, Prefix='telemetry/')
    objects = response.get('Contents', [])

    if not objects:
        print("[ERROR] No files found in raw/telemetry/. Run Task 3.5 first.")
        return

    normalized_rows = []
    for obj in objects:
        key = obj['Key']
        if not key.endswith('.json'):
            continue
        file_obj = s3.get_object(Bucket=RAW_BUCKET, Key=key)
        payload = json.loads(file_obj['Body'].read().decode('utf-8'))
        clean_row = normalize_record(payload)
        if clean_row:
            normalized_rows.append(clean_row)

    df = pd.DataFrame(normalized_rows)
    initial_count = len(df)

    # Data Quality & Deduplication
    df = df.dropna(subset=['device_id', 'timestamp_utc', 'power_w', 'dc_voltage_v'])
    df = df[df['power_w'] >= 0]
    df = df.drop_duplicates(subset=['device_id', 'timestamp_utc'])
    final_count = len(df)

    print(f"[INFO] Processed {initial_count} raw records -> {final_count} clean, deduplicated records.")
    print("\n--- Sample Unified Staging Schema ---")
    print(df.head(6).to_string(index=False))

    # Write as Parquet into staging/ partitioned by date
    df['date_part'] = pd.to_datetime(df['timestamp_utc']).dt.strftime('year=%Y/month=%m/day=%d')

    for date_partition, group_df in df.groupby('date_part'):
        out_df = group_df.drop(columns=['date_part'])
        parquet_buffer = io.BytesIO()
        out_df.to_parquet(parquet_buffer, index=False, engine='pyarrow')

        staging_key = f"telemetry/{date_partition}/telemetry_clean.parquet"
        s3.put_object(
            Bucket=STAGING_BUCKET,
            Key=staging_key,
            Body=parquet_buffer.getvalue()
        )
        print(f"\n[SUCCESS] Saved harmonized Parquet dataset to s3://{STAGING_BUCKET}/{staging_key}")

if __name__ == '__main__':
    main()