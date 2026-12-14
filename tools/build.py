import pickle, re, json, html

def clean(s):
    s = re.sub(r'\s+([,.;:)!?])', r'\1', s)
    s = re.sub(r'(<b[^>]*>|<mark>)\s+', r'\1', s)
    s = re.sub(r'\(\s+', '(', s)
    return s.strip()

def strip_tags(s): return re.sub(r'<[^>]+>', '', s)

SEC_RE = re.compile(r'^Section\s+([\d.]+)\.?\s+(.*)')
CH_RE = re.compile(r'^CHƯƠNG\s+(\d+)\s*[–-]\s*(.*)')
QUIZ_RE = re.compile(r'(TRẮC NGHIỆM ÔN TẬP|PHẦN B – TRẮC NGHIỆM)')
ANS_RE = re.compile(r'^(ĐÁP ÁN|Đáp án và giải thích|PHẦN C)')
SUBH_RE = re.compile(r'^([a-h]\)|\d+(\.\d+)+\.?|\d+\.\d+\.\d+\.)\s')

def parse(tag):
    it = pickle.load(open(f'raw_{tag}.pkl', 'rb'))
    base = min(x[2]['x0'] for x in it if x[1]=='line' and x[2]['text'].startswith('Section'))
    chapters = []; ch = None; sec = None; mode = 'pre'
    qcur = None; ocur = None; keyline = []
    pending_title = None
    def new_sec(num, title):
        nonlocal sec
        sec = {'num': num, 'title': title, 'blocks': []}
        ch['sections'].append(sec)
    def add_block(b):
        if sec is None:
            new_sec('', 'Mở đầu')
        sec['blocks'].append(b)
    for x in it:
        pg, kind = x[0], x[1]
        if kind == 'line':
            l = x[2]; t = l['text']; h = clean(l['html'])
            if l['white'] and l['bold'] and CH_RE.match(t):
                m = CH_RE.match(t)
                ch = {'num': m.group(1), 'title': m.group(2).strip(), 'sections': [], 'questions': [], 'key': {}, 'expl': {}}
                chapters.append(ch); sec = None; mode = 'theory'; continue
            if l['white'] and l['bold'] and ch is not None and mode == 'theory' and not ch['sections']:
                ch['title'] += ' ' + t; continue
            if tag == 'st' and t.startswith('PHẦN A'):
                ch = {'num': '1', 'title': 'Sinh thái học', 'sections': [], 'questions': [], 'key': {}, 'expl': {}}
                chapters.append(ch); sec = None; mode = 'theory'; continue
            if ch is None: continue
            if QUIZ_RE.search(t): mode = 'quiz'; continue
            if ANS_RE.match(t): mode = 'ans'; qcur = None; continue
            if mode == 'theory':
                m = SEC_RE.match(t)
                if m and l['bold']:
                    new_sec(m.group(1), m.group(2).strip()); continue
                if re.match(r'^Hình\s+\d+', t):
                    if sec and sec['blocks'] and sec['blocks'][-1]['t'] == 'img' and not sec['blocks'][-1].get('cap'):
                        sec['blocks'][-1]['cap'] = t
                    elif sec and sec['blocks'] and sec['blocks'][-1]['t'] == 'img':
                        sec['blocks'][-1]['cap'] += ' ' + t
                    continue
                if t.startswith('•'):
                    add_block({'t': 'li', 'h': clean(re.sub(r'^•\s*', '', h))}); continue
                if t.startswith('–'):
                    add_block({'t': 'li2', 'h': clean(re.sub(r'^–\s*', '', h))}); continue
                if l['bold'] and l['x0'] < base + 2 and (SUBH_RE.match(t) or len(t) < 90):
                    add_block({'t': 'h', 'h': strip_tags(h)}); continue
                # continuation
                if sec and sec['blocks'] and sec['blocks'][-1]['t'] in ('li', 'li2', 'p') and l['x0'] > base + 2:
                    sec['blocks'][-1]['h'] += ' ' + h; continue
                if sec and sec['blocks'] and sec['blocks'][-1]['t'] == 'img' and sec['blocks'][-1].get('cap') and l['x0'] > 80:
                    sec['blocks'][-1]['cap'] += ' ' + t; continue
                add_block({'t': 'p', 'h': h})
            elif mode == 'quiz':
                m = re.match(r'^Câu\s+(\d+)\.\s*(.*)', t)
                if m:
                    qcur = {'n': int(m.group(1)), 'q': m.group(2), 'o': []}; ch['questions'].append(qcur); ocur = None; continue
                m = re.match(r'^([A-D])\.\s*(.*)', t)
                if m and qcur is not None:
                    qcur['o'].append(m.group(2)); ocur = True; continue
                if qcur is not None:
                    if qcur['o']: qcur['o'][-1] += ' ' + t
                    else: qcur['q'] += ' ' + t
            elif mode == 'ans':
                for n, a in re.findall(r'(\d+)\.\s*([A-D])\b', t):
                    ch['key'][int(n)] = a
        elif kind == 'table':
            rows = x[2]
            if ch is None: continue
            if mode == 'ans':
                for r in rows:
                    if len(r) >= 3 and r[0].strip().isdigit():
                        ch['expl'][int(r[0])] = r[2].strip()
                        mm = re.match(r'^([A-D])\.', r[1].strip())
                        if mm: ch['key'][int(r[0])] = mm.group(1)
                continue
            if mode == 'theory':
                add_block({'t': 'table', 'rows': [[html.escape(c) for c in r] for r in rows]})
        elif kind == 'img':
            if ch is not None and mode == 'theory':
                add_block({'t': 'img', 'src': x[2], 'cap': ''})
        elif kind == 'box':
            if ch is None or mode != 'theory': continue
            ls = x[2]
            first = ls[0]['text']
            k = 'ok' if first.startswith('✔') else 'warn' if first.startswith('⚠') else 'star' if first.startswith('★') else 'note'
            parts = []
            for l in ls:
                hh = clean(l['html'])
                if l['text'].startswith('•') or l['text'].startswith('–'):
                    parts.append('• ' + clean(re.sub(r'^(•|–)\s*', '', hh)))
                elif parts and l['x0'] > base + 5 and not re.match(r'^(✔|⚠|★)', l['text']):
                    parts[-1] += ' ' + hh
                else:
                    parts.append(hh)
            add_block({'t': 'box', 'k': k, 'parts': parts})
    return chapters

if __name__ == '__main__':
    import sys
    out = {}
    for tag in ['tv', 'dv', 'vs', 'st']:
        chs = parse(tag)
        out[tag] = chs
        for c in chs:
            nq = len(c['questions']); nk = len(c['key']); ne = len(c['expl'])
            bad = [q['n'] for q in c['questions'] if len(q['o']) != 4]
            print(tag, c['num'], c['title'][:40], 'sec', len(c['sections']), 'q', nq, 'key', nk, 'expl', ne, 'bad', bad[:5])
    json.dump(out, open('parsed.json', 'w'), ensure_ascii=False, indent=0)
