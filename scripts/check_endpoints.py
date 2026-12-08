#!/usr/bin/env python3
"""Check two anonymous Google endpoints through an explicit proxy."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from urllib.parse import urlsplit


ENDPOINTS = (
    ("google_login", "https://accounts.google.com/", "GET"),
    (
        "antigravity_initialization",
        "https://daily-cloudcode-pa.googleapis.com/v1internal:loadCodeAssist",
        "POST",
    ),
)


def check_endpoint(curl, proxy, timeout, name, url, method):
    command = [
        curl,
        "--disable",
        "--silent",
        "--show-error",
        "--proxy",
        proxy,
        "--noproxy",
        "localhost",
        "--max-time",
        str(timeout),
        "--output",
        os.devnull,
        "--write-out",
        "%{http_code}\t%{time_total}",
    ]
    if method == "POST":
        command.extend(["--header", "Content-Type: application/json", "--data", "{}"])
    command.append(url)

    result = {
        "endpoint": name,
        "http_status": None,
        "seconds": None,
        "curl_exit_code": None,
        "transport_reachable": False,
    }
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout + 3,
            check=False,
        )
    except subprocess.TimeoutExpired:
        result["error"] = "curl_process_timeout"
        return result
    except OSError:
        result["error"] = "curl_could_not_start"
        return result

    result["curl_exit_code"] = completed.returncode
    try:
        status, seconds = completed.stdout.strip().split("\t")
        result["http_status"] = int(status)
        result["seconds"] = float(seconds)
    except ValueError:
        result["error"] = "curl_output_unavailable"
        return result

    result["transport_reachable"] = (
        completed.returncode == 0 and 100 <= result["http_status"] <= 599
    )
    # Keep stderr private because it can contain a credential-bearing proxy URL.
    if completed.returncode:
        result["error"] = "curl_transport_error"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proxy", default="http://127.0.0.1:7897")
    parser.add_argument("--timeout", type=float, default=12)
    args = parser.parse_args()
    try:
        proxy = urlsplit(args.proxy)
        valid_proxy = proxy.scheme in {"http", "https", "socks5", "socks5h"}
        valid_proxy = valid_proxy and bool(proxy.hostname) and bool(proxy.port)
    except ValueError:
        valid_proxy = False
    if not valid_proxy:
        parser.error("--proxy requires an HTTP(S) or SOCKS5 URL with host and port")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a finite positive number")

    curl = shutil.which("curl.exe" if os.name == "nt" else "curl")
    if not curl:
        parser.error("curl is required; on Windows use curl.exe")

    results = [
        check_endpoint(curl, args.proxy, args.timeout, *endpoint)
        for endpoint in ENDPOINTS
    ]
    print(
        json.dumps(
            {
                "checks": results,
                "authentication_verified": False,
                "model_reply_verified": False,
                "tun_capture_verified": False,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all(item["transport_reachable"] for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())
