"""CLI for prior-authorization appeal generation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from prior_auth.generator import PriorAuthCase, PriorAuthGenerator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate prior-auth appeal packets.")
    parser.add_argument("--input", default="samples/denial_case.json")
    parser.add_argument("--output", default="output/appeal_packet.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    case = PriorAuthCase.model_validate_json(Path(args.input).read_text(encoding="utf-8"))
    gen = PriorAuthGenerator.from_env(force_dry_run=args.dry_run)
    res = gen.process(case)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(res.model_dump_json(indent=2), encoding="utf-8")
    print(f"Generated appeal packet -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
