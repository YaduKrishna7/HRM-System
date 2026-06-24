import sys
import os

# Ensure the repo root is on the Python path so Django modules are importable
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root not in sys.path:
    sys.path.insert(0, root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hrms_cour.settings')

import serverless_wsgi
from hrms_cour.wsgi import application


def handler(event, context):
    return serverless_wsgi.handle_request(application, event, context)
