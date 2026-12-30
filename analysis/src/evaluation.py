import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, silhouette_score, calinski_harabasz_score
from .segmentation import fit, predict, space


def evaluate(train: pd.DataFrame, valid: pd.DataFrame, repeats: int = 20) -> pd.DataFrame:
    """Compare partitions on identical held-out cases and a common feature space."""
    models = fit(train)
    valid = valid[valid["count"] > 0]
    reference = predict(models, valid)
    z = models["baseline"][0].transform(space(valid))
    scores = {key: [] for key in ("baseline", "type")}
    for i in range(repeats):
        sample = train.sample(frac=0.8, random_state=i)
        alternative = predict(fit(sample, i), valid)
        for key in scores:
            scores[key].append(adjusted_rand_score(reference[key], alternative[key]))
    return pd.DataFrame({key: {"Silhouette": silhouette_score(z, reference[key]),
                              "CH": calinski_harabasz_score(z, reference[key]),
                              "mean ARI": np.mean(values), "min ARI": min(values)}
                         for key, values in scores.items()}).T


def psi(train: pd.Series, later: pd.Series) -> float:
    """Compare non-missing durations with fixed training quantile bins."""
    a, b = train.dropna(), later.dropna()
    edges = np.r_[-np.inf, np.unique(a.quantile(np.arange(0.1, 1, 0.1))), np.inf]
    p, q = (np.histogram(v, edges)[0] + 0.5 for v in (a, b))
    p, q = p / p.sum(), q / q.sum()
    return float(np.sum((q - p) * np.log(q / p)))
