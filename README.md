# Ponctualité des TGV en France (2018 - 2026)

**Auteurs :** Astrid Delépine, Aurélien Pellegrini, Emilie Suchet

---

## Contexte

Les retards de TGV font régulièrement l'actualité, mais l'impression des voyageurs ne dit pas si la situation
s'améliore, quelles lignes sont les plus touchées ni d'où viennent les retards. Depuis 2018, la SNCF et l'Autorité
de la qualité de service dans les transports (AQST) publient chaque mois les chiffres de ponctualité de chaque
liaison TGV. Nous avons voulu exploiter ces données ouvertes pour répondre à des questions concrètes, en utilisant
les méthodes vues lors de l'UE Analyse de données.

## Problématique

> **Quand, où et pourquoi les TGV sont-ils en retard ?**

- **Quand ?** La ponctualité s'améliore-t-elle depuis 2018 ? Y a-t-il des saisons ou des mois plus difficiles ?
- **Où ?** Quelles gares, quels axes et quelles liaisons sont les plus touchés ?
- **Pourquoi ?** Quelles sont les causes des retards ? Peut-on regrouper les lignes qui ont le même profil ?

## Les données

| | |
|---|---|
| Jeu de données | *Régularité mensuelle TGV par liaisons* (SNCF / AQST) |
| Source | [ressources.data.sncf.com](https://ressources.data.sncf.com/explore/dataset/regularite-mensuelle-tgv-aqst/) (aussi disponible sur data.gouv.fr) |
| Période | janvier 2018 à septembre 2026, données mensuelles |
| Taille | 12 907 lignes, 26 colonnes (une ligne = une liaison pendant un mois) |
| Contenu | trains prévus, annulés, en retard au départ et à l'arrivée, retards moyens, retards de plus de 15, 30 et 60 min, répartition des causes de retard (en %) |

La **régularité** utilisée dans tout le projet est la part des trains qui circulent et arrivent à l'heure :
`1 - trains en retard à l'arrivée / (trains prévus - trains annulés)`.

**Préparation** (`clean_data.py`) : nous avons supprimé les 3 colonnes de commentaires (texte libre) et les
73 lignes sans aucun train prévu. Il reste 12 834 lignes, soit 130 liaisons entre 59 gares.

## Méthodes utilisées

| Méthode | Où dans le projet |
|---|---|
| Exploration et visualisation (évolution, saisons, distributions) | `exploration.ipynb`, onglet **Exploration** |
| Agrégation des données (mois --> liaison, sommes pondérées par le nombre de trains) | `lignesTGV.ipynb`, `calculs_classif.py` |
| ACP et classification K-means des lignes | `clustering.ipynb`, `calculs_classif.py`, onglet **Classification** |
| Graphe du réseau (gares = nœuds, liaisons = arêtes) | `graphe.ipynb`, onglet **Graphe du réseau SNCF** |

## Organisation du dashboard

Le dashboard (Dash) contient 4 onglets, rangés dans l'ordre de lecture conseillé :
**Rapport → Graphe du réseau SNCF → Exploration → Classification**. Le Rapport s'ouvre au lancement de l'application.

| Onglet | Adresse | Ce qu'on y trouve |
|---|---|---|
| **Rapport** (page d'accueil) | `/` | Le rapport du projet : chiffres clés, réponses courtes à la problématique (« Quand ? », « Où ? », « Pourquoi ? ») avec un lien vers l'onglet concerné, puis le détail en 6 sections repliables (contexte, données, graphe, exploration, classification, limites). |
| **Graphe du réseau SNCF** | `/graphe` | Le réseau TGV sous forme de graphe. La taille d'une gare dépend de son trafic et la couleur du niveau de retard (vert = peu, rouge = beaucoup). **Cliquer** sur une gare ou une liaison affiche ses chiffres. |
| **Exploration** | `/exploration` | 4 sous-onglets : évolution dans le temps, saisons, gares, durée du trajet. **Filtres** : période, axe (Sud-Est, Atlantique, Nord, Est, province-province) et, pour les deux premiers sous-onglets, une liaison précise, comparée à la moyenne de toutes les liaisons. |
| **Classification** | `/classification` | Classification des 114 lignes nationales en 3 groupes (ACP + K-means). On peut **cliquer** sur une ligne de la carte ACP ou la choisir dans le menu pour voir sa fiche, puis comparer les groupes avec des boxplot. |

## Installation

Il faut **Python 3.11 ou plus récent** (le projet a été testé avec Python 3.13) et `git`.

```bash
# 1. Récupérer le projet
git clone https://github.com/astridelepine/Projet_AD.git
cd Projet_AD

# 2. Créer et activer un environnement virtuel
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows

# 3. Installer les dépendances
pip install -r requirements.txt
```

## Utilisation

```bash
# Depuis le dossier Projet_AD, avec l'environnement activé
python app.py
```

Ouvrir ensuite le lien généré dans un navigateur. Pour arrêter l'application : `Ctrl + C` dans le terminal.

L'application doit être lancée **depuis le dossier du projet**, car elle lit les données dans `datas/` avec des
chemins relatifs. Le premier chargement peut prendre quelques secondes, le temps de calculer le graphe et la classification.

### Notebooks (facultatif)

Les notebooks contiennent les analyses de départ qui ont servi à construire le dashboard. Ils ne sont pas
nécessaires pour l'utiliser. Ils demandent quelques bibliothèques en plus :

```bash
pip install jupyter seaborn networkx scipy
jupyter notebook
```

## Arborescence

```
Projet_AD/
├── app.py                  # Point d'entrée : barre d'onglets et lancement du dashboard
├── pages/                  # Une page Dash par onglet
│   ├── rapport.py          #   Rapport (page d'accueil "/")
│   ├── graphe.py           #   Graphe du réseau SNCF ("/graphe")
│   ├── exploration.py      #   Exploration
│   └── classification.py   #   Classification des lignes
├── calculs_classif.py      # Calculs de l'ACP et du K-means, utilisés dans Classification et Rapport
├── clean_data.py           # Nettoyage des données brutes
├── assets/                 # Style (CSS), mise en page du graphe (JS), légende du graphe (SVG)
├── datas/
│   ├── regularite-mensuelle-tgv-aqst.csv   # Données brutes (SNCF)
│   ├── clean-regularite-tgv.csv            # Données nettoyées (sortie de clean_data.py)
│   └── lignesTGV.csv                       # Une ligne par liaison (sortie de lignesTGV.ipynb)
├── exploration.ipynb       # Notebooks d'analyse
├── lignesTGV.ipynb
├── clustering.ipynb
├── graphe.ipynb
└── requirements.txt
```

Les fichiers de données nettoyées sont déjà fournis. Pour les recréer à partir des données brutes : lancer
`python clean_data.py`, puis exécuter le notebook `lignesTGV.ipynb`.

## Principaux résultats

- **Quand ?** La ponctualité ne s'améliore pas depuis 2018 : environ 85 % des TGV arrivent à l'heure. Elle baisse
  chaque été, surtout en juin et juillet. Les grèves et les confinements causent surtout des annulations.
- **Où ?** Le réseau est une étoile autour de Paris. Les liaisons de province à province sont les moins régulières
  (80 %), ainsi que l'axe Sud-Est, les Alpes et les liaisons internationales.
- **Pourquoi ?** Il n'y a pas de cause unique : quatre causes pèsent chacune environ un quart des retards. La
  classification fait apparaître trois profils de lignes, et le sens du trajet compte : les trajets vers Paris
  sont moins ponctuels que les départs de Paris.

Les détails, les chiffres et les limites de l'analyse sont dans l'onglet **Rapport** du dashboard.

## Organisation du projet et utilisation de l'IA:

Pour réaliser ce projet nous avons commencé par trouver nos données sur data.gouv. 
Nous avons réflechi au différentes représentations et analyses statistiques qu'on voulait et pouvait faire avec. Nous avons également commencer par visualiser les données dans des jupyter notebook en reprenant certaines parties des TP vus en cours.
Enfin nous nous sommes aidé de Claude pour prendre en main dash et réaliser certaine figures.
