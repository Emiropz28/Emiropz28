"""Build a GitHub profile metrics card from public repository data."""
import json
import os
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

owner = os.environ["PROFILE_OWNER"]
headers = {
    "Accept": "application/vnd.github+json",
    "Authorization": "Bearer " + os.environ["GH_TOKEN"],
    "X-GitHub-Api-Version": "2022-11-28",
}


def api(path, **query):
    request = Request("https://api.github.com" + path + "?" + urlencode(query), headers=headers)
    with urlopen(request, timeout=20) as response:
        return json.load(response)


repos = []
page = 1
while True:
    batch = api(f"/users/{owner}/repos", type="owner", per_page=100, page=page)
    repos.extend(repo for repo in batch if not repo["private"])
    if len(batch) < 100:
        break
    page += 1

languages = Counter()
for repo in repos:
    if not repo["fork"]:
        languages.update(api(f"/repos/{repo['full_name']}/languages"))

commits = api("/search/commits", q=f"author:{owner} is:public", per_page=1)
qualifier = "≥" if commits["incomplete_results"] else ""
metrics = [
    ("Public repositories", str(len(repos))),
    ("Stars received", str(sum(repo["stargazers_count"] for repo in repos))),
    ("Indexed public commits", qualifier + str(commits["total_count"])),
]
labels = "".join(
    f'<text x="{x}" y="78" font-size="22" fill="#8feafa">{escape(value)}</text>'
    f'<text x="{x}" y="101" font-size="13" fill="#dbd9ef">{label}</text>'
    for x, (label, value) in zip((28, 295, 560), metrics)
)
total = languages.total()
language_line = " · ".join(
    f"{name} {size / total:.0%}" for name, size in languages.most_common(4)
) or "No language bytes reported"
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="864" height="166" viewBox="0 0 864 166" role="img">
<title>Public GitHub statistics for {escape(owner)}</title>
<rect x="1" y="1" width="862" height="164" rx="14" fill="#131b2b" stroke="#60549c"/>
<g font-family="system-ui,sans-serif">
<text x="28" y="37" fill="#e1ccff" font-weight="700" font-size="17">GITHUB ACTIVITY</text>
{labels}
<text x="28" y="139" fill="#dbd9ef" font-size="14">Public language bytes (excluding forks) · {escape(language_line)}</text>
</g>
</svg>
'''
output = Path("generated")
output.mkdir(exist_ok=True)
(output / "metrics.svg").write_text(svg, encoding="utf-8")
