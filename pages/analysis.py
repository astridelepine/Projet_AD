from dash import html, dcc, register_page, callback, Input, Output, ctx
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from pathlib import Path
from plotly.subplots import make_subplots
import plotly.graph_objects as go

register_page(__name__, path="/analysis", name="Analyse")

df = pd.read_csv("datas/lignesTGV.csv", index_col=[0, 1])
df_nat = df[df["Service"] == 'National'].drop(columns='Service')
X = df_nat.copy()
X['Nombre de circulations prévues'] = np.log(X['Nombre de circulations prévues'])
X = X.drop(columns=['Cause voyageurs', 'Taux de retard > 30min'])  # colinéarité
X = (X - X.mean()) / X.std()
noms = [f"{a} - {b}" for a, b in X.index]

# ACP -------------------------------------------------------------------------
pca = PCA(n_components=2).fit(X)
coords = pca.transform(X)
var = pca.explained_variance_ratio_ * 100
clusters = KMeans(n_clusters=3, n_init=20, random_state=0).fit_predict(X)
ponctualite = 1 - df_nat["Taux d'annulation"] - df_nat["Taux de retard à l'arrivée"]

fig = px.scatter(
    x=coords[:, 0], y=coords[:, 1],
    custom_data=[clusters],
    hover_name=noms,
    symbol=clusters.astype(str),
    category_orders={"symbol": ["0", "1", "2"]}, 
    color=ponctualite, color_continuous_scale='Viridis',
    size=df_nat["Nombre de circulations prévues"],
    size_max=18,
    labels={"x": f"PC1 ({var[0]:.1f} %)", "y": f"PC2 ({var[1]:.1f} %)",
            "color": "Ponctualité", "symbol":"Cluster"},
    title="Analyse en composantes principales",
    template="plotly_white",
)

rx = coords[:, 0].max() - coords[:, 0].min()
ry = coords[:, 1].max() - coords[:, 1].min()
largeur = 600
fig.update_layout(width=largeur, height=int(largeur * ry / rx) + 150)  # +150 px pour titre et axes
fig.update_layout(coloraxis_colorbar=dict(y=1, yanchor="top", len=0.5),legend=dict(y=0.4, yanchor="top"),)
fig.update_yaxes(scaleanchor="x", scaleratio=1)

# Description des clusters-----------------------------------------------------

def fig_distributions(variables, c):
    groupe = np.where(clusters == c, f"Cluster {c}", "Autres lignes")
    couleurs = {f"Cluster {c}": "#636EFA", "Autres lignes": "#B0B0B0"}

    f = make_subplots(rows=1, cols=len(variables),
                      subplot_titles=[f"<b>{v}</b>" for v in variables],
                      horizontal_spacing=0.12)
    for i, v in enumerate(variables, start=1):
        for g in [f"Cluster {c}", "Autres lignes"]:
            f.add_trace(go.Box(
                x=df_nat[v].values[groupe == g], y=[g] * (groupe == g).sum(),
                name=g, orientation="h", boxpoints="all", jitter=0.4, pointpos=0,
                marker_color=couleurs[g], showlegend=False,
            ), row=1, col=i)
        f.update_yaxes(categoryorder="array",
                       categoryarray=["Autres lignes", f"Cluster {c}"],
                       showticklabels=(i == 1),
                       row=1, col=i)
    f.update_layout(height=250, margin=dict(t=40), template="plotly_white")
    return f

def fig_barplots(blocs, c):
    """blocs : dict {titre: [variables]}"""
    groupe = np.where(clusters == c, f"Cluster {c}", "Autres lignes")
    ordre = [f"Cluster {c}", "Autres lignes"]
    couleurs = {f"Cluster {c}": "#636EFA", "Autres lignes": "#B0B0B0"}

    f = make_subplots(rows=1, cols=len(blocs),
                      subplot_titles=[f"<b>{t}</b>" for t in blocs],
                      horizontal_spacing=0.12)
    for i, (titre, variables) in enumerate(blocs.items(), start=1):
        moy = df_nat[variables].groupby(groupe).mean().loc[ordre]
        for g in ordre:
            f.add_trace(go.Bar(
                x=[v.replace("Taux de retard ", "").replace("Retard moyen ", "") for v in variables],
                y=moy.loc[g].values, name=g,
                marker_color=couleurs[g],
                showlegend=(i == 1),
                ), row=1, col=i)
    f.update_layout(barmode="group", height=300, margin=dict(t=40),
                    template="plotly_white", legend_title_text="")
    return f

causes = ["Causes externes", "Cause infrastructure", "Cause gestion trafic",
          "Cause matériel roulant", "Cause gestion en gare", "Cause voyageurs"]

def fig_causes(c):
    groupe = np.where(clusters == c, f"Cluster {c}", "Autres")
    ordre = [f"Cluster {c}", "Autres"]
    moy = df_nat[causes].groupby(groupe).mean().loc[ordre]
    moy = moy.div(moy.sum(axis=1), axis=0)

    f = go.Figure()
    for cause in causes:
        f.add_trace(go.Bar(
            x=ordre, y=moy[cause].values,
            name=cause.replace("Causes ", "").replace("Cause ", "").capitalize(),
        ))
    f.update_layout(barmode="stack", height=300, margin=dict(t=40),
                    template="plotly_white", legend_title_text="",
                    title=dict(text="<b>Causes des retards</b>", font_size=14))
    f.update_yaxes(tickformat=".0%")
    return f

def contenu_cluster(c):
    texte = Path(f"datas/cluster{c}.md").read_text(encoding="utf-8")
    return html.Div([
        dcc.Markdown(texte),
        dcc.Graph(figure=fig_distributions(["Durée du trajet", "Nombre de circulations prévues"], c)),
        html.H4("Fréquence, durée et causes des retards"),
        html.Div([
            html.Div(dcc.Graph(figure=fig_barplots({
                "Fréquence": ["Taux de retard au départ", "Taux de retard à l'arrivée"],
                "Durée": ["Retard moyen au départ", "Retard moyen à l'arrivée"],
                }, c)), style={"flex": "3"}),
            html.Div(dcc.Graph(figure=fig_causes(c)), style={"flex": "2"}),
            ], style={"display": "flex", "gap": "10px"}),
        ])

# layout ----------------------------------------------------------------------

layout = html.Div([
    html.H1("Analyse"),
    html.Div([
        # Gauche : ACP
        html.Div([
            html.H3("Classification des lignes de TGV nationales"),
            dcc.Graph(id="acp-graph", figure=fig),
        ], style={"flex": "1"}),

        # Droite : sélecteur + description
        html.Div([
            html.P("Les lignes de TGV nationales peuvent être réparties en trois grands groupes."),
            html.P("Sélectionnez un cluster ou un point du graphe pour en savoir plus."),
            dcc.Dropdown(
                id="cluster-select",
                options=[{"label": f"Cluster {c}", "value": c} for c in range(3)],
                value=0, clearable=False,
            ),
            html.Div(id="cluster-content"),
        ], style={"flex": "1"}),
    ], style={"display": "flex", "gap": "20px"}),
])

# callback --------------------------------------------------------------------

# Clic sur un point de l'ACP -> met à jour le menu
@callback(Output("cluster-select", "value"),
          Input("acp-graph", "clickData"),
          prevent_initial_call=True)
def select_from_click(click):
    return int(click["points"][0]["customdata"][0])

# Menu -> contenu du cluster
@callback(Output("cluster-content", "children"),
          Input("cluster-select", "value"))
def update_content(c):
    return contenu_cluster(c)