import re
from flask import Flask, request, Response

app = Flask(__name__)

SCRIPT_BLOCK_RE = re.compile(r"(?is)<\s*script\b[^>]*>.*?<\s*/\s*script\s*>")
SCRIPT_TAG_RE = re.compile(r"(?is)<\s*/?\s*script\b[^>]*/*\s*>")

@app.route('/filter_script_tags')
def filterScriptTags(): 
    '''
    Get content from the request using 'content' and remove script tags from it.
    '''
    content = request.args.get("content", "", type=str)

    # Remove full script elements first, then any orphaned script tags.
    sanitized = SCRIPT_BLOCK_RE.sub("", content)
    sanitized = SCRIPT_TAG_RE.sub("", sanitized)

    # Return plain text so any remaining markup is treated as data.
    return Response(sanitized, mimetype="text/plain")
