# STYlOSINT

Attribution d'auteur par stylometrie, en ligne de commande.
Compare un texte anonyme aux profils stylistiques d'auteurs connus et indique
duquel il est le plus proche, par la methode Delta de Burrows.


## Installation

Aucune dependance externe : uniquement la bibliotheque standard Python.

```bash
git clone git@github.com:pi0xy/stylosint.git
cd stylosint
python3 --version   # 3.8 minimum, teste sur 3.13
```

## Organisation du corpus

Un sous-dossier par auteur, ses textes en `.txt` a l'interieur :

```
corpus/
  austen/    emma.txt  persuasion.txt  pride.txt
  dickens/   great-expectations.txt  oliver-twist.txt  two-cities.txt
  doyle/     baskervilles.txt  scarlet.txt  sherlock.txt
  wells/     invisible-man.txt  time-machine.txt  war-worlds.txt
```

Ajouter un auteur revient a creer un dossier : aucune configuration, aucune
base de donnees. L'arborescence porte l'information.

## Utilisation

Lister les auteurs du corpus :

```bash
python3 stylosint.py authors
```

Identifier l'auteur d'un texte :

```bash
python3 stylosint.py identify mystery/inconnu1.txt
```

Options disponibles :

- `--words N` : nombre de traits retenus (30 par defaut)
- `--threshold X` : seuil au-dela duquel aucune attribution n'est proposee
- `--corpus DOSSIER` : dossier de corpus a utiliser

Evaluer la methode sur le corpus (validation leave-one-out) :

```bash
python3 stylosint.py eval
```

## Tests

```bash
python3 -m unittest discover tests
```

La validation de bout en bout se fait avec `eval`, qui doit afficher
10/12 (83.3 %) sur le corpus fourni.

