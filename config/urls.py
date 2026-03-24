"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from rest_framework_simplejwt.views import TokenRefreshView
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions
from core.authentication import EmailTokenObtainPairView
from core.views.chat import CreateChatSession, ChatQueryView
from core.views.submit import SubmitRepoView, submit_repo_page
from core.views.repo_status import repo_status, RepoStatusAPIView
from core.views.dashboard import dashboard
from core.views.chat_list import chat_list
from core.views.auth import (
    login_page,
    logout,
    register_page,
    google_register,
    google_oauth_start,
    google_oauth_callback,
)
from core.views.repo_list import repo_list
from core.views.repo_submit import submit_repo
from core.views.chat_page import chat_page
from core.views.chat_query import chat_query
from core.views.chat_send import chat_send
from core.views.chat_stream import chat_stream
from core.views.repo_tools import repo_summary, explain_file

schema_view = get_schema_view(
    openapi.Info(
        title="GitBrain API",
        default_version='v1',
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)


urlpatterns = [
    path("14m9n/", admin.site.urls),
    path("", login_page),
    path("login/", login_page),
    path("register/", register_page),
    path("register/google/", google_register),
    path("auth/google/", google_oauth_start),
    path("auth/google/callback/", google_oauth_callback),
    path("logout/", logout),
    path("dashboard/", dashboard),
    path("submit/", submit_repo_page),
    path("repos/list/", repo_list),
    path("repos/submit/", submit_repo),
    path("repos/<int:repo_id>/status/", repo_status),
    path("repo/<int:repo_id>/chat/", chat_page),
    path("repo/<int:repo_id>/summary/", repo_summary),
    path("repo/<int:repo_id>/explain/", explain_file),
    path("chat/send/", chat_send),
    path("chat/query/", chat_query),
    path("chat/stream/<uuid:stream_id>/", chat_stream),
    path("chats/", chat_list),

    path('api/token/', EmailTokenObtainPairView.as_view()),
    path('api/token/refresh/', TokenRefreshView.as_view()),
    path('api/submit-repo/', SubmitRepoView.as_view()),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0)),
    path("api/chat/create/", CreateChatSession.as_view()),
    path("api/chat/query/", ChatQueryView.as_view()),
    path("api/repo/<int:repo_id>/status/", RepoStatusAPIView.as_view()),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
