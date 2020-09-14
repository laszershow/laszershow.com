import os
from laszershow.settings.common import * # pylint: disable=unused-wildcard-import

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ['LSZRSHW_SECRET_KEY']

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = ['54.185.63.111', 'laszershow.com']
