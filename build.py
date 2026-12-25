#!/usr/bin/env python3
"""Build the APT repo + website into _site/. Needs dpkg-scanpackages (dpkg-dev)."""
import bz2, gzip, hashlib, html, json, lzma, re, shutil, subprocess, sys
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
    if p["Package"] == "com.icraze.boringsslcertfix":
        return "Rootful · arm64 iOS 12+, arm64e iOS 14+" if p["Architecture"] == "iphoneos-arm" else "Rootless · iOS 14+"
    if p["Package"] == "wiki.qaq.ighostvt":
        layout = {"iphoneos-arm64": "Rootless", "iphoneos-arm64e": "RootHide"}[p["Architecture"]]
        return f"{layout} · iOS 15+ · tmux control mode"
    if p["Package"] == "dev.joshrad.sidecar-touch-tweak":
        return "Rootless · iPadOS · Sidecar with macOS 27"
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
        views.append({"class": "DepictionTableButtonView", "title": "Source code", "action": p["Homepage"]})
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
    src = f'<a class="btn" href="{esc(p["Homepage"])}">Source code</a>' if p.get("Homepage") else ""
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


def fetch_package(digest, url):
    if not re.fullmatch(r"https://github[.]com/[\w.-]+/[\w.-]+/releases/download/[\w.+-]+/[\w.+-]+[.]deb", url):
        raise ValueError(f"Invalid GitHub release URL: {url}")
    dest = OUT / "debs" / url.rsplit("/", 1)[1]
    if dest.exists():
        raise ValueError(f"Duplicate file: {dest.name}")
    data = download(url)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA256 mismatch: {dest.name}")
    dest.write_bytes(data)
    return dest


def approvals():
    for line in (ROOT / "approved-releases.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            repo, tag, commit, package, arch = line.split()
            yield repo, tag, commit, package, arch


def check_releases():
    for repo, tag, *_ in approvals():
        tags = subprocess.check_output([
            "gh", "api", "--paginate", f"repos/{repo}/releases?per_page=100",
            "--jq", ".[] | select(.draft == false and .prerelease == false) | .tag_name"
        ], text=True).splitlines()
        if tag not in tags:
            print(f"Waiting for {repo} {tag}. Keeping the current site.", file=sys.stderr)
            return
    print("ready=true")


def fetch_approved_release(repo, tag, commit, package, arch):
    if not re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", tag):
        raise ValueError(f"Invalid version tag: {tag}")
    def api(path):
        return json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/{path}"]))

    source = f"https://github.com/{repo}"
    if api(f"commits/{tag}")["sha"] != commit:
        raise ValueError(f"Unapproved commit for {repo} {tag}")
    release = api(f"releases/tags/{tag}")
    if release["draft"] or release["prerelease"] or release["tag_name"] != tag:
        raise ValueError(f"Expected a stable release for {repo} {tag}")
    version = tag[1:]
    name = f"{package}_{version}_{arch}.deb"
    base = f"{source}/releases/download/{tag}"
    assets = {a["name"]: a["digest"] for a in release["assets"]}
    sums = download(f"{base}/SHA256SUMS")
    if assets["SHA256SUMS"] != "sha256:" + hashlib.sha256(sums).hexdigest():
        raise ValueError(f"Invalid checksum file for {repo} {tag}")
    matches = [line.split()[0] for line in sums.decode().splitlines()
               if re.fullmatch(r"[0-9a-f]{64}  " + re.escape(name), line)]
    if len(matches) != 1 or assets[name] != "sha256:" + matches[0]:
        raise ValueError(f"Invalid release checksum for {name}")
    dest = fetch_package(matches[0], f"{base}/{name}")
    metadata = parse(subprocess.check_output(["dpkg-deb", "-f", dest], text=True))[0]
    if (metadata["Package"], metadata["Version"], metadata["Architecture"]) != (package, version, arch):
        raise ValueError(f"Unexpected package metadata for {name}")
    return f"debs/{name}", f"{source}/tree/{commit}"


def fetch_release_packages():
    for line in (ROOT / "releases.sha256").read_text().splitlines():
        if line and not line.startswith("#"):
            fetch_package(*line.split())
    return dict(fetch_approved_release(*entry) for entry in approvals())



def main():
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "depictions").mkdir(parents=True)
    (OUT / "debs").mkdir()
    sources = fetch_release_packages()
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
        if p["Package"] == "com.icraze.boringsslcertfix":
            p["Homepage"] = "https://github.com/feiyehua/BoringSSLCertFix/tree/v1.2"
        if p["Package"] == "wiki.qaq.ighostvt" and p["Version"] == "1.7.0-462":
            p["Homepage"] = "https://github.com/feiyehua/iGhostVT/tree/7e8ba39c43450fcc94072fb344c08be1b50b9270"
        if p["Filename"] in sources:
            p["Homepage"] = sources[p["Filename"]]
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
    print(f"Built {len(pkgs)} package(s) into {OUT}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check_releases()
    else:
        main()
