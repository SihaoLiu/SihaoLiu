"""Refresh the reading list from the public, server-rendered bibliography."""

from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen


class SelectedPapers(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entries = []
        self.paper = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            if attrs.get("id", "").startswith("paper-") and "selected" in attrs.get("class", "").split():
                self.paper = {"venue": "", "title": "", "award": ""}
        elif self.paper is not None:
            if tag == "div" and attrs.get("class") == "venue":
                self.field = "venue"
            elif tag == "a":
                self.field = "title"
                self.paper["url"] = attrs["href"]
            elif tag == "em":
                self.field = "award"

    def handle_data(self, text):
        if self.field:
            self.paper[self.field] += text

    def handle_endtag(self, tag):
        if tag in ("div", "a", "em"):
            self.field = None
        if tag == "article" and self.paper is not None:
            paper = self.paper
            url = urlsplit(paper["url"])
            if url.scheme != "https" or not url.hostname or not paper["title"] or not paper["venue"]:
                raise ValueError("Incomplete or invalid public citation")
            title = f'<a href="{escape(paper["url"])}">{escape(paper["title"])}</a>'
            award = " &middot; " + escape(paper["award"]) if paper["award"] else ""
            self.entries.append(f'  <li>{title} &middot; <i>{escape(paper["venue"])}</i>{award}</li>')
            self.paper = None


def main():
    papers = SelectedPapers()
    with urlopen("https://sihao.me/", timeout=25) as response:
        papers.feed(response.read().decode("utf-8"))
    papers.close()
    if not papers.entries:
        raise ValueError("No selected papers found. Keeping the existing reading list.")
    readme = Path(__file__).resolve().parents[1] / "README.md"
    start, end = "<!-- papers:start -->", "<!-- papers:end -->"
    before, rest = readme.read_text().split(start)
    _, after = rest.split(end)
    listing = "\n".join(papers.entries)
    readme.write_text(f"{before}{start}\n<ul>\n{listing}\n</ul>\n{end}{after}")


if __name__ == "__main__":
    main()
