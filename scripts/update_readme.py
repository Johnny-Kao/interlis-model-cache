"""Generate the compact README sync summary from a completed report."""
import argparse
import datetime
import json
import os
from pathlib import Path

START = "<!-- sync-status:start -->"
END = "<!-- sync-status:end -->"

def status_block(report, config, checked_at, run_id):
    urls = {r["url"] + name for r in config["repositories"]
            for name in ("ilimodels.xml", "ilisite.xml")}
    if len(report) != len(urls) or {r["url"] for r in report} != urls:
        raise ValueError("incomplete or duplicate sync report")
    models = [r for r in report if r["index"] == "ilimodels.xml"]
    if len(models) * 2 != len(urls):
        raise ValueError("unexpected model index count")
    good = sum(r["status"] in ("changed", "unchanged") for r in models)
    archived = sum(r.get("archive_available") is True for r in report)
    missing = sum(r.get("archive_available") is not True for r in models)
    run_id = str(run_id)
    if not run_id.isdecimal():
        raise ValueError("invalid workflow run ID")
    run_url = "https://github.com/Johnny-Kao/interlis-model-cache/actions/runs/" + run_id
    return (
        f"{START}\n"
        f"**Last checked:** {checked_at} · [Run #{run_id}]({run_url})\n\n"
        "| Model index sources reachable | XML indexes archived | Model sources without archive |\n"
        "| ---: | ---: | ---: |\n"
        f"| {good}/{len(models)} | {archived}/{len(report)} | {missing} |\n"
        f"{END}"
    )

def replace_status(readme, block):
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("README status markers missing or duplicated")
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    return before + block + after

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--config", default="config/sources.json")
    parser.add_argument("--readme", default="README.md")
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text())
    config = json.loads(Path(args.config).read_text())
    checked_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    block = status_block(report, config, checked_at, os.environ["GITHUB_RUN_ID"])
    p = Path(args.readme)
    updated = replace_status(p.read_text(), block)
    p.write_text(updated)

if __name__ == "__main__":
    main()
