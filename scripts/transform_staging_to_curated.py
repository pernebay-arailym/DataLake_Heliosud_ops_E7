import io
import boto3
from botocore.config import Config
import pandas as pd

S3_ENDPOINT = 'http://localhost:8333'
STAGING_BUCKET = 'staging'
CURATED_BUCKET = 'curated'


def get_s3_client():
    return boto3.client(
        's3',
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id='any',
        aws_secret_access_key='any',
        config=Config(s3={'addressing_style': 'path'}),
        region_name='us-east-1',
    )


def main():
    s3 = get_s3_client()
    print("--- Reading staging Parquet files from SeaweedFS ---")

    response = s3.list_objects_v2(Bucket=STAGING_BUCKET, Prefix='telemetry/')
    objects = [o for o in response.get('Contents', []) if o['Key'].endswith('.parquet')]

    if not objects:
        print("[ERROR] No Parquet files found in staging/telemetry/. Run Task 3.6 first.")
        return

    frames = []
    for obj in objects:
        body = s3.get_object(Bucket=STAGING_BUCKET, Key=obj['Key'])['Body'].read()
        frames.append(pd.read_parquet(io.BytesIO(body), engine='pyarrow'))

    df = pd.concat(frames, ignore_index=True)
    df['ts_utc'] = pd.to_datetime(df['timestamp_utc'], utc=True)
    df['hour_utc'] = df['ts_utc'].dt.floor('h')
    df['is_fault'] = (df['status'] != 'OK').astype(int)

    # Aggregate to hourly metrics per device and vendor
    curated_df = (
        df.groupby(['device_id', 'vendor', 'hour_utc'], as_index=False)
        .agg(
            readings_count=('power_w', 'count'),
            avg_power_w=('power_w', 'mean'),
            max_power_w=('power_w', 'max'),
            avg_dc_voltage_v=('dc_voltage_v', 'mean'),
            avg_temperature_c=('temperature_c', 'mean'),
            max_temperature_c=('temperature_c', 'max'),
            fault_readings_count=('is_fault', 'sum'),
        )
    )

    # Approximate kWh assuming 1-minute cadence per reading (readings_count / 60 hours)
    curated_df['estimated_energy_kwh'] = (curated_df['avg_power_w'] * (curated_df['readings_count'] / 60.0)) / 1000.0
    curated_df['hour_utc'] = curated_df['hour_utc'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')

    print(f"[INFO] Aggregated {len(df)} staging rows into {len(curated_df)} curated hourly rows.")
    print("\n--- Sample Curated Hourly Telemetry ---")
    print(curated_df.head(10).to_string(index=False))

    curated_df['date_part'] = pd.to_datetime(curated_df['hour_utc']).dt.strftime('year=%Y/month=%m/day=%d')

    for date_part, group_df in curated_df.groupby('date_part'):
        out_df = group_df.drop(columns=['date_part'])
        buf = io.BytesIO()
        out_df.to_parquet(buf, index=False, engine='pyarrow')

        curated_key = f"telemetry_hourly/{date_part}/telemetry_hourly.parquet"
        s3.put_object(Bucket=CURATED_BUCKET, Key=curated_key, Body=buf.getvalue())
        print(f"\n[SUCCESS] Saved curated Parquet dataset to s3://{CURATED_BUCKET}/{curated_key}")


if __name__ == '__main__':
    main()