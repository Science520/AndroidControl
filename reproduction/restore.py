"""Restore selected artifacts at immutable Hub revisions into a checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile

from huggingface_hub import HfApi, hf_hub_download

REPOS = {"model": "Science520/AndroidControl-adapters",
         "dataset": "Science520/AndroidControl-reproduction"}


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def destination(root, key):
    path = PurePosixPath(key)
    if not path.parts or path.parts[0] != "experiments" or ".." in path.parts or "\\" in key:
        raise ValueError(key)
    dest = root / path
    if not dest.resolve().is_relative_to(root) or dest.is_symlink():
        raise ValueError(key)
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


def write(dest, stream):
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("wb") as f:
            shutil.copyfileobj(stream, f)
        try:
            os.link(tmp, dest)
        except FileExistsError:
            if sha(tmp) != sha(dest):
                raise FileExistsError(f"Refusing to replace {dest}")
    finally:
        tmp.unlink(missing_ok=True)


def unpack(root, archive, members):
    expected = set(members)
    with tarfile.open(archive, "r|gz") as tar:
        for item in tar:
            if item.name not in expected or not item.isfile():
                raise ValueError(item.name)
            expected.remove(item.name)
            with tar.extractfile(item) as stream:
                write(destination(root, item.name), stream)
    if expected:
        raise ValueError("Missing members")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=list(REPOS))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", help="Hub revision, defaults to current main")
    parser.add_argument("--match", action="append", default=[], help="Substring, repeat for OR")
    parser.add_argument("--states", action="store_true", help="Include optimizer and RNG state.pt")
    parser.add_argument("--towers", action="store_true", help="Select the early tower models")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    kind, root = args.kind, args.root.resolve()
    api = HfApi(endpoint="https://huggingface.co")
    repo = REPOS[kind]
    rev = api.repo_info(repo, repo_type=kind, revision=args.revision, token=True).sha

    def download(key):
        return Path(hf_hub_download(repo, key, repo_type=kind, revision=rev,
                                    endpoint=api.endpoint, token=True))

    if kind == "dataset":
        manifest = "dataset-index.json"
    else:
        manifest = "tower-index.json" if args.towers else "adapter-index.json"
    files = json.loads(download(manifest).read_bytes())
    selection = [k for k in files if (not args.match or any(t in k for t in args.match))
                 and (args.states or not k.endswith("/state.pt"))]
    if not selection:
        raise SystemExit("No matching files in this revision")
    print(repo, rev, len(selection), "objects,", sum(files[k]["bytes"] for k in selection), "bytes")
    if args.list:
        print("\n".join(selection))
        return

    def restore(k):
        meta = files[k]
        path = download("archives/" + k if kind == "dataset" else k)
        if path.stat().st_size != meta["bytes"] or sha(path) != meta["sha256"]:
            raise ValueError("Digest mismatch " + k)
        if kind == "dataset":
            unpack(root, path, meta["files"])
        else:
            with path.open("rb") as f:
                write(destination(root, k), f)
        print("Verified", k, flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(restore, selection))


if __name__ == "__main__":
    main()
