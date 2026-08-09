# Warhammer 40,000 Lists

A personal reference repo for building and checking Warhammer 40,000 (11th Edition) army lists, currently
focused on Adepta Sororitas. Used together with Claude Code — see [CLAUDE.md](CLAUDE.md) for the rules
and workflow instructions that govern how rules questions get answered and how lists get built.

## Layout

- **[rules/](rules/)** — Official core rules and universal rules updates PDFs (source of truth for
  rules questions, highest priority).
- **[faction_pack/](faction_pack/)** — Official faction packs (per-army detachments, updated
  datasheets, errata) for Adepta Sororitas, Emperor's Children, Necrons, and Orks.
- **[event_companion/](event_companion/)** — Official match-setup rules for 1v1, doubles, teams, and
  the Dominatus event format.
- **[footprints/](footprints/)** — Terrain area footprint references for standard tables and the
  Death World Jungle/Snow and Imperial/Maelstrom World terrain sets.
- **[wh40k-11e/](wh40k-11e/)** — Git submodule/clone of community-maintained datasheet JSON per
  faction (BattleScribe catalogue format). Pull before use to get current points and wargear data.
- **[lists/](lists/)** — Built army lists and the collection reference:
  - `available_units.txt` — the hard cap on what an Adepta Sororitas list may include: every unit,
    quantity, and loadout actually owned. No points are stored here (see CLAUDE.md for why).
  - points-level subfolders (`1000pts/`, `2000pts/`, ...) each holding one file per list, named after
    its detachment (e.g. `2000pts/hallowed_martyrs.txt`).

## Working with this repo

See [CLAUDE.md](CLAUDE.md) for:
- the source-priority order for answering rules questions (and the requirement to cite
  source + chapter/section),
- the source-priority order for faction packs and army list building,
- how to verify current points costs and Leader/attachment eligibility before building a list
  (the `available_units.txt` collection file deliberately excludes points, since they drift between
  balance dataslates),
- where to find example tournament lists (listhammer.info).
