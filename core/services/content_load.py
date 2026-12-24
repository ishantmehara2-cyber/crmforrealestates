import json
import os
from django.conf import settings


def load_site_content():
    file_path = os.path.join(settings.BASE_DIR, 'core', 'data', 'site_content.json')

    if not os.path.exists(file_path):
        return {}

    with open(file_path, 'r', encoding='utf-8') as file:
        return json.load(file)
