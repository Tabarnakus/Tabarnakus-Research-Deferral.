"""Replay the frozen experiments without a Git checkout or external dependencies."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    for name, entry in manifest["files"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != entry["sha256"]:
            raise SystemExit(f"Checksum mismatch: {name}")

    import benchmark
    import benchmark_v03

    for version, run, inputs in [("v02", benchmark.run, benchmark.INPUTS),
                                 ("v03", benchmark_v03.run, benchmark_v03.INPUTS)]:
        # The source harnesses use Git only for cleanliness and generator identity.
        # Cleanliness above is checked against the packaged bytes instead.
        def provenance(*args):
            if args == ("status", "--porcelain", "--", *inputs):
                return ""
            if args == ("log", "-1", "--format=%H", "--", *inputs):
                return manifest["generator_revisions"][version]
            raise ValueError(f"Unexpected repository dependency: {args}")

        with patch.object(benchmark, "git", provenance):
            result = run()
        archive = json.loads((ROOT / version / "result.json").read_text(encoding="utf-8"))
        if result != archive:
            raise SystemExit(f"{version}: full archive mismatch")
        print(version, "full archive matched")
        print(json.dumps(result["counts"], indent=2))
        print(json.dumps(result["matched_errors"], indent=2))


if __name__ == "__main__":
    main()
