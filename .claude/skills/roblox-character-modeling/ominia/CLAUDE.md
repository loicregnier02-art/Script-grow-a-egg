---
title: Vault guide
date: 2026-11-22
tags: [meta, index]
---

# Vault guide

Ominia is the user's knowledge vault. Anything learned for the user (video analyses, research, techniques, workflows) gets saved here, organised, so it can be reused later. Read the relevant notes here before redoing research the vault already covers.

## Layout

```
INDEX.md                      entry point, links every area
CLAUDE.md                     this guide
<Area>/INDEX.md               one folder per area (e.g. Roblox)
<Area>/<Topic>/INDEX.md       map of content for a topic
<Area>/<Topic>/sources/       one note per source (video, article), dated YYYY-MM-DD-<slug>.md
<Area>/<Topic>/techniques/    one note per reusable technique, merged across sources
<Area>/<Topic>/reference/     cheat sheets, hotkeys, comparisons
<Area>/<Topic>/assets/<source-slug>/   pictures for that source (cover.jpg, NN-MMmSSs-chapter.jpg)
```

## Note format

- Frontmatter: `title`, `date` (date added), `tags: [..]`; source notes also `source` (URL), `author`, `published`.
- Relative markdown links, not wikilinks: `[Rope belt](../techniques/rope-array-curve.md)`. Images: `![caption](../assets/x/cover.jpg)`.
- Every note ends with a `Related:` line linking the notes it builds on.
- Every new note gets a line in its folder's or topic's `INDEX.md`: `[Title](path): when to read it`.
- Filenames: lowercase, hyphens, no spaces, unique across the vault.
- Facts only from the source; mark anything unverified. Credit the original author.

## Adding new knowledge

1. Source note in `sources/` (summary, chapters with timestamps, key steps, pictures).
2. Merge reusable steps into the matching `techniques/` note (or create one); note which source each point came from.
3. Update the topic `INDEX.md`, and the area/root index if a new topic or area was added.
4. Lint: `python "<obsidian-notes skill>/scripts/vault_lint.py" C:\Users\kx\Downloads\Ominia` and fix what it reports.

Related: [Home](INDEX.md)
