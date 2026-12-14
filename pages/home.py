from dash import html, dcc, register_page

register_page(__name__, path="/", name="Home", title="Home")

layout = html.Div([
    html.H1("Présentation des données"),
    html.P("Graphe d'apercu du réseau TGV :"),
    html.P("Noeud = gare:\n " \
    " - La taille du noeud est proportionnelle au trafic de la gare.\n" ),
    html.P("Arêtes = lignes de TGV:\n " \
      " - La épaisseur de l'arête est proportionnelle au nombre de trains qui circulent sur la ligne.\n" \
      " -la couleur de l'arête est proportionnelle à la régularité de la ligne.\n" \
      " - La longueur de l'arête est proportionnelle à la distance entre les gares.\n" \
      ),
])