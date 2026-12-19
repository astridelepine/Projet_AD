import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

# --- Données : une ligne = une ligne TGV nationale ---
df = pd.read_csv("datas/lignesTGV.csv", index_col=[0, 1])
df_nat = df[df["Service"] == "National"].drop(columns="Service")   # 114 lignes
noms = [f"{a} → {b}" for a, b in df_nat.index]
df_nat.index = noms
df_nat["Ponctualité"] = 1 - df_nat["Taux d'annulation"] - df_nat["Taux de retard à l'arrivée"]

# --- Préparation : retrait de 2 variables redondantes, log du nombre de trains, normalisation ---
X = df_nat.drop(columns="Ponctualité").copy()
X = X.drop(columns=["Cause voyageurs", "Taux de retard > 30min"])
X["Nombre de circulations prévues"] = np.log(X["Nombre de circulations prévues"])
X = (X - X.mean()) / X.std()
N_INDICATEURS = X.shape[1]          # 14

# --- ACP (pour la carte) et k-means (pour les groupes) ---
pca = PCA(n_components=2).fit(X)
coords = pca.transform(X)
var = pca.explained_variance_ratio_ * 100
VAR_EXPLIQUEE = var.sum()
if np.corrcoef(coords[:, 0], X["Taux de retard > 60min"])[0, 1] < 0:
    coords[:, 0] = -coords[:, 0]
if np.corrcoef(coords[:, 1], X["Taux de retard à l'arrivée"])[0, 1] < 0:
    coords[:, 1] = -coords[:, 1]
df_nat["PC1"], df_nat["PC2"] = coords[:, 0], coords[:, 1]
df_nat["Groupe"] = KMeans(n_clusters=3, n_init=20, random_state=0).fit_predict(X).astype(str)

# --- Choix de k : inertie et silhouette ---
k_values = list(range(2, 9))
inertie, silhouette = [], []
for k in k_values:
    km = KMeans(n_clusters=k, n_init=20, random_state=0).fit(X)
    inertie.append(km.inertia_)
    silhouette.append(silhouette_score(X, km.labels_))
SILHOUETTE_K3 = silhouette[k_values.index(3)]

fig_k = go.Figure()
fig_k.add_bar(x=k_values, y=inertie, name="Inertie", marker_color="steelblue", opacity=0.6)
fig_k.add_scatter(x=k_values, y=silhouette, name="Silhouette", yaxis="y2",
                  line=dict(color="darkorange"), mode="lines+markers")
fig_k.update_layout(title="Choix du nombre de groupes : inertie et silhouette", template="plotly_white",
                    xaxis_title="nombre de groupes k", yaxis_title="inertie",
                    yaxis2=dict(title="silhouette", overlaying="y", side="right", range=[0, 0.5]),
                    width=600, height=450)
