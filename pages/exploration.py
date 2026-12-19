from dash import html, dcc, register_page, callback, Input, Output
import pandas as pd
import plotly.express as px

register_page(__name__, path="/exploration", name="Exploration")

# =========================================================================================
# 1. Chargement et préparation des données (fait une seule fois, au démarrage)
# =========================================================================================
df = pd.read_csv("datas/clean-regularite-tgv.csv", sep=";", index_col=0)

df["trains_circulés"] = df["Nombre de circulations prévues"] - df["Nombre de trains annulés"]
df["regularité"] = 1 - df["Nombre de trains en retard à l'arrivée"] / df["trains_circulés"]
df["date"] = pd.to_datetime(df["Date"])
df["annee"] = df["date"].dt.year
df["mois"] = df["date"].dt.month
saisons = {12: "Hiver", 1: "Hiver", 2: "Hiver",
           3: "Printemps", 4: "Printemps", 5: "Printemps",
           6: "Été", 7: "Été", 8: "Été",
           9: "Automne", 10: "Automne", 11: "Automne"}
df["saison"] = df["mois"].map(saisons)
df["liaison"] = df["Gare de départ"] + " --> " + df["Gare d'arrivée"]
df["covid"] = df["Date"].isin(["2020-03", "2020-04", "2020-05", "2020-06"])

# Axe TGV : on le déduit de la gare parisienne de la liaison
axes_paris = {"PARIS LYON": "Sud-Est", "PARIS MONTPARNASSE": "Atlantique",
              "PARIS VAUGIRARD": "Atlantique", "PARIS EST": "Est", "PARIS NORD": "Nord"}
gare_paris = df["Gare de départ"].where(df["Gare de départ"].isin(axes_paris), df["Gare d'arrivée"])
df["axe"] = gare_paris.map(axes_paris).fillna("Province-Province")

# Nombre de trains en retard pour chaque cause (le fichier donne des pourcentages)
causes = {
    "Prct retard pour causes externes": "Externes (météo, obstacles...)",
    "Prct retard pour cause infrastructure": "Infrastructure",
    "Prct retard pour cause gestion trafic": "Gestion du trafic",
    "Prct retard pour cause matériel roulant": "Matériel roulant",
    "Prct retard pour cause gestion en gare et réutilisation de matériel": "Gestion en gare",
    "Prct retard pour cause prise en compte voyageurs (affluence, gestions PSH, correspondances)": "Voyageurs",
}
for colonne, nom in causes.items():
    df[nom] = df[colonne] / 100 * df["Nombre de trains en retard à l'arrivée"]

annee_min, annee_max = int(df["annee"].min()), int(df["annee"].max())


# =========================================================================================
# 2. Fonctions qui fabriquent les graphiques à partir des données filtrées
# =========================================================================================
def regularite(d):
    """Régularité d'un ensemble de lignes : on additionne les trains avant de diviser."""
    return 1 - d["Nombre de trains en retard à l'arrivée"].sum() / d["trains_circulés"].sum()


def partie_temps(d, reference=None):
    """reference : données de toutes les liaisons, pour comparer quand une seule liaison est choisie."""
    par_mois = d.groupby("date")[["Nombre de trains en retard à l'arrivée", "trains_circulés",
                                  "Nombre de trains annulés", "Nombre de circulations prévues"]].sum()
    par_mois["Régularité"] = 1 - par_mois["Nombre de trains en retard à l'arrivée"] / par_mois["trains_circulés"]
    par_mois["Taux d'annulation"] = par_mois["Nombre de trains annulés"] / par_mois["Nombre de circulations prévues"]
    fig_mois = px.line(par_mois, y=["Régularité", "Taux d'annulation"],
                       title="Régularité et taux d'annulation par mois")
    if reference is not None:
        # Ajout de la régularité de toutes les liaisons, en pointillés, pour comparer
        ref = reference.groupby("date")[["Nombre de trains en retard à l'arrivée", "trains_circulés"]].sum()
        ref_regularite = 1 - ref["Nombre de trains en retard à l'arrivée"] / ref["trains_circulés"]
        fig_mois.add_scatter(x=ref_regularite.index, y=ref_regularite, name="Régularité (toutes les liaisons)",
                             line=dict(color="grey", dash="dot"))
    fig_mois.update_layout(yaxis_tickformat=".0%", yaxis_title="", xaxis_title="", legend_title="")

    causes_annee = d.groupby("annee")[list(causes.values())].sum()
    causes_pct = causes_annee.div(causes_annee.sum(axis=1), axis=0) * 100
    fig_causes = px.bar(causes_pct, title="Part de chaque cause dans les retards (%)")
    fig_causes.update_layout(yaxis_title="%", xaxis_title="", legend_title="cause")

    return [
        dcc.Graph(figure=fig_mois),
        html.P("Sur l'ensemble du réseau, la régularité reste autour de 85 % sans s'améliorer depuis 2018. "
               "Les pics d'annulation correspondent aux grèves et aux confinements."),
        dcc.Graph(figure=fig_causes),
        html.P("Quatre causes ont un poids comparable. La répartition de 2026 change brutalement : "
               "probable changement de méthode de classement."),
    ]


def partie_saisons(d):
    d = d[~d["covid"]]   # mars-juin 2020 exclus : presque pas de trains
    tableau = d.groupby(["annee", "mois"])[["Nombre de trains en retard à l'arrivée", "trains_circulés"]].sum()
    tableau["regularite"] = 1 - tableau["Nombre de trains en retard à l'arrivée"] / tableau["trains_circulés"]
    fig_heatmap = px.imshow(tableau["regularite"].unstack("mois"), text_auto=".0%",
                            color_continuous_scale="RdYlGn", aspect="auto",
                            title="Régularité par année et par mois")
    fig_heatmap.update_yaxes(dtick=1)

    ordre = ["Hiver", "Printemps", "Été", "Automne"]
    fig_saisons = px.box(d, x="saison", y="regularité", category_orders={"saison": ordre},
                         title="Régularité d'une liaison sur un mois, selon la saison")
    fig_saisons.update_layout(yaxis_tickformat=".0%", yaxis_range=[0.4, 1])

    return [
        dcc.Graph(figure=fig_heatmap),
        dcc.Graph(figure=fig_saisons),
        html.P("Sur l'ensemble du réseau, juin et juillet sont les pires mois presque chaque année "
               "et le printemps est le meilleur (différence significative, test de Kruskal-Wallis)."),
    ]


def partie_gares(d):
    depart = d[["Gare de départ", "liaison"]].rename(columns={"Gare de départ": "gare"})
    arrivee = d[["Gare d'arrivée", "liaison"]].rename(columns={"Gare d'arrivée": "gare"})
    nb_liaisons = pd.concat([depart, arrivee]).groupby("gare")["liaison"].nunique()
    fig_gares = px.bar(nb_liaisons.sort_values(ascending=False).head(15).sort_values(), orientation="h",
                       title="Les 15 gares avec le plus de liaisons")
    fig_gares.update_layout(xaxis_title="nombre de liaisons", yaxis_title="", showlegend=False)
    return [
        dcc.Graph(figure=fig_gares),
        html.P("Le réseau est une étoile autour de Paris : sur l'ensemble des données, "
               "44 gares sur 59 n'ont qu'un seul aller-retour."),
    ]


def partie_duree(d):
    par_liaison = d[~d["covid"]].groupby("liaison").agg(
        duree=("Durée moyenne du trajet", "median"),
        retard_moyen=("Retard moyen de tous les trains à l'arrivée", "median"),
        axe=("axe", "first"),
    )
    fig_duree = px.scatter(par_liaison, x="duree", y="retard_moyen", color="axe",
                           hover_name=par_liaison.index,
                           title="Durée du trajet et retard moyen à l'arrivée (une liaison = un point)")
    fig_duree.update_layout(xaxis_title="durée du trajet (min)", yaxis_title="retard moyen (min)")
    return [
        dcc.Graph(figure=fig_duree),
        html.P("Plus le trajet est long, plus le retard moyen est grand. La régularité, elle, "
               "ne baisse pas : le retard toléré augmente avec la durée du trajet."),
    ]


def chiffre(titre, valeur):
    """Une petite carte avec un grand nombre et sa légende."""
    return html.Div([html.Div(valeur, style={"fontSize": "26px", "fontWeight": "bold"}),
                     html.Div(titre, style={"color": "#666"})],
                    style={"padding": "10px 20px", "border": "1px solid #ddd", "borderRadius": "8px"})


# =========================================================================================
# 3. Mise en page : filtres, chiffres clés, onglets, zone d'affichage
# =========================================================================================
layout = html.Div([
    html.H1("Exploration des données"),

    # Filtres communs à tous les onglets
    html.Div([
        html.Div([
            html.Label("Période"),
            dcc.RangeSlider(id="explo-annees", min=annee_min, max=annee_max, step=1,
                            value=[annee_min, annee_max],
                            marks={a: str(a) for a in range(annee_min, annee_max + 1)}),
        ], style={"flex": "3"}),
        html.Div([
            html.Label("Axe"),
            dcc.Dropdown(id="explo-axe", value="Tous", clearable=False,
                         options=["Tous"] + sorted(df["axe"].unique())),
        ], style={"flex": "1"}),
        html.Div([
            html.Label("Liaison (onglets Évolution et Saisons)"),
            dcc.Dropdown(id="explo-liaison", placeholder="Toutes les liaisons",
                         options=sorted(df["liaison"].unique())),
        ], style={"flex": "2"}),
    ], style={"display": "flex", "gap": "30px", "marginBottom": "20px"}),

    # Chiffres clés (mis à jour selon les filtres)
    html.Div(id="explo-chiffres", style={"display": "flex", "gap": "15px", "marginBottom": "20px"}),

    # Onglets : un par question
    dcc.Tabs(id="explo-onglet", value="temps", children=[
        dcc.Tab(label="Évolution dans le temps", value="temps"),
        dcc.Tab(label="Saisons", value="saisons"),
        dcc.Tab(label="Gares", value="gares"),
        dcc.Tab(label="Durée du trajet", value="duree"),
    ]),
    html.Div(id="explo-contenu", style={"marginTop": "20px"}),
])


# =========================================================================================
# 4. Interaction : à chaque changement de filtre ou d'onglet, on recalcule l'affichage
# =========================================================================================
@callback(
    Output("explo-liaison", "options"),
    Output("explo-liaison", "value"),
    Input("explo-axe", "value"),
)
def liaisons_de_l_axe(axe):
    """Quand on change d'axe, le menu des liaisons ne propose que les liaisons de cet axe."""
    if axe == "Tous":
        return sorted(df["liaison"].unique()), None
    return sorted(df.loc[df["axe"] == axe, "liaison"].unique()), None


@callback(
    Output("explo-chiffres", "children"),
    Output("explo-contenu", "children"),
    Input("explo-annees", "value"),
    Input("explo-axe", "value"),
    Input("explo-liaison", "value"),
    Input("explo-onglet", "value"),
)
def mettre_a_jour(annees, axe, liaison, onglet):
    # 1) On filtre les données selon la période et l'axe choisis
    d = df[(df["annee"] >= annees[0]) & (df["annee"] <= annees[1])]
    if axe != "Tous":
        d = d[d["axe"] == axe]
    reference = d                      # toutes les liaisons de l'axe, pour comparer
    # La liaison ne s'applique qu'aux onglets Évolution et Saisons
    # (les onglets Gares et Durée comparent des liaisons entre elles)
    if liaison and onglet in ("temps", "saisons"):
        d = d[d["liaison"] == liaison]

    # Si aucune donnée ne correspond aux filtres, on l'indique au lieu de faire planter la page
    if d.empty:
        return [], html.P("Aucune donnée pour ces filtres : élargissez la période ou changez de liaison.",
                          style={"color": "#c00"})

    # 2) Les chiffres clés
    d_hors_covid = d[~d["covid"]]
    chiffres = [
        chiffre("Régularité (hors Covid)", f"{regularite(d_hors_covid):.1%}"),
        chiffre("Taux d'annulation",
                f"{d['Nombre de trains annulés'].sum() / d['Nombre de circulations prévues'].sum():.1%}"),
        chiffre("Trains prévus", f"{d['Nombre de circulations prévues'].sum():,}".replace(",", " ")),
        chiffre("Liaisons", d["liaison"].nunique()),
    ]

    # 3) Le contenu de l'onglet choisi
    if onglet == "temps":
        contenu = partie_temps(d, reference if liaison else None)
    elif onglet == "saisons":
        contenu = partie_saisons(d)
    elif onglet == "gares":
        contenu = partie_gares(d)
    else:
        contenu = partie_duree(d)

    if liaison and onglet in ("temps", "saisons"):
        contenu = [html.H3(f"Liaison : {liaison}")] + contenu
    elif liaison:
        contenu = [html.P("Le choix d'une liaison ne s'applique pas à cet onglet, qui compare les liaisons "
                          "entre elles.", style={"color": "#666"})] + contenu
    return chiffres, contenu
