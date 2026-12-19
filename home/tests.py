"""Tests for the home and about pages."""
from laszershow.base_tests import BaseTemplateTests


class HomeTests(BaseTemplateTests):
    url_path = "/"
    template_name = "home/home.html"

    def test_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "Header title not found")
        self.assertEqual(header.text, "laszershow.com", "Header title has incorrect text")

    def test_typewriter_animation_exists(self):
        soup = self.get_soup()
        typewriter = soup.find(class_="txt-rotate")
        self.assertIsNotNone(typewriter, "Typewriter animation element not found")
        self.assertTrue(typewriter.has_attr("data-rotate"), "Typewriter missing data-rotate attribute")

    def test_content_blocks_exist(self):
        soup = self.get_soup()
        content_blocks = soup.find_all(class_="content-block")
        self.assertGreaterEqual(len(content_blocks), 2, "Expected at least 2 content blocks on home page")

    def test_bug_zapper_game_elements_exist(self):
        soup = self.get_soup()
        self.assertIsNotNone(soup.find("canvas", id="bug-zapper-canvas"), "Game canvas missing")
        self.assertIsNotNone(soup.find("button", id="bz-start-btn"), "Start button missing")
        self.assertIsNotNone(soup.find(id="bz-score"), "Score HUD missing")

    def test_links_to_about_page(self):
        soup = self.get_soup()
        about_links = soup.find_all("a", href="/about/")
        self.assertGreaterEqual(len(about_links), 2, "Expected nav and content links to /about/")


class AboutTests(BaseTemplateTests):
    url_path = "/about/"
    template_name = "home/about.html"

    def test_about_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "About header title not found")
        self.assertEqual(header.text, "about")

    def test_about_content_blocks_exist(self):
        soup = self.get_soup()
        content_blocks = soup.find_all(class_="content-block")
        self.assertGreaterEqual(len(content_blocks), 2, "Expected site & creator content blocks on about page")
        self.assertIn("notes on the creator:", soup.get_text())
