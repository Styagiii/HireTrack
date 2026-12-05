from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.forms import ModelForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, UpdateView
from . import assistant as bot, cleaning
from .models import STAGES, AuditLog, Candidate, Job, PolicyDoc, Proposal
from .permissions import can

def need(user, action):
    if not can(user, action): raise PermissionDenied
def log(user, msg, via='ui'): AuditLog.objects.create(user=user, msg=msg, via=via)

class CandForm(ModelForm):
    class Meta: model = Candidate; fields = ['name', 'email', 'phone', 'job', 'notice_days', 'experience', 'notes']
    def clean_email(self): return self.cleaned_data['email'].strip().lower()

class Need(LoginRequiredMixin, UserPassesTestMixin):
    perm = 'edit'
    def test_func(self): return can(self.request.user, self.perm)

class CandidateCreate(Need, CreateView):
    model, form_class, template_name, success_url, perm = Candidate, CandForm, 'form.html', '/', 'add'
    def form_valid(self, f):
        r = super().form_valid(f); log(self.request.user, f'Added {self.object.name}'); return r

class CandidateUpdate(Need, UpdateView):
    model, form_class, template_name, success_url, perm = Candidate, CandForm, 'form.html', '/', 'edit'
    def form_valid(self, f):
        r = super().form_valid(f); log(self.request.user, f'Edited {self.object.name}'); return r

@login_required
def candidates(request):
    qs = Candidate.objects.select_related('job')
    q, st, j = (request.GET.get(k, '') for k in ('q', 'stage', 'job'))
    if q: qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(notes__icontains=q))
    if st: qs = qs.filter(stage=st)
    if j.isdigit(): qs = qs.filter(job_id=j)
    return render(request, 'candidates.html', {'cands': qs, 'q': q, 'stage': st, 'job': j, 'stages': STAGES, 'jobs': Job.objects.all()})

@login_required
@require_POST
def move_stage(request, pk):
    need(request.user, 'stage')
    c, s = get_object_or_404(Candidate, pk=pk), request.POST.get('stage')
    if s in STAGES and s != c.stage:
        log(request.user, f'Moved {c.name}: {c.stage} → {s}'); c.stage = s; c.save()
    return redirect('candidates')

@login_required
@require_POST
def delete_candidate(request, pk):
    need(request.user, 'edit')
    c = get_object_or_404(Candidate, pk=pk); log(request.user, f'Deleted {c.name}'); c.delete()
    return redirect('candidates')

@login_required
def jobs(request):
    if request.method == 'POST':
        need(request.user, 'add')
        t = cleaning.title(request.POST.get('title', ''))
        n = int(request.POST['openings']) if request.POST.get('openings', '').isdigit() else 0
        if t and n > 0:
            Job.objects.get_or_create(title=t, defaults={'openings': n}); log(request.user, f'Added job {t}')
        else: messages.error(request, 'Give a title and a positive number of openings.')
        return redirect('jobs')
    return render(request, 'jobs.html', {'jobs': Job.objects.annotate(n=Count('candidate'))})

@login_required
def import_csv(request):
    need(request.user, 'add'); ctx = {}
    if request.method == 'POST':
        if 'preview' in request.POST:
            f = request.FILES.get('file')
            text = f.read().decode('utf-8-sig', 'replace') if f else request.POST.get('csv', '')
            rows = cleaning.clean_rows(text, Candidate.objects.values_list('email', flat=True), Job.objects.values_list('title', flat=True))
            request.session['imp'] = rows; ctx['rows'] = rows
            ctx['n_blocked'] = sum(1 for r in rows if r['blocked'])
        else:
            rows, pick, n = request.session.pop('imp', []), set(request.POST.getlist('pick')), 0
            for r in rows:
                if str(r['i']) in pick and not r['blocked']:
                    job = Job.objects.get_or_create(title=r['role'])[0] if r['role'] else None
                    _, made = Candidate.objects.get_or_create(email=r['email'], defaults=dict(
                        name=r['name'], phone=r['phone'], job=job, stage=r['stage'], notice_days=r['notice'],
                        experience=r['experience'], notes='Imported from CSV'))
                    n += made
            log(request.user, f'Imported {n} cleaned candidates'); messages.success(request, f'Imported {n} candidates.')
            return redirect('candidates')
    return render(request, 'import.html', ctx)

@login_required
def assistant(request):
    chat = request.session.setdefault('chat', [])
    if request.method == 'POST':
        if request.FILES.get('file'):
            need(request.user, 'edit'); f = request.FILES['file']
            PolicyDoc.objects.create(name=f.name, text=f.read().decode('utf-8-sig', 'replace'))
        elif request.POST.get('q', '').strip():
            q = request.POST['q'].strip()
            chat += [{'u': True, 'text': q}, bot.answer(q, request.user)]
            request.session['chat'] = chat[-30:]
        return redirect('assistant')
    items = [{**m, 'p': Proposal.objects.filter(pk=m['pid'], user=request.user).first() if m.get('pid') else None} for m in chat]
    return render(request, 'assistant.html', {'items': items, 'policy': PolicyDoc.objects.order_by('-id').first(), 'audit': AuditLog.objects.all()[:15]})

@login_required
@require_POST
def decide(request, pk, decision):
    p = get_object_or_404(Proposal, pk=pk, user=request.user, status='pending')
    if decision == 'approve':
        ok = bot.apply(p)
        (messages.success if ok else messages.error)(request, 'Applied.' if ok else 'Not applied: you no longer have permission or the value was invalid.')
    else: p.status = 'cancelled'; p.save()
    return redirect('assistant')
