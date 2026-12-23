# Warhammer 40,000 Lists

A personal reference repo for building and checking Warhammer 40,000 (11th edition) army lists, currently
focused on Adepta Sororitas. Rules baseline: **rules revision v1.7 (December 9, 2026)**. Used together with
Claude Code — see [CLAUDE.md](CLAUDE.md) for the rules and workflow that govern how rules questions get
answered and how lists get built.

## Layout

- **[rules/](rules/)** — official core rules and Core & Key universal rules updates PDFs, plus
  [update_log.md](rules/update_log.md): the official core rules / event companion update log (v1.7),
  generated from https://40k-rules.warhammer-community.com/en/update-log.
- **[faction_pack/](faction_pack/)** — official Adepta Sororitas faction pack PDF.
- **[event_companion/](event_companion/)** — meant for the official Event Companion (match setup) PDFs;
  currently holds only a duplicate of the Sororitas faction pack.
- **[datasheets/adepta-sororitas/](datasheets/adepta-sororitas/)** — generated, structured faction data
  (see its [README](datasheets/adepta-sororitas/README.md)): one JSON per unit (stats, weapons, abilities,
  wargear options, official points tiers, Leader/Support targets), `faction.json` (army rules,
  detachments, enhancements, stratagems), `points.json` (official Munitorum Field Manual) and
  `errata.md` (official faction errata/FAQ). Never hand-edit; regenerate it.
- **[tools/](tools/)** — Python 3.15 scripts (standard library only):
  - [build_sororitas_datasheets.py](tools/build_sororitas_datasheets.py) — rebuilds
    `datasheets/adepta-sororitas/` and `rules/update_log.md` from the official site and the Game
    Datacards feed.
  - [check_list.py](tools/check_list.py) — validates `.wtc.txt` lists: points, detachments, unit limits,
    enhancements, Leader/Support, transports, owned collection + proxies.
- **[lists/](lists/)** — the collection and built army lists:
  - [available_units.wtc.txt](lists/available_units.wtc.txt) — every unit actually owned (the hard cap on
    units and model counts; wargear is free, points in it are ignored).
  - `1000pts/`, `1500pts/`, `2000pts/` — one WTC-format file per list, named after its detachment(s)
    (e.g. `2000pts/Penitent_Host_Sacred_Champions__crusade.wtc.txt`), sometimes with a Lexmechanic
    scouting report PDF alongside.
- **[meta/](meta/)** — dated competitive meta snapshots (winning detachments and units from Listhammer /
  WAR FRONT).

## Common commands

```
py -3.15 tools/build_sororitas_datasheets.py     # refresh faction data + rules update log
py -3.15 tools/check_list.py --all               # validate every list
py -3.15 tools/check_list.py lists/2000pts/X.wtc.txt
```

## Working with this repo

See [CLAUDE.md](CLAUDE.md) for:
- the source-priority order for rules questions (and the requirement to cite source + section),
- the source-priority order for army list building and how to read the generated data,
- battle-size rules (1500 pts uses Strike Force rules), the owned collection and allowed proxies,
- list file format and naming, and where to find tournament lists (listhammer.info) and meta data.
