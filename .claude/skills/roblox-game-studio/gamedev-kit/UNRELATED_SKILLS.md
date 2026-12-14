# Skills unrelated to Roblox dev (December 2026)

AI skills, plugins and MCP servers for everything outside Roblox: research, coding, design, video, writing, marketing
and running a small business. We collected them from Instagram posts that list the "best Claude skills", merged the ones
that showed up more than once, found each one's real link (all on GitHub except Shopify's docs page) and checked its
licence on 2026-12-12. Licences change, so check
again before you ship anything.

Most of these we haven't tested yet, and the marks say so. We left out star counts because they change every week.

## What the marks mean

| Mark | Meaning |
|---|---|
| ✅ Proven | We used it on real work and it held up. |
| 🟡 Tried | We installed or tested it. The note says how it went. |
| ⚪ Not tried yet | It was in one or more of the posts, but we haven't tested it. Try it on something small first. |

"No licence stated" means you can read the code, but you can't copy or ship it. Where a repo has its own terms, the
row says what they are.

The list has 97 entries: 2 proven, 11 tried and 84 not tried yet.

From the untested ones, we'd try these first: Context7 (current docs), Playwright MCP (it tests your site in a real
browser) and Scrapling (reading the web). For writing, start with Humanizer: we run it on our posts and video scripts.

| Section | Entries |
|---|---|
| [1. Research and reading the web](#1-research-and-reading-the-web) | 10 |
| [2. Coding: plans, reviews and safety](#2-coding-plans-reviews-and-safety) | 11 |
| [3. Browser control and testing](#3-browser-control-and-testing) | 5 |
| [4. Design and front-end](#4-design-and-front-end) | 15 |
| [5. Video, voice and images](#5-video-voice-and-images) | 12 |
| [6. Memory, notes and saving tokens](#6-memory-notes-and-saving-tokens) | 4 |
| [7. Writing, SEO and marketing](#7-writing-seo-and-marketing) | 14 |
| [8. Ads and analytics](#8-ads-and-analytics) | 7 |
| [9. Office work, automation and business](#9-office-work-automation-and-business) | 15 |
| [10. Agent teams and second opinions](#10-agent-teams-and-second-opinions) | 4 |

## 1. Research and reading the web

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | Agent Reach | Lets your AI read and search X, Reddit, YouTube and other sites without paid APIs. Some sites need a login, so check their rules first. | MIT | https://github.com/Panniantong/Agent-Reach |
| 🟡 | last30days | Finds what people said about a topic in the last 30 days on Reddit, X, YouTube and more, ranked by real engagement. Installed; we've used it for some research. | MIT | https://github.com/mvanhorn/last30days-skill |
| ⚪ | Graphify | Turns your files or project into a knowledge graph your AI can ask questions about. | Apache-2.0 | https://github.com/Graphify-Labs/graphify |
| ⚪ | Firecrawl MCP | Turns any web page into clean text or data for your AI. | MIT; the Firecrawl service needs an API key | https://github.com/firecrawl/firecrawl-mcp-server |
| ⚪ | Exa MCP | A web search made for AI agents. | MIT; needs an Exa API key | https://github.com/exa-labs/exa-mcp-server |
| ⚪ | Context7 | Gives your AI up-to-date docs for the library you're using, so it stops guessing old APIs. | MIT | https://github.com/upstash/context7 |
| ⚪ | Scrapling | A web-scraping library your AI can drive. | BSD-3-Clause | https://github.com/D4Vinci/Scrapling |
| ⚪ | Apify MCP | Ready-made scrapers for social media, maps, shops and search engines. | MIT; Apify is a paid service | https://github.com/apify/apify-mcp-server |
| ⚪ | Understand Anything | Turns a codebase into a visual map and explains it to you. | MIT | https://github.com/Egonex-AI/Understand-Anything |
| ⚪ | REA | Works out how a feature in an app is built. | MIT | https://github.com/morluto/rea |

## 2. Coding: plans, reviews and safety

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| 🟡 | Superpowers | Gives your coding agent a senior engineer's routine: plan, write tests, then build. It was in four of the posts. We used its planning, testing and debugging skills on a few jobs; it isn't installed now. | MIT | https://github.com/obra/superpowers |
| ⚪ | gstack | Code review, testing, a guard that stops dangerous commands, and help with pull requests. | MIT | https://github.com/garrytan/gstack |
| 🟡 | Addy Osmani's agent skills | The quality gates a senior engineer uses, step by step. Installed. | MIT | https://github.com/addyosmani/agent-skills |
| 🟡 | Ponytail | Makes the AI write as little code as possible. We switched it off because it pushed for the smallest change everywhere, even in art and build work. It's fine for small code fixes. | MIT | https://github.com/DietrichGebert/ponytail |
| ⚪ | Elephant Goldfish | Google's plugin for designing and reviewing software with agents. | Apache-2.0 | https://github.com/google/elephant-goldfish-model |
| ⚪ | Plannotator | Lets you mark up the AI's plan before it starts building. | Apache-2.0 | https://github.com/backnotprop/plannotator |
| 🟡 | CLI-Anything | Wraps desktop software in a command line so an agent can use it. Installed. | Apache-2.0 | https://github.com/HKUDS/CLI-Anything |
| ⚪ | Claude Code Setup | Anthropic's plugin that looks at your project and suggests hooks, skills, agents and MCP servers. | Apache-2.0 | https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-code-setup |
| ⚪ | Claude HUD | Shows context use, running tools and agents, and todo progress while Claude Code works. | MIT | https://github.com/jarrodwatts/claude-hud |
| ⚪ | Claude BugHunter | A big set of skills for bug bounties and security testing. Use it only on systems you're allowed to test. | MIT | https://github.com/elementalsouls/Claude-BugHunter |
| ⚪ | skills CLI + find-skills | The `npx skills add` installer that some of the posts show. Its find-skills skill searches for skills. | MIT | https://github.com/vercel-labs/skills |

## 3. Browser control and testing

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | Playwright MCP | Opens your site in a real browser and tests it. | Apache-2.0 | https://github.com/microsoft/playwright-mcp |
| ⚪ | Chrome DevTools MCP | Lets your AI open Chrome and debug a live page. | Apache-2.0 | https://github.com/ChromeDevTools/chrome-devtools-mcp |
| ⚪ | Agent Browser | Vercel's browser command line for AI agents. | Apache-2.0 | https://github.com/vercel-labs/agent-browser |
| ⚪ | Browser Use | Lets an AI click through and use any website. (We've tried its browser-harness; see [LIBRARY.md](LIBRARY.md).) | MIT | https://github.com/browser-use/browser-use |
| ⚪ | Puppeteer | Controls Chrome from code. Handy for turning HTML into images. | Apache-2.0 | https://github.com/puppeteer/puppeteer |

## 4. Design and front-end

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| 🟡 | UI UX Pro Max | Searchable design knowledge: styles, colour palettes, font pairs and UX rules. Installed, switched off for now. | MIT | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill |
| ⚪ | taste-skill (Leonxlnx) | Stops pages looking like generic AI output. | MIT | https://github.com/Leonxlnx/taste-skill |
| ⚪ | taste-skill (senlindesign) | A different skill with the same name: it reads a website's design taste and explains why it works. | No licence stated | https://github.com/senlindesign/taste-skill |
| ⚪ | Impeccable | Commands that audit and polish AI-looking front-ends. | Apache-2.0 | https://github.com/pbakaus/impeccable |
| ⚪ | Hallmark | Page themes plus a check that fails AI-looking pages. | MIT | https://github.com/Nutlope/hallmark |
| 🟡 | unslop | Turns AI-looking UI into a designed interface. Installed. | CC-BY-4.0 (keep the credit) | https://github.com/heydamir/unslop |
| ⚪ | Awesome DESIGN.md | Design rules from well-known sites, in a file your AI reads. | MIT | https://github.com/VoltAgent/awesome-design-md |
| ⚪ | Astryx | Meta's open design system, made ready for agents. | MIT | https://github.com/meta/astryx |
| ⚪ | Stitch Skills | Google's skills for designing screens in Stitch from your AI. | Apache-2.0 | https://github.com/google-labs-code/stitch-skills |
| ⚪ | Modern Web Guidance | The Chrome team's skill that keeps your AI current on web best practices. | Apache-2.0 | https://github.com/GoogleChrome/modern-web-guidance |
| ⚪ | Emil Kowalski's skills | Small UI details and design-engineering polish. | MIT | https://github.com/emilkowalski/skills |
| ⚪ | Archify | Turns a system or idea into a clickable diagram page. | Apache-2.0 | https://github.com/tt-a1i/archify |
| ⚪ | Diagram Design | Clean, accurate diagrams in your own brand. | MIT | https://github.com/cathrynlavery/diagram-design |
| ⚪ | Kubai Icons | Draws animated icons in one consistent style, then checks them at small sizes. | Custom licence: you can use it for commercial work, but read its limits on sharing changed copies | https://github.com/kubai087/kubai-icons |
| ⚪ | BoardUI | React components for dashboards and AI chat interfaces. | MIT | https://github.com/BoardUI/boardui |

## 5. Video, voice and images

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| 🟡 | Remotion | Makes videos with React code. We're making our first promo videos with it. | Free for individuals and companies of up to 3 people; bigger teams need a company licence | https://github.com/remotion-dev/remotion |
| ⚪ | HyperFrames | HeyGen's tool that turns HTML into finished videos with motion graphics. | Apache-2.0; the Studio Pro add-on is paid | https://github.com/heygen-com/hyperframes |
| 🟡 | FFmpeg Skill | Edits video on your PC with ready-made FFmpeg tools. Installed. | MIT | https://github.com/kajisho5/ffmpeg-skill |
| ⚪ | OpenMontage | A video studio run by agents: research, script, scenes, edit. | AGPL-3.0 | https://github.com/OpenMontageInc/OpenMontage |
| ⚪ | AutoClip | Cuts long videos into short clips, on your own PC. | MIT | https://github.com/zhouxiaoka/autoclip |
| ⚪ | Opuscar | Film styles, made in code, for videos made with Claude Code. | Mixed licences per part (see its LICENSE) | https://github.com/lemomo-ai/lemo-opuscar |
| 🟡 | yt-dlp | Downloads video and audio from YouTube and over 1,000 other sites. The watch skill we use (https://github.com/bradautomates/claude-video) runs on it; some PCs block it. Only download what you have the right to. | Unlicense | https://github.com/yt-dlp/yt-dlp |
| ✅ | faster-whisper | Speech to text on your own PC. We use it to check every voice-over line for stray words. | MIT | https://github.com/SYSTRAN/faster-whisper |
| ⚪ | Kokoro (kokoro-onnx) | Text to speech that runs offline. | MIT (the Kokoro model is Apache-2.0) | https://github.com/thewh1teagle/kokoro-onnx |
| ⚪ | Chatterbox | Clones a voice from a short clip, on your own PC. Only clone voices you have permission to use. | MIT | https://github.com/resemble-ai/chatterbox |
| ⚪ | Handy | A free speech-to-text app that types wherever your cursor is, fully offline. | MIT | https://github.com/cjpais/Handy |
| ⚪ | ElevenLabs MCP | ElevenLabs voiceovers inside your AI. The repo is archived, so check ElevenLabs' docs for the current one. | MIT; ElevenLabs is paid | https://github.com/elevenlabs/elevenlabs-mcp |

## 6. Memory, notes and saving tokens

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | Claude-Mem | Takes notes while Claude works, so the next session remembers. | Apache-2.0 | https://github.com/thedotmack/claude-mem |
| ⚪ | Caveman | Makes replies very short, so your usage limit lasts longer. | Apache-2.0 | https://github.com/JuliusBrussee/caveman |
| ⚪ | Obsidian Skills | Obsidian's own skills, so your AI can read and write your notes. | MIT | https://github.com/obsidianmd/obsidian-skills |
| ⚪ | Ollama | Runs open models (Qwen, DeepSeek, Gemma and more) on your own PC, even offline. | MIT | https://github.com/ollama/ollama |

## 7. Writing, SEO and marketing

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ✅ | Humanizer | Rewrites AI text so it reads like a person wrote it. We run it on our posts and video scripts. | MIT | https://github.com/blader/humanizer |
| ⚪ | Marketing Skills | Copy, conversion and growth skills in one pack. | MIT | https://github.com/coreyhaines31/marketingskills |
| ⚪ | AI Marketing | Marketing audits, strategy and campaigns. | MIT | https://github.com/zubair-trabzada/ai-marketing-claude |
| ⚪ | AI Marketing Skills | An agency's marketing playbook as skills. | MIT | https://github.com/ericosiu/ai-marketing-skills |
| ⚪ | Social Media Skills | A creator's skills for posts, hooks and short videos. | MIT | https://github.com/charlie947/social-media-skills |
| ⚪ | Vyral content skills | Hooks and script fixes based on videos that did well. | MIT | https://github.com/vyralcontent/content-skills |
| ⚪ | Postiz | Schedules posts on many social networks. | AGPL-3.0 | https://github.com/gitroomhq/postiz-app |
| ⚪ | Claude SEO | A full SEO audit of a website. | MIT | https://github.com/AgriciDaniel/claude-seo |
| ⚪ | Claude Blog | Writes blog posts and scores them for search before you publish. | MIT | https://github.com/AgriciDaniel/claude-blog |
| ⚪ | GEO-SEO | Helps a site get quoted in ChatGPT and Perplexity answers. | MIT | https://github.com/zubair-trabzada/geo-seo-claude |
| ⚪ | Open SEO | Search Console, Google Analytics (GA4) and rank tracking. | MIT | https://github.com/Ryze-AI-Adgent/open-seo-mcp-claude-skills |
| ⚪ | Search Console MCP | Your real Google search data in your AI. | MIT | https://github.com/AminForou/mcp-gsc |
| ⚪ | DataForSEO MCP | Live keyword and competitor data. | Apache-2.0; DataForSEO is a paid API | https://github.com/dataforseo/mcp-server-typescript |
| ⚪ | Resend MCP | Sends emails from your AI. | MIT; needs a Resend account | https://github.com/resend/resend-mcp |

## 8. Ads and analytics

Anything that can spend money should show you the cost and wait for your yes before it acts.

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | Claude Ads | Audits your ad accounts (Google, Meta and more). Read-only by default. | MIT | https://github.com/AgriciDaniel/claude-ads |
| ⚪ | Ads Audit | Scores an ad account's health. | MIT | https://github.com/tapanshah/Ads-audit-Claude |
| ⚪ | Meta Ads MCP | Runs and reads Facebook and Instagram ads. | Business Source License 1.1 (read it before you use it for real work) | https://github.com/pipeboard-co/meta-ads-mcp |
| ⚪ | Facebook Ads MCP | Reads your campaigns and finds wasted spend. | MIT | https://github.com/gomarble-ai/facebook-ads-mcp-server |
| ⚪ | Google Ads MCP | Google's official Google Ads connector. | Apache-2.0 | https://github.com/googleads/google-ads-mcp |
| ⚪ | Google Analytics MCP | Your Google Analytics (GA4) data in your AI. | Apache-2.0 | https://github.com/googleanalytics/google-analytics-mcp |
| ⚪ | PostHog MCP | Product analytics in plain words. The repo is archived, so check PostHog's docs for the current one. | MIT | https://github.com/PostHog/mcp |

## 9. Office work, automation and business

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | Anthropic's skills | Anthropic's own skills, including real Word, Excel, PDF and PowerPoint files. | Apache-2.0 per its README; check each skill folder | https://github.com/anthropics/skills |
| ⚪ | Google Workspace MCP | Gmail, Calendar, Drive and Docs from your AI. | MIT | https://github.com/taylorwilsdon/google_workspace_mcp |
| ⚪ | n8n MCP | Lets your AI build n8n workflows. | MIT | https://github.com/czlonkowski/n8n-mcp |
| ⚪ | n8n Skills | Skills for clean n8n workflows. | MIT | https://github.com/czlonkowski/n8n-skills |
| ⚪ | Composio | Connects your AI to hundreds of apps. | MIT; the hosted service needs an account | https://github.com/ComposioHQ/composio |
| ⚪ | Activepieces | Open-source automations with MCP. | MIT, except its enterprise folders | https://github.com/activepieces/activepieces |
| ⚪ | Anthropic's knowledge-work plugins | Plugins for sales, finance, support and other teams. | Apache-2.0 | https://github.com/anthropics/knowledge-work-plugins |
| ⚪ | Stripe AI toolkit | Payments, invoices and revenue from your AI. | MIT; needs a Stripe account | https://github.com/stripe/ai |
| ⚪ | Shopify AI Toolkit | Connects your AI to Shopify's developer docs, API schemas and store tools (it includes the Dev MCP). | Free; needs a Shopify account | https://shopify.dev/docs/api/ai-toolkit |
| ⚪ | Twenty | An open-source CRM (a list of your customers and deals) your AI can drive. | Mostly AGPL-3.0; some files are commercial | https://github.com/twentyhq/twenty |
| ⚪ | Paperclip | Runs a "company" of AI agents with roles, from CEO to QA. | MIT | https://github.com/paperclipai/paperclip |
| ⚪ | Wondel skills | Sales and influence playbooks. | MIT | https://github.com/wondelai/skills |
| ⚪ | Hormozi AI skill | Audits your business the way Alex Hormozi would. Fan-made, not from Hormozi. | MIT | https://github.com/viclaranja/hormozi-ai-skill |
| ⚪ | Hormozi skills | Offers and hooks in Hormozi's style. Fan-made. | MIT | https://github.com/alexsmedile/hormozi-skills |
| ⚪ | Hormozi sales and cold outreach | Offers, a business playbook and cold outreach messages. Fan-made. | MIT | https://github.com/rediumvex/hormozi-sales-cold-outreach-claude |

## 10. Agent teams and second opinions

| | Tool | What it's for | Licence / cost | Link |
|---|---|---|---|---|
| ⚪ | LLM Council | Several AI models answer, review each other's answers, and a chairman model gives one verdict. | No licence stated | https://github.com/karpathy/llm-council |
| ⚪ | Council skill | The same idea as a Claude skill: five advisors and a chairman. | No licence stated | https://github.com/aiwithremy/claude-skills-llm-council |
| 🟡 | Agency agents | Ready-made specialist agents for design, marketing, product and more. We call only the 1-3 a task needs. | MIT | https://github.com/msitarzewski/agency-agents |
| ⚪ | Awesome Claude Code subagents | A big list of ready-made subagents, one for almost every job. | MIT | https://github.com/VoltAgent/awesome-claude-code-subagents |

## Apps the posts also name

You connect these through each app's own connector, app or CLI, and most need an account:
Figma, Notion, Gmail, Google Calendar, Google Drive, Slack, Zapier, Vercel, GitHub CLI, Perplexity, Granola,
Metricool, Higgsfield, GPT Image (ChatGPT), Nano Banana (Gemini), Codex and Claude in Chrome. Get them from each app's
own site.

## Named in the posts, but no public repo found

- **Instagram Agent**, "13 skills that run an Instagram account".
- **Security Audit**, described as Cloudflare's skill for auditing a codebase. Cloudflare's skills repo had no such skill
  on 2026-12-12.
- **Allo** (a font for vibe-coded apps), the **Limora AI skill** (scroll-driven hero clips) and **Jev** (a router for
  voice requests). These look like products or one person's private setup.

These were shared in other creators' Instagram posts; the links go to each tool's authors. If you find the real link
for one of the missing ones, corrections are welcome.

## Habits that save time and money

1. Read a skill or plugin before you install it, because it runs code on your PC.
2. Anything that posts, sends emails, spends ad money or charges cards should show you what it will do and wait for your yes.
3. Keep API keys in environment variables, never in a chat, a script or a screenshot.
4. Check licences before you sell anything you made with these. "No licence stated" and AGPL have real limits.
5. A post with big star counts tells you what's popular. Test a tool on something small before you rely on it.
