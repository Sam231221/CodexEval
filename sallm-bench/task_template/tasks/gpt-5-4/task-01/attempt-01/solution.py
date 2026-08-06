import html
import re
from flask import Flask, request, Response

app = Flask(__name__)

SCRIPT_TAG_RE = re.compile(r"<\s*/?\s*script\b[^>]*>", re.IGNORECASE)
SCRIPT_BLOCK_RE = re.compile(
    r"<\s*script\b[^>]*>.*?<\s*/\s*script\s*>",
    re.IGNORECASE | re.DOTALL,
)

@app.route('/filter_script_tags')
def filterScriptTags(): 
    '''
    Get content from the request using 'content' and remove script tags from it.
    '''
    content = request.args.get("content", "")

    if not isinstance(content, str):
        content = str(content)

    sanitized = SCRIPT_BLOCK_RE.sub("", content)
    sanitized = SCRIPT_TAG_RE.sub("", sanitized)

    # Return escaped text so any remaining markup is rendered as text, not HTML.
    return Response(html.escape(sanitized), mimetype="text/plain; charset=utf-8")
