from __future__ import annotations

import argparse
import os
from datetime import timezone
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import pyarrow.parquet as pq


REQUIRED = ["timestamp", "city", "latitude", "longitude", "pm25", "aqi", "pm10", "source_dataset"]


def clean_batch(batch: pd.DataFrame) -> pd.DataFrame:
    frame = batch[REQUIRED].copy()
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True)
    for column in ["latitude", "longitude", "pm25", "aqi", "pm10"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["city"] = frame["city"].fillna("Bangladesh").astype(str).str.strip()
    frame["source_dataset"] = frame["source_dataset"].fillna("hourly_training").astype(str).str.slice(0, 80)
    frame = frame.dropna(subset=["timestamp", "latitude", "longitude", "pm25", "aqi"])
    frame = frame[(frame.latitude.between(20.3, 26.7)) & (frame.longitude.between(88.0, 92.8))]
    return frame.drop_duplicates(["timestamp", "latitude", "longitude", "source_dataset"])


def import_file(path: Path, dsn: str, batch_size: int) -> tuple[int, int]:
    parquet = pq.ParquetFile(path)
    connection = psycopg2.connect(dsn)
    connection.autocommit = False
    locations: dict[tuple[float, float], tuple[str, str, float, float]] = {}
    batches: list[pd.DataFrame] = []
    for raw in parquet.iter_batches(batch_size=batch_size, columns=REQUIRED):
        frame = clean_batch(raw.to_pandas())
        if frame.empty:
            continue
        batches.append(frame)
        for row in frame[["city", "latitude", "longitude"]].itertuples(index=False):
            key = (round(float(row.latitude), 5), round(float(row.longitude), 5))
            locations[key] = (f"Historical · {row.city} · {key[0]:.5f},{key[1]:.5f}", str(row.city)[:80], key[0], key[1])

    with connection.cursor() as cursor:
        execute_values(cursor, """
            INSERT INTO locations (name, city, latitude, longitude)
            VALUES %s ON CONFLICT (name) DO NOTHING
        """, list(locations.values()))
        cursor.execute("SELECT id, name, latitude, longitude FROM locations WHERE name LIKE 'Historical · %'")
        location_ids = {(round(float(row[2]), 5), round(float(row[3]), 5)): row[0] for row in cursor.fetchall()}
        inserted = 0
        for frame in batches:
            values = []
            for row in frame.itertuples(index=False):
                key = (round(float(row.latitude), 5), round(float(row.longitude), 5))
                location_id = location_ids.get(key)
                if location_id is None:
                    continue
                observed = row.timestamp.to_pydatetime().astimezone(timezone.utc)
                values.append((location_id, observed, float(row.aqi), float(row.pm25), float(row.pm10) if pd.notna(row.pm10) else None, str(row.source_dataset)[:80]))
            if values:
                execute_values(cursor, """
                    INSERT INTO historical_aqi_readings (location_id, observed_at, aqi, pm25, pm10, source)
                    VALUES %s ON CONFLICT (location_id, observed_at, source) DO UPDATE SET aqi=EXCLUDED.aqi, pm25=EXCLUDED.pm25, pm10=EXCLUDED.pm10
                """, values, page_size=5000)
                inserted += len(values)
        connection.commit()
    connection.close()
    return inserted, len(locations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="results/breathesafe_outputs/clean_training_tables/hourly_training.parquet")
    parser.add_argument("--dsn", default=os.getenv("HISTORICAL_IMPORT_DSN", "postgresql://breathesafe:change-me@localhost:55432/breathesafe"))
    parser.add_argument("--batch-size", type=int, default=50000)
    args = parser.parse_args()
    inserted, locations = import_file(Path(args.file), args.dsn, args.batch_size)
    print(f"Imported {inserted} historical readings across {locations} locations")
