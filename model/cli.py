import argparse
from .config import PipelineConfig
from .inference import predict_cams
from .pipeline import train_production_model


def main() -> None:
    parser = argparse.ArgumentParser(description="BreatheSafe Bangladesh model pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("train", help="train and export the production LightGBM artifact")
    infer = sub.add_parser("predict-cams", help="run inference on unseen CAMS CSV/Excel files")
    infer.add_argument("--artifact-dir", default=None)
    args = parser.parse_args(); config = PipelineConfig().resolve()
    if args.command == "train":
        print(train_production_model(config))
    else:
        artifact_dir = config.output_root / "production_model" if args.artifact_dir is None else __import__("pathlib").Path(args.artifact_dir)
        print(predict_cams(artifact_dir, config.test_dataset, config.output_root / "cams_unseen_test"))


if __name__ == "__main__":
    main()
