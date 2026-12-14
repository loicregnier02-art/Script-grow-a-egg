# Roblox + AI tools library (December 2026)

AI tools, skills and plugins for making Roblox games: the ones we use, the ones we've tested, and the ones people
share in game-dev Discords. Paid tools are marked. We checked the links and GitHub licences on 2026-12-06, but
licences change, so check again before you ship. Some sites (blender.org, tripo3d.ai, unrealengine.com) block
link checkers but open fine in a browser.

## What the marks mean

| Mark | Meaning |
|---|---|
| ✅ Proven | We used it on real game work and it held up. |
| 🟡 Tried | We installed or tested it. The note says whether it works with caveats, is half set up, or gave mixed results. |
| ⚪ Not tried yet | Someone shared it or we found it, but we haven't tested it. Try it on something small first. |

"Paid" means credits or a subscription. "No licence stated" means you can read the code, but you can't copy or ship it.

The list has 76 entries: 10 proven, 36 tried and 30 not tried yet.

The proven ones are Claude Code, ChatGPT/Codex for planning and reference pictures, Roblox Studio's built-in MCP,
Blender by script, Studio's "Save to Roblox" for animations, our beam-slash method, Gemini in Google AI Studio for
studying videos, Obsidian for notes, and two of our skills (walk-cycle and gemini-watch).

From the untested ones, we'd try these first: RoAnime (video to R6), Stud-UI-Clean-Roblox (a UI kit), roblox-brain
and roblox-dev-skill (Roblox knowledge), ambientCG and Poly Haven (CC0 textures), Ultimate Vocal Remover, and Sonilo
on fal.

## 1. Your AI and how it connects to your apps

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| ✅ | Claude Code | The coding agent we run everything else from. It writes Luau, runs Blender scripts and drives Studio through MCP. | Paid plan | https://claude.com/product/claude-code |
| ✅ | ChatGPT / Codex | Planning, concept and reference pictures. The Codex app also runs the Tripo plugin. (Texture painting: see UV-guided texturing, 🟡.) | Paid plan for the good models | https://chatgpt.com · https://openai.com/codex |
| ✅ | Roblox Studio MCP (built in) | Lets your AI work inside your open Studio place. Turn it on in the Assistant settings under MCP Servers, and open your real place before you start the chat. | Free | https://create.roblox.com/docs/studio/mcp |
| 🟡 | Blender MCP (community) | Your AI runs code in a live Blender and looks at what it made. We use it for live checks; most of our builds run Blender headless by script. | Free, GPL-3.0 | https://github.com/ahujasid/mcp-for-blender |
| ⚪ | Blender MCP (official, Blender Lab) | Blender's own MCP, for Blender 5.1+. It runs AI code with no guards, so Blender recommends a VM or a PC with nothing sensitive on it. | Free | https://www.blender.org/lab/mcp-server/ |
| ⚪ | Roblox Studio skill + local bridge (ShiroKSH) | A Studio skill plus a local MCP bridge for Claude Code and Codex. | Free, MIT | https://github.com/ShiroKSH/skills |
| 🟡 | Gemini 3.8 Flash via the Antigravity CLI | A second opinion on code and design. In our count about 1 in 4 of its findings was real, so treat them as leads to check. | Google account | (part of Google Antigravity) |

Roblox's old standalone MCP repo, `Roblox/studio-rust-mcp-server`, is archived. Use the MCP built into Studio.

## 2. Skills

A skill is a folder of instructions your AI reads before a job. To install one, give your AI the GitHub link and say
"install the skills from this GitHub link", then name the skill when you ask for work.

### Roblox code and engine knowledge

| | Skill | What it's for | Licence | Link |
|---|---|---|---|---|
| 🟡 | roblox-dev plugin (ivar-anon) | Luau and Roblox skills: security, DataStores, performance, strict typing, UI, testing, project setup, plus a read-only code reviewer agent. Installed; we use the reviewer. | MIT | https://github.com/ivar-anon/roblox-dev |
| ⚪ | roblox-dev-skill (MSayib) | Roblox knowledge for your AI: Luau, engine APIs, architecture. | MIT | https://github.com/MSayib/roblox-dev-skill |
| ⚪ | roblox-brain (TabooHarmony) | Skills that fill in Studio knowledge coding agents lack. | MIT | https://github.com/TabooHarmony/roblox-brain |
| ⚪ | LuauStack | A website about Luau and Roblox tooling, shared together with the two above. | n/a (website) | https://luaustack.vercel.app/ |

### Game assets (models, textures, animation)

| | Skill | What it's for | Licence | Link |
|---|---|---|---|---|
| 🟡 | YorusDevs skills (yoruskills, 19 skills) | Blender image-to-3D, characters, creatures, buildings, vehicles, props, low-poly trees, ZBrush, UV-guided texturing, video-to-Roblox mocap. We use several. | Mixed per folder: most MIT. UV-guided texturing and video-to-roblox-mocap state no reuse licence. The tree kit's code is non-commercial, but trees you make with it can be sold. | https://github.com/yorusd1/yoruskills |
| 🟡 | UV-guided texturing (inside yoruskills above) | The AI unwraps the model, then an image model paints the whole UV sheet from your picture. Our props came out usable as stand-ins, not final art, and ChatGPT did better than Gemini at it. | See above | (in yoruskills above) |
| 🟡 | video-to-roblox-mocap (inside yoruskills above) | Video in, R15 and R6 animations out, with keyframe-coach cleanup. Our install of RGB MoCap is still unfinished (see Animation). | See above | (in yoruskills above) |
| ⚪ | Blender skills (arjun988) | 94 specialist Blender skills: styles, genres, environment art. | MIT | https://github.com/arjun988/blender-skills |

### UI

| | Skill | What it's for | Licence | Link |
|---|---|---|---|---|
| ⚪ | Stud-UI-Clean-Roblox | A skill plus a tested Luau kit for chunky "simulator" UI: buttons, windows, shops, HUD, slots, 1,022 icons, motion. Best for prototypes. | MIT | https://github.com/TemporaryLooker22/Stud-UI-Clean-Roblox |
| ⚪ | Check-UI-Clean-Roblox | A basic, clean UI skill. The person who shared it posted a result made with it. | No licence stated | https://github.com/AveniumProject/Check-UI-Clean-Roblox |
| 🟡 | ui-ux-pro-max | General UI/UX design knowledge for agents (not Roblox-specific). Installed, switched off for now. | MIT | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill |
| 🟡 | unslop | Turns AI-looking UI into a designed interface. Installed, rarely used. | CC-BY-4.0 (keep the credit) | https://github.com/heydamir/unslop |

### Ours (in this repo)

Our eight skills are free in this repo, in [skills/](skills).

| | Skill | What it's for |
|---|---|---|
| ✅ | walk-cycle | Smooth, foot-planted R6/R15 walks and runs, with numeric checks for foot slide and mirroring. A walk built with it passed every check and is live on Roblox. At a fast WalkSpeed the feet still glide; that's a separate problem we haven't solved. |
| ✅ | gemini-watch | Gemini watches a YouTube clip in AI Studio at up to 24 fps. Then you check its claims against real frames: in our count, 9 of 17 were right. |
| 🟡 | vfx-capture-metrics | Grades a VFX capture on numbers (coverage, contrast with the floor, clipped white, flashes per second). |
| 🟡 | stylized-buildings | Stylised houses and shops built by Blender script, with budgets and quality gates. |
| 🟡 | roblox-lighting-pass | A step-by-step lighting upgrade, one switch at a time, so you can compare each step. |
| 🟡 | combat-camera | Rules for hit-stop, shake, impact frames and camera in combat. The public copy is slimmer than ours. |
| 🟡 | roblox-ai-project-setup | Starts an AI-built Roblox project: folders, a 12-part game prompt, keys kept out of git. |
| 🟡 | studio-plugins | What common Studio plugins do and how to drive them from code. |

## 3. Claude Code plugins

Most of these came from one person's "plugins I use" post, which opened with a warning we agree with: don't install
a GitHub plugin you don't trust, and read the repo first.

| | Plugin | What it's for | Licence | Link |
|---|---|---|---|---|
| 🟡 | agent-skills (Addy Osmani) | Engineering workflows as skills (plan, test, review, ship). Installed. | MIT | https://github.com/addyosmani/agent-skills |
| 🟡 | Ponytail | Makes the AI write as little code as possible, which saves tokens. We switched it off because it pushed for the smallest change everywhere, even in art and build work. It's fine for small code fixes. | MIT | https://github.com/DietrichGebert/ponytail |
| ⚪ | ECC | Makes the AI plan, test, build, review its own code and remember what it learned. | MIT | https://github.com/affaan-m/ECC |
| ⚪ | claude-obsidian | Uses Obsidian notes as Claude's long-term memory. | MIT | https://github.com/AgriciDaniel/claude-obsidian |
| ⚪ | Graphify | Turns a codebase, its docs and PDFs into a knowledge graph your AI can query. | Apache-2.0 | https://github.com/Graphify-Labs/graphify |
| ⚪ | Impeccable | Design terms and a check for generic-looking AI UI. | Apache-2.0 | https://github.com/pbakaus/impeccable |
| ⚪ | OmniRoute | Self-hosted router for many AI providers' free tiers, with your own keys. Your prompts go to third parties, so never send unreleased game code or keys through it. | MIT | https://github.com/cheaper-inference/OmniRoute |
| ⚪ | HyperFrames (HeyGen) | Renders HTML/CSS animation to MP4, for devlogs and promos. | Apache-2.0 | https://github.com/heygen-com/hyperframes |
| 🟡 | CLI-Anything | Wraps desktop software in a command line so agents can drive it. Installed. | Apache-2.0 | https://github.com/HKUDS/CLI-Anything |
| 🟡 | Agency agents | 48+ ready-made specialist agents, including a game designer, a Roblox scripter and QA. We call only the 1-3 a task needs. | MIT | https://github.com/msitarzewski/agency-agents |
| 🟡 | last30days | Researches what people said about a topic in the last 30 days (Reddit, X, YouTube, GitHub). Installed, rarely used. | MIT | https://github.com/mvanhorn/last30days-skill |
| 🟡 | effortless | Picks the AI's reasoning effort per prompt to save usage. | MIT | https://github.com/HeyCubit/effortless |

## 4. 3D models

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| ✅ | Blender (by script) | Your AI writes Python and Blender builds the model, map or kit piece in the background. Also fixes generated meshes. | Free | https://www.blender.org/download/ |
| 🟡 | Tripo (+ CLI, + Codex plugin) | Turns a picture or text into a 3D model, then Retexture paints it. It's in our pipeline and set up. Do a dry run first and check the price. | Paid credits (free credits for new accounts) | https://www.tripo3d.ai/ · CLI https://developers.tripo3d.com/en/docs/cli · Codex plugin https://developers.tripo3d.com/en/docs/codex-plugin |
| 🟡 | Modly | Local image-to-3D, free on your own GPU. In our test the meshes were huge and fused, and texturing failed on dark drawings. | Free, MIT | https://github.com/lightningpixel/modly |
| ⚪ | Customuse | All-in-one Roblox AI tool: concept art, 3D, auto-rigging, video models, and an MCP. The creator who posted it was sponsored by Customuse. | Paid subscription + credits | https://customuse.com/ |

## 5. Textures, pictures and thumbnails

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| 🟡 | PhotoCraft | Open-source Photoshop-style editor with its own MCP. Your AI draws VFX textures, UI layers and edits by code. We've used it for VFX textures and learned its traps. | Free, Apache-2.0 | https://github.com/storytold/photocraft |
| ⚪ | YorusPhoto | A PhotoCraft fork with AI panels (Codex on a ChatGPT plan, or Replicate image models), flipbook export and its own MCP. Windows only. | Free, Apache-2.0 | https://github.com/yorusd1/yorusphoto |
| ⚪ | ambientCG / Poly Haven | Scanned PBR textures (asphalt, concrete, walls) with all their maps. CC0, so you can upload them to Roblox. | Free, CC0 | https://ambientcg.com/ · https://polyhaven.com/textures |
| ⚪ | Replicate | Cloud API for image models (Nano Banana), upscalers and audio. No GPU needed. | Pay per use | https://replicate.com/ |
| ⚪ | Rothumbs | Thumbnail maker that copies a style picture you give it. | 3 free credits, then paid | https://rothumbs.com |

## 6. Animation

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| ✅ | Studio "Save to Roblox" | The upload route that worked for us: right-click a KeyframeSequence and choose Save to Roblox. | Free | (in Studio) |
| 🟡 | Kimodo (NVIDIA) | Text to motion on your own PC. It needs Hugging Face access to Llama 3 and downloads about 17 GB on the first run. It works on our PC, but you need a converter to get R15/R6. | Free; code Apache-2.0 (check the model terms) | https://github.com/nv-tlabs/kimodo |
| 🟡 | Roblox Prompt-to-Animation (Studio beta) | Type a move, get an R15 animation. Every clip is saved to your Roblox account, R15 only. Describe the body, not the move's name. | Free in beta | https://devforum.roblox.com/t/studio-beta-generate-r15-animations-from-a-prompt-plus-optional-r6-motion-rebuilder/4977709 |
| 🟡 | RGB MoCap (toyxyz) | Single-camera motion capture, body and hands. Windows + NVIDIA, about 41 GB. Our install was half done when we paused it. | Code MIT; several body models are non-commercial, so animations made with them are for tests and personal work unless you have a licence. Sign-ups needed (Hugging Face, SMPL-X). | https://github.com/toyxyz/toyxyz_RGBMocap |
| ⚪ | RoAnime | Video to R6 in the browser (MediaPipe), or import BVH from RGB MoCap. Keyframe editor, cleanup tools, gameplay markers, exports `.rbxmx`. Users called it both "pretty solid" and "inaccurate", so treat the result as a base to polish. No R15 yet. | Free, MIT | https://github.com/aprendizrbx-sys/RoAnime |
| ⚪ | FreeMoCap | Markerless mocap from two or more normal cameras and a printed ChArUco board. One camera won't give real 3D. | Free, AGPL-3.0 | https://freemocap.org/ |
| ⚪ | Shadows AI Animator | Windows app to pose, generate and edit R6/R15 animations with Blender. Being reworked. Get it from GitHub only. | No licence stated | https://github.com/Juanvpizza/Shadows-AI-Animator |
| ⚪ | Fab animation packs + Unreal | Buy or download free packs, then move them onto Roblox bodies. Fab's Standard licence allows other tools; the old Unreal Marketplace licence doesn't. | Free and paid | https://www.fab.com/ |
| ⚪ | Kling (Claude Code plugin) | AI video your agent requests itself. It shows the price and waits for your yes. YorusDevs used it for mocap source clips (two camera angles per move, then FreeMoCap). | Paid credits | https://github.com/klingai-tech/claude-plugin |

## 7. VFX

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| ✅ | Beam slash from an AI texture sheet | Our best slash so far. An image model drew a white-on-black sheet of slash shapes, a script cut and fitted each one, and each of the Roblox Beams in one band got its own texture, with a ring mesh on the ground. We set colours in Studio and picked every look by comparing two options. | Image model plan | (method) |
| 🟡 | Unreal Engine Niagara bakes | Build volume effects in Niagara by code, film them frame by frame, play them as flipbooks on a Roblox particle. Set up, early days for us. | Free | https://www.unrealengine.com/ |
| ⚪ | Shadows AI VFX Editor | An AI VFX editor for Roblox that isn't released yet. | No licence stated | https://github.com/Juanvpizza/shadows-ai-vfx-editor |

## 8. Audio

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| 🟡 | ComfyUI + YuE2 | Makes music on your own PC from a style description. A 98-second song took about 2 minutes on a mid-range NVIDIA card (8 GB). It sings even when told not to, so you need a vocal remover. | Free. ComfyUI GPL-3.0; YuE Apache-2.0 (companies need a licence for the model, read it) | https://comfy.org/download · https://github.com/multimodal-art-projection/YuE |
| ⚪ | Ultimate Vocal Remover | Strips vocals from a song (the MDX-Net model). Has a Windows installer, so it's easier than the pip route, which failed for us on Python 3.15. | Free, MIT | https://github.com/Anjok07/ultimatevocalremovergui |
| ⚪ | Sonilo on fal | Sound effects from text, or from a silent video clip. End every prompt with the same "style line" so all sounds match. It's charged per second and costs very little. Keep your key in an environment variable. | Pay per second | https://fal.ai/models/sonilo/v1.1/text-to-sound-effects |
| ⚪ | fal | One API for many image, video, audio and 3D models. Prepaid credits. | Pay per use | https://fal.ai/ |
| ⚪ | Fish Audio | Text to speech and voice cloning. The free plan is personal use only; monetised use needs a paid plan. | Free / paid | https://fish.audio/ |

## 9. Trailers and video

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| 🟡 | OBS Studio | Screen recorder. Your AI can write its settings and record the game window. Installed, not configured yet. | Free, open source | https://obsproject.com/ |
| 🟡 | FilmCraft | Open-source Premiere-style editor your AI drives from the terminal. Available to us through MCP; not used on a trailer yet. | Free, Apache-2.0 | https://github.com/storytold/filmcraft |
| 🟡 | video-shotcraft | Cinematic promo videos with Remotion. Installed, rarely used. | Apache-2.0 (Remotion has its own licence) | https://github.com/Vincentwei1021/video-shotcraft |
| ⚪ | Seedance 2.5 | AI video from your own pictures, up to 30 s, for cinematic trailer shots. | Paid (BytePlus, Krea, fal, Replicate) | https://www.byteplus.com/en/product/seedance |

## 10. Studying and research

| | Tool | What it's for | Cost / licence | Link |
|---|---|---|---|---|
| ✅ | Google AI Studio (Gemini) | Watches YouTube tutorials frame by frame. Check its numbers against a real frame. | Free tier | https://aistudio.google.com |
| ✅ | Obsidian | A notes app your AI reads before it builds, so every lesson becomes a rule. | Free | https://obsidian.md |
| 🟡 | watch skill | Downloads a video with yt-dlp and gives your AI frames and a transcript. Some PCs block yt-dlp; use the browser there. | MIT | https://github.com/bradautomates/claude-video |
| 🟡 | browser-harness | Lets your agent use your real, signed-in Chrome. | MIT | https://github.com/browser-use/browser-harness |

## 11. Code tooling

| | Tool | What it's for | Licence | Link |
|---|---|---|---|---|
| 🟡 | Rojo | Lets you edit Luau as files, sync them to Studio and keep them in git. | MPL-2.0 | https://github.com/rojo-rbx/rojo |
| 🟡 | selene | Luau linter. | MPL-2.0 | https://github.com/Kampfkarren/selene |
| 🟡 | StyLua | Luau formatter. | MPL-2.0 | https://github.com/JohnnyMorganz/StyLua |

## Left out on purpose

These came up, but we won't link them.

- Ripped game files: a battlegrounds game's VFX and animation dump, and another game's GUI pack. They're someone
  else's work, and someone who scanned one reported backdoor scripts in it. You can study how a pro effect is built,
  but don't put ripped files in your game.
- A "free" copy of a paid Studio animator plugin. It's pirated; buy it or use a free one.
- A 3D modelling skill shared only as a zip attachment, with no source page and no licence, so you can't read it
  before you run it.
- Zips on file-sharing sites, where the same tool has a GitHub page. We link the GitHub page instead.

## Habits that save time and money

1. Read a plugin or skill before you install it, because it runs code on your PC.
2. Keep API keys in environment variables, never in a chat, a script or a screenshot.
3. Make paid tools (Tripo, Kling, Seedance, fal, Replicate, Customuse) show you the cost and wait for your yes. Do a
   dry run where there is one.
4. Check licences before you sell. "Non-commercial" and "no licence stated" mean you can't ship that code or model
   in a paid game, while CC0 lets you do anything. Some licences limit how you use the output: YuE's model needs a company
   licence, and Fish Audio's free plan is personal use only.
5. Plan time to fix AI output. Mocap needs cleanup, generated meshes need repairs, and video summaries get numbers
   wrong.

Many of these tools were shared in the YorusDevs Discord; the links above go to their authors. Corrections are welcome.
