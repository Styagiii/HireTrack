from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from tracker.models import Candidate, Job, PolicyDoc

POLICY = """Notice period. Candidates with a notice period above 60 days need VP approval before an offer is extended. Notice buy-out is not offered below senior level.

Interview process. Every candidate needs at least two interview rounds before an offer. Hiring managers can update stages and notes but not contact details.

Data retention. Rejected candidates’ personal data is deleted after 180 days unless they consent to stay in the talent pool.

Referrals. Employee referrals earn a bonus once the hire completes 90 days."""

class Command(BaseCommand):
    help = 'Create demo users (password demo1234), jobs, candidates and a policy document.'
    def handle(self, *a, **k):
        for name, grp in [('recruiter', 'Recruiter'), ('manager', 'Hiring manager'), ('viewer', None)]:
            u, _ = User.objects.get_or_create(username=name); u.set_password('demo1234'); u.save()
            if grp: u.groups.add(Group.objects.get_or_create(name=grp)[0])
        ml, be = [Job.objects.get_or_create(title=t, defaults={'openings': n})[0] for t, n in [('ML Engineer', 2), ('Backend Engineer', 1)]]
        for n, e, j, s, nd in [('Priya Sharma', 'priya@example.com', ml, 'Interview', 15), ('Aman Verma', 'aman.v@example.com', be, 'Screen', 60),
                               ('Neha Gupta', 'neha@example.com', ml, 'Applied', 0), ('Rahul Mehta', 'rahul@example.com', be, 'Offer', 90),
                               ('Sara Khan', 'sara@example.com', ml, 'Screen', None)]:
            Candidate.objects.get_or_create(email=e, defaults=dict(name=n, job=j, stage=s, notice_days=nd))
        if not PolicyDoc.objects.exists(): PolicyDoc.objects.create(name='hiring_policy.txt', text=POLICY)
        self.stdout.write('Seeded. Log in as recruiter / manager / viewer (demo1234).')
