"""Startup file for cPanel "Setup Python App" (Phusion Passenger), same setup as the chatbot.

Passenger speaks WSGI and the server is FastAPI (ASGI), so a2wsgi bridges the two.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from a2wsgi import ASGIMiddleware  # noqa: E402
from server import app  # noqa: E402

application = ASGIMiddleware(app)
