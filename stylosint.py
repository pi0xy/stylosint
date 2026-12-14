import argparse
from pathlib import Path

import corpus
import features
import delta


def authors(folder):
    data = corpus.load(folder)
    texts = corpus.concatenate(data)

    for author in sorted(data):
        n_texts = len(data[author])
        n_tokens = len(features.tokenize(texts[author]))
        print(f"{author:<12} {n_texts:>3} texts {n_tokens:>8} tokens")


def build_profiles(folder, n_words):
    data = corpus.load(folder)
    texts = corpus.concatenate(data)
    words = features.most_frequent(texts, n_words)

    vectors = {}
    for author, text in texts.items():
        vectors[author] = features.frequencies(features.tokenize(text), words)

    means, stdevs = delta.stats(list(vectors.values()))

    profiles = {}
    for author, vector in vectors.items():
        profiles[author] = delta.z_scores(vector, means, stdevs)

    return words, means, stdevs, profiles


def identify(folder, path, n_words, threshold):
    words, means, stdevs, profiles = build_profiles(folder, n_words)

    tokens = features.tokenize(Path(path).read_text(encoding="utf-8"))
    vector = features.frequencies(tokens, words)
    unknown = delta.z_scores(vector, means, stdevs)

    results = sorted((delta.delta(unknown, p), a) for a, p in profiles.items())

    print(f"Texte analyse : {path}")
    print(f"{len(tokens)} tokens, {n_words} traits, {len(profiles)} auteurs candidats")
    print()
    print(f"{'rang':<6}{'auteur':<14}{'delta':>8}{'proximite':>12}")
    for rank, (d, author) in enumerate(results, 1):
        print(f"{rank:<6}{author:<14}{d:>8.3f}{100 / (1 + d):>11.1f}%")
    print()

    best, winner = results[0]
    gap = results[1][0] - best

    if best > threshold:
        print(f"Aucune attribution : le meilleur delta ({best:.3f}) depasse")
        print(f"le seuil de {threshold}. L'auteur est probablement absent du corpus.")
    else:
        print(f"Auteur le plus probable : {winner}  (delta {best:.3f})")

    if gap < 0.15:
        confiance = "tres faible, attribution peu fiable"
    elif gap < 0.40:
        confiance = "moderee"
    else:
        confiance = "nette"
    print(f"Ecart avec le second : {gap:.3f} - confiance {confiance}")


def main():
    parser = argparse.ArgumentParser(description="Author attribution with the delta method")
    parser.add_argument("--corpus", default="corpus", help="corpus folder")
    sub_commands = parser.add_subparsers(dest="command")

    sub_commands.add_parser("authors", help="corpus authors list")

    p_identify = sub_commands.add_parser("identify", help="identify the author of a text")
    p_identify.add_argument("file", help="text file to analyse")
    p_identify.add_argument("--words", type=int, default=30, help="number of features")
    p_identify.add_argument("--threshold", type=float, default=1.5, help="unknown-author threshold")

    args = parser.parse_args()
    if args.command == "authors":
        authors(args.corpus)
    elif args.command == "identify":
        identify(args.corpus, args.file, args.words, args.threshold)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
