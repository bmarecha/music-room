import csv
import sys


def Read_total(stats_path: str) -> dict:
    with open(stats_path) as stats:
        for row in csv.DictReader(stats):
            if row["Name"] == "Aggregated":
                return row
    return {}


def Format_line(users: str, row: dict) -> str:
    return "| {} | {:.1f} | {} | {} | {} | {} / {} |".format(
        users,
        float(row["Requests/s"]),
        row["Median Response Time"],
        row["95%"],
        row["99%"],
        row["Failure Count"],
        row["Request Count"],
    )


def main() -> None:
    users, stats_path = sys.argv[1], sys.argv[2]
    print(Format_line(users, Read_total(stats_path)))


main()
