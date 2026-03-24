from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError
from rest_framework_simplejwt.tokens import RefreshToken
from django.core import signing
import json
import requests
import secrets

from core.authentication import EmailTokenObtainPairSerializer
from core.jwt_auth import get_user_from_access_cookie


def login_page(request):

    if request.method == "GET":
        if get_user_from_access_cookie(request):
            return redirect("/dashboard/")
        return render(request, "auth/login.html")

    email = request.POST.get("email")
    password = request.POST.get("password")

    serializer = EmailTokenObtainPairSerializer(
        data={"email": email, "password": password}
    )

    if not serializer.is_valid():
        return HttpResponse(
            "<div class='error'>Invalid credentials</div>",
            status=401,
        )

    tokens = serializer.validated_data
    access = tokens["access"]
    refresh = tokens["refresh"]

    resp = HttpResponse("")
    resp["HX-Redirect"] = "/dashboard/"

    resp.set_cookie(
        "access_token",
        access,
        httponly=True,
        samesite="Lax",
    )
    resp.set_cookie(
        "refresh_token",
        refresh,
        httponly=True,
        samesite="Lax",
    )

    return resp


def logout(request):
    resp = redirect("/login/")
    resp.delete_cookie("access_token")
    resp.delete_cookie("refresh_token")
    return resp


def register_page(request):
    if request.method == "GET":
        if get_user_from_access_cookie(request):
            return redirect("/dashboard/")
        return render(
            request,
            "auth/register.html",
            {"google_client_id": settings.GOOGLE_CLIENT_ID},
        )

    email = (request.POST.get("email") or "").strip()
    password = request.POST.get("password") or ""
    confirm = request.POST.get("confirm_password") or ""

    if not email or not password:
        return HttpResponse(
            "<div class='error'>Email and password are required.</div>",
            status=400,
        )

    if password != confirm:
        return HttpResponse(
            "<div class='error'>Passwords do not match.</div>",
            status=400,
        )

    if User.objects.filter(email__iexact=email).exists():
        return HttpResponse(
            "<div class='error'>Email is already registered.</div>",
            status=400,
        )

    try:
        user = User.objects.create_user(
            username=email.lower(),
            email=email,
            password=password,
        )
    except IntegrityError:
        return HttpResponse(
            "<div class='error'>User already exists.</div>",
            status=400,
        )

    serializer = EmailTokenObtainPairSerializer(
        data={"email": email, "password": password}
    )

    if not serializer.is_valid():
        user.delete()
        return HttpResponse(
            "<div class='error'>Registration failed.</div>",
            status=400,
        )

    tokens = serializer.validated_data
    access = tokens["access"]
    refresh = tokens["refresh"]

    resp = HttpResponse("")
    resp["HX-Redirect"] = "/dashboard/"

    resp.set_cookie(
        "access_token",
        access,
        httponly=True,
        samesite="Lax",
    )
    resp.set_cookie(
        "refresh_token",
        refresh,
        httponly=True,
        samesite="Lax",
    )

    return resp


def google_register(request):
    if request.method != "POST":
        return HttpResponse(status=405)

    data = {}
    content_type = request.headers.get("Content-Type", "")
    if content_type.startswith("application/json"):
        try:
            data = json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return HttpResponse(
                "<div class='error'>Invalid request body.</div>",
                status=400,
            )
    else:
        data = request.POST

    credential = (data.get("credential") or "").strip()
    if not credential:
        return HttpResponse(
            "<div class='error'>Missing Google credential.</div>",
            status=400,
        )

    try:
        token_resp = requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": credential},
            timeout=8,
        )
    except requests.RequestException:
        return HttpResponse(
            "<div class='error'>Google verification failed.</div>",
            status=502,
        )

    if token_resp.status_code != 200:
        return HttpResponse(
            "<div class='error'>Invalid Google token.</div>",
            status=401,
        )

    payload = token_resp.json()
    aud = payload.get("aud")
    if aud != settings.GOOGLE_CLIENT_ID:
        return HttpResponse(
            "<div class='error'>Invalid Google client.</div>",
            status=401,
        )

    if str(payload.get("email_verified", "")).lower() != "true":
        return HttpResponse(
            "<div class='error'>Google email not verified.</div>",
            status=401,
        )

    email = (payload.get("email") or "").strip()
    if not email:
        return HttpResponse(
            "<div class='error'>Google account has no email.</div>",
            status=400,
        )

    user = User.objects.filter(email__iexact=email).first()
    if not user:
        user = User(
            username=email.lower(),
            email=email,
            first_name=(payload.get("given_name") or "").strip(),
            last_name=(payload.get("family_name") or "").strip(),
        )
        if not user.first_name and payload.get("name"):
            name_parts = payload["name"].split()
            user.first_name = name_parts[0]
            if len(name_parts) > 1:
                user.last_name = " ".join(name_parts[1:])
        user.set_unusable_password()
        user.save()

    if not user.is_active:
        return HttpResponse(
            "<div class='error'>User is inactive.</div>",
            status=403,
        )

    refresh = RefreshToken.for_user(user)
    access = str(refresh.access_token)

    resp = HttpResponse("")
    resp.set_cookie(
        "access_token",
        access,
        httponly=True,
        samesite="Lax",
    )
    resp.set_cookie(
        "refresh_token",
        str(refresh),
        httponly=True,
        samesite="Lax",
    )
    return resp


def google_oauth_start(request):
    if not settings.GOOGLE_CLIENT_ID:
        return HttpResponse(
            "<div class='error'>Google client not configured. Set GOOGLE_CLIENT_ID.</div>",
            status=400,
        )
    if not settings.GOOGLE_CLIENT_SECRET:
        return HttpResponse(
            "<div class='error'>Google client secret missing. Set GOOGLE_CLIENT_SECRET.</div>",
            status=400,
        )

    state = secrets.token_urlsafe(24)
    request.session["google_oauth_state"] = state

    redirect_uri = settings.GOOGLE_REDIRECT_URI or request.build_absolute_uri(
        "/auth/google/callback/"
    )
    request.session["google_oauth_redirect_uri"] = redirect_uri

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }

    auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    resp = redirect(f"{auth_url}?{requests.compat.urlencode(params)}")
    signed_state = signing.dumps(state, salt="google-oauth-state")
    resp.set_cookie(
        "google_oauth_state",
        signed_state,
        httponly=True,
        samesite="Lax",
    )
    return resp


def google_oauth_callback(request):
    code = (request.GET.get("code") or "").strip()
    state = (request.GET.get("state") or "").strip()
    saved_state = request.session.pop("google_oauth_state", "")
    cookie_state = request.COOKIES.get("google_oauth_state", "")
    if cookie_state:
        try:
            cookie_state = signing.loads(
                cookie_state,
                salt="google-oauth-state",
                max_age=600,
            )
        except signing.BadSignature:
            cookie_state = ""

    if not code or not state or state not in (saved_state, cookie_state):
        return HttpResponse(
            "<div class='error'>Invalid OAuth state.</div>",
            status=400,
        )

    if not settings.GOOGLE_CLIENT_SECRET:
        return HttpResponse(
            "<div class='error'>Google client secret missing. Set GOOGLE_CLIENT_SECRET.</div>",
            status=400,
        )

    redirect_uri = request.session.pop("google_oauth_redirect_uri", "")
    if not redirect_uri:
        redirect_uri = settings.GOOGLE_REDIRECT_URI or request.build_absolute_uri(
            "/auth/google/callback/"
        )

    token_data = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }

    try:
        token_resp = requests.post(
            "https://oauth2.googleapis.com/token",
            data=token_data,
            timeout=8,
        )
    except requests.RequestException:
        return HttpResponse(
            "<div class='error'>Google token exchange failed.</div>",
            status=502,
        )

    if token_resp.status_code != 200:
        return HttpResponse(
            "<div class='error'>Google token exchange failed.</div>",
            status=401,
        )

    token_payload = token_resp.json()
    id_token = token_payload.get("id_token")
    if not id_token:
        return HttpResponse(
            "<div class='error'>No ID token returned.</div>",
            status=401,
        )

    try:
        verify_resp = requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
            timeout=8,
        )
    except requests.RequestException:
        return HttpResponse(
            "<div class='error'>Google verification failed.</div>",
            status=502,
        )

    if verify_resp.status_code != 200:
        return HttpResponse(
            "<div class='error'>Invalid Google token.</div>",
            status=401,
        )

    payload = verify_resp.json()
    aud = payload.get("aud")
    if aud != settings.GOOGLE_CLIENT_ID:
        return HttpResponse(
            "<div class='error'>Invalid Google client.</div>",
            status=401,
        )

    if str(payload.get("email_verified", "")).lower() != "true":
        return HttpResponse(
            "<div class='error'>Google email not verified.</div>",
            status=401,
        )

    email = (payload.get("email") or "").strip()
    if not email:
        return HttpResponse(
            "<div class='error'>Google account has no email.</div>",
            status=400,
        )

    user = User.objects.filter(email__iexact=email).first()
    if not user:
        user = User(
            username=email.lower(),
            email=email,
            first_name=(payload.get("given_name") or "").strip(),
            last_name=(payload.get("family_name") or "").strip(),
        )
        if not user.first_name and payload.get("name"):
            name_parts = payload["name"].split()
            user.first_name = name_parts[0]
            if len(name_parts) > 1:
                user.last_name = " ".join(name_parts[1:])
        user.set_unusable_password()
        user.save()

    if not user.is_active:
        return HttpResponse(
            "<div class='error'>User is inactive.</div>",
            status=403,
        )

    refresh = RefreshToken.for_user(user)
    access = str(refresh.access_token)

    resp = redirect("/dashboard/")
    resp.delete_cookie("google_oauth_state")
    resp.set_cookie(
        "access_token",
        access,
        httponly=True,
        samesite="Lax",
    )
    resp.set_cookie(
        "refresh_token",
        str(refresh),
        httponly=True,
        samesite="Lax",
    )
    return resp
