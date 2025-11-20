from django.shortcuts import render , redirect
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from .models import OAuthProvider ,  OAuthToken, OAuthUser
import requests
from django.http import JsonResponse , HttpResponseBadRequest
from .utils import get_provider_config, save_oauth_user_and_token
# Create your views here.
def home(request):
    user = request.session.get('user')
    repos = request.session.get('repos', [])
    return render(request, 'home.html', {'user': user, 'repos': repos})

def oauth_login(request, provider):
    try:
        cfg = get_provider_config(provider)
    except ValueError:
        return JsonResponse({"error": "Unknown provider"}, status=400)

    redirect_uri = request.build_absolute_uri(f"http://127.0.0.1:8000/v1/auth/{provider}/callback/")

    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": cfg.get("scope", "")
    }

    # build auth url
    qs = "&".join([f"{k}={requests.utils.quote(v)}" for k, v in params.items() if v is not None])
    auth_url = f"{cfg['auth_url']}?{qs}"
    return redirect(auth_url)

def oauth_callback(request, provider):
    try:
        cfg = get_provider_config(provider)
    except ValueError:
        return JsonResponse({"error": "Unknown provider"}, status=400)

    code = request.GET.get("code")
    if not code:
        return HttpResponseBadRequest("Missing code")

    redirect_uri = request.build_absolute_uri(f"http://127.0.0.1:8000/v1/auth/{provider}/callback/")

    # Exchange code for token
    # GitHub expects client_id, client_secret, code. GitLab expects grant_type too.
    token_payload = {
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "code": code,
        "redirect_uri": redirect_uri,
    }
    # include grant_type for providers that need it (safe to include for GitHub too)
    token_payload.setdefault("grant_type", "authorization_code")

    headers = {"Accept": "application/json"}
    token_resp = requests.post(cfg["token_url"], data=token_payload, headers=headers)
    if token_resp.status_code >= 400:
        return JsonResponse({"error": "Token exchange failed", "details": token_resp.text}, status=token_resp.status_code)

    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        return JsonResponse({"error": "No access_token returned", "details": token_data}, status=400)

    # fetch user info
    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
    user_resp = requests.get(cfg["user_api_url"], headers=headers)
    if user_resp.status_code >= 400:
        return JsonResponse({"error": "Failed fetching user info", "details": user_resp.text}, status=user_resp.status_code)
    user_info = user_resp.json()

    # Save to DB (generic helper)
    oauth_user, oauth_token = save_oauth_user_and_token(provider, user_info, token_data)

    # return JSON with basic info (safe, do not expose raw token in production)
    return JsonResponse({
        "status": "success",
        "provider": provider,
        "user": {
            "username": oauth_user.username,
            "name": oauth_user.name,
            "email": oauth_user.email,
            "avatar_url": oauth_user.avatar_url,
            "profile_url": oauth_user.profile_url,
        },
        "token": {
            "scope": oauth_token.scope,
            "token_type": oauth_token.token_type,
            "expires_at": oauth_token.expires_at.isoformat() if oauth_token.expires_at else None
        }
    }, status=200)

def logout_view(request):
    request.session.flush()
    return JsonResponse({"status": "success", "message": "Logged out successfully"})