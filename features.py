import re

def tokeniser(text):
    text = text.lower().replace("’", "'")
    return re.findall(r"[\w]+", text)
