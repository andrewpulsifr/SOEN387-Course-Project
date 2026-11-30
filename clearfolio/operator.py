"""Compose operator command: inspect SCENARIO or record SCENARIO --operator NAME."""

import argparse
import json
import os
import sys

import psycopg

from clearfolio.db.operator_findings import OperatorFindingsRepository
from clearfolio.integrations.inspection import ProviderInspection
from clearfolio.services.operator_findings import OperatorFindings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Read provider evidence only")
    inspect.add_argument("scenario", type=int)
    record = commands.add_parser("record", help="Append evidence to an existing unresolved capture")
    record.add_argument("scenario", type=int)
    record.add_argument("--operator", required=True)
    record.add_argument("--follow-up", help="Required for unknown evidence; describe the next human action")
    args = parser.parse_args(argv)
    try:
        provider = ProviderInspection(os.environ.get("CLEARFOLIO_PROVIDER_URL", "http://price-provider:8001"),
                                      os.environ.get("PRICE_PROVIDER_INSPECTION_KEY", ""))
        service = OperatorFindings(OperatorFindingsRepository(os.environ.get("CLEARFOLIO_DATABASE_URL", "")),
                                   provider)
        result = (service.inspect(args.scenario) if args.command == "inspect" else
                  service.record(args.scenario, args.operator, follow_up=args.follow_up))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    except psycopg.Error:
        print("Database operation failed; check PostgreSQL before retrying the operator command", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
