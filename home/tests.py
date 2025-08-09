from django.test import TestCase
from laszershow.base_tests import BaseTemplateTests

class HomeTests(BaseTemplateTests):
    def test_page_exists(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home/home.html')
        self.assertNotContains(response, 'Error')

    def test_header_appears(self):
        response = self.client.get('/')
        self.assertContains(response, '<h1>Welcome to the Home Page</h1>', html=True)
