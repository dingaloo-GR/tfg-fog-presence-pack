"""Run: python updater/test_update_pack.py   (Windows; invented profiles and releases, no network)"""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parent / "Update-Pack.cmd"
MODS = ("dingaloos_npcs", "dingaloos_gregtech_adjustments", "dingaloos_technology", "dingaloos_optimizations")
STABLE, UNSTABLE = "Dingaloo's Civilization", "Dingaloo's Civilization (Unstable)"


class Channels(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.instances = Path(tmp.name) / "Instances"
        self.files, self.asked = {}, []
        test = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                test.asked.append(self.path)
                body = test.files.get(self.path)
                self.send_response(200 if body is not None else 404)
                self.send_header("Content-Type", "application/json" if "/repos/" in self.path else "application/octet-stream")
                self.send_header("Content-Length", str(len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

        old, latest = self.release("1.0.9"), self.release("1.0.20")
        listed = [old, self.release("1.1.0", prerelease=True), self.release("1.2.0", draft=True), latest]
        self.files["/repos/t/p/releases/latest"] = json.dumps(latest).encode()
        self.files["/repos/t/p/releases?per_page=30"] = json.dumps(listed).encode()

    def release(self, version, extra=(), **flags):
        content = {f"{m}-{version}.jar": f"{m} {version}".encode() for m in MODS}
        lines = [f"version {version}", "cf 1:1"] + [f"file {hashlib.sha256(b).hexdigest()} mods/{n}" for n, b in content.items()]
        for path, data in extra:   # other pack files; the updater takes them from the player zip
            lines.append(f"file {hashlib.sha256(data).hexdigest()} {path}")
        if extra:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                for path, data in extra:
                    z.writestr("overrides/" + path, data)
            content["pack.zip"] = buf.getvalue()
        content["fogpack-index.txt"] = "\n".join(lines).encode()
        assets = []
        for name, data in content.items():
            self.files[f"/{version}/{name}"] = data
            assets.append({"name": name, "size": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                           "browser_download_url": f"{self.url}/{version}/{name}"})
        return {"tag_name": "v" + version, "draft": False, "prerelease": False, "assets": assets, "body": "", "html_url": self.url, **flags}

    def profile(self, folder, version, channel=None):
        root = self.instances / folder
        (root / "mods").mkdir(parents=True)
        (root / "minecraftinstance.json").write_text(json.dumps({"name": folder, "manifest": {"name": "x", "version": version, "files": [{"projectID": 1, "fileID": 1}]}}))
        (root / "mods" / f"dingaloos_npcs-{version}.jar").write_text(f"dingaloos_npcs {version}")
        if channel:
            (root / ".dingbox-launcher").mkdir()
            (root / ".dingbox-launcher" / "state.json").write_text(json.dumps({"channel": channel}))
        return root

    def run_updater(self, *args):
        env = {**os.environ, "DINGPACK_API": self.url, "DINGPACK_REPO": "t/p", "DINGPACK_INSTANCES": str(self.instances)}
        done = subprocess.run(["cmd", "/c", str(SCRIPT), *args], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        return done.returncode, done.stdout + done.stderr

    def npcs(self, root):
        return [p.name for p in (root / "mods").glob("dingaloos_npcs-*.jar")]

    def test_default_follows_latest_and_leaves_unstable_alone(self):
        stable, unstable = self.profile(STABLE, "1.0.9"), self.profile(UNSTABLE, "1.1.0", "unstable")
        code, out = self.run_updater()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.npcs(stable), ["dingaloos_npcs-1.0.20.jar"])
        self.assertEqual(self.npcs(unstable), ["dingaloos_npcs-1.1.0.jar"])
        self.assertNotIn("/repos/t/p/releases?per_page=30", self.asked)
        self.assertIn("Newest version: 1.0.20", out)  # before 1.1.0: no "Alpha"

    def test_unstable_takes_the_newest_prerelease_and_leaves_stable_alone(self):
        stable, unstable = self.profile(STABLE, "1.0.9"), self.profile("Own name of Dingaloo", "1.0.20", "unstable")
        code, out = self.run_updater("/unstable")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.npcs(unstable), ["dingaloos_npcs-1.1.0.jar"])
        self.assertEqual(self.npcs(stable), ["dingaloos_npcs-1.0.9.jar"])
        self.assertIn("Done! Your profile is now on Alpha 1.1.0.", out)

    def test_pack_owned_settings_are_replaced_even_if_changed_here(self):
        owned, other = "config/craftpresence.json", "config/other.json"
        latest = self.release("1.0.20", extra=[(owned, b"new"), (other, b"new")])
        self.files["/repos/t/p/releases/latest"] = json.dumps(latest).encode()
        for name, record in (("first run", None), ("changed here", "old")):
            with self.subTest(name):
                root = self.profile(STABLE, "1.0.9") if record is None else self.instances / STABLE
                (root / "config").mkdir(exist_ok=True)
                for rel in (owned, other):
                    (root / rel).write_bytes(b"mine")
                if record:
                    lines = ["version 1.0.9", "cf 1:1"] + [f"file {hashlib.sha256(b'old').hexdigest()} {r}" for r in (owned, other)]
                    (root / "pack-updater" / "installed.txt").write_text("\n".join(lines))
                code, out = self.run_updater()
                self.assertEqual(code, 0, out)
                self.assertEqual((root / owned).read_bytes(), b"new")
                self.assertEqual((root / other).read_bytes(), b"mine")

    def test_the_wrong_kind_of_profile_is_never_touched(self):
        stable = self.profile(STABLE, "1.0.9", "stable")
        code, out = self.run_updater("/unstable")
        self.assertEqual((code, self.npcs(stable)), (1, ["dingaloos_npcs-1.0.9.jar"]), out)
        self.assertIn("no Unstable profile", out)
        stable.rename(self.instances / UNSTABLE)
        code, out = self.run_updater()
        self.assertEqual((code, self.npcs(self.instances / UNSTABLE)), (1, ["dingaloos_npcs-1.0.9.jar"]), out)
        self.assertIn("run me with /unstable", out)


if __name__ == "__main__":
    unittest.main()
