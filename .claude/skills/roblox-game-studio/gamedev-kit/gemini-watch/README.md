# gemini-watch

Has Google's Gemini watch a YouTube clip (a short range at up to ~24 fps, or a whole video at 1 fps) in
Google AI Studio, ask it a precise study question, and then check what Gemini claimed against real frames before
anything is saved. Treat Gemini's answers as leads to check: in one batch we checked against frames, 9 of 17 claims
were right.

## Files
- `GUIDE.md`: the steps, the verification rules, the batch-run notes and the measured accuracy.
- `run.js`: browser runner for whole-video batch runs (attach video, FPS 1, study prompt, Run).

## What it needs
- Claude Code with the Claude in Chrome extension (tools used: `tabs_context_mcp`, `navigate`, `computer`,
  `javascript_tool`, `get_page_text`).
- A Google account signed in to Google AI Studio in that Chrome. The free tier is enough and you don't need an API key.
  On the free tier Google may use your inputs to improve its products, so use public clips.
- No Python packages, no MCP server beyond Claude in Chrome, no paid service.

## Example prompt
> Use gemini-watch on https://www.youtube.com/watch?v=5-XK73JlLm0 from 0:33 to 0:36 at 24 fps. Ask Gemini to describe
> the ki-charge effect's shape, edge, inside and frame-to-frame motion, then check its claims against real frames and
> tell me which ones held up.
