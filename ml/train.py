import argparse
import json

from ml.training import train_model


def main():
    parser = argparse.ArgumentParser(
        description="Train population mortality models from a HMD life-table CSV."
    )
    parser.add_argument("--input", required=True, help="Path to normalized HMD CSV")
    parser.add_argument(
        "--output",
        default="ml/models/hmd_lifetables.joblib",
        help="Path for the trained model artifact",
    )
    args = parser.parse_args()
    metadata = train_model(args.input, args.output)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
