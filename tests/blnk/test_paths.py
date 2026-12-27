"""Check shortcut targets without launching any applications."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from blnk import BLink


class TestPaths(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def shortcut(self, kind, path):
        shortcut = self.root / "shortcut.blnk"
        shortcut.write_text("[X-Blnk]\nType={}\nPath={}\n".format(kind, path))
        return BLink(path=str(shortcut))

    def test_quoted_file(self):
        target = self.root / "notes today.txt"
        target.touch()
        link = self.shortcut("File", '"{}"'.format(target))
        with patch.object(link, "_choose_app") as choose:
            link.run()
        choose.assert_called_once_with(str(target))

    def test_relative_file_with_spaces(self):
        target = self.root / "notes today.txt"
        target.touch()
        link = self.shortcut("File", target.name)
        self.assertEqual(link.getExec(key="Path"), (str(target), None))

    def test_directory_with_apostrophe(self):
        target = self.root / "Sam's projects"
        target.mkdir()
        link = self.shortcut("Directory", target.name)
        with patch("platform.system", return_value="Linux"), \
                patch.object(BLink, "_run_parts") as run:
            link.run()
        run.assert_called_once_with(["xdg-open", str(target)], check=True,
                                    cwd=str(target))

    def test_legacy_file_in_exec(self):
        target = self.root / "notes today.txt"
        target.touch()
        link = BLink(path=str(self.root / "old.blnk"), load=False)
        link.options.update(Type="File", Exec=target.name)
        with patch.object(link, "_choose_app") as choose:
            link.run()
        choose.assert_called_once_with(str(target))

    def test_application_keeps_arguments(self):
        link = BLink(path=str(self.root / "app.blnk"), load=False)
        link.options.update(Type="Application", Exec='editor --open "a b.txt"')
        with patch("platform.system", return_value="Linux"), \
                patch.object(BLink, "_run_parts") as run:
            link.run()
        run.assert_called_once_with(["editor", "--open", "a b.txt"],
                                    check=True, cwd=None)

    def test_unc_path(self):
        target = r"\\server\shared folder\notes.txt"
        link = self.shortcut("File", '"{}"'.format(target))
        with patch("platform.system", return_value="Windows"), \
                patch.object(link, "getAbs", return_value=target) as resolve, \
                patch("os.path.exists", return_value=True):
            self.assertEqual(link.getExec(key="Path"), (target, None))
        resolve.assert_called_once_with(target)
