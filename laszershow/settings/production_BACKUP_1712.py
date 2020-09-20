import os
from laszershow.settings.common import * # pylint: disable=unused-wildcard-import

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ['LSZRSHW_SECRET_KEY']

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

<<<<<<< HEAD
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '54.185.63.111', 'laszershow.com']
=======
ALLOWED_HOSTS = ['18.237.88.160', 'laszershow.com', '127.0.0.1', 'localhost']
>>>>>>> fixing_hosts
