"""Validate Adepta Sororitas WTC-format list files against the generated data and the owned collection.

Checks (Core Rules 25.03 / 25.04, data from datasheets/adepta-sororitas/):
  * each unit's points = official tier price for that copy + wargear surcharges + enhancement
  * unit totals, attached-unit totals and Army Points add up, and are within the battle size
  * detachment points (1000: 2 DP or one 3 DP detachment; 1500/2000: 3 DP), no two REVEREND detachments,
    disposition offered by a selected detachment
  * unit limits (1000: 2, 1500/2000: 3; Battleline/Dedicated Transport x2; Epic Hero 1)
  * enhancements: from a selected detachment, keyword restrictions, Character-only unless Upgrade,
    no Epic Heroes, no duplicates (except Upgrades), one per attached unit, count limit (2 / 4;
    Sanctified Orators ones don't count)
  * Leader/Support targets (official), every Support unit attached, exactly one Warlord
  * owned collection + allowed proxies (see CLAUDE.md "Effective pool per list")
  * every Dedicated Transport has an "Embarked at start:" note

Usage:  py -3.15 tools/check_list.py lists/2000pts/Some_List.wtc.txt [more files...]
        py -3.15 tools/check_list.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DS = ROOT / "datasheets" / "adepta-sororitas"

# ---- owned collection + proxies (keep in sync with CLAUDE.md "Effective pool per list")
CHAR_CAP = {"Canoness": 4, "Canoness with Jump Pack": 2, "Palatine": 4, "Dialogus": 3, "Dogmata": 3,
            "Imagifier": 3, "Ministorum Priest": 2, "Hospitaller": 1, "Morvenn Vahl": 1,
            "Intranzia Fraye": 1, "Saint Celestine": 1}
SQUAD_CAP = {"Battle Sisters Squad": (2, 10), "Dominion Squad": (1, 10), "Retributor Squad": (1, 5),
             "Celestian Sacresants": (1, 10), "Arco-flagellants": (2, 10), "Repentia Squad": (2, 10),
             "Paragon Warsuits": (2, 3)}
JUMP_MODELS = 10          # Seraphim + Zephyrim models combined
WALKERS = (2, 4)          # Penitent Engine models max, Penitent Engine + Mortifier models max
VEHICLES = 3              # Rhino + Immolator + Castigator + Exorcist; Rhino is the only flexible model
NOT_OWNED = {"Sisters Novitiate Squad", "Celestian Insidiants", "Sanctifiers", "Daemonifuge",
             "Aestred Thurga and Agathae Dolan", "Junith Eruita", "Triumph of Saint Katherine"}


def load():
    units = {}
    for f in (DS / "units").glob("*.json"):
        u = json.loads(f.read_text(encoding="utf-8"))
        units[u["name"].lower()] = u
    fac = json.loads((DS / "faction.json").read_text(encoding="utf-8"))
    enh = {}
    for d in fac["detachments"]:
        for e in d["enhancements"]:
            enh[e["name"].lower()] = {**e, "det": d["name"], "upgrade": "(Upgrade)" in e["name"]}
    dets = {d["name"].lower(): d for d in fac["detachments"]}
    return units, enh, dets


UNITS, ENH, DETS = load()


def ds(name: str) -> dict:
    u = UNITS.get(name.lower())
    if not u:
        raise KeyError(f"unknown datasheet '{name}'")
    return u


def tier_match(applies: str, n: int) -> bool:
    if applies == "any":
        return True
    if m := re.match(r"^(\d+)\w*\s+to\s+(\d+)", applies):
        return int(m[1]) <= n <= int(m[2])
    if m := re.match(r"^(\d+)\w*\+$", applies):
        return n >= int(m[1])
    if m := re.match(r"^(\d+)\w*$", applies):
        return n == int(m[1])
    raise ValueError(applies)


def price(name: str, models: int, copy: int) -> int:
    tiers = ds(name)["points"]["official_tiers"]
    t = next(t for t in tiers if tier_match(t["applies_to"], copy))
    o = next((o for o in t["options"] if o["models"] == models), None)
    if o is None:
        raise ValueError(f"{name}: no price for {models} models (legal sizes: {[o['models'] for o in t['options']]})")
    return o["pts"]


# ---------------------------------------------------------------- parsing
UNIT_RE = re.compile(r"^(?P<ind> *)(?P<name>[^•].*?) \((?P<pts>\d+) pts\)\s*$")
ITEM_RE = re.compile(r"^(?P<ind> *)• (?P<text>.+?)\s*$")


class Unit:
    def __init__(self, name, pts, group=None):
        self.name, self.stated, self.group = name, pts, group
        self.items: list[tuple[int, str]] = []   # (indent, text)
        self.enh = None
        self.warlord = False
        self.proxy = None
        self.calc = 0

    @property
    def models(self) -> int:
        groups = []
        for i, (ind, t) in enumerate(self.items):
            nxt = self.items[i + 1][0] if i + 1 < len(self.items) else -1
            if nxt > ind and ind == self.items[0][0]:
                m = re.match(r"^(\d+)x ", t)
                groups.append(int(m[1]) if m else 1)
        return sum(groups) if groups else 1

    def count_item(self, item: str) -> int:
        n = 0
        for ind, t in self.items:
            m = re.match(r"^(?:(\d+)x )?(.+)$", t)
            if m[2].lower() == item.lower():
                # count only leaf items (weapons), not model-group headers
                n += int(m[1] or 1)
        return n


def parse(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    hdr, units, groups, notes = {}, [], [], []
    section, cur, grp = None, None, None
    for raw in lines:
        if not raw.strip() or raw.startswith("+++"):
            continue
        if section is None and ":" in raw and not raw.endswith(":"):
            k, v = raw.split(":", 1)
            hdr[k.strip()] = v.strip()
            continue
        if re.match(r"^[A-Z ]+:$", raw):
            section, cur, grp = raw[:-1], None, None
            continue
        if section == "NOTES":
            m = ITEM_RE.match(raw)
            if m:
                notes.append(m["text"])
            continue
        m = UNIT_RE.match(raw)
        if m:
            name = m["name"]
            if section == "ATTACHED UNITS" and m["ind"] == "":
                grp = {"title": name, "stated": int(m["pts"]), "members": []}
                groups.append(grp)
                cur = None
                continue
            cur = Unit(name, int(m["pts"]), grp if section == "ATTACHED UNITS" else None)
            if cur.group:
                cur.group["members"].append(cur)
            units.append(cur)
            continue
        m = ITEM_RE.match(raw)
        if m and cur:
            t = m["text"]
            if t.startswith("Enhancement: "):
                cur.enh = t[len("Enhancement: "):]
            elif t == "Warlord":
                cur.warlord = True
            else:
                cur.items.append((len(m["ind"]), t))
            continue
        if section is None:
            continue
        raise ValueError(f"{path.name}: cannot parse line: {raw!r}")
    for n in notes:
        if m := re.match(r"^Proxy: (.+) \(proxied by (.+)\)$", n):
            for u in units:
                if u.name == m[1] and u.proxy is None:
                    u.proxy = m[2]
                    break
    return hdr, units, groups, notes


# ---------------------------------------------------------------- checks
def check(path: Path) -> list[str]:
    err: list[str] = []
    hdr, units, groups, notes = parse(path)
    size_m = re.search(r"(\d+)pts", str(path.parent.name))
    size = int(size_m[1]) if size_m else 2000
    small = size <= 1000
    limit, enh_limit, dp_limit = (2, 2, 2) if small else (3, 4, 3)

    for u in units:
        try:
            u.name = ds(u.name)["name"]   # normalize to the official datasheet spelling
        except KeyError as e:
            err.append(str(e))
    if err:
        return err

    # points
    copies: dict[str, int] = {}
    for u in units:
        copies[u.name] = copies.get(u.name, 0) + 1
        try:
            p = price(u.name, u.models, copies[u.name])
        except ValueError as e:
            err.append(str(e))
            continue
        for w in ds(u.name)["points"].get("wargear_costs", []):
            p += w["pts"] * u.count_item(w["item"])
        if u.enh:
            e = ENH.get(u.enh.lower())
            if not e:
                err.append(f"unknown enhancement '{u.enh}'")
            else:
                p += e["pts"]
        u.calc = p
        if p != u.stated:
            err.append(f"{u.name}: stated {u.stated} pts, calculated {p} (copy #{copies[u.name]}, {u.models} models)")
    for g in groups:
        s = sum(m.stated for m in g["members"])
        if s != g["stated"]:
            err.append(f"attached unit '{g['title']}': stated {g['stated']}, members sum to {s}")
    total = sum(u.stated for u in units)
    if str(total) != hdr.get("Army Points"):
        err.append(f"Army Points {hdr.get('Army Points')} but units sum to {total}")
    if total > size:
        err.append(f"{total} pts exceeds {size}")

    # detachments / disposition
    det_names = [d.strip() for d in hdr.get("Detachment(s)", "").split(",") if d.strip()]
    dets = []
    for d in det_names:
        if d.lower() not in DETS:
            err.append(f"unknown detachment '{d}'")
        else:
            dets.append(DETS[d.lower()])
    dp = sum(d["detachment_points"] for d in dets)
    if not (dp <= dp_limit or (small and len(dets) == 1 and dp == 3)):
        err.append(f"{dp} DP exceeds {dp_limit}")
    if sum("UNIQUE: REVEREND" in d["tags"] for d in dets) > 1:
        err.append("two REVEREND detachments")
    disps = {t for d in dets for t in d["tags"] if not t.startswith("UNIQUE")}
    if hdr.get("Disposition", "").upper() not in disps:
        err.append(f"disposition '{hdr.get('Disposition')}' not offered by {sorted(disps)}")

    # unit limits
    for name, n in copies.items():
        kw = ds(name)["keywords"]
        lim = 1 if "Epic Hero" in kw else (2 * limit if ("Battleline" in kw or "Dedicated Transport" in kw) else limit)
        if n > lim:
            err.append(f"{name} x{n} exceeds unit limit {lim}")

    # enhancements
    enhs = [u for u in units if u.enh]
    names = [u.enh.lower() for u in enhs]
    for n in set(names):
        if names.count(n) > 1 and not ENH[n]["upgrade"]:
            err.append(f"duplicate enhancement {n}")
    counted = len({n for n in names if n in ENH and ENH[n]["det"] != "Sanctified Orators"})
    if counted > enh_limit:
        err.append(f"{counted} enhancements exceed {enh_limit}")
    hdr_enh = hdr.get("Army Enhancements (list on which model)", "")
    for u in enhs:
        e = ENH.get(u.enh.lower())
        if not e:
            continue
        kw = ds(u.name)["keywords"]
        if e["det"] not in det_names:
            err.append(f"{u.enh} is from {e['det']}, which is not selected")
        if not e["upgrade"] and "Character" not in kw:
            err.append(f"{u.enh} on non-Character {u.name}")
        if "Epic Hero" in kw:
            err.append(f"enhancement on Epic Hero {u.name}")
        req = [r for r in e.get("restricted_to", []) if r not in ("Adepta Sororitas", "Character")]
        if req and not any(r in kw or r.lower() == u.name.lower() for r in req):
            err.append(f"{u.enh} requires {req}; {u.name} has {kw}")
        # "excluding X units": check the whole (attached) unit, not just the bearer
        unit_kw = {k for m in (u.group["members"] if u.group else [u]) for k in ds(m.name)["keywords"]}
        bad = [x for x in e.get("excludes", []) if x in unit_kw]
        if bad:
            err.append(f"{u.enh} cannot go in a {bad} unit ({u.name})")
        if u.enh not in hdr_enh:
            err.append(f"{u.enh} missing from header enhancement list")
    for g in groups:
        if sum(1 for m in g["members"] if m.enh) > 1:
            err.append(f"attached unit '{g['title']}' has more than one enhancement")

    # attachments
    for g in groups:
        mem = g["members"]
        chars = [m for m in mem if ds(m.name).get("attachment")]
        bodies = [m for m in mem if not ds(m.name).get("attachment")]
        if len(bodies) != 1:
            err.append(f"attached unit '{g['title']}' needs exactly one bodyguard unit")
            continue
        body = bodies[0].name
        roles = {"leader": 0, "support": 0}
        for c in chars:
            a = ds(c.name)["attachment"]
            roles[a["role"]] += 1
            ok = body in a["can_attach_to"]
            if body == "Repentia Squad" and c.enh == "Catechism of Divine Penitence":
                ok = True   # MFM: Catechism bearer gains LEADER: REPENTIA SQUAD
            if not ok:
                err.append(f"{c.name} cannot {a['role']} {body}")
        if roles["leader"] > 1 or roles["support"] > 1:
            err.append(f"attached unit '{g['title']}' has {roles}")
    for u in units:
        a = ds(u.name).get("attachment")
        if a and a["role"] == "support" and not u.group:
            err.append(f"Support unit {u.name} must be attached")
    wl = [u for u in units if u.warlord]
    if len(wl) != 1:
        err.append(f"{len(wl)} Warlords")
    elif "Character" not in ds(wl[0].name)["keywords"]:
        err.append(f"Warlord {wl[0].name} is not a Character")

    # ownership + proxies
    for name, n in copies.items():
        if name in NOT_OWNED:
            err.append(f"{name} is not owned")
        if name in CHAR_CAP and n > CHAR_CAP[name]:
            err.append(f"{name} x{n} exceeds owned+proxy cap {CHAR_CAP[name]}")
    for name, (n_max, m_max) in SQUAD_CAP.items():
        us = [u for u in units if u.name == name]
        if len(us) > n_max:
            err.append(f"{name}: {len(us)} units, own {n_max}")
        for u in us:
            if u.models > m_max:
                err.append(f"{name}: {u.models} models, own {m_max}")
    jump = sum(u.models for u in units if u.name in ("Seraphim Squad", "Zephyrim Squad"))
    if jump > JUMP_MODELS:
        err.append(f"{jump} Seraphim/Zephyrim models, own {JUMP_MODELS}")
    pe = sum(u.models for u in units if u.name == "Penitent Engines")
    mo = sum(u.models for u in units if u.name == "Mortifiers")
    if pe > WALKERS[0] or pe + mo > WALKERS[1]:
        err.append(f"{pe} Penitent Engines + {mo} Mortifiers exceed owned walkers")
    veh = {v: copies.get(v, 0) for v in ("Sororitas Rhino", "Immolator", "Castigator", "Exorcist")}
    extra = (veh["Sororitas Rhino"] + max(0, veh["Immolator"] - 1) + max(0, veh["Castigator"] - 1) + veh["Exorcist"])
    if sum(veh.values()) > VEHICLES or extra > 1:
        err.append(f"vehicles {veh} exceed owned pool (1 Rhino, 1 Immolator, 1 Castigator; Rhino may proxy one)")

    # dedicated transports need passengers
    dts = sum(1 for u in units if "Dedicated Transport" in ds(u.name)["keywords"])
    emb = sum(1 for n in notes if n.startswith("Embarked at start:"))
    if dts != emb:
        err.append(f"{dts} Dedicated Transports but {emb} 'Embarked at start:' notes")
    return err


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--all", action="store_true", help="check every *.wtc.txt under lists/<N>pts/")
    a = ap.parse_args()
    files = sorted((ROOT / "lists").glob("*pts/*.wtc.txt")) if a.all else a.files
    bad = 0
    for f in files:
        try:
            errs = check(f)
        except Exception as e:  # noqa: BLE001
            errs = [f"{type(e).__name__}: {e}"]
        rel = f.resolve().relative_to(ROOT) if f.resolve().is_relative_to(ROOT) else f
        print(f"{'OK  ' if not errs else 'FAIL'} {rel}")
        for e in errs:
            print(f"       - {e}")
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
