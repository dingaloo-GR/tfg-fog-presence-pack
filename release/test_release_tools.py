"""Run: python release/test_release_tools.py   (needs Git Bash; reaches no network and no server)

Really runs server_update.sh, with a small invented server folder and stand-ins for systemctl and RCON.
"""

from datetime import datetime, timedelta
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import live  # noqa: E402
import publish  # noqa: E402
import stage  # noqa: E402



def window(minutes_until_locked: int, margin: int = 45) -> list[str]:
    """A nightly window whose script starts that many minutes from now and stops the servers 70 minutes later."""
    start = datetime.now() + timedelta(minutes=minutes_until_locked)
    return ["--window-locked-from", f"{start:%H:%M}", "--window-stop", f"{start + timedelta(minutes=70):%H:%M}", "--window-margin", str(margin)]


BARE_UPDATE = ["update", "--version", "9.9", "--at", "now", "--from-schema", "4"]
UPDATE = BARE_UPDATE + window(12 * 60)
flock = unittest.skipUnless(shutil.which("flock"), "needs flock (Linux)")


class ServerUpdate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "opt"
        mods = {m: m.replace("-", "_") for m in common.SERVER_MODS}
        jars = {}
        for m, prefix in mods.items():
            jars[m] = base / f"{prefix}-{'1.0' if m.endswith('technology') else '9.9'}.jar"
            jars[m].write_text(f"new {m}")
        self.rel = rel = SimpleNamespace(version="9.9", tag="v9.9", work=base / "work", assets=base / "assets", base_dir=base / "base",
                                         server_zip="server.zip", jars=jars,
                                         base_jars=lambda: {m: {"path": f"mods/{p}-1.0.jar"} for m, p in mods.items()})
        for d in (rel.work, rel.assets, rel.base_dir):
            d.mkdir()
        with zipfile.ZipFile(rel.base_dir / common.CONFIG["base"]["server_zip"], "w") as z:
            z.writestr("config/a.json", "old\r\n")
        with zipfile.ZipFile(rel.assets / rel.server_zip, "w") as z:
            z.writestr("config/a.json", "new\n")
            z.writestr("licenses/GPL-3.0.txt", "text\n")
            for m, jar in jars.items():
                z.write(jar, f"mods/{jar.name}")
        common.write_json(rel.work / "server_changes.json", {"config/a.json": "changed", "licenses/GPL-3.0.txt": "added"})
        with mock.patch.object(live, "say"):
            live.payload(rel)
        live.fake_server(rel, self.root)
        self.server = self.root / "server"

    def run_script(self, opts, **fake):
        code, text = live.simulate(self.rel, opts, dry=False, root=self.root, **fake)
        return code, text

    def jars(self):
        return sorted(p.name for p in (self.server / "mods").iterdir())

    def schema(self):
        return (self.server / "world/dingaloos_npcs/registry.1.dat").read_text().strip()

    def backups(self):
        return list((self.root / "backups").glob("pre-v9.9-*")) if (self.root / "backups").is_dir() else []

    def test_update_then_rollback(self):
        code, text = self.run_script(UPDATE)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.jars(), sorted(j.name for j in self.rel.jars.values()))  # no old jar left beside the new one
        self.assertEqual(self.schema(), "schema5")
        self.assertEqual((self.server / "config/a.json").read_text(), "new\n")
        backup, = self.backups()
        self.assertEqual((backup / "world/dingaloos_npcs/registry.1.dat").read_text().strip(), "schema4")
        self.assertIn("BACKUP OK", text)
        self.assertLess(text.index("BACKUP OK"), text.index("Removing the old jars"))

        code, again = self.run_script(UPDATE)
        self.assertNotEqual(code, 0)  # it would copy the converted world over the way back
        self.assertIn("already installed", again)

        code, text = self.run_script(["rollback", "--version", "9.9"])
        self.assertEqual(code, 0, text)
        self.assertEqual(self.schema(), "schema4")
        self.assertTrue(all(n.endswith("-1.0.jar") for n in self.jars()), self.jars())
        self.assertEqual((self.server / "config/a.json").read_bytes(), b"old\r\n")
        self.assertTrue((backup / "world/level.dat").is_file())  # the copy is still there

    def test_waits_until_nobody_is_connected(self):
        # looks: precheck 2, waiting 2, no answer, 0, last look 1 (somebody joined), waiting 1, 0, last look 0
        code, text = self.run_script([*UPDATE, "--check-every", "1", "--max-wait", "60"], FAKE_PLAYERS="2 2 x 0 1 1 0 0")
        self.assertEqual(code, 0, text)
        self.assertIn("players connected: 2. Waiting", text)
        self.assertIn("players connected: unknown. Waiting", text)
        self.assertIn("somebody joined in the meantime", text)
        self.assertEqual((self.root / "looks").read_text().strip(), "9")  # and one more after the start
        self.assertLess(text.rindex("nobody is connected"), text.index("systemctl stop"))

    def test_gives_up_when_players_stay(self):
        for players in ("3", "x"):
            code, text = self.run_script([*UPDATE, "--check-every", "61", "--max-wait", "1"], FAKE_PLAYERS=players)
            self.assertNotEqual(code, 0)
            self.assertIn("still not empty after 1 min", text)
            self.assertNotIn("systemctl stop", text)
            self.assertTrue((self.root / "running").exists())
            self.assertEqual(self.schema(), "schema4")

    @flock
    def test_only_one_run_at_a_time(self):
        lock = self.root / "staging/.release.lock"
        holder = common.subprocess.Popen(["flock", str(lock), "sleep", "30"])
        self.addCleanup(holder.kill)
        while common.subprocess.run(["flock", "-n", str(lock), "true"]).returncode == 0:
            time.sleep(0.05)
        code, text = self.run_script(UPDATE)
        self.assertNotEqual(code, 0)
        self.assertIn("another update or rollback is running", text)
        self.assertTrue(all(n.endswith("-1.0.jar") for n in self.jars()))

    def untouched(self, text):
        self.assertNotIn("systemctl stop", text)
        self.assertTrue(all(n.endswith("-1.0.jar") for n in self.jars()), self.jars())
        self.assertEqual(self.schema(), "schema4")
        self.assertEqual(self.backups(), [])

    def test_a_stopped_server_is_not_an_empty_one(self):
        (self.root / "running").unlink()
        code, text = self.run_script(UPDATE)
        self.assertEqual(code, 1, text)
        self.assertIn("does not count as empty", text)
        self.untouched(text)
        self.assertFalse((self.root / "running").exists())  # and it is not started behind somebody's back

    def test_server_stopped_while_waiting(self):
        for players in ("2 2 stop", "2 0 stop"):  # while players are on; and between the empty look and the last one
            (self.root / "looks").unlink(missing_ok=True)
            (self.root / "running").touch()
            code, text = self.run_script([*UPDATE, "--check-every", "59", "--max-wait", "1"], FAKE_PLAYERS=players)
            self.assertEqual(code, 1, text)
            self.assertIn("still not empty after 1 min (players: ", text)
            self.untouched(text)

    def test_keeps_clear_of_the_nightly_window(self):
        for minutes in (44, 1, -30):  # inside the margin; just before; its script is already warning players
            code, text = self.run_script(BARE_UPDATE + window(minutes))
            self.assertEqual(code, 75, text)
            self.assertIn("RESULT=NIGHTLY_WINDOW", text)
            self.assertNotIn("RESULT=FAILED", text)
            self.untouched(text)
            self.assertTrue((self.root / "running").exists())
        code, text = self.run_script(BARE_UPDATE + window(50))
        self.assertEqual(code, 0, text)

    NO_WAIT = ["--no-wait-empty", "--warn-seconds", "60"]
    WARNED = [f"say The server restarts for an update in {s} seconds." for s in (60, 30, 10)]

    def said(self):
        path = self.root / "said"
        return path.read_text().splitlines() if path.exists() else []

    def test_no_wait_warns_and_updates_with_players_on(self):
        (self.root / "bin/sleep").write_text('#!/usr/bin/env bash\necho "$1" >> "$DB_ROOT/slept"\n', newline="\n")
        code, text = self.run_script([*UPDATE, *self.NO_WAIT], FAKE_PLAYERS="3")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.said(), [*self.WARNED, "save-all"])
        self.assertEqual((self.root / "slept").read_text().split()[:3], ["30", "20", "10"])
        order = [text.index(x) for x in ("in 60 seconds", "in 10 seconds", "save-all", "systemctl stop", "BACKUP OK", "Removing the old jars", "HEALTH OK")]
        self.assertEqual(order, sorted(order))
        self.assertEqual(self.schema(), "schema5")
        backup, = self.backups()
        self.assertEqual((backup / "world/dingaloos_npcs/registry.1.dat").read_text().strip(), "schema4")
        code, text = self.run_script(["rollback", "--version", "9.9"])
        self.assertEqual(code, 0, text)
        self.assertEqual(self.schema(), "schema4")

    def test_no_wait_is_off_by_default(self):
        code, text = self.run_script([*UPDATE, "--check-every", "61", "--max-wait", "1"], FAKE_PLAYERS="3")
        self.assertEqual(code, 1, text)
        self.assertEqual(self.said(), [])
        self.untouched(text)

    def test_no_wait_keeps_every_other_stop(self):
        cases = (("nightly window", 75, BARE_UPDATE + window(30), {}), ("did not take the warning", 1, UPDATE, {"FAKE_MUTE": "1"}))
        for words, want, opts, fake in cases:
            code, text = self.run_script([*opts, *self.NO_WAIT], FAKE_PLAYERS="3", **fake)
            self.assertEqual(code, want, text)
            self.assertIn(words, text.replace("NIGHTLY WINDOW", "nightly window"))
            self.assertEqual(self.said(), [])
            self.untouched(text)
        (self.root / "running").unlink()
        code, text = self.run_script([*UPDATE, *self.NO_WAIT])
        self.assertEqual(code, 1, text)
        self.assertIn("does not count as empty", text)
        self.untouched(text)

    def test_no_wait_can_be_cancelled_during_the_warning(self):
        cancel = live.bash_path(self.rel.work / "live/cancel")
        (self.root / "bin/sleep").write_text(f'#!/usr/bin/env bash\ntouch "{cancel}"\n', newline="\n")
        code, text = self.run_script([*UPDATE, *self.NO_WAIT], FAKE_PLAYERS="3")
        self.assertEqual(code, 1, text)
        self.assertEqual(self.said(), [self.WARNED[0], "say The update was cancelled."])
        self.untouched(text)

    def test_no_wait_server_stopped_during_the_warning(self):
        (self.root / "bin/sleep").write_text('#!/usr/bin/env bash\nrm -f "$DB_ROOT/running"\n', newline="\n")
        code, text = self.run_script([*UPDATE, *self.NO_WAIT], FAKE_PLAYERS="3")
        self.assertEqual(code, 1, text)
        self.assertIn("somebody stopped the server", text)
        self.untouched(text)

    def test_no_wait_is_refused_where_it_does_not_belong(self):
        for opts, service, words in (([*UPDATE, *self.NO_WAIT], "second.service", "unstable server only"),
                                     (["rollback", "--version", "9.9", "--no-wait-empty"], "", "for update only"),
                                     ([*UPDATE, "--warn-seconds", "60"], "", "goes with"),
                                     *(([*UPDATE, "--no-wait-empty", "--warn-seconds", s], "", "must be 60 to 600") for s in ("5", "59", "601", "x", "060"))):
            for dry in (True, False):
                code, text = live.simulate(self.rel, opts, dry=dry, root=self.root, DB_SERVICE=service)
                self.assertEqual(code, 1, text)
                if not (service and not dry):  # a real run is refused one step earlier there
                    self.assertIn(words, text)
                self.assertEqual(self.said(), [])
                self.untouched(text)

    @flock
    def test_no_wait_is_refused_inside_and_beside_the_nightly_window(self):
        env = live.fake_env(self.rel, self.root)
        call = 'export PATH="$DB_ROOT/bin:$PATH"; exec 8> "$DB_NIGHTLY_LOCK"; flock -n 8; {} bash "$0" "$@"{}'
        for close, tail, code, words in (("", "", 1, "unstable server only"), ("", " 8<&-", 75, "it is running now")):
            p = common.subprocess.run(["bash", "-c", call.format(close, tail), str(self.rel.work / "live/server_update.sh"), *UPDATE, *self.NO_WAIT],
                                      env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            self.assertIn(words, p.stdout)
            self.assertEqual(self.said(), [])
            self.untouched(p.stdout)

    @flock
    def test_waits_for_the_lock_of_the_nightly_window(self):
        lock = self.root / "nightly.lock"
        holder = common.subprocess.Popen(["flock", str(lock), "sleep", "30"])
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)
        while not lock.exists() or common.subprocess.run(["flock", "-n", str(lock), "true"]).returncode == 0:
            time.sleep(0.05)
        code, text = self.run_script(UPDATE)
        self.assertEqual(code, 75, text)
        self.assertIn("it is running now", text)
        self.untouched(text)
        code, text = self.run_script(["rollback", "--version", "9.9"])
        self.assertEqual(code, 1, text)
        self.assertIn("nightly window is running", text)

    @flock
    def test_the_lock_is_free_while_waiting_and_held_while_working(self):
        # "flock -n" fails with 1 if the lock is taken; written down at every pause and at the copy
        note = 'flock -n "$DB_ROOT/nightly.lock" true && echo free >> "$DB_ROOT/seen" || echo held >> "$DB_ROOT/seen"\n'
        (self.root / "nightly.lock").touch()
        (self.root / "bin/sleep").write_text("#!/usr/bin/env bash\n" + note, newline="\n")
        code, text = self.run_script([*UPDATE, "--check-every", "1"], FAKE_PLAYERS="0 0 1 1 0")
        self.assertEqual(code, 0, text)  # joined at the last look, then waited, then went on
        seen = (self.root / "seen").read_text().split()
        self.assertEqual(seen[0], "free", seen)
        self.assertEqual(seen[-1], "held", seen)

    @flock
    def test_called_by_the_nightly_window(self):
        """As nightly_window.sh does it: it holds the lock on fd 8, stopped the server, and names folder and service."""
        (self.root / "running").unlink()
        env = {**live.fake_env(self.rel, self.root), "DB_SERVICE": "second.service"}
        script = self.rel.work / "live/server_update.sh"
        call = 'export PATH="$DB_ROOT/bin:$PATH"; {} bash "$0" update --version 9.9'
        def run(before):
            p = common.subprocess.run(["bash", "-c", call.format(before), str(script)], env=env, capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr
        code, text = run("")
        self.assertEqual(code, 1, text)
        self.assertIn("updated only by the nightly window", text)
        self.untouched(text)
        code, text = run('exec 8> "$DB_NIGHTLY_LOCK"; flock -n 8 || exit 9;')
        self.assertEqual(code, 0, text)
        self.assertIn("the nightly window stopped the server", text)
        self.assertIn("systemctl start second.service", text)
        self.assertNotIn("minecraft.service", text)
        self.assertEqual(self.jars(), sorted(j.name for j in self.rel.jars.values()))

    def test_folder_and_service_must_belong_together(self):
        for root, service in (("/opt/minecraft-stable", ""), ("/opt/minecraft", "minecraft-stable.service"), ("/tmp/x", "minecraft-stable.service")):
            env = {**live.fake_env(self.rel, self.root, dry=True), "DB_ROOT": root, "DB_SERVICE": service}
            p = common.subprocess.run([live.bash(), (self.rel.work / "live/server_update.sh").as_posix(), "health", "--version", "9.9"], env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertIn("is not the service of", p.stdout)

    def test_the_servers_own_copies_stay(self):
        for name in ("config/ftbbackups2.json", "server.properties"):
            for base in (self.rel.work / "live/files", self.server):
                (base / name).parent.mkdir(parents=True, exist_ok=True)
            (self.rel.work / "live/files" / name).write_text("pack\n", newline="\n")
            (self.server / name).write_text("server\n", newline="\n")
            with (self.rel.work / "live/settings.txt").open("a", newline="\n") as f:
                f.write(f"{common.sha(b'released before')} {common.sha(b'pack' + bytes([10]))} {name}\n")
        code, text = self.run_script([*UPDATE, "--overwrite-live", "server.properties"])
        self.assertEqual(code, 0, text)
        self.assertIn("keeping the live config/ftbbackups2.json", text)
        self.assertEqual((self.server / "config/ftbbackups2.json").read_text(), "server\n")
        self.assertEqual((self.server / "server.properties").read_text(), "pack\n")  # only because it was named

    def test_start_command_as_sent_to_the_server(self):
        """The real ssh command text, run by a shell here: detached, with its log, ending in RESULT=OK."""
        there = self.root / "staging/release-v9.9"
        shutil.copytree(self.rel.work / "live", there)
        env = live.fake_env(self.rel, self.root)
        command = live.start_command(there.as_posix(), "update", " ".join(UPDATE))
        if common.os.name == "nt":
            command = command.replace("setsid ", "")  # Git Bash has none
        common.subprocess.run([live.bash(), "-c", 'export PATH="$DB_ROOT/bin:$PATH"; ' + command], env=env, stdin=common.subprocess.DEVNULL, timeout=20)
        log = there / "update.log"
        for _ in range(300):
            if "RESULT=" in log.read_text(encoding="utf-8", errors="replace"):
                break
            time.sleep(0.1)
        self.assertIn("RESULT=OK", log.read_text(encoding="utf-8", errors="replace"))
        self.assertEqual(self.schema(), "schema5")

    def test_cancel_while_waiting(self):
        (self.rel.work / "live/cancel").touch()
        code, text = self.run_script(UPDATE, FAKE_PLAYERS="3")
        self.assertNotEqual(code, 0)
        self.assertIn("nothing was changed", text)
        self.assertNotIn("systemctl stop", text)

    def test_unsaved_world_stops_and_restarts_the_old_version(self):
        code, text = self.run_script(UPDATE, FAKE_NO_SAVE="1")
        self.assertNotEqual(code, 0)
        self.assertIn("world may be incomplete", text)
        self.assertTrue((self.root / "running").exists())
        self.assertEqual(self.schema(), "schema4")
        self.assertEqual(self.backups(), [])

    def test_a_bad_copy_stops_before_anything_is_replaced(self):
        (self.root / "bin/cp").write_text('#!/usr/bin/env bash\n/usr/bin/cp "$@"\nfor l in "$@"; do :; done\nrm -f "$l/region/r.0.0.mca"\n', newline="\n")
        (self.root / "bin/cp").chmod(0o755)
        code, text = self.run_script(UPDATE)
        self.assertNotEqual(code, 0)
        self.assertIn("the copy differs", text)
        self.assertTrue(all(n.endswith("-1.0.jar") for n in self.jars()))
        self.assertTrue((self.root / "running").exists())

    def test_safe_mode_is_a_failure_and_shows_the_way_back(self):
        code, text = self.run_script(UPDATE, FAKE_BROKEN="safemode")
        self.assertNotEqual(code, 0)
        self.assertIn("could not read the save", text)
        self.assertIn("rollback --version 9.9 --backup", text)

    def test_settings_changed_on_the_server_need_a_decision(self):
        (self.server / "config/a.json").write_text("tuned\n", newline="\n")
        code, text = self.run_script(UPDATE)
        self.assertNotEqual(code, 0)
        self.assertIn("changed on the server since the last release: config/a.json", text)
        self.assertTrue((self.root / "running").exists())
        code, text = self.run_script([*UPDATE, "--keep-live", "config/a.json"])
        self.assertEqual(code, 0, text)
        self.assertEqual((self.server / "config/a.json").read_text(), "tuned\n")

    def test_dry_run_changes_nothing(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        for opts in (UPDATE, ["rollback", "--version", "9.9"]):
            code, text = live.simulate(self.rel, opts, dry=True, root=self.root)
            self.assertEqual(code, 0, text)
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)

    def test_prunes_older_pre_v_backups_keeping_only_most_recent(self):
        broot = self.root / "backups"
        broot.mkdir(parents=True, exist_ok=True)
        old1 = broot / "pre-v1.2.0-20261227-073927"
        old2 = broot / "pre-v1.3.0-20261228-151659"
        restic = broot / "restic-repo"
        other = broot / "pre-0.13.21-fp16"
        marker = broot / "last-nightly.json"
        for d in (old1, old2, restic, other):
            d.mkdir()
            (d / "keep.txt").write_text("x", encoding="utf-8")
        marker.write_text("{}", encoding="utf-8")
        now = time.time()
        common.os.utime(old1, (now - 7200, now - 7200))
        common.os.utime(old2, (now - 3600, now - 3600))

        # Dry run must delete nothing.
        code, text = live.simulate(self.rel, UPDATE, dry=True, root=self.root)
        self.assertEqual(code, 0, text)
        self.assertTrue(old1.is_dir() and old2.is_dir() and restic.is_dir() and other.is_dir())

        # Real update prunes old1 before precheck and prunes old2 after HEALTH OK, leaving only the new pre-v9.9-* copy.
        code, text = self.run_script(UPDATE)
        self.assertEqual(code, 0, text)
        self.assertFalse(old1.exists())
        self.assertFalse(old2.exists())
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(sorted(p.name for p in broot.glob("pre-v*")), [self.backups()[0].name])
        # Non-pre-v* directories and files are never touched.
        self.assertTrue((restic / "keep.txt").is_file())
        self.assertTrue((other / "keep.txt").is_file())
        self.assertTrue(marker.is_file())


class Channels(unittest.TestCase):
    """The rules of RELEASE_CHANNELS.md, on an invented release folder and an invented approval record."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for d in ("work", "assets", "channels/state"):
            (base / d).mkdir(parents=True)
        self.state_file = base / "channels/state/state.json"
        common.write_json(base / "channels/channels.json", {"soak_hours": 24})
        jars = {}
        for m in common.MODS:
            jars[m] = Path(f"{m.replace('-', '_')}-9.9.jar")
            (base / "assets" / jars[m]).write_text(f"jar of {m}")
        self.old = "dingaloos-technology"  # the one CurseForge has already
        known = {m: {"file_id": 100 + i, "sha256": common.sha_file(base / "assets" / jars[m]) if m == self.old else "other"} for i, m in enumerate(common.MODS)}
        self.rel = common.Release.__new__(common.Release)
        self.rel.__dict__.update(version="9.9", tag="v9.9", channel="alpha", rehearsal=False, out=base, work=base / "work", assets=base / "assets", jars=jars,
                                 player_zip="P-9.9.zip", cf_zip="P-9.9-CF.zip", server_zip="S-9.9.zip", versions=lambda: {"pack_name": "Pack"})
        ours = common.crc.FIRST_PARTY
        with zipfile.ZipFile(self.rel.assets / self.rel.player_zip, "w") as z:
            z.writestr("manifest.json", json.dumps({"name": "Pack", "version": "9.9", "files": [{"projectID": 1, "fileID": 2, "required": True},
                                                                                              {"projectID": ours[self.old], "fileID": known[self.old]["file_id"], "required": True}]}))
            z.writestr("overrides/config/a.json", "a")
            for m in common.MODS:
                if m != self.old:
                    z.writestr(f"overrides/mods/{jars[m]}", f"jar of {m}")
        (self.rel.assets / "S-9.9.zip").write_text("server")
        (self.rel.assets / "PATCH_NOTES_v9.9.md").write_text("notes")
        sums = self.rel.assets / common.crc.SUMS
        sums.write_text("".join(f"{common.sha_file(p)}  {p.name}\n" for p in sorted(self.rel.assets.iterdir())), newline="\n")
        common.write_json(self.rel.work / "published.json", {"tag": "v9.9", "sums_sha256": common.sha_file(sums)})
        self.said = []
        for patch in (mock.patch.object(common, "CHANNELS", base / "channels"), mock.patch.object(publish, "say", self.said.append),
                      mock.patch.object(common, "say", self.said.append), mock.patch.dict(common.CONFIG, {"curseforge_files": known}),
                      mock.patch.object(common.subprocess, "run", side_effect=AssertionError("ran a command")),
                      mock.patch.object(publish.http.client, "HTTPSConnection", side_effect=AssertionError("connected")),
                      mock.patch.object(publish.urllib.request, "urlopen", side_effect=AssertionError("connected"))):
            patch.start()
            self.addCleanup(patch.stop)
        self.args = SimpleNamespace(execute=False, confirm=None, accept_open_items=-1, wait_minutes=0)

    def record(self, **entry):
        common.write_json(self.state_file, {"versions": {"9.9": {"decision": "approved", "decided_at": 1, "hours": 24.5, "curseforge": "waiting", **entry}}})

    def test_curseforge_needs_the_owners_approval(self):
        records = [None, "broken", {"versions": {}}, {"versions": {"9.8": {"decision": "approved", "decided_at": 1, "hours": 30}}}]
        records += [{"versions": {"9.9": {"decision": d, "decided_at": 1, "hours": 30}}} for d in (None, "rejected", "superseded", "seen")]
        records += [{"versions": {"9.9": {"decision": "approved", "decided_at": 1, "hours": 3}}}]
        for content in records:
            self.state_file.unlink(missing_ok=True)
            if content == "broken":
                self.state_file.write_text("{")
            elif content:
                common.write_json(self.state_file, content)
            before = self.state_file.read_bytes() if content else None
            for step in (publish.cf_mods, publish.cf_pack):
                for execute in (False, True):
                    with self.assertRaisesRegex(common.Stop, "not approved for stable"):
                        step(self.rel, SimpleNamespace(**{**vars(self.args), "execute": execute, "confirm": "9.9"}))
            self.assertEqual(self.state_file.read_bytes() if content else None, before)
            self.assertTrue(content or not self.state_file.exists())  # never made by us

    def test_curseforge_dry_run_after_the_approval(self):
        self.record()
        publish.cf_mods(self.rel, self.args)
        publish.cf_pack(self.rel, self.args)
        text = "\n".join(self.said)
        self.assertEqual(text.count("WOULD POST"), 5)  # three mods, player pack, server pack; not the unchanged mod
        self.assertEqual(text.count('"releaseType": "beta"'), 5)
        self.assertNotIn('"releaseType": "release"', text)
        self.assertNotIn('"releaseType": "alpha"', text)

    def test_curseforge_upload_rejects_non_beta_release_type(self):
        cf = publish.CurseForge(False)
        jar = self.rel.assets / "S-9.9.zip"
        for bad in ("release", "alpha", "", None):
            with self.assertRaisesRegex(common.Stop, "must use releaseType='beta'"):
                cf.upload(1877686, {"changelog": "notes", "releaseType": bad}, jar)
        self.assertEqual(cf.upload(1877686, {"changelog": "notes", "releaseType": "beta"}, jar), 0)

    def test_only_the_published_files_go_to_curseforge(self):
        self.record()
        (self.rel.assets / "S-9.9.zip").write_text("fixed a little")
        with self.assertRaisesRegex(common.Stop, "files changed since v9.9 was published: S-9.9.zip"):
            publish.cf_pack(self.rel, self.args)
        (self.rel.work / "published.json").unlink()
        with self.assertRaisesRegex(common.Stop, "not the folder"):
            publish.cf_mods(self.rel, self.args)

    def test_curseforge_zip_names_every_mod_and_holds_the_same_files(self):
        ids = {m: 50 + i for i, m in enumerate(common.MODS)}
        with zipfile.ZipFile(stage.curseforge_zip(self.rel, ids)) as z:
            self.assertEqual(sorted(z.namelist()), ["manifest.json", "overrides/config/a.json"])
            files = {f["projectID"]: f["fileID"] for f in json.loads(z.read("manifest.json"))["files"]}
        self.assertEqual(files, {1: 2, **{common.crc.FIRST_PARTY[m]: i for m, i in ids.items()}})

    def test_a_published_release_is_not_staged_again(self):
        with self.assertRaisesRegex(common.Stop, "a fix is a new version"):
            stage.stage(self.rel)

    def test_github_makes_a_prerelease(self):
        for name in ("Update-FogPack.cmd", "fogpack-index.txt", "pack-manifest.json", "DingBoxLauncher.exe", "Dingaloos-Server.zip"):
            (self.rel.assets / name).write_text("x")
        common.Outward.log.clear()
        with mock.patch.object(publish, "need_ready"):
            publish.github(self.rel, self.args)
        self.assertEqual(common.crc.unstable_command_problems(common.Outward.log), [])
        self.assertEqual(sum("--prerelease" in c for c in common.Outward.log), 2)

    def test_server_addresses_for_the_launcher(self):
        def found(**unstable):
            common.write_json(common.CHANNELS / "channels.json", {"unstable": {"game_port": 1111, **unstable}, "stable": {"game_port": 1112}})
            return common.server_addresses()

        self.assertEqual(found(), {})
        self.assertEqual(found(public_ip="192.0.2.1"), {"unstable": "192.0.2.1:1111"})
        self.assertEqual(found(public_ip="192.0.2.1", public_host="main.example"), {"unstable": "main.example:1111"})
        with self.assertRaises(common.Stop):
            found(public_host="main.example:1111 x")

    def test_live_targets_the_unstable_server_only(self):
        self.assertEqual(live.REMOTE, "/opt/minecraft")
        for path in common.HERE.glob("*.py"):
            if path.name != Path(__file__).name:
                self.assertNotIn("minecraft-stable", path.read_text(encoding="utf-8"), path.name)

    def test_the_window_settings_match_the_server_setup(self):
        ours = common.CONFIG["nightly_window"]
        there = common.WORKSPACE / "vps-ops/channels"
        if not there.is_dir():
            self.skipTest("no vps-ops here")
        self.assertEqual(ours["stop_at"], json.loads((there / "channels.json").read_text(encoding="utf-8"))["nightly"]["stop_at"])
        self.assertIn(f" {ours['locked_from']}:00 ", (there / "remote/dingbox-nightly.timer").read_text(encoding="utf-8"))
        script = (there / "remote/nightly_window.sh").read_text(encoding="utf-8")
        self.assertIn("/run/dingbox-nightly.lock", script)
        self.assertIn("/run/dingbox-nightly.lock", (common.HERE / "server_update.sh").read_text(encoding="utf-8"))


class Safety(unittest.TestCase):
    def test_line_endings_alone_are_no_change(self):
        self.assertEqual(stage.blend(b"a\r\nb\r\n", b"a\nb\n"), b"a\r\nb\r\n")
        self.assertEqual(stage.blend(b"a\r\nb\r\n", b"a\nc\n"), b"a\r\nc\r\n")
        self.assertEqual(stage.blend(None, b"a\r\n"), b"a\n")

    def test_execute_needs_the_version_and_never_a_rehearsal(self):
        rel = SimpleNamespace(rehearsal=False, version="9.9")
        with mock.patch.object(common, "say"):
            self.assertFalse(common.confirm(SimpleNamespace(execute=False, confirm=None), rel))
        self.assertTrue(common.confirm(SimpleNamespace(execute=True, confirm="9.9"), rel))
        with self.assertRaises(common.Stop):
            common.confirm(SimpleNamespace(execute=True, confirm="9.8"), rel)
        rel.rehearsal = True
        with self.assertRaises(common.Stop):
            common.confirm(SimpleNamespace(execute=True, confirm="9.9"), rel)

    def test_dry_run_starts_no_command_and_reads_no_token(self):
        with mock.patch.object(common.subprocess, "run", side_effect=AssertionError("ran")), mock.patch.object(common, "say"):
            common.Outward(False).run(["gh", "release", "create"])
        with mock.patch.dict(common.os.environ, {"CF_API_TOKEN": "not-a-real-token"}):
            self.assertEqual(publish.CurseForge(False)._token, "")

    def test_upload_without_token_fails_clearly(self):
        with mock.patch.dict(common.os.environ, {"CF_API_TOKEN": ""}):
            with self.assertRaisesRegex(common.Stop, "token is not loaded"):
                publish.CurseForge(True)

    @unittest.skipUnless(common.os.name == "nt", "Windows only")
    def test_wrapper_without_token_store_fails_clearly(self):
        # An empty home folder: the real token store is not looked at.
        with tempfile.TemporaryDirectory() as home:
            p = common.subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(common.HERE / "Upload-CurseForge.ps1"),
                                       "-Step", "cf-mods", "-Execute"], env={**common.os.environ, "USERPROFILE": home}, capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("CurseForge token could not be loaded", p.stdout + p.stderr)

    def test_a_cut_off_upload_is_not_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            jar, state = Path(tmp) / "x.jar", {}
            jar.write_text("x")
            rel = SimpleNamespace(work=Path(tmp), state=lambda: json.loads(json.dumps(state)), save_state=state.update)
            cut = SimpleNamespace(execute=True, upload=mock.Mock(side_effect=ConnectionResetError()))
            for expected_calls in (1, 1):
                with self.assertRaises(common.Stop):
                    publish.send_once(rel, cut, "mods", "m", 1, {}, jar)
                self.assertEqual(cut.upload.call_count, expected_calls)

    def test_config_holds_no_secret(self):
        text = (common.HERE / "config.json").read_text(encoding="utf-8").lower()
        for word in ("token", "password", "@gmail", "billing"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
