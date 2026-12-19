from dash import html, dcc, register_page, callback, Input, Output, no_update
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

register_page(__name__, path="/analysis", name="Analyse")

# =========================================================================================
# 1. Données et calculs (faits une seule fois, au démarrage)
#    Une ligne du tableau = une ligne TGV (ex. LYON PART DIEU -> PARIS LYON), données 2018-2026
# =========================================================================================
df = pd.read_csv("datas/lignesTGV.csv", index_col=[0, 1])
df_nat = df[df["Service"] == "National"].drop(columns="Service")   # 114 lignes nationales
noms = [f"{a} → {b}" for a, b in df_nat.index]
df_nat.index = noms
df_nat["Ponctualité"] = 1 - df_nat["Taux d'annulation"] - df_nat["Taux de retard à l'arrivée"]

# Préparation : 
# - log du nombre de trains (très asymétrique)
# - variable 'Cause voyageurs' éliminée (somme à 1 avec les autres causes, donc colinéarité)
# - idem pour la variable Taux de retard > 30min' éliminée
# - normalisation
X = df_nat.drop(columns="Ponctualité").copy()
X = X.drop(columns=['Cause voyageurs', 'Taux de retard > 30min'])
X["Nombre de circulations prévues"] = np.log(X["Nombre de circulations prévues"])
X = (X - X.mean()) / X.std()

# ACP (pour dessiner les lignes en 2D) et k-means (pour former les groupes)
pca = PCA(n_components=2).fit(X)
coords = pca.transform(X)
var = pca.explained_variance_ratio_ * 100
# Le signe d'un axe d'ACP est arbitraire : on l'oriente pour que la droite et le haut = plus de retards
if np.corrcoef(coords[:, 0], X["Taux de retard > 60min"])[0, 1] < 0:
    coords[:, 0] = -coords[:, 0]
if np.corrcoef(coords[:, 1], X["Taux de retard à l'arrivée"])[0, 1] < 0:
    coords[:, 1] = -coords[:, 1]
df_nat["PC1"], df_nat["PC2"] = coords[:, 0], coords[:, 1]
df_nat["Groupe"] = KMeans(n_clusters=3, n_init=20, random_state=0).fit_predict(X).astype(str)

# Choix du nombre de groupes : inertie et silhouette pour k = 2 à 8
k_values = list(range(2, 9))
inertie, silhouette = [], []
for k in k_values:
    km = KMeans(n_clusters=k, n_init=20, random_state=0).fit(X)
    inertie.append(km.inertia_)
    silhouette.append(silhouette_score(X, km.labels_))

# Nom, couleur et description de chaque groupe (interprétation des moyennes de chaque groupe)
GROUPES = {
    "0": {"nom": "Lignes les moins ponctuelles, retards fréquents", "couleur": "#d62728",
          "texte": "Les retards sont fréquents sur ces lignes. "
          "En revanche, la durée des retards n'est pas particulièrement longue par rapport aux autres groupes."
          "La part des causes voyageurs et gestion du trafic est plus importante dans ce groupe que dans les autres."},
    "1": {"nom": "Lignes peu fréquentées, retards peu fréquents mais longs", "couleur": "#1f77b4",
          "texte": "Lignes les moins fréquentées, avec des trajets longs. Peu de trains en retard, mais quand ils le sont, \
              le retard est long. Les causes externes sont plus importantes dans ce groupe."},
    "2": {"nom": "Lignes les plus fiables, peu de longs retards", "couleur": "#2ca02c",
          "texte": "Les trains partent et arrivent souvent à l'heure, et "
          "les trains en retard, ont rarement un long retard. "
          "Les retards sont plus souvent attribués au matériel roulant ou à la gestion en gare."},
}
COULEURS = {g: GROUPES[g]["couleur"] for g in GROUPES}
df_nat["Nom du groupe"] = df_nat["Groupe"].map(lambda g: GROUPES[g]["nom"])

# Familles de variables pour l'onglet de comparaison
FAMILLES = {
    "Fréquentation et durée": ["Nombre de circulations prévues", "Durée du trajet"],
    "Retards au départ et à l'arrivée": ["Taux de retard au départ", "Retard moyen au départ",
                                         "Taux de retard à l'arrivée", "Retard moyen à l'arrivée"],
    "Gros retards et annulations": ["Taux de retard > 15min", "Taux de retard > 30min",
                                    "Taux de retard > 60min", "Taux d'annulation"],
    "Causes des retards (%)": ["Causes externes", "Cause infrastructure", "Cause gestion trafic",
                               "Cause matériel roulant", "Cause gestion en gare", "Cause voyageurs"],
}


# =========================================================================================
# 2. Petits éléments d'affichage
# =========================================================================================
def carte_groupe(g):
    """Une carte de résumé pour un groupe : nom, nombre de lignes, chiffres clés, description."""
    d = df_nat[df_nat["Groupe"] == g]
    info = GROUPES[g]
    return html.Div([
        html.H4(info["nom"], style={"color": info["couleur"], "marginTop": 0}),
        html.P(f"{len(d)} lignes · ponctualité {d['Ponctualité'].mean():.1%} · "
               f"trajet moyen {d['Durée du trajet'].mean():.0f} min",
               style={"fontWeight": "bold"}),
        html.P(info["texte"]),
    ], style={"flex": "1", "padding": "12px", "border": f"2px solid {info['couleur']}", "borderRadius": "8px"})


def fiche_ligne(nom):
    """Tableau : valeurs d'une ligne, comparées à la moyenne de son groupe et de toutes les lignes."""
    ligne = df_nat.loc[nom]
    groupe = df_nat[df_nat["Groupe"] == ligne["Groupe"]]
    variables = [("Ponctualité", "%"), ("Durée du trajet", "min"), ("Nombre de circulations prévues", ""),
                 ("Taux de retard à l'arrivée", "%"), ("Retard moyen à l'arrivée", "min"),
                 ("Taux de retard > 30min", "%"), ("Taux d'annulation", "%")]

    def fmt(v, unite):
        return f"{v:.1%}" if unite == "%" else f"{v:,.0f} {unite}".replace(",", " ")

    lignes_tableau = [html.Tr([html.Th(t) for t in ["", "Cette ligne", "Moyenne du groupe", "Toutes les lignes"]])]
    for var_nom, unite in variables:
        lignes_tableau.append(html.Tr([html.Td(var_nom), html.Td(fmt(ligne[var_nom], unite)),
                                       html.Td(fmt(groupe[var_nom].mean(), unite)),
                                       html.Td(fmt(df_nat[var_nom].mean(), unite))]))
    causes = FAMILLES["Causes des retards (%)"]
    cause_principale = ligne[causes].astype(float).idxmax()
    return html.Div([
        html.H4(nom),
        html.P(["Groupe : ", html.B(ligne["Nom du groupe"], style={"color": COULEURS[ligne["Groupe"]]}),
                f" · cause de retard la plus fréquente : {cause_principale.lower()}"]),
        html.Table(lignes_tableau, style={"borderSpacing": "15px 4px"}),
    ])


# Figure de l'onglet « Méthode » (ne dépend d'aucun choix : calculée une fois)
fig_k = go.Figure()
fig_k.add_bar(x=k_values, y=inertie, name="Inertie", marker_color="steelblue", opacity=0.6)
fig_k.add_scatter(x=k_values, y=silhouette, name="Silhouette", yaxis="y2",
                  line=dict(color="darkorange"), mode="lines+markers")
fig_k.update_layout(title="Choix du nombre de groupes : inertie et silhouette", template="plotly_white",
                    xaxis_title="nombre de groupes k", yaxis_title="inertie",
                    yaxis2=dict(title="silhouette", overlaying="y", side="right", range=[0, 0.5]),
                    width=600,height=450)


# =========================================================================================
# 3. Mise en page
# =========================================================================================
layout = html.Div([
    html.H1("Classification des lignes TGV"),
    html.P("Chaque ligne TGV nationale (114 lignes) est décrite par 14 indicateurs calculés sur 2018-2026 : "
           "fréquentation, durée, retards, annulations et causes des retards. "
           "L'algorithme k-means regroupe les lignes qui se ressemblent en 3 groupes."),

    html.Div([carte_groupe(g) for g in ["2", "0", "1"]],
             style={"display": "flex", "gap": "15px", "marginBottom": "20px"}),

    dcc.Tabs(id="clust-onglet", value="carte", children=[
        dcc.Tab(label="Carte des lignes", value="carte", children=[
            html.Div([
                html.Label("Couleur des points"),
                dcc.RadioItems(id="clust-couleur", value="Groupe", inline=True,
                               options=["Groupe", "Ponctualité"]),
            ], style={"margin": "15px 0"}),
        
            html.Div([
                # Colonne de gauche : ACP + légende de lecture
                html.Div([
                    dcc.Graph(id="clust-figure-carte"),
                    html.P("Lecture : deux lignes proches sur la carte ont des profils de retard proches. "
                           "Vers la droite, les retards de plus de 15 min et les retards longs augmentent. "
                           "Vers le haut, les trains sont plus souvent en retard au départ et à l'arrivée."),
                ], style={"flex": "3", "minWidth": "0"}),
        
                # Colonne de droite : menu déroulant, puis tableau
                html.Div([
                    html.Label("Rechercher une ligne"),
                    dcc.Dropdown(id="clust-ligne", options=sorted(noms),
                                 placeholder="Tapez le nom d'une gare..."),
                    html.Div(id="clust-fiche", style={"marginTop": "15px"}),
                ], style={"flex": "2", "minWidth": "0"}),
            ], style={"display": "flex", "gap": "30px", "alignItems": "flex-start"}),
        ]),
        dcc.Tab(label="Comparer les groupes", value="comparer", children=[
            html.Div([html.Label("Indicateurs à comparer"),
                      dcc.Dropdown(id="clust-famille", options=list(FAMILLES), clearable=False,
                                   value="Gros retards et annulations")],
                     style={"width": "400px", "margin": "15px 0"}),
            dcc.Graph(id="clust-figure-boites"),
            html.P("Chaque boîte montre la répartition d'un indicateur dans un groupe : "
                   "le trait central est la médiane, la boîte contient la moitié des lignes."),
        ]),
        dcc.Tab(label="Méthode", value="methode", children=[
            html.Ul([
                html.Li("Le nombre de trains est passé au logarithme (quelques lignes ont énormément de trains), "                    
                        "puis toutes les variables sont normalisées pour peser autant les unes que les autres."),
                html.Li("""Les pourcentages des différentes causes de retard somment à 100 %, 
                        ce qui les rend linéairement dépendants. La variable « Cause voyageurs » 
                        est donc écartée de l'ACP, son information étant déjà contenue dans les autres causes."""),
                html.Li("""De même, les taux de retard supérieurs à 15, 30 et 60 minutes sont fortement corrélés entre eux.
                        La variable « Taux de retard > 30 min », intermédiaire, est supprimée pour ne pas surpondérer 
                        la dimension « retard » dans la construction des axes."""),
                html.Li(f"L'ACP résume les 14 indicateurs en 2 axes, qui gardent {var.sum():.0f} % de l'information. "
                        "Elle sert seulement à dessiner la carte des lignes."),
                html.Li("Pour choisir le nombre de groupes, on regarde l'inertie (méthode du coude) et la silhouette. "
                        "Il n'y a ni coude net, ni silhouette élevée (≈ 0,17 pour k = 3) : les lignes forment plutôt un continuum "
                        "que des groupes bien séparés. On retient k = 3, le découpage le plus simple à interpréter."),
            ], style={"marginTop": "15px"}),
            dcc.Graph(figure=fig_k),
        ]),
    ]),
])


# =========================================================================================
# 4. Interactions
# =========================================================================================
@callback(
    Output("clust-figure-carte", "figure"),
    Output("clust-fiche", "children"),
    Input("clust-couleur", "value"),
    Input("clust-ligne", "value"),
)
def mettre_a_jour_carte(couleur, ligne):
    d = df_nat.reset_index(names="Ligne")
    if couleur == "Groupe":
        fig = px.scatter(d, x="PC1", y="PC2", color="Nom du groupe", hover_name="Ligne",
                         custom_data=["Ligne"], size="Nombre de circulations prévues", size_max=22,
                         color_discrete_map={GROUPES[g]["nom"]: COULEURS[g] for g in GROUPES},
                         category_orders={"Nom du groupe": [GROUPES[g]["nom"] for g in ["2", "0", "1"]]})
    else:
        fig = px.scatter(d, x="PC1", y="PC2", color="Ponctualité", hover_name="Ligne",
                         custom_data=["Ligne"], size="Nombre de circulations prévues", size_max=22,
                         color_continuous_scale="RdYlGn")
        fig.update_coloraxes(colorbar_tickformat=".0%")
    fig.update_traces(marker_opacity=0.7)
    fig.update_layout(template="plotly_white", height=550, legend_title="",
                      xaxis_title=f"Axe 1 ({var[0]:.0f} %) : retards longs et fréquents →",
                      yaxis_title=f"Axe 2 ({var[1]:.0f} %) : trains souvent en retard →")

    if not ligne:
        return fig, html.P("Choisissez une ligne dans le menu pour afficher sa fiche.", style={"color": "#666"})

    # On entoure la ligne choisie d'un cercle noir
    fig.add_scatter(x=[df_nat.loc[ligne, "PC1"]], y=[df_nat.loc[ligne, "PC2"]], mode="markers",
                    marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(color="black", width=3)),
                    name=ligne, hoverinfo="skip")
    return fig, fiche_ligne(ligne)

@callback(
    Output("clust-ligne", "value"),
    Input("clust-figure-carte", "clickData"),
    prevent_initial_call=True,
)
def choisir_ligne_au_clic(click):
    if not click:
        return no_update
    return click["points"][0]["customdata"][0]

@callback(Output("clust-figure-boites", "figure"), Input("clust-famille", "value"))
def mettre_a_jour_boites(famille):
    variables = FAMILLES[famille]
    d = df_nat[variables + ["Nom du groupe"]].melt(id_vars="Nom du groupe", var_name="Indicateur",
                                                   value_name="Valeur")
    fig = px.box(d, x="Nom du groupe", y="Valeur", color="Nom du groupe", facet_col="Indicateur",
                 facet_col_wrap=4, facet_col_spacing=0.08, facet_row_spacing=0.15,
                 category_orders={"Nom du groupe": [GROUPES[g]["nom"] for g in ["2", "0", "1"]]},
                 color_discrete_map={GROUPES[g]["nom"]: COULEURS[g] for g in GROUPES})
    fig.update_yaxes(matches=None, showticklabels=True, showline=True, linecolor="black", mirror=True)
    fig.update_xaxes(showticklabels=False, title="", showline=True, linecolor="black", mirror=True)
    fig.for_each_annotation(lambda a: a.update(text=f"<b>{a.text.split('=')[-1]}</b>"))
    lignes_graphe = -(-len(variables) // 4)
    fig.update_layout(template="plotly_white", height=320 * lignes_graphe + 80, legend_title="",
                      legend=dict(orientation="h", y=-0.1))
    return fig
