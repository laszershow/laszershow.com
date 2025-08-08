from django.test import TestCase
from laszershow.base_tests import BaseTemplateTests

class HomeTests(BaseTemplateTests):
    def page_sxists(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home/home.html')
        self.assertNotContains(response, 'Error')
        
    def header_appears(self):
        response = self.client.get('/')
        self.assertContains(response, '<h1>Welcome to the Home Page</h1>', html=True)
