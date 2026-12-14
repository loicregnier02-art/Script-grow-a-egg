// run.js - gemini-watch batch runner for Google AI Studio (run through Claude in Chrome's javascript_tool).
// 1) Navigate the tab to https://aistudio.google.com/prompts/new_chat
// 2) Replace __URL__ (two places) with the YouTube link; edit the study prompt P for your topic.
// 3) Run this text with javascript_tool. It attaches the whole video at FPS 1, types P and presses Run.
// Returns 'running <url> ...' or the reason it stopped ('no yt item', 'save disabled ...', 'run disabled ...').
(async()=>{
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const setVal=(el,v)=>{const p=Object.getPrototypeOf(el); const s=Object.getOwnPropertyDescriptor(p,'value').set; s.call(el,v); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); el.dispatchEvent(new Event('blur',{bubbles:true}));};
const P = `I build Roblox games with AI (Claude) and want to learn this video's method. Watch the WHOLE video, including everything on screen, not only the voiceover. Return, in markdown: 0) One line: video title, channel, length, topic. 1) THE METHOD step by step exactly as shown: tools, apps, websites, settings, file names, folder layouts, numbers, model names, prices. 2) ON-SCREEN ONLY: everything visible on screen that the voice does not say (prompt texts typed or shown, parameter values, code or config shown, tool UIs, before/after results), with timestamps; quote on-screen text exactly where readable. 3) ERRORS AND FIXES: what went wrong, the notes he gave the AI, and how it was fixed, with timestamps. 4) RESULTS and numbers he claims. Mark every item [SEEN] (on screen), [SAID] (voiceover) or [GUESS]. Do not summarise vaguely; be concrete.`;
for(let i=0;i<30 && !document.querySelector('button[aria-label^="Insert images"]');i++) await sleep(500);
document.querySelector('button[aria-label^="Insert images"]').click(); await sleep(800);
const item=[...document.querySelectorAll('button, [role=menuitem]')].find(b=>/YouTube Video/i.test(b.textContent)); if(!item) return 'no yt item'; item.click(); await sleep(1000);
const inp=()=>[...document.querySelectorAll('input')].filter(i=>i.offsetParent);
const byL=l=>inp().find(i=>(i.getAttribute('aria-label')||'').startsWith(l));
setVal(byL('YouTube URL'), '__URL__'); await sleep(2500);
setVal(byL('FPS'), '1'); await sleep(300);
const vals=inp().map(i=>(i.getAttribute('aria-label')||'')+'='+i.value);
const save=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Save'); if(!save||save.disabled) return 'save disabled '+vals.join('|'); save.click();
for(let i=0;i<40;i++){ await sleep(500); if(!/Loading\.\.\./.test(document.body.innerText)) break; }
const ta=document.querySelector('textarea[aria-label="Enter a prompt"]')||document.querySelector('textarea'); setVal(ta, P); await sleep(500);
const run=[...document.querySelectorAll('button')].find(b=>/^Run/.test(b.textContent.trim())); if(!run||run.disabled) return 'run disabled '+vals.join('|');
run.click(); return 'running __URL__ '+vals.join('|');
})()
