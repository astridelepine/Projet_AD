import pandas as pd
data = pd.read_csv('./datas/regularite-mensuelle-tgv-aqst.csv', sep=';')

data.drop(columns=['Commentaire retards au départ', 'Commentaire retards à l\'arrivée', 'Commentaire annulations'], inplace=True)
data = data[data['Nombre de circulations prévues']!=0]
data.to_csv(path_or_buf="./datas/clean-regularite-tgv.csv", sep=";")
