from laszershow.base_tests import BaseTemplateTests


class ProjectsTests(BaseTemplateTests):
    url_path = "/projects/"
    template_name = "projects/projects.html"

    def test_projects_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="typewriter")
        self.assertIsNotNone(header, "Projects typewriter header not found")
