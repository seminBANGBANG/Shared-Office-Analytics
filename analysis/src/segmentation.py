import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import RobustScaler, StandardScaler


def space(frame: pd.DataFrame) -> pd.DataFrame:
    """Common comparison space. Only the baseline encodes missing spread as zero."""
    return np.log1p(frame[["mean", "spread", "count"]].fillna(0))


def fit(frame: pd.DataFrame, seed: int = 73) -> dict:
    """Fit both alternatives on the training cohort only."""
    active = frame[frame["count"] > 0]
    scaler = StandardScaler().fit(space(active))
    km = KMeans(n_clusters=4, n_init=10, random_state=seed).fit(scaler.transform(space(active)))
    models = {"baseline": (scaler, km)}
    for prefix, mask, columns, transform, covariance in [
        ("S", active["count"] == 1, ["mean"], StandardScaler(), "full"),
        ("R", active["count"] > 1, ["mean", "spread"], RobustScaler(), "tied"),
    ]:
        x = np.log1p(active.loc[mask, columns])
        z = transform.fit_transform(x)
        model = GaussianMixture(2, covariance_type=covariance, random_state=seed,
                                n_init=5, max_iter=300).fit(z)
        if not model.converged_:
            raise RuntimeError("GMM failed to converge")
        order = np.argsort(model.means_[:, 0])
        models[prefix] = (columns, transform, model, order)
    return models


def predict(models: dict, frame: pd.DataFrame) -> pd.DataFrame:
    """Keep unobserved cases separate and flag ambiguous assignments."""
    result = pd.DataFrame(index=frame.index, data={"type": "unassigned", "baseline": -1,
                                                   "confidence": np.nan})
    mask = frame["count"] > 0
    scaler, km = models["baseline"]
    if mask.any():
        result.loc[mask, "baseline"] = km.predict(scaler.transform(space(frame[mask])))
    for prefix, selected in [("S", frame["count"] == 1), ("R", frame["count"] > 1)]:
        if not selected.any():
            continue
        columns, transform, model, order = models[prefix]
        z = transform.transform(np.log1p(frame.loc[selected, columns]))
        prob = model.predict_proba(z)[:, order]
        result.loc[selected, "type"] = [prefix + str(i + 1) for i in prob.argmax(axis=1)]
        result.loc[selected, "confidence"] = prob.max(axis=1)
    result["review"] = result.confidence.lt(0.8) | result.confidence.isna()
    return result
