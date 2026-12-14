import pdfplumber, re, json, html, sys, os
from PIL import Image

YEL = (1.0, 0.945098, 0.462745)
def close(a, b, t=0.02):
    try: return all(abs(x - y) < t for x, y in zip(a, b)) and len(a) == len(b)
    except Exception: return False

def col(c):
    if c is None: return (0, 0, 0)
    if isinstance(c, (int, float)): return (c, c, c)
    c = tuple(c)
    if len(c) == 1: return (c[0],) * 3
    return c[:3]

def is_box_rect(r):
    c = col(r.get('non_stroking_color'))
    h = r['bottom'] - r['top']
    if close(c, YEL) or h < 22: return False
    if sum(c) / 3 < 0.8: return False      # navy bars etc.
    if close(c, (1, 1, 1)): return False
    return True

def fmt_words(words, ylw):
    groups = []
    for w in words:
        t = w['text'].replace('(cid:127)', '•')
        bold = 'Bold' in w['fontname']
        c = col(w.get('non_stroking_color'))
        red = c[0] > 0.6 and c[1] < 0.35 and c[2] < 0.35
        cx, cy = (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2
        hl = any(r['x0'] - 1 <= cx <= r['x1'] + 1 and r['top'] - 2 <= cy <= r['bottom'] + 2 for r in ylw)
        st = ('k' if red else 'b' if bold else '', hl)
        if groups and groups[-1][0] == st: groups[-1][1].append(t)
        else: groups.append((st, [t]))
    out = []
    for (b, hl), ts in groups:
        t = html.escape(' '.join(ts))
        if b == 'k': t = f'<b class="k">{t}</b>'
        elif b == 'b': t = f'<b>{t}</b>'
        if hl: t = f'<mark>{t}</mark>'
        out.append(t)
    return ' '.join(out)

def page_lines(p):
    words = p.extract_words(extra_attrs=['fontname', 'non_stroking_color'], keep_blank_chars=False, use_text_flow=False)
    words.sort(key=lambda w: (round(w['top']), w['x0']))
    lines = []
    for w in words:
        if lines and abs(w['top'] - lines[-1]['top']) < 3.5:
            lines[-1]['words'].append(w)
        else:
            lines.append({'top': w['top'], 'words': [w]})
    for l in lines:
        l['words'].sort(key=lambda w: w['x0'])
        l['x0'] = l['words'][0]['x0']; l['bottom'] = max(w['bottom'] for w in l['words'])
        l['text'] = ' '.join(w['text'] for w in l['words']).replace('(cid:127)', '•').strip()
        l['bold'] = all('Bold' in w['fontname'] for w in l['words'])
        l['italic'] = all('Italic' in w['fontname'] or 'Oblique' in w['fontname'] for w in l['words'])
        l['white'] = all(close(col(w.get('non_stroking_color')), (1, 1, 1)) for w in l['words'])
    return lines

def inside(l, bb, pad=2):
    x0, t, x1, b = bb
    cy = (l['top'] + l['bottom']) / 2
    return t - pad <= cy <= b + pad and l['x0'] >= x0 - pad

def extract(pdf_path, tag, imgdir):
    pdf = pdfplumber.open(pdf_path)
    items = []          # sequential raw items
    for pn, p in enumerate(pdf.pages):
        ylw = [r for r in p.rects if close(col(r.get('non_stroking_color')), YEL)]
        boxes = [(r['x0'], r['top'], r['x1'], r['bottom']) for r in p.rects if is_box_rect(r)]
        tabs = p.find_tables()
        tbbs = [t.bbox for t in tabs]
        lines = [l for l in page_lines(p) if not re.match(r'^SHĐC – Ôn', l['text'])]
        evs = []
        for t in tabs:
            rows = [[(c or '').replace('\n', ' ').replace('(cid:127)', '•').strip() for c in r] for r in t.extract()]
            evs.append((t.bbox[1], 'table', rows))
        for i, im in enumerate(p.images):
            bb = (max(0, im['x0']), max(0, im['top']), min(p.width, im['x1']), min(p.height, im['bottom']))
            if (bb[2] - bb[0]) < 40 or (bb[3] - bb[1]) < 40: continue
            fn = f"{tag}_p{pn+1}_{i}.jpg"
            pi = p.crop(bb).to_image(resolution=110).original.convert('RGB')
            if pi.width > 900: pi = pi.resize((900, int(pi.height * 900 / pi.width)))
            pi.save(os.path.join(imgdir, fn), quality=72)
            evs.append((bb[1], 'img', fn))
        boxlines = {}
        for l in lines:
            if any(inside(l, tb) for tb in tbbs): continue
            bi = next((k for k, bb in enumerate(boxes) if inside(l, bb)), None)
            l['html'] = fmt_words(l['words'], ylw)
            if bi is not None:
                boxlines.setdefault(bi, []).append(l)
            else:
                evs.append((l['top'], 'line', l))
        for bi, ls in boxlines.items():
            evs.append((boxes[bi][1], 'box', ls))
        evs.sort(key=lambda e: e[0])
        for e in evs: items.append((pn + 1,) + e[1:])
    return items

if __name__ == '__main__':
    import pickle
    src = {
        'tv': '/mnt/user-data/uploads/SHDC_CK_Thuc_vat_TONG_HOP.pdf',
        'dv': '/mnt/user-data/uploads/500947c2-SHDC_CK_Dong_vat_TONG_HOP_1.pdf',
        'vs': '/mnt/user-data/uploads/e5f58d22-SHDC_CK_Vi_sinh_TONG_HOP_2.pdf',
        'st': '/mnt/user-data/uploads/290b0d93-SHDC_CK_Sinh_thai_TONG_HOP.pdf',
    }
    os.makedirs('img', exist_ok=True)
    for k in sys.argv[1:]:
        it = extract(src[k], k, 'img')
        for x in it:
            if x[1] == 'line':
                l = x[2]; x[2].pop('words')
            elif x[1] == 'box':
                for l in x[2]: l.pop('words', None)
        pickle.dump(it, open(f'raw_{k}.pkl', 'wb'))
        print(k, len(it))
