#!/usr/bin/env python3
"""Search the Roblox Creator Store for real, free SOUND EFFECTS (recorded/pro-made audio usable in experiences).

usage:  python3 sfx_search.py "sword slash" "anime punch" [--max 3] [--min 0] [--limit 8] [--verified] [--json out.json]
        python3 sfx_search.py --official "whoosh"      only audio uploaded by the Roblox account (licensed library)

Prints id, duration, title, creator for each query. You cannot hear them: give the user the shortlist
(3 candidates per sound, rbxassetid://ID) to audition in Studio (Toolbox > Audio, or paste the ID into a Sound),
and keep the chosen IDs in Config/Assets.Sounds. Prefer short SoundEffect results (< 3 s for hits, < 6 s for
whooshes/risers), verified creators, titles that describe ONE event ("Sword Impact Hit 2"), never music,
never ripped game/anime audio ("naruto", "jjk", "minecraft" ... in the title = skip).
Needs network access to apis.roblox.com. No key required."""
import sys, json, urllib.parse, urllib.request

API = 'https://apis.roblox.com/toolbox-service/v2/assets:search'
BAD = ('naruto', 'jjk', 'jujutsu', 'minecraft', 'fortnite', 'dbz', 'goku', 'one piece', 'demon slayer', 'meme',
       'remix', 'song', 'music', 'phonk', 'ost', 'theme', 'bass boosted', 'earrape', 'loud')

def search(q, limit=8, dmin=0, dmax=3, verified=False, official=False):
    p = {'searchCategoryType': 'Audio', 'query': q, 'maxPageSize': 50, 'audioTypes': 'SoundEffect'}
    if verified:
        p['includeOnlyVerifiedCreators'] = 'true'
    if official:
        p['userId'] = 1
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(p), headers={'User-Agent': 'roblox-sfx-search'})
    data = json.load(urllib.request.urlopen(req, timeout=20))
    out = []
    for a in data.get('creatorStoreAssets', []):
        s = a['asset']; title = s.get('title') or s.get('name', ''); d = s.get('durationSeconds') or 0
        if s.get('audioType') not in (None, 'SoundEffect') or not (dmin <= d <= dmax):
            continue
        if any(b in title.lower() for b in BAD):
            continue
        out.append({'id': s['id'], 'dur': d, 'title': title, 'creator': a['creator']['name'],
                    'verified': a['creator'].get('verified', False), 'votes': a.get('voting', {}).get('upVotes', 0)})
    out.sort(key=lambda r: (-r['verified'], -r['votes']))
    return out[:limit]

if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    lim, dmin, dmax, js = opt('--limit', 8), opt('--min', 0.0), opt('--max', 3.0), opt('--json', '')
    flags = {'--verified', '--official'}; skip = {'--limit', '--min', '--max', '--json'}
    qs = [x for i, x in enumerate(a) if x not in flags and x not in skip and (i == 0 or a[i - 1] not in skip)]
    res = {}
    for q in qs:
        r = search(q, lim, dmin, dmax, '--verified' in a, '--official' in a); res[q] = r
        print(f'== {q}  ({len(r)})')
        for x in r:
            print(f"  rbxassetid://{x['id']:<16} {x['dur']:>2}s  {'V' if x['verified'] else ' '} {x['title'][:60]}  | {x['creator']}")
    if js:
        json.dump(res, open(js, 'w'), indent=1); print('wrote', js)
