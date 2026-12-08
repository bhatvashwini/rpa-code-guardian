# Shared test setup. pytest loads this file automatically, before any test file.

import logging
import os
import sys

# Build paths from this file's own folder, so tests work from any folder.
TESTS_FOLDER = os.path.dirname(os.path.abspath(__file__))
REPO_FOLDER = os.path.dirname(TESTS_FOLDER)
BOT_FOLDER = os.path.join(REPO_FOLDER, "login_bot")

# Let tests write "import login" and "import review_all".
# login_bot has no __init__.py, so its folder is added on its own.
sys.path.insert(0, REPO_FOLDER)
sys.path.insert(0, BOT_FOLDER)

# login.py calls logging.basicConfig(filename=...) when it is imported, which
# would open the real bot.log. (review_all.py only sets up logging inside main.) basicConfig does nothing if
# logging already has a handler, so add one that throws messages away. Tests
# still see every message through pytest's caplog.
logging.getLogger().addHandler(logging.NullHandler())
