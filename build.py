#!/usr/bin/env python3
"""Build the APT repo + website into _site/. Needs dpkg-scanpackages (dpkg-dev)."""
import tomllib
from fnmatch import fnmatchcase
import bz2, gzip, hashlib, html, json, lzma, re, os, shutil, subprocess
from pathlib import Path

BASE = "https://feiyehua.github.io/repo"
ROOT = Path(__file__).parent
OUT = ROOT / "_site"
REPO = {
    "Origin": "Feiyehua’s Repo",
    "Label": "Feiyehua’s Repo",
    "Suite": "stable",
    "Version": "1.0",
    "Codename": "ios",
    "Architectures": "iphoneos-arm iphoneos-arm64 iphoneos-arm64e",
    "Components": "main",
    "Description": "iOS jailbreak packages for rootful and rootless devices",
}
TINT = "#4d5cf2"


def parse(text):
    """Parse a Packages file into a list of dicts (continuation lines kept)."""
    pkgs = []
    for block in text.strip().split("\n\n"):
        d, key = {}, None
        for line in block.splitlines():
            if line[:1] in (" ", "\t") and key:
                d[key] += "\n" + line
            else:
                key, _, val = line.partition(":")
                d[key] = val.strip()
        pkgs.append(d)
    return pkgs


def dump(pkgs):
    return "\n".join("".join(f"{k}: {v}\n" for k, v in p.items()) for p in pkgs)


def compat(p):
    return p["Architecture"] + " · " + p.get("Depends", "")


def extras(p):
    """Optional per-tweak assets in tweaks/<Package>/: icon.png, banner.png, description.md, screenshots/."""
    d, url = ROOT / "tweaks" / p["Package"], f"{BASE}/tweaks/{p['Package']}"
    shots = sorted((d / "screenshots").glob("*")) if (d / "screenshots").is_dir() else []
    return {
        "icon": f"{url}/icon.png" if (d / "icon.png").is_file() else None,
        "banner": f"{url}/banner.png" if (d / "banner.png").is_file() else None,
        "md": (d / "description.md").read_text() if (d / "description.md").is_file() else p.get("Description", ""),
        "shots": [f"{url}/screenshots/{f.name}" for f in shots if f.suffix.lower() in (".png", ".jpg", ".jpeg")],
    }


def depiction_json(p):
    x = extras(p)
    rows = [("Version", p["Version"]), ("Compatibility", compat(p)), ("Author", p.get("Author", "")),
            ("Section", p.get("Section", ""))]
    views = []
    if x["shots"]:
        views.append({"class": "DepictionScreenshotsView", "itemCornerRadius": 8, "itemSize": "{160, 346}",
                      "screenshots": [{"url": u, "accessibilityText": "Screenshot"} for u in x["shots"]]})
    views += [{"class": "DepictionMarkdownView", "markdown": x["md"]}, {"class": "DepictionSeparatorView"}]
    views += [{"class": "DepictionTableTextView", "title": t, "text": v} for t, v in rows if v]
    if p.get("Homepage"):
        views.append({"class": "DepictionTableButtonView", "title": "GitHub Release", "action": p["Homepage"]})
    dep = {"minVersion": "0.1", "class": "DepictionTabView", "tintColor": TINT,
           "tabs": [{"tabname": "Details", "class": "DepictionStackView", "views": views}]}
    if x["banner"]:
        dep["headerImage"] = x["banner"]
    return dep


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="icon" href="/repo/CydiaIcon.png"><style>
:root{{--bg:#f5f5f7;--card:#fff;--fg:#1d1d1f;--mut:#6e6e73;--acc:%s}}
@media (prefers-color-scheme:dark){{:root{{--bg:#000;--card:#1c1c1e;--fg:#f5f5f7;--mut:#98989d}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,system-ui,sans-serif}}
main{{max-width:640px;margin:0 auto;padding:32px 16px}}h1{{margin:.2em 0}}p{{color:var(--mut)}}
.btn{{display:inline-block;background:var(--acc);color:#fff;padding:10px 18px;border-radius:10px;text-decoration:none;margin:4px 6px 4px 0}}
dl{{display:grid;grid-template-columns:auto 1fr;gap:6px 16px}}dt{{color:var(--mut)}}dd{{margin:0}}
img.banner{{width:100%%;border-radius:14px}}code{{word-break:break-all}}
.shots{{display:flex;gap:10px;overflow-x:auto}}.shots img{{height:340px;border-radius:8px}}#md table{{border-collapse:collapse}}
#md td,#md th{{border:1px solid var(--mut);padding:4px 8px}}
</style></head><body><main>{body}</main></body></html>""" % TINT


def esc(s):
    return html.escape(s or "")


def depiction_html(p):
    x = extras(p)
    rows = [("Version", p["Version"]), ("Compatibility", compat(p)), ("Author", p.get("Author")),
            ("Depends", p.get("Depends"))]
    dl = "".join(f"<dt>{t}</dt><dd>{esc(v)}</dd>" for t, v in rows if v)
    src = f'<a class="btn" href="{esc(p["Homepage"])}">GitHub Release</a>' if p.get("Homepage") else ""
    banner = f'<img class="banner" src="{x["banner"]}" alt="">' if x["banner"] else ""
    shots = "".join(f'<img src="{u}" alt="Screenshot">' for u in x["shots"])
    body = (f'{banner}<h1>{esc(p.get("Name", p["Package"]))}</h1>'
            f'<div class="shots">{shots}</div><p>{esc(x["md"])}</p><dl>{dl}</dl>'
            f'<a class="btn" href="{BASE}/{esc(p["Filename"])}">Download .deb</a>{src}')
    return PAGE.format(title=esc(p.get("Name", p["Package"])), body=body)


def index_html(pkgs):
    title = REPO["Origin"]
    body = (f'<img src="CydiaIcon.png" width="68" height="68" alt=""><h1>{title}</h1>'
            f'<p>{REPO["Description"]}</p><code>{BASE}/</code><p>'
            f'<a class="btn" href="sileo://source/{BASE}/">Add to Sileo</a>'
            f'<a class="btn" href="zbra://sources/add/{BASE}/">Add to Zebra</a></p>'
            '<p>Unsigned repository · Builds have not been tested on physical devices.</p>')
    for p in pkgs:
        body += (f'<hr><h2>{esc(p.get("Name", p["Package"]))} · {esc(p["Version"])}</h2>'
                 f'<b>{esc(compat(p))}</b><p>{esc(p.get("Description"))}</p>'
                 f'<a class="btn" href="{esc(p["Filename"])}">Download .deb</a>'
                 f'<a href="{p["Depiction"]}">Details</a>')
    return PAGE.format(title=title, body=body)


def download(url):
    return subprocess.check_output(["curl", "--proto", "=https", "-fsSL", "--retry", "3",
                                    "--max-time", "180", url])


def select_release(batch, *, package_glob="*.deb", checksum_name="SHA256SUMS"):
    for release in batch:
        if release["draft"] or release["prerelease"]:
            continue
        packages = [a for a in release["assets"]
                    if a["name"].endswith(".deb") and fnmatchcase(a["name"], package_glob)]
        if packages:
            return {**release, "packages": packages, "checksum_name": checksum_name}


def releases():
    with (ROOT / "source-rules.toml").open("rb") as f:
        rules = tomllib.load(f)
    for url in (ROOT / "sources.txt").read_text().splitlines():
        url = url.strip().rstrip("/")
        if not url:
            continue
        if not re.fullmatch(r"https://github[.]com/[\w.-]+/[\w.-]+", url):
            raise ValueError(f"Invalid GitHub repository: {url}")
        repo = url.removeprefix("https://github.com/")
        page = 1
        while True:
            batch = json.loads(subprocess.check_output([
                "gh", "api", f"repos/{repo}/releases?per_page=100&page={page}"
            ]))
            release = select_release(batch, **rules.get(repo, {}))
            if release:
                yield release
                break
            page += 1
            if len(batch) < 100:
                print(f"No stable package release yet for {repo}")
                break


def verified_asset(asset):
    data = download(asset["browser_download_url"])
    if asset["digest"] != "sha256:" + hashlib.sha256(data).hexdigest():
        raise ValueError(f"Invalid GitHub asset digest for {asset['name']}")
    return data


def fetch_release_packages(releases):
    sources = {}
    for release in releases:
        assets = {a["name"]: a for a in release["assets"]}
        checksum_name = release["checksum_name"]
        sums = verified_asset(assets[checksum_name]).decode().splitlines()
        for asset in release["packages"]:
            name = asset["name"]
            if not re.fullmatch(r"[a-zA-Z0-9_.+~-]+[.]deb", name) or name in sources:
                raise ValueError(f"Invalid or duplicate package filename: {name}")
            data = verified_asset(asset)
            digest = hashlib.sha256(data).hexdigest()
            if not any(line.split() in ([digest, name], [digest, "*" + name]) for line in sums):
                raise ValueError(f"{checksum_name} mismatch for {name}")
            (OUT / "debs" / name).write_bytes(data)
            sources[name] = release["html_url"]
    return sources


def main():
    selected = list(releases())
    if os.getenv("GITHUB_EVENT_NAME") == "schedule":
        current = parse(download(f"{BASE}/Packages").decode())
        live = {(Path(p["Filename"]).name, "sha256:" + p["SHA256"], p.get("Homepage")) for p in current}
        wanted = {(a["name"], a["digest"], r["html_url"]) for r in selected
                  for a in r["packages"]}
        if live == wanted:
            print("No new packages")
            return
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "depictions").mkdir(parents=True)
    (OUT / "debs").mkdir()
    sources = fetch_release_packages(selected)
    shutil.copy(ROOT / "CydiaIcon.png", OUT)
    if (ROOT / "tweaks").is_dir():
        shutil.copytree(ROOT / "tweaks", OUT / "tweaks")

    raw = subprocess.run(["dpkg-scanpackages", "-m", "debs", "/dev/null"], cwd=OUT,
                         capture_output=True, text=True, check=True).stdout
    if not raw.strip():
        raise ValueError("No packages found")
    pkgs = parse(raw)
    seen = set()
    for p in pkgs:
        key = p["Package"], p["Architecture"], p["Version"]
        if key in seen or not re.fullmatch(r"[a-z0-9.+-]+", p["Package"]):
            raise ValueError(key)
        seen.add(key)
        assert hashlib.sha256((OUT / p["Filename"]).read_bytes()).hexdigest() == p["SHA256"]
        p["Homepage"] = sources[Path(p["Filename"]).name]
        slug = p["Package"] + "_" + p["Architecture"]
        p["Depiction"] = f"{BASE}/depictions/{slug}.html"
        p["SileoDepiction"] = f"{BASE}/depictions/{slug}.json"
        p["Icon"] = extras(p)["icon"] or f"{BASE}/CydiaIcon.png"

    if len(pkgs) != len(list((OUT / "debs").glob("*.deb"))):
        raise ValueError("Some packages were omitted from the APT index")
    data = dump(pkgs).encode()
    files = {"Packages": data, "Packages.gz": gzip.compress(data), "Packages.bz2": bz2.compress(data),
             "Packages.xz": lzma.compress(data)}
    for name, blob in files.items():
        (OUT / name).write_bytes(blob)

    release = "".join(f"{k}: {v}\n" for k, v in REPO.items())
    for label, algo in (("MD5Sum", "md5"), ("SHA256", "sha256")):
        release += f"{label}:\n" + "".join(
            f" {hashlib.new(algo, b).hexdigest()} {len(b)} {n}\n" for n, b in files.items())
    (OUT / "Release").write_text(release)

    latest = {}
    for p in pkgs:
        slug = p["Package"] + "_" + p["Architecture"]
        cur = latest.get(slug)
        if not cur or subprocess.run(["dpkg", "--compare-versions", p["Version"], "gt", cur["Version"]]).returncode == 0:
            latest[slug] = p
    for slug, p in latest.items():
        (OUT / "depictions" / f"{slug}.json").write_text(json.dumps(depiction_json(p), indent=2))
        (OUT / "depictions" / f"{slug}.html").write_text(depiction_html(p))
    (OUT / "index.html").write_text(index_html(sorted(latest.values(), key=lambda p: p.get("Name", ""))))

    # self-check: re-parse what we wrote
    assert len(parse((OUT / "Packages").read_text())) == len(pkgs)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("ready=true", file=output)
    print(f"Built {len(pkgs)} package(s) into {OUT}")


if __name__ == "__main__":
    main()
