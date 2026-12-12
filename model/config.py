from dataclasses import dataclass, field
from pathlib import Path
import os
import torch


@dataclass(frozen=True)
class PipelineConfig:
    project_root: Path = field(default_factory=lambda: Path(__file__).resolve().parents[1])
    input_root: Path = field(default_factory=lambda: Path(os.getenv("BREATHESAFE_DATA_ROOT", "dataset")))
    output_root: Path = field(default_factory=lambda: Path(os.getenv("BREATHESAFE_MODEL_OUTPUT", "results/model")))
    seeds: tuple[int, ...] = (42, 84, 156)
    lookback: int = 24
    sequence_limit: int = 300_000
    batch_size: int = 256
    epochs: int = 10
    learning_rate: float = 1e-3
    device: str = field(default_factory=lambda: "cuda" if torch.cuda.is_available() else "cpu")

    def resolve(self) -> "PipelineConfig":
        return PipelineConfig(
            project_root=self.project_root,
            input_root=(self.project_root / self.input_root).resolve() if not self.input_root.is_absolute() else self.input_root,
            output_root=(self.project_root / self.output_root).resolve() if not self.output_root.is_absolute() else self.output_root,
            seeds=self.seeds, lookback=self.lookback, sequence_limit=self.sequence_limit,
            batch_size=self.batch_size, epochs=self.epochs, learning_rate=self.learning_rate,
            device=self.device,
        )

    @property
    def dataset_dirs(self) -> dict[str, Path]:
        root = self.input_root
        return {
            "bangladesh_aqi": root / "AirQualityIndexofBangladeshDataset",
            "cams_test": root / "CAMS-BD-test",
            "dhaka_weather_daily": root / "DhakaAirQualityWeatherDaily(2016-2026)",
            "dhaka_hourly": root / "DhakaHourlyAirQuality(2016-2022)",
            "bangladesh_hourly_aqi": root / "HourlyAirQualityIndex(AQI)ofBangladesh",
            "dhaka_open_meteo": root / "dhaka-bd-1185241",
        }

    @property
    def training_datasets(self) -> dict[str, Path]:
        return {name: path for name, path in self.dataset_dirs.items() if name != "cams_test"}

    @property
    def test_dataset(self) -> Path:
        return self.dataset_dirs["cams_test"]

    def ensure_output_dirs(self) -> None:
        for name in ("clean_training_tables", "baseline_models", "all_models", "multi_seed_results", "production_model", "cams_unseen_test", "reports"):
            (self.output_root / name).mkdir(parents=True, exist_ok=True)
