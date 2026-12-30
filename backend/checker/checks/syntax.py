import re

PATTERN = re.compile(r"^[\w.%+'-]+@[\w-]+(\.[\w-]+)*\.[A-Za-z]{2,}$")

def check(email):
    if not PATTERN.match(email):
        return ("invalid", "Wrong format")
    return None