"""Deployment-path checks for the GitHub Pages landing page."""

import re
from pathlib import Path
from urllib.parse import urljoin


REPO_ROOT = Path(__file__).resolve().parents[1]
PAGES_BASE = "https://harleycoops.github.io/AlbertaLidar/"
IMAGE_REFERENCE = re.compile(r"[\"'](/?docs/images/[^\"']+)[\"']")


def test_root_page_images_resolve_inside_the_project_pages_path():
    html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    image_paths = sorted(set(IMAGE_REFERENCE.findall(html)))

    assert image_paths, "index.html must expose at least one local image"

    escaped = {
        image_path: urljoin(PAGES_BASE, image_path)
        for image_path in image_paths
        if not urljoin(PAGES_BASE, image_path).startswith(PAGES_BASE)
    }
    assert not escaped, f"image URLs escape the GitHub Pages project path: {escaped}"

    missing = [
        image_path
        for image_path in image_paths
        if not (REPO_ROOT / image_path).is_file()
    ]
    assert not missing, f"image URLs do not map to tracked files: {missing}"
