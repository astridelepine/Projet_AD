
from dash import Dash, clientside_callback, html, dcc, page_container, callback, Input, Output
from dash_iconify import DashIconify

app = Dash(__name__, use_pages=True)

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

app.layout = html.Div([
    dcc.Location(id="url"),
    html.Nav([
        onglet("Graphe du réseau SNCF", "tabler:train", "/", "tab-accueil"),
        onglet("Analyses", "tabler:chart-column", "/analysis", "tab-analyse"),
        onglet("Exploration", "tabler:chart-column", "/exploration", "tab-exploration"),
        onglet("Rapport", "tabler:clipboard-text", "/rapport", "tab-rapport"),
    ], className="tabs"),
    html.Div(page_container, className="card"),
])

@callback(
    Output("tab-accueil", "className"),
    Output("tab-analyse", "className"),
    Output("tab-exploration", "className"),
    Output("tab-rapport", "className"),
    Input("url", "pathname"),
)
def onglet_actif(pathname):
    return ["tab active" if pathname == p else "tab" for p in ("/", "/analysis", "/exploration", "/rapport" )]

if __name__ == "__main__":
    app.run(debug=True)