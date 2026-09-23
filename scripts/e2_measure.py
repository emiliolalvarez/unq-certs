#!/usr/bin/env python3
"""E2 measurement harness: anchoring cost and latency, per chain.

Issues batches of synthetic certificates through the running stack and records,
for each batch, the gas consumed, the cost, and two distinct latencies:

  submit_to_block   = anchoring block timestamp - submit time
  observed latency  = certificate visible via API - submit time

Their difference is post_block_s: everything the system does after the anchoring
block exists. At small batch sizes that is dominated by wait_confirmation's 5s
receipt polling; at larger ones by the per-certificate work that follows —
proof generation, attachment and persistence — which is O(n). Anchoring cost is
O(1) in batch size, but end-to-end latency is not. Keeping this separate from
submit_to_block is what makes that visible.

IMPORTANT — submit_to_block is not network latency. It also contains the
consumer's queue drain: consumer.py waits up to batch_timeout for the batch to
reach batch_size. Sending fewer certificates than batch_size means waiting the
full timeout for messages that never arrive. Set the issuer's batch_size at or
above the largest batch under test, and batch_timeout low, so that wait is
bounded and does not contaminate the comparison between chains. Both settings
are recorded in every row.

Chain-agnostic: run it once per configured chain and compare the CSVs.

Usage:
    python3 scripts/e2_measure.py --sizes 1,10 --repeats 10
    python3 scripts/e2_measure.py --rpc-availability --samples 200

Requires only the standard library. TLS verification is disabled because the
stack ships self-signed certificates.
"""

from __future__ import annotations

import argparse
import csv
import http.cookiejar
import json
import os
import ssl
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, asdict, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = "https://localhost:8007"
DEFAULT_TEMPLATE = "academic-degree"
OUT_DIR = Path("resources/e2")

# Recipient fields the academic-degree template requires. DATE, CERTUID and
# ISSUER_ID are filled by the service, not by us.
RECIPIENT_FIELDS = (
    "recipient_name",
    "pubkey",
    "alumni_of",
    "final_grade",
    "degree_name",
    "display_content",
)


# --------------------------------------------------------------------------- #
# HTTP


class Client:
    """Minimal HTTP client with cookie-based session against the microsite."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        self._jar = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ctx),
            urllib.request.HTTPCookieProcessor(self._jar),
        )

    def request(
        self, method: str, path: str, body: Any | None = None, timeout: float = 60.0
    ) -> tuple[int, Any]:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            f"{self.base_url}{path}", data=data, method=method
        )
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with self._opener.open(req, timeout=timeout) as resp:
                raw = resp.read()
                parsed = json.loads(raw) if raw else None
                return resp.status, parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                return exc.code, json.loads(raw)
            except Exception:
                return exc.code, raw.decode(errors="replace")

    def login(self, username: str, password: str) -> None:
        status, payload = self.request(
            "POST", "/v1/auth/login", {"username": username, "password": password}
        )
        if status != 200:
            raise SystemExit(f"Login failed ({status}): {payload}")


# --------------------------------------------------------------------------- #
# Measurement record


@dataclass
class Run:
    timestamp: str
    chain: str
    chain_id: int
    batch_size: int
    repetition: int
    certs_requested: int
    certs_confirmed: int
    n_transactions: int
    certs_per_tx: float
    tx_hash: str
    block_number: int | None
    gas_used: int | None
    effective_gas_price_wei: int | None
    fee_wei: int | None
    fee_per_cert_wei: float | None
    consumer_batch_size: int
    consumer_batch_timeout: float
    t_submit: float
    t_block: int | None
    t_visible: float
    submit_to_block_s: float | None
    observed_latency_s: float
    post_block_s: float | None
    git_rev: str


# --------------------------------------------------------------------------- #
# Helpers


def load_dotenv(path: Path = Path(".env")) -> None:
    """Load E2_* keys from .env without overriding the real environment.

    The admin password is not stored anywhere by the project (bootstrap_admin
    prompts for it), so .env — already gitignored — is where it belongs. This
    keeps the credential out of shell history and out of command lines.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("E2_") and key not in os.environ:
            os.environ[key] = value.strip().strip("'\"")


def consumer_config(path: Path = Path("config.yml")) -> tuple[int, float]:
    """Read the consumer's batching settings, which bound how much queue wait
    enters the measurement.

    The drain loop exits as soon as the batch is full, so with batch_size >= N
    the timeout never fires. With batch_size > N it waits the full timeout for
    messages that never arrive — that wait is configuration, not network.
    """
    size, timeout = 10, 30.0  # defaults in unq_cert_issuer.config
    if path.exists():
        in_issuer = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line and not line[0].isspace():
                in_issuer = line.startswith("issuer:")
                continue
            if in_issuer and ":" in line:
                key, _, value = line.strip().partition(":")
                value = value.split("#")[0].strip()
                if key == "batch_size" and value:
                    size = int(value)
                elif key == "batch_timeout" and value:
                    timeout = float(value)
    return size, timeout


def git_rev() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return "unknown"


def make_recipients(n: int, tag: str) -> list[dict[str, str]]:
    """Synthetic recipients. Identical shape across runs so the only variable is n."""
    return [
        {
            "recipient_name": f"E2 Sujeto {tag}-{i:04d}",
            "pubkey": "0x0000000000000000000000000000000000000000",
            "alumni_of": "Universidad Nacional de Quilmes",
            "final_grade": "10",
            "degree_name": "Licenciatura en Informatica",
            "display_content": f"<p>Certificado sintetico de medicion E2 ({tag}-{i:04d})</p>",
        }
        for i in range(n)
    ]


def to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value), 0) if str(value).startswith("0x") else int(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- #
# Core measurement


def issue_batch(
    client: Client, template: dict[str, Any], recipients: list[dict[str, str]]
) -> tuple[float, list[str]]:
    """POST the batch. Returns submit timestamp and the requested certificate UIDs."""
    t_submit = time.time()
    status, payload = client.request(
        "POST",
        "/v1/certificates/batch",
        {"certificates": recipients, "template": template},
    )
    if status != 200:
        raise RuntimeError(f"Batch request failed ({status}): {payload}")
    uids = [c["id"].replace("urn:uuid:", "") for c in payload["certificates"]]
    return t_submit, uids


def wait_visible(
    client: Client, uids: set[str], tag: str, timeout: float, poll: float
) -> tuple[float, list[dict[str, Any]]]:
    """Poll the issued-certificates API until every UID is anchored, or timeout.

    Certificates are persisted only after WaitConfirmation succeeds, so their
    appearance here marks the moment the system considers them issued.

    The listing is ORDER BY id ASC, so an unfiltered first page returns the
    OLDEST certificates. Once the database holds more than one page, newly
    issued ones would never show up. Filtering by the run's unique tag — which
    is embedded in every synthetic recipient name — keeps the result set to this
    run only, and the cursor walks it to the end.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        found: dict[str, dict[str, Any]] = {}
        cursor: int | None = None
        while True:
            path = f"/v1/certificates/issued?limit=100&name={tag}"
            if cursor is not None:
                path += f"&cursor={cursor}"
            status, payload = client.request("GET", path)
            if status != 200:
                break
            for item in payload.get("items", []):
                uid = item.get("uid")
                if uid in uids and item.get("tx_hash"):
                    found[uid] = item
            cursor = payload.get("next_cursor")
            if not cursor:
                break
        if len(found) >= len(uids):
            return time.time(), list(found.values())
        time.sleep(poll)
    return time.time(), list(found.values())


def fetch_transaction(client: Client, tx_hash: str) -> dict[str, Any] | None:
    status, payload = client.request("GET", f"/v1/transactions/{tx_hash}")
    return payload if status == 200 else None


def measure(
    client: Client,
    template: dict[str, Any],
    batch_size: int,
    repetition: int,
    timeout: float,
    poll: float,
) -> Run | None:
    tag = uuid.uuid4().hex[:6]
    recipients = make_recipients(batch_size, tag)

    t_submit, uids = issue_batch(client, template, recipients)
    t_visible, items = wait_visible(client, set(uids), tag, timeout, poll)

    if not items:
        print(f"  ! no certificates confirmed within {timeout}s — skipping", file=sys.stderr)
        return None

    tx_hashes = {i["tx_hash"] for i in items if i.get("tx_hash")}
    # A batch larger than the consumer's batch_size is split across several
    # transactions. That is itself a measurement, so it is recorded rather than
    # treated as an error.
    primary = sorted(tx_hashes)[0]
    tx = fetch_transaction(client, primary)

    gas_used = to_int(tx.get("gas_used")) if tx else None
    gas_price = to_int(tx.get("effective_gas_price") or tx.get("gas_price")) if tx else None
    fee = to_int(tx.get("fee_wei")) if tx else None
    if fee is None and gas_used is not None and gas_price is not None:
        fee = gas_used * gas_price
    t_block = to_int(tx.get("timestamp")) if tx else None

    submit_to_block = (t_block - t_submit) if t_block else None
    observed_latency = t_visible - t_submit

    cfg_size, cfg_timeout = consumer_config()
    return Run(
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        chain=items[0].get("chain_type", "unknown"),
        chain_id=items[0].get("chain_id") or 0,
        batch_size=batch_size,
        repetition=repetition,
        certs_requested=len(uids),
        certs_confirmed=len(items),
        n_transactions=len(tx_hashes),
        certs_per_tx=round(len(items) / len(tx_hashes), 2) if tx_hashes else 0.0,
        tx_hash=primary,
        block_number=to_int(tx.get("block_number")) if tx else None,
        gas_used=gas_used,
        effective_gas_price_wei=gas_price,
        fee_wei=fee,
        fee_per_cert_wei=round(fee / len(items), 2) if fee is not None and items else None,
        consumer_batch_size=cfg_size,
        consumer_batch_timeout=cfg_timeout,
        t_submit=round(t_submit, 3),
        t_block=t_block,
        t_visible=round(t_visible, 3),
        submit_to_block_s=round(submit_to_block, 2) if submit_to_block is not None else None,
        observed_latency_s=round(observed_latency, 2),
        post_block_s=(
            round(observed_latency - submit_to_block, 2)
            if submit_to_block is not None
            else None
        ),
        git_rev=git_rev(),
    )


# --------------------------------------------------------------------------- #
# RPC availability


def sample_availability(client: Client, tx_hash: str, samples: int, delay: float) -> None:
    """Sample read-only chain queries, recording response time and errors.

    This measures the full consultation path a third-party verifier would use,
    which is what H2's "disponibilidad de consulta" is about.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "disponibilidad.csv"
    latencies: list[float] = []
    errors = 0

    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["timestamp", "latency_ms", "ok"])
        for i in range(samples):
            start = time.time()
            status, _ = client.request("GET", f"/v1/transactions/{tx_hash}")
            elapsed_ms = (time.time() - start) * 1000
            ok = status == 200
            if ok:
                latencies.append(elapsed_ms)
            else:
                errors += 1
            writer.writerow([
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                round(elapsed_ms, 1),
                int(ok),
            ])
            if (i + 1) % 20 == 0:
                print(f"  {i + 1}/{samples} samples", file=sys.stderr)
            time.sleep(delay)

    print(f"\nSamples: {samples}  errors: {errors} ({errors / samples:.1%})")
    if latencies:
        print(
            f"Latency ms — median {statistics.median(latencies):.1f} | "
            f"p95 {sorted(latencies)[int(len(latencies) * 0.95) - 1]:.1f} | "
            f"max {max(latencies):.1f}"
        )
    print(f"Written to {path}")


# --------------------------------------------------------------------------- #
# Entry point


def main() -> int:
    load_dotenv()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default=os.environ.get("E2_BASE_URL", DEFAULT_BASE_URL))
    ap.add_argument("--user", default=os.environ.get("E2_USER", "admin"))
    ap.add_argument("--password", default=os.environ.get("E2_PASSWORD"))
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--sizes", default="1,10", help="comma-separated batch sizes")
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--timeout", type=float, default=300.0, help="seconds to wait for a batch")
    ap.add_argument("--poll", type=float, default=1.0, help="API poll interval; keep well under the pipeline's 5s")
    ap.add_argument("--settle", type=float, default=5.0, help="pause between runs")
    ap.add_argument("--out", default=str(OUT_DIR / "mediciones.csv"))
    ap.add_argument("--rpc-availability", action="store_true", help="availability sampling mode")
    ap.add_argument("--samples", type=int, default=200)
    ap.add_argument("--tx-hash", help="transaction to query in availability mode")
    args = ap.parse_args()

    if not args.password:
        print(
            "No admin password found.\n"
            "Add it to .env (gitignored) so it stays out of shell history:\n"
            "    E2_PASSWORD=your-admin-password\n"
            "    E2_USER=admin          # only if the admin user is not 'admin'",
            file=sys.stderr,
        )
        return 2

    client = Client(args.base_url)
    client.login(args.user, args.password)

    if args.rpc_availability:
        if not args.tx_hash:
            print("--rpc-availability requires --tx-hash", file=sys.stderr)
            return 2
        sample_availability(client, args.tx_hash, args.samples, delay=0.5)
        return 0

    status, template = client.request("GET", f"/v1/templates/{args.template}")
    if status != 200:
        print(f"Could not load template '{args.template}' ({status}): {template}", file=sys.stderr)
        return 1

    sizes = [int(s) for s in args.sizes.split(",") if s.strip()]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not out_path.exists()

    with out_path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=[f.name for f in fields(Run)])
        if new_file:
            writer.writeheader()

        for size in sizes:
            for rep in range(1, args.repeats + 1):
                print(f"[batch={size} rep={rep}/{args.repeats}] issuing...", file=sys.stderr)
                try:
                    run = measure(client, template, size, rep, args.timeout, args.poll)
                except Exception as exc:  # keep the campaign going
                    print(f"  ! {exc}", file=sys.stderr)
                    continue
                if run is None:
                    continue
                writer.writerow(asdict(run))
                fh.flush()
                print(
                    f"  gas={run.gas_used} fee={run.fee_wei} "
                    f"submit->block={run.submit_to_block_s}s observed={run.observed_latency_s}s "
                    f"tx={run.n_transactions}",
                    file=sys.stderr,
                )
                time.sleep(args.settle)

    print(f"\nWritten to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
