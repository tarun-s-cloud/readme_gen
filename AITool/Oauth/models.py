from django.db import models
from django.contrib.auth.models import User
from cryptography.fernet import Fernet
from django.conf import settings

fernet = Fernet(settings.ENCRYPTION_KEY.encode())

class UserProfile(models.Model):
  user = models.OneToOneField(User, on_delete=models.CASCADE)
  Github_username = models.CharField(max_length=200, null=True, blank=True)
  Github_token = models.TextField(max_length=400, null=True , blank=True)
  Profile_image = models.URLField(max_length=300, null=True, blank=True)
  bio = models.TextField(null=True, blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
        return f"{self.user.username}'s Profile"
  
class GitHubUser(models.Model):
  user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='github_accounts')
  github_id = models.BigIntegerField(unique=True)
  login = models.CharField(max_length=200)
  name = models.CharField(max_length=200, blank=True, null=True)
  email = models.EmailField(null=True, blank=True)
  avatar_url = models.URLField(max_length=250 , null=True , blank=True)
  profile_url = models.URLField(max_length=250 , null=True , blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
        return f"{self.login} (GitHub)"

class GitHubToken(models.Model):
    github_user = models.ForeignKey(GitHubUser, on_delete=models.CASCADE, related_name='tokens')
    _access_token = models.TextField(db_column='access_token')
    scope = models.CharField(max_length=255, null=True, blank=True)
    token_type = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    @property
    def access_token(self):
        return fernet.decrypt(self._access_token.encode()).decode()
    
    @access_token.setter
    def access_token(self, value):
        self._access_token = fernet.encrypt(value.encode()).decode()

    def __str__(self):
        return f"Token for {self.github_user.login}"