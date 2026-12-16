import unittest

from assertpy import assert_that

import api.app as app_factory


class TestPagesRoutes(unittest.TestCase):
    def setUp(self):
        self.client = app_factory.create_app('INFO', InMemoryConfig()).test_client()

    def test_root_serves_the_dashboard_page(self):
        response = self.client.get('/')

        assert_that(response.status_code).is_equal_to(200)
        assert_that(response.content_type).starts_with('text/html')
        assert_that(response.get_data(as_text=True)).contains('<title>Payments dashboard</title>')
        response.close()

    def test_page_scripts_and_styles_are_served(self):
        for path, content_type in (('/static/payment.js', 'text/javascript'), ('/static/styles.css', 'text/css')):
            with self.subTest(path=path):
                response = self.client.get(path)
                assert_that(response.status_code).is_equal_to(200)
                assert_that(response.content_type).starts_with(content_type)
                response.close()


class InMemoryConfig:
    database_url = 'sqlite://'
