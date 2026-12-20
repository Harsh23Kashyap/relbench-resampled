"""Build per-database inputs for the bootstrap from labels and released predictions."""
import numpy as np

from . import data


def database_inputs(task_names, entries, log=None):
    """Returns {db: [task dicts]} with aligned predictions for every entry, plus score checks.

    checks: list of dicts (issue, task, evaluator, ours, published) for every entry and task.
    """
    from .auc import Prepared, weighted_auc

    by_db, checks = {}, []
    for tn in task_names:
        task, gt = data.load_task(tn)
        y = gt[task.target_col].to_numpy(dtype=np.float64)
        preds = []
        for e in entries:
            pred_df = data.read_prediction_csv(e["zip"], tn)
            p = data.aligned_predictions(task, gt, pred_df)
            ours = weighted_auc(Prepared(p, y), np.ones(len(y)))
            official = data.evaluator_score(tn, e["zip"])
            checks.append({"issue": e["issue"], "task": tn, "evaluator": official, "ours": ours,
                           "published": e["published"][tn]})
            preds.append(p)
        db = tn.split("/")[0]
        by_db.setdefault(db, []).append({
            "name": tn, "entity_table": task.entity_table, "entity_ids": gt[task.entity_col].to_numpy(),
            "y": y, "preds": np.vstack(preds), "n_pos": int(y.sum()),
            "n_entities": int(gt[task.entity_col].nunique()),
        })
        if log:
            log({"event": "task_loaded", "task": tn, "rows": len(y), "positives": int(y.sum()),
                 "entities": int(gt[task.entity_col].nunique())})
    return by_db, checks
