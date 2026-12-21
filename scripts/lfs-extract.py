#!/usr/bin/env python3
"""Extract build commands from the LFS book (NOCHUNKS HTML) into JSON.

ConnectOS does not hand-copy LFS instructions: this tool reads the exact
LFS release the project is pinned to and emits every section that contains
user commands, in book order, together with the source tarball it builds.
The generated recipes are then reviewed and committed (see
documentation/BUILD-SYSTEM.md). Standard library only, so it runs on any host.

usage: lfs-extract.py BOOK.html WGET-LIST > lfs-sections.json
"""
import html
import json
import re
import sys
from html.parser import HTMLParser


class BookParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []          # list of dicts
        self.cur = None
        self.in_h2 = False
        self.h2_text = []
        self.pending_id = None
        self.in_pre = 0
        self.pre_buf = []
        self.chapter = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div" and a.get("class") == "chapter":
            self.chapter = a.get("id")
        if tag == "h2":
            self.in_h2 = True
            self.h2_text = []
            self.pending_id = None
        elif tag == "a" and self.in_h2 and a.get("id"):
            self.pending_id = a["id"]
        elif tag == "pre" and a.get("class") == "userinput":
            self.in_pre = 1
            self.pre_buf = []
        elif tag == "pre" and self.in_pre:
            self.in_pre += 1

    def handle_endtag(self, tag):
        if tag == "h2" and self.in_h2:
            self.in_h2 = False
            title = " ".join("".join(self.h2_text).split())
            self.cur = {"id": self.pending_id, "title": title, "blocks": []}
            self.sections.append(self.cur)
        elif tag == "pre" and self.in_pre:
            self.in_pre -= 1
            if self.in_pre == 0 and self.cur is not None:
                self.cur["blocks"].append("".join(self.pre_buf).strip("\n"))

    def handle_data(self, data):
        if self.in_h2:
            self.h2_text.append(data)
        if self.in_pre:
            self.pre_buf.append(data)


def tarball_for(title, tarballs):
    """Map 'Binutils-2.47 - Pass 1' -> 'binutils-2.47.tar.xz'."""
    m = re.match(r"^[\d.]+\s+(.+?)(?:\s+-\s+Pass\s+\d+)?$", title)
    if not m:
        return None
    name = m.group(1).strip().lower()
    for t in tarballs:
        if t.lower().startswith(name + ".tar") or t.lower().startswith(name + ".tgz"):
            return t
    # names whose tarball differs from the section title (e.g. "Libstdc++ from GCC")
    return None


def main():
    book, wget_list = sys.argv[1], sys.argv[2]
    tarballs = [l.strip().rsplit("/", 1)[-1] for l in open(wget_list) if l.strip()]
    p = BookParser()
    p.feed(open(book, encoding="utf-8").read())
    out = []
    for s in p.sections:
        if not s["blocks"] or not s["id"]:
            continue
        out.append({
            "id": s["id"],
            "title": s["title"],
            "tarball": tarball_for(s["title"], tarballs),
            "blocks": [html.unescape(b) for b in s["blocks"]],
        })
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
