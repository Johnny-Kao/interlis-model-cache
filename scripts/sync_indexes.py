"""Versioned archive of configured anonymous public INTERLIS indexes."""
import argparse
import concurrent.futures
import hashlib
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

INDEXES = ("ilisite.xml", "ilimodels.xml")
MAX_BYTES = 8 * 1024 * 1024
RETRYABLE = {408, 429, 500, 502, 503, 504}
USER_AGENT = "interlis-model-cache/0.1 (+https://github.com/Johnny-Kao/interlis-model-cache)"

class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        a, b = map(urllib.parse.urlsplit, (req.full_url, newurl))
        if (a.hostname != b.hostname or b.scheme not in ("http", "https")
                or (a.scheme == "https" and b.scheme != "https")
                or b.username or b.password or b.port not in (None, 80, 443)):
            raise urllib.error.HTTPError(req.full_url, code, "redirect needs review", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def request(url, previous):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/xml, text/xml, */*",
               "Accept-Encoding": "identity"}
    if previous.get("etag"):
        headers["If-None-Match"] = previous["etag"]
    elif previous.get("last_modified"):
        headers["If-Modified-Since"] = previous["last_modified"]
    req = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(SameHostRedirect())
    try:
        with opener.open(req, timeout=10) as response:
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("index exceeds size limit")
            return response.status, dict(response.headers.items()), body
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code, dict(exc.headers.items()), b""

def normalized(headers):
    return {str(k).lower(): str(v) for k, v in headers.items()}

def restricted(headers):
    directives = {part.strip().split("=", 1)[0].lower()
                  for part in headers.get("cache-control", "").split(",")}
    return bool(directives & {"no-store", "private"})

def validate_xml(body, name):
    upper = body.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("DTD/entity declarations are not accepted")
    root = ET.fromstring(body)
    if root.tag.rsplit("}", 1)[-1] != "TRANSFER":
        raise ValueError("unexpected XML root")
    expected = "IliRepository" if name == "ilimodels.xml" else "IliSite"
    header = next((e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "HEADERSECTION"), None)
    if header is None or not any(expected in e.attrib.get("NAME", "")
                                 for e in header.iter()):
        # Older valid exports may omit model declarations; do not claim full validation.
        if not any(expected in e.tag for e in root.iter()):
            raise ValueError("unexpected index model")
    return hashlib.sha256(body).hexdigest()

def check(url, name, previous, fetch=request, sleep=time.sleep, save_body=None):
    result = {"url": url, "index": name, "attempts": 0}
    for attempt in range(4):
        result["attempts"] += 1
        try:
            status, headers, body = fetch(url, previous)
            headers = normalized(headers)
            result["http"] = status
            result["cache_control"] = headers.get("cache-control", "")
            if status == 304:
                if not previous.get("sha256"):
                    raise ValueError("304 without a previous fingerprint")
                result["status"] = "unchanged"
                return ({k: v for k, v in previous.items() if k not in ("etag", "last_modified")}
                        if restricted(headers) else previous), result
            if status == 200:
                digest = validate_xml(body, name)
                result["bytes"] = len(body)
                result["status"] = "unchanged" if digest == previous.get("sha256") else "changed"
                if save_body is not None:
                    save_body(body, digest)
                entry = {"sha256": digest, "bytes": len(body)}
                # HTTP cache directives are not a model redistribution license.
                # Retain public index versions, but do not reuse restricted HTTP validators.
                if restricted(headers):
                    return entry, result
                if digest == previous.get("sha256"):
                    return previous, result
                for key, field in (("etag", "etag"), ("last-modified", "last_modified")):
                    if headers.get(key):
                        entry[field] = headers[key]
                return entry, result
            # A configured repository can be used without its topology index.
            # Match ili2c's missing-site semantics, not missing model metadata.
            if status == 404 and name == "ilisite.xml":
                result["status"] = "optional_missing"
                return previous, result
            result["error"] = "HTTP " + str(status)
            retry = status in RETRYABLE
            if retry and headers.get("retry-after"):
                value = headers["retry-after"]
                # Avoid retrying earlier than the server requested; defer long/dated waits.
                if not value.isdecimal() or int(value) > 60:
                    break
                delay = max(int(value), 2 ** (attempt + 1))
            else:
                delay = 2 ** (attempt + 1)
        except (ET.ParseError, ValueError) as exc:
            result["error"] = str(exc)
            break
        except (OSError, urllib.error.URLError) as exc:
            result["error"] = type(exc).__name__
            retry, delay = True, 2 ** (attempt + 1)
        if not retry or attempt == 3:
            break
        sleep(delay + random.random())
    result["status"] = "stale" if previous.get("sha256") else "unavailable"
    return previous, result

def archive_path(root, base, name):
    return root / hashlib.sha256(base.encode()).hexdigest() / name

def archive_check(base, name, previous, root, fetch=request):
    path = archive_path(root, base, name)
    valid_prior = (path.is_file() and
                   hashlib.sha256(path.read_bytes()).hexdigest() == previous.get("sha256"))
    def fetch_for_archive(url, validators):
        status, headers, body = fetch(url, validators if valid_prior else {})
        if status == 304 and not valid_prior:
            raise ValueError("304 without a verified archived index")
        return status, headers, body
    def save_body(body, digest):
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(body)
        temporary.replace(path)
    entry, result = check(base + name, name, previous, fetch=fetch_for_archive,
                          save_body=save_body)
    result["archive_available"] = bool(entry.get("sha256") and path.is_file() and
        hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"])
    if result["archive_available"]:
        result["archive_path"] = str(path)
    return entry, result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/sources.json")
    parser.add_argument("--state", default="state/indexes.json")
    parser.add_argument("--report", required=True)
    parser.add_argument("--archive", default="archive/indexes")
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    state_path = Path(args.state)
    prior = json.loads(state_path.read_text()) if state_path.exists() else {}
    groups = {}
    for item in config["repositories"]:
        base = item["url"]
        host = urllib.parse.urlsplit(base).hostname
        groups.setdefault(host, []).append(base)
    def process_group(bases):
        rows = []
        for base in bases:
            for name in INDEXES:
                url = base + name
                entry, result = archive_check(base, name, prior.get(url, {}), Path(args.archive))
                rows.append((url, entry, result))
        return rows
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = [row for group in pool.map(process_group, groups.values()) for row in group]
    state = {url: entry for url, entry, _ in rows if entry}
    state_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(state, indent=2, sort_keys=True) + "\n"
    if not state_path.exists() or state_path.read_text() != text:
        state_path.write_text(text)
    report = [row[2] for row in rows]
    Path(args.report).write_text(json.dumps(report, indent=2) + "\n")
    counts = {}
    for row in report:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(json.dumps(counts, sort_keys=True))
    for row in report:
        if row["status"] in ("stale", "unavailable"):
            print("::warning::" + row["url"] + " (" + row["status"] + ")")

if __name__ == "__main__":
    main()
