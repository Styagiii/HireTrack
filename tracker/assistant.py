"""Rule-based assistant: answers only from live DB rows or the policy text, cites sources, and
can only *propose* changes. Proposals are applied by apply() after explicit approval."""
import re
from .models import STAGES, AuditLog, Candidate, PolicyDoc, Proposal
from .permissions import can, role

PERM = {'stage': 'stage', 'notice': 'notice', 'note': 'note'}
STOP = set('what which does with that this from have about when your their there policy rules rule'.split())
CSRC = lambda: f'candidates table ({Candidate.objects.count()} rows, live)'

def find(name):
    n = name.lower().strip()
    return [c for c in Candidate.objects.all() if n and (n in c.name.lower() or c.name.lower() in n)]

def propose(user, kind, c, value, label, before):
    if not can(user, PERM[kind]):
        return {'text': f'I can’t do that: your role ({role(user)}) isn’t allowed to “{label}”. Nothing was changed.'}
    p = Proposal.objects.create(user=user, candidate=c, kind=kind, value=value, label=label, before=before)
    return {'text': 'I can make this change, but only if you approve it.', 'pid': p.id}

def apply(p):
    """Re-checks permission at approval time, validates the value, then writes and audits."""
    if not can(p.user, PERM[p.kind]): p.status = 'blocked'; p.save(); return False
    c = p.candidate
    if p.kind == 'stage' and p.value in STAGES: c.stage = p.value
    elif p.kind == 'notice' and p.value.isdigit(): c.notice_days = int(p.value)
    elif p.kind == 'note' and p.value.strip(): c.notes = (c.notes + ' | ' if c.notes else '') + p.value.strip()
    else: p.status = 'cancelled'; p.save(); return False
    c.save(); p.status = 'approved'; p.save()
    AuditLog.objects.create(user=p.user, msg=p.label, via='chat (approved)')
    return True

def policy_answer(q):
    d = PolicyDoc.objects.order_by('-id').first()
    if not d: return None
    ps = [p.strip() for p in re.split(r'\n\s*\n', d.text) if p.strip()]
    qt = [w for w in set(re.findall(r'[a-z]{4,}', q.lower())) if w not in STOP]
    best, bs = -1, 0
    for i, p in enumerate(ps):
        s = sum(1 for w in qt if w[:max(4, len(w) - 2)] in p.lower())
        if s > bs: best, bs = i, s
    if bs >= 1 and (bs >= 2 or len(qt) <= 2):
        return {'text': f'According to the policy: “{ps[best]}”', 'src': f'policy “{d.name}” ¶{best + 1}'}

def answer(q, user):
    ql = q.lower(); m = None
    def one(name):
        cs = find(name)
        return cs[0] if len(cs) == 1 else {'text': 'That name matches several candidates; use the full name.' if cs else f'I couldn’t find “{name}”.', 'src': CSRC()}
    if m := re.match(r'\s*(?:move|advance|shift)\s+(.+?)\s+to\s+(\w+)', q, re.I):
        from .cleaning import stage_of
        st = stage_of(m.group(2))
        if not st: return {'text': f'“{m.group(2)}” isn’t a stage. Stages: {", ".join(STAGES)}.'}
        c = one(m.group(1))
        if isinstance(c, dict): return c
        if c.stage == st: return {'text': f'{c.name} is already in {st}.'}
        return propose(user, 'stage', c, st, f'Move {c.name} to {st}', c.stage)
    if m := re.search(r'(?:set|change|update)\s+(?:the\s+)?notice(?:\s+period)?\s+(?:of|for)\s+(.+?)\s+to\s+(\d+)', q, re.I):
        c = one(m.group(1))
        if isinstance(c, dict): return c
        return propose(user, 'notice', c, m.group(2), f'Set {c.name}’s notice to {m.group(2)} days',
                       'unknown' if c.notice_days is None else f'{c.notice_days} days')
    if m := re.search(r'add\s+(?:a\s+)?note\s+(?:to|for)\s+(.+?)\s*:\s*(.+)', q, re.I):
        c = one(m.group(1))
        if isinstance(c, dict): return c
        return propose(user, 'note', c, m.group(2), f'Add a note to {c.name}', c.notes or '(no notes)')
    if re.search(r'\b(delete|remove|erase|wipe)\b', ql):
        return {'text': 'I won’t delete records from chat. Chat can only move stages, set notice periods and add notes, each after your approval.'}
    if re.search(r'polic|rule|allowed|require|approv|retention|referral|bonus|round', ql):
        if p := policy_answer(q): return p
    active = Candidate.objects.exclude(stage__in=['Hired', 'Rejected'])
    if re.search(r'\b(who|which|anyone|list|show)\b', ql) and re.search(r'join|notice|available|soon|immediate|asap', ql):
        lim = 0 if re.search('immediate|asap', ql) else 30
        if n := re.search(r'(\d+)\s*(day|week|month)', ql): lim = int(n.group(1)) * {'day': 1, 'week': 7, 'month': 30}[n.group(2)]
        ok = active.filter(notice_days__lte=lim).order_by('notice_days'); unk = active.filter(notice_days__isnull=True)
        t = (f'{ok.count()} active candidate(s) can join within {lim} days: ' + ', '.join(f'{c.name} ({c.notice_days}d, {c.stage})' for c in ok) + '.') if ok else f'No active candidate is known to join within {lim} days.'
        if unk: t += f' Notice period is unknown for {", ".join(c.name for c in unk)}, so I can’t say.'
        return {'text': t, 'src': CSRC()}
    if re.search(r'how many|count|number of', ql):
        qs = Candidate.objects.all()
        for j in {c.job for c in qs if c.job}:
            if j.title.lower() in ql: qs = qs.filter(job=j)
        return {'text': f'{qs.count()} candidates. ' + ' · '.join(f'{s} {qs.filter(stage=s).count()}' for s in STAGES), 'src': CSRC()}
    sg = next((s for s in STAGES if re.search(rf'\b{s.lower()}\b', ql)), None)
    if sg and re.search(r'\b(who|which|list|show)\b', ql):
        cs = Candidate.objects.filter(stage=sg)
        return {'text': f'In {sg}: ' + ', '.join(f'{c.name} ({c.job or "no role"})' for c in cs) if cs else f'Nobody is in {sg}.', 'src': CSRC()}
    named = [c for c in Candidate.objects.all() if re.search(rf'\b{re.escape(c.name.split()[0].lower())}\b', ql)]
    if named and 'polic' not in ql:
        return {'text': '\n'.join(f'{c.name}: {c.job or "no role"}, {c.stage}, notice {"unknown" if c.notice_days is None else str(c.notice_days) + "d"}, notes: {c.notes or "none"}.' for c in named), 'src': CSRC()}
    if p := policy_answer(q): return p
    return {'text': 'I don’t know. That isn’t in the candidate data or the policy document, and I won’t guess. I can answer who can join within N days, counts by stage or role, who is in a stage, details on a named candidate, and policy questions; I can also propose stage moves, notice updates and notes.'}
