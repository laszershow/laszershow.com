import os
from laszershow.settings.common import * # pylint: disable=unused-wildcard-import

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ['LSZRSHW_SECRET_KEY']

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ['LZSRSHW_DEBUG'] if os.environ['LSZRSHW_DEBUG'] else False

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '18.237.88.160', 'laszershow.com']
