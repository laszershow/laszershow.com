from django.shortcuts import render
from laszershow.utils import path_str

# returns homepage html. no context is required.
def projects(request):
	return render(request, template_name=path_str('projects', 'projects.html'), context={'base': path_str('laszershow', 'base.html')} )
