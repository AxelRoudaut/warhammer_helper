# Warhammer 40,000 Lists — CLAUDE.md

This project is for building and checking Warhammer 40,000 (11th Edition) army lists and answering rules
questions, currently focused on Adepta Sororitas.

## Repository layout

- [rules/](rules/) — official core rules + "Core & Key Universal Rules Updates" PDFs (English).
- [faction_pack/](faction_pack/) — official faction pack PDF(s) (currently Adepta Sororitas).
- [event_companion/](event_companion/) — meant for the official Event Companion (match setup) PDFs.
  **It currently holds only a duplicate of the Sororitas faction pack, not an event companion.**
- [datasheets/adepta-sororitas/](datasheets/adepta-sororitas/) — generated, structured Sororitas data
  (see "Datasheet data" below). Never hand-edit; regenerate with the script.
- [tools/build_sororitas_datasheets.py](tools/build_sororitas_datasheets.py) — rebuilds that folder and
  [rules/update_log.md](rules/update_log.md) (official core rules / event companion update log).
- [lists/](lists/) — the collection file and built army lists (see "List files").

Local PDF filenames change with every GW re-release, so refer to them by folder and pick the file there
rather than relying on a remembered filename.

## Check for newer official releases

The PDFs and the generated datasheets are snapshots and go stale. GW publishes updated core rules,
universal rules updates, faction packs, and points (Munitorum Field Manual) periodically. Before relying
on them where currency matters (the user asks about a recent change, or a ruling/points value looks off):

1. **Points/errata:** the build script stamps the official MFM version into
   [datasheets/adepta-sororitas/points.json](datasheets/adepta-sororitas/points.json) (`version`) and the
   fetch date into [README.md](datasheets/adepta-sororitas/README.md). Compare against
   https://40k-rules.warhammer-community.com/en/adepta-sororitas — if the version differs, re-run the
   script (it is cheap, read-only against the web, and only rewrites `datasheets/adepta-sororitas/`).
2. **PDFs:** fetch https://www.warhammer-community.com/en-gb/downloads/warhammer-40000/ and check for a
   newer core rules / universal rules update / faction pack / event companion than the local file. If one
   exists, flag it and ask before downloading. On confirmation, replace the old PDF (delete it, don't keep
   both).

After either kind of update, re-check every list in [lists/](lists/) against the new data (points,
wargear, Leader/Support eligibility per "Verifying a list" below) and update any list whose values or
legality changed.

## Rules questions — order of precedence

Consult in this order and stop at the first source that answers the question:

The rules baseline is **Warhammer 40,000 11th edition, rules revision v1.7 (December 9, 2026)**, per the
user. If the official site shows a newer revision, flag it before relying on the local copies.

1. Official core rules & event companion update log (v1.7):
   [rules/update_log.md](rules/update_log.md), generated from
   https://40k-rules.warhammer-community.com/en/update-log (newer than the PDFs; overrides them)
2. Official universal rules updates PDF in [rules/](rules/) (`*universal_rules_updates*`)
3. Official core rules PDF in [rules/](rules/) (`*core_rules*`)
4. Faction-specific errata/FAQ: [datasheets/adepta-sororitas/errata.md](datasheets/adepta-sororitas/errata.md)
   (official, from https://40k-rules.warhammer-community.com/en/adepta-sororitas/updates)
5. Core rules on Wahapedia: https://wahapedia.ru/wh40k11ed/the-rules/core-rules/ (also the practical way
   to read the core rules text here: no PDF renderer is installed, so the local PDFs can't be read directly)
6. Rules appendix on Wahapedia: https://wahapedia.ru/wh40k11ed/the-rules/rules-appendix/
7. Match setup rules (1v1, doubles): the official Event Companion PDFs in
   [event_companion/](event_companion/) — currently missing locally; if needed, get them from the
   downloads page above (ask before downloading).

**Always cite the source and chapter/section number in responses** (e.g. "Core Rules, 06.01") so the
user can verify the ruling.

## Army list building — order of precedence

1. Official faction pack PDF in [faction_pack/](faction_pack/) (detachments, rules text)
2. Official online data, via the generated files in
   [datasheets/adepta-sororitas/](datasheets/adepta-sororitas/): points, Leader/Support targets, wargear
   costs, detachment points, enhancement costs (from the Munitorum Field Manual), plus errata
3. Community datasheets (stats, weapons, abilities, wargear options), same folder — sourced from the
   Game Datacards feed that powers https://munitorum.benchwarmers.games/factions/adepta-sororitas/
4. Wahapedia, as a fallback or for Legends units:
   https://wahapedia.ru/wh40k11ed/factions/adepta-sororitas/

For other factions there is no local data yet; use the official site
(`https://40k-rules.warhammer-community.com/en/<faction>`), then Wahapedia. The build script can be
adapted per faction (Game Datacards file names are listed in
`https://munitorum.benchwarmers.games/maker/data/factions.js`).

## Datasheet data (`datasheets/adepta-sororitas/`)

Refresh before building or validating a list if the data may be stale:

```
py -3.15 tools/build_sororitas_datasheets.py
```

**Scripting:** write helper scripts in Python 3.15 (standard library only), not PowerShell. Run them with
`py -3.15` (or `python` once Python 3.15 is on PATH; until then `python` may resolve to the Microsoft Store
stub). Throwaway scripts go in the scratchpad; reusable ones go in [tools/](tools/).

The script prints cross-check warnings (official vs community points, attach targets) and records them
at the bottom of the folder's README — read them after a run.

- `units/<unit>.json` — one merged datasheet per unit:
  - `points.official_tiers[]` — **authoritative** prices. Each tier has `applies_to` (`any`,
    `1st to 2nd`, `3rd+`, `1st to 3rd`, `4th+`, `1st`, `2nd+`) and `options[]` of `{models, pts}`.
    11th edition prices escalate for repeat copies of a datasheet: e.g. the 3rd Repentia Squad costs
    more than the first two. Count copies of each datasheet in the list and price each copy by its tier.
  - Multi-size units list each legal size as its own option (e.g. Repentia 5 → 70 / 10 → 150).
    Mortifiers and Penitent Engines are *one unit of 1–2 models*, not separate single-model units.
  - `points.wargear_costs[]` — official per-model wargear surcharges (everything else is 0 pts).
    As of MFM v1.7: Dominion Squad meltagun +5, Immolator twin multi-melta +15, Paragon Warsuits
    multi-melta +5, Retributor Squad multi-melta +5. Re-read the file rather than trusting this list.
  - `wargear_options[]` — structured legal swaps (`instruction` + `options[]`), with
    `wargear_options_text[]` as the verbatim datasheet wording for conditions ("if this model is
    equipped with…").
  - `attachment` — `role` (`leader` or `support`) and `can_attach_to[]` from the **official** MFM.
  - `profiles`, `invulnerable_save`, `ranged_weapons` / `melee_weapons`, `abilities`, `composition`,
    `loadout`, `keywords`.
- `points.json` — official MFM data only (units + detachments with DP, tags and enhancement costs).
- `faction.json` — army rules, and per detachment: DP, tags (force disposition / unique tags), rules,
  enhancements (official cost, restrictions, text), stratagems.
- `errata.md` — official errata/FAQ text.

Legends datasheets (Crusaders, Repressor, Death Cult Assassins, Celestian Sacresant Aveline, Battle
Sanctum) are not in the generated data; use Wahapedia for those.

## Verifying a list

After writing or editing any list file, run the checker and fix every failure before handing it over:

```
py -3.15 tools/check_list.py lists/2000pts/Some_List.wtc.txt   # or --all
```

It checks points (official tiers per copy, wargear surcharges, enhancements, totals), detachment
points/disposition, unit limits, enhancement rules, Leader/Support targets, the owned collection +
proxies (its caps mirror "Effective pool per list" below; keep both in sync), and that every Dedicated
Transport has an `Embarked at start:` note. List files must end with a `NOTES:` section holding
`• Embarked at start: <transport>: <passengers>` and `• Proxy: <datasheet> (proxied by <model>)` lines.
It does not judge tactics or check wargear-option legality; do those by reading `wargear_options`.

- **Points:** take them from `points.official_tiers` / `wargear_costs` / `points.json`, never from
  memory or from the points printed in the collection file or an existing list (those go stale).
- **Leader/Support:** a character can only join a unit named in its `attachment.can_attach_to`. Never
  infer eligibility from lore or thematic fit. Examples: Ministorum Priest can lead Arco-Flagellants but
  not Celestian Sacresants or Retributor Squad; nothing can lead a Repentia Squad (except a character
  given the Catechism of Divine Penitence enhancement in Penitent Host); Saint Celestine attaches only to
  Seraphim or Zephyrim Squads. Support characters (Dialogus, Dogmata, Hospitaller, Imagifier) have the
  Support ability and can join a unit alongside its Leader — check the core rules for the Support rule.
- **Enhancements:** check `faction.json` for cost, `restricted_to` keywords and detachment.
- **Detachments:** check DP and tags in `faction.json` / `points.json` against the mission's
  force disposition.

## Adepta Sororitas collection constraint

Only use units/models/wargear the user actually owns, as listed in
[lists/available_units.wtc.txt](lists/available_units.wtc.txt). Treat the quantities and loadouts there
as the hard cap on **units and model counts** — do not include units absent from it. **Wargear is free:**
the user confirmed (2026-12-23) that each owned unit may use any legal loadout from its datasheet's
`wargear_options` (models are magnetized / counts-as), so the weapons printed in the file are not a cap.
The file is a WTC-format export whose points values are incidental and may be stale; use it for *what*
is owned, not for costs or loadouts.

### Allowed proxies

The user accepts these substitutions, which extend the collection beyond the literal file:

- **Model swaps:** an owned model may be fielded as another datasheet. Each physical model is used once
  per list, so a swap uses up the owned model it replaces (e.g. one Rhino used as an Exorcist can't also
  be fielded as a Rhino in the same list). The quantity cap is the owned count of the source model.
  - **Sororitas Rhino** → **Exorcist**, **Castigator** or **Immolator**
  - **Seraphim Squad** → **Zephyrim Squad** (same model count as the owned Seraphim squad)
  - **Penitent Engines** → **Mortifiers**
- **Spare proxy character models:** the user has several proxy models that can stand in for
  **Canoness**, **Canoness with Jump Pack**, **Dialogus**, **Dogmata**, **Imagifier** and **Palatine**,
  in addition to the copies listed in the collection file — **at most 2 extra of each** of those
  datasheets per list (e.g. up to 2 Palatines beyond those owned).

When fielding a datasheet through a proxy, its wargear may be any legal loadout from that datasheet's
`wargear_options`, not the source model's loadout. Proxied units must still satisfy every normal rule
(points including repeat-copy price tiers, any datasheet limits, Leader/Support eligibility). In the list, name the unit by the
datasheet it is played as and flag proxies to the user in the reply (e.g. "Exorcist (proxied by Sororitas
Rhino)").

### Effective pool per list (owned + proxies)

Derived from the collection file (as of 2026-12-23) and the proxy rules above. If the collection file
changes, the collection file wins and this table must be updated.

The loadouts below are what the models are currently built with; any legal loadout is allowed.

| Datasheet | Max per list | Owned loadout / notes |
|---|---|---|
| Canoness | 4 (2 owned + 2 proxy) | owned: blessed blade + condemnor boltgun; plasma pistol + power weapon + rod of office |
| Canoness with Jump Pack | 2 (proxy only) | |
| Palatine | 4 (2 owned + 2 proxy) | owned: palatine blade + plasma pistol |
| Dialogus / Dogmata / Imagifier | 3 each (1 owned + 2 proxy) | |
| Ministorum Priest | 2 | zealot's vindictor |
| Hospitaller | 1 | |
| Morvenn Vahl | 1 | |
| Intranzia Fraye | 1 | |
| Saint Celestine | 1 | with 2 Geminae Superia |
| Battle Sisters Squad | 2 × 10 | each: simulacrum, 1 Ministorum flamer, 1 meltagun, Superior plasma pistol + power weapon |
| Dominion Squad | 1 × 10 | simulacrum, 4 Ministorum flamers, Superior plasma pistol + power weapon (no meltaguns) |
| Retributor Squad | 1 × 5 | 4 heavy bolters, Superior plasma pistol + power weapon (no multi-meltas) |
| Celestian Sacresants | 1 × 10 | 9 anointed halberds, Superior hallowed mace + inferno pistol |
| Arco-Flagellants | 2 × 10 | |
| Repentia Squad | 2 × 10 | |
| Paragon Warsuits | 2 × 3 | each: Superior heavy bolter, 2 Ministorum heavy flamers, war maces (no multi-meltas) |
| Seraphim Squad / Zephyrim Squad | 2 squads of 5 in total, any split | Seraphim: 2 with hand flamers |
| Penitent Engines / Mortifiers | 4 models in total | own 2 Penitent Engines (buzz-blade + flail, flamers) and 2 Mortifiers (2 heavy bolters, buzz-blade + flail, both with anchorite sarcophagus — only 1 per unit may keep it if combined into a 2-model unit). Each datasheet is a 1–2 model unit. |
| Sororitas Rhino / Immolator / Castigator / Exorcist | 3 vehicles in total | own 1 Rhino, 1 Immolator (twin heavy bolter), 1 Castigator (battle cannon); the Rhino can become any of the others (max 2 Immolators, 2 Castigators or 1 Exorcist) |

Not available at all: Sisters Novitiate Squad, Celestian Insidiants, Sanctifiers, Daemonifuge, Aestred
Thurga and Agathae Dolan, Junith Eruita, Triumph of Saint Katherine, and any Legends unit.

## Battle sizes

Core Rules 25.03: **Incursion (1000 pts)** = 2 DP (or a single 3 DP detachment), 2 enhancements, unit
limit 2; **Strike Force (2000 pts)** = 3 DP, 4 enhancements, unit limit 3. Battleline and Dedicated
Transport units get double the unit limit; every Epic Hero is limited to 1. **1500-pt lists use the
Strike Force rules** (user ruling, 2026-12-23). An attached unit can hold only one enhancement (25.04).

## List files

Lists live under [lists/](lists/) in points-level subfolders (`1000pts/`, `1500pts/`, `2000pts/`, ...;
create the folder if missing). They use the WTC export format (the `+++` header with Player Name, List
Name, Factions Used, Army Points, Enhancements, Disposition, Detachment(s), then units grouped by section)
and the `.wtc.txt` extension. Name the file after its detachment(s), Title_Case with underscores, joining
multiple detachments with `_` (e.g. `Hallowed_Martyrs.wtc.txt`, `Penitent_Host_Sacred_Champions.wtc.txt`);
don't repeat the points total in the filename. Add a short suffix to disambiguate lists on the same
detachment and points level.

## Tournament list examples

For lists played in tournaments, use https://listhammer.info/

- Filter by faction: `https://listhammer.info/?faction=<Faction+Name>` (e.g. `https://listhammer.info/?faction=Adepta+Sororitas`)
- View an individual list: `https://listhammer.info/list/<list-id>`

A dated meta snapshot (winning detachment combos, unit usage, comparison with the owned collection) is
in [meta/adepta-sororitas.md](meta/adepta-sororitas.md). Refresh it from Listhammer and
https://war-front.win/faction/adepta-sororitas when it is more than a few weeks old or after a balance
update. Listhammer's faction page embeds its lists in the `__NUXT_DATA__` JSON payload, which can be
parsed directly.
