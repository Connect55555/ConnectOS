#!/usr/bin/env python3
"""Extract package data from the BLFS book (systemd, NOCHUNKS HTML) into JSON.

For every section with commands it records: id, title, download URL and MD5,
patch URLs, dependency ids (required / recommended / optional, from the
book's cross references) and the command blocks, tagged 'user' or 'root'
the way the book marks them. Standard library only.

usage: blfs-extract.py BLFS-BOOK.html > blfs-sections.json
"""
import json
import re
import sys
from html.parser import HTMLParser


PART_TITLE = re.compile(
    r"((Optional |Required )?Kernel Configuration|Configuring|Configuration Information|Config Files|"
    r"Installation of |Command Explanations|Contents|Introduction to |"
    r"Starting |Boot Script|Systemd Units?|Package Information|Additional Downloads)")


class BLFSParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.secs = []
        self.cur = None
        self.in_h2 = False
        self.h2_text = []
        self.h2_id = None
        self.pre = None            # 'user' | 'root' | None
        self.pre_depth = 0
        self.pre_buf = []
        self.dep = None            # 'required' | 'recommended' | 'optional'
        self.dep_depth = 0
        self.dep_after = None      # kind of an empty dependency <p> just closed
        self.dep_div = 0           # depth inside the list that follows it
        self.dep_start = 0         # dependency count when the <p> opened
        self.paren = 0
        self.h_tag = "h2"
        self.li_text = None
        self.li_links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "h2" or (tag == "h3" and cls == "sect2"):
            # h3 sub-sections are packages too (Python modules, fonts, Xorg
            # drivers); they are only kept if they carry a named anchor.
            self.in_h2, self.h2_text, self.h2_id = True, [], None
            self.h_tag = tag
        elif tag == "a" and self.in_h2 and a.get("id"):
            self.h2_id = a["id"]
        elif tag == "pre" and cls in ("userinput", "root") and self.cur is not None:
            self.pre, self.pre_depth, self.pre_buf = ("root" if cls == "root" else "user"), 1, []
        elif tag == "pre" and self.pre:
            self.pre_depth += 1
        elif tag == "p" and cls in ("required", "recommended", "optional") and self.cur is not None:
            self.dep, self.dep_depth, self.paren, self.dep_after = cls, 1, 0, None
            self.dep_start = len(self.cur["deps"][cls])
        elif tag == "div" and self.dep_div:
            self.dep_div += 1
        elif tag == "div" and self.dep_after and cls == "itemizedlist":
            # Mesa and others: an empty <p class="recommended"> followed by a
            # bulleted list, one dependency (and a remark) per item.
            self.dep, self.dep_div, self.paren = self.dep_after, 1, 0
            self.dep_after = None
        elif tag in ("h4", "h5", "pre") or (tag == "div" and self.dep_after):
            self.dep_after = None
        elif tag == "p" and self.dep:
            self.dep_depth += 1
        elif tag == "a" and self.dep and cls == "xref" and a.get("href", "").startswith("#"):
            # A reference inside parentheses is a remark ("(needed by X)"), not
            # a dependency of this package.
            if self.paren == 0:
                self.cur["deps"][self.dep].append(a["href"][1:])
        elif tag == "li" and self.cur is not None:
            self.li_text, self.li_links = [], []
            if self.dep_div:
                self.paren = 0     # each list item starts a new dependency
        elif tag == "a" and self.li_text is not None and cls == "ulink":
            self.li_links.append(a.get("href", "").strip())

    def handle_endtag(self, tag):
        if tag == self.h_tag and self.in_h2:
            self.in_h2 = False
            title = " ".join("".join(self.h2_text).split())
            if self.h_tag == "h3" and (not self.h2_id or re.fullmatch(r"id\d+", self.h2_id)):
                return      # ordinary sub-heading ("Installation of X"): same package
            # "Kernel Configuration", "Configuring X", "Installation of X" and
            # similar sub-headings are parts of the current package even when
            # they carry a named anchor (NetworkManager-kernel, fuse-config);
            # splitting there detached X's installation commands from X.
            if self.h_tag == "h3" and self.cur is not None and PART_TITLE.match(title):
                return
            self.cur = {"id": self.h2_id, "title": title, "url": None, "md5": None, "patches": [],
                        "deps": {"required": [], "recommended": [], "optional": [], "runtime": []},
                        "blocks": []}
            self.secs.append(self.cur)
        elif tag == "pre" and self.pre:
            self.pre_depth -= 1
            if self.pre_depth == 0:
                self.cur["blocks"].append({"as": self.pre, "text": "".join(self.pre_buf).strip("\n")})
                self.pre = None
        elif tag == "div" and self.dep_div:
            self.dep_div -= 1
            if self.dep_div == 0:
                self.dep = None
        elif tag == "p" and self.dep and not self.dep_div:
            self.dep_depth -= 1
            if self.dep_depth == 0:
                if len(self.cur["deps"][self.dep]) == self.dep_start:
                    self.dep_after = self.dep      # empty: a list may follow
                self.dep = None
        elif tag == "li" and self.li_text is not None:
            text = " ".join("".join(self.li_text).split())
            if self.cur["url"] is None and text.startswith("Download (HTTP):") and self.li_links:
                self.cur["url"] = self.li_links[0]
            elif self.cur["url"] is None and text.startswith("Download (FTP):") and self.li_links:
                self.cur["url"] = self.li_links[0]
            elif text.startswith("Download MD5 sum:") and self.cur["md5"] is None:
                m = re.search(r"[0-9a-f]{32}", text)
                self.cur["md5"] = m.group(0) if m else None
            elif re.match(r"(Required|Recommended|Optional)\s+patch", text) and self.li_links:
                # all kinds are recorded; the generator fetches the ones a
                # package's commands actually apply
                self.cur["patches"].append(self.li_links[0])
            elif self.li_links:
                # other additional downloads (documentation, data or helper
                # tarballs such as glib2's gobject-introspection): recorded so
                # the generator can fetch the ones the commands reference
                for u in self.li_links:
                    if re.search(r"\.(tar\.\w+|tgz|zip|patch(\.\w+)?|lock|gz|xz|bz2)$", u) \
                            and u != self.cur["url"] and u not in self.cur["patches"]:
                        self.cur["patches"].append(u)
            self.li_text = None

    def handle_data(self, data):
        if self.in_h2:
            self.h2_text.append(data)
        if self.pre:
            self.pre_buf.append(data)
        if self.dep:
            # "X (runtime)" is needed only at run time: not a build-order edge.
            if re.match(r"\s*\(runtime", data) and self.cur["deps"][self.dep]:
                self.cur["deps"]["runtime"].append(self.cur["deps"][self.dep].pop())
            self.paren = max(0, self.paren + data.count("(") - data.count(")"))
        if self.li_text is not None:
            self.li_text.append(data)


def main():
    p = BLFSParser()
    p.feed(open(sys.argv[1], encoding="utf-8").read())
    out = []
    for s in p.secs:
        if not s["id"]:
            continue
        for k in s["deps"]:
            s["deps"][k] = list(dict.fromkeys(s["deps"][k]))   # dedupe, keep order
        out.append(s)
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
