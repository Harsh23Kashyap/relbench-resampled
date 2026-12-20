"""Paired bootstrap of per-task AUROC for many entries at once.

Clustered mode: one multinomial draw per entity table of a database per resample, shared by
every task on that database and by every entry, so all comparisons are paired and rows of
one entity move together. Row mode: rows resampled independently per task (the naive
comparison that ignores repeated entities).
"""
import numpy as np

from .auc import Prepared, cluster_weights, weighted_auc


def database_seed(seed, db_name):
    return np.random.SeedSequence([seed, int.from_bytes(db_name.encode(), "little") % (2 ** 63)])


def prepare_database(tasks):
    """tasks: list of dicts with keys name, entity_table, entity_ids, y, preds (E x n array).

    Returns the per-task Prepared objects and the cluster index of each row within its
    entity table's shared cluster list.
    """
    tables = {}
    for t in tasks:
        tables.setdefault(t["entity_table"], []).append(np.asarray(t["entity_ids"]))
    table_index = {}
    for tab, id_lists in tables.items():
        uniq = np.unique(np.concatenate(id_lists))
        table_index[tab] = (uniq, len(uniq))
    prepared = []
    for t in tasks:
        uniq, n_clusters = table_index[t["entity_table"]]
        rows_cluster = np.searchsorted(uniq, np.asarray(t["entity_ids"]))
        preps = [Prepared(p, t["y"]) for p in t["preds"]]
        prepared.append({"name": t["name"], "table": t["entity_table"], "cluster": rows_cluster,
                         "n": len(t["y"]), "preps": preps})
    return prepared, {tab: v[1] for tab, v in table_index.items()}


def point_aucs(prepared):
    """Unweighted AUROC per entry and task, shape (n_entries, n_tasks_in_db)."""
    n_entries = len(prepared[0]["preps"])
    return np.array([[weighted_auc(t["preps"][e], np.ones(t["n"])) for t in prepared] for e in range(n_entries)])


def bootstrap_database(prepared, n_clusters, n_resamples, seed, db_name, mode="cluster", progress=None):
    """Returns an array of shape (n_resamples, n_entries, n_tasks_in_db)."""
    rng = np.random.default_rng(database_seed(seed if mode == "cluster" else seed + 1_000_003, db_name))
    n_entries = len(prepared[0]["preps"])
    out = np.empty((n_resamples, n_entries, len(prepared)), dtype=np.float64)
    tables = sorted(n_clusters)
    for b in range(n_resamples):
        if mode == "cluster":
            draws = {tab: cluster_weights(rng, n_clusters[tab]) for tab in tables}
        for j, t in enumerate(prepared):
            if mode == "cluster":
                w = draws[t["table"]][t["cluster"]]
            else:
                w = cluster_weights(rng, t["n"])
            for e in range(n_entries):
                out[b, e, j] = weighted_auc(t["preps"][e], w)
        if progress is not None and (b + 1) % 500 == 0:
            progress(b + 1)
    return out
