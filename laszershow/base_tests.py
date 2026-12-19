# In laszershow/base_tests.py
from django.test import TestCase
from bs4 import BeautifulSoup

class BaseTemplateTests(TestCase):
    url_path = None
    template_name = None
    
    def get_soup(self, url=None):
        """Return a BeautifulSoup object for the given URL or the default url_path"""
        url = url or self.url_path
        if not url:
            self.skipTest("No URL provided for BeautifulSoup parsing")

        response = self.client.get(url, follow=True)
        return BeautifulSoup(response.content, 'html.parser')
    
    def test_page_exists(self):
        if not self.url_path or not self.template_name:
            self.skipTest("url_path or template_name not defined")

        response = self.client.get(self.url_path, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, self.template_name)
        self.assertNotContains(response, 'Error')

    def test_navbar_exists(self):
        if not self.url_path:
            self.skipTest("url_path not defined")
        
        soup = self.get_soup()
        navbar = soup.find('nav')
        self.assertIsNotNone(navbar, "Navbar not found in the page")

    def test_footer_exists(self):
        if not self.url_path:
            self.skipTest("url_path not defined")
        
        soup = self.get_soup()
        footer = soup.find('footer')
        self.assertIsNotNone(footer, "Footer not found in the page")

    def test_title_exists(self):
        if not self.url_path:
            self.skipTest("url_path not defined")

        soup = self.get_soup()
        title = soup.find('title')
        self.assertIsNotNone(title, "Page <title> tag missing")
        self.assertIn("laszershow.com", title.text)