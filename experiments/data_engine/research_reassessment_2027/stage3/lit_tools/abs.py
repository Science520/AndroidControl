import html, re, sys
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8', errors='replace').read()
    t = re.search(r'<meta name="citation_title" content="([^"]*)"', s); a = re.search(r'<meta name="citation_abstract" content="([^"]*)"', s, re.S); d = re.search(r'<meta name="citation_date" content="([^"]*)"', s)
    c = re.search(r'<td class="tablecell comments[^>]*>(.*?)</td>', s, re.S)
    print('##', f.split('/')[-1], '|', html.unescape(t.group(1)) if t else '?', '|', d.group(1) if d else '?', '|', re.sub(r'<[^>]+>', '', html.unescape(c.group(1))).strip()[:120] if c else '')
    print(' '.join(html.unescape(a.group(1)).split()) if a else '(no abstract found)'); print()
