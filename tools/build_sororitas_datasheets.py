"""Rebuild the structured Adepta Sororitas data under datasheets/adepta-sororitas/.

Sources (merged; official data wins where both exist):
  1. Official Munitorum Field Manual page: points tiers, Leader/Support targets, wargear costs,
     detachment points and enhancement costs
       https://40k-rules.warhammer-community.com/en/adepta-sororitas
  2. Official faction updates page (errata + FAQ)
       https://40k-rules.warhammer-community.com/en/adepta-sororitas/updates
  3. Official core rules / event companion update log
       https://40k-rules.warhammer-community.com/en/update-log
  4. Game Datacards community feed: full datasheets, army/detachment rules, stratagems, enhancement
     text. It is the feed behind https://munitorum.benchwarmers.games/factions/adepta-sororitas/
       https://raw.githubusercontent.com/game-datacards/datasources/main/11th/gdc/adeptasororitas.json

Output (overwritten on each run):
  datasheets/adepta-sororitas/README.md          sources, versions, unit index with points
  datasheets/adepta-sororitas/points.json        official MFM points/leader/support/wargear costs
  datasheets/adepta-sororitas/faction.json       army rules, detachments, enhancements, stratagems
  datasheets/adepta-sororitas/errata.md          official faction errata & FAQ
  datasheets/adepta-sororitas/units/<unit>.json  one merged datasheet per unit
  rules/update_log.md                            official core rules / event companion update log

Usage:  py -3.15 tools/build_sororitas_datasheets.py [--cache-dir DIR]
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GDC_URL = "https://raw.githubusercontent.com/game-datacards/datasources/main/11th/gdc/adeptasororitas.json"
MFM_URL = "https://40k-rules.warhammer-community.com/en/adepta-sororitas"
UPDATES_URL = "https://40k-rules.warhammer-community.com/en/adepta-sororitas/updates"
UPDATE_LOG_URL = "https://40k-rules.warhammer-community.com/en/update-log"
UA = "Mozilla/5.0 (w40k-lists datasheet builder)"

warnings: list[str] = []


def warn(msg: str) -> None:
    warnings.append(msg)
    print(f"WARNING: {msg}", file=sys.stderr)


# ---------------------------------------------------------------- helpers
def get_source(url: str, cache_name: str, cache_dir: Path | None) -> str:
    if cache_dir and (cache_dir / cache_name).exists():
        return (cache_dir / cache_name).read_text(encoding="utf-8")
    # gzip matters: the official site resets uncompressed transfers of large pages (e.g. the update log)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return body.decode("utf-8")
        except (ConnectionError, TimeoutError, urllib.error.URLError) as e:
            if attempt == 4:
                raise
            # the official site intermittently resets connections on large pages
            print(f"  {url}: {type(e).__name__}, retrying ({attempt}/3)...", file=sys.stderr)
            time.sleep(3 * attempt)
    raise RuntimeError("unreachable")


def L(x) -> str | None:
    """Localized object ({en:..., fr:...}) or plain string -> English string."""
    if x is None:
        return None
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return x.get("en")
    return str(x)


def txt(s) -> str | None:
    """Community-feed rich text -> plain markdown-ish text."""
    if s is None:
        return None
    s = str(s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</?(b|k|strong)>", "**", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("****", "")
    return s.strip()


def slug(name: str) -> str:
    s = re.sub(r"['’]", "", name.lower())
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def write_text(path: Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def html_lines(page: str) -> list[str]:
    """Visible text lines of an HTML page (scripts/styles removed)."""
    h = re.sub(r"(?is)<script\b.*?</script>", "", page)
    h = re.sub(r"(?is)<style\b.*?</style>", "", h)
    out = []
    for part in re.split(r"<[^>]+>", h):
        t = re.sub(r"\s+", " ", html.unescape(part)).strip()
        if t:
            out.append(t)
    return out


PRICE_RE = re.compile(r"^(?:(?P<dir>[▲▼])\s*\((?P<chg>[+-]\d+)\)\s*)?(?P<pts>\d+) pts$")


def parse_price(line: str) -> dict | None:
    m = PRICE_RE.match(line)
    if not m:
        return None
    o = {"pts": int(m["pts"])}
    if m["chg"]:
        o["change"] = m["chg"]
    return o


def conv_tier(line: str) -> str:
    """'YOUR 1ST TO 2ND UNITS COST' -> '1st to 2nd'; 'YOUR UNIT COSTS' -> 'any'."""
    t = re.sub(r"^YOUR\s+", "", line)
    t = re.sub(r"\s*UNITS?\s+COSTS?$", "", t)
    t = re.sub(r"\s*\+\s*", "+", t).strip().lower()
    return t or "any"


# ---------------------------------------------------------------- official MFM
def parse_mfm(page: str):
    lines = html_lines(page)
    version = next((l for l in lines if re.fullmatch(r"v\d+(\.\d+)+", l)), None)

    detachments: dict[str, dict] = {}
    if "DETACHMENTS" in lines:
        cur, state = None, None
        i = lines.index("DETACHMENTS") + 1
        while i < len(lines):
            l = lines[i]
            if l in ("Terms of Website Use", "UNITS"):
                break
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            m = re.fullmatch(r"(\d+)DP", nxt)
            if m:
                cur = {"name": l, "detachment_points": int(m[1]), "tags": [], "enhancements": []}
                detachments[l.upper()] = cur
                state = "tags"
                i += 2
                continue
            if cur is None:
                i += 1
                continue
            if l == "ENHANCEMENTS":
                state = "enh"
            elif state == "tags":
                cur["tags"].append(l)
            elif state == "enh":
                if l == "LEADER:" and cur["enhancements"]:
                    cur["enhancements"][-1]["leader"] = nxt
                    i += 2
                    continue
                p = parse_price(nxt)
                if p:
                    cur["enhancements"].append({"name": l, **p})
                    i += 2
                    continue
                warn(f"MFM detachments: unparsed line '{l}'")
            i += 1
    else:
        warn("MFM: DETACHMENTS section not found")

    units: dict[str, dict] = {}
    if "UNITS" in lines:
        cur = tier = mode = pend_models = pend_item = None
        for l in lines[lines.index("UNITS") + 1:]:
            if l in ("Terms of Website Use", "Show Legends"):
                break
            if mode:
                cur[mode] = [s.strip() for s in l.split(",")]
                mode = None
                continue
            if l in ("LEADER", "SUPPORT"):
                mode = l.lower()
                continue
            if re.fullmatch(r"[▲▼]+", l) or l == "WARGEAR OPTIONS":
                continue
            if re.match(r"^YOUR .*COSTS?$", l):
                tier = {"applies_to": conv_tier(l), "options": []}
                cur["tiers"].append(tier)
                continue
            m = re.fullmatch(r"(\d+) models?", l)
            if m:
                pend_models = int(m[1])
                continue
            m = re.fullmatch(r"per (.+)", l)
            if m:
                pend_item = m[1]
                continue
            p = parse_price(l)
            if p:
                if pend_item:
                    cur["wargear_costs"].append({"item": pend_item, "per": "model", **p})
                    pend_item = None
                elif pend_models is not None and tier is not None:
                    tier["options"].append({"models": pend_models, **p})
                    pend_models = None
                else:
                    warn(f"MFM units: orphan price '{l}'")
                continue
            if not re.search(r"[a-z]", l) and "__next_f" not in l:
                cur = {"name": l, "tiers": [], "wargear_costs": []}
                units[l] = cur
                tier = None
                continue
            warn(f"MFM units: unparsed line '{l[:120]}'")
    else:
        warn("MFM: UNITS section not found")
    return version, detachments, units


# ---------------------------------------------------------------- official updates -> markdown
def updates_to_markdown(page: str, core_rules_only: bool = False) -> str:
    m = re.search(r'<h2 class="font-header pb-\d+ text-4xl">', page)
    if not m:
        warn("Updates: no version headings found")
        return ""
    start = m.start()
    end = page.find("<script", start)
    h = page[start:end if end >= 0 else len(page)]
    if core_rules_only:
        # The update log groups content under top-level <h3 ... py-4 text-4xl> sections (Core Rules, then
        # faction codexes); keep only the version heading + the "Core Rules" section.
        secs = list(re.finditer(r'<h3 class="font-header py-4 text-4xl">([^<]*)</h3>', h))
        core = next((s for s in secs if s[1] == "Core Rules"), None)
        if core:
            nxt = next((s for s in secs if s.start() > core.start()), None)
            h = h[: nxt.start() if nxt else len(h)]
        else:
            warn("Update log: no Core Rules section found")
    h = re.sub(r'<h3 class="font-header py-4 text-4xl">', "\n\n### ", h)
    h = re.sub(r"(?s)<button.*?</button>", "", h)
    h = re.sub(r"(?s)<svg.*?</svg>", "", h)
    h = re.sub(r'<h2 class="[^"]*text-4xl[^"]*">', "\n\n## ", h)
    h = re.sub(r"<h2 [^>]*>", "\n\n### ", h)
    h = re.sub(r"<h3 [^>]*>", "\n\n#### ", h)
    h = re.sub(r"</h[1-6]>", "\n", h)
    h = re.sub(r'(?s)<span class="mb-2 text-lg">\s*<div[^>]*>(.*?)</div>\s*</span>', r"\n\n**\1**\n", h)
    h = re.sub(r"</?i>", "*", h)
    h = re.sub(r"</?(b|strong)>", "**", h)
    h = re.sub(r"<br\s*/?>", "\n", h)
    h = re.sub(r"</(div|p|li)>", "\n", h)
    h = re.sub(r"<li[^>]*>", "- ", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = html.unescape(h)
    h = "\n".join(line.rstrip() for line in h.split("\n"))
    h = re.sub(r"\n{3,}", "\n\n", h)
    return h.strip()


# ---------------------------------------------------------------- community feed conversion
def conv_weapons(ws, skill_key: str) -> list:
    out = []
    for w in ws or []:
        if not w:
            continue
        profiles = w.get("profiles") or []
        first = L(profiles[0]["name"])
        base = re.split(r"\s+[–-]\s+", first, maxsplit=1)[0]
        ps = []
        for p in profiles:
            o = {}
            if len(profiles) > 1:
                o["profile"] = re.split(r"\s+[–-]\s+", L(p["name"]), maxsplit=1)[-1]
            o.update({"range": p.get("range"), "A": p.get("attacks"), skill_key: p.get("skill"),
                      "S": p.get("strength"), "AP": p.get("ap"), "D": p.get("damage"),
                      "keywords": [k for k in (L(k) for k in p.get("keywords") or []) if k]})
            ps.append(o)
        out.append({"name": base, "profiles": ps})
    return out


def conv_abilities(lst) -> list:
    out = []
    for a in lst or []:
        if not a:
            continue
        o = {"name": L(a.get("name"))}
        t = txt(L(a.get("description")))
        if t:
            o["text"] = t
        out.append(o)
    return out


def conv_rule_blocks(blocks) -> str:
    parts = []
    for b in sorted(blocks or [], key=lambda b: b.get("order", 0)):
        t = txt(L(b.get("text")))
        parts.append(f"**{t}**" if b.get("type") == "header" else t)
    return "\n\n".join(p for p in parts if p is not None).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "datasheets" / "adepta-sororitas")
    ap.add_argument("--update-log-out", type=Path, default=ROOT / "rules" / "update_log.md")
    ap.add_argument("--cache-dir", type=Path, help="folder with pre-downloaded adeptasororitas.json, "
                    "mfm.html, updates.html, update-log.html")
    args = ap.parse_args()
    out_dir: Path = args.out_dir
    stamp = dt.date.today().isoformat()

    print("Fetching sources...")
    gdc = json.loads(get_source(GDC_URL, "adeptasororitas.json", args.cache_dir))
    mfm_html = get_source(MFM_URL, "mfm.html", args.cache_dir)
    upd_html = get_source(UPDATES_URL, "updates.html", args.cache_dir)
    log_html = get_source(UPDATE_LOG_URL, "update-log.html", args.cache_dir)

    mfm_version, mfm_dets, mfm_units = parse_mfm(mfm_html)
    errata_md = updates_to_markdown(upd_html)
    log_md = updates_to_markdown(log_html, core_rules_only=True)

    datasheets = sorted(gdc["datasheets"], key=lambda d: L(d["name"]))
    names_upper = {L(d["name"]).upper(): L(d["name"]) for d in datasheets}

    def title_unit(upper: str) -> str:
        return names_upper.get(upper, upper)

    unit_dir = out_dir / "units"
    unit_dir.mkdir(parents=True, exist_ok=True)
    for f in unit_dir.glob("*.json"):
        f.unlink()

    index, matched = [], set()
    for d in datasheets:
        name = L(d["name"])
        s = slug(name)
        ab = d.get("abilities") or {}
        u: dict = {"name": name, "file": f"{s}.json"}
        if d.get("legends"):
            u["legends"] = True
        u["keywords"] = [L(k) for k in d.get("keywords") or []]
        u["faction_keywords"] = list(d.get("factions") or [])
        if d.get("modelKeywords"):
            u["model_keywords"] = [{"model": L(m["name"]), "keywords": [L(k) for k in m.get("keywords") or []]}
                                   for m in d["modelKeywords"]]
        if d.get("baseSize"):
            u["base_size"] = L(d["baseSize"])
        u["profiles"] = [{"name": L(st.get("name")), "M": st.get("m"), "T": st.get("t"), "SV": st.get("sv"),
                          "W": st.get("w"), "LD": st.get("ld"), "OC": st.get("oc")} for st in d.get("stats") or []]
        if ab.get("invul"):
            u["invulnerable_save"] = ab["invul"].get("value")
            info = txt(L(ab["invul"].get("info")))
            if info:
                u["invulnerable_save_note"] = info
        u["ranged_weapons"] = conv_weapons(d.get("rangedWeapons"), "BS")
        u["melee_weapons"] = conv_weapons(d.get("meleeWeapons"), "WS")

        abil = {"core": [L(a["name"]) for a in ab.get("core") or [] if a],
                "faction": [L(a["name"]) for a in ab.get("faction") or [] if a],
                "unit": conv_abilities(ab.get("other"))}
        wg = conv_abilities(ab.get("wargear"))
        if wg:
            abil["wargear"] = wg
        # 'Support' special ability is represented under attachment below
        sp = conv_abilities([a for a in ab.get("special") or [] if a and L(a.get("name")) != "Support"])
        if sp:
            abil["special"] = sp
        if ab.get("damaged"):
            abil["damaged"] = {"range": L(ab["damaged"].get("range")), "text": txt(L(ab["damaged"].get("description")))}
        if [p for p in ab.get("primarch") or [] if p]:
            abil["ability_groups"] = [{"name": L(p["name"]), "abilities": conv_abilities(p.get("abilities"))}
                                      for p in ab["primarch"]]
        u["abilities"] = abil

        if d.get("transport"):
            u["transport"] = txt(L(d["transport"]))
        u["composition"] = [(txt(L(c)) or "").replace("**", "") for c in d.get("composition") or []]
        u["loadout"] = (txt(L(d.get("loadout"))) or "").replace("**", "")
        u["wargear_options"] = [
            {"instruction": L(g.get("instruction")),
             "options": [{"name": L(o.get("name")), "pts": int(o.get("cost") or 0)} for o in g.get("options") or []]}
            for g in d.get("wargearOptions") or [] if L(g.get("instruction")) != "Default Wargear"]
        u["wargear_options_text"] = [re.sub(r"\s+", " ", txt(L(w)) or "") for w in d.get("wargear") or []]

        # ---- attachment (Leader / Support) -- official MFM targets are authoritative
        mfm = mfm_units.get(name.upper())
        if mfm:
            matched.add(name.upper())
        else:
            warn(f"No official MFM entry for '{name}'")
        role, official_targets = None, None
        if mfm and "leader" in mfm:
            role, official_targets = "leader", mfm["leader"]
        elif mfm and "support" in mfm:
            role, official_targets = "support", mfm["support"]
        support_ab = next((a for a in ab.get("special") or [] if a and L(a.get("name")) == "Support"), None)
        ds_text = txt(L(d["leader"])) if d.get("leader") else (txt(L(support_ab.get("description"))) if support_ab else None)
        attaches = d.get("attachesTo") or []
        if not role and attaches:
            role = attaches[0].get("type")
        if role:
            att = {"role": role}
            att["can_attach_to"] = ([title_unit(t) for t in official_targets] if official_targets
                                    else [a.get("target") for a in attaches])
            if ds_text:
                att["datasheet_text"] = re.sub(r"\s*■\s*", "\n- ", ds_text).strip()
            u["attachment"] = att
            gdc_targets = sorted(a.get("target") for a in attaches)
            if official_targets and gdc_targets != sorted(att["can_attach_to"]):
                warn(f"{name} attachment targets differ: official={att['can_attach_to']} community={gdc_targets}")

        # ---- points: official tiers (authoritative) + community feed cross-check
        pts: dict = {}
        if mfm:
            pts["official_tiers"] = mfm["tiers"]
            if mfm["wargear_costs"]:
                pts["wargear_costs"] = mfm["wargear_costs"]
        gdc_pts = sorted(({"models": int(p["models"]), "pts": int(p["cost"])} for p in d.get("points") or []),
                         key=lambda p: p["models"])
        pts["community_base"] = gdc_pts
        if d.get("additionalCost"):
            pts["community_escalation"] = {"extra_pts": int(d["additionalCost"]["cost"]),
                                           "after_n_units": int(d["additionalCost"]["afterSelections"])}
        u["points"] = pts
        if mfm and mfm["tiers"]:
            t0 = [f"{o['models']}:{o['pts']}" for o in mfm["tiers"][0]["options"]]
            c0 = [f"{o['models']}:{o['pts']}" for o in gdc_pts]
            if t0 != c0:
                warn(f"{name} base points differ: official={t0} community={c0}")
        if d.get("fluff"):
            u["fluff"] = txt(L(d["fluff"]))

        write_json(unit_dir / f"{s}.json", u)

        if mfm:
            parts = []
            for t in mfm["tiers"]:
                opts = " / ".join(f"{o['models']}m {o['pts']}" for o in t["options"])
                parts.append(opts if t["applies_to"] == "any" else f"{t['applies_to']}: {opts}")
            summary = "; ".join(parts)
        else:
            summary = "(not in MFM)"
        index.append({"name": name, "file": f"units/{s}.json", "points": summary, "role": role or ""})

    for k in mfm_units:
        if k not in matched:
            warn(f"Official MFM unit '{k}' has no community datasheet")

    # ---------------------------------------------------------------- faction.json
    dets_out = []
    for det in gdc.get("detachments") or []:
        dn = L(det["name"])
        m = mfm_dets.get(dn.upper())
        if not m:
            warn(f"Detachment '{dn}' not in official MFM")
        o: dict = {"name": dn}
        if m:
            m["name"] = dn
            o["detachment_points"] = m["detachment_points"]
            # tags = official force dispositions / unique tags (e.g. TAKE AND HOLD, UNIQUE: REVEREND)
            o["tags"] = m["tags"]
        else:
            o["detachment_points"] = det.get("detachmentPoints")
        o["rules"] = [{"name": L(r["name"]), "text": conv_rule_blocks(r.get("rules"))}
                      for blk in gdc["rules"].get("detachment") or [] if blk.get("detachment") == dn
                      for r in blk.get("rules") or []]
        enhs = []
        for e in gdc.get("enhancements") or []:
            if e.get("detachment") != dn:
                continue
            en = L(e["name"])
            eo: dict = {"name": en}
            om = None
            if m:
                om = next((x for x in m["enhancements"]
                           if x["name"] == en or re.sub(r"\s*\(Upgrade\)$", "", x["name"]) == en), None)
            if om:
                eo["pts"] = om["pts"]
                if om.get("change"):
                    eo["change"] = om["change"]
                if om.get("leader"):
                    eo["leader"] = om["leader"]
            else:
                eo["pts"] = int(e.get("cost") or 0)
                warn(f"Enhancement '{en}' ({dn}) not in official MFM; using community cost")
            if e.get("keywords"):
                eo["restricted_to"] = [L(k) for k in e["keywords"]]
            if e.get("excludes"):
                eo["excludes"] = [L(k) for k in e["excludes"]]
            eo["text"] = txt(L(e.get("description")))
            enhs.append(eo)
        o["enhancements"] = enhs
        o["stratagems"] = [{"name": L(s_.get("name")), "cp": s_.get("cost"), "type": L(s_.get("type")),
                            "turn": L(s_.get("turn")), "phase": [L(p) for p in s_.get("phase") or []],
                            "when": txt(L(s_.get("when"))), "target": txt(L(s_.get("target"))),
                            "effect": txt(L(s_.get("effect")))}
                           for s_ in gdc.get("stratagems") or [] if s_.get("detachment") == dn]
        dets_out.append(o)
    write_json(out_dir / "faction.json", {
        "faction": "Adepta Sororitas",
        "army_rules": [{"name": L(r["name"]), "text": conv_rule_blocks(r.get("rules"))} for r in gdc["rules"].get("army") or []],
        "detachments": dets_out,
    })

    # ---------------------------------------------------------------- points.json
    pts_units = []
    for mu in mfm_units.values():
        o = {"name": title_unit(mu["name"]), "tiers": mu["tiers"]}
        if mu["wargear_costs"]:
            o["wargear_costs"] = mu["wargear_costs"]
        for role in ("leader", "support"):
            if role in mu:
                o[role] = [title_unit(t) for t in mu[role]]
        pts_units.append(o)
    write_json(out_dir / "points.json", {"source": MFM_URL, "version": mfm_version, "fetched": stamp,
                                         "detachments": list(mfm_dets.values()), "units": pts_units})

    # ---------------------------------------------------------------- errata.md / update_log.md
    write_text(out_dir / "errata.md",
               f"# Adepta Sororitas — official errata & FAQ\n\nSource: {UPDATES_URL}\nFetched: {stamp}\n\n{errata_md}\n")
    if log_md:
        write_text(args.update_log_out,
                   f"# Warhammer 40,000 — official core rules & event companion update log\n\n"
                   f"Source: {UPDATE_LOG_URL}\nFetched: {stamp}\n\n{log_md}\n")

    # ---------------------------------------------------------------- README.md
    rows = "\n".join(f"| [{i['name']}]({i['file']}) | {i['points']} | {i['role']} |" for i in index)
    warn_block = "\n".join(f"- {w}" for w in warnings) if warnings else "- none"
    updated = str(gdc.get("updated", ""))[:10]
    readme = f"""# Adepta Sororitas — structured datasheets

Generated by [tools/build_sororitas_datasheets.py](../../tools/build_sororitas_datasheets.py) on {stamp}.
Do not hand-edit; re-run the script to refresh:

```
py -3.15 tools/build_sororitas_datasheets.py
```

## Sources (precedence: official first)

| Data | Source | Version |
|---|---|---|
| Points tiers, Leader/Support targets, wargear costs, detachment points, enhancement costs | [Munitorum Field Manual (official)]({MFM_URL}) | {mfm_version} |
| Errata & FAQ | [Faction updates (official)]({UPDATES_URL}) | see [errata.md](errata.md) |
| Core rules / event companion updates | [Update log (official)]({UPDATE_LOG_URL}) | see [rules/update_log.md](../../rules/update_log.md) |
| Full datasheets (stats, weapons, abilities, wargear options, composition), army/detachment rules, stratagems, enhancement text | [Game Datacards feed]({GDC_URL}) (community; same data as [munitorum.benchwarmers.games](https://munitorum.benchwarmers.games/factions/adepta-sororitas/)) | data v{gdc.get('compatibleDataVersion')}, updated {updated} |

Legends datasheets (Battle Sanctum, Celestian Sacresant Aveline, Crusaders, Death Cult Assassins, Repressor)
are not in either feed; see Wahapedia if needed.

## Files

- [points.json](points.json) — official MFM data only.
- [faction.json](faction.json) — army rules, detachments (DP, tags, rules, enhancements with official costs, stratagems).
- [errata.md](errata.md) — official errata/FAQ text.
- `units/<unit>.json` — one merged datasheet per unit:
  - `profiles`, `invulnerable_save`, `ranged_weapons` / `melee_weapons` (each weapon has one or more `profiles`)
  - `abilities` (`core`, `faction`, `unit`, `wargear`, `special`, `damaged`, `ability_groups`)
  - `composition`, `loadout`, `wargear_options` (structured, with per-option `pts`), `wargear_options_text`
  - `attachment.can_attach_to` — **official** Leader/Support targets (`role` = leader|support)
  - `points.official_tiers` — **official** prices; `applies_to` is which copy of the unit the price is for
    (e.g. `1st to 2nd` / `3rd+`; `any` = flat). `points.wargear_costs` = official per-model wargear surcharges.
    `community_*` fields are the feed's values, kept for cross-checking.

## Units

| Unit | Official points (models → pts) | Attaches as |
|---|---|---|
{rows}

## Cross-check warnings from last build

{warn_block}
"""
    write_text(out_dir / "README.md", readme)

    print(f"Wrote {len(index)} unit files to {unit_dir}")
    print(f"Warnings: {len(warnings)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
