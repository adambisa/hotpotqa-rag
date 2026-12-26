"""Turn open-access guideline papers into passages for the RAG (one JSON object per line)."""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

STORE = "https://pmc-oa-opendata.s3.amazonaws.com"
PAPERS = {
    "PMC7038611": "procedure",
    "PMC7066763": "procedure",
    "PMC9052489": "procedure",
    "PMC7649060": "next_step",
    "PMC4860770": "next_step",
    "PMC11211236": "next_step",
}
SKIP = re.compile(
    r"^(abbreviations?|acknowledg|author|funding|competing|declaration|ethic|consent|availab|publisher|references|supplement|conflict|credit)",
    re.I,
)
MAX_WORDS = 180


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def clean(node):
    copy = ET.fromstring(ET.tostring(node))
    for parent in copy.iter():
        for child in list(parent):
            if child.tag in {"xref", "tex-math", "graphic", "inline-graphic"}:
                keep = "" if child.get("ref-type") == "bibr" or child.tag != "xref" else "".join(child.itertext())
                siblings = list(parent)
                i = siblings.index(child)
                text = keep + (child.tail or "")
                if i:
                    siblings[i - 1].tail = (siblings[i - 1].tail or "") + text
                else:
                    parent.text = (parent.text or "") + text
                parent.remove(child)
    text = re.sub(r"\s+", " ", "".join(copy.itertext()))
    text = re.sub(r"\s*[\[(][\s,;–-]*[\])]", "", text)
    return re.sub(r"\s+([.,;:])", r"\1", text).strip()


def table_rows(wrap):
    caption = " ".join(clean(c) for c in wrap.findall("caption"))
    for row in wrap.iter("tr"):
        cells = [clean(c) for c in row if c.tag in {"td", "th"}]
        line = " | ".join(c for c in cells if c)
        if line:
            yield f"{caption}: {line}" if caption else line


def blocks(section):
    for child in section:
        if child.tag == "p":
            # lists and tables can sit inside a paragraph
            inner = [n for n in child if n.tag in {"list", "table-wrap"}]
            for n in inner:
                child.remove(n)
            yield clean(child)
            for n in inner:
                yield from blocks([n])
        elif child.tag == "list":
            for item in child.findall("list-item"):
                yield clean(item)
        elif child.tag == "table-wrap":
            yield from table_rows(child)


def sections(node, path):
    for sec in node.findall("sec"):
        title = clean(sec.find("title")) if sec.find("title") is not None else ""
        if SKIP.match(title):
            continue
        here = path + ([title] if title else [])
        yield here, [b for b in blocks(sec) if b]
        yield from sections(sec, here)


def split_long(text):
    if len(text.split()) <= MAX_WORDS:
        return [text]
    return re.split(r"(?<=[.;])\s+(?=[A-Z(•])", text)


def pack(texts):
    current, size = [], 0
    for text in (part for t in texts for part in split_long(t)):
        words = len(text.split())
        if current and size + words > MAX_WORDS:
            yield "\n".join(current)
            current, size = [], 0
        current.append(text)
        size += words
    if current:
        yield "\n".join(current)


def main(out):
    count = 0
    with Path(out).open("w") as f:
        for pmcid, kind in PAPERS.items():
            meta = json.loads(fetch(f"{STORE}/{pmcid}.1/{pmcid}.1.json"))
            if meta["license_code"] != "CC BY":
                raise ValueError(f"{pmcid}: licence is {meta['license_code']}")
            body = ET.fromstring(fetch(f"{STORE}/{pmcid}.1/{pmcid}.1.xml")).find(".//body")
            before = count
            for path, texts in sections(body, []):
                for text in pack(texts):
                    if len(text.split()) < 8:
                        continue
                    count += 1
                    row = {
                        "id": f"{pmcid}-{count - before:03d}",
                        "kind": kind,
                        "title": " > ".join(path),
                        "body": text,
                        "source": meta["title"],
                        "citation": meta["citation"],
                        "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}",
                        "licence": "CC BY 4.0",
                    }
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(pmcid, kind, count - before, "passages")
    print("total", count)


if __name__ == "__main__":
    main(sys.argv[1])
