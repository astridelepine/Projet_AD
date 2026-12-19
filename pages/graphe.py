from dash import html, dcc, register_page, Input, Output, callback, ctx
import dash_cytoscape as cyto
import pandas as pd
import math
from collections import defaultdict
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_hex


register_page(__name__, path="/graphe", name="Graphe du réseau")

datas = pd.read_csv("datas/clean-regularite-tgv.csv", sep=";")

lignes = {}
for _, row in datas.iterrows():
    ligne = (row["Gare de départ"], row["Gare d'arrivée"])
    if ligne not in lignes.keys():
        lignes[ligne] = {"durees": [row["Durée moyenne du trajet"]], "nb_train": row["Nombre de circulations prévues"]-row["Nombre de trains annulés"], "nb_retard": row["Nombre de trains en retard au départ"], "t_retard": [row["Retard moyen des trains en retard au départ"]], "mois": 1, "annules": row["Nombre de trains annulés"]}
    else:
        lignes[ligne]["durees"].append(row["Durée moyenne du trajet"])
        lignes[ligne]["nb_train"] += row["Nombre de circulations prévues"]-row["Nombre de trains annulés"]
        lignes[ligne]["nb_retard"] += row["Nombre de trains en retard au départ"]
        lignes[ligne]["t_retard"].append(row["Retard moyen des trains en retard au départ"])
        lignes[ligne]["mois"] += 1
        lignes[ligne]["annules"] += row["Nombre de trains annulés"]


max_circulations = max([lignes[ligne]["nb_train"] for ligne in lignes])

retard_gare = defaultdict(lambda: {"retard": 0, "total": 0, "temp": 0})
for (depart, arrivee), l in lignes.items():
    retard_gare[depart]["retard"] += l["nb_retard"]
    retard_gare[depart]["total"] += l["nb_train"]
    retard_gare[depart]["temp"] += sum(l["t_retard"])/len(l["t_retard"]) * l["nb_retard"]

prop_retard = {
    g: v["temp"] / v["total"] if v["total"] > 0 else 0
    for g, v in retard_gare.items()
}

vmin, vmax = min(prop_retard.values()), max(prop_retard.values())

cmap = LinearSegmentedColormap.from_list(
    "vert_rouge",
    ["#3ac73a",   # vert clair
     "#ffe066",   # jaune doux
     "#ff8c1a",   # orange
     "#b30000"]   # rouge foncé
)
norm = Normalize(vmin=vmin, vmax=vmax)

def couleur_retard(prop):
    return to_hex(cmap(norm(prop)))

edges = [
    {
        "data": {
            "source": a,
            "target": b,
            "length": sum(l["durees"]) / len(l["durees"] ),
            "trafic": l["nb_train"],
            "nb_retard": l["nb_retard"],
            "retard_moyen": sum(l['t_retard'])/len(l['t_retard']) if len(l['t_retard']) > 0 else 0,
            "mois": l["mois"],
            "annules": l["annules"],
            "label": f"{l['nb_train']} trains",
            "width": max(1, l["nb_train"] / max_circulations * 20),
            "color": couleur_retard(sum(l['t_retard'])/len(l['t_retard'])*l['nb_retard']/l['nb_train'] if len(l['t_retard']) > 0 and l['nb_train'] > 0 else 0)
        }
    }
    for (a, b), l in lignes.items()
]

trafic = {}
for e in edges:
    if "source" in e["data"]:
        if e["data"]["source"] not in trafic.keys():
            trafic[e["data"]["source"]] = e["data"]["trafic"]
        else:
            trafic[e["data"]["source"]] += e["data"]["trafic"]

nb_mois = {}
for _, row in datas.iterrows():
    gare = row["Gare de départ"]
    if gare not in nb_mois:
        nb_mois[gare] = [1, row["Date"]]
    else:
        if row["Date"] != nb_mois[gare][1]:
            nb_mois[gare][0] += 1
            nb_mois[gare][1] = row["Date"]

nodes = [
    # Nœuds
    {"data": {
        "id": gare, 
        "label": gare, 
        "size": math.sqrt(trafic[gare]), 
        "retard": prop_retard.get(gare, -1), 
        "trafic": trafic[gare],
        "mois": nb_mois.get(gare, [0])[0],
        "couleur": couleur_retard(prop_retard[gare])}
    } for gare in trafic.keys()
]

elements = nodes + edges

p_max = max(prop_retard.values())

stylesheet = [
    {
        "selector": "node",
        "style": {"label": "data(label)", "background-color": "data(couleur)",
                  "color": "black", "font-size": "40px", "text-valign": "center", "width": "data(size)", "height": "data(size)"},
    },
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",          # indispensable pour afficher les flèches
            "target-arrow-shape": "triangle",  # la flèche à l'extrémité
            "target-arrow-color": "#888",
            "line-color": "data(color)",
            #"label": "data(label)",
            "width": "data(width)", 
        },
    },
]

layout = html.Div([
    # html.H1("Présentation des données"),
    # html.P("Graphe d'apercu du réseau TGV :"),
    # html.P("Noeud = gare:\n " \
    # " - La taille du noeud est proportionnelle au trafic de la gare.\n" ),
    # html.P("Arêtes = lignes de TGV:\n " \
    #   " - La épaisseur de l'arête est proportionnelle au nombre de trains qui circulent sur la ligne.\n" \
    #   " -la couleur de l'arête est proportionnelle à la régularité de la ligne.\n" \
    #   " - La longueur de l'arête est proportionnelle à la distance entre les gares.\n" \
    #   ),
   cyto.Cytoscape(
           id="graph",
           elements=elements,
           layout={"name": "preset"}, 
           style={"width": "100%", "height": "800px", "background-color": "#f3f2ee"},
           responsive=True,
           minZoom=0.1,
           stylesheet=stylesheet,
       ),
    html.Div(
            id="info-card",
            style={
                "position": "absolute",
                "top": "100px",
                "right": "15px",
                "width": "260px",
                "padding": "12px 16px",
                "background": "rgba(0,0,30,40)",
                "borderRadius": "8px",
                "boxShadow": "0 2px 8px rgba(0,0,0,0.20)",
                "fontSize": "14px",
                "display": "none",       # caché tant que rien n'est cliqué
            },
        ),
     html.Img(
            src="./assets/legende-graphe-tgv.svg", 
            style={
                "width": "220px",
                "position": "absolute",
                "bottom": "50px",
                "left": "15px",},
            ),
])

@callback(
    Output("info-card", "children"),
    Output("info-card", "style"),
    Input("graph", "tapNodeData"),
    Input("graph", "tapEdgeData"),
    prevent_initial_call=True,
)
def afficher_infos(node, edge):
    style = {
        "position": "absolute", "top": "44px", "right": "15px", "width": "260px",
        "padding": "12px 16px", "background": "#f3f2ee", "borderRadius": "8px",
        "boxShadow": "0 2px 8px rgba(0,0,0,0.25)", "fontSize": "14px",
        "display": "block",
    }

    # on regarde quelle propriété vient de changer
    declencheur = ctx.triggered[0]["prop_id"]

    if declencheur == "graph.tapNodeData" and node:
        contenu = [
            html.H4(node["label"], style={"margin": "0 0 8px 0"}),
            html.P(f"Trafic au départ : {node['trafic']//node['mois']:,} trains/mois".replace(",", " ")),
            html.P(f"Nombre de lignes : {sum(1 for e in edges if e['data']['source'] == node['id']):,} lignes".replace(",", " ")),
            html.P(f"Retard moyen par train : {node['retard']:.1f} min"
                   if node["retard"] >= 0 else "Pas de données de départ"),
        ]
        return contenu, style

    if declencheur == "graph.tapEdgeData" and edge:
        contenu = [
            html.H4(f"{edge['source']} → {edge['target']}", style={"margin": "0 0 8px 0"}),
            html.P(f"Durée moyenne : {edge['length']:.0f} min"),
            html.P(f"Trafic : {edge['trafic']//edge['mois']:,} trains/mois".replace(",", " ")),
            html.P(f"Trains annulés : {edge['annules'] / edge['mois'] / (edge['trafic'] // edge['mois']) * 100:.1f}%".replace(",", " ")),
            html.P(f"Trains en retard au départ : {edge['nb_retard'] / edge['mois'] / (edge['trafic'] // edge['mois']) * 100:.1f}%".replace(",", " ")),
            html.P(f"Retard moyen (trains en retard) : {edge['retard_moyen']:.1f} min"),
        ]
        return contenu, style

    return [], {**style, "display": "none"}