"""Offline checks for the catalog guide generator."""

import posixpath
import re
import unittest

if __package__:
    from . import maps
else:
    import maps


class DirectoryMaps(unittest.TestCase):
    def assert_browsable(self, sources, guides):
        self.assertNotIn("DIRECTORY.md", guides)
        self.assertFalse(sources.keys() & guides.keys())
        roots = set()
        for path in sources:
            pieces = path.split("/")
            roots.add(pieces[0] + "/DIRECTORY.md")
            for depth in range(1, len(pieces)):
                self.assertIn("/".join(pieces[:depth]) + "/DIRECTORY.md", guides)

        pending = list(roots)
        reached = set()
        while pending:
            path = pending.pop()
            if path in reached:
                continue
            reached.add(path)
            if path in sources:
                continue
            text = guides[path]
            folder = posixpath.dirname(path)
            self.assertLess(len(path), 170)
            self.assertLessEqual(len(text), 900)
            self.assertTrue(text.startswith(f"# `{folder}/`\n"))
            for link in re.findall(r"\]\(([^)]+)\)", text):
                target = posixpath.normpath(posixpath.join(folder, link))
                self.assertTrue(target in guides or target in sources, (path, link))
                pending.append(target)
        self.assertEqual(reached, guides.keys() | sources.keys())

    def test_descriptions_are_static_and_local(self):
        sources = {
            "trytond/modules/demo/core.py": (
                "raise RuntimeError('never run')\n"
                "class Entry:\n    __name__ = 'demo.entry'\n"
                "class Factory:\n    __name__ = make_name()\n"
            ),
            "trytond/modules/demo/tryton.cfg": "[tryton]\ndepends:\n    base\n    other\n",
            "trytond/modules/demo/view/card.xml": '<form><field name="owner"/></form>',
            "trytond/modules/demo/data.xml": '<tryton><record model="demo.tag"/></tryton>',
            "trytond/modules/demo/tests/example.rst": "=======\nExample\n=======\n",
            "django/apps/conf.py": "async def discover(): pass\n",
            "django_checkout/tests/.util.py": "class Fixture: pass\n",
        }
        guides = maps.generate(sources)
        self.assert_browsable(sources, guides)
        demo = guides["trytond/modules/demo/DIRECTORY.md"]
        self.assertIn("demo.entry, Factory", demo)
        self.assertIn("base, other", demo)
        self.assertIn("demo.tag", demo)
        self.assertNotIn("owner", demo)
        self.assertIn("owner", guides["trytond/modules/demo/view/DIRECTORY.md"])
        self.assertIn("Example", guides["trytond/modules/demo/tests/DIRECTORY.md"])
        self.assertIn("discover", guides["django/apps/DIRECTORY.md"])
        self.assertIn("Fixture", guides["django_checkout/tests/DIRECTORY.md"])

    def test_paginated_files_and_folders_are_reachable_and_stable(self):
        sources = {f"pkg/modules/section_{i:04}/__init__.py": "" for i in range(400)}
        sources.update({f"pkg/modules/file_{i:04}.py": "class Model: pass" for i in range(300)})
        guides = maps.generate(sources)
        self.assertIn("pkg/modules/DIRECTORY-1.md", guides)
        self.assert_browsable(sources, guides)
        self.assertEqual(guides, maps.generate(dict(reversed(list(sources.items())))))

    def test_unparseable_files_remain_linked_without_raw_content(self):
        sources = {
            "pkg/error.py": "class [injected](other.py)",
            "pkg/error.xml": '<!DOCTYPE data [<!ENTITY value "injected">]><data/>',
            "pkg/tryton.cfg": "invalid injected",
            "pkg/notes.txt": "injected",
        }
        guides = maps.generate(sources)
        self.assert_browsable(sources, guides)
        self.assertNotIn("injected", guides["pkg/DIRECTORY.md"])

    def test_unsafe_paths_and_collisions_are_rejected(self):
        for path in ("../bad.py", "pkg/../bad.py", "pkg/DIRECTORY.md", "a" * 158 + "/x.py"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                maps.generate({path: ""})


if __name__ == "__main__":
    unittest.main()
