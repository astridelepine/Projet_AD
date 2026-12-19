from dash import html, dcc, register_page
from calculs_classif import fig_k, VAR_EXPLIQUEE, SILHOUETTE_K3

register_page(__name__, path="/", name="Rapport")

ORANGE = "#ff7f0e"   # même couleur que l'onglet actif (assets/style.css)


# =========================================================================================
# Petits éléments de mise en page
# =========================================================================================
def chiffre(valeur, legende):
    """Un grand nombre avec sa légende."""
    return html.Div([
        html.Div(valeur, style={"fontSize": "28px", "fontWeight": "bold", "color": ORANGE}),
        html.Div(legende, style={"color": "#555"}),
    ], style={"flex": "1", "textAlign": "center", "padding": "10px"})


def reponse(question, texte, lien, nom_onglet):
    """Une carte qui répond à une partie de la problématique, avec un lien vers l'onglet concerné."""
    return html.Div([
        html.H3(question, style={"marginTop": 0, "color": ORANGE}),
        html.P(texte),
        dcc.Link(f"Voir l'onglet {nom_onglet} →", href=lien),
    ], style={"flex": "1", "padding": "14px", "border": "1px solid #e3e2de", "borderRadius": "8px",
              "background": "white"})


def section(titre, paragraphes, en_plus=None):
    """Une section repliable : on clique sur le titre pour l'ouvrir ou la fermer.
    paragraphes : liste de textes, un par paragraphe. en_plus : élément ajouté à la fin (ex. un tableau)."""
    contenu = [html.P(p, style={"lineHeight": "1.6"}) for p in paragraphes]
    if en_plus is not None:
        contenu.append(en_plus)
    return html.Details([
        html.Summary(titre, style={"fontSize": "18px", "fontWeight": "bold", "cursor": "pointer",
                                   "padding": "8px 0"}),
        html.Div(contenu, style={"padding": "0 10px 10px 20px"}),
    ], style={"borderBottom": "1px solid #e3e2de"})

def tableau(entetes, lignes, couleurs=None, texte=False):
    """texte=True : toutes les colonnes alignées à gauche (tableaux de texte)."""
    cellule = {"padding": "8px 12px", "borderBottom": "1px solid #e3e2de",
               "whiteSpace": "normal" if texte else "nowrap"}
    def align(i):
        return "left" if (i == 0 or texte) else "right"
    tete = html.Tr([html.Th(e, style={**cellule, "background": "#f3f2ee", "textAlign": align(i)})
                    for i, e in enumerate(entetes)])
    corps = []
    for n, ligne in enumerate(lignes):
        cases = []
        for i, valeur in enumerate(ligne):
            style = {**cellule, "textAlign": align(i)}
            if i == 0 and couleurs:
                valeur = [html.Span("●  ", style={"color": couleurs[n]}), valeur]
            cases.append(html.Td(valeur, style=style))
        corps.append(html.Tr(cases))
    return html.Table([html.Thead(tete), html.Tbody(corps)],
                      style={"borderCollapse": "collapse", "background": "white",
                             "margin": "10px 0 15px", "border": "1px solid #e3e2de"})

# =========================================================================================
# Textes du rapport : un texte par paragraphe
# =========================================================================================
CONTEXTE = [
    "Le TGV transporte chaque année des millions de voyageurs, et sa ponctualité est un sujet qui revient "
    "souvent dans le débat public. Pour un voyageur, un retard peut faire manquer une correspondance ; pour "
    "la SNCF, c'est un indicateur de qualité suivi de près.",
    "Nous avons utilisé les données ouvertes « Régularité mensuelle TGV par liaisons », publiées par SNCF "
    "Voyageurs et l'Autorité de la qualité de service dans les transports. Elles couvrent la période de "
    "janvier 2018 à septembre 2026 et donnent, pour chaque mois et chaque liaison, le nombre de trains prévus "
    "et annulés, le nombre de trains en retard, la durée des retards et la part de chaque cause de retard.",
    "Pour la SNCF, un train est à l'heure si son retard à l'arrivée est inférieur à 5 minutes pour un trajet "
    "de moins de 1h30, à 10 minutes pour un trajet de 1h30 à 3h, et à 15 minutes au-delà. La régularité est "
    "la part des trains arrivés à l'heure parmi ceux qui ont circulé.",
]

DONNEES = [
    "Le fichier compte 12 907 lignes, une par mois et par liaison, soit 130 liaisons entre 59 gares. Une "
    "liaison a un sens : Lyon → Paris et Paris → Lyon sont deux liaisons différentes.",
    "Nous avons supprimé les 73 lignes où aucun train n'était prévu, presque toutes au printemps 2020 pendant "
    "le confinement. Pour calculer la régularité d'un mois, d'une saison ou d'une gare, nous additionnons les "
    "trains en retard et les trains circulés avant de diviser : faire la moyenne des régularités donnerait "
    "autant de poids à une petite liaison qu'à Paris-Lyon. Les mois de mars à juin 2020, où presque aucun "
    "train ne circulait, sont exclus des comparaisons entre saisons.",
    "Pour la classification, nous avons construit un second tableau avec une ligne par liaison, qui résume "
    "ses indicateurs sur toute la période. Ces variables ont été calculées à partir du jeu de données initial "
    "selon la méthode indiquée dans le tableau suivant :",
]

GRAPHE = [
    "L'onglet Graphe du réseau représente le réseau sous forme de graphe. Chaque nœud est une gare, dont la taille "
    "dépend du nombre de trains au départ. Chaque flèche est une liaison : son épaisseur dépend du nombre de "
    "trains, sa longueur de la durée du trajet, et sa couleur du retard moyen au départ par train.",
    "Le réseau a une forme d'étoile centrée sur Paris. Paris Lyon (50 liaisons) et Paris Montparnasse (32) "
    "concentrent la plupart des liaisons, et 44 gares sur 59 ne sont reliées qu'à une seule autre gare. "
    "Seules quelques liaisons de province à province relient les branches de l'étoile entre elles.",
    "Les gares où les retards au départ sont les plus importants se situent sur l'axe Sud-Est et vers les "
    "Alpes (Italie, Mâcon, Valence, Chambéry), ainsi qu'à Lyon Part-Dieu et Marne-la-Vallée. Le graphe "
    "montre où se trouvent les difficultés, mais pas quand ni pourquoi : c'est le rôle des parties suivantes.",
]

EXPLORATION = [
    "L'onglet Exploration présente les résultats en quatre sous-onglets : évolution dans le temps, saisons, gares et "
    "durée du trajet. Trois filtres permettent d'affiner l'analyse : la période, l'axe (Sud-Est, Atlantique, "
    "Nord, Est ou liaisons de province à province) et, pour les deux premiers sous-onglets, une liaison précise. "
    "Quand une liaison est choisie, sa régularité est affichée à côté de celle de l'ensemble des liaisons, ce qui "
    "permet de voir tout de suite si elle fait mieux ou moins bien que la moyenne.",
    "Hors confinement, la régularité moyenne est de 85,3 % : environ un TGV sur sept arrive en retard, et 3 % "
    "des trains prévus sont annulés. Cette régularité reste stable depuis 2018, sans amélioration. Les pics "
    "d'annulation correspondent à des événements connus, comme la grève SNCF du printemps 2018, les grèves "
    "contre la réforme des retraites ou les confinements. Une grève fait annuler des trains, mais ceux qui "
    "circulent restent globalement à l'heure. L'année 2021, avec moins de trains sur le réseau, est la plus "
    "régulière, ce qui suggère que la charge du réseau joue sur la ponctualité.",
    "Quatre causes de retard ont un poids comparable : les causes externes (météo, obstacles, intrusions), "
    "l'infrastructure, la gestion du trafic et le matériel roulant. Il n'y a donc pas de cause unique. La part "
    "des causes liées aux voyageurs, comme l'affluence ou les correspondances, augmente depuis 2021. En 2026, "
    "la répartition change brutalement, ce qui ressemble davantage à un changement de méthode de classement "
    "qu'à un phénomène réel.",
    "La saison joue un rôle net : juin et juillet sont les pires mois presque chaque année, avec environ 82 % "
    "de régularité, tandis que mars est le meilleur avec 88 %. Cette différence est statistiquement "
    "significative (test de Kruskal-Wallis). L'affluence des vacances, la chaleur et les travaux d'été sont "
    "des explications possibles, que les données ne permettent pas de départager.",
    "Le filtre par axe montre que tous les axes ne sont pas touchés de la même façon. Les liaisons de province à "
    "province sont les moins régulières (80,4 %), loin devant l'axe Nord (84,2 %), tandis que les axes Sud-Est, "
    "Est et Atlantique se situent autour de 86 %. La baisse de l'été est aussi très inégale : entre le printemps "
    "et l'été, la régularité perd environ 6 points sur l'axe Sud-Est et sur les liaisons de province à province, "
    "mais seulement 3 points sur l'axe Atlantique.",
    "À l'échelle d'une seule liaison, les chiffres mensuels sont beaucoup plus irréguliers : une petite liaison "
    "compte peu de trains par mois, et quelques retards suffisent à faire chuter sa régularité. Il faut donc "
    "regarder la tendance générale et la comparaison avec l'ensemble des liaisons plutôt que chaque pic. Par "
    "exemple, Lyon Part-Dieu → Paris Lyon atteint 88,6 % de régularité, au-dessus de la moyenne de 85,3 %, "
    "alors que la liaison Italie → Paris Lyon plafonne à 67 %.",
    "Enfin, plus un trajet est long, plus le retard moyen en minutes est élevé. La régularité, elle, ne baisse "
    "presque pas, car le retard toléré augmente avec la durée du trajet.",
]

CLASSIFICATION = [
    "Chacune des 114 lignes nationales est décrite par 16 indicateurs : fréquentation, durée du trajet, "
    "retards au départ et à l'arrivée, gros retards, annulations et causes.",
    "Le nombre de trains est passé au logarithme, car quelques lignes ont énormément de trains, puis toutes "
    "les variables sont normalisées pour peser autant les unes que les autres. "
    "Deux indicateurs sont retirés avant l'ACP et le k-means, car ils répètent une information déjà présente : "
    "la part des causes « voyageurs », puisque les six parts de causes font toujours 100 %, et le taux de retards "
    "de plus de 30 minutes, très lié aux taux de plus de 15 et de 60 minutes (le garder surpondérerait la dimension « retard »).",
    "L'algorithme k-means regroupe les lignes qui se ressemblent, et une analyse en composantes principales (ACP) "
    f"permet de les représenter sur une carte en deux dimensions résumant {VAR_EXPLIQUEE:.0f} % de l'information.",
    "Pour choisir le nombre de groupes, nous avons regardé l'inertie (méthode du coude) et la silhouette. "
    f"Il n'y a ni coude net, ni silhouette élevée (≈ {SILHOUETTE_K3:.2f} pour k = 3) : les lignes forment plutôt un "
    "continuum que des groupes bien séparés. Nous avons retenu k = 3, le découpage le plus simple à "
    "interpréter.",
]

CLASSIFICATION_FIN = [
    "Les lignes les plus fiables partent et arrivent souvent à l'heure, et leurs trains en retard ont rarement "
    "un long retard. Leurs retards sont plus souvent attribués au matériel roulant et à la gestion en gare. "
    "34 de ces 43 lignes sont des trajets au départ de Paris.",
    "Les lignes les moins ponctuelles sont des trajets courts, de moins de deux heures en moyenne. Les retards y "
    "sont fréquents mais pas particulièrement longs, et plus souvent dus à la gestion du trafic et aux voyageurs. "
    "Aucune de ces lignes ne part de Paris : ce sont des trajets vers Paris ou entre villes de province.",
    "Le troisième groupe rassemble les trajets les plus longs, près de quatre heures en moyenne. Quand un train y "
    "est en retard, le retard est long (45 minutes en moyenne), et les causes externes y pèsent davantage.",
]

LIMITES = [
    "Les données sont agrégées par mois : nous ne voyons ni les trains un par un, ni les jours précis des "
    "incidents, et les explications proposées restent des hypothèses. Les causes de retard sont celles "
    "déclarées par la SNCF, et leur classement semble avoir changé en 2026. Un même TGV peut aussi compter "
    "dans plusieurs liaisons : nos chiffres servent à comparer, pas à retrouver la régularité officielle "
    "nationale. Enfin, les groupes de la classification sont peu séparés et l'année 2026 est incomplète.",
    "Pour aller plus loin, il serait intéressant de croiser ces données avec la météo, d'ajouter la "
    "fréquentation en nombre de voyageurs, ou d'étudier les liaisons dont les retards évoluent en même temps "
    "pour repérer les portions de voie communes.",
]

TABLEAU_AGREGATION = tableau(
    ["Variable (par liaison)", "Agrégation sur 2018-2026"],
    [["Nombre de circulations prévues", "Somme sur les mois"],
     ["Durée du trajet", "Moyenne simple des mois"],
     ["Taux d'annulation et de retard", "Somme des trains concernés / somme des circulations prévues"],
     ["Retard moyen au départ et à l'arrivée",
      "Moyenne des mois pondérée par le nombre de trains en retard (2 mois à valeurs négatives exclus)"],
     ["Parts des 6 causes de retard",
      "Moyenne des mois pondérée par le nombre de trains en retard (mois où toutes les causes sont à 0 % exclus)"]],
    texte=True,
)

TABLEAU_GROUPES = tableau(
    ["Groupe", "Lignes", "Ponctualité", "Durée moyenne", "Retards > 15 min"],
    [["Lignes les plus fiables, peu de longs retards", "43", "85,4 %", "1h57", "7,4 %"],
     ["Lignes les moins ponctuelles, retards fréquents", "29", "78,8 %", "1h55", "11,3 %"],
     ["Lignes peu fréquentées, retards peu fréquents mais longs", "42", "82,9 %", "3h52", "13,2 %"]],
    couleurs=["#2ca02c", "#d62728", "#1f77b4"],   # mêmes couleurs que l'onglet Classification
)


# =========================================================================================
# Mise en page
# =========================================================================================
layout = html.Div([
    html.H1("Ponctualité des TGV en France (2018 - 2026)"),
    html.P("Astrid Delépine, Aurélien Pellegrini, Emilie Suchet",
           style={"color": "#666", "marginTop": "-10px"}),

    # Problématique
    html.Div(
    html.P(
        [
            html.B("Problématique : "),
            "quand, où et pourquoi les TGV sont-ils en retard ?",
        ],
        style={"fontSize": "20px", "margin": 0},
    ),
    style={
        "borderLeft": f"5px solid {ORANGE}",
        "padding": "10px 15px",
        "background": "white",
        "margin": "15px 0",
    },
),


    # Chiffres clés
    html.Div([
        chiffre("85,3 %", "des TGV arrivent à l'heure"),
        chiffre("3 %", "des trains prévus sont annulés"),
        chiffre("130", "liaisons entre 59 gares"),
        chiffre("2018 - 2026", "données mensuelles SNCF"),
    ], style={"display": "flex", "gap": "10px", "margin": "10px 0 20px"}),

    # Réponses à la problématique
    html.H2("En bref"),
    html.Div([
        reponse("Quand ?",
                "La ponctualité ne s'améliore pas depuis 2018. Chaque été, surtout en juin et juillet, elle "
                "baisse. Les grèves et les confinements provoquent surtout des annulations.",
                "/exploration", "Exploration"),
        reponse("Où ?",
                "Le réseau est une étoile autour de Paris. Les difficultés se concentrent sur l'axe Sud-Est, "
                "vers les Alpes, à l'international et sur les liaisons de province à province (80 % "
                "de régularité contre 85 % en moyenne).",
                "/graphe", "Graphe du réseau"),
        reponse("Pourquoi ?",
                "Il n'y a pas de cause unique : quatre causes pèsent chacune environ un quart des retards. Le sens "
                "du trajet compte : les trajets vers Paris sont moins ponctuels que les départs de Paris.",
                "/classification", "Classification"),
    ], style={"display": "flex", "gap": "15px", "marginBottom": "25px"}),

    # Détail du rapport, en sections repliables
    html.H2("Le rapport en détail"),
    html.P("Cliquez sur un titre pour ouvrir ou fermer la section.", style={"color": "#666"}),
    section("1. Contexte", CONTEXTE),
    section("2. Les données et leur préparation", DONNEES, en_plus=TABLEAU_AGREGATION),
    section("3. Le graphe du réseau", GRAPHE),
    section("4. Exploration des données", EXPLORATION),
    section("5. Classification des lignes", CLASSIFICATION,
        en_plus=html.Div([dcc.Graph(figure=fig_k), TABLEAU_GROUPES] +
                         [html.P(p, style={"lineHeight": "1.6"}) for p in CLASSIFICATION_FIN])),
    section("6. Limites et pistes", LIMITES),
])