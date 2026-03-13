from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth.models import User
from django.db import IntegrityError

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
        return render(request, "auth/register.html")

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
