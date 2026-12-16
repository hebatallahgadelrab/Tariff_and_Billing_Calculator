"""Billing calculator - entry point."""
import argparse
from src.app import invoices, single_invoice, summary, highest, each


def main():
    parser = argparse.ArgumentParser(description="Tariff and billing calculator")

    subparsers = parser.add_subparsers(dest="command", required=True)

    id_parser = subparsers.add_parser("id", help="Save an invoice for a requested ID")
    id_parser.add_argument("id", type=str, help="Invoice ID")
    id_parser.set_defaults(func=single_invoice)

    summary_parser = subparsers.add_parser("summary", help="Show summary for past month traffic")
    summary_parser.set_defaults(func=summary)

    all_parser = subparsers.add_parser("all", help="Save all invoices in a JSON file")
    all_parser.set_defaults(func=invoices)

    each_parser = subparsers.add_parser("each", help="Save each invoice seperately in a JSON file")
    each_parser.set_defaults(func=each)

    highest_parser = subparsers.add_parser("high", help="Shows highest x bills. (please, enter x)")
    highest_parser.add_argument("high", type=int, nargs="?", default=5, help="how many")
    highest_parser.set_defaults(func=highest)

    args = parser.parse_args()

    args.func(args)

if __name__ == "__main__":
    main()
