"""Read one saved investigation artifact and return a source-attributed JSON snapshot."""

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit

MAX_BYTES = 4 * 1024 * 1024
KINDS = {".md": "markdown", ".html": "html", ".htm": "html"}
MARKDOWN_LINK = re.compile(r'!?\[([^\]\n]*)\]\((?:<([^>\n]+)>|([^\s)]+))\)')
COMMIT = re.compile(r"[a-fA-F0-9]{40}\Z")
IDENTIFIER = re.compile(r"[a-zA-Z0-9_.-]+\Z")


def admissible_link(target):
    """Keep candidate citations and assets; callers resolve and authorize any further reads."""
    parsed = urlsplit(target)
    return (not parsed.scheme or parsed.scheme in {"http", "https"}) and len(target) <= 4096


class ReportHTML(HTMLParser):
    invisible = {"script", "style", "template", "noscript", "svg", "iframe", "object"}
    blocks = {"p", "div", "section", "article", "li", "tr", "pre", "blockquote",
              "h1", "h2", "h3", "h4", "h5", "h6", "figcaption", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.text = []
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attributes):
        if tag in self.invisible:
            self.hidden.append(tag)
        if self.hidden:
            return
        attrs = dict(attributes)
        if tag in self.blocks:
            self.text.append("\n")
        if tag == "a" and attrs.get("href") and admissible_link(attrs["href"]):
            self.anchor = {"kind": "link", "target": attrs["href"], "label": ""}
            self.links.append(self.anchor)
        if tag == "img" and attrs.get("src") and admissible_link(attrs["src"]):
            self.links.append({"kind": "image", "target": attrs["src"], "label": attrs.get("alt") or ""})

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
            return
        if tag == "a":
            self.anchor = None
        if tag in self.blocks:
            self.text.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)
            if self.anchor is not None:
                self.anchor["label"] += data


def local_artifact(reference, root):
    base = root.resolve(strict=True)
    path = Path(reference).expanduser()
    path = (path if path.is_absolute() else base / path).resolve(strict=True)
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError("Input must be a regular file inside the authorized source root.")
    return path


def bitbucket_source(reference, commit):
    parsed = urlsplit(reference)
    parts = [unquote(part) for part in parsed.path.removeprefix("/").split("/")]
    if (parsed.scheme != "https" or parsed.netloc != "bitbucket.org" or
            parsed.query or parsed.fragment or len(parts) < 5 or parts[2] != "src"):
        raise ValueError("Use a Bitbucket Cloud HTTPS file URL with workspace, repository, revision and path.")
    if any(not part or part in {".", ".."} or "/" in part or "\\" in part
           or any(ord(char) < 32 for char in part) for part in parts):
        raise ValueError("Bitbucket URL has an unsafe or ambiguous path.")
    workspace, repository, _, revision, *path = parts
    if not IDENTIFIER.fullmatch(workspace) or not IDENTIFIER.fullmatch(repository):
        raise ValueError("Bitbucket workspace or repository is invalid.")
    if not COMMIT.fullmatch(commit):
        raise ValueError("Supply the full commit SHA verified by the Bitbucket provider.")
    if COMMIT.fullmatch(revision) and revision.lower() != commit.lower():
        raise ValueError("The supplied commit disagrees with the URL.")
    if not COMMIT.fullmatch(revision):
        raise ValueError("Resolve the Bitbucket ref first and supply its commit-pinned file URL.")
    artifact = "/".join(path)
    pinned = "/".join(quote(part, safe="") for part in [workspace, repository, "src", commit.lower(), *path])
    return artifact, urlunsplit(("https", parsed.netloc, "/" + pinned, "", ""))


def inspect_bytes(data, name, source):
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Investigation artifact is empty or exceeds the inspection size limit.")
    kind = KINDS.get(Path(name).suffix.lower())
    if kind is None:
        raise ValueError("Expected a Markdown TASK, Markdown report, or HTML report.")
    text = data.decode("utf-8-sig")
    if kind == "html":
        parser = ReportHTML()
        parser.feed(text)
        parser.close()
        text = "\n".join(line.strip() for line in "".join(parser.text).splitlines() if line.strip())
        links = parser.links
    else:
        links = [
            {"kind": "image" if match[0].startswith("!") else "link",
             "label": match[1], "target": match[2] or match[3]}
            for match in MARKDOWN_LINK.finditer(text)
            if admissible_link(match[2] or match[3])
        ]
    return {"source": source, "sha256": sha256(data).hexdigest(), "format": kind,
            "text": text, "links": links}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="Local artifact path or commit-pinned Bitbucket file URL")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Authorized root for local reads")
    parser.add_argument("--commit", help="For Bitbucket, verified full SHA; read the provider's bytes from stdin")
    args = parser.parse_args()
    try:
        if args.commit:
            name, source = bitbucket_source(args.reference, args.commit)
            result = inspect_bytes(sys.stdin.buffer.read(MAX_BYTES + 1), name, source)
        else:
            path = local_artifact(args.reference, args.root)
            with path.open("rb") as stream:
                result = inspect_bytes(stream.read(MAX_BYTES + 1), path.name, str(path))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
