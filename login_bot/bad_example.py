# Deliberately bad code for testing /rpa-review. Do not use.
import json

PASSWORD = "Admin@123"


def check_user(name):
    file = open("user.json")
    users = json.load(file)
    print("Checking " + name)
    try:
        count = users[name]
    except:
        print("error")
    return count


check_user("Alice")