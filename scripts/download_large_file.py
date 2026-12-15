"""Resume a large model file in verified HTTP ranges."""

import argparse
import hashlib
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


CHUNK = 32 * 1024 * 1024


def digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def fetch(part_dir: Path, index: int, url: str, size: int) -> Path:
    start = index * CHUNK
    end = min(size - 1, start + CHUNK - 1)
    expected = end - start + 1
    part = part_dir / f"{index:04d}.part"
    if part.is_file() and part.stat().st_size == expected:
        return part
    pending = part.with_suffix(".pending")
    for attempt in range(100):
        offset = pending.stat().st_size if pending.exists() else 0
        if offset == expected:
            pending.replace(part)
            return part
        request = urllib.request.Request(url, headers={"Range": f"bytes={start + offset}-{end}"})
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                content_range = response.headers.get("Content-Range", "")
                if response.status != 206 or not content_range.startswith(f"bytes {start + offset}-{end}/"):
                    raise RuntimeError(f"Unexpected range response: {response.status} {content_range}")
                with pending.open("ab") as output:
                    while data := response.read(1024 * 1024):
                        output.write(data)
            if pending.stat().st_size == expected:
                pending.replace(part)
                return part
        except (OSError, RuntimeError) as error:
            print(f"part {index}: retry {attempt + 1}: {error}", file=sys.stderr, flush=True)
            time.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"Could not download part {index}")


def download(url: str, model: Path, size: int, sha256: str, jobs: int = 16) -> Path:
    model.parent.mkdir(parents=True, exist_ok=True)
    if model.is_file() and model.stat().st_size == size and digest(model) == sha256:
        print(f"Verified {model}")
        return model
    part_dir = model.with_suffix(".parts")
    part_dir.mkdir(exist_ok=True)
    count = (size + CHUNK - 1) // CHUNK
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        futures = {workers.submit(fetch, part_dir, index, url, size): index for index in range(count)}
        for completed, future in enumerate(as_completed(futures), 1):
            future.result()
            if completed % 10 == 0 or completed == count:
                print(f"Downloaded {completed}/{count} parts", flush=True)
    assembled = model.with_suffix(".assembling")
    checksum = hashlib.sha256()
    with assembled.open("wb") as output:
        for index in range(count):
            with (part_dir / f"{index:04d}.part").open("rb") as stream:
                for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
                    output.write(block)
                    checksum.update(block)
    if checksum.hexdigest() != sha256:
        assembled.unlink()
        for index in range(count):
            (part_dir / f"{index:04d}.part").unlink()
        part_dir.rmdir()
        raise RuntimeError("Model checksum mismatch; invalid downloaded parts were removed")
    assembled.replace(model)
    for index in range(count):
        (part_dir / f"{index:04d}.part").unlink()
    part_dir.rmdir()
    print(f"Verified {model}")
    return model


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("destination", type=Path)
    parser.add_argument("size", type=int)
    parser.add_argument("sha256")
    parser.add_argument("--jobs", type=int, default=16)
    args = parser.parse_args()
    download(args.url, args.destination, args.size, args.sha256, args.jobs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
