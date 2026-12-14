![Roblox AI game dev kit](assets/banner.webp)

# Roblox AI game dev kit

Free skills, a tools library and a beginner's guide for making Roblox games with AI.

- [LIBRARY.md](LIBRARY.md) lists 76 AI tools, skills and plugins for Roblox. Each one is marked ✅ (we've proven it on
  real work), 🟡 (we've tried it) or ⚪ (not tried yet).
- [skills/](skills) has 8 free skills for your AI. They work in Claude Code, Codex and other agents that read
  SKILL.md files.
- The [Releases page](https://github.com/D4Seven/roblox-ai-gamedev-kit/releases/latest) has every skill as a zip, plus one zip with all of them.
- [UNRELATED_SKILLS.md](UNRELATED_SKILLS.md) lists 97 skills and tools for work outside Roblox: research, coding,
  design, video, writing and marketing.

## Your first hour

1. Install an AI that can use skills. We use Claude Code: https://claude.com/product/claude-code
2. Install Roblox Studio (https://create.roblox.com/docs/studio/setup) and Blender (https://www.blender.org/download/).
3. Connect Studio to your AI with the MCP server built into Studio, under Assistant > Settings > MCP Servers:
   https://create.roblox.com/docs/studio/mcp. Open your real place before you start the chat, because the
   connection works on whatever place is open.
4. Connect Blender with Blender MCP: https://github.com/ahujasid/mcp-for-blender
5. Install skills. Give your AI this repo's link and say "install the skills from this GitHub link". You can also
   download a zip from Releases and unzip it into your skills folder (`~/.claude/skills/` for Claude Code).
6. Ask for one small thing and name the skill, for example "set up a new Roblox project with the
   roblox-ai-project-setup skill".
7. Look at what it built before you ask for the next thing. Mistakes are easier to fix one step at a time.

## The skills

| Skill | What it does |
|---|---|
| [walk-cycle](skills/walk-cycle) | Makes smooth R6/R15 walk and run cycles with planted feet, and checks foot slide and mirroring with numbers. |
| [gemini-watch](skills/gemini-watch) | Has Gemini watch a YouTube clip in Google AI Studio at up to 24 fps. You then check its claims against real frames. |
| [vfx-capture-metrics](skills/vfx-capture-metrics) | Measures a VFX screenshot or video: coverage, contrast with the floor, clipped white, flashes per second. |
| [stylized-buildings](skills/stylized-buildings) | Builds stylised houses and shops by Blender script, with triangle budgets and quality checks. |
| [roblox-lighting-pass](skills/roblox-lighting-pass) | Upgrades a place's lighting one step at a time. Each step is its own switch, so you can compare. |
| [combat-camera](skills/combat-camera) | Rules for hit-stop, camera shake, impact frames and camera moves in combat. |
| [roblox-ai-project-setup](skills/roblox-ai-project-setup) | Sets up an AI-built Roblox project: folders, a 12-part game prompt, and keys kept out of git. |
| [studio-plugins](skills/studio-plugins) | Explains what common Studio plugins do and how to drive them from code. |

Each skill folder has a README that says what it needs and gives an example prompt.

## Other people's skills we recommend

- YorusDevs' skills: 19 of them, covering Blender image-to-3D, characters, creatures, buildings, vehicles, props,
  trees, ZBrush, UV-guided texturing and video-to-Roblox mocap. https://github.com/yorusd1/yoruskills. The licence
  differs per folder, so read its SOURCES.md.
- The roblox-dev plugin, for Luau security, DataStores, performance, UI and code review:
  https://github.com/ivar-anon/roblox-dev
- arjun988's 94 Blender skills: https://github.com/arjun988/blender-skills

[LIBRARY.md](LIBRARY.md) has the full list and says which ones we've tested.

## Skills unrelated to Roblox dev

[UNRELATED_SKILLS.md](UNRELATED_SKILLS.md) lists 97 skills, plugins and MCP servers for other work, with each one's
real link, its licence and our ✅ / 🟡 / ⚪ mark:

| Section | What's in it |
|---|---|
| Research and reading the web | Agent Reach, last30days, Graphify, Firecrawl, Context7, Scrapling |
| Coding: plans, reviews and safety | Superpowers, gstack, Plannotator, Claude HUD, Claude Code Setup |
| Browser control and testing | Playwright MCP, Chrome DevTools MCP, Agent Browser, Browser Use |
| Design and front-end | UI UX Pro Max, Impeccable, Hallmark, Awesome DESIGN.md, Diagram Design |
| Video, voice and images | Remotion, HyperFrames, yt-dlp, faster-whisper, Chatterbox, Handy |
| Memory, notes and saving tokens | Claude-Mem, Caveman, Obsidian Skills, Ollama |
| Writing, SEO and marketing | Humanizer, Marketing Skills, Claude SEO, GEO-SEO, Postiz |
| Ads and analytics | Claude Ads, Google Ads MCP, Meta Ads MCP, Google Analytics MCP |
| Office work, automation and business | Anthropic's skills, Google Workspace MCP, n8n MCP, Stripe AI toolkit, Paperclip |
| Agent teams and second opinions | LLM Council, Agency agents, Awesome Claude Code subagents |

Most of them we haven't tested yet, and the page says so for each one.

## Videos to watch first

- AI game dev starter pack: https://youtu.be/1ooI4ouMFbs
- Skills for game assets: https://youtu.be/HyRNYkxUO2Q
- Video to Roblox animation with mocap: https://youtu.be/Q3OczJ2nV-A

## Habits that save time and money

1. Ask the AI to build with a script instead of clicking, so you can rerun and fix it.
2. Have a second AI check each build against your written rules before you look at it.
3. To decide how something should look, compare two versions that differ in one thing, and write down why you
   picked one.
4. When you correct the AI, add the correction to your rule list so it doesn't happen again.
5. Don't let anything paid run, upload or post until you've seen the price and said yes.
6. Keep API keys in environment variables. Never paste them in a chat, a script or a screenshot.
7. Check licences. "Non-commercial" and "no licence stated" mean you can't ship that code or model in a paid game.
8. Check numbers from AI video summaries against a real frame, because they're often wrong.

## Licence

The skills and docs in this repo are MIT licensed (see [LICENSE](LICENSE)). The tools and skills we link to have
their own licences.
