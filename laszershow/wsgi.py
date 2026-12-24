# laszershow/wsgi.py
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'laszershow.settings.prod')

application = get_wsgi_application()
