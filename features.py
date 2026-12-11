import re
from collections import Counter

def tokenize(text):
    text = text.lower().replace("’", "'")
    tokens = (m.strip("'") for m in re.findall(r"[a-z']+", text))
    return [t for t in tokens if t]


def most_frequent(texts, n=100):
    counter = Counter()
    for text in texts.values():
        counter.update(tokenize(text))
    return [word for word, _count in counter.most_common(n)]


def frequencies(tokens, words):
    total = len(tokens)
    if total == 0:
        return [0.0] * len(words)
    counter = Counter(tokens)
    return [counter[word] / total for word in words]
