"""Benchmark du stockage (TP 12) : CSV + pandas, PostgreSQL, Parquet + DuckDB.

Trois requêtes types, sur le même contenu (les produits nettoyés du TP 9) :
- comptage des produits par rayon (agrégat sur toute la table) ;
- moyenne des sucres par note Nutri-Score (agrégat sur deux colonnes) ;
- recherche d'un produit par code-barres (accès ponctuel, le cas de l'application).

Mesures :
- temps : médiane de N_RUNS exécutions (la médiane écarte un essai ralenti par le système) ;
- mémoire : hausse maximale de la mémoire du processus (RSS, lue par psutil) pendant un
  appel à part. Limite, écrite dans le rapport : PostgreSQL tourne dans un autre processus
  (Docker), sa mémoire de travail n'est pas comptée ; seul le résultat rapatrié l'est.

Données : © Open Food Facts contributors, licence ODbL.
"""

import statistics
import threading
import time
from pathlib import Path

import duckdb
import pandas as pd
import psutil
from sqlalchemy import Engine, text

from nutriscope.data.storage import UNKNOWN_RAYON, products_source

N_RUNS = 5
BYTES_PER_MB = 1_000_000
# Intervalle entre deux relevés de mémoire : assez court pour voir le pic d'une requête
# DuckDB (quelques dizaines de millisecondes)
SAMPLE_SECONDS = 0.005

QUERY_NAMES = ["Comptage par rayon", "Sucres moyens par note", "Recherche d'un code-barres"]

# Requêtes PostgreSQL : le rayon (PNNS 1) se retrouve par jointure, comme dans le schéma du TP 4
POSTGRES_QUERIES = {
    "Comptage par rayon": """
        SELECT COALESCE(g1.libelle, 'inconnu') AS rayon, COUNT(*) AS nb_produits
        FROM produits AS p
        LEFT JOIN pnns_groupes_2 AS g2 ON g2.id = p.pnns_2_id
        LEFT JOIN pnns_groupes_1 AS g1 ON g1.id = g2.pnns_1_id
        GROUP BY COALESCE(g1.libelle, 'inconnu')
    """,
    "Sucres moyens par note": """
        SELECT p.nutriscore_grade, AVG(n.sucres) AS sucres_moyens
        FROM produits AS p
        JOIN nutriments AS n ON n.code_produit = p.code
        GROUP BY p.nutriscore_grade
    """,
    "Recherche d'un code-barres": """
        SELECT p.code, p.nom, p.nutriscore_grade
        FROM produits AS p
        WHERE p.code = :code
    """,
}

# Requêtes DuckDB : {source} est remplacé par la lecture du Parquet partitionné
DUCKDB_QUERIES = {
    "Comptage par rayon": """
        SELECT rayon, COUNT(*) AS nb_produits
        FROM {source}
        GROUP BY rayon
    """,
    "Sucres moyens par note": """
        SELECT nutriscore_grade, AVG(sugars_100g) AS sucres_moyens
        FROM {source}
        GROUP BY nutriscore_grade
    """,
    "Recherche d'un code-barres": """
        SELECT code, product_name, nutriscore_grade
        FROM {source}
        WHERE code = ?
    """,
}


def run_csv_query(csv_path: Path, query_name: str, code: str) -> pd.DataFrame:
    """Répond à une requête type en lisant le CSV avec pandas, comme on le ferait sans base.

    Le CSV est relu à chaque fois : c'est le coût réel d'un stockage en CSV.
    usecols limite les colonnes gardées en mémoire, mais pandas lit tout le fichier.

    Paramètres : csv_path, le CSV nettoyé ; query_name, un nom de QUERY_NAMES ;
    code, le code-barres cherché (utilisé seulement par la troisième requête).
    Retour : le résultat de la requête.
    Erreurs : ValueError si query_name est inconnu ; FileNotFoundError si le CSV manque.
    """
    if query_name == "Comptage par rayon":
        products = pd.read_csv(csv_path, usecols=["pnns_groups_1"])
        rayons = products["pnns_groups_1"].fillna(UNKNOWN_RAYON)
        return rayons.value_counts().reset_index()

    if query_name == "Sucres moyens par note":
        products = pd.read_csv(csv_path, usecols=["nutriscore_grade", "sugars_100g"])
        # dropna=False : garde la ligne des produits sans note, comme le GROUP BY SQL
        grouped = products.groupby("nutriscore_grade", dropna=False)
        return grouped["sugars_100g"].mean().reset_index()

    if query_name == "Recherche d'un code-barres":
        # dtype=str : sans cela, pandas lirait le code comme un nombre et perdrait les zéros
        products = pd.read_csv(
            csv_path,
            usecols=["code", "product_name", "nutriscore_grade"],
            dtype={"code": str},
        )
        return products[products["code"] == code]

    raise ValueError(f"Requête inconnue : {query_name}")


def run_duckdb_query(parquet_dir: Path, query_name: str, code: str) -> pd.DataFrame:
    """Répond à une requête type avec DuckDB, directement sur le Parquet partitionné.

    Paramètres : parquet_dir, le dossier des partitions ; query_name, un nom de QUERY_NAMES ;
    code, le code-barres cherché.
    Retour : le résultat de la requête.
    Erreurs : KeyError si query_name est inconnu ; erreurs DuckDB.
    """
    sql = DUCKDB_QUERIES[query_name].format(source=products_source(parquet_dir))
    # Le code est passé en paramètre (?), jamais collé dans le texte SQL
    parameters = []
    if query_name == "Recherche d'un code-barres":
        parameters = [code]

    connection = duckdb.connect()
    try:
        return connection.execute(sql, parameters).df()
    finally:
        connection.close()


def run_postgres_query(engine: Engine, query_name: str, code: str) -> pd.DataFrame:
    """Répond à une requête type avec PostgreSQL (base chargée par `python -m nutriscope load`).

    Paramètres : engine, la connexion de database.get_engine ; query_name, un nom de
    QUERY_NAMES ; code, le code-barres cherché (paramètre :code de la requête).
    Retour : le résultat de la requête.
    Erreurs : KeyError si query_name est inconnu ; erreurs SQLAlchemy si la base est injoignable.
    """
    sql = text(POSTGRES_QUERIES[query_name])
    # Le code est passé en paramètre (:code), jamais collé dans le texte SQL
    parameters = {}
    if query_name == "Recherche d'un code-barres":
        parameters = {"code": code}

    with engine.connect() as connection:
        return pd.read_sql(sql, connection, params=parameters)


def watch_memory(
    process: psutil.Process, samples: list[int], finished: threading.Event
) -> None:
    """Relève la mémoire du processus toutes les SAMPLE_SECONDS, jusqu'à ce que finished soit levé.

    Tourne dans un thread à part, pendant que la requête s'exécute.

    Paramètres : process, le processus Python observé ; samples, la liste où ajouter
    chaque relevé (en octets) ; finished, le drapeau levé à la fin de la requête.
    """
    while not finished.is_set():
        samples.append(process.memory_info().rss)
        time.sleep(SAMPLE_SECONDS)


def measure_peak_memory_mb(function, *arguments) -> float:
    """Mesure de combien la mémoire du processus monte pendant un appel de la fonction.

    RSS (resident set size) = mémoire vive occupée par tout le processus : pandas,
    pyarrow et DuckDB compris, puisqu'ils tournent dans le même programme.
    Un thread relève la RSS pendant l'appel ; on garde le relevé le plus haut,
    moins la RSS d'avant l'appel.

    Paramètres : function, la fonction à mesurer ; arguments, les arguments à lui passer.
    Retour : la hausse maximale de mémoire en Mo (0 si la mémoire n'a pas monté).
    Erreurs : celles de la fonction mesurée.
    """
    process = psutil.Process()
    baseline = process.memory_info().rss
    samples = [baseline]
    finished = threading.Event()

    watcher = threading.Thread(target=watch_memory, args=(process, samples, finished))
    watcher.start()
    try:
        function(*arguments)
    finally:
        # Le drapeau est levé même si la requête plante : sinon le thread ne s'arrêterait jamais
        finished.set()
        watcher.join()
    samples.append(process.memory_info().rss)

    return (max(samples) - baseline) / BYTES_PER_MB


def measure(function, *arguments) -> dict[str, float]:
    """Mesure le pic de mémoire puis le temps médian d'une fonction.

    La mémoire est mesurée en premier, sur un appel à part : les appels suivants
    profitent de mémoire déjà réservée et sous-estimeraient la hausse. Le temps est
    mesuré sans le thread de surveillance, qui pourrait le ralentir.

    Paramètres : function, la fonction à mesurer (par exemple run_csv_query) ;
    arguments, les arguments à lui passer.
    Retour : {"secondes": temps médian, "memoire_mo": pic de mémoire en Mo}.
    Erreurs : celles de la fonction mesurée.
    """
    peak_mb = measure_peak_memory_mb(function, *arguments)

    durations = []
    for _ in range(N_RUNS):
        start = time.perf_counter()
        function(*arguments)
        durations.append(time.perf_counter() - start)

    return {
        "secondes": statistics.median(durations),
        "memoire_mo": peak_mb,
    }


def pick_barcode(parquet_dir: Path) -> str:
    """Choisit le code-barres à chercher : celui du milieu dans l'ordre des codes.

    Un code du milieu évite le cas trop favorable du tout premier produit du fichier,
    et donne le même code à chaque lancement.

    Paramètre : parquet_dir, le dossier du Parquet partitionné.
    Retour : un code-barres présent dans les données.
    Erreurs : erreurs DuckDB si le dossier n'existe pas.
    """
    source = products_source(parquet_dir)
    connection = duckdb.connect()
    try:
        row_count = connection.execute(f"SELECT COUNT(*) FROM {source}").fetchone()[0]
        middle = row_count // 2
        code = connection.execute(
            f"SELECT code FROM {source} ORDER BY code LIMIT 1 OFFSET {middle}"
        ).fetchone()[0]
    finally:
        connection.close()
    return code


def run_benchmark(
    csv_path: Path, parquet_dir: Path, engine: Engine | None, code: str
) -> list[dict]:
    """Lance les trois requêtes types sur chaque stockage disponible.

    Paramètres : csv_path, le CSV nettoyé ; parquet_dir, le Parquet partitionné ;
    engine, la connexion PostgreSQL, ou None si la base n'est pas disponible (elle est
    alors absente du tableau) ; code, un code-barres présent dans les données.
    Retour : une ligne par (requête, stockage) : requete, stockage, secondes, memoire_mo.
    Erreurs : celles des fonctions de requête.
    """
    results = []
    for query_name in QUERY_NAMES:
        print(f"Mesure : {query_name}…")

        csv_measure = measure(run_csv_query, csv_path, query_name, code)
        csv_measure["requete"] = query_name
        csv_measure["stockage"] = "CSV + pandas"
        results.append(csv_measure)

        if engine is not None:
            postgres_measure = measure(run_postgres_query, engine, query_name, code)
            postgres_measure["requete"] = query_name
            postgres_measure["stockage"] = "PostgreSQL"
            results.append(postgres_measure)

        duckdb_measure = measure(run_duckdb_query, parquet_dir, query_name, code)
        duckdb_measure["requete"] = query_name
        duckdb_measure["stockage"] = "Parquet + DuckDB"
        results.append(duckdb_measure)

    return results


def folder_size_mb(path: Path) -> float:
    """Calcule la taille sur disque d'un fichier ou d'un dossier (tous ses fichiers).

    Paramètre : path, un fichier ou un dossier.
    Retour : la taille en Mo.
    """
    if path.is_file():
        return path.stat().st_size / BYTES_PER_MB

    total_bytes = 0
    for file in path.rglob("*"):
        if file.is_file():
            total_bytes += file.stat().st_size
    return total_bytes / BYTES_PER_MB


def benchmark_to_markdown(results: list[dict], sizes_mb: dict[str, float]) -> str:
    """Met en forme le benchmark en Markdown, avec ses limites.

    Paramètres : results, la sortie de run_benchmark ; sizes_mb, {stockage: taille en Mo}.
    Retour : le texte du rapport.
    """
    lines = [
        "# Benchmark du stockage (TP 12)",
        "",
        "Généré par `python -m nutriscope bench`. Données : produits nettoyés du TP 9.",
        "",
        "## Taille sur disque",
        "",
        "| Stockage | Taille (Mo) |",
        "|---|---|",
    ]
    for storage, size in sizes_mb.items():
        lines.append(f"| {storage} | {size:.0f} |")

    lines += [
        "",
        f"## Temps et mémoire (médiane de {N_RUNS} exécutions)",
        "",
        "| Requête | Stockage | Temps (s) | Hausse de mémoire du processus (Mo) |",
        "|---|---|---|---|",
    ]
    for row in results:
        lines.append(
            f"| {row['requete']} | {row['stockage']} | {row['secondes']:.3f} | {row['memoire_mo']:.1f} |"
        )

    lines += [
        "",
        "## Limites de la mesure",
        "",
        (
            "- La mémoire est la hausse de la RSS du processus Python (psutil), relevée toutes "
            "les 5 ms : pandas, pyarrow et DuckDB sont comptés. PostgreSQL tourne dans un autre "
            "processus (Docker) : sa mémoire de travail n'est pas comptée, seul le résultat "
            "renvoyé l'est. Un pic plus court que 5 ms peut échapper à la mesure."
        ),
        (
            "- La mémoire libérée n'est pas toujours rendue au système : une requête mesurée "
            "après une autre peut réutiliser de la mémoire déjà réservée, et paraître plus "
            "légère qu'elle ne l'est. Pour limiter cet effet, la mémoire est mesurée avant les "
            "exécutions chronométrées."
        ),
        "- PostgreSQL tourne dans Docker : son temps inclut l'aller-retour réseau local.",
        (
            "- Les fichiers sont lus depuis le cache du système après la première exécution : "
            "la médiane mesure des lectures « à chaud »."
        ),
        "- Une seule machine, un seul jeu de données : les écarts comptent plus que les valeurs.",
        "",
        "Données : © Open Food Facts contributors, licence ODbL.",
        "",
    ]
    return "\n".join(lines)
