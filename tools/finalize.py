import json, re, math, html, sys, collections, random
sys.path.insert(0, '/home/claude/ck')
from PIL import Image

P = json.load(open('parsed.json'))

EXCLUDE = {
    'tv11': [15, 33, 36],
    'dv13': [2, 3, 10, 11, 19, 20, 21, 22, 23, 28, 29, 45],
    'dv14': [16, 17, 33, 38, 39, 40, 43, 44, 45, 49, 50],
    'dv15': [17, 19, 21, 32, 33, 34, 35, 36, 42, 43, 47],
    'dv16': [3, 4, 7, 8, 9, 10, 19, 20, 21, 22, 23, 25, 26, 30, 34, 37, 38, 39, 43, 47],
    'dv17': [17, 18, 19, 22, 23, 25, 30, 39],
    'vs1': [3, 4, 31, 34],
    'vs2': [2, 5, 31, 49],
    'vs3': [3, 10, 30, 35, 36],
    'vs4': [17, 26, 39],
    'st1': [4, 51],
}

def sentence_case(t):
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        t = t.lower()
        t = t[0].upper() + t[1:]
        for w in ['(bacteria)', '(algae)']:
            t = t.replace(w, w.title())
        t = t.replace('virus', 'virus')
    return t

def strip_tags(s): return re.sub(r'<[^>]+>', '', s)

def block_text(b):
    if b['t'] in ('li', 'li2', 'p', 'h'): return strip_tags(b['h'])
    if b['t'] == 'box': return ' '.join(strip_tags(x) for x in b['parts'])
    if b['t'] == 'table': return ' '.join(' '.join(r) for r in b['rows'])
    if b['t'] == 'img': return b.get('cap', '')
    return ''

def clean_slide(s):
    s = re.sub(r'\s*\((slide|Slide)[^)]*\)', '', s)
    s = re.sub(r'(Slide gốc|Slide \d+)\s*[–-]\s*', '', s)
    return s

TOPICS = [
    {'id': 'tv', 'name': 'Thực vật', 'icon': '🌿', 'chapters': []},
    {'id': 'vs', 'name': 'Vi sinh vật', 'icon': '🦠', 'chapters': []},
    {'id': 'dv', 'name': 'Động vật', 'icon': '🫀', 'chapters': []},
    {'id': 'st', 'name': 'Sinh thái', 'icon': '🌍', 'chapters': []},
]
T = {t['id']: t for t in TOPICS}
QUESTIONS = []

def add_chapter(topic, cid, name, sections):
    ch = {'id': cid, 'name': name, 'sections': []}
    for i, s in enumerate(sections):
        sid = f'{cid}-s{i+1}'
        blocks = []
        hcount = 0
        for b in s['blocks']:
            b = dict(b)
            if b['t'] == 'h':
                hcount += 1; b['id'] = f'{sid}-h{hcount}'
            blocks.append(b)
        ch['sections'].append({'id': sid, 'title': s['title'], 'blocks': blocks})
    T[topic]['chapters'].append(ch)
    return ch

def add_questions(cid, qs, key, expl, src, excl=()):
    for q in qs:
        n = q['n']
        if n in excl: continue
        a = 'ABCD'.index(key[str(n)])
        e = expl.get(str(n), '')
        QUESTIONS.append({'id': f'{cid}-q{n}', 'ch': cid, 'q': q['q'].strip(), 'o': q['o'], 'a': a, 'e': e, 'src': src})

# ---- Thực vật 8, 9, 11 ----
names = {'8': 'Cấu trúc của thực vật', '9': 'Sinh sản, tăng trưởng và phát triển', '11': 'Vận chuyển vật chất ở thực vật'}
for c in P['tv']:
    cid = 'tv' + c['num']
    secs = [dict(s, title=(s['num'] + ' ' + s['title']).strip() if s['num'] else s['title']) for s in c['sections']]
    add_chapter('tv', cid, f"Chương {c['num']} – {names[c['num']]}", secs)
    add_questions(cid, c['questions'], c['key'], c['expl'], 'PDF ôn tập', EXCLUDE.get(cid, []))

# ---- Chương 12 từ dữ liệu soạn trước ----
import data_dh, pts_c21
secs = []; k = 0
for part in data_dh.PARTS:
    for s in part['sections']:
        blocks = []
        n = int(re.search(r'dh-(\d+)', s['img']).group(1))
        fn = f'tv12_s{n}.jpg'
        im = Image.open(s['img']).convert('RGB'); im.thumbnail((900, 900)); im.save('img/' + fn, quality=72)
        blocks.append({'t': 'img', 'src': fn, 'cap': clean_slide(s['cap']).capitalize()})
        if s.get('extra_img'):
            p2, w2, c2 = s['extra_img']
            n2 = int(re.search(r'dh-(\d+)', p2).group(1)); fn2 = f'tv12_s{n2}.jpg'
            im = Image.open(p2).convert('RGB'); im.thumbnail((900, 900)); im.save('img/' + fn2, quality=72)
        for it in pts_c21.PTS[k]:
            if it[0] == 'TABLE':
                blocks.append({'t': 'table', 'rows': [[clean_slide(c) for c in r] for r in it[1]]})
            else:
                blocks.append({'t': 'h', 'h': clean_slide(it[0])})
                for x in it[1]: blocks.append({'t': 'li', 'h': clean_slide(x)})
        if s.get('extra_img'):
            blocks.append({'t': 'img', 'src': fn2, 'cap': clean_slide(c2)})
        if s.get('check'):
            blocks.append({'t': 'box', 'k': 'ok', 'parts': ['<b>✔ TỰ KIỂM TRA</b>'] + [f'• {html.escape(q)} → <b>{html.escape(a)}</b>' for q, a in s['check']]})
        title = clean_slide(s['h'])
        secs.append({'title': title, 'blocks': blocks})
        k += 1
add_chapter('tv', 'tv12', 'Chương 12 – Chất điều hòa sinh trưởng thực vật', secs)
for i, (q, opts, why) in enumerate(data_dh.QS):
    why = clean_slide(why)
    if re.match(r'^slide', why.strip(), re.I): why = ''
    QUESTIONS.append({'id': f'tv12-q{i+1}', 'ch': 'tv12', 'q': q, 'o': list(opts), 'a': 0, 'e': why, 'src': 'PDF ôn tập'})

# ---- Vi sinh ----
for c in P['vs']:
    cid = 'vs' + c['num']
    secs = [dict(s, title=(s['num'] + ' ' + sentence_case(s['title'])).strip() if s['num'] else s['title']) for s in c['sections']]
    add_chapter('vs', cid, f"Chương {c['num']} – {sentence_case(c['title'])}", secs)
    add_questions(cid, c['questions'], c['key'], c['expl'], 'PDF ôn tập', EXCLUDE.get(cid, []))

# ---- Động vật ----
for c in P['dv']:
    cid = 'dv' + c['num']
    secs = [dict(s, title=(s['num'] + ' ' + s['title']).strip()) for s in c['sections']]
    add_chapter('dv', cid, f"Chương {c['num']} – {sentence_case(c['title'])}", secs)
    add_questions(cid, c['questions'], c['key'], c['expl'], 'PDF ôn tập', EXCLUDE.get(cid, []))

# ---- Sinh thái: mỗi Section thành 1 chương, tiêu đề con thành mục ----
c = P['st'][0]
for i, s in enumerate(c['sections']):
    cid = f'st{i+1}'
    subs = []; cur = {'title': 'Tổng quan', 'blocks': []}
    for b in s['blocks']:
        if b['t'] == 'h' and re.match(r'^\d+\.\d+\.', b['h']):
            if cur['blocks']: subs.append(cur)
            cur = {'title': b['h'], 'blocks': []}
        else:
            cur['blocks'].append(b)
    if cur['blocks']: subs.append(cur)
    add_chapter('st', cid, f"Phần {i+1} – {sentence_case(s['title'])}", subs)
st_qs = [q for q in c['questions'] if q['n'] not in EXCLUDE['st1']]

# ---------------- mapping câu hỏi -> mục ----------------
def toks(s):
    s = strip_tags(s).lower()
    w = re.findall(r'[\wà-ỹđ₀-₉⁰-⁹]+', s)
    return w + [w[i] + '_' + w[i + 1] for i in range(len(w) - 1)]

units = []   # (topic, chapter_id, section_id, anchor_id, title, text)
for t in TOPICS:
    for ch in t['chapters']:
        for s in ch['sections']:
            cur_anchor, cur_title, buf = s['id'], s['title'], [s['title']]
            def flush():
                units.append((t['id'], ch['id'], s['id'], cur_anchor, cur_title, ' '.join(buf)))
            for b in s['blocks']:
                if b['t'] == 'h':
                    flush(); cur_anchor, cur_title, buf = b['id'], strip_tags(b['h']), [s['title'], b['h']]
                else:
                    buf.append(block_text(b))
            flush()
df = collections.Counter()
U = []
for u in units:
    tk = toks(u[5]); df.update(set(tk)); U.append((u, collections.Counter(tk)))
N = len(U)
def vec(c):
    v = {w: (1 + math.log(n)) * math.log(N / (1 + df.get(w, 0)) + 1) for w, n in c.items()}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1
    return {w: x / norm for w, x in v.items()}
UV = [(u, vec(c)) for u, c in U]
def best(text, topic=None, chap=None):
    qv = vec(collections.Counter(toks(text)))
    cands = [(u, v) for u, v in UV if (topic is None or u[0] == topic) and (chap is None or u[1] == chap) and len(u[5]) > 40]
    sc = [(sum(qv.get(w, 0) * x for w, x in v.items()), u) for u, v in cands]
    sc.sort(key=lambda z: -z[0])
    return sc[0][1]

# Sinh thái + đề thử: gán chương theo nội dung
for q in st_qs:
    o = q['o']; a = 'ABCD'.index(c['key'][str(q['n'])])
    QUESTIONS.append({'id': f"st-q{q['n']}", 'ch': None, 'q': q['q'], 'o': o, 'a': a, 'e': c['expl'].get(str(q['n']), ''), 'src': 'PDF ôn tập', 'topic': 'st'})
import exam1_data
tmap = {'Thực vật': 'tv', 'Vi sinh vật': 'vs', 'Động vật': 'dv', 'Sinh thái': 'st'}
for i, (part, q, opts, why) in enumerate(exam1_data.Q):
    QUESTIONS.append({'id': f'de1-q{i+1}', 'ch': None, 'q': q, 'o': list(opts), 'a': 0, 'e': why, 'src': 'Đề thi thử số 1', 'topic': tmap[part]})


# ---- Nguồn bổ sung: Gemini + Drive (Võ Trường Toản) ----
import drive_vtt
for i, (q, opts, why) in enumerate(drive_vtt.Q):
    QUESTIONS.append({'id': f'vtt-q{i+1}', 'ch': None, 'q': q, 'o': list(opts), 'a': 0, 'e': why, 'src': 'Bộ trắc nghiệm ĐH Võ Trường Toản', 'topic': 'vs'})
GEM = json.load(open('/home/claude/gem/gem.json'))
GEM_EX = {11,13,17,19,33,45,120,146,162,187,218,229,230,231,232,233,238,239,240,242,246,250,252,254,255}
def gclean(s):
    s = re.sub(r'\s*\((?:[Ss]lide|mục)[^)]*\)', '', s)
    s = re.sub(r'\s*(?:trong|theo|ở|của)\s+(?:sơ đồ\s+)?(?:[Ss]lide|phần cuối|mục)[^,?.]*?(?=[,?.]|\s(?:là|có|thì|được|giữ|đóng|nào))', '', s)
    s = re.sub(r'\s*(?:được trình bày\s+)?(?:ở|trong|theo)\s+(?:bài giảng\s+)?Chương \d+', '', s)
    s = re.sub(r'\s*(?:được ghi nhận\s+)?trong bài giảng', '', s)
    for a,b in [('Trong slide sự thích nghi của lá, d','D'),(' trong sơ đồ Chương 11',''),(' (hình vẽ slide Chương 11)','')]: s = s.replace(a,b)
    s = re.sub(r'\s+', ' ', s).strip()
    return s
def bigr(s):
    w = re.findall(r'\w+', s.lower()); return set(w[i] + '_' + w[i+1] for i in range(len(w) - 1))
seen = [bigr(q['q'] + ' ' + q['o'][q['a']]) for q in QUESTIONS]
tmapg = {'tv': 'tv', 'vs': 'vs', 'st': 'st', 'dv': 'dv'}
ng = 0
for i, g in enumerate(GEM):
    if i in GEM_EX: continue
    b = bigr(g['q'] + ' ' + g['o'][g['a']])
    if any(len(b & e) / max(1, min(len(b), len(e))) >= 0.6 for e in seen): continue
    seen.append(b); ng += 1
    QUESTIONS.append({'id': f'gem-q{i+1}', 'ch': None, 'q': gclean(g['q']), 'o': g['o'], 'a': g['a'], 'e': gclean(g['e']), 'src': 'Quiz Gemini', 'topic': tmapg[g['src'][:2]]})
print('gemini added', ng)

for q in QUESTIONS:
    text = q['q'] + ' ' + q['o'][q['a']] + ' ' + q['e']
    u = best(text, topic=q.get('topic') or q['ch'][:2], chap=q['ch'])
    q['ch'] = u[1]; q['sec'] = u[2]; q['anchor'] = u[3]; q['anchorTitle'] = u[4]
    q['topic'] = u[0]

cnt = collections.Counter(q['ch'] for q in QUESTIONS)
for t in TOPICS:
    for ch in t['chapters']:
        print(ch['id'], ch['name'][:45], len(ch['sections']), 'secs', cnt[ch['id']], 'q')
print('total q', len(QUESTIONS))
json.dump({'topics': TOPICS, 'questions': QUESTIONS}, open('data.json', 'w'), ensure_ascii=False)
