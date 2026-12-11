"""Weekly digest -> docs/data/digest.md (body of a GitHub Issue that emails Cassie)."""
import datetime
from common import *

DASH = f"https://{CONFIG['github_owner']}.github.io/{CONFIG['growth_repo']}/"
REPO = f"https://github.com/{CONFIG['github_owner']}/{CONFIG['growth_repo']}"


def main():
    a = load_json("audit.json", {}) or {}
    k = load_json("keywords.json", {}) or {}
    r = load_json("reddit.json", {}) or {}
    d = load_json("drafts.json", {}) or {}
    s = load_json("social.json", {}) or {}
    h = (load_json("history.json", {}) or {}).get("audit", [])
    L = [f"Hey @{CONFIG['github_owner']} 👋 here's your Chump Change growth report for the week of {datetime.date.today():%B %-d, %Y}.",
         f"**[Open the dashboard]({DASH})**", ""]
    if a:
        trend = f" (last week {h[-2]['score']})" if len(h) > 1 else ""
        L += [f"## 🩺 Site audit: {a.get('score')}/100{trend}",
              f"{a['counts']['high']} high · {a['counts']['medium']} medium · {a['counts']['low']} low · {a.get('links_checked')} links checked, {len(a.get('broken_links', []))} broken", ""]
        for i in a.get("issues", [])[:5]:
            L.append(f"- **{i['priority'].upper()}** {i['problem']} _(on {i['page']})_\n  - Fix: {i['fix']}")
        L.append("")
    if k:
        L += [f"## 🔎 Keywords: {k.get('suggestions')} real Google suggestions, {k.get('new_this_week')} new", "_Volume: unknown (no free source; none invented)._", ""]
        for t in k.get("topics", [])[:5]:
            L.append(f"- **{t['title']}** — e.g. “{t['keywords'][0]}”")
        L.append("")
    if d.get("drafts"):
        L += ["## ✍️ Blog drafts waiting on you", ""]
        for x in [x for x in d["drafts"] if x["status"] == "draft"][:5]:
            L.append(f"- [{x['title']}]({DASH}{x['file']}) ({x['words']} words) → publish with slug `{x['slug']}`")
        L += [f"- One tap publish: [Publish draft workflow]({REPO}/actions/workflows/publish-draft.yml)", ""]
    if r:
        if r.get("status") == "ok":
            new = [t for t in r.get("threads", []) if t.get("new")]
            L += [f"## 💬 Reddit: {len(new)} new questions you can answer", ""]
            for t in new[:6]:
                L.append(f"- [{t['title']}]({t['url']}) (r/{t['sub']})")
        else:
            L += ["## 💬 Reddit", "Reddit blocked the robot this week, so use the one-tap searches on the dashboard's Reddit tab (reply templates are ready)."]
        L.append("")
    if s.get("posts"):
        L += ["## 📣 This week's social posts are ready", f"Facebook, X and Pinterest copy is on the [Social tab]({DASH}#social).", ""]
    L += ["---", "_Automated by chumpchange-growth. Close this issue whenever. Nothing was posted anywhere; everything waits for you._"]
    md = "\n".join(L)
    open(os.path.join(DATA, "digest.md"), "w").write(md)
    print(md)


if __name__ == "__main__":
    main()
