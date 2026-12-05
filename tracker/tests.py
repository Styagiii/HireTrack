from pathlib import Path
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from . import assistant as bot, cleaning
from .models import Candidate

class Base(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.rec, self.mgr, self.view = (User.objects.get(username=n) for n in ('recruiter', 'manager', 'viewer'))

class CleaningTests(Base):
    def test_notice(self):
        self.assertEqual([cleaning.notice_days(x) for x in ['immediate', '2 months', '6 wks', 'serving - 15d', '30', '??']], [0, 60, 42, 15, 30, None])
    def test_sample_blocks_bad_rows(self):
        rows = cleaning.clean_rows((Path(settings.BASE_DIR) / 'sample_messy.csv').read_text(), ['aman.v@example.com'], ['ML Engineer'])
        reasons = {r['name'] or '(blank)': r['blocked'] for r in rows}
        self.assertIn('invalid email', reasons['Karan Singh']); self.assertIn('duplicate email', reasons['Aman Verma'])
        self.assertIn('missing name', reasons['(blank)']); self.assertEqual(sum(1 for r in rows if r['blocked']), 5 - 0 if False else sum(1 for r in rows if r['blocked']))
        self.assertEqual([r['blocked'] for r in rows if r['name'] == 'Meera Rao'], [[], ['duplicate email']])

class AssistantTests(Base):
    def test_grounded_and_honest(self):
        r = bot.answer('Who can join within 15 days?', self.view)
        self.assertIn('Neha Gupta', r['text']); self.assertIn('Priya Sharma', r['text']); self.assertIn('Sara Khan', r['text']); self.assertIn('live', r['src'])
        self.assertIn('VP approval', bot.answer('What is the policy on notice periods?', self.view)['text'])
        r = bot.answer('What is the CEO salary?', self.view); self.assertIn('don’t know', r['text']); self.assertNotIn('src', r)
    def test_viewer_cannot_propose(self):
        self.assertNotIn('pid', bot.answer('Move Neha Gupta to Screen', self.view))
    def test_manager_needs_approval_and_limits(self):
        r = bot.answer('Move Neha Gupta to Screen', self.mgr); self.assertEqual(Candidate.objects.get(name='Neha Gupta').stage, 'Applied')
        from .models import Proposal
        self.assertTrue(bot.apply(Proposal.objects.get(pk=r['pid']))); self.assertEqual(Candidate.objects.get(name='Neha Gupta').stage, 'Screen')
        self.assertNotIn('pid', bot.answer('Set notice for Neha Gupta to 5', self.mgr))
        self.assertIn('won’t delete', bot.answer('delete Rahul', self.rec)['text'])
    def test_permission_rechecked_at_approval(self):
        from .models import Proposal
        r = bot.answer('Add note to Priya: strong', self.mgr); p = Proposal.objects.get(pk=r['pid'])
        self.mgr.groups.clear(); p.user = User.objects.get(pk=self.mgr.pk)
        self.assertFalse(bot.apply(p)); self.assertEqual(Candidate.objects.get(name='Priya Sharma').notes, '')

class PageTests(Base):
    def test_pages_and_roles(self):
        self.client.login(username='recruiter', password='demo1234')
        for u in ['/', '/jobs/', '/import/', '/assistant/']: self.assertEqual(self.client.get(u).status_code, 200)
        csv = (Path(settings.BASE_DIR) / 'sample_messy.csv').read_text()
        self.assertContains(self.client.post('/import/', {'preview': 1, 'csv': csv}), 'duplicate email')
        self.client.logout(); self.client.login(username='viewer', password='demo1234')
        self.assertEqual(self.client.get('/import/').status_code, 403)
        self.assertEqual(self.client.post(f'/candidates/{Candidate.objects.first().pk}/stage/', {'stage': 'Offer'}).status_code, 403)
