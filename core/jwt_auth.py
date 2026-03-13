from functools import wraps

from django.shortcuts import redirect
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from asgiref.sync import sync_to_async


def get_user_from_access_cookie(request):
    token = request.COOKIES.get("access_token")
    if not token:
        return None

    jwt_auth = JWTAuthentication()

    try:
        validated = jwt_auth.get_validated_token(token)
        return jwt_auth.get_user(validated)
    except (InvalidToken, TokenError):
        return None


async def get_user_from_access_cookie_async(request):
    return await sync_to_async(get_user_from_access_cookie)(request)


def jwt_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = get_user_from_access_cookie(request)
        if not user:
            return redirect("/login/")

        request.user = user
        return view_func(request, *args, **kwargs)

    return _wrapped
