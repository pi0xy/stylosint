# StylOSINT — documentation technique

Hadrien Deflandre — B2 OTERIA — projet 3, décembre 2026
Dépôt : https://github.com/pi0xy/stylosint

---

## 1. Objectif

StylOSINT attribue un texte anonyme à un auteur connu, à partir du seul style
d'écriture. L'outil compare le texte à des profils construits sur un corpus de
référence et renvoie un classement des auteurs candidats, du plus proche au
plus éloigné.

La motivation est OSINT : en analyse de sources ouvertes, l'attribution d'un
texte anonyme (message, revendication, publication) à un auteur déjà connu est
un problème courant. La stylométrie y répond sans métadonnées, en ne regardant
que le texte lui-même — et elle résiste mieux au déguisement volontaire que
l'analyse du vocabulaire, car les traits qu'elle mesure sont employés
inconsciemment.

---

## 2. Méthode

### 2.1 Les mots-outils

Le vocabulaire thématique trahit le sujet, pas l'auteur : compter « machine »,
« cheval » ou « mariage » revient à classer des textes par thème. Les
**mots-outils** (articles, prépositions, conjonctions, pronoms, auxiliaires :
*the, of, and, to, a, in, that*) font l'inverse. Ils sont très fréquents,
largement indépendants du sujet traité, et employés sans décision consciente.

L'outil retient les N mots les plus fréquents de l'ensemble du corpus, puis
mesure leur **fréquence relative** chez chaque auteur — nombre d'occurrences
divisé par le nombre total de mots. La fréquence relative, et non le compte
brut, pour que la longueur des textes n'intervienne pas.

Mesure obtenue sur le corpus, pour le seul mot `the` :

| Auteur  | Fréquence de `the` |
|---------|--------------------|
| Austen  | 3,85 % |
| Dickens | 4,67 % |
| Doyle   | 6,03 % |
| Wells   | 6,92 % |

Du simple au double entre Austen et Wells, sur un seul mot. Hypothèse :
Austen écrit des romans de dialogue et de relations sociales, Wells de la
description de décors et de machines — plus on décrit d'objets, plus on emploie
d'articles définis.

### 2.2 La normalisation par cote Z

Les fréquences ne sont pas comparables entre elles : `the` pèse environ 5 %,
un mot de rang 30 environ 0,3 %. Une distance calculée sur les fréquences
brutes serait dominée par les deux ou trois mots les plus courants, alors
qu'un écart relatif important sur un mot rare est au moins aussi révélateur.

La **cote Z** ramène chaque trait à la même échelle :

```
z = (fréquence observée − moyenne du corpus) / écart-type du corpus
```

Le résultat se lit « cet auteur est à tant d'écarts-types de la moyenne sur ce
mot ». Chaque trait pèse alors le même poids, et l'unité n'est plus le
pourcentage mais l'inhabituel.

**Moyenne des moyennes.** Les moyennes et écarts-types sont calculés sur les
auteurs — un auteur, une observation — et non sur l'ensemble des textes mis en
commun. Sans cette précaution, un auteur plus volumineux définirait à lui seul
la « normale » du corpus, et tous les z-scores seraient calculés par rapport à
lui.

`statistics.pstdev` est utilisé plutôt que `statistics.stdev` : les quatre
auteurs constituent toute la population étudiée, pas un échantillon tiré d'une
population plus large, donc la division se fait par n et non par n−1.

### 2.3 Le Delta de Burrows

La distance entre un texte et un auteur est l'**écart absolu moyen entre leurs
cotes Z** :

```
Δ(X, A) = (1/n) × Σ | z_i(X) − z_i(A) |
```

Pour chaque trait, l'écart entre les deux cotes Z, en valeur absolue, puis la
moyenne. Plus le Delta est petit, plus le texte est proche de l'auteur.

La valeur absolue, et non le carré, suit Burrows (2002) : un écart aberrant sur
un seul trait n'explose pas la distance. Argamon (2008) a montré que ce choix
revient à supposer une distribution de Laplace plutôt qu'une gaussienne.

**Point important :** le texte inconnu est converti en cotes Z avec les
moyennes et écarts-types **du corpus**, jamais recalculés en l'incluant. Dans
le cas contraire, le texte à juger participerait à définir l'échelle qui le
juge.

---

## 3. Choix de conception

### 3.1 Pas de base de données

Le corpus est l'arborescence de fichiers : un sous-dossier par auteur, ses
textes à l'intérieur. Ajouter un auteur revient à créer un dossier.

C'est un choix assumé contre une base SQLite. Les données sont des fichiers
texte lus intégralement à chaque exécution, sans requête, sans jointure, sans
mise à jour partielle : une base n'apporterait qu'un schéma à maintenir et une
dépendance de plus. Le système de fichiers *est* la structure de données, et il
est inspectable avec `ls`.

À titre de comparaison, la leçon de référence doit maintenir à la main un
dictionnaire associant chaque auteur à la liste des numéros d'articles qui lui
reviennent, parce que ses 85 textes sont dans un même dossier sous des noms
numérotés. Ici, le chemin porte l'information.

### 3.2 Bibliothèque standard uniquement

Aucune dépendance externe : `re`, `collections.Counter`, `statistics`,
`pathlib`, `argparse`.

La leçon de référence utilise NLTK pour la tokenisation. NLTK a été écarté pour
deux raisons. D'abord la portabilité : `word_tokenize` exige le téléchargement
d'un modèle au premier usage, donc un accès réseau et un répertoire de données
— et le passage de `punkt` à `punkt_tab` dans NLTK 3.9 a cassé de nombreux
scripts existants. Un correcteur qui clone le dépôt et suit le README doit
obtenir un résultat, pas une exception. Ensuite la maîtrise : la tokenisation
est ici cinq lignes lisibles et modifiables, pas une boîte noire.

Contrepartie assumée : `punkt` gère correctement les abréviations
(« Mr. Holmes », « St. Bartholomew ») pour le découpage en phrases. C'est la
raison pour laquelle la longueur moyenne de phrase n'a pas été retenue comme
trait (voir §6).

### 3.3 Tokenisation

```python
text = text.lower().replace("’", "'")
tokens = (m.strip("'") for m in re.findall(r"[a-z']+", text))
return [t for t in tokens if t]
```

Les décisions prises, et leurs raisons :

- **Minuscules** — `The` et `the` doivent compter ensemble.
- **Apostrophe typographique ramenée sur l'apostrophe ASCII** — les textes du
  projet Gutenberg utilisent U+2019 ; sans cette normalisation, `don't` est
  découpé en `don` et `t`.
- **Apostrophe conservée dans les mots** — les contractions (`don't`, `it's`)
  sont stylistiquement discriminantes : Austen n'en emploie presque pas dans la
  narration, Dickens beaucoup dans les dialogues.
- **Apostrophes de bord retirées** — après normalisation, les guillemets
  simples du dialogue deviennent des apostrophes et se colleraient aux mots.
  Effet secondaire utile : `boys'` devient `boys`.
- **Chiffres exclus** — une date ou un numéro de chapitre relève du contenu,
  pas du style.
- **Ponctuation exclue** — la liste de tokens sert au comptage des mots-outils.
  Si la ponctuation y figurait, la virgule serait le « mot » le plus fréquent du
  corpus et occuperait une place dans le top 30.

La classe de caractères est volontairement explicite (`[a-z']`) plutôt que
`\w`, qui inclurait chiffres et tiret bas.

Limite connue : les mots composés sont coupés en deux (`well-known` → `well`,
`known`). Cela explique l'écart d'environ 1 % entre le décompte de l'outil et
celui de `wc -w`.

### 3.4 Score de proximité et indicateur de confiance

Delta est une distance, pas une probabilité. L'affichage en pourcentage utilise

```
score = 100 / (1 + Δ)
```

formule **absolue** : si tous les auteurs sont loin, tous les scores sont bas.
Une normalisation entre le meilleur et le pire Delta aurait attribué 100 % au
premier quelle que soit sa pertinence, donnant une fausse impression de
certitude.

Le véritable indicateur de fiabilité est l'**écart entre le premier et le
second**. Un Delta de 1,0 contre 1,5 est net ; 1,0 contre 1,01 est un
pile-ou-face. L'outil affiche cet écart et le qualifie (faible, modéré, net).

### 3.5 Découpage en modules

| Module | Responsabilité |
|---|---|
| `corpus.py` | lecture du disque, regroupement par auteur |
| `features.py` | tokenisation, sélection des traits, fréquences relatives |
| `delta.py` | statistiques, cotes Z, distance |
| `stylosint.py` | interface en ligne de commande |

Une responsabilité par module. `corpus.py` ne sait pas ce qu'est un mot-outil,
`delta.py` ne sait pas ce qu'est un fichier. La fonction `rank()` est partagée
entre `identify` et `eval`, de sorte que l'évaluation mesure exactement le code
utilisé en production.

---

## 4. Corpus

Quatre auteurs anglophones de styles nettement distincts, trois œuvres
différentes chacun — et non trois extraits d'une même œuvre, pour éviter de
mesurer le sujet et les personnages en plus du style.

| Auteur | Œuvres | ID Gutenberg | Tokens |
|---|---|---|---|
| Austen | Pride and Prejudice, Emma, Persuasion | 1342, 158, 105 | 17 814 |
| Dickens | Great Expectations, Oliver Twist, A Tale of Two Cities | 1400, 730, 98 | 14 832 |
| Doyle | A Study in Scarlet, The Hound of the Baskervilles, The Adventures of Sherlock Holmes | 244, 2852, 1661 | 15 546 |
| Wells | The Time Machine, The War of the Worlds, The Invisible Man | 35, 36, 5230 | 16 310 |

Textes de test, extérieurs au corpus : *Sense and Sensibility* (Austen, ID 161)
et *The Lost World* (Doyle, ID 139), dans `mystery/`.

**Reproductibilité.** Chaque fichier a été obtenu ainsi :

1. Téléchargement du texte brut : `https://www.gutenberg.org/cache/epub/<ID>/pg<ID>.txt`
2. Suppression de l'en-tête et de la licence par extraction de la zone comprise
   entre les marqueurs `*** START OF TH...` et `*** END OF TH...`. Sans cette
   étape, plusieurs centaines de mots identiques seraient communs à tous les
   auteurs et rapprocheraient artificiellement leurs profils.
3. Extraction d'une tranche d'environ 600 lignes débutant au tiers du fichier,
   afin d'éviter table des matières, préface et liste d'illustrations, et de se
   situer en pleine prose.

Chaque extrait fait entre 4 173 et 6 544 mots, pour un total d'environ 64 000.

---

## 5. Résultats

### 5.1 Validation leave-one-out

Pour chacun des 12 textes : le texte est retiré, **la liste des traits, les
moyennes et les écarts-types sont intégralement recalculés sans lui**, puis il
est soumis à l'outil. Recalculer tout est essentiel : conserver les
statistiques d'origine laisserait le texte évalué participer à la définition de
l'échelle qui le juge, et surévaluerait le taux de réussite.

Résultat avec 30 traits : **10 textes sur 12, soit 83,3 %.**

Les deux échecs :

| Texte | Attendu | Trouvé | Delta | Écart au second |
|---|---|---|---|---|
| dickens/two-cities.txt | dickens | doyle | 1,332 | 0,011 |
| wells/time-machine.txt | wells | doyle | 1,721 | 0,078 |

### 5.2 Influence du nombre de traits

| Traits | Réussite |
|---|---|
| 30 | 83,3 % |
| 50 | 83,3 % |
| 100 | 66,7 % |
| 150 | 75,0 % |
| 200 | 66,7 % |

Augmenter le nombre de traits **dégrade** la performance. Explication : avec
environ 15 000 tokens par auteur, les mots au-delà du cinquantième rang
apparaissent trop rarement pour que leur fréquence soit stable. Or la cote Z
donne le même poids à tous les traits — ajouter soixante-dix traits bruités
revient à noyer les trente bons.

**Réserve méthodologique importante :** avec 12 textes, un seul texte vaut 8,3
points de pourcentage. L'écart entre 75 % et 83,3 % est d'un texte. Ces mesures
ne permettent donc pas de départager finement 30 de 50, ni 100 de 200. La
conclusion défendable est « 30 à 50 traits, au-delà la performance se
dégrade », et non « 30 est l'optimum ».

La valeur par défaut est fixée à 30, cohérente avec la leçon de référence.

### 5.3 Textes extérieurs au corpus

| Texte | Auteur réel | Trouvé | Delta | Écart |
|---|---|---|---|---|
| Sense and Sensibility | Austen | austen | 1,317 | 0,550 |
| The Lost World | Doyle | doyle | 1,088 | 0,222 |

Deux réussites sur deux auteurs différents, avec des textes ne figurant dans
aucun profil. Dans le second cas, Wells arrive deuxième à 1,310 — proximité
cohérente entre deux auteurs d'aventure et d'anticipation de la même période.

---

## 6. Limites

**Le seuil d'auteur inconnu n'est pas calibrable sur ce corpus.** C'est la
limite la plus sérieuse. Les Delta des attributions correctes s'étendent de
0,901 à 1,673, ceux des attributions fausses de 1,332 à 1,721 : les deux plages
se chevauchent largement. Aucune valeur de seuil ne peut donc séparer une bonne
attribution d'une mauvaise. La valeur par défaut de 1,5 est **arbitraire** et ne
doit pas être interprétée comme une garantie. Détecter qu'un auteur est absent
du corpus demanderait soit un corpus bien plus large, soit un critère fondé sur
l'écart entre les deux premiers plutôt que sur le Delta absolu.

**Plusieurs succès sont fragiles.** Les écarts au second observés en validation
descendent à 0,002, 0,010 et 0,021. Ces attributions sont correctes mais
auraient pu basculer. Le taux de 83,3 % surestime la fiabilité réelle de
l'outil ; c'est précisément ce que l'indicateur d'écart sert à rendre visible.

**Les deux erreurs vont vers Doyle.** Hypothèse à vérifier sur un corpus plus
large : le profil de Doyle serait le plus « central », donc le plus proche de
tout le monde par défaut.

**Corpus de petite taille.** Quatre auteurs, douze textes, environ 5 000 mots
par texte. La littérature considère 1 500 mots comme un plancher et la méthode
ne devient vraiment stable que vers 5 000 à 10 000 mots par échantillon.

**Traits structurels non implémentés.** Longueur moyenne de phrase, longueur
moyenne des mots et fréquence de la ponctuation étaient prévus. Ils n'ont pas
été retenus, pour deux raisons : le découpage fiable en phrases demande de
gérer les abréviations, et surtout, mélanger trente fréquences de mots avec
trois ou quatre traits structurels ferait peser ces derniers moins de 12 % de
la distance totale. Les intégrer utilement supposerait une pondération
explicite, qui reste à concevoir et à valider.

**Un seul domaine, une seule langue.** Corpus entièrement composé de prose
romanesque anglaise du XIXᵉ et du début du XXᵉ siècle. Rien ne garantit que les
résultats se transposent à des textes courts, à d'autres genres ou à d'autres
langues — le français, notamment, exigerait de traiter l'élision (`l'`, `qu'`,
`d'`).

---

## 7. Méthodes envisagées et écartées

La leçon de référence présente deux autres approches, testées mentalement puis
écartées :

**Courbes caractéristiques de Mendenhall** — distribution des longueurs de
mots, tracée par auteur. Simple et visuelle, mais elle ne repose que sur un
seul type d'information et ne fournit pas de mesure de distance exploitable.

**Khi carré de Kilgarriff** — compare le vocabulaire de deux corpus. Efficace,
mais fonctionne par paires : avec quatre auteurs, il faudrait quatre
comparaisons séparées, sans échelle commune permettant de les classer. Delta
compare un texte à tous les auteurs en une seule opération, sur une échelle
commune — ce qui est exactement le besoin d'un outil d'attribution.

---

## 8. Usage de l'IA

Détail complet, daté, dans `IA.md` à la racine du dépôt : outil employé, nature
de la demande, ce qui a été gardé, corrigé ou rejeté, et le commit
correspondant. Les commits concernés portent le marqueur `[IA]`.

---

## 9. Sources

- François Dominic Laramée, « Introduction à la stylométrie en Python »,
  *Programming Historian en français*, 2018 (traduction 2019), licence CC BY 4.0.
  https://programminghistorian.org/fr/lecons/introduction-a-la-stylometrie-avec-python
- John Burrows, « Delta: a Measure of Stylistic Difference and a Guide to
  Likely Authorship », *Literary and Linguistic Computing*, 2002.
- Shlomo Argamon, « Interpreting Burrows's Delta: Geometric and Probabilistic
  Foundations », *Literary and Linguistic Computing*, 2008.
- Projet Gutenberg, pour l'ensemble des textes du corpus (domaine public).
