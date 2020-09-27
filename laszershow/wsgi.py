"""
WSGI config for laszershow project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/3.0/howto/deployment/wsgi/
"""

import os
from django.core.wsgi import get_wsgi_application
from dotenv import load_dotenv
from laszershow.utils import dotenv_abs_path

load_dotenv(dotenv_path=dotenv_abs_path())

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'laszershow.settings.production')

application = get_wsgi_application()
