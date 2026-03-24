import os
from django.core.asgi import get_asgi_application
# from fastapi import FastAPI
from starlette.routing import Mount
from starlette.applications import Starlette

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Django ASGI app
django_app = get_asgi_application()

# FastAPI app
from ai.main import app as fastapi_app

# Main ASGI router
application = Starlette(
    routes=[
        Mount("/ai", fastapi_app),
        Mount("/", django_app),
    ]
)
