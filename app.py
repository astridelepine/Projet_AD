
from dash import Dash, clientside_callback, html, dcc, page_container, callback, Input, Output
from dash_iconify import DashIconify

dash_app = Dash(__name__, use_pages=True)
app = dash_app.server

clientside_callback(
    "function(id){ return window.dash_clientside.graphe.layout('graph'); }",
    Output("graph", "id"),
    Input("graph", "id"),
)

def onglet(label, icone, href, id):
    return dcc.Link(
        [DashIconify(icon=icone, width=18), html.Span(label)],
        href=href, id=id, className="tab",
    )

dash_app.layout = html.Div([
    dcc.Location(id="url"),
    html.Nav([
        # Onglets dans l'ordre de lecture conseillé (le rapport sert de page d'accueil)
        onglet("Rapport", "tabler:clipboard-text", "/", "tab-rapport"),
        onglet("Graphe du réseau SNCF", "tabler:train", "/graphe", "tab-graphe"),
        onglet("Exploration", "tabler:chart-column", "/exploration", "tab-exploration"),
        onglet("Classification", "tabler:chart-dots-3", "/classification", "tab-classification"),
    ], className="tabs"),
    html.Div(page_container, className="card"),
])

@callback(
    Output("tab-rapport", "className"),
    Output("tab-graphe", "className"),
    Output("tab-exploration", "className"),
    Output("tab-classification", "className"),
    Input("url", "pathname"),
)
def onglet_actif(pathname):
    return ["tab active" if pathname == p else "tab" for p in ("/", "/graphe", "/exploration", "/classification")]

if __name__ == "__main__":
    app.run(debug=True)