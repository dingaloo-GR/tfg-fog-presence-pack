"""Run: python versioning/test_required_assets.py"""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_release_channels as crc  # noqa: E402

GOOD = ["Update-FogPack.cmd", "fogpack-index.txt", "pack-manifest.json", "DingBoxLauncher.exe", "SHA256SUMS.txt",
        "Dingaloos-Civilization-9.9.zip", "Dingaloos-Civilization-Server-9.9.zip", "dingaloos_npcs-9.9.jar",
        "dingaloos_technology-1.0.jar", "dingaloos_gregtech_adjustments-9.9.jar", "dingaloos_optimizations-9.9.jar"]


class RequiredAssets(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(crc.missing_assets(GOOD), [])

    def test_each_one_is_needed(self):
        for name in GOOD:
            self.assertEqual(len(crc.missing_assets(n for n in GOOD if n != name)), 1, name)

    def test_v1_0_20_would_have_failed(self):
        published = ["pack-manifest.json", "DingBoxLauncher.exe", "dingaloos_npcs-1.0.15.jar", "Dingaloos-Civilization-Server-1.0.20.zip"]
        missing = crc.missing_assets(published)
        for name in ("Update-FogPack.cmd", "fogpack-index.txt", "the player pack zip"):
            self.assertIn(name, missing)

    def test_every_licence_text_must_ship(self):
        on_disk = {"licenses/" + p.name for p in (crc.REPO / "licenses").iterdir()}
        self.assertEqual(set(crc.notice_files()), on_disk | {"LICENSE", "THIRD_PARTY_NOTICES.md"})

    def test_a_release_for_unstable_must_be_a_prerelease(self):
        good = {"isDraft": False, "isPrerelease": True}
        self.assertEqual(crc.prerelease_problems(good, "v9.8", "v9.9"), [])
        self.assertEqual(len(crc.prerelease_problems({"isDraft": False, "isPrerelease": False}, "v9.9", "v9.9")), 2)
        self.assertEqual(len(crc.prerelease_problems({**good, "isDraft": True}, "v9.8", "v9.9")), 1)

    def test_commands_of_an_unstable_release(self):
        good = ["gh release create v9.9 --draft --prerelease --latest=false", "gh release edit v9.9 --draft=false --prerelease --latest=false"]
        self.assertEqual(crc.unstable_command_problems(good), [])
        for bad in ("gh release edit v9.9 --draft=false --latest", "gh release edit v9.9 --prerelease=false --latest=false",
                    "POST https://minecraft.curseforge.com/api/projects/1/upload-file", "ssh host systemctl stop minecraft-stable.service",
                    "ssh host 'echo 9.9 > /opt/x/staging/pending-update'"):
            self.assertTrue(crc.unstable_command_problems([*good, bad]), bad)
        self.assertTrue(crc.unstable_command_problems([]))

    def test_each_own_mod_once_and_the_right_jar(self):
        known = {"file_id": 7, "sha256": "old"}
        self.assertIsNone(crc.own_mod_problem("m", [7], {}, "old", known))
        self.assertIsNone(crc.own_mod_problem("m", [], {"mods/m-2.jar": "new"}, "new", known))
        for ids, inside, jar in (([7], {}, "new"), ([8], {}, "old"), ([], {}, "new"), ([7], {"mods/m-2.jar": "new"}, "new"), ([], {"mods/m-2.jar": "x"}, "new")):
            self.assertIsNotNone(crc.own_mod_problem("m", ids, inside, jar, known))


if __name__ == "__main__":
    unittest.main()
