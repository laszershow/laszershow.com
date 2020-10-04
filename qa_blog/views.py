from django.shortcuts import render
from laszershow.utils import path_str

# returns homepage html. no context is required.
def qa_blog(request):
	return render(request, template_name=path_str('qa_blog', 'qa_blog.html'), context={'base': path_str('laszershow', 'base.html')} )
