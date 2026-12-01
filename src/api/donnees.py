from nutriscope.ml.data import load_dataset

# Lu une seule fois, au démarrage de l'API
produits = load_dataset().set_index("code", drop=False).rename_axis(None)


def chercher_produit(code: str):
    """Renvoie la ligne du produit, ou None si le code est inconnu."""
    if code not in produits.index:
        return None
    ligne = produits.loc[code].astype(object)
    # pandas note les valeurs manquantes NaN, l'API doit renvoyer null (None)
    return ligne.where(ligne.notna(), None)


def chercher_substituts(produit, nombre: int = 5):
    """Renvoie les mieux notés de la même catégorie (score plus bas = meilleur)."""
    meme_categorie = produits["pnns_groups_2"] == produit["pnns_groups_2"]
    meilleur_score = produits["nutriscore_score"] < produit["nutriscore_score"]
    candidats = produits[meme_categorie & meilleur_score]
    codes = candidats.sort_values(["nutriscore_score", "code"])["code"].head(nombre)
    return [chercher_produit(code) for code in codes]
