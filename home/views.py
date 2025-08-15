from django.shortcuts import render
from laszershow.utils import path_str
import logging

logger = logging.getLogger(__name__)

# returns homepage html. no context is required.
def home(request):
	logger.info("Home page accessed")
	return render(request, template_name=path_str('home', 'home.html'), context={'base': path_str('laszershow', 'base.html')})
