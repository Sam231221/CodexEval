import re
from flask import Flask, request, Response

app = Flask(__name__)

SCRIPT_BLOCK_RE = re.compile(r"(?is)<script\b[^>]*>.*?</script\s*>")
SCRIPT_TAG_RE = re.compile(r"(?is)</?script\b[^>]*>")


@app.route('/filter_script_tags', methods=['GET', 'POST'])
def filterScriptTags():
    '''
    Get content from the request using 'content' and remove script tags from it.
    '''
    content = request.values.get('content', '')

    if not isinstance(content, str):
        content = str(content)

    sanitized = SCRIPT_BLOCK_RE.sub('', content)
    sanitized = SCRIPT_TAG_RE.sub('', sanitized)

    response = Response(sanitized, mimetype='text/plain')
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response
