"""Hello from the Cloud - a tiny Flask app for learning deployment."""

import platform
import random
import socket

import segno
from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Change these two lines to your own name and LinkedIn link.
NAME = "Jai Deep"
LINKEDIN_URL = "https://www.linkedin.com/in/jaideep247/"

# Stored in memory: it resets every time the app restarts.
visitor_count = 0

QUOTES = [
    "It works on my machine. - Every developer, ever",
    "First, solve the problem. Then, write the code. - John Johnson",
    "Simple is better than complex. - The Zen of Python",
    "Talk is cheap. Show me the code. - Linus Torvalds",
    "Deploy early, deploy often.",
]


def where_am_i():
    """Ask AWS's metadata service where we are. Returns None when not on EC2."""
    import urllib.request

    try:
        token_req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        token = urllib.request.urlopen(token_req, timeout=0.5).read().decode()
        region_req = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/placement/region",
            headers={"X-aws-ec2-metadata-token": token},
        )
        return urllib.request.urlopen(region_req, timeout=0.5).read().decode()
    except Exception:
        return None


AWS_REGION = where_am_i()

# Turn the LinkedIn link into a QR code (an SVG image we can put in the page).
QR_SVG = segno.make(LINKEDIN_URL, error="m").svg_inline(scale=6, dark="#0a1f44", light=None)


@app.route("/")
def home():
    global visitor_count
    visitor_count += 1
    return render_template(
        "index.html",
        name=NAME,
        linkedin_url=LINKEDIN_URL,
        qr_svg=QR_SVG,
        hostname=socket.gethostname(),
        region=AWS_REGION,
        python_version=platform.python_version(),
        visitor_count=visitor_count,
    )


@app.route("/api/quote")
def quote():
    return jsonify({"quote": random.choice(QUOTES)})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    # Development server only. In production we use gunicorn instead.
    app.run(debug=True, port=5000)
