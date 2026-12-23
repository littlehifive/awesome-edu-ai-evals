"""Fetch and cache the text of a benchmark's sources: paper full text, dataset card and file list,
repository README and metadata, web page.

Shared by bundles.py (extraction) and build_cards.py, so each source is fetched once across stages.
The cache is search/raw/sources/<kind>/<key>.txt (gitignored). An empty file records a fetch that
found nothing; pass force=True (bundles.py --retry-empty) to try again.
"""

from __future__ import annotations

import hashlib
import html as htmllib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import requests

from common import RAW

CACHE = RAW / "sources"
PC = ["uv", "run", "-q", "--no-project", "--python", "3.12", "--with", "requests,pyyaml,click,rookiepy",
      "python", str(Path.home() / ".local/bin/paperclip")]
UA = {"User-Agent": "awesome-edu-ai-evals/0.1 (catalog build)"}
ACADEMIC_HOSTS = re.compile(r"^https?://(dx\.)?(doi\.org|arxiv\.org|huggingface\.co|github\.com|openalex\.org)/", re.I)


def cached(kind: str, key: str, fetch, force: bool = False) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", key)[:80]
    path = CACHE / kind / f"{safe}-{hashlib.sha1(key.encode()).hexdigest()[:8]}.txt"
    if path.exists() and not (force and path.stat().st_size == 0):
        return path.read_text()
    try:
        text = fetch() or ""
    except Exception:  # a failed fetch is cached as empty, like a fetch that found nothing
        text = ""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text


def html_to_text(html: str) -> str:
    html = re.sub(r"<(script|style|math|nav|footer|svg)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<(p|div|h\d|li|tr|br|section|article)[^>]*>", "\n", html, flags=re.I)
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", html))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


# ---------- Papers ----------
def paper(pid: str, force: bool = False) -> str:
    """Full text of a paperclip paper (arx_<id>, PMC<id>, or a corpus id), or ""."""
    def fetch():
        for attempt in range(2):
            try:
                res = subprocess.run([*PC, "cat", f"/papers/{pid}/content.lines", "--lines", "1-6000"],
                                     capture_output=True, text=True, timeout=120)
            except subprocess.TimeoutExpired:
                return ""
            if res.returncode == 0 and res.stdout.count("\n") > 5:
                return res.stdout
            if "rate" in (res.stderr + res.stdout).lower() and attempt == 0:
                time.sleep(60)
                continue
            return ""
        return ""
    return cached("paper", pid, fetch, force)


def arxiv_html(arxiv_id: str, force: bool = False) -> str:
    """Full text from arXiv's HTML rendering, for papers paperclip doesn't have."""
    def fetch():
        r = requests.get(f"https://arxiv.org/html/{arxiv_id}", timeout=60, headers=UA)
        time.sleep(3)  # arXiv asks for a gentle pace
        if not r.ok or "<html" not in r.text[:2000].lower():
            return ""
        text = html_to_text(r.text)
        return text if text.count("\n") > 20 and len(text) > 4000 else ""
    return cached("arxiv_html", arxiv_id, fetch, force)


# ---------- Datasets and repositories ----------
def hf_card(ds: str, force: bool = False) -> str:
    """The dataset card, front matter included (it holds the license and size)."""
    def fetch():
        r = requests.get(f"https://huggingface.co/datasets/{ds}/raw/main/README.md", timeout=60, headers=UA)
        return r.text.strip() if r.ok else ""
    return cached("hf_card", ds, fetch, force)


def hf_files(ds: str, force: bool = False) -> str:
    """The top of the dataset's file listing, one 'path  size' line per file."""
    def fetch():
        r = requests.get(f"https://huggingface.co/api/datasets/{ds}/tree/main?recursive=true", timeout=60, headers=UA)
        if not r.ok:
            return ""
        files = [f for f in r.json() if f.get("type") == "file"]
        return "\n".join(f"{f['path']}  {f.get('size', '?')} bytes" for f in files[:80])
    return cached("hf_files", ds, fetch, force)


def gh_readme(repo: str, force: bool = False) -> str:
    def fetch():
        res = subprocess.run(["gh", "api", f"repos/{repo}/readme", "-H", "Accept: application/vnd.github.raw"],
                             capture_output=True, text=True, timeout=60)
        return res.stdout.strip() if res.returncode == 0 else ""
    return cached("gh_readme", repo, fetch, force)


def gh_meta(repo: str, force: bool = False) -> str:
    """Description, license, stars and dates of a repository, as one line."""
    def fetch():
        res = subprocess.run(["gh", "api", f"repos/{repo}"], capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            return ""
        m = json.loads(res.stdout)
        lic = (m.get("license") or {}).get("spdx_id") or "none stated"
        return (f"{m.get('description') or ''} | license: {lic} | stars: {m.get('stargazers_count')} | "
                f"created: {(m.get('created_at') or '')[:10]} | last push: {(m.get('pushed_at') or '')[:10]}")
    return cached("gh_meta", repo, fetch, force)


def repo_of(url_or_repo: str) -> str:
    m = re.match(r"(?:https?://github\.com/)?([\w.-]+/[\w.-]+?)(?:\.git)?(?:[/#?].*)?$", url_or_repo or "")
    return m.group(1) if m else ""


# ---------- Web pages ----------
def page(url: str, force: bool = False) -> str:
    """Readable text of a web page or PDF."""
    def fetch():
        r = requests.get(url, timeout=60, headers=UA, allow_redirects=True)
        if not r.ok:
            return ""
        if "pdf" in r.headers.get("content-type", "").lower() or r.content[:5] == b"%PDF-":
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(r.content)
                f.flush()
                res = subprocess.run(["pdftotext", "-layout", "-l", "40", f.name, "-"],
                                     capture_output=True, text=True, timeout=120)
            return re.sub(r"[ \t]+", " ", res.stdout).strip() if res.returncode == 0 else ""
        return html_to_text(r.text)
    return cached("page", url, fetch, force)


# ---------- Trimming ----------
def clean_lines(raw: str) -> list[str]:
    """Paper lines without paperclip's line numbers, figure stubs, or the reference list."""
    lines = []
    for line in raw.splitlines():
        line = re.sub(r"^\s*>?\s*L\d+:\s?", "", line).strip()
        if not line or re.match(r"^\[(Figure|Table|Image) on page", line):
            continue
        if re.match(r"^(references|bibliography)\s*$", line, re.I):
            break
        lines.append(line)
    return lines


def trim(raw: str, cap: int, keywords: re.Pattern, boost: re.Pattern, head: int = 12) -> str:
    """Keep the opening lines and then the lines most likely to matter, in their original order."""
    lines = clean_lines(raw)
    top = "\n".join(lines[:head])[:2500]
    body = lines[head:]
    if sum(len(x) + 1 for x in body) + len(top) <= cap:
        return top + "\n" + "\n".join(body)
    scored = [((len(keywords.findall(x)) + 3 * len(boost.findall(x))) / max(1, len(x) / 80), i)
              for i, x in enumerate(body)]
    keep, size = set(), len(top)
    for _, i in sorted(scored, reverse=True):
        if size >= cap:
            break
        keep.add(i)
        size += len(body[i]) + 1
    return top + "\n" + "\n".join(body[i] for i in sorted(keep))
