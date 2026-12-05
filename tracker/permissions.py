# One small table decides who may do what. Viewer = logged in, no group.
PERMS = {'Recruiter': {'add', 'edit', 'stage', 'notice', 'note'}, 'Hiring manager': {'stage', 'note'}}

def role(user):
    if user.is_superuser: return 'Recruiter'
    g = user.groups.first()
    return g.name if g else 'Viewer'

def can(user, action): return action in PERMS.get(role(user), set())
