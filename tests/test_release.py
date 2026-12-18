# File: tests/test_release.py
# Created: 2026-12-18
# Description: Tests release version rules and exact module archive staging.

import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.release import ReleaseError, extract_server, package, resolve_tag, stage_version, verify_archive


class VersionTests(unittest.TestCase):
    def test_each_bump_resets_lower_components(self):
        tags = ["v1.2.9", "v1.10.4", "v1.3.8", "v2.0.0-beta.1"]
        self.assertEqual(resolve_tag("", "major", tags, "1.0.3"), "v2.0.0")
        self.assertEqual(resolve_tag("", "minor", tags, "1.0.3"), "v1.11.0")
        self.assertEqual(resolve_tag("", "patch", tags, "1.0.3"), "v1.10.5")

    def test_pack_version_is_baseline_when_no_tag_exists(self):
        self.assertEqual(resolve_tag("", "patch", [], "1.0.3"), "v1.0.4")
        self.assertEqual(resolve_tag("", "minor", [], "1.0.3"), "v1.1.0")

    def test_manual_version_takes_priority_and_allows_initial_pack_version(self):
        self.assertEqual(resolve_tag("v1.0.3", "major", [], "1.0.3"), "v1.0.3")
        self.assertEqual(resolve_tag("v3.2.1", "patch", ["v1.0.3"], "1.0.3"), "v3.2.1")

    def test_rejects_invalid_or_old_manual_version(self):
        for version in ("1.0.4", "v1.02.0", "v1.0.3-beta.1", "v1.0.3"):
            with self.subTest(version=version), self.assertRaises(ReleaseError):
                resolve_tag(version, "patch", ["v1.0.3"], "1.0.3")


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        spec = {
            "packName": "mc-mod",
            "serverPackName": "mc-mod",
            "packVersion": "1.0.3",
            "minecraftVersion": "1.21.1",
            "loaderName": ["neoforge:21.1.219"],
            "mods": {
                "shared": {"name": "Shared", "scope": "shared", "source": {"type": "curseforge", "query": "shared"}},
                "client": {"name": "Client", "scope": "client", "source": {"type": "curseforge", "query": "client"}},
            },
        }
        lock = {
            "minecraftVersion": "1.21.1",
            "loader": "neoforge",
            "loaderVersion": "21.1.219",
            "mods": {
                "shared": {"source": {"type": "curseforge", "fileName": "shared.jar", "modId": 1, "fileId": 2}},
                "client": {"source": {"type": "curseforge", "fileName": "client.jar", "modId": 3, "fileId": 4}},
            },
        }
        (self.root / "packspec.json").write_text(json.dumps(spec))
        lock_path = self.root / "locks/dependencies/1.21.1-neoforge.json"
        lock_path.parent.mkdir(parents=True)
        lock_path.write_text(json.dumps(lock))
        self.contents = {"mods/shared.jar": b"shared jar", "mods/client.jar": b"client jar"}
        (self.root / "mods.sha256").write_text(
            "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(self.contents.items()))
        )
        self.client = self.root / "releases/v1.0.3/mc-mod-1.21.1-neoforge-21.1.219-client.zip"
        self.server = self.root / "releases/v1.0.3/mc-mod-1.21.1-neoforge-21.1.219-server.zip"
        self.client.parent.mkdir(parents=True)
        with zipfile.ZipFile(self.client, "w") as archive:
            for name, data in self.contents.items():
                archive.writestr(name, data)
        with zipfile.ZipFile(self.server, "w") as archive:
            archive.writestr("mods/shared.jar", self.contents["mods/shared.jar"])

    def test_package_keeps_stable_names_and_only_server_mods_in_image(self):
        output = self.root / "github-output"
        package(self.root, output)
        self.assertEqual((self.root / "dist/mc-mod-client.zip").read_bytes(), self.client.read_bytes())
        self.assertEqual((self.root / "dist/mc-mod-server.zip").read_bytes(), self.server.read_bytes())
        self.assertIn("Client", (self.root / "dist/modlist.md").read_text())
        self.assertEqual((self.root / ".release/server/mods/shared.jar").read_bytes(), b"shared jar")
        self.assertFalse((self.root / ".release/server/mods/client.jar").exists())
        self.assertIn("neoforge_version=21.1.219", output.read_text())

    def test_checksum_mismatch_blocks_packaging(self):
        with zipfile.ZipFile(self.client, "w") as archive:
            archive.writestr("mods/shared.jar", b"changed")
            archive.writestr("mods/client.jar", self.contents["mods/client.jar"])
        with self.assertRaisesRegex(ReleaseError, "checksum mismatch"):
            package(self.root)

    def test_unsafe_server_entry_is_rejected(self):
        with zipfile.ZipFile(self.server, "w") as archive:
            archive.writestr("../escape.txt", b"unsafe")
        with self.assertRaisesRegex(ReleaseError, "unsafe server ZIP entry"):
            extract_server(self.server, self.root / ".release/server")

    def test_stage_version_changes_only_pack_version(self):
        original = json.loads((self.root / "packspec.json").read_text())
        stage_version(self.root, "v2.0.0")
        staged = json.loads((self.root / "packspec.json").read_text())
        self.assertEqual(staged.pop("packVersion"), "2.0.0")
        original.pop("packVersion")
        self.assertEqual(staged, original)

    def test_verify_archive_rejects_extra_mod(self):
        with zipfile.ZipFile(self.server, "a") as archive:
            archive.writestr("mods/extra.jar", b"extra")
        spec = json.loads((self.root / "packspec.json").read_text())
        lock = json.loads((self.root / "locks/dependencies/1.21.1-neoforge.json").read_text())
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in self.contents.items()}
        with self.assertRaisesRegex(ReleaseError, "JAR names differ"):
            verify_archive(self.server, "server", spec, lock, hashes)


if __name__ == "__main__":
    unittest.main()
