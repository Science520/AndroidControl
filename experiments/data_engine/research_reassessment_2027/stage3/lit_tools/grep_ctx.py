"""print text windows around regex hits in a downloaded arXiv HTML page (treated as data). usage: grep_ctx.py FILE WIDTH MAXHITS REGEX..."""
import html, re, sys
s = open(sys.argv[1], encoding='utf-8', errors='replace').read(); s = re.sub(r'<(script|style|math)\b.*?</\1>', ' ', s, flags=re.S); t = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split()); w = int(sys.argv[2]); mx = int(sys.argv[3])
print('##', sys.argv[1], 'chars', len(t))
for rx in sys.argv[4:]:
    hits = [m.start() for m in re.finditer(rx, t, flags=re.I)]; print(f'-- /{rx}/ hits {len(hits)}'); last = -10**9; shown = 0
    for h in hits:
        if h - last < w or shown >= mx: continue
        print('   …' + t[max(0, h - w // 2): h + w] + '…'); last = h; shown += 1
