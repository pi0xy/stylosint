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


def profiles_from_texts(texts, n_words):
    words = features.most_frequent(texts, n_words)

    vectors = {}
    for author, text in texts.items():
        vectors[author] = features.frequencies(features.tokenize(text), words)

    means, stdevs = delta.stats(list(vectors.values()))

    profiles = {}
    for author, vector in vectors.items():
        profiles[author] = delta.z_scores(vector, means, stdevs)

    return words, means, stdevs, profiles


def build_profiles(folder, n_words):
    return profiles_from_texts(corpus.concatenate(corpus.load(folder)), n_words)


def rank(text, words, means, stdevs, profiles):
    vector = features.frequencies(features.tokenize(text), words)
    unknown = delta.z_scores(vector, means, stdevs)
    return sorted((delta.delta(unknown, p), a) for a, p in profiles.items())


def identify(folder, path, n_words, threshold):
    words, means, stdevs, profiles = build_profiles(folder, n_words)

    text = Path(path).read_text(encoding="utf-8")
    results = rank(text, words, means, stdevs, profiles)

    print(f"Texte analyse : {path}")
    print(f"{len(features.tokenize(text))} tokens, {n_words} traits, {len(profiles)} auteurs candidats")
    print()
    print(f"{'rang':<6}{'auteur':<14}{'delta':>8}{'proximite':>12}")
    for position, (d, author) in enumerate(results, 1):
        print(f"{position:<6}{author:<14}{d:>8.3f}{100 / (1 + d):>11.1f}%")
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


def evaluate(folder, n_words, threshold):
    data = corpus.load(folder)
    results = []

    for true_author in sorted(data):
        for filename in sorted(data[true_author]):
            held_out = data[true_author][filename]

            reduced = {}
            for author, files in data.items():
                kept = [t for name, t in files.items()
                        if not (author == true_author and name == filename)]
                if kept:
                    reduced[author] = "\n".join(kept)

            words, means, stdevs, profiles = profiles_from_texts(reduced, n_words)
            ranking = rank(held_out, words, means, stdevs, profiles)

            best, predicted = ranking[0]
            gap = ranking[1][0] - best
            results.append((true_author, filename, predicted, best, gap))

    print(f"Validation leave-one-out : {len(results)} textes, {n_words} traits")
    print()
    print(f"{'texte':<36}{'trouve':<12}{'delta':>8}{'ecart':>8}  verdict")

    correct = 0
    for true_author, filename, predicted, best, gap in results:
        good = predicted == true_author
        correct += good
        label = f"{true_author}/{filename}"
        print(f"{label:<36}{predicted:<12}{best:>8.3f}{gap:>8.3f}  {'ok' if good else 'NON'}")

    print()
    print(f"Taux de reussite : {correct}/{len(results)} = {100 * correct / len(results):.1f}%")

    goods = [r[3] for r in results if r[2] == r[0]]
    bads = [r[3] for r in results if r[2] != r[0]]
    if goods:
        print(f"Delta des attributions correctes : min {min(goods):.3f}  max {max(goods):.3f}")
    if bads:
        print(f"Delta des attributions fausses   : min {min(bads):.3f}  max {max(bads):.3f}")
    print(f"Seuil configure : {threshold}")


def main():
    parser = argparse.ArgumentParser(description="Author attribution with the delta method")
    parser.add_argument("--corpus", default="corpus", help="corpus folder")
    sub_commands = parser.add_subparsers(dest="command")

    sub_commands.add_parser("authors", help="corpus authors list")

    p_identify = sub_commands.add_parser("identify", help="identify the author of a text")
    p_identify.add_argument("file", help="text file to analyse")
    p_identify.add_argument("--words", type=int, default=30, help="number of features")
    p_identify.add_argument("--threshold", type=float, default=1.5, help="unknown-author threshold")

    p_eval = sub_commands.add_parser("eval", help="leave-one-out validation")
    p_eval.add_argument("--words", type=int, default=30, help="number of features")
    p_eval.add_argument("--threshold", type=float, default=1.5, help="unknown-author threshold")

    args = parser.parse_args()
    if args.command == "authors":
        authors(args.corpus)
    elif args.command == "identify":
        identify(args.corpus, args.file, args.words, args.threshold)
    elif args.command == "eval":
        evaluate(args.corpus, args.words, args.threshold)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
