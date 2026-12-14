<!-- frontmatter d'origine (skill autonome) :
name: roblox-ai-project-setup
description: Set up an AI-built Roblox game project (folder, game prompt with 12 parts, tagging of MINE / CONFIRMED / AI PROPOSAL, rules file kept short, keys kept out of git, one session per program, upload safety). Load at the start of a fresh Roblox project or when the design file, rules file or project hygiene is being set up. Works alongside an asset pipeline skill if you have one; it does not cover asset rules.
-->

# Roblox AI project setup

Source: video `1ooI4ouMFbs` "FULL AI GUIDE to make a ROBLOX game or ANY GAME" (YorusDevs-style 15-min guide, studied
through AI Studio, Gemini 4 Hydrogen, 1 fps).
Gemini's on-screen readings were spot-checked; numbers marked "to verify" below were NOT checked and are not rules.

## 1. The game prompt (one design file, 12 parts)
Write the whole design once in a file the agent reads each session: MY IDEA (own words, typos kept) · THE ROLE (act as game
designer, coder, environment designer, technical artist) · DESCRIPTION (whole game in one sentence) · PILLARS (4-5) · THE LOOP
(e.g. plant > grow > pull > break for gold > buy better) · THE RULES (numbers: starting money, rates) · THE WORDS (one name per
thing, e.g. GOLD = the money, never "gold crystal") · THE MAP (hub, zones) · FIRST MINUTES (a new player can't get stuck) ·
MONEY (what is sold, platform rules) · DEVICES + SAFETY (computer, phone, controller; the server decides) · DONE MEANS (a
concrete test a new player passes).
- Tag every line: **MINE** (the user's), **CONFIRMED** (the user agreed), **AI PROPOSAL** (the AI added it, to be approved).
- New session = read the design file, not the chat. Ask the agent to write decisions into the file before a session ends.

## 2. Project folder and rules
- One folder: design docs, milestones (M1, M2...), budgets, art prompts, audio plan, src, art, tools, tests, reference.
- A SHORT rules file (AGENTS.md / CLAUDE.md). Round-by-round history goes in a separate log read only when needed.
  The video's rules file grew to about 1.2-1.4 million characters (~350k tokens every session); keep yours well under
  that. [verify the exact figure on the video before quoting it]
- Standing rules seen in the video: "every new button works on phones too"; "never call untested work finished".

## 3. Work loop
ASK -> BUILD -> SHOW -> WRITE IT DOWN, one task at a time (asking for 10 features at once gave "10 half things").
Milestone 1 = plan in grey boxes only; build nothing until the user says yes. Test on computer, phone and the controller
emulator in Studio, send a screenshot, and say what could not be checked.

## 4. Context
Long chats summarise and lose details. Save decisions to files and start a fresh session before it degrades.
Mixing names for one thing makes the model invent things (fixed by THE WORDS).

## 5. Keys, git, backups
- Keys only in an env/keys file (keys.env) that is in `.gitignore`; never printed or pasted into chat.
- Git + a private GitHub repo; ignore keys, big videos, place files. Tag each milestone.
- Art and place files backed up separately (OneDrive in the video); Roblox version history as a second safety net.

## 6. Upload and publish safety
- Check every image against Roblox rules before upload. A red-splash icon read as blood triggered an account warning
  and blocked uploads (video, ~13:35). Tell image prompts: no text, no logos, nothing blood-like.
- Pace platform API uploads: 974 texture packs hit a rate limit in one run (video, ~09:25).
- Test in a private test place first; roll back through version history if a publish goes wrong.
- Uploads, spending and publishing need the user's yes.

## 7. One AI session per program
Parallel sessions were fine only in separate programs (code, music, maps). Two sessions on the same program caused state
conflicts in the video (creator's words "learned the hard way").

## Overlap
If you use an asset pipeline skill (asset loop, critic, A/B picks, price-first, upload gates), it covers those. This
skill covers the project setup, the design file and the hygiene above. Where they differ, the pipeline skill wins.
