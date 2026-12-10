"""Builds assets/stats.svg from public GitHub data. No third-party packages."""
import json, os, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "khanolkarsujal")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MOCK = os.environ.get("MOCK") == "1"


def api(path):
    url = path if path.startswith("http") else "https://api.github.com" + path
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "stats-card",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    if MOCK:
        return {"Public repos": 12, "Total stars": 5, "Public commits": 240, "Followers": 2}, \
               [("Python", 52.0), ("JavaScript", 24.0), ("TypeScript", 14.0), ("HTML", 7.0), ("CSS", 3.0)]
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    stats = {
        "Public repos": user["public_repos"],
        "Total stars": sum(r["stargazers_count"] for r in own),
    }
    try:
        stats["Public commits"] = api(f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception:
        pass
    stats["Followers"] = user["followers"]
    langs = {}
    for r in own:
        try:
            for name, b in api(r["languages_url"]).items():
                langs[name] = langs.get(name, 0) + b
        except Exception:
            pass
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    return stats, [(n, b * 100 / total) for n, b in top]


def render(stats, langs):
    W, H = 840, 230
    colors = ["#0A57FF", "#5B8CFF", "#FFB224", "#8FAEFF", "#2F4A9A"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {escape(USER)}">',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="#0b0b0d" stroke="#1c2a5c" stroke-width="2"/>',
         '<style>text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}</style>',
         '<text x="36" y="48" font-size="20" font-weight="700" fill="#5B8CFF">GitHub Stats</text>',
         f'<text x="{W//2+20}" y="48" font-size="20" font-weight="700" fill="#5B8CFF">Top Languages</text>',
         f'<line x1="{W//2}" y1="28" x2="{W//2}" y2="{H-28}" stroke="#1c2a5c" stroke-width="2"/>']
    y = 90
    for label, val in stats.items():
        o.append(f'<text x="36" y="{y}" font-size="16" fill="#cfe0ff">{escape(label)}</text>')
        o.append(f'<text x="{W//2-36}" y="{y}" font-size="18" font-weight="700" fill="#ffffff" text-anchor="end">{val:,}</text>')
        y += 38
    y = 82
    for i, (name, pct) in enumerate(langs):
        o.append(f'<text x="{W//2+20}" y="{y}" font-size="14" fill="#cfe0ff">{escape(name)}</text>')
        o.append(f'<text x="{W-36}" y="{y}" font-size="14" fill="#cfe0ff" text-anchor="end">{pct:.1f}%</text>')
        bw = W - 36 - (W // 2 + 20)
        o.append(f'<rect x="{W//2+20}" y="{y+8}" width="{bw}" height="8" rx="4" fill="#14203f"/>')
        o.append(f'<rect x="{W//2+20}" y="{y+8}" width="{max(6, bw*pct/100):.0f}" height="8" rx="4" fill="{colors[i%len(colors)]}"/>')
        y += 30
    if not langs:
        o.append(f'<text x="{W//2+20}" y="90" font-size="14" fill="#8FAEFF">No language data yet</text>')
    o.append('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    stats, langs = collect()
    os.makedirs("assets", exist_ok=True)
    with open(os.environ.get("OUT", "assets/stats.svg"), "w", encoding="utf-8") as f:
        f.write(render(stats, langs))
