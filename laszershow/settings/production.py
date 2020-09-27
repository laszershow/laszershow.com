import os
from dotenv import load_dotenv
from laszershow.settings.common import * # pylint: disable=unused-wildcard-import
from laszershow.utils import dotenv_abs_path

load_dotenv(dotenv_path=dotenv_abs_path())

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('LSZRSHW_SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '18.237.88.160', 'laszershow.com']
