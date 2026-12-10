from html import escape
from pathlib import Path
from urllib.parse import parse_qsl

SAMPLE_PATH = Path(__file__).resolve().parent.parent / 'static' / 'sample.html'
MAX_BODY_SIZE = 1024 * 1024


def benchmark_document():
    rows = '\n'.join(f'<li>Benchmark record {i:04d}: AskVK web server comparison.</li>'
                     for i in range(1, 257))
    return (
        '<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
        '<title>AskVK benchmark</title>\n<h1>Web server benchmark</h1>\n'
        f'<ol>\n{rows}\n</ol>\n</html>\n'
    ).encode('utf-8')


def respond(start_response, status, body, *, cache_control='no-store', head=False):
    start_response(status, [
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Content-Length', str(len(body))),
        ('Cache-Control', cache_control),
    ])
    return [b'' if head else body]


def render_parameters(title, parameters):
    items = ''.join(
        f'<li>{escape(name)} = {escape(value)}</li>' for name, value in parameters
    )
    return f'<h2>{title}</h2><ul>{items or "<li>No parameters</li>"}</ul>'


def application(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET')
    path = environ.get('PATH_INFO', '/')
    head = method == 'HEAD'

    def reply(status, body, **kwargs):
        return respond(start_response, status, body, head=head, **kwargs)

    if path in ('/benchmark/static', '/benchmark/dynamic'):
        if method not in ('GET', 'HEAD'):
            return reply('405 Method Not Allowed', b'Method not allowed')
        body = SAMPLE_PATH.read_bytes() if path.endswith('/static') else benchmark_document()
        return reply('200 OK', body, cache_control='public, max-age=300')

    if path != '/':
        return reply('404 Not Found', b'Not found')
    if method not in ('GET', 'HEAD', 'POST'):
        return reply('405 Method Not Allowed', b'Method not allowed')

    get_params = parse_qsl(environ.get('QUERY_STRING', ''), keep_blank_values=True)
    post_params = []
    if method == 'POST':
        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
            if length < 0:
                raise ValueError
        except ValueError:
            return reply('400 Bad Request', b'Invalid content length')
        if length > MAX_BODY_SIZE:
            return reply('413 Payload Too Large', b'Request body too large')
        content_type = environ.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower()
        if length and content_type != 'application/x-www-form-urlencoded':
            return reply('415 Unsupported Media Type', b'Use application/x-www-form-urlencoded')
        try:
            body = environ['wsgi.input'].read(length).decode('utf-8')
        except UnicodeDecodeError:
            return reply('400 Bad Request', b'Invalid UTF-8')
        post_params = parse_qsl(body, keep_blank_values=True)

    html = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<title>WSGI Demo</title><h1>WSGI Demo</h1>'
        + render_parameters('GET parameters', get_params)
        + render_parameters('POST parameters', post_params)
        + '<form method="post"><label>Name <input name="name"></label>'
          '<button type="submit">Send POST</button></form></html>'
    )
    return reply('200 OK', html.encode('utf-8'))
