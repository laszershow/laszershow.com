from django.shortcuts import get_object_or_404, render
from laszershow.utils import path_str
from qa_blog.models import BlogEntry

# returns homepage html. no context is required.
def qa_blog(request):
	return render(request, template_name=path_str('qa_blog', 'qa_blog.html'), context={'base': path_str('laszershow', 'base.html')} )

def view_blog_entry(request, slug):
    entry = get_object_or_404(BlogEntry, slug=slug)
    return render(request, template_name=path_str('qa_blog', 'blog_entry.html'), 
                  context={'base': path_str('laszershow', 'base.html'), 'entry': entry})