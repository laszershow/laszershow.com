from django.test import TestCase
from laszershow.base_tests import BaseTemplateTests

class HomeTests(BaseTemplateTests):
    url_path = '/'
    template_name = 'home/home.html'
    
    def test_header_appears(self):
        response = self.client.get(self.url_path)
        self.assertContains(response, '<h1>laszershow.com</h1>', html=True)