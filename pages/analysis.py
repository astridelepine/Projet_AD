from dash import html, dcc, register_page
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from pathlib import Path

register_page(__name__, path="/analysis", name="Analyse")

df = pd.read_csv("datas/lignesTGV.csv", index_col=[0, 1])
df_nat = df[df["Service"] == 'National'].drop(columns='Service')
X = df_nat.copy()
X['Nombre de circulations prévues'] = np.log(X['Nombre de circulations prévues'])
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
    hover_name=noms,
    symbol=clusters.astype(str),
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
def boxplots(variables, ncols=4):
    d = df_nat[variables].copy()
    d["Cluster"] = clusters.astype(str)
    d_long = d.melt(id_vars="Cluster", var_name="Variable", value_name="Valeur")
    f = px.box(d_long, x="Cluster", y="Valeur", color="Cluster",
               facet_col="Variable", facet_col_wrap=ncols,
               facet_col_spacing=0.12, facet_row_spacing=0.2,
               category_orders={"Cluster": ["0", "1", "2"]},
               template="plotly_white")
    f.update_yaxes(matches=None, showticklabels=True)
    f.for_each_annotation(lambda a: a.update(text=f"<b>{a.text.split('=')[-1]}</b>"))
    nrows = -(-len(variables) // ncols)   # arrondi supérieur
    f.update_layout(showlegend=False, height=280 * nrows + 60, margin=dict(t=30))
    return f

fig_bloc1 = boxplots(["Nombre de circulations prévues", "Durée du trajet"])

fig_bloc2 = boxplots(["Taux de retard au départ", "Retard moyen au départ",
                      "Taux de retard à l'arrivée", "Retard moyen à l'arrivée"])

fig_bloc3 = boxplots(["Taux de retard > 15min", "Taux de retard > 30min","Taux de retard > 60min",
                      "Taux d'annulation"])

fig_bloc4 = boxplots(["Causes externes", "Cause infrastructure", "Cause gestion trafic",
                      "Cause matériel roulant", "Cause gestion en gare", "Cause voyageurs"])

# layout ----------------------------------------------------------------------

texte = Path("datas/clusters.md").read_text(encoding="utf-8")

layout = html.Div([
    html.H1("Analyse"),
    
    # Haut : ACP à gauche, texte à droite
    html.Div([
        html.Div([
            html.H3("Classification des lignes de TGV nationales"),
            dcc.Graph(figure=fig)], style={"flex": "1"}),
        html.Div([
            html.H3("Interprétation"),
            dcc.Markdown(texte),
            html.Div(style={"height": "30px"}),
            html.H4("Circulations et durée du trajet"), dcc.Graph(figure=fig_bloc1),
        ], style={"flex": "1"}),
    ], style={"display": "flex", "gap": "20px"}),

    # Bas : boxplots sur toute la largeur
    html.H4("Taux et durée des retards"), dcc.Graph(figure=fig_bloc2), dcc.Graph(figure=fig_bloc3),
    html.H4("Causes des retards"), dcc.Graph(figure=fig_bloc4),
])
