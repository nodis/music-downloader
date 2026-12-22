"""同名文件落盘策略解析测试（旧覆盖开关、升级同一文件与三种下拉策略）。"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

from task_manager import effective_file_policy  # noqa: E402


class EffectiveFilePolicyTest(unittest.TestCase):
    def test_configured_policy_passthrough(self):
        self.assertEqual(effective_file_policy("smart"), "smart")
        self.assertEqual(effective_file_policy("stop"), "stop")
        self.assertEqual(effective_file_policy("overwrite"), "overwrite")
        self.assertEqual(effective_file_policy(""), "smart")
        self.assertEqual(effective_file_policy(None), "smart")
        self.assertEqual(effective_file_policy(" STOP "), "stop")

    def test_legacy_overwrite_switch_forces_overwrite(self):
        self.assertEqual(effective_file_policy("smart", overwrite_existing=True), "overwrite")
        self.assertEqual(effective_file_policy("stop", overwrite_existing=True), "overwrite")

    def test_upgrade_same_path_forces_overwrite(self):
        old = str(Path("downloads") / "周杰伦" / "晴天.mp3")
        self.assertEqual(
            effective_file_policy("stop", replace_old_path=old, target_path=old), "overwrite")
        self.assertEqual(
            effective_file_policy("smart", replace_old_path=old,
                                  target_path=Path(old).resolve()), "overwrite")

    def test_upgrade_other_path_keeps_policy(self):
        old = str(Path("downloads") / "a" / "晴天.mp3")
        new = str(Path("downloads") / "b" / "晴天.flac")
        self.assertEqual(
            effective_file_policy("stop", replace_old_path=old, target_path=new), "stop")
        self.assertEqual(
            effective_file_policy("smart", replace_old_path=old, target_path=new), "smart")

    def test_no_upgrade_marker_keeps_policy(self):
        self.assertEqual(
            effective_file_policy("smart", replace_old_path="", target_path="x.mp3"), "smart")
        self.assertEqual(
            effective_file_policy("stop", replace_old_path="  ", target_path="x.mp3"), "stop")


if __name__ == "__main__":
    unittest.main()
