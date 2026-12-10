import io
import unittest
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

from wsgi_demo.application import SAMPLE_PATH, application, benchmark_document


class WsgiTests(unittest.TestCase):
    def request(self, path='/', method='GET', query='', body=b'', content_type='application/x-www-form-urlencoded'):
        environ = {}
        setup_testing_defaults(environ)
        environ.update(PATH_INFO=path, REQUEST_METHOD=method, QUERY_STRING=query,
                       CONTENT_LENGTH=str(len(body)), CONTENT_TYPE=content_type,
                       **{'wsgi.input': io.BytesIO(body)})
        response = {}
        def start_response(status, headers, exc_info=None):
            response.update(status=status, headers=dict(headers))
        result = validator(application)(environ, start_response)
        try:
            response['body'] = b''.join(result)
        finally:
            result.close()
        return response

    def test_get_and_post_parameters(self):
        response = self.request(method='POST', query='name=Ivan&tag=a&tag=b&empty=',
                                body=b'name=Anna&tag=python&tag=django')
        self.assertEqual(response['status'], '200 OK')
        for item in (b'GET parameters', b'POST parameters', b'name = Ivan', b'name = Anna',
                     b'tag = a', b'tag = b', b'empty = ', b'tag = python', b'tag = django'):
            self.assertIn(item, response['body'])

    def test_html_escaping_and_unicode(self):
        response = self.request(query='q=%3Cscript%3E&name=%D0%98%D0%B2%D0%B0%D0%BD')
        self.assertIn(b'&lt;script&gt;', response['body'])
        self.assertIn('Иван'.encode(), response['body'])
        self.assertNotIn(b'<script>', response['body'])

    def test_empty_and_invalid_requests(self):
        self.assertEqual(self.request()['body'].count(b'No parameters'), 2)
        self.assertEqual(self.request('/missing')['status'], '404 Not Found')
        self.assertEqual(self.request(method='PUT')['status'], '405 Method Not Allowed')
        self.assertEqual(self.request(method='POST', body=b'{}', content_type='application/json')['status'],
                         '415 Unsupported Media Type')
        self.assertEqual(self.request(method='POST', body=b'\xff')['status'], '400 Bad Request')

    def test_benchmark_documents_identical(self):
        self.assertEqual(SAMPLE_PATH.read_bytes(), benchmark_document())
        for path in ('/benchmark/static', '/benchmark/dynamic'):
            response = self.request(path)
            self.assertEqual(response['status'], '200 OK')
            self.assertEqual(response['body'], SAMPLE_PATH.read_bytes())
            self.assertEqual(int(response['headers']['Content-Length']), len(response['body']))
            self.assertEqual(self.request(path, method='HEAD')['body'], b'')
            self.assertEqual(response['headers']['Cache-Control'], 'public, max-age=300')


if __name__ == '__main__':
    unittest.main()
