from django.shortcuts import render
from laszershow.utils import path_str

# returns homepage html. no context is required.
def home(request):
	return render(request, template_name=path_str('home\\home.html'), context={} )
