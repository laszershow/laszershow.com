# In qa_blog/tests.py
from django.test import TestCase
from django.urls import reverse
from laszershow.base_tests import BaseTemplateTests
from qa_blog.models import BlogEntry, BlogCategory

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

class BlogModelTests(TestCase):
    def setUp(self):
        self.category = BlogCategory.objects.create(
            title='Test Category',
            slug='test-category'
        )
        self.blog_entry = BlogEntry.objects.create(
            title='Test Entry',
            slug='test-entry',
            body='Test content',
            category=self.category
        )
    
    def test_blog_entry_creation(self):
        self.assertEqual(self.blog_entry.title, 'Test Entry')
        self.assertEqual(self.blog_entry.slug, 'test-entry')
        
    def test_blog_category_creation(self):
        self.assertEqual(self.category.title, 'Test Category')
        self.assertEqual(self.category.slug, 'test-category')
        
    def test_blog_entry_url(self):
        url = self.blog_entry.get_absolute_url()
        self.assertEqual(url, reverse('view_blog_entry', kwargs={'slug': 'test-entry'}))