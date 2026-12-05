from django.urls import path
from . import views as V
urlpatterns = [
    path('', V.candidates, name='candidates'),
    path('candidates/new/', V.CandidateCreate.as_view(), name='c_new'),
    path('candidates/<int:pk>/edit/', V.CandidateUpdate.as_view(), name='c_edit'),
    path('candidates/<int:pk>/stage/', V.move_stage, name='c_stage'),
    path('candidates/<int:pk>/delete/', V.delete_candidate, name='c_del'),
    path('jobs/', V.jobs, name='jobs'),
    path('import/', V.import_csv, name='import'),
    path('assistant/', V.assistant, name='assistant'),
    path('assistant/proposal/<int:pk>/<str:decision>/', V.decide, name='decide'),
]
