#!/usr/bin/env python3
"""Validate the sitemap and metadata of public, indexable HTML pages.
Run: python scripts/seo_predeploy_validator.py [site-root]
Only standard-library dependencies. No network requests.
"""
import json
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote, urljoin
from xml.etree import ElementTree as ET

ORIGIN = "https://burdeorenovaciones.cl"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.head = False
        self.in_title = False
        self.in_schema = False
        self.titles, self.descriptions, self.canonicals, self.schemas = [], [], [], []
        self.robots, self.h1 = [], 0
        self.images, self.links = [], []
        self.image_candidates = []
        self.base_href = None
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.anchors.add(a["id"])
        if tag == "a" and a.get("name"):
            self.anchors.add(a["name"])
        if tag == "head":
            self.head = True
        if tag == "h1":
            self.h1 += 1
        if tag == "img":
            self.images.append(a)
        if tag in ("img", "source") and a.get("srcset"):
            self.image_candidates.extend((f"{tag}[srcset]", candidate)
                                         for candidate in srcset_urls(a["srcset"]))
        if (tag == "link" and "preload" in (a.get("rel") or "").lower().split()
                and (a.get("as") or "").lower() == "image" and a.get("imagesrcset")):
            self.image_candidates.extend(("link[imagesrcset]", candidate)
                                         for candidate in srcset_urls(a["imagesrcset"]))
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if not self.head:
            return
        if tag == "base" and self.base_href is None and a.get("href") is not None:
            self.base_href = a["href"]
        if tag == "title":
            self.in_title = True
            self.titles.append("")
        if tag == "meta":
            n = (a.get("name") or "").lower()
            if n == "description":
                self.descriptions.append(a.get("content") or "")
            if n in ("robots", "googlebot"):
                self.robots.append(a.get("content") or "")
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
        if tag == "script" and a.get("type") == "application/ld+json":
            self.in_schema = True
            self.schemas.append("")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script":
            self.in_schema = False
        if tag == "head":
            self.head = False

    def handle_data(self, data):
        if self.in_title:
            self.titles[-1] += data
        if self.in_schema:
            self.schemas[-1] += data



def srcset_urls(value):
    """Yield candidate URLs following HTML's srcset token boundaries.

    This checks resource existence, not descriptor validity or browser selection.
    Commas inside URLs (notably data URLs) are not separators.
    """
    whitespace = " \t\n\f\r"
    i = 0
    while i < len(value):
        while i < len(value) and value[i] in whitespace + ",":
            i += 1
        start = i
        while i < len(value) and value[i] not in whitespace:
            i += 1
        candidate = value[start:i]
        if not candidate:
            break
        if candidate.endswith(","):
            candidate = candidate.rstrip(",")
            if candidate:
                yield candidate
            continue
        yield candidate
        # Skip the optional descriptor(s) until a comma outside parentheses.
        depth = 0
        while i < len(value):
            char = value[i]
            i += 1
            if char == "," and depth == 0:
                break
            if char == "(":
                depth += 1
            elif char == ")" and depth:
                depth -= 1


def target(root, url):
    path = unquote(urlsplit(url).path)
    p = (root / path.lstrip("/")).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Path outside site root")
    return p / "index.html" if p.is_dir() or path.endswith("/") else p


def blocks_indexing(values):
    return any(token.strip().lower() in ("noindex", "none")
               for value in values for token in value.split(","))


def main(root_arg="."):
    root = Path(root_arg).resolve()
    errors, warnings = [], []
    if not (root / "robots.txt").is_file():
        errors.append("Missing robots.txt")
    elif f"Sitemap: {ORIGIN}/sitemap.xml" not in (root / "robots.txt").read_text(encoding="utf-8"):
        errors.append("Missing sitemap reference in robots.txt")
    try:
        xml = ET.parse(root / "sitemap.xml")
        urls = [x.text.strip() for x in xml.findall("s:url/s:loc", NS) if x.text]
    except (OSError, ET.ParseError) as exc:
        print("FAIL:", exc)
        return 1
    if not urls or len(urls) != len(set(urls)):
        errors.append("Empty sitemap or duplicate URLs")
    titles, descriptions = {}, {}
    listed = set()
    anchor_cache = {}
    checked_links = checked_fragments = 0
    for url in urls:
        try:
            u = urlsplit(url)
            if (u.scheme, u.netloc) != ("https", "burdeorenovaciones.cl") or u.query or u.fragment:
                raise ValueError("Noncanonical domain or URL")
            path = target(root, url)
            listed.add(path)
            if not path.is_file():
                raise ValueError("Missing file")
            page = Page()
            page.feed(path.read_text(encoding="utf-8"))
            page.close()
        except (OSError, ValueError) as exc:
            errors.append(f"{url}: {exc}")
            continue
        if blocks_indexing(page.robots):
            errors.append(f"{url}: noindex in sitemap")
        for name, values, seen in (("title", page.titles, titles), ("description", page.descriptions, descriptions)):
            if len(values) != 1 or not values[0].strip():
                errors.append(f"{url}: expected one nonempty {name}")
            else:
                value = " ".join(values[0].split()).casefold()
                if value in seen:
                    warnings.append(f"{url}: duplicate {name} with {seen[value]}")
                seen[value] = url
        if page.canonicals != [url]:
            errors.append(f"{url}: canonical does not match sitemap: {page.canonicals}")
        if page.h1 != 1:
            warnings.append(f"{url}: {page.h1} H1 elements")
        for raw in page.schemas:
            try:
                json.loads(raw)
            except ValueError as exc:
                errors.append(f"{url}: invalid JSON-LD: {exc}")
        resource_base = urljoin(url, page.base_href or "")
        for img in page.images:
            src = img.get("src") or ""
            if "alt" not in img:
                warnings.append(f"{url}: image missing alt: {src}")
            if src and not src.startswith(("data:", "blob:")):
                full = urljoin(resource_base, src)
                if urlsplit(full).netloc == "burdeorenovaciones.cl":
                    p = target(root, full)
                    if not p.is_file():
                        errors.append(f"{url}: missing image {src}")
                    elif p.stat().st_size > 450 * 1024:
                        warnings.append(f"{url}: image over 450 KiB: {src}")
            if "data-full-src" in img:
                original = img.get("data-full-src") or ""
                try:
                    full = urljoin(resource_base, original)
                    resolved = urlsplit(full)
                    if (not original.strip() or resolved.scheme not in ("http", "https")
                            or resolved.netloc != "burdeorenovaciones.cl"):
                        raise ValueError("Expected a local image URL")
                    if not target(root, full).is_file():
                        raise ValueError("Missing original image")
                except (OSError, ValueError) as exc:
                    errors.append(f"{url}: invalid gallery original {original}: {exc}")
        for attribute, candidate in page.image_candidates:
            try:
                full = urljoin(resource_base, candidate)
                resolved = urlsplit(full)
                if resolved.scheme not in ("http", "https") or resolved.netloc != "burdeorenovaciones.cl":
                    continue
                p = target(root, full)
                if not p.is_file():
                    errors.append(f"{url}: missing image candidate {attribute}: {candidate}")
                elif p.stat().st_size > 450 * 1024:
                    warnings.append(f"{url}: image candidate over 450 KiB: {attribute}: {candidate}")
            except (OSError, ValueError) as exc:
                errors.append(f"{url}: invalid image candidate {attribute}: {candidate}: {exc}")
        for href in page.links:
            full = urljoin(resource_base, href)
            resolved = urlsplit(full)
            if resolved.scheme in ("http", "https") and resolved.netloc in ("burdeorenovaciones.cl", "www.burdeorenovaciones.cl"):
                checked_links += 1
                destination = target(root, full)
                if not destination.is_file():
                    errors.append(f"{url}: missing local link {href}")
                    continue
                # HTML fragments locate an id or a legacy named anchor. Empty and
                # browser-special top fragments are valid, as are text directives.
                fragment = unquote(resolved.fragment.split(":~:", 1)[0])
                if fragment and fragment.lower() != "top" and destination.suffix.lower() in (".html", ".htm"):
                    checked_fragments += 1
                    if destination not in anchor_cache:
                        linked_page = Page()
                        linked_page.feed(destination.read_text(encoding="utf-8"))
                        linked_page.close()
                        anchor_cache[destination] = linked_page.anchors
                    if fragment not in anchor_cache[destination]:
                        errors.append(f"{url}: missing local fragment {href}")
    for p in root.rglob("*.html"):
        if any(x in p.relative_to(root).parts for x in (".git", "node_modules", ".github", "prototype")) or p.resolve() in listed:
            continue
        page = Page()
        page.feed(p.read_text(encoding="utf-8"))
        if not blocks_indexing(page.robots):
            warnings.append(f"{p.relative_to(root)}: HTML not in sitemap")
    for msg in warnings:
        print("WARN:", msg)
    for msg in errors:
        print("FAIL:", msg)
    print(f"Internal links: {checked_links} | HTML fragments: {checked_fragments}")
    print(f"URLs: {len(urls)} | errors: {len(errors)} | warnings: {len(warnings)}")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
