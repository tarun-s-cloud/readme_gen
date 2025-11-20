from django.urls import path
from . import views 

urlpatterns = [
    path('', views.home, name='home'),
    path('auth/<str:provider>/login/', views.oauth_login, name='oauth_login'),
    path('auth/<str:provider>/callback/', views.oauth_callback, name='oauth_callback'),
    path('logout/', views.logout_view, name='logout'),
]
