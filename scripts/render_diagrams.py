"""Render PlantUML diagrams locally using an explicitly supplied Java 17+ and jar."""

import argparse
from pathlib import Path
import subprocess


def main() -> None:
    """Fail on PlantUML syntax errors; keep PNGs beside their reproducible source."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--jar", required=True, type=Path)
    parser.add_argument("--java", default="java")
    args = parser.parse_args()
    sources = sorted((Path(__file__).resolve().parents[1] / "docs/diagrams").glob("*.puml"))
    subprocess.run(
        [
            args.java,
            "-Djava.awt.headless=true",
            "-DPLANTUML_LIMIT_SIZE=20000",
            "-jar",
            str(args.jar.resolve()),
            "-failfast2",
            "-tpng",
            *map(str, sources),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
