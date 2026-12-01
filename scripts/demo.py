"""Launch the isolated ClearFolio demo workspace (ticket #24).

    python3 scripts/demo.py --prepare      # online, once: build the demo image, fetch postgres:17
    python3 scripts/demo.py                # offline: start or resume the demo, open the browser
    python3 scripts/demo.py --no-open      # same, without opening a browser (headless runs)
    python3 scripts/demo.py --fresh        # delete only the demo project's data, then start
    python3 scripts/demo.py --api-port 9387 --db-port 56387

The demo is its own Compose project (`clearfolio-demo`, file `compose.demo.yaml`)
with its own database volume, so it never touches the ordinary project or its
`.env`. Every launch recreates only the demo API with a new random signing
secrets and launch id. Configured passcodes are required in the environment;
each browser profile signs in before receiving its own one-hour bearer. The database
container and volume are kept unless `--fresh` is given.

The launcher finds the API's published port with `docker compose port`, waits
for `/health/ready`, and accepts the listener only if its credential-free /demo/info
reports this launch's id, so an unrelated healthy service is never opened.
No token or secret is printed.

Course: Ch. 6 §6.9 and Assignment 2's `tests/run_restart.py` (persistent
storage kept across restarts); no course example covers Compose orchestration.
"""

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

REPO = Path(__file__).resolve().parent.parent
COMPOSE_FILE = REPO / "compose.demo.yaml"
DEFAULT_PROJECT = "clearfolio-demo"
API_IMAGE = "clearfolio-demo-api:local"
PROVIDER_IMAGE = "clearfolio-demo-provider:local"
DB_IMAGE = "postgres:17"
DEFAULT_API_PORT = 8387
DEFAULT_DB_PORT = 55387
CONFLICT_MARKERS = ("port is already allocated", "address already in use", "bind:")


class LaunchError(RuntimeError):
    """A launch step failed; the message says what to do."""


def compose_command(project, *args):
    return ["docker", "compose", "-p", project, "-f", str(COMPOSE_FILE), *args]


def run(command, env=None):
    """Run a command, returning stdout; raise LaunchError with its stderr."""
    result = subprocess.run(command, cwd=REPO, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise LaunchError(f"`{' '.join(command[:3])} ... {' '.join(command[-3:])}` failed:\n{detail}")
    return result.stdout


def compose_env(api_port, db_port, secret, launch_id):
    env = dict(os.environ)
    env.update({
        "CLEARFOLIO_DEMO_API_PORT": str(api_port),
        "CLEARFOLIO_DEMO_DB_PORT": str(db_port),
        "CLEARFOLIO_DEMO_TOKEN_SECRET": secret,
        "CLEARFOLIO_DEMO_LAUNCH_ID": launch_id,
        "CLEARFOLIO_DEMO_SESSION_SECRET": secrets.token_urlsafe(48),
        "CLEARFOLIO_DEMO_PASSCODES": os.environ.get("CLEARFOLIO_DEMO_PASSCODES", ""),
    })
    return env


def image_present(image):
    return subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0


def prepare(project):
    """Online step: fetch the database image if missing and build the API image."""
    env = compose_env(DEFAULT_API_PORT, DEFAULT_DB_PORT, "prepare-only", "prepare-only")
    if not image_present(DB_IMAGE):
        print(f"Pulling {DB_IMAGE} ...", flush=True)
        run(["docker", "pull", DB_IMAGE])
    print(f"Building {API_IMAGE} from this checkout ...", flush=True)
    run(compose_command(project, "build", "api", "price-provider"), env)
    print("Prepared. Launch offline with: python3 scripts/demo.py")


def published_origin(project, env):
    """The API binding this project actually published, as an http origin."""
    binding = run(compose_command(project, "port", "api", "8000"), env).strip()
    host, _, port = binding.rpartition(":")
    if host != "127.0.0.1" or not port.isdigit():
        raise LaunchError(f"Unexpected API binding {binding!r}; the demo publishes on 127.0.0.1 only.")
    return f"http://127.0.0.1:{port}"


def get_json(url, timeout=3):
    with urlopen(url, timeout=timeout) as response:
        return response.status, json.load(response)


def verify_listener(origin, launch_id):
    """True only if origin is ready and is the API started by this launch."""
    try:
        status, _ = get_json(origin + "/health/ready")
        if status != 200:
            return False
        status, body = get_json(origin + "/demo/info")
    except (URLError, OSError, ValueError):
        return False
    return status == 200 and isinstance(body, dict) and body.get("launchId") == launch_id


def wait_for_api(origin, launch_id, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if verify_listener(origin, launch_id):
            return
        time.sleep(1)
    raise LaunchError(
        f"{origin} did not become ready as this launch's demo API within {timeout} s. "
        f"Inspect it with: docker compose -p <project> -f compose.demo.yaml logs api")


def launch(args):
    if not os.environ.get("CLEARFOLIO_DEMO_PASSCODES"):
        raise LaunchError("Set CLEARFOLIO_DEMO_PASSCODES to a JSON object of seeded usernames "
                          "and private passcodes in the launcher environment.")
    if not all(image_present(image) for image in (API_IMAGE, DB_IMAGE, PROVIDER_IMAGE)):
        raise LaunchError(
            f"The demo images are not prepared ({API_IMAGE}, {DB_IMAGE}). While online, "
            "run once: python3 scripts/demo.py --prepare")
    launch_id = secrets.token_hex(8)
    env = compose_env(args.api_port, args.db_port, secrets.token_urlsafe(48), launch_id)
    if args.fresh:
        print(f"Fresh start: deleting only the {args.project} project's containers and volume.",
              flush=True)
        run(compose_command(args.project, "down", "-v", "--remove-orphans"), env)
    try:
        run(compose_command(args.project, "up", "-d", "--no-build", "--pull", "never",
                            "--wait", "db"), env)
        run(compose_command(args.project, "up", "-d", "--no-build", "--pull", "never",
                            "price-provider", "worker"), env)
        # Only the API is recreated, with a new secret and launch id; data is kept.
        run(compose_command(args.project, "up", "-d", "--no-build", "--pull", "never",
                            "--no-deps", "--force-recreate", "api"), env)
    except LaunchError as error:
        if any(marker in str(error) for marker in CONFLICT_MARKERS):
            raise LaunchError(
                f"Port conflict: API port {args.api_port} or database port {args.db_port} is "
                "already in use by another program. Choose free ports with --api-port and "
                f"--db-port.\n{error}") from None
        raise
    origin = published_origin(args.project, env)
    wait_for_api(origin, launch_id, args.timeout)
    url = origin + "/"
    print(f"ClearFolio demo ready at {url}")
    print(f"Project {args.project}, fixture prices-demo-v2, database on 127.0.0.1:{args.db_port}.")
    print("Sign in with your configured seeded username and passcode in each browser profile.")
    print("Sessions last one hour; sign in again after expiry. Relaunch keeps demo data.")
    if not args.no_open:
        webbrowser.open(url)
    return url


def parser():
    p = argparse.ArgumentParser(description="Launch the isolated ClearFolio demo workspace.")
    p.add_argument("--prepare", action="store_true",
                   help="online, once: pull postgres:17 if missing and build the demo API image")
    p.add_argument("--fresh", action="store_true",
                   help="delete only this demo project's data before starting")
    p.add_argument("--no-open", action="store_true", help="do not open a browser")
    p.add_argument("--api-port", type=int, default=DEFAULT_API_PORT,
                   help=f"host port for the demo API (default {DEFAULT_API_PORT})")
    p.add_argument("--db-port", type=int, default=DEFAULT_DB_PORT,
                   help=f"host port for the demo database (default {DEFAULT_DB_PORT})")
    p.add_argument("--project", default=DEFAULT_PROJECT,
                   help="Compose project name; must start with clearfolio-demo "
                        "(tests use disposable clearfolio-demo-test-* projects)")
    p.add_argument("--timeout", type=int, default=90, help="seconds to wait for readiness")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    if not args.project.startswith(DEFAULT_PROJECT):
        parser().error("--project must start with clearfolio-demo, so --fresh can never "
                       "delete another project's data")
    try:
        if args.prepare:
            prepare(args.project)
        else:
            launch(args)
    except LaunchError as error:
        print(f"Demo launch failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
