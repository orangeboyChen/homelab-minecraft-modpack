import io
import json
from pathlib import Path
import sys
import tomllib
from zipfile import ZipFile


MOD_DESCRIPTORS = ("META-INF/neoforge.mods.toml", "META-INF/mods.toml")


def jar_version(jar, mod_id):
    files = set(jar.namelist())
    for descriptor in MOD_DESCRIPTORS:
        if descriptor in files:
            mods = tomllib.loads(jar.read(descriptor).decode("utf-8-sig")).get("mods", [])
            versions = {
                version for mod in mods
                if isinstance(version := mod.get("version"), str) and version and "${" not in version
            }
            if len(versions) == 1:
                return versions.pop()
            break

    manifest = "META-INF/MANIFEST.MF"
    if manifest in files:
        for line in jar.read(manifest).decode("utf-8").splitlines():
            if line.startswith("Implementation-Version: "):
                return line.removeprefix("Implementation-Version: ").strip()

    # The Kotlin for Forge distribution is a library wrapper around kffmod.
    if mod_id == "kotlin-for-forge" and "META-INF/jarjar/metadata.json" in files:
        jarjar = json.loads(jar.read("META-INF/jarjar/metadata.json"))
        for entry in jarjar["jars"]:
            if entry["identifier"]["artifact"] == "kffmod":
                return entry["version"]["artifactVersion"]
    return None


def package_metadata(path, target, mods):
    expected = {
        mod["source"]["fileName"]: (mod_id, mod["name"])
        for mod_id, mod in mods.items()
        if mod["scope"] in ("shared", target)
    }
    with ZipFile(path) as archive:
        files = {
            member.name: member.as_posix()
            for entry in archive.infolist()
            if not entry.is_dir()
            and (member := Path(entry.filename)).parent == Path("mods")
            and member.suffix == ".jar"
        }
        if files.keys() != expected.keys():
            missing = sorted(expected.keys() - files.keys())
            extra = sorted(files.keys() - expected.keys())
            raise ValueError(f"{path.name}: missing locked JARs {missing}; unexpected JARs {extra}")

        packaged = []
        for filename, (mod_id, name) in sorted(expected.items(), key=lambda item: item[1][0]):
            with ZipFile(io.BytesIO(archive.read(files[filename]))) as jar:
                packaged.append({
                    "id": mod_id,
                    "name": name,
                    "version": jar_version(jar, mod_id),
                    "fileName": filename,
                })
    return {"asset": path.name, "mods": packaged}


def write_metadata(spec_path, lock_path, assets):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    loader, neoforge_version = spec["loaderName"][0].split(":", 1)
    if loader != "neoforge" or not neoforge_version:
        raise ValueError("Expected a pinned NeoForge loader in packspec.json")

    metadata = {
        "schemaVersion": 1,
        "packVersion": spec["packVersion"],
        "minecraftVersion": spec["minecraftVersion"],
        "neoforgeVersion": neoforge_version,
        "client": package_metadata(assets / "mc-mod-client.zip", "client", lock["mods"]),
        "server": package_metadata(assets / "mc-mod-server.zip", "server", lock["mods"]),
    }
    (assets / "modpack-manifest.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    write_metadata(*(Path(arg) for arg in sys.argv[1:]))
