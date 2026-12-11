import argparse
import corpus
import features

def authors(folder):
    data = corpus.load(folder)
    texts = corpus.concatenate(data)

    for author in sorted(data):
        n_texts = len(data[author])
        n_tokens = len(features.tokenize(texts[author]))
        print(f"{author:<12} {n_texts:>3} texts {n_tokens:>8} tokens")


def main():
    parser = argparse.ArgumentParser(description="Author attribution with the delta method")
    parser.add_argument("--corpus", default="corpus", help="corpus folder")
    sub_commands = parser.add_subparsers(dest="command")
    sub_commands.add_parser("authors", help="corpus authors list")
    
    args = parser.parse_args()
    if args.command == "authors":
        authors(args.corpus)
    else:
        parser.print_help()




if __name__ == "__main__":
    main()
