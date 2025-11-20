from django.db import models
from django.contrib.auth.models import User
from cryptography.fernet import Fernet
from django.conf import settings
import datetime

fernet = Fernet(settings.ENCRYPTION_KEY.encode())
    
class OAuthProvider(models.Model):
    name = models.CharField(max_length=50, unique=True)  # e.g., 'github', 'gitlab', 'bitbucket'
    base_url = models.URLField(max_length=255)
    auth_url = models.URLField(max_length=255)
    token_url = models.URLField(max_length=255)
    user_api_url = models.URLField(max_length=255 , default='')
    api_base_url = models.URLField(max_length=255)

    def __str__(self):
        return self.name
    
class OAuthUser(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    provider = models.ForeignKey(OAuthProvider, on_delete=models.CASCADE)
    provider_user_id = models.CharField(max_length=100)  # GitHub ID or GitLab ID
    username = models.CharField(max_length=150)
    name = models.CharField(max_length=150, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    avatar_url = models.URLField(max_length=255, null=True, blank=True)
    profile_url = models.URLField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('provider', 'provider_user_id')

    def __str__(self):
        return f"{self.provider.name}: {self.username}"
    
class OAuthToken(models.Model):
    """
    Token storage. access_token stored encrypted in _access_token field,
    accessed via property .access_token (auto-decrypt/encrypt).
    """
    oauth_user = models.ForeignKey(OAuthUser, on_delete=models.CASCADE, related_name='tokens')
    _access_token = models.TextField(db_column='access_token', blank=True, null=True)
    refresh_token = models.TextField(null=True, blank=True)
    token_type = models.CharField(max_length=50, default="Bearer", null=True, blank=True)
    scope = models.CharField(max_length=255, null=True, blank=True)
    expires_in = models.IntegerField(null=True, blank=True)  # seconds
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Token for {self.oauth_user}"

    # property to transparently decrypt/encrypt the access token
    @property
    def access_token(self):
        if not self._access_token:
            return None
        try:
            return fernet.decrypt(self._access_token.encode()).decode()
        except Exception:
            return None

    @access_token.setter
    def access_token(self, raw_token: str):
        if raw_token is None:
            self._access_token = None
        else:
            self._access_token = fernet.encrypt(raw_token.encode()).decode()

    def save(self, *args, **kwargs):
        # if expires_in present and expires_at not set, compute expires_at
        if self.expires_in and not self.expires_at:
            self.expires_at = datetime.datetime.utcnow() + datetime.timedelta(seconds=self.expires_in)
        super().save(*args, **kwargs)