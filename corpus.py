from pathlib import Path

def load(folder):
    data = {}
    for subfolder in Path(folder).iterdir():
        if not subfolder.is_dir():
            continue
        texts = {}
        for file in subfolder.glob("*.txt"):
            texts[file.name] = file.read_text(encoding="utf-8")
        data[subfolder.name] = texts
    return data


def concatenate(data):
    texts = {}
    for author, files, in data.items():
        texts[author] = "\n".join(files.values())
    return texts
