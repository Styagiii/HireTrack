from django.urls import path, include
from django.contrib.auth import views as v
urlpatterns = [path('login/', v.LoginView.as_view(template_name='login.html'), name='login'),
               path('logout/', v.LogoutView.as_view(), name='logout'), path('', include('tracker.urls'))]
