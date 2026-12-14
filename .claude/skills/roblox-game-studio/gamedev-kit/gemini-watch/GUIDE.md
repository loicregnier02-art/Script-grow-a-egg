<!-- frontmatter d'origine (skill autonome) :
name: gemini-watch
description: Have Google's Gemini watch a YouTube clip (any time range, up to ~24 fps) in Google AI Studio through Claude in Chrome on the user's own signed-in Google account, ask it a precise study question, then check its claims against real frames and save the verified findings to your notes (or a skill). Use for studying reference videos (game VFX, anime, animation timing) without an API key. AI Studio is used because the Gemini app (gemini.google.com) cannot watch YouTube links on some accounts, for example Google Workspace accounts without the YouTube feature.
-->

# gemini-watch

Gemini watches, Claude verifies, your notes keep it. Tested on the Sparking Zero ki-charge clip (5-XK73JlLm0,
0:33-0:36): frame-accurate timestamps, most claims matched a hand-made frame study.

## Why AI Studio, not the Gemini app
On some Google accounts the Gemini app has no YouTube connector (seen on a Google Workspace account), so it answers
YouTube links from general knowledge ("I cannot watch YouTube videos"). AI Studio's Playground accepts YouTube URLs
directly with start/end time and FPS, and it worked on that same Workspace account; any Google account that can open
AI Studio will do. No API key is handled; it is the web page on the user's own login.
Free-tier caveat: Google may use AI Studio inputs to improve its products. Fine for public clips; ask before private ones.

## Steps (Claude in Chrome tools)
1. `tabs_context_mcp` (createIfEmpty), navigate to `https://aistudio.google.com/prompts/new_chat`.
   If a terms/consent dialog appears, stop and ask the user (accepting terms is theirs).
2. Click the "Insert images, videos, audio, or files" (+) button -> **YouTube Video**.
3. In "Video settings" fill: YouTube URL, Start Time (`0m33s`), End Time (`0m36s`), FPS (`24`; default is 1 fps, too low
   for VFX motion). The video preview loads after the URL and can shift the layout: re-read the input values with
   javascript (`[...document.querySelectorAll('input')].filter(i=>i.offsetParent).map(i=>i.value)`) and refill any
   empty one before Save. Keep clips short (a few seconds) at high FPS; long ranges at 1 fps for overviews.
4. Save, wait until the attachment chip stops "Loading", type the question, press Run, wait, `get_page_text`.
5. Ask for: shape (proportions vs the character), edge, inside, motion frame to frame (what changes, what stays, what
   travels), extras with timestamps, and "say what you saw versus what you are guessing".

## Verify before trusting (Gemini answers are leads, not verdicts)
- Pull frames at the timestamps it gave (a frame-grabbing skill or tool if you have one, or stepping the YouTube
  player in Chrome with canvas grabs, see the spot-check recipe below) and check every number and every disputed claim.
  Mark each finding confirmed / wrong / unverified.
- Known weak spots: exact proportions (heights), presence of thin effects (lightning vs crack lines), anything it labels
  as a guess or "VFX implementation".

## Save
Only verified findings go into your notes (the matching study note, or a new one), with the clip id, time range, FPS
and date. A reusable technique becomes a rule in the project's rules file or a skill.

## Batch runs: whole videos, several tabs (learned over 22 videos in two batches)
- **Runner:** `run.js` in this skill folder (replace `__URL__`, then run its text with `javascript_tool`). It opens
  + -> YouTube Video, fills the Angular inputs through the native value setter, sets FPS 1 (no start/end = whole
  video), Saves, types the study prompt and presses Run. Navigate each tab to `/prompts/new_chat` first. Up to 4 tabs
  in parallel worked.
- **Study prompt** (in the runner; edit it for your topic): 0) title/channel/length; 1) method step by step; 2) on-screen
  only, with timestamps; 3) errors and fixes; 4) results; every item tagged [SEEN]/[SAID]/[GUESS].
- **Limits of the tools:** a javascript_tool call times out at ~45 s, so poll in <=40 s chunks (check for a "Stop"
  button and `[...document.querySelectorAll('ms-chat-turn')].map(x=>x.innerText.length)`; the length can read tiny
  while the page virtualises, so confirm with get_page_text). Read answers with get_page_text, never by returning big
  text through javascript_tool. Answers took 1.5-3 min; a 94-min video ~3 min (600k tokens).
- **Model and defaults seen 2026-11:** "Gemini 4 Hydrogen", Thinking High, **Grounding with Google Search ON by
  default**: it pulls facts from the video description/web and cites them ("[1]"). Fine for titles; anything it
  "saw" with a citation is not a frame reading.
- **Accuracy (frame-checked, 7-video batch):** 9 of 17 checked claims right, 8 wrong. Wrong kinds: invented UI details
  (said the model picker showed "Opus 4.6"; it showed Opus 5.5), digits in long ids and hex codes, ranges in small
  tables, which of several typed values stuck (50 -> 10 vs its "30"), a property it assumed (OutlineTransparency), and
  values at the wrong moment of a sped-up build. It also misses things in side panels (DepthOfField, SunRays, a
  WindController). Long no-voice speedbuilds drift several seconds; seek +/-10 s around its timestamp.
- **Spot-check recipe that worked:** in a Chrome tab on the YouTube watch page run
  `p=document.getElementById('movie_player'); p.setPlaybackQualityRange('hd1080','hd1080'); p.seekTo(t,true);` wait
  ~2 s, `p.pauseVideo()`, then screenshot and zoom the region. Wait out ads (`.ad-showing`). If a screenshot times out,
  take it again on its own.
- Platform claims (engine properties, limits) are checked in the platform's official API reference, not in the
  video: e.g. Roblox OneShot flipbooks ignore FlipbookFramerate, which none of the videos said.
