#!/usr/bin/env python3
"""
Automated static site validator for OpenGameStack-Launcher.github.io (opengamestack.org).

Checks:
1. Required site files and CNAME configuration.
2. HTML5 document structure, metadata, landmarks, skip links, and navigation consistency.
3. Internal relative link and asset path resolution across HTML and CSS files.
4. Accessibility (image alt attributes) and external link security (rel="noopener noreferrer").
5. Zero external dependencies, self-hosted fonts, no trackers/CDNs, and safe DOM rendering.
6. Landing page Dual-OS release links (Windows v0.3.0 .zip + Ubuntu LTS v0.3.0 .tar.gz direct release packages), engine notes, and canonical manifest naming.
7. Tool catalog static fallback parity against content/tools.json and repository.json (Dual-OS grouping, zero duplicate version badges).
8. Game studio dark CSS tokens (category accents, surface tokens) and editorial/catalog classes in site.css.
9. Dedicated /launcher/ page Dual-OS checks and hub navigation consistency.
10. Sitewide Launcher navigation, Substack footer links, and reframed Mission/Examples pages.
11. Canonical tool metadata schema integrity and zero-dependency builder parity across (version, platform).
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "CNAME",
    "index.html",
    "launcher/index.html",
    "mission/index.html",
    "tools/index.html",
    "examples/index.html",
    "tools/godot/index.html",
    "tools/gimp/index.html",
    "tools/krita/index.html",
    "tools/blender/index.html",
    "tools/audacity/index.html",
    "tools/git/index.html",
    "tools/vscodium/index.html",
    "content/tools.json",
    "scripts/build_content.py",
    "assets/css/site.css",
    "assets/fonts/fonts-local.css",
    "favicon.png",
    "logo.png",
    "assets/images/Godot.png",
    "assets/images/Blender.png",
    "assets/images/Krita.png",
    "assets/images/GIMP.png",
    "assets/images/Audacity.png",
    "assets/images/Git.png",
    "assets/images/VSCodium.png",
    "assets/images/pixelorama.png",
    "assets/images/libresprite.png",
    "assets/images/inkscape.svg",
    "assets/images/ldtk.svg",
    "assets/images/tiled.png",
    "assets/images/trenchbroom.png",
    "assets/images/material-maker.png",
    "assets/images/blockbench.png",
    "assets/images/armorpaint.png",
    "assets/images/lmms.png",
    "assets/images/ardour.png",
    "assets/images/sfxr.png",
]

CANONICAL_FROZEN_IDS = [
    "godot",
    "gimp",
    "krita",
    "blender",
    "audacity",
    "git",
    "vscodium",
]

CANONICAL_RADAR_IDS = [
    "pixelorama",
    "libresprite",
    "inkscape",
    "ldtk",
    "tiled",
    "trenchbroom",
    "material-maker",
    "blockbench",
    "armorpaint",
    "lmms",
    "ardour",
    "sfxr",
]

FORBIDDEN_EXTERNAL_PATTERNS = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "google-analytics.com",
    "googletagmanager.com",
    "connect.facebook.net",
    "doubleclick.net",
    "hotjar.com",
    "plausible.io",
    "unpkg.com",
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
]


class PageInspector(HTMLParser):
    """Collects structural elements, links, images, scripts, and IDs from an HTML file."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.has_doctype: bool = False
        self.html_lang: str | None = None
        self.has_charset_utf8: bool = False
        self.has_viewport: bool = False
        self.meta_description: str | None = None
        self.in_title: bool = False
        self.title_parts: list[str] = []
        self.has_skip_link: bool = False
        self.has_header: bool = False
        self.has_main_id: bool = False
        self.has_footer: bool = False
        self.ids: set[str] = set()
        self.links: list[tuple[int, str, str | None, str | None, list[str]]] = []
        self.stylesheets: list[tuple[int, str]] = []
        self.images: list[tuple[int, str | None, str | None]] = []
        self.scripts: list[tuple[int, str | None]] = []
        self.in_script: bool = False
        self.inline_scripts: list[str] = []
        self._current_script: list[str] = []
        self.has_catalog_container: bool = False
        self.catalog_tool_cards: int = 0
        self.catalog_tools: dict[str, list[str]] = {}
        self.catalog_version_rows: dict[str, list[dict[str, object]]] = {}
        self.catalog_tool_marks: list[str] = []
        self.catalog_tool_images: dict[str, tuple[int, str, str]] = {}
        self._current_card_icon: tuple[int, str, str] | None = None
        self._current_tool_id: str | None = None
        self._in_tool_id: bool = False
        self._in_version_tag: bool = False
        self._in_version_item: bool = False
        self._current_version_row: dict[str, object] | None = None
        self._in_version_link: bool = False
        self._current_version_link_meta: tuple[str, list[str], str | None] | None = None
        self._version_link_text_parts: list[str] = []
        self._tag_text_parts: list[str] = []

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower() == "doctype html":
            self.has_doctype = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): v for k, v in attrs}
        line, _ = self.getpos()

        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])

        if tag == "html":
            self.html_lang = attr_map.get("lang")
        elif tag == "meta":
            charset = attr_map.get("charset", "")
            if charset and charset.lower() == "utf-8":
                self.has_charset_utf8 = True
            name = (attr_map.get("name") or "").lower()
            content = (attr_map.get("content") or "").strip()
            if name == "viewport" and content:
                self.has_viewport = True
            elif name == "description" and content:
                self.meta_description = content
        elif tag == "title":
            self.in_title = True
        elif tag == "header":
            classes = (attr_map.get("class") or "").split()
            if "site-header" in classes:
                self.has_header = True
        elif tag == "main":
            if attr_map.get("id") == "main":
                self.has_main_id = True
        elif tag == "footer":
            classes = (attr_map.get("class") or "").split()
            if "site-footer" in classes:
                self.has_footer = True
        elif tag == "a":
            href = attr_map.get("href") or ""
            target = attr_map.get("target")
            rel = attr_map.get("rel")
            classes = (attr_map.get("class") or "").split()
            if "skip-link" in classes and href == "#main":
                self.has_skip_link = True
            self.links.append((line, href, target, rel, classes))
            if self._in_version_item:
                self._in_version_link = True
                self._current_version_link_meta = (href, classes, attr_map.get("data-platform"))
                self._version_link_text_parts = []
        elif tag == "link":
            rel_tokens = (attr_map.get("rel") or "").lower().split()
            href = attr_map.get("href") or ""
            if "stylesheet" in rel_tokens or "icon" in rel_tokens:
                self.stylesheets.append((line, href))
        elif tag == "img":
            self.images.append((line, attr_map.get("src"), attr_map.get("alt")))
            classes = (attr_map.get("class") or "").split()
            if "tool-icon" in classes:
                self._current_card_icon = (line, attr_map.get("src") or "", attr_map.get("alt") or "")
        elif tag == "script":
            self.scripts.append((line, attr_map.get("src")))
            self.in_script = True
            self._current_script = []
        elif tag == "section":
            if "data-catalog" in attr_map:
                self.has_catalog_container = True
        elif tag == "div":
            classes = (attr_map.get("class") or "").split()
            if "tool-card" in classes:
                self.catalog_tool_cards += 1
                self._current_card_icon = None
        elif tag == "h3":
            classes = (attr_map.get("class") or "").split()
            if "tool-id" in classes:
                self._in_tool_id = True
                self._tag_text_parts = []
        elif tag == "li":
            classes = (attr_map.get("class") or "").split()
            if "version-item" in classes and self._current_tool_id:
                self._in_version_item = True
                self._current_version_row = {
                    "version": "",
                    "release_links": [],
                    "archive_links": [],
                }
        elif tag == "span":
            classes = (attr_map.get("class") or "").split()
            if "version-tag" in classes:
                self._in_version_tag = True
                self._tag_text_parts = []
            if "tool-mark" in classes:
                mark_label = attr_map.get("aria-label") or ""
                if mark_label:
                    self.catalog_tool_marks.append(mark_label)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_script:
            self.in_script = False
            self.inline_scripts.append("".join(self._current_script))
            self._current_script = []
        elif tag == "h3" and self._in_tool_id:
            self._in_tool_id = False
            tid = "".join(self._tag_text_parts).strip().lower()
            self._current_tool_id = tid
            if tid and tid not in self.catalog_tools:
                self.catalog_tools[tid] = []
            if tid and tid not in self.catalog_version_rows:
                self.catalog_version_rows[tid] = []
            if tid and self._current_card_icon:
                self.catalog_tool_images[tid] = self._current_card_icon
            self._tag_text_parts = []
        elif tag == "span" and self._in_version_tag:
            self._in_version_tag = False
            ver = "".join(self._tag_text_parts).strip()
            if ver and self._current_tool_id:
                self.catalog_tools[self._current_tool_id].append(ver)
            if ver and self._current_version_row is not None:
                self._current_version_row["version"] = ver
            self._tag_text_parts = []
        elif tag == "a" and self._in_version_link:
            self._in_version_link = False
            link_text = "".join(self._version_link_text_parts).strip()
            if self._current_version_row is not None and self._current_version_link_meta is not None:
                href, classes, data_plat = self._current_version_link_meta
                if "release-link" in classes:
                    release_links = self._current_version_row["release_links"]
                    assert isinstance(release_links, list)
                    release_links.append((link_text, href))
                elif "archive-link" in classes:
                    archive_links = self._current_version_row["archive_links"]
                    assert isinstance(archive_links, list)
                    archive_links.append((link_text, href, data_plat))
            self._current_version_link_meta = None
            self._version_link_text_parts = []
        elif tag == "li" and self._in_version_item:
            self._in_version_item = False
            if self._current_tool_id and self._current_version_row is not None:
                self.catalog_version_rows.setdefault(self._current_tool_id, []).append(
                    self._current_version_row
                )
            self._current_version_row = None

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_script:
            self._current_script.append(data)
        if self._in_tool_id or self._in_version_tag:
            self._tag_text_parts.append(data)
        if self._in_version_link:
            self._version_link_text_parts.append(data)

    @property
    def title_text(self) -> str:
        return "".join(self.title_parts).strip()


class TestResults:
    """Tracks passed/failed checks and failure messages."""

    def __init__(self) -> None:
        self.passed: int = 0
        self.failed: int = 0
        self.failures: list[str] = []

    def expect(self, condition: bool, message: str) -> None:
        if condition:
            self.passed += 1
        else:
            self.failed += 1
            self.failures.append(message)


def discover_html_files(root: Path) -> list[Path]:
    html_files: list[Path] = []
    for path in sorted(root.rglob("*.html")):
        rel_parts = path.relative_to(root).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        html_files.append(path)
    return html_files


def discover_css_files(root: Path) -> list[Path]:
    css_files: list[Path] = []
    for path in sorted(root.rglob("*.css")):
        rel_parts = path.relative_to(root).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        css_files.append(path)
    return css_files


def find_sibling_repository_json() -> Path | None:
    """Finds sibling ogs-frozen-stacks/repository.json if present."""
    if REPO_ROOT.parent.name == ".worktrees":
        worktree_candidate = REPO_ROOT.parent.parent.parent / "ogs-frozen-stacks" / "repository.json"
        if worktree_candidate.is_file():
            return worktree_candidate
    candidate = REPO_ROOT.parent / "ogs-frozen-stacks" / "repository.json"
    if candidate.is_file():
        return candidate
    return None


def validate_required_files(results: TestResults) -> None:
    for rel_path in REQUIRED_FILES:
        full_path = REPO_ROOT / rel_path
        results.expect(
            full_path.is_file(),
            f"Missing required repository file: {rel_path}",
        )
        if full_path.is_file():
            curr = REPO_ROOT
            for part in Path(rel_path).parts:
                part_names = {f.name for f in curr.iterdir()}
                results.expect(
                    part in part_names,
                    f"Path component '{part}' of '{rel_path}' casing mismatch on disk",
                )
                curr = curr / part

    for rid in CANONICAL_RADAR_IDS:
        radar_dir = REPO_ROOT / "tools" / rid
        results.expect(
            not radar_dir.exists(),
            f"Tier-2 Radar tool '{rid}' must not have a dedicated subpage directory",
        )

    cname_path = REPO_ROOT / "CNAME"
    if cname_path.is_file():
        cname_value = cname_path.read_text(encoding="utf-8").strip()
        results.expect(
            cname_value == "opengamestack.org",
            f"CNAME must be 'opengamestack.org', found '{cname_value}'",
        )

    legacy_pages_dir = REPO_ROOT / "pages"
    results.expect(
        not legacy_pages_dir.exists(),
        "Legacy 'pages/' directory must be removed from repository",
    )

    legacy_manifesto_dir = REPO_ROOT / "manifesto"
    results.expect(
        not legacy_manifesto_dir.exists(),
        "Legacy 'manifesto/' directory must be removed from repository",
        )


def resolve_local_reference(source_file: Path, raw_ref: str) -> tuple[Path | None, str]:
    parsed = urlsplit(raw_ref)
    path_part = unquote(parsed.path)
    fragment = unquote(parsed.fragment)
    if not path_part:
        return source_file, fragment

    if path_part.startswith("/"):
        curr = REPO_ROOT
        parts = [p for p in path_part.lstrip("/").split("/") if p and p != "."]
    else:
        curr = source_file.parent.resolve()
        parts = [p for p in path_part.split("/") if p and p != "."]

    for part in parts:
        if part == "..":
            curr = curr.parent.resolve()
            continue
        if not curr.is_dir():
            return None, fragment
        children = {entry.name: entry for entry in curr.iterdir()}
        if part not in children:
            return None, fragment
        curr = children[part]

    if curr.is_dir() and (curr / "index.html").is_file():
        children = {entry.name: entry for entry in curr.iterdir()}
        if "index.html" in children:
            curr = children["index.html"]
        else:
            return None, fragment

    return curr.resolve(), fragment


LAUNCHER_WIN_RELEASE_URL = (
    "https://github.com/OpenGameStack-Launcher/ogs-launcher/releases/download/v0.3.0/OGS-Launcher-win64-0.3.0.zip"
)
LAUNCHER_LINUX_RELEASE_URL = (
    "https://github.com/OpenGameStack-Launcher/ogs-launcher/releases/download/v0.3.0/OGS-Launcher-linux-x86_64-0.3.0.tar.gz"
)
OBSOLETE_LAUNCHER_GENERIC_RELEASES_URL = (
    "https://github.com/OpenGameStack-Launcher/ogs-launcher/releases"
)


def validate_launcher_release_links(
    rel_name: str,
    content: str,
    inspector: PageInspector,
    results: TestResults,
) -> None:
    """Validates direct v0.3.0 Dual-OS release download links and labels on launcher entry pages."""
    win_download_links = [
        href for _, href, _, _, _ in inspector.links if href == LAUNCHER_WIN_RELEASE_URL
    ]
    linux_download_links = [
        href for _, href, _, _, _ in inspector.links if href == LAUNCHER_LINUX_RELEASE_URL
    ]
    generic_release_links = [
        href
        for _, href, _, _, _ in inspector.links
        if href.rstrip("/") == OBSOLETE_LAUNCHER_GENERIC_RELEASES_URL
    ]

    results.expect(
        len(win_download_links) >= 2,
        f"{rel_name}: Expected at least 2 links to '{LAUNCHER_WIN_RELEASE_URL}', found {len(win_download_links)}",
    )
    results.expect(
        len(linux_download_links) >= 2,
        f"{rel_name}: Expected at least 2 links to '{LAUNCHER_LINUX_RELEASE_URL}', found {len(linux_download_links)}",
    )
    results.expect(
        len(generic_release_links) == 0,
        f"{rel_name}: Generic '{OBSOLETE_LAUNCHER_GENERIC_RELEASES_URL}' download links must be replaced with direct v0.3.0 asset URLs (found {len(generic_release_links)})",
    )

    results.expect(
        content.count("Windows v0.3.0 (.zip)") >= 2,
        f"{rel_name}: Expected at least 2 'Windows v0.3.0 (.zip)' button labels",
    )
    results.expect(
        content.count("Ubuntu LTS v0.3.0 (.tar.gz)") >= 2,
        f"{rel_name}: Expected at least 2 'Ubuntu LTS v0.3.0 (.tar.gz)' button labels",
    )

    for obsolete_token in (
        "OGS-Launcher-win64-0.2.0.zip",
        "OGS-Launcher-linux-x86_64-0.2.0.tar.gz",
        "Windows v0.2.0 (.zip)",
        "Ubuntu LTS (.tar.gz)",
        "v0.2.0",
        "0.2.0",
    ):
        results.expect(
            obsolete_token not in content,
            f"{rel_name}: Obsolete launcher release reference '{obsolete_token}' must be removed",
        )


def validate_html_file(html_path: Path, results: TestResults) -> None:
    rel_name = html_path.relative_to(REPO_ROOT).as_posix()
    content = html_path.read_text(encoding="utf-8")

    inspector = PageInspector()
    inspector.feed(content)

    # 1. Core HTML5 & semantic structure checks
    results.expect(inspector.has_doctype, f"{rel_name}: Missing <!DOCTYPE html>")
    results.expect(
        inspector.html_lang == "en",
        f"{rel_name}: <html> must specify lang='en' (found {inspector.html_lang!r})",
    )
    results.expect(inspector.has_charset_utf8, f"{rel_name}: Missing <meta charset='UTF-8'>")
    results.expect(inspector.has_viewport, f"{rel_name}: Missing responsive <meta name='viewport'>")
    results.expect(
        bool(inspector.meta_description),
        f"{rel_name}: Missing or empty <meta name='description'>",
    )
    results.expect(bool(inspector.title_text), f"{rel_name}: Missing or empty <title>")
    results.expect(
        inspector.has_skip_link,
        f"{rel_name}: Missing <a class='skip-link' href='#main'> accessibility landmark",
    )
    results.expect(inspector.has_header, f"{rel_name}: Missing <header class='site-header'>")
    results.expect(inspector.has_main_id, f"{rel_name}: Missing <main id='main'> landmark")
    results.expect(inspector.has_footer, f"{rel_name}: Missing <footer class='site-footer'>")

    # 2. Zero-tracker / no third-party CDN check & typography check
    results.expect(
        "\u2014" not in content and "\u2013" not in content,
        f"{rel_name}: Em-dash (U+2014) or en-dash (U+2013) found in HTML content",
    )
    results.expect(
        "manifesto.html" not in content.lower() and "manifesto/" not in content.lower(),
        f"{rel_name}: Obsolete 'manifesto' route or file reference found in HTML content",
    )
    lower_content = content.lower()
    for pattern in FORBIDDEN_EXTERNAL_PATTERNS:
        results.expect(
            pattern not in lower_content,
            f"{rel_name}: Forbidden external dependency or tracker reference '{pattern}'",
        )

    # 3. External scripts check & safe DOM rendering
    for line, src in inspector.scripts:
        results.expect(
            src is None or not src.lower().startswith(("http://", "https://", "//")),
            f"{rel_name}:{line}: External <script src='{src}'> is prohibited",
        )
        if src:
            target, _ = resolve_local_reference(html_path, src)
            results.expect(
                target is not None and target.is_file(),
                f"{rel_name}:{line}: Script src '{src}' does not exist",
            )

    for script_body in inspector.inline_scripts:
        results.expect(
            ".innerHTML" not in script_body,
            f"{rel_name}: Inline script must not use .innerHTML (use safe DOM creation + textContent)",
        )

    # 4. Stylesheet & icon links
    for line, href in inspector.stylesheets:
        results.expect(
            not href.lower().startswith(("http://", "https://", "//")),
            f"{rel_name}:{line}: External stylesheet/icon '{href}' is prohibited",
        )
        target, _ = resolve_local_reference(html_path, href)
        results.expect(
            target is not None and target.is_file(),
            f"{rel_name}:{line}: Linked resource '{href}' does not exist",
        )

    # 5. Images: local file existence and non-empty alt text
    for line, src, alt in inspector.images:
        results.expect(bool(src), f"{rel_name}:{line}: <img> missing src attribute")
        results.expect(
            alt is not None and len(alt.strip()) > 0,
            f"{rel_name}:{line}: <img> missing non-empty alt attribute (src={src!r})",
        )
        if src and not src.lower().startswith(("http://", "https://", "data:")):
            target, _ = resolve_local_reference(html_path, src)
            results.expect(
                target is not None and target.is_file(),
                f"{rel_name}:{line}: Image src '{src}' does not exist",
            )

    # 6. Anchor links: internal path resolution and external rel="noopener noreferrer"
    for line, href, target_attr, rel_attr, classes in inspector.links:
        results.expect(bool(href), f"{rel_name}:{line}: <a> tag has empty href")
        if not href:
            continue

        if href.startswith(("mailto:", "tel:", "javascript:")):
            results.expect(
                not href.lower().startswith("javascript:"),
                f"{rel_name}:{line}: javascript: pseudo-links are prohibited",
            )
            continue

        if href.startswith(("http://", "https://", "//")):
            if target_attr == "_blank":
                rel_tokens = set((rel_attr or "").lower().split())
                results.expect(
                    {"noopener", "noreferrer"}.issubset(rel_tokens),
                    f"{rel_name}:{line}: External target='_blank' link '{href}' must include rel='noopener noreferrer'",
                )
            continue

        is_nav_or_cta = bool(
            set(classes).intersection(
                {"site-logo", "site-nav-link", "site-footer-link", "btn", "btn-outline"}
            )
        )
        if is_nav_or_cta:
            clean_href = href.split("?")[0].split("#")[0]
            results.expect(
                "index.html" not in href and not clean_href.endswith(".html"),
                f"{rel_name}:{line}: Clean URL violation in navigation/CTA link '{href}'. Clean directory URLs required (no .html or index.html).",
            )

        results.expect(
            "pages/" not in href,
            f"{rel_name}:{line}: Legacy 'pages/' reference in link '{href}'",
        )
        results.expect(
            "manifesto" not in href.lower(),
            f"{rel_name}:{line}: Legacy 'manifesto' reference in link '{href}'",
        )

        target_file, fragment = resolve_local_reference(html_path, href)
        results.expect(
            target_file is not None and target_file.is_file(),
            f"{rel_name}:{line}: Internal link '{href}' does not resolve to an existing file",
        )
        if target_file == html_path and fragment:
            results.expect(
                fragment in inspector.ids,
                f"{rel_name}:{line}: Internal anchor '#{fragment}' does not match any element id in {rel_name}",
            )

    # 7. Sitewide navigation and footer consistency checks
    depth = len(html_path.relative_to(REPO_ROOT).parts) - 1
    if rel_name == "index.html":
        expected_launcher_nav = "launcher/"
    elif rel_name == "launcher/index.html":
        expected_launcher_nav = "./"
    else:
        expected_launcher_nav = f"{'../' * depth}launcher/"
    nav_launcher_links = [
        href
        for _, href, _, _, classes in inspector.links
        if "site-nav-link" in classes and href == expected_launcher_nav
    ]
    results.expect(
        len(nav_launcher_links) >= 1,
        f"{rel_name}: Missing expected .site-nav link to '{expected_launcher_nav}'",
    )

    substack_url = "https://opengamestack.substack.com/"
    footer_substack_links = [
        (line, rel)
        for line, href, target, rel, classes in inspector.links
        if "site-footer-link" in classes and href == substack_url
    ]
    results.expect(
        len(footer_substack_links) >= 1,
        f"{rel_name}: Missing expected .site-footer-links link to '{substack_url}'",
    )
    for line, rel in footer_substack_links:
        rel_tokens = set((rel or "").lower().split())
        results.expect(
            {"noopener", "noreferrer"}.issubset(rel_tokens),
            f"{rel_name}:{line}: Substack footer link must include rel='noopener noreferrer'",
        )

    results.expect(
        "Dual-use technology for open simulation." not in content,
        f"{rel_name}: Obsolete footer tagline 'Dual-use technology for open simulation.' found",
    )
    results.expect(
        "Open-source tools and reproducible workflows for game creators." in content,
        f"{rel_name}: Missing updated footer tagline 'Open-source tools and reproducible workflows for game creators.'",
    )

    # 8. Landing page checks (Dual-OS Windows v0.3.0 .zip + Ubuntu LTS v0.3.0 .tar.gz direct release packages, manifest naming, Godot version)
    if rel_name == "index.html":
        validate_launcher_release_links(rel_name, content, inspector, results)
        for phrase in ("Ubuntu LTS", ".tar.gz", ".zip", "Windows"):
            results.expect(
                phrase in content,
                f"index.html: Missing Dual-OS platform phrase '{phrase}'",
            )
        results.expect(
            "ogs_stack.json" in content,
            "index.html: Missing canonical 'ogs_stack.json' manifest reference",
        )
        results.expect(
            "ogs_config.json" in content,
            "index.html: Missing canonical 'ogs_config.json' config reference",
        )
        results.expect(
            "Godot 4.7.2" in content,
            "index.html: Missing 'Godot 4.7.2' reference in launcher target description",
        )
        results.expect(
            "v0.1.5" not in content,
            "index.html: Obsolete v0.1.5 release reference found",
        )
        results.expect(
            "<code>stack.json</code>" not in content,
            "index.html: Obsolete 'stack.json' manifest naming found",
        )
        cta_mission_links = [
            href for _, href, _, _, _ in inspector.links if href == "mission/"
        ]
        results.expect(
            len(cta_mission_links) >= 1,
            "index.html: Missing hero/nav link to 'mission/'",
        )
        results.expect(
            "The Mission" in content,
            "index.html: Missing 'The Mission' CTA button text",
        )
        for required_link in [
            "launcher/",
            "tools/",
            "mission/",
            "examples/",
            "https://opengamestack.substack.com/",
        ]:
            has_link = any(href == required_link for _, href, _, _, _ in inspector.links)
            results.expect(
                has_link,
                f"index.html: Missing expected hub link to '{required_link}'",
            )

    if rel_name == "launcher/index.html":
        results.expect(
            inspector.title_text == "Launcher | Open Game Stack",
            f"launcher/index.html: Expected title 'Launcher | Open Game Stack', found '{inspector.title_text}'",
        )
        validate_launcher_release_links(rel_name, content, inspector, results)
        for phrase in ("Ubuntu LTS", ".tar.gz", "linux-x86_64", "Windows 10/11"):
            results.expect(
                phrase in content,
                f"launcher/index.html: Missing Dual-OS platform phrase '{phrase}'",
            )
        results.expect(
            "Godot 4.7.2" in content,
            "launcher/index.html: Missing 'Godot 4.7.2' reference in desktop runtime description",
        )
        results.expect(
            "ogs_stack.json" in content,
            "launcher/index.html: Missing canonical 'ogs_stack.json' manifest reference",
        )
        results.expect(
            "ogs_config.json" in content,
            "launcher/index.html: Missing canonical 'ogs_config.json' config reference",
        )

    if rel_name == "mission/index.html":
        results.expect(
            inspector.title_text == "Mission | Open Game Stack",
            f"mission/index.html: Expected title 'Mission | Open Game Stack', found '{inspector.title_text}'",
        )
        for anchor_id in ["sovereignty", "environment", "dual-use", "stability"]:
            results.expect(
                anchor_id in inspector.ids,
                f"mission/index.html: Missing expected section anchor id '{anchor_id}'",
            )

            has_index_link = any(
                href == f"#{anchor_id}" for _, href, _, _, _ in inspector.links
            )
            results.expect(
                has_index_link,
                f"mission/index.html: Missing .section-index link to '#{anchor_id}'",
            )
        results.expect(
            "indie" in content.lower() or "studios" in content.lower(),
            "mission/index.html: Missing indie/studio reframing in mission prose",
        )

    if rel_name == "examples/index.html":
        results.expect(
            inspector.title_text == "Examples | Open Game Stack",
            f"examples/index.html: Expected title 'Examples | Open Game Stack', found '{inspector.title_text}'",
        )
        results.expect(
            "class=\"grid\"" in content or "class='grid'" in content,
            "examples/index.html: Missing structured .grid container for project examples",
        )
        results.expect(
            "Sudoku" in content,
            "examples/index.html: Missing 'Sudoku' reference project card",
        )
        results.expect(
            "Letter Logic" in content,
            "examples/index.html: Missing 'Letter Logic' reference project card",
        )
        for tool_name in ["Godot", "Git", "Krita"]:
            results.expect(
                tool_name in content,
                f"examples/index.html: Missing tool stack badge reference '{tool_name}'",
            )
        for required_example_link in [
            "https://github.com/OpenGameStack/sudoku",
            "https://audrain.games/sudoku",
            "https://github.com/OpenGameStack/letter-logic",
            "https://audrain.games/letter-logic",
        ]:
            has_link = any(
                href == required_example_link for _, href, _, _, _ in inspector.links
            )
            results.expect(
                has_link,
                f"examples/index.html: Missing expected reference project link '{required_example_link}'",
            )

    # 9. Tool catalog static fallback parity and structure
    if rel_name == "tools/index.html":
        results.expect(
            inspector.has_catalog_container,
            "tools/index.html: Missing [data-catalog] section container",
        )
        results.expect(
            inspector.catalog_tool_cards == 19,
            f"tools/index.html: Expected 19 static fallback tool cards inside [data-catalog], found {inspector.catalog_tool_cards}",
        )

        expected_catalog_tools: dict[str, set[str]] = {
            "godot": {"4.7.2", "4.3"},
            "gimp": {"3.2.4"},
            "krita": {"5.3.3", "5.2.15"},
            "blender": {"5.2", "4.5.7"},
            "audacity": {"3.7.8", "3.7.7"},
            "git": {"2.56.0"},
            "vscodium": {"1.143.17232"},
            "pixelorama": set(),
            "libresprite": set(),
            "inkscape": set(),
            "ldtk": set(),
            "tiled": set(),
            "trenchbroom": set(),
            "material-maker": set(),
            "blockbench": set(),
            "armorpaint": set(),
            "lmms": set(),
            "ardour": set(),
            "sfxr": set(),
        }

        # Verify against sibling repository.json if present
        sibling_repo = find_sibling_repository_json()
        upstream_grouped: dict[str, dict[str, dict[str, str]]] = {}
        if sibling_repo and sibling_repo.is_file():
            try:
                repo_data = json.loads(sibling_repo.read_text(encoding="utf-8"))
                discovered_tools: dict[str, set[str]] = {}
                for tool in repo_data.get("tools", []):
                    tid = tool.get("id")
                    ver = tool.get("version")
                    plat = tool.get("platform") or "win64"
                    arch = tool.get("archive_url") or ""
                    if tid and ver:
                        discovered_tools.setdefault(tid, set()).add(ver)
                        upstream_grouped.setdefault(tid, {}).setdefault(ver, {})[plat] = arch
                for tid, vers in discovered_tools.items():
                    if tid in expected_catalog_tools:
                        expected_catalog_tools[tid] = vers
            except Exception:
                pass

        results.expect(
            set(inspector.catalog_tools.keys()) == set(expected_catalog_tools.keys()),
            f"tools/index.html: Static catalog tool IDs mismatch. Expected {sorted(expected_catalog_tools.keys())}, found {sorted(inspector.catalog_tools.keys())}",
        )

        for tool_id, expected_versions in expected_catalog_tools.items():
            actual_list = inspector.catalog_tools.get(tool_id, [])
            actual_versions = set(actual_list)
            results.expect(
                len(actual_list) == len(actual_versions),
                f"tools/index.html: Tool '{tool_id}' has duplicate .version-tag badges in card: {actual_list}",
            )
            results.expect(
                actual_versions == expected_versions,
                f"tools/index.html: Tool '{tool_id}' version mismatch. Expected {sorted(expected_versions)}, found {sorted(actual_versions)}",
            )

        # Verify grouped Dual-OS rows in static fallback cards against content/tools.json and upstream repository.json
        tools_json_path = REPO_ROOT / "content" / "tools.json"
        if tools_json_path.is_file():
            try:
                local_catalog = json.loads(tools_json_path.read_text(encoding="utf-8"))
                platform_order = {"win64": 0, "linux-x86_64": 1}
                platform_labels = {"win64": "Windows archive", "linux-x86_64": "Linux archive"}
                for tool_entry in local_catalog.get("tools", []):
                    if tool_entry.get("tier") != "frozen":
                        continue
                    tid = tool_entry.get("id", "")
                    grouped_expected: dict[str, dict[str, str]] = {}
                    for v_item in tool_entry.get("versions", []):
                        ver_str = v_item.get("version", "")
                        plat_str = v_item.get("platform") or "win64"
                        grouped_expected.setdefault(ver_str, {})[plat_str] = v_item.get("archive_url", "")

                    actual_rows = inspector.catalog_version_rows.get(tid, [])
                    results.expect(
                        len(actual_rows) == len(grouped_expected),
                        f"tools/index.html: Tool '{tid}' expected {len(grouped_expected)} grouped version rows, found {len(actual_rows)}",
                    )
                    rows_by_ver = {str(row.get("version", "")): row for row in actual_rows}
                    for ver_str, plat_urls in grouped_expected.items():
                        row = rows_by_ver.get(ver_str)
                        results.expect(
                            row is not None,
                            f"tools/index.html: Tool '{tid}' missing grouped row for version '{ver_str}'",
                        )
                        if not row:
                            continue
                        release_links = row.get("release_links", [])
                        archive_links = row.get("archive_links", [])
                        assert isinstance(release_links, list) and isinstance(archive_links, list)
                        results.expect(
                            len(release_links) == 1 and release_links[0][0] == "Official release page",
                            f"tools/index.html: Tool '{tid}' v{ver_str} must have exactly one 'Official release page' link",
                        )
                        expected_plats = sorted(plat_urls.keys(), key=lambda p: platform_order.get(p, 99))
                        expected_archive_pairs = [
                            (platform_labels[p], plat_urls[p], p) for p in expected_plats
                        ]
                        results.expect(
                            archive_links == expected_archive_pairs,
                            f"tools/index.html: Tool '{tid}' v{ver_str} archive links mismatch. "
                            f"Expected {expected_archive_pairs}, found {archive_links}",
                        )
                        if tid in upstream_grouped and ver_str in upstream_grouped[tid]:
                            results.expect(
                                plat_urls == upstream_grouped[tid][ver_str],
                                f"tools/index.html: Tool '{tid}' v{ver_str} platform archives differ from sibling repository.json",
                            )
            except Exception as exc:
                results.expect(False, f"tools/index.html: Failed Dual-OS static row check: {exc}")

        results.expect(
            len(inspector.catalog_tool_marks) == 0,
            f"tools/index.html: Unexpected .tool-mark monograms found: {inspector.catalog_tool_marks}",
        )

        for tool_id in expected_catalog_tools:
            results.expect(
                tool_id in inspector.catalog_tool_images,
                f"tools/index.html: Static catalog tool '{tool_id}' is missing a .tool-icon <img> element",
            )
            if tool_id in inspector.catalog_tool_images:
                icon_line, icon_src, icon_alt = inspector.catalog_tool_images[tool_id]
                results.expect(
                    bool(icon_src),
                    f"tools/index.html:{icon_line}: Tool '{tool_id}' icon missing src attribute",
                )
                results.expect(
                    bool(icon_alt and icon_alt.strip()),
                    f"tools/index.html:{icon_line}: Tool '{tool_id}' icon missing non-empty alt attribute",
                )
                target_img, _ = resolve_local_reference(html_path, icon_src)
                results.expect(
                    target_img is not None and target_img.is_file(),
                    f"tools/index.html:{icon_line}: Tool '{tool_id}' icon src '{icon_src}' does not exist",
                )
                if target_img and target_img.is_file():
                    parent_files = {f.name for f in target_img.parent.iterdir()}
                    results.expect(
                        target_img.name in parent_files,
                        f"tools/index.html:{icon_line}: Tool '{tool_id}' icon src '{icon_src}' casing mismatch on disk",
                    )

        combined_scripts = "\n".join(inspector.inline_scripts)
        for tool_id in expected_catalog_tools:
            escaped_tid = re.escape(tool_id)
            tool_pattern = re.compile(
                rf"(?:['\"]?{escaped_tid}['\"]?)\s*:\s*\{{[^}}]*image\s*:\s*['\"]([^'\"]+)['\"]",
                re.DOTALL,
            )
            match = tool_pattern.search(combined_scripts)
            results.expect(
                match is not None,
                f"tools/index.html: Inline toolDetails missing image property for '{tool_id}'",
            )
            if match:
                raw_img_path = match.group(1)
                target_img, _ = resolve_local_reference(html_path, raw_img_path)
                results.expect(
                    target_img is not None and target_img.is_file(),
                    f"tools/index.html: Inline toolDetails image '{raw_img_path}' for '{tool_id}' does not resolve to an existing file",
                )
                if target_img and target_img.is_file():
                    parent_files = {f.name for f in target_img.parent.iterdir()}
                    results.expect(
                        target_img.name in parent_files,
                        f"tools/index.html: Inline toolDetails image '{raw_img_path}' for '{tool_id}' casing mismatch on disk",
                    )

        # Validate accessible two-tier filter controls
        results.expect(
            "catalog-filters" in content,
            "tools/index.html: Missing .catalog-filters container",
        )
        for tier_val in ["all", "frozen", "radar"]:
            results.expect(
                f'data-filter-tier="{tier_val}"' in content,
                f"tools/index.html: Missing tier filter button for '{tier_val}'",
            )
        for cat_name in ["Engine", "2D", "3D", "Audio", "Level Design", "Code"]:
            results.expect(
                f'data-filter-cat="{cat_name}"' in content,
                f"tools/index.html: Missing category filter button for '{cat_name}'",
            )
        results.expect(
            'role="group"' in content,
            "tools/index.html: Missing accessible role='group' on filter groups",
        )
        results.expect(
            'aria-pressed="true"' in content and 'aria-pressed="false"' in content,
            "tools/index.html: Missing aria-pressed attributes on filter buttons",
        )

        # Validate profile links for Tier-1 frozen tools
        for fid in CANONICAL_FROZEN_IDS:
            expected_profile_link = f"./{fid}/"
            profile_links = [
                href
                for _, href, _, _, _ in inspector.links
                if href == expected_profile_link
            ]
            results.expect(
                len(profile_links) >= 1,
                f"tools/index.html: Missing profile link to '{expected_profile_link}' for Tier-1 tool '{fid}'",
            )
        results.expect(
            "./${toolId}/" in combined_scripts,
            "tools/index.html: Inline dynamic catalog script must generate profile link './${toolId}/'",
        )
        for js_token in ("win64", "linux-x86_64", "Windows archive", "Linux archive", "Official release page"):
            results.expect(
                js_token in combined_scripts,
                f"tools/index.html: Inline dynamic catalog script missing Dual-OS token '{js_token}'",
            )

    # 10. Dedicated tool profile pages (tools/<id>/index.html)
    tool_profile_prefix = "tools/"
    if (
        rel_name.startswith(tool_profile_prefix)
        and rel_name.endswith("/index.html")
        and rel_name != "tools/index.html"
    ):
        tool_id = rel_name[len(tool_profile_prefix) : -len("/index.html")]
        if tool_id in CANONICAL_FROZEN_IDS:
            validate_tool_profile_page(html_path, tool_id, content, inspector, results)


def validate_tool_profile_page(
    html_path: Path,
    tool_id: str,
    content: str,
    inspector: PageInspector,
    results: TestResults,
) -> None:
    rel_name = html_path.relative_to(REPO_ROOT).as_posix()
    tools_json_path = REPO_ROOT / "content" / "tools.json"
    if not tools_json_path.is_file():
        results.expect(False, f"{rel_name}: content/tools.json missing for profile validation")
        return

    try:
        data = json.loads(tools_json_path.read_text(encoding="utf-8"))
        tools = {t["id"]: t for t in data.get("tools", []) if isinstance(t, dict) and "id" in t}
    except Exception as exc:
        results.expect(False, f"{rel_name}: Failed to read content/tools.json: {exc}")
        return

    tool_data = tools.get(tool_id)
    if not tool_data:
        results.expect(False, f"{rel_name}: Tool '{tool_id}' not found in content/tools.json")
        return

    tname = tool_data.get("name", tool_id)
    expected_title = f"{tname} | Open Game Stack Tools"
    results.expect(
        inspector.title_text == expected_title,
        f"{rel_name}: Expected title '{expected_title}', found '{inspector.title_text}'",
    )

    # 4 required sections
    for sec_id in ["role", "launcher-integration", "vital-signs", "resources"]:
        results.expect(
            sec_id in inspector.ids,
            f"{rel_name}: Missing required section id '{sec_id}'",
        )

    # Breadcrumb back-link to catalog
    has_back_link = any(
        href == "../" and "back-link" in classes
        for _, href, _, _, classes in inspector.links
    )
    results.expect(
        has_back_link,
        f"{rel_name}: Missing breadcrumb back link to '../'",
    )

    # ogs_stack.json configuration snippet
    results.expect(
        "ogs_stack.json" in content,
        f"{rel_name}: Missing 'ogs_stack.json' manifest configuration snippet",
    )
    has_manifest_id = (
        f'&quot;id&quot;: &quot;{tool_id}&quot;' in content
        or f'"id": "{tool_id}"' in content
        or f"&quot;id&quot;: &quot;{tool_id}&quot;" in content
    )
    results.expect(
        has_manifest_id,
        f"{rel_name}: Missing tool id '{tool_id}' in ogs_stack.json configuration snippet",
    )

    # Exact version, platform, and SHA-256 parity with content/tools.json
    versions = tool_data.get("versions", [])
    results.expect(
        len(versions) > 0,
        f"{rel_name}: Tier-1 frozen tool '{tool_id}' must have at least one frozen version",
    )
    seen_vp: set[tuple[str, str]] = set()
    for ver in versions:
        v_str = ver.get("version", "")
        v_plat = ver.get("platform") or "win64"
        v_sha = ver.get("sha256", "")
        v_arch = ver.get("archive_url", "")
        v_exe = ver.get("executable_path", "")
        results.expect(
            v_plat in ("win64", "linux-x86_64"),
            f"{rel_name}: Unsupported platform {v_plat!r} in content/tools.json",
        )
        results.expect(
            (v_str, v_plat) not in seen_vp,
            f"{rel_name}: Duplicate (version, platform) key ({v_str!r}, {v_plat!r}) in content/tools.json",
        )
        seen_vp.add((v_str, v_plat))
        results.expect(
            v_str in content,
            f"{rel_name}: Missing frozen version tag '{v_str}'",
        )
        results.expect(
            v_plat in content,
            f"{rel_name}: Missing platform identifier '{v_plat}' for version '{v_str}'",
        )
        results.expect(
            v_sha in content,
            f"{rel_name}: Missing sha256 checksum '{v_sha}' for version '{v_str}' ({v_plat})",
        )
        if v_arch:
            has_arch_link = any(href == v_arch for _, href, _, _, _ in inspector.links)
            results.expect(
                has_arch_link,
                f"{rel_name}: Missing archive download link '{v_arch}' for version '{v_str}' ({v_plat})",
            )
        if v_exe:
            results.expect(
                v_exe in content,
                f"{rel_name}: Missing relative executable path '{v_exe}' for version '{v_str}' ({v_plat})",
            )

    if tool_id == "git":
        results.expect(
            "&quot;version&quot;: &quot;2.56.0&quot;" in content,
            f"{rel_name}: Git ogs_stack.json snippet must declare normalized version '2.56.0'",
        )
        results.expect(
            "&quot;version&quot;: &quot;2.56.0.4&quot;" not in content,
            f"{rel_name}: Git ogs_stack.json snippet must not reference unnormalized '2.56.0.4'",
        )

    # Parity with sibling repository.json if present
    sibling_repo = find_sibling_repository_json()
    if sibling_repo and sibling_repo.is_file():
        try:
            repo_data = json.loads(sibling_repo.read_text(encoding="utf-8"))
            for r_item in repo_data.get("tools", []):
                if r_item.get("id") == tool_id:
                    r_ver = r_item.get("version", "")
                    r_plat = r_item.get("platform") or "win64"
                    r_sha = r_item.get("sha256", "")
                    r_arch = r_item.get("archive_url", "")
                    r_exe = r_item.get("executable_path", "")
                    results.expect(
                        r_ver in content,
                        f"{rel_name}: Missing upstream version '{r_ver}' from repository.json",
                    )
                    results.expect(
                        r_plat in content,
                        f"{rel_name}: Missing upstream platform '{r_plat}' for version '{r_ver}' from repository.json",
                    )
                    results.expect(
                        r_sha in content,
                        f"{rel_name}: Missing upstream sha256 checksum '{r_sha}' for version '{r_ver}' ({r_plat}) from repository.json",
                    )
                    if r_exe:
                        results.expect(
                            r_exe in content,
                            f"{rel_name}: Missing upstream executable_path '{r_exe}' for version '{r_ver}' ({r_plat}) from repository.json",
                        )
                    if r_arch:
                        has_upstream_link = any(href == r_arch for _, href, _, _, _ in inspector.links)
                        results.expect(
                            has_upstream_link,
                            f"{rel_name}: Missing upstream archive link '{r_arch}' from repository.json",
                        )
        except Exception as exc:
            results.expect(False, f"{rel_name}: Error verifying parity against repository.json: {exc}")

    # Vital signs
    results.expect(
        tool_data.get("license", "") in content,
        f"{rel_name}: Missing license '{tool_data.get('license')}' in vital signs",
    )
    results.expect(
        any(href == tool_data.get("website_url") for _, href, _, _, _ in inspector.links),
        f"{rel_name}: Missing official website link '{tool_data.get('website_url')}'",
    )
    results.expect(
        any(href == tool_data.get("repo_url") for _, href, _, _, _ in inspector.links),
        f"{rel_name}: Missing source repository link '{tool_data.get('repo_url')}'",
    )

    # Resources
    for res in tool_data.get("resources", []):
        r_url = res.get("url", "")
        results.expect(
            any(href == r_url for _, href, _, _, _ in inspector.links),
            f"{rel_name}: Missing learning resource link '{r_url}'",
        )


def validate_css_file(css_path: Path, results: TestResults) -> None:
    rel_name = css_path.relative_to(REPO_ROOT).as_posix()
    content = css_path.read_text(encoding="utf-8")

    results.expect(
        "\u2014" not in content and "\u2013" not in content,
        f"{rel_name}: Em-dash (U+2014) or en-dash (U+2013) found in CSS file",
    )

    lower_content = content.lower()
    for pattern in FORBIDDEN_EXTERNAL_PATTERNS:
        results.expect(
            pattern not in lower_content,
            f"{rel_name}: Forbidden external dependency reference '{pattern}'",
        )

    url_pattern = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)")
    for match in url_pattern.finditer(content):
        raw_url = match.group(2).strip()
        if not raw_url or raw_url.startswith("data:"):
            continue
        results.expect(
            not raw_url.lower().startswith(("http://", "https://", "//")),
            f"{rel_name}: External CSS url('{raw_url}') is prohibited",
        )
        target, _ = resolve_local_reference(css_path, raw_url)
        results.expect(
            target is not None and target.is_file(),
            f"{rel_name}: CSS url('{raw_url}') does not resolve to an existing file",
        )


    if rel_name == "assets/css/site.css":
        required_surface_tokens = [
            "--bg-dark",
            "--bg-surface",
            "--card-bg",
            "--card-border",
        ]
        for token in required_surface_tokens:
            results.expect(
                token in content,
                f"{rel_name}: Missing required surface token '{token}'",
            )

        required_category_properties = [
            "--cat-engine",
            "--cat-2d",
            "--cat-3d",
            "--cat-audio",
            "--cat-level",
            "--cat-code",
        ]
        for prop in required_category_properties:
            results.expect(
                prop in content,
                f"{rel_name}: Missing required category custom property '{prop}'",
            )

        required_css_classes = [
            ".prose",
            ".article-body",
            ".catalog-filters",
            ".filter-btn",
            ".badge-tier-frozen",
            ".badge-tier-radar",
            ".spec-table",
            ".version-table",
            ".code-block",
            ".code-header",
            ".callout",
            ".version-item",
            ".archive-link",
            ".platform-cell",
        ]
        for cls in required_css_classes:
            results.expect(
                cls in content,
                f"{rel_name}: Missing required CSS class selector '{cls}'",
            )


def validate_tools_metadata_and_builder(results: TestResults) -> None:
    tools_json_path = REPO_ROOT / "content" / "tools.json"
    results.expect(tools_json_path.is_file(), "content/tools.json file must exist")
    if not tools_json_path.is_file():
        return

    # 1. Parse JSON
    try:
        data = json.loads(tools_json_path.read_text(encoding="utf-8"))
        results.expect(isinstance(data, dict), "content/tools.json root must be a JSON object")
    except Exception as exc:
        results.expect(False, f"content/tools.json failed to parse as valid JSON: {exc}")
        return

    # 2. Category checks
    categories = data.get("categories", [])
    results.expect(isinstance(categories, list), "content/tools.json 'categories' must be an array")
    expected_categories = {"Engine", "2D", "3D", "Audio", "Level Design", "Code"}
    found_categories = {c.get("name") for c in categories if isinstance(c, dict)}
    results.expect(
        expected_categories.issubset(found_categories),
        f"content/tools.json missing required categories. Expected {sorted(expected_categories)}, found {sorted(found_categories)}",
    )
    for cat in categories:
        if isinstance(cat, dict):
            for field in ("id", "name", "description", "accent_token"):
                results.expect(
                    bool(cat.get(field)),
                    f"content/tools.json category '{cat.get('name', 'unknown')}' missing or empty field '{field}'",
                )

    # 3. Tools checks
    tools = data.get("tools", [])
    results.expect(isinstance(tools, list), "content/tools.json 'tools' must be an array")
    results.expect(len(tools) >= 19, f"content/tools.json expected at least 19 tools, found {len(tools)}")

    expected_frozen = {"godot", "gimp", "krita", "blender", "audacity", "git", "vscodium"}
    expected_radar = {
        "pixelorama", "libresprite", "inkscape",
        "ldtk", "tiled", "trenchbroom",
        "material-maker", "blockbench", "armorpaint",
        "lmms", "ardour", "sfxr"
    }

    tools_by_id: dict[str, dict] = {}
    for tool in tools:
        if isinstance(tool, dict):
            tid = tool.get("id")
            if tid:
                tools_by_id[tid] = tool

    # Check Tier-1 frozen tools
    for fid in expected_frozen:
        results.expect(fid in tools_by_id, f"content/tools.json missing Tier-1 frozen tool '{fid}'")
        if fid in tools_by_id:
            tool = tools_by_id[fid]
            results.expect(
                tool.get("tier") == "frozen",
                f"content/tools.json tool '{fid}' must have tier='frozen' (found {tool.get('tier')!r})",
            )
            versions = tool.get("versions", [])
            results.expect(
                len(versions) > 0,
                f"content/tools.json Tier-1 tool '{fid}' must have at least one frozen version",
            )

    # Check Tier-2 radar tools
    for rid in expected_radar:
        results.expect(rid in tools_by_id, f"content/tools.json missing Tier-2 Ecosystem Radar tool '{rid}'")
        if rid in tools_by_id:
            tool = tools_by_id[rid]
            results.expect(
                tool.get("tier") == "radar",
                f"content/tools.json tool '{rid}' must have tier='radar' (found {tool.get('tier')!r})",
            )

    # Check required fields and HTTPS links across all tools
    required_fields = [
        "id", "name", "tier", "category", "tagline", "summary",
        "replaces", "strengths", "license", "website_url", "repo_url",
        "platforms", "resources"
    ]
    for tid, tool in tools_by_id.items():
        for field in required_fields:
            val = tool.get(field)
            has_val = bool(val) if not isinstance(val, (int, float)) else True
            results.expect(
                has_val,
                f"content/tools.json tool '{tid}' missing or empty required field '{field}'",
            )

        # Assert HTTPS URLs
        for url_field in ("website_url", "repo_url"):
            url = tool.get(url_field, "")
            results.expect(
                url.startswith("https://"),
                f"content/tools.json tool '{tid}' {url_field} must start with 'https://' (found {url!r})",
            )

        resources = tool.get("resources", [])
        for r_idx, res in enumerate(resources):
            if isinstance(res, dict):
                r_url = res.get("url", "")
                results.expect(
                    r_url.startswith("https://"),
                    f"content/tools.json tool '{tid}' resource {r_idx} url must start with 'https://' (found {r_url!r})",
                )

    # Parity against sibling repository.json if present (and standalone frozen entry count check)
    total_frozen_entries = sum(
        len(tools_by_id[fid].get("versions", []))
        for fid in expected_frozen
        if fid in tools_by_id
    )
    results.expect(
        total_frozen_entries == 18,
        f"content/tools.json expected 18 Dual-OS frozen version entries across Tier-1 tools, found {total_frozen_entries}",
    )

    sibling_repo = find_sibling_repository_json()
    if sibling_repo and sibling_repo.is_file():
        try:
            repo_data = json.loads(sibling_repo.read_text(encoding="utf-8"))
            repo_tools = repo_data.get("tools", [])
            results.expect(
                total_frozen_entries == len(repo_tools),
                f"content/tools.json total frozen entry count ({total_frozen_entries}) must match sibling repository.json ({len(repo_tools)})",
            )
            for repo_tool in repo_tools:
                rtid = repo_tool.get("id")
                rver = repo_tool.get("version")
                rplat = repo_tool.get("platform") or "win64"
                results.expect(
                    rtid in tools_by_id,
                    f"Sibling repository.json tool '{rtid}' missing from content/tools.json",
                )
                if rtid in tools_by_id:
                    tool_vers = {
                        (v.get("version"), v.get("platform") or "win64"): v
                        for v in tools_by_id[rtid].get("versions", [])
                        if isinstance(v, dict)
                    }
                    results.expect(
                        (rver, rplat) in tool_vers,
                        f"Sibling repository.json tool '{rtid}' version '{rver}' platform '{rplat}' missing from content/tools.json",
                    )
                    if (rver, rplat) in tool_vers:
                        match_ver = tool_vers[(rver, rplat)]
                        for key in ("category", "info_url", "archive_url", "sha256", "size_bytes", "executable_path"):
                            results.expect(
                                match_ver.get(key) == repo_tool.get(key),
                                f"Parity mismatch for '{rtid}' v{rver} ({rplat}) field '{key}': expected {repo_tool.get(key)!r}, found {match_ver.get(key)!r}",
                            )
                        results.expect(
                            (match_ver.get("platform") or "win64") == rplat,
                            f"Parity mismatch for '{rtid}' v{rver} platform: expected {rplat!r}, found {match_ver.get('platform')!r}",
                        )
        except Exception as exc:
            results.expect(False, f"Failed checking parity against sibling repository.json: {exc}")

    # 4. Content builder validator & rendered output parity integration
    builder_script = REPO_ROOT / "scripts" / "build_content.py"
    results.expect(builder_script.is_file(), "scripts/build_content.py must exist")
    if builder_script.is_file():
        try:
            if str(REPO_ROOT) not in sys.path:
                sys.path.insert(0, str(REPO_ROOT))
            from scripts.build_content import (
                render_catalog_static_html,
                render_tool_profile_page,
                validate_tools_metadata,
            )
            validation_errors = validate_tools_metadata(
                data,
                sibling_repo_path=sibling_repo if (sibling_repo and sibling_repo.is_file()) else None,
            )
            results.expect(
                len(validation_errors) == 0,
                f"scripts/build_content.py validate_tools_metadata reported errors: {validation_errors}",
            )
            tools_index_file = REPO_ROOT / "tools" / "index.html"
            if tools_index_file.is_file():
                tools_html = tools_index_file.read_text(encoding="utf-8").replace("\r\n", "\n")
                catalog_match = re.search(
                    r'<section class="catalog"[^>]*data-catalog>\n(.*?)\n        </section>',
                    tools_html,
                    re.DOTALL,
                )
                expected_catalog_html = render_catalog_static_html(data, base_url="..")
                results.expect(
                    catalog_match is not None and catalog_match.group(1) == expected_catalog_html,
                    "tools/index.html static [data-catalog] section is out of sync with scripts/build_content.py render_catalog_static_html()",
                )
            cat_map = {c.get("name"): c for c in categories if isinstance(c, dict)}
            for fid in sorted(expected_frozen):
                tool_obj = tools_by_id.get(fid)
                profile_file = REPO_ROOT / "tools" / fid / "index.html"
                if tool_obj and profile_file.is_file():
                    expected_profile = render_tool_profile_page(
                        tool_obj,
                        cat_map.get(tool_obj.get("category", ""), {"name": tool_obj.get("category", ""), "id": "general"}),
                        base_url="../..",
                    )
                    actual_profile = profile_file.read_text(encoding="utf-8").replace("\r\n", "\n")
                    results.expect(
                        actual_profile == expected_profile,
                        f"tools/{fid}/index.html is out of sync with scripts/build_content.py render_tool_profile_page()",
                    )
        except Exception as exc:
            results.expect(False, f"Failed to invoke scripts/build_content.py validation: {exc}")


def main() -> int:
    results = TestResults()

    validate_required_files(results)
    validate_tools_metadata_and_builder(results)

    html_files = discover_html_files(REPO_ROOT)
    results.expect(len(html_files) >= 12, f"Expected at least 12 HTML files, found {len(html_files)}")
    for html_file in html_files:
        validate_html_file(html_file, results)

    css_files = discover_css_files(REPO_ROOT)
    results.expect(len(css_files) >= 2, f"Expected at least 2 CSS files, found {len(css_files)}")
    for css_file in css_files:
        validate_css_file(css_file, results)

    total = results.passed + results.failed
    print(f"OGS Website Validation Summary: {total} checks run | tests passed: {results.passed} | tests failed: {results.failed}")
    if results.failures:
        print("\nFailures:")
        for failure in results.failures:
            print(f"  - [FAIL] {failure}")
        return 1

    print("All static website validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
