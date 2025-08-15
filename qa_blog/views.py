from django.shortcuts import get_object_or_404, render
from laszershow.utils import path_str
from qa_blog.models import BlogEntry
import logging

logger = logging.getLogger(__name__)

# returns homepage html. no context is required.
def qa_blog(request):
	logger.info("QA Blog page accessed")
	return render(request, template_name=path_str('qa_blog', 'qa_blog.html'), context={'base': path_str('laszershow', 'base.html')})

def view_blog_entry(request, slug):
    entry = get_object_or_404(BlogEntry, slug=slug)
    logger.info(f"Viewing blog entry: {entry.title}")
    return render(request, template_name=path_str('qa_blog', 'blog_entry.html'),
                  context={'base': path_str('laszershow', 'base.html'), 'entry': entry})