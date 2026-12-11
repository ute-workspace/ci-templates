"""Every image in the docs and examples is referenced by digest, never a mutable tag."""
import pathlib
import re
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
SCANNED = ("docs", "examples")
IMAGE_LINE = re.compile(r"""^\s*(?:-\s*)?(?P<q>["']?)image(?P=q):\s*(?P<ref>\S+)""")
DIGEST_REF = re.compile(r"^[^\s@]+@sha256:(?:[0-9a-f]{64}|<digest>)$")


def unpinned_images(root):
    """Return `path:line: ref` for every `image:` line whose reference is not a digest."""
    found = []
    for directory in SCANNED:
        for path in sorted((root / directory).rglob("*")):
            if not path.is_file() or path.suffix not in {".md", ".yml", ".yaml"}:
                continue
            for number, line in enumerate(path.read_text().splitlines(), start=1):
                match = IMAGE_LINE.match(line)
                if match and not DIGEST_REF.match(match["ref"].strip("'\"")):
                    found.append(f"{path.relative_to(root)}:{number}: {match['ref']}")
    return found


class DocsImagePinsTest(unittest.TestCase):
    def test_repository_docs_pin_images_by_digest(self):
        self.assertEqual(unpinned_images(REPO), [])

    def test_mutable_tag_is_reported_with_file_and_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "docs").mkdir()
            (root / "examples").mkdir()
            (root / "docs" / "stack.md").write_text(
                "```yaml\nservices:\n  api:\n    image: example-api:latest\n```\n"
            )
            (root / "examples" / "ok.yml").write_text(
                "services:\n  api:\n    image: example-api@sha256:<digest>\n"
                "  db:\n    image: 'db@sha256:" + "a" * 64 + "'\n"
            )
            self.assertEqual(
                unpinned_images(root), ["docs/stack.md:4: example-api:latest"]
            )

    def test_tag_without_digest_and_bare_name_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "docs").mkdir()
            (root / "examples").mkdir()
            (root / "examples" / "c.yaml").write_text(
                "a:\n  image: nginx:1.27\nb:\n  - image: nginx\nc:\n  image: x@sha256:abc\n"
                "d:\n  'image': example-api:latest\ne:\n  \"image\": example-api:1\n"
            )
            self.assertEqual(
                unpinned_images(root),
                [
                    "examples/c.yaml:2: nginx:1.27",
                    "examples/c.yaml:4: nginx",
                    "examples/c.yaml:6: x@sha256:abc",
                    "examples/c.yaml:8: example-api:latest",
                    "examples/c.yaml:10: example-api:1",
                ],
            )


if __name__ == "__main__":
    unittest.main()
