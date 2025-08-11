# In qa_blog/tests.py
from laszershow.base_tests import BaseTemplateTests

class QABlogTests(BaseTemplateTests):
    url_path = '/qa_blog/'
    template_name = 'qa_blog/qa_blog.html'
    
    def test_blog_header_appears(self):
        soup = self.get_soup()
        header = soup.find('h1', class_='typewriter')
        self.assertIsNotNone(header, "Blog header not found")
    
    def test_blog_entries_list(self):
        # This would be used when you implement the blog listing functionality
        # For now, it will be skipped since the blog is coming soon
        self.skipTest("Blog entries not yet implemented - coming soon page showing")