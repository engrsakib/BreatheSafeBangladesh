from pathlib import Path
import numpy as np
import pandas as pd

COMMON_COLUMNS = ["timestamp", "location_id", "station_name", "city", "latitude", "longitude", "pm25", "pm10", "co", "no2", "so2", "o3", "aqi", "aqi_pm25", "aqi_category", "temperature", "humidity", "wind_speed", "rainfall", "pressure", "source_dataset", "sensor_type", "quality_flag"]


def _missing_to_nan(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.replace([-999, "-999"], np.nan)


def load_bangladesh_excel(file_path: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    excel = pd.ExcelFile(file_path)
    for sheet_name in excel.sheet_names:
        frame = pd.read_excel(file_path, sheet_name=sheet_name)
        frame.columns = frame.columns.astype(str).str.strip()
        frame["station_name"] = sheet_name.strip()
        frames.append(frame)
    if not frames:
        raise ValueError(f"No sheets found in {file_path}")
    return pd.concat(frames, ignore_index=True)


def load_hourly_aqi(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path / "AQI Bangladesh.csv").rename(columns={"city_id": "location_id", "city_name": "city", "lat": "latitude", "lon": "longitude", "datetime": "timestamp", "pm2_5": "pm25", "carbon_monoxide": "co", "nitrogen_dioxide": "no2", "sulphur_dioxide": "so2", "ozone": "o3"})
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce")
    frame["source_dataset"] = "bangladesh_103_city_aqi"
    frame["sensor_type"] = "mixed"
    frame = _missing_to_nan(frame).dropna(subset=["timestamp", "pm25", "aqi"])
    return frame.drop_duplicates(["location_id", "timestamp"])


def load_dhaka_hourly(path: Path) -> pd.DataFrame:
    frames = []
    for file in sorted(path.glob("*.csv")):
        frame = pd.read_csv(file)
        frame["timestamp"] = pd.to_datetime(frame["Date (LT)"].astype(str) + " " + frame["Hour"].astype(str) + ":00", errors="coerce")
        frame = frame.rename(columns={"NowCast Conc.": "pm25", "Raw Conc.": "pm25_raw", "AQI": "aqi", "AQI Category": "aqi_category", "QC Name": "quality_flag"})
        frame["city"] = "Dhaka"; frame["source_dataset"] = "dhaka_hourly_2016_2022"; frame["sensor_type"] = "reference"
        keep = ["timestamp", "city", "pm25", "pm25_raw", "aqi", "aqi_category", "quality_flag", "source_dataset", "sensor_type"]
        frame = _missing_to_nan(frame[[column for column in keep if column in frame]]).dropna(subset=["timestamp", "pm25"])
        frames.append(frame)
    if not frames:
        raise FileNotFoundError(f"No hourly CSV files found in {path}")
    return pd.concat(frames, ignore_index=True).drop_duplicates(["city", "timestamp"])


def load_dhaka_daily(path: Path) -> pd.DataFrame:
    files = [path / "dhaka_reference_station_daily.csv", path / "dhaka_hyperlocal_stations_daily.csv"]
    frames = []
    for file in files:
        frame = pd.read_csv(file)
        frame["timestamp"] = pd.to_datetime(frame["date"], errors="coerce")
        frame["source_dataset"] = "dhaka_air_quality_weather_daily"
        frames.append(frame)
    result = _missing_to_nan(pd.concat(frames, ignore_index=True)).dropna(subset=["timestamp", "pm25"])
    return result.drop_duplicates(["station_name", "timestamp"])


def load_station_excel(path: Path) -> pd.DataFrame:
    frame = load_bangladesh_excel(path / "air_quality_index_dataset.xlsx").rename(columns={"Date": "date", "Time": "time", "SO2": "so2", "NO2": "no2", "NOX": "nox", "CO": "co", "O3": "o3", "PM2.5": "pm25", "PM10": "pm10", "Wind Speed": "wind_speed", "Wind Dir": "wind_direction", "Temperature": "temperature", "RH": "humidity", "Solar Rad": "solar_radiation", "BP": "pressure", "Rain": "rainfall", "V Wind Speed": "vertical_wind_speed"})
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"].astype(str), errors="coerce")
    numeric = ["so2", "no2", "nox", "co", "o3", "pm25", "pm10", "wind_speed", "wind_direction", "temperature", "humidity", "solar_radiation", "pressure", "rainfall", "vertical_wind_speed"]
    for column in numeric:
        if column in frame:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = _missing_to_nan(frame)
    frame["source_dataset"] = "bangladesh_station_excel"; frame["sensor_type"] = "monitoring_station"
    frame = frame.dropna(subset=["timestamp"]).dropna(subset=["pm25", "pm10"], how="all")
    return frame.drop_duplicates(["station_name", "timestamp"])


def select_common_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    for column in COMMON_COLUMNS:
        if column not in result:
            result[column] = np.nan
    return result[COMMON_COLUMNS]


def load_training_frames(config) -> dict[str, pd.DataFrame]:
    paths = config.training_datasets
    return {"main_aqi": load_hourly_aqi(paths["bangladesh_hourly_aqi"]), "dhaka_hourly": load_dhaka_hourly(paths["dhaka_hourly"]), "dhaka_daily": load_dhaka_daily(paths["dhaka_weather_daily"]), "station_excel": load_station_excel(paths["bangladesh_aqi"])}


def merge_training_frames(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    result = pd.concat([select_common_columns(frame) for frame in frames.values()], ignore_index=True)
    return result.sort_values("timestamp").reset_index(drop=True)


def build_training_tables(frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    hourly = pd.concat([select_common_columns(frames["main_aqi"]), select_common_columns(frames["dhaka_hourly"]), select_common_columns(frames["station_excel"])], ignore_index=True)
    hourly = hourly.sort_values("timestamp").reset_index(drop=True)
    daily = select_common_columns(frames["dhaka_daily"]).sort_values("timestamp").reset_index(drop=True)
    return hourly, daily
