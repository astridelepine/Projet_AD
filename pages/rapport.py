from dash import html, dcc, register_page
# from utils.data_loader import df, NUM_COLS
# from components.figures import apercu

register_page(__name__, path="/rapport", name="Rapport")

layout = html.Div([
    html.H1("Rapport d'analyse"),
    html.P("On pourra écrir notre Analyse là :)"),
    html.P("Emilie Suchet, Aurélien Pellegrini, Astrid Delépine"),
])