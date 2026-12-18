#!/usr/bin/env python3
# File: scripts/release.py
# Created: 2026-12-18
# Description: Resolves release versions and verifies and stages modpack assets.

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath


TAG_RE = re.compile(r"^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
HASH_RE = re.compile(r"^([0-9a-f]{64})  (mods/[^/]+\.jar)$")
ASSETS = {"client": "mc-mod-client.zip", "server": "mc-mod-server.zip"}


class ReleaseError(ValueError):
    """Report an invalid release input or pack artifact."""


def parse_tag(value):
    match = TAG_RE.fullmatch(value)
    if not match:
        raise ReleaseError(f"version must be vX.Y.Z: {value!r}")
    return tuple(int(part) for part in match.groups())


def resolve_tag(manual, bump, tags, pack_version):
    stable = [parse_tag(tag) for tag in tags if TAG_RE.fullmatch(tag)]
    latest = max(stable) if stable else None
    if manual:
        selected = parse_tag(manual)
        if latest is not None and selected <= latest:
            raise ReleaseError(f"version {manual} must exceed the latest stable tag")
        return manual

    if bump not in ("major", "minor", "patch"):
        raise ReleaseError("bump must be major, minor, or patch")
    base = max([parse_tag("v" + pack_version), *stable])
    major, minor, patch = base
    if bump == "major":
        major, minor, patch = major + 1, 0, 0
    elif bump == "minor":
        minor, patch = minor + 1, 0
    else:
        patch += 1
    return f"v{major}.{minor}.{patch}"


def read_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def stage_version(root, tag):
    parse_tag(tag)
    path = root / "packspec.json"
    spec = read_json(path)
    spec["packVersion"] = tag[1:]
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_hashes(path):
    hashes = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HASH_RE.fullmatch(line)
        if not match or match.group(2) in hashes:
            raise ReleaseError(f"invalid or duplicate checksum line: {line!r}")
        hashes[match.group(2)] = match.group(1)
    return hashes


def pack_context(root):
    spec = read_json(root / "packspec.json")
    loader_names = spec["loaderName"]
    if len(loader_names) != 1 or not loader_names[0].startswith("neoforge:"):
        raise ReleaseError("server image requires one NeoForge loader")
    loader, loader_version = loader_names[0].split(":", 1)
    lock_path = root / "locks" / "dependencies" / f"{spec['minecraftVersion']}-{loader}.json"
    lock = read_json(lock_path)
    if set(spec["mods"]) != set(lock["mods"]):
        raise ReleaseError("packspec and lock mod keys differ")
    if lock["minecraftVersion"] != spec["minecraftVersion"] or lock["loader"] != loader:
        raise ReleaseError("packspec and lock Minecraft version or loader differ")
    if lock.get("loaderVersion") != loader_version:
        raise ReleaseError("packspec and lock loader versions differ")
    hashes = read_hashes(root / "mods.sha256")
    all_names = ["mods/" + entry["source"]["fileName"] for entry in lock["mods"].values()]
    if len(set(all_names)) != len(all_names) or set(all_names) != set(hashes):
        raise ReleaseError("mods.sha256 must list each locked JAR exactly once")
    return spec, lock, hashes, loader, loader_version


def artifact_path(root, spec, loader, loader_version, target):
    pack_name = spec.get("serverPackName", spec["packName"]) if target == "server" else spec["packName"]
    filename = f"{pack_name}-{spec['minecraftVersion']}-{loader}-{loader_version}-{target}.zip"
    return root / "releases" / f"v{spec['packVersion']}" / filename


def verify_archive(path, target, spec, lock, hashes):
    expected = {
        "mods/" + lock["mods"][key]["source"]["fileName"]
        for key, mod in spec["mods"].items()
        if mod.get("scope", "shared") in ("shared", target)
    }
    if not expected:
        raise ReleaseError(f"no mods selected for {target}")
    with zipfile.ZipFile(path) as archive:
        corrupt = archive.testzip()
        if corrupt:
            raise ReleaseError(f"corrupt ZIP entry: {corrupt}")
        names = [name for name in archive.namelist() if name.startswith("mods/") and name.endswith(".jar")]
        if len(names) != len(set(names)) or set(names) != expected:
            raise ReleaseError(f"{target} JAR names differ from the pinned lock")
        for name in names:
            digest = hashlib.sha256(archive.read(name)).hexdigest()
            if digest != hashes[name]:
                raise ReleaseError(f"{target} JAR checksum mismatch: {name}")
    return len(expected)


def modlist(spec, lock):
    rows = [
        f"# {spec['packName']} v{spec['packVersion']} mods",
        "",
        "| Mod | Scope | JAR | CurseForge |",
        "| --- | --- | --- | --- |",
    ]
    for key, mod in sorted(spec["mods"].items()):
        source = lock["mods"][key]["source"]
        name = mod.get("name", key).replace("|", "\\|")
        jar = source["fileName"].replace("|", "\\|")
        url = f"https://www.curseforge.com/minecraft/mc-mods/{mod['source']['query']}"
        rows.append(f"| {name} | {mod.get('scope', 'shared')} | `{jar}` | [Project]({url}) |")
    return "\n".join(rows) + "\n"


def extract_server(archive_path, output):
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    with zipfile.ZipFile(archive_path) as archive:
        for entry in archive.infolist():
            name = PurePosixPath(entry.filename)
            if name.is_absolute() or ".." in name.parts:
                raise ReleaseError(f"unsafe server ZIP entry: {entry.filename}")
            destination = output.joinpath(*name.parts)
            if entry.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target)


def package(root, output_file=None):
    spec, lock, hashes, loader, loader_version = pack_context(root)
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    for target, asset_name in ASSETS.items():
        archive = artifact_path(root, spec, loader, loader_version, target)
        count = verify_archive(archive, target, spec, lock, hashes)
        shutil.copyfile(archive, dist / asset_name)
        print(f"{target}: verified {count} JARs -> {asset_name}")
    (dist / "modlist.md").write_text(modlist(spec, lock), encoding="utf-8")
    extract_server(dist / ASSETS["server"], root / ".release" / "server")
    if output_file:
        with output_file.open("a", encoding="utf-8") as output:
            output.write(f"mc_version={spec['minecraftVersion']}\n")
            output.write(f"neoforge_version={loader_version}\n")
            output.write(f"pack_version={spec['packVersion']}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    resolve = subcommands.add_parser("resolve-version")
    resolve.add_argument("--version", default="")
    resolve.add_argument("--bump", default="patch")
    resolve.add_argument("--github-output", type=Path)
    stage = subcommands.add_parser("stage-version")
    stage.add_argument("--tag", required=True)
    verify = subcommands.add_parser("verify")
    verify.add_argument("--target", required=True, choices=ASSETS)
    verify.add_argument("--archive", type=Path, required=True)
    staged = subcommands.add_parser("package")
    staged.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    try:
        if args.command == "resolve-version":
            tags = subprocess.run(["git", "tag", "--list", "v*"], check=True, capture_output=True, text=True).stdout.splitlines()
            spec = read_json(root / "packspec.json")
            tag = resolve_tag(args.version, args.bump, tags, spec["packVersion"])
            if args.github_output:
                with args.github_output.open("a", encoding="utf-8") as output:
                    output.write(f"tag={tag}\nimage_tag={tag[1:]}\n")
            print(tag)
        elif args.command == "stage-version":
            stage_version(root, args.tag)
        elif args.command == "verify":
            spec, lock, hashes, _, _ = pack_context(root)
            print(f"{args.target}: verified {verify_archive(args.archive, args.target, spec, lock, hashes)} JARs")
        else:
            package(root, args.github_output)
    except (ReleaseError, OSError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f"release: {error}\n")


if __name__ == "__main__":
    main()
