"""删除下载记录时删除音乐文件：多条成功记录共用同一文件时保留文件。"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

import models  # noqa: E402
import routes.api as api  # noqa: E402


class DeleteSongFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tmpdir = Path(self.tmp.name)
        models.init_db(None, str(self.tmpdir / "test.db"))
        self.out = (self.tmpdir / "downloads").resolve()
        self.out.mkdir(parents=True, exist_ok=True)
        models.Setting.set("output_dir", str(self.out))

    def tearDown(self):
        self.tmp.cleanup()

    def _song(self, sid, platform, path):
        with models.db_conn(write=True) as conn:
            conn.execute(
                "INSERT INTO songs (id, platform, name, artists, quality, file_path, "
                "file_size, status) VALUES (?, ?, '晴天', '周杰伦', 'lossless', ?, 10, 'success')",
                (sid, platform, str(path)),
            )

    def test_shared_file_kept_until_last_record_removed(self):
        p = self.out / "周杰伦" / "晴天.flac"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * 10)
        self._song("s1", "qq", p)
        self._song("s1", "netease", p)   # 另一平台沿用同一文件

        ok, err, kept = api._delete_song_file(str(p), "s1", "qq")
        self.assertEqual((ok, err, kept), (False, "", True))
        self.assertTrue(p.exists())

        # 删掉 qq 记录后，netease 成为最后一条引用，再删才真正删除文件
        with models.db_conn(write=True) as conn:
            models.delete_song(conn, "s1", "qq")
        ok, err, kept = api._delete_song_file(str(p), "s1", "netease")
        self.assertEqual((ok, err, kept), (True, "", False))
        self.assertFalse(p.exists())

    def test_single_record_file_deleted(self):
        p = self.out / "周杰伦" / "晴天.flac"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * 10)
        self._song("s1", "qq", p)
        ok, err, kept = api._delete_song_file(str(p), "s1", "qq")
        self.assertEqual((ok, err, kept), (True, "", False))
        self.assertFalse(p.exists())

    def test_missing_file_is_not_error(self):
        p = self.out / "none.flac"
        ok, err, kept = api._delete_song_file(str(p), "s1", "qq")
        self.assertEqual((ok, err, kept), (False, "", False))

    def test_outside_output_dir_refused(self):
        other = self.tmpdir / "outside.flac"
        other.write_bytes(b"x")
        ok, err, kept = api._delete_song_file(str(other), "s1", "qq")
        self.assertFalse(ok)
        self.assertIn("不在下载目录内", err)
        self.assertFalse(kept)
        self.assertTrue(other.exists())


if __name__ == "__main__":
    unittest.main()
