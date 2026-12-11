import re

def tokeniser(text):
    text = text.lower().replace("’", "'")
    tokens = (m.strip("'") for m in re.findall(r"[a-z']+", text))
    return [t for t in tokens if t]



