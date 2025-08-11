# In home/tests.py
from django.test import TestCase
from laszershow.base_tests import BaseTemplateTests

class HomeTests(BaseTemplateTests):
    url_path = '/'
    template_name = 'home/home.html'
    
    def test_header_appears(self):
        soup = self.get_soup()
        header = soup.find('h1', class_='header-title')
        self.assertIsNotNone(header, "Header title not found")
        self.assertEqual(header.text, "laszershow.com", "Header title has incorrect text")
    
    def test_typewriter_animation_exists(self):
        soup = self.get_soup()
        typewriter = soup.find(class_='txt-rotate')
        self.assertIsNotNone(typewriter, "Typewriter animation element not found")
        self.assertTrue(typewriter.has_attr('data-rotate'), "Typewriter missing data-rotate attribute")
    
    def test_content_blocks_exist(self):
        soup = self.get_soup()
        content_blocks = soup.find_all(class_='content-block')
        self.assertGreaterEqual(len(content_blocks), 2, "Expected at least 2 content blocks on home page")