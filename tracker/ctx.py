from .permissions import can, role
def access(request):
    u = request.user
    if not u.is_authenticated: return {}
    return {'role': role(u), 'can_add': can(u, 'add'), 'can_edit': can(u, 'edit'), 'can_stage': can(u, 'stage')}
