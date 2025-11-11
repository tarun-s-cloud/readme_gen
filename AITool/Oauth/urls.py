from django.urls import path
from . import views 

urlpatterns = [
    path('', views.home, name='home'),
    path('auth/github/login/', views.Singing_With_GITHUB, name='github_login'),
    path('auth/github/callback/', views.github_callback, name='github_callback'),
    path('logout/', views.logout_view, name='logout'),
]
