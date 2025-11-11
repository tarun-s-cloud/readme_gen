from django.contrib import admin
from .models import GitHubUser,GitHubToken , UserProfile 
# Register your models here.
admin.site.register(GitHubUser)
admin.site.register(GitHubToken)
admin.site.register(UserProfile)