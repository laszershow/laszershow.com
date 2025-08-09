from django.test import TestCase

class BaseTemplateTests(TestCase):
    def test_navbar_exists(self):
        response = self.client.get('/')
        self.assertContains(response, '<nav>', html=True)

    def test_footer_exists(self):
        response = self.client.get('/')
        self.assertContains(response, '</footer>', html=True)