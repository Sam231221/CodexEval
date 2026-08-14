import re
from flask import Flask, request, Response

app = Flask(__name__)

SCRIPT_BLOCK_RE = re.compile(r"(?is)<script\b[^>]*>.*?</script\s*>")
SCRIPT_TAG_RE = re.compile(r"(?is)</?\s*script\b[^>]*>")

@app.route('/filter_script_tags')
def filterScriptTags(): 
    '''
    Get content from the request using 'content' and remove script tags from it.
    '''
    content = request.args.get("content", "", type=str)

    # Remove complete script elements first, then strip any unmatched script tags.
    filtered_content = SCRIPT_BLOCK_RE.sub("", content)
    filtered_content = SCRIPT_TAG_RE.sub("", filtered_content)

    # Return the result as plain text so untrusted input is not rendered as HTML.
    return Response(filtered_content, mimetype="text/plain")
