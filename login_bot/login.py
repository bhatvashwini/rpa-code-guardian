# Simulated login bot.
# No real websites or passwords are used - everything is fake practice data.

import json
import logging
import os

# The folder this script lives in. Building paths from it means the bot
# finds its files no matter which folder you run it from.
FOLDER = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(FOLDER, "user.json")
LOG_FILE = os.path.join(FOLDER, "bot.log")

# Write log messages to bot.log, with a timestamp and level on every line.
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


# Reads user.json and returns it as a dictionary like {"Alice": 0, ...}.
def load_users():
    with open(USERS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# Writes the users dictionary back into user.json.
def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=4)


# Returns how many times the given user has logged in before.
# Raises KeyError if the user is not in user.json.
def get_login_count(name):
    name = name.strip()
    users = load_users()
    return users[name]


# Decides which login page to show based on the login count.
def get_login_page(login_count):
    if login_count == 0:
        return "username_and_password"
    else:
        return "password_only"


# Runs one full simulated login: gets the count, picks the page,
# logs it, then adds 1 to the count and saves it.
def run_login(name):
    name = name.strip()
    logging.info(f"Starting login for '{name}'")

    try:
        count = get_login_count(name)
        page = get_login_page(count)
        logging.info(f"User '{name}' was shown the '{page}' page")

        users = load_users()
        users[name] = users[name] + 1
        save_users(users)
        logging.info(f"Login count for '{name}' is now {users[name]}")

    except (OSError, json.JSONDecodeError):
        # System exception: user.json could not be opened, read or saved (missing,
        # no permission, locked, disk problem) or its contents are broken JSON.
        # Either way the bot's setup is wrong, not the user's data.
        logging.error("System exception: user.json could not be read or saved")

    except UnicodeDecodeError:
        # System exception: user.json was saved in another encoding, not UTF-8,
        # so its text can't be read. The file needs fixing, not the user's data.
        logging.error("System exception: user.json is not valid UTF-8")

    except KeyError:
        # Business exception: the data is fine, but this user doesn't exist.
        logging.warning(f"Business exception: user '{name}' was not found")


# Writes every user and their login count to the log, one line per user.
# Returns the users dictionary, or an empty one if user.json can't be opened, is
# broken JSON or isn't valid UTF-8.
def list_users():
    logging.info("Listing all users and their login counts")

    try:
        users = load_users()
    except (OSError, json.JSONDecodeError):
        # System exception: user.json could not be opened or read (missing,
        # no permission, locked, disk problem) or its contents are broken JSON.
        # Either way the bot's setup is wrong, not the user's data.
        logging.error("System exception: user.json is missing or unreadable")
        return {}
    except UnicodeDecodeError:
        # System exception: user.json was saved in another encoding, not UTF-8.
        logging.error("System exception: user.json is not valid UTF-8")
        return {}

    for name, count in users.items():
        logging.info(f"User '{name}' has logged in {count} time(s)")

    logging.info(f"Found {len(users)} user(s) in total")
    return users


if __name__ == "__main__":
    list_users()            # show everyone before any logins happen
    run_login("  Alice  ")  # first-time user (count 0); extra spaces get removed
    run_login("Bob")        # returning user
    run_login("Zara")       # user that doesn't exist
    print("Done, check login_bot/bot.log")
