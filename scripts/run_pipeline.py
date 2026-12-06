"""Run from the project root with python -m scripts.run_pipeline."""

import argparse
import logging
import pandas as pd
from src.config import config
from src.acquire import download, EarthdataAccessError
from src.process import process, inspect


def run(c: dict, stage: str, source: str = "both", deep: bool = False) -> None:
    log = logging.getLogger("pipeline")
    if stage in ("download", "all"):
        for name in ("era", "imerg"):
            if source in ("both", name):
                try:
                    download(c, name)
                except EarthdataAccessError as exc:
                    if stage != "all":
                        raise
                    log.warning("%s", exc)
    if stage == "inspect":
        for record in inspect(c):
            print(record)
    if stage in ("process", "all"):
        daily = process(c)
        log.info("Daily valid counts %s", daily.count().to_dict())
    if stage in ("analyze", "train"):
        daily = pd.read_parquet(c["processed"] / "daily.parquet")
    if stage in ("analyze", "all"):
        from src.analysis import analyze

        analyze(daily, c)
    if stage in ("train", "all"):
        if "rain_mm" not in daily:
            if stage == "train":
                raise ValueError("Missing IMERG")
            log.warning("No IMERG. Rainfall verification unavailable.")
            return
        from src.models import train
        from src.analysis import diagnostics

        print(train(daily, c, deep).query("group=='all'").to_string(index=False))
        diagnostics(c)
    log.info("Run %s complete", c["key"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=["download", "inspect", "process", "analyze", "train", "all"],
        default="all",
        nargs="?",
    )
    parser.add_argument("--period", choices=["pilot", "study"], default="pilot")
    parser.add_argument("--source", choices=["era", "imerg", "both"], default="both")
    parser.add_argument("--gru", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    run(config(args.period), args.stage, args.source, args.gru)
