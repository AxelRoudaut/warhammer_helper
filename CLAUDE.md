# Warhammer 40,000 Lists — CLAUDE.md

This project is for building and checking Warhammer 40,000 (11th Edition) army lists and rules questions.

## Core rules — order of precedence

When answering any rules question, consult sources in this order and stop at the first one that answers the question:

1. Official universal rules updates: [rules/fre_22-07_warhammer_40,000_universal_rules_updates-sbjsqoihk6-rlyoaiqfej.pdf](rules/fre_22-07_warhammer_40,000_universal_rules_updates-sbjsqoihk6-rlyoaiqfej.pdf)
2. Official core rules: [rules/fre_01-06_warhammer40k_new40k_core_rules-ooyuallyp9-s4aczdfbm2.pdf](rules/fre_01-06_warhammer40k_new40k_core_rules-ooyuallyp9-s4aczdfbm2.pdf)
3. Core rules on Wahapedia: https://wahapedia.ru/wh40k11ed/the-rules/core-rules/
4. Rules appendix on Wahapedia: https://wahapedia.ru/wh40k11ed/the-rules/rules-appendix/
5. Match setup rules, 1v1: [event_companion/fre_22-07_warhammer_40,000_event_companion-aj4jtqws6m-lw3nslyxc8.pdf](event_companion/fre_22-07_warhammer_40,000_event_companion-aj4jtqws6m-lw3nslyxc8.pdf)
6. Match setup rules, doubles (2v2): [event_companion/fre_12-06_warhammer40000_doubles_event_companion-q4gijjlvhk-hwlqmylusl.pdf](event_companion/fre_12-06_warhammer40000_doubles_event_companion-q4gijjlvhk-hwlqmylusl.pdf)

**Always cite the source and chapter/section number in responses** (e.g. "Core Rules, 06.01") so the user can verify the ruling.

## Faction packs and army list creation — order of precedence

When building or validating an army list, consult sources in this order:

1. Official faction pack for the relevant army, in [faction_pack/](faction_pack/)
2. Corresponding datasheet/dataslate JSON for the army in [wh40k-11e/](wh40k-11e/) — **run `git pull` in this folder first to ensure the data is up to date**. Examples:
   - Adepta Sororitas: [wh40k-11e/Imperium - Adepta Sororitas.json](wh40k-11e/Imperium%20-%20Adepta%20Sororitas.json)
   - Orks: [wh40k-11e/Orks.json](wh40k-11e/Orks.json)
   - Necrons: [wh40k-11e/Necrons.json](wh40k-11e/Necrons.json)
   - Always also check: [wh40k-11e/Warhammer 40,000.json](wh40k-11e/Warhammer%2040,000.json) (core/shared data)
3. Faction info on Wahapedia. Examples:
   - Adepta Sororitas: https://wahapedia.ru/wh40k11ed/factions/adepta-sororitas/
   - Orks: https://wahapedia.ru/wh40k11ed/factions/orks/
   - Necrons: https://wahapedia.ru/wh40k11ed/factions/necrons/

## Verifying points and Leader/attachment eligibility

`listes/available_units.txt` intentionally does **not** store point costs — they drift between balance
dataslates and go stale. Before building or validating any list, re-derive both of the following fresh:

**Points costs** — pull from the [wh40k-11e/](wh40k-11e/) JSON for the faction (run `git pull` first).
These are BattleScribe catalogue exports; the practical way to read them is via PowerShell
(`ConvertFrom-Json` on the file), not by eyeballing the raw JSON:
- Each unit lives in `catalogue.sharedSelectionEntries[]`, and its base points are in `.costs[]` where
  `name -eq 'pts'`.
- **That base cost is often only the minimum-size price.** Multi-model squads (e.g. Celestian
  Sacresants, Repentia Squad, Arco-Flagellants, Mortifiers, Penitent Engines) use banded pricing:
  check `.modifiers[]` on the same entry for `type -eq 'set'` entries targeting the `pts` cost type
  (id `51b2-306e-1021-d207`), each with a `conditions` block like `atLeast N` — that's the total price
  once the unit has that many models. Always match the band to the model count actually owned, not the
  base entry cost.
- Watch for units that are a *single unit entry with a model-count range* (e.g. Mortifiers = 1–2
  Mortifier models in one unit, Penitent Engines = 1–2 Penitent Engine models in one unit) rather than
  multiple separate single-model units — this changes both the total cost (banded, not linear) and how
  the unit is listed in a build.

**Leader / attachment eligibility** — the JSON encodes this via internal category-id matching that
isn't practically human-readable. Use each character's Wahapedia datasheet page instead
(`https://wahapedia.ru/wh40k11ed/factions/<faction>/<Unit-Name>`) and read its **Leader** section,
which names the exact datasheets it can attach to/lead. Never assume a character can lead a unit based
on lore or thematic fit alone — verify per datasheet, every time, since these lists are short and
specific (e.g. a Ministorum Priest can lead Arco-Flagellants but not Celestian Sacresants or Retributor
Squad; a Repentia Squad cannot be led by anyone at all; Saint Celestine must be attached to a Seraphim
Squad or Zephyrim Squad rather than fielded solo). Support characters (Dialogus, Dogmata, Hospitaller,
Imagifier) can typically stack onto a squad alongside a primary Leader (Canoness/Palatine/Priest) —
check the datasheet text for the "even if another leader is already attached" note.

## Adepta Sororitas collection constraint

When creating an Adepta Sororitas list, only use units/models/wargear the user actually owns, as listed in [listes/available_units.txt](listes/available_units.txt). Treat the quantities and loadouts in that file as the hard cap on what can be included in a list — do not include units or wargear options absent from it.

## Tournament list examples

For examples of lists played in tournaments, use https://listhammer.info/

- Filter by faction: `https://listhammer.info/?faction=<Faction+Name>` (e.g. `https://listhammer.info/?faction=Adepta+Sororitas`)
- View an individual list: `https://listhammer.info/list/<list-id>`
