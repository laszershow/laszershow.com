from django.shortcuts import render
from laszershow.utils import path_str

# set variable to pass as context
BASE_EXTEND = path_str('laszershow', 'base.html')

# returns homepage html.
def home(request):
	return render(request, template_name=path_str('home', 'home.html'), context={'base': BASE_EXTEND} )
