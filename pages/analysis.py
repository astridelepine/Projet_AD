from dash import html, dcc, register_page

register_page(__name__, path="/analysis", name="Analyse")

layout = html.Div([
    html.H1("Analyse"),
    html.P("Cette page est dédiée à l'analyse des données du réseau TGV."),
])

