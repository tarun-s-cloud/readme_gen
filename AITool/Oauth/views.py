from django.shortcuts import render , redirect
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from .models import GitHubUser, GitHubToken
import requests
from django.http import JsonResponse
# Create your views here.
def home(request):
    user = request.session.get('user')
    repos = request.session.get('repos', [])
    return render(request, 'home.html', {'user': user, 'repos': repos})

def Singing_With_GITHUB(request):
    github_auth_url = "https://github.com/login/oauth/authorize"
    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "scope": "repo read:user user:email",  # Updated scope to include private repos
        "redirect_uri": "http://127.0.0.1:8000/v1/auth/github/callback/"
    }
    auth_url = f"{github_auth_url}?{'&'.join(f'{key}={value}' for key, value in params.items())}"
    return redirect(auth_url)

def github_callback(request):
    code = request.GET.get('code')
    if not code:
       return JsonResponse({"status": "error", "message": "GitHub authorization failed - no code received"}, status=400)
    
    # Exchange code for access token
    token_url = "https://github.com/login/oauth/access_token"
    try:
        response = requests.post(token_url, data={
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "code": code
        }, headers={"Accept": "application/json"})
        response.raise_for_status()
        
        token_data = response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            messages.error(request, "Failed to obtain access token")
            return redirect('home')
        
        # Get user info with error handling
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github.v3+json"
        }
        user_response = requests.get('https://api.github.com/user', headers=headers)
        user_response.raise_for_status()
        user_data = user_response.json()
        
        email = user_data.get('email')
        if not email:
            email_response = requests.get('https://api.github.com/user/emails', headers=headers)
            if email_response.status_code == 200:
                emails = email_response.json()
                primary_email = next((e['email'] for e in emails if e.get('primary')), None)
                email = primary_email or None

        # ✅ Step 1: Create or get Django User
        django_user, created = User.objects.get_or_create(
            username=user_data['login'],
            defaults={'email': email or '', 'first_name': user_data.get('name') or ''}
        )

        # ✅ Step 2: Create or update GitHubUser
        github_user, created = GitHubUser.objects.update_or_create(
            github_id=user_data['id'],
            defaults={
                'user': django_user,
                'login': user_data['login'],
                'name': user_data.get('name'),
                'email': email,
                'avatar_url': user_data.get('avatar_url'),
                'profile_url': user_data.get('html_url')
            }
        )

        # ✅ Step 3: Store encrypted GitHubToken
        GitHubToken.objects.update_or_create(
            github_user=github_user,
            defaults={
                'access_token': access_token,
                'scope': token_data.get('scope', ''),
                'token_type': token_data.get('token_type', 'bearer')
            }
        )
        
        
        # Fetch repositories with pagination
        repos = []
        repos_url = "https://api.github.com/user/repos"
        params = {
            "visibility": "all",  # Include both public and private
            "sort": "updated",
            "per_page": 100,
            "affiliation": "owner,collaborator,organization_member",  # Include all accessible repos
            "page": 1
        }
        
        while True:
            repos_response = requests.get(repos_url, headers=headers, params=params)
            repos_response.raise_for_status()
            page_repos = repos_response.json()
            
            if not page_repos:
                break
                
            repos.extend(page_repos)
            params['page'] += 1
            
    #         # Check for rate limiting
            if repos_response.headers.get('X-RateLimit-Remaining') == '0':
                messages.warning(request, "GitHub API rate limit reached")
                break

        response_data = {
            "status": "success",
            "message": f"Welcome {user_data.get('login')}!",
            "user": {
                "login": user_data.get("login"),
                "name": user_data.get("name"),
                "email": email,
                "avatar_url": user_data.get("avatar_url"),
                "profile_url": user_data.get("html_url"),
            },
            "repositories": [
                {
                    "name": repo["name"],
                    "url": repo["html_url"],
                    "private": repo["private"],
                    "language": repo.get("language"),
                    "updated_at": repo["updated_at"],
                }
                for repo in repos
            ]
        }
        return JsonResponse(response_data)
    
    except requests.exceptions.RequestException as e:
        return JsonResponse({"status": "error", "message": f"GitHub API error: {str(e)}"}, status=500)

def logout_view(request):
    request.session.flush()
    return JsonResponse({"status": "success", "message": "Logged out successfully"})