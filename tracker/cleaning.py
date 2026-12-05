"""Deliberate CSV cleaning: every fix is a visible rule, every rejection has a reason."""
import csv, io, re

def title(s): return re.sub(r'\b[a-z]', lambda m: m.group().upper(), re.sub(r'\s+', ' ', (s or '').strip()).lower())

def stage_of(s):
    s = (s or '').lower()
    for rx, st in [('appl|new', 'Applied'), ('screen', 'Screen'), ('interview', 'Interview'), ('offer', 'Offer'),
                   ('hire|join', 'Hired'), ('reject|declin', 'Rejected')]:
        if re.search(rx, s): return st

def notice_days(s):
    s = (s or '').lower().strip()
    if not s: return None
    if re.search('immediate|asap|now|none', s): return 0
    for rx, k in [(r'(\d+)\s*(month|mon|mo)s?\b', 30), (r'(\d+)\s*(week|wk|w)', 7), (r'(\d+)\s*(day|d)s?\b', 1)]:
        m = re.search(rx, s)
        if m: return int(m.group(1)) * k
    return int(s) if s.isdigit() else None

def clean_rows(text, existing=(), jobs=()):
    R = [r for r in csv.reader(io.StringIO(text)) if any(x.strip() for x in r)]
    if len(R) < 2: return []
    H = [h.lower().strip() for h in R[0]]
    col = lambda rx: next((i for i, h in enumerate(H) if re.search(rx, h)), -1)
    ix = {'n': col('name'), 'e': col('mail'), 'p': col('phone|mobile'), 'r': col('role|position|job'),
          's': col('stage|status'), 't': col('notice'), 'x': col('exp')}
    seen, known, out = {e.lower() for e in existing}, {j.lower() for j in jobs}, []
    for i, r in enumerate(R[1:]):
        g = lambda k: (r[ix[k]] if 0 <= ix[k] < len(r) else '')
        issues, blocked = [], []
        name = title(g('n'))
        if not name: blocked.append('missing name')
        elif name != g('n'): issues.append('name tidied')
        email = g('e').strip().lower()
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[a-z]{2,}', email): blocked.append('invalid email')
        elif email in seen: blocked.append('duplicate email')
        else: seen.add(email)
        d = re.sub(r'\D', '', g('p'))
        if len(d) > 10: d = re.sub(r'^(91|0)+', '', d)
        if len(d) == 10: phone = f'+91 {d[:5]} {d[5:]}'
        else:
            phone = ''
            if g('p').strip(): issues.append('bad phone dropped')
        st = stage_of(g('s'))
        if not st: issues.append('stage unknown → Applied'); st = 'Applied'
        elif st.lower() != g('s').strip().lower(): issues.append(f'stage → {st}')
        nd = notice_days(g('t'))
        if g('t').strip():
            if nd is None: issues.append('notice unreadable → unknown')
            elif str(nd) != g('t').strip(): issues.append(f'notice → {nd}d')
        role = title(g('r'))
        if role and role.lower() not in known: issues.append(f'new role “{role}”')
        try: exp = float(g('x'))
        except ValueError: exp = None
        out.append(dict(i=i, orig=' | '.join(g(k) for k in 'nets'), name=name, email=email, phone=phone, role=role,
                        stage=st, notice=nd, experience=exp, issues=issues, blocked=blocked))
    return out
