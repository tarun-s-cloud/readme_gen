from django.contrib.auth.models import User
from django.conf import settings
from .models import OAuthProvider, OAuthUser, OAuthToken

def get_provider_config(provider_name):
    cfg = settings.OAUTH_PROVIDERS.get(provider_name)
    if not cfg:
        raise ValueError("Provider not configured")
    return cfg

def save_oauth_user_and_token(provider_name, user_info, token_data):
    """
    provider_name: 'github' or 'gitlab' (must be present in settings.OAUTH_PROVIDERS)
    user_info: dict with provider user fields (id, username/login, name, email, avatar_url, profile link)
    token_data: dict containing at least access_token, refresh_token, expires_in, scope, token_type
    """
    provider_cfg = get_provider_config(provider_name)

    # ensure OAuthProvider instance exists
    provider_obj, _ = OAuthProvider.objects.get_or_create(
        name=provider_name,
        defaults={
            "auth_url": provider_cfg["auth_url"],
            "token_url": provider_cfg["token_url"],
            "user_api_url": provider_cfg["user_api_url"]
        }
    )

    # map common keys: providers differ: GitHub uses 'login' and 'id', GitLab uses 'username' etc.
    provider_user_id = str(user_info.get('id') or user_info.get('sub') or user_info.get('uid'))
    username = user_info.get('login') or user_info.get('username') or user_info.get('name') or f"user_{provider_user_id}"
    name = user_info.get('name')
    email = user_info.get('email')
    avatar_url = user_info.get('avatar_url') or user_info.get('avatar_url') or user_info.get('avatar')
    profile_url = user_info.get('html_url') or user_info.get('web_url') or user_info.get('profile_url')

    # create / get Django User
    django_user, _ = User.objects.get_or_create(
        username=f"{provider_name}_{username}",
        defaults={'email': email or ''}
    )

    oauth_user, _ = OAuthUser.objects.update_or_create(
        provider=provider_obj,
        provider_user_id=provider_user_id,
        defaults={
            'user': django_user,
            'username': username,
            'name': name,
            'email': email,
            'avatar_url': avatar_url,
            'profile_url': profile_url
        }
    )

    # store token (encrypted automatically)
    token_defaults = {
        'refresh_token': token_data.get('refresh_token'),
        'token_type': token_data.get('token_type'),
        'scope': token_data.get('scope'),
        'expires_in': token_data.get('expires_in'),
    }

    obj, created = OAuthToken.objects.update_or_create(
        oauth_user=oauth_user,
        defaults=token_defaults
    )
    # set access token via property (will encrypt)
    obj.access_token = token_data.get('access_token')
    obj.save()

    return oauth_user, obj
