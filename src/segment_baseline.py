"""세션별 고객 유형 비교. 원본 02의 분기와 추정 설정을 유지한 후속 검증.

이번 포트폴리오 후속 검증용으로 2027년 1월에 추가했다. 프로젝트 당시 팀 분석이나 발표 결과에 포함되지 않는다.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

MEAN = "session_mean_stay_hours"
SPAN = "session_stay_range_hours"
KEY = ["user_uuid", "trial_date"]


def groups(frame):
    for name, repeated in [("S", False), ("R", True)]:
        yield name, frame[frame.session_count.ge(2).eq(repeated)]


def fit(train):
    """두 방법 모두 훈련 연도에서만 학습. 중앙값과 동률이면 짧은 쪽으로 둔다."""
    params = {}
    for name, group in groups(train):
        cols = [MEAN] if name == "S" else [MEAN, SPAN]
        x = np.log1p(group[cols].astype(float))
        if name == "S":
            center, scale, cov = x.mean(), x.std(ddof=0), "full"
        else:
            center, scale, cov = x.median(), x.quantile(.75) - x.quantile(.25), "tied"
        if len(group) < 2 or not (scale > 0).all():
            raise ValueError("학습 집단의 표본 또는 변동 부족")
        model = GaussianMixture(n_components=2, covariance_type=cov, n_init=5,
                                max_iter=300, reg_covar=1e-6, random_state=42)
        model.fit((x - center) / scale)
        if not model.converged_:
            raise ValueError("GMM 미수렴")
        params[name] = (group[MEAN].median(), cols, center, scale, model)
    return params


def assign(params, valid):
    table = pd.DataFrame(index=valid.index, columns=["rule", "gmm"])
    for name, group in groups(valid):
        if group.empty:
            continue
        limit, cols, center, scale, model = params[name]
        x = (np.log1p(group[cols].astype(float)) - center) / scale
        short = np.argmin(model.means_[:, 0])
        table.loc[group.index, "rule"] = np.where(group[MEAN] <= limit, name+"1", name+"2")
        table.loc[group.index, "gmm"] = np.where(model.predict(x) == short, name+"1", name+"2")
    return table


def split(data):
    use = ["trial_year", "session_count", MEAN, SPAN] + KEY
    mask = data.common_eligible.eq(True) & data.is_primary_split.eq(True)
    s = data.loc[mask & data.trial_year.isin([2021, 2022]), use].reset_index(drop=True)
    if s[KEY].isna().any().any() or s.duplicated(KEY).any() or s.user_uuid.duplicated().any():
        raise ValueError("주 분석 표본의 고객 키 누락·중복 또는 연도 간 유출")
    for col in ["session_count", MEAN, SPAN]:
        s[col] = pd.to_numeric(s[col], errors="raise").astype(float)
        v = s.loc[s.session_count.ge(2), col] if col == SPAN else s[col]
        if not np.isfinite(v).all() or (v < 0).any():
            raise ValueError("적격 세션 변수 결측 또는 범위 오류")
    if not (s.session_count.ge(1) & s.session_count.mod(1).eq(0)).all():
        raise ValueError("세션 수 오류")
    train, valid = [s[s.trial_year == year] for year in (2021, 2022)]
    if any(g.empty for frame in (train, valid) for _, g in groups(frame)):
        raise ValueError("필수 비교 집단 누락")
    return train, valid


def profile(valid, labels):
    result = {}
    for label, g in valid.groupby(labels):
        result[label] = {"n": len(g), "median_hours": float(g[MEAN].median()),
                         "median_range": float(g[SPAN].median()) if label[0] == "R" else None}
    return result


@threadpool_limits.wrap(limits=1)
def compare(data, repeats=30):
    train, valid = split(data)
    params = fit(train)
    labels = assign(params, valid)
    scores = {m: [] for m in labels}
    for seed in range(42, 42 + repeats):
        sub = pd.concat([g.sample(frac=.8, random_state=seed) for _, g in groups(train)])
        new = assign(fit(sub), valid)
        for method in labels:
            scores[method].append(adjusted_rand_score(labels[method], new[method]))
    # 분기 기준이 같아 전체 일치도가 높을 수 있다. 반복 집단도 별도로 비교한다.
    out = {"train": len(train), "valid": len(valid), "refits": repeats,
           "rule_hours": {k: float(v[0]) for k, v in params.items()}}
    for key, g in [("all", valid), *groups(valid)]:
        z = labels.loc[g.index]
        out[key] = {"n": len(z), "different": int(z.rule.ne(z.gmm).sum()),
                    "cross_rows_rule": pd.crosstab(z.rule, z.gmm).to_dict("index")}
    for m, vals in scores.items():
        out[m] = {"profile": profile(valid, labels[m]),
                  "ari_mean": float(np.mean(vals)), "ari_min": float(min(vals))}
    return out


@threadpool_limits.wrap(limits=1)
def d3_compare(data, summary, daily):
    """별도 D3 검토. D0~D2 특성만으로 학습한 규칙과 GMM의 추가 설명력을 비교한다."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder

    train, valid = split(data)
    params = fit(train)
    frame = pd.concat([train, valid])
    z = frame[KEY + ["trial_year"]].join(assign(params, frame)).copy()
    ctx = daily.loc[daily.relative_day.eq(2), KEY + ["has_any_record"]].copy()
    d3 = summary[KEY + ["d3_record"]].copy()
    for df in (z, ctx, d3):
        df["trial_date"] = pd.to_datetime(df.trial_date)
        if df.duplicated(KEY).any() or df[KEY].isna().any().any():
            raise ValueError("D3 결합 키 오류")
    ref = d3.merge(ctx, on=KEY, how="left", validate="one_to_one")
    z = z.merge(ref, on=KEY, how="inner", validate="one_to_one")
    if z[["d3_record", "has_any_record"]].isna().any().any():
        raise ValueError("D2 또는 D3 결측을 미방문으로 바꿀 수 없음")
    for col in ["d3_record", "has_any_record"]:
        z[col] = z[col].astype(str).str.lower().map(
            {"true":1, "false":0, "1":1, "0":0, "1.0":1, "0.0":0})
        if z[col].isna().any():
            raise ValueError("D2·D3는 이진값 필요")
    z["weekday"] = (z.trial_date + pd.Timedelta(days=3)).dt.dayofweek
    tr, va = [z[z.trial_year == yr] for yr in (2021, 2022)]
    if tr.d3_record.nunique() != 2 or va.trial_date.nunique() < 2:
        raise ValueError("D3 평가 표본 부족")
    errors = {}
    for name in ("context", "rule", "gmm"):
        columns = ["has_any_record", "weekday"] + ([] if name == "context" else [name])
        model = make_pipeline(OneHotEncoder(handle_unknown="ignore"),
                              LogisticRegression(C=1, max_iter=1000, random_state=42))
        model.fit(tr[columns], tr.d3_record)
        errors[name] = (model.predict_proba(va[columns])[:,1] - va.d3_record.to_numpy())**2
    # 같은 날짜에 속한 관측치를 함께 재표집한다. 재학습 없는 평가 오차 차이다.
    gain = errors["rule"] - errors["gmm"]
    block = pd.Series(gain).groupby(va.trial_date.to_numpy()).agg(["sum","size"]).to_numpy()
    rng = np.random.default_rng(42)
    draws = block[rng.integers(0, len(block), size=(4000, len(block)))].sum(axis=1)
    return {"train": len(tr), "valid": len(va), "excluded_train": len(train)-len(tr),
            "excluded_valid": len(valid)-len(va), "brier": {k:float(v.mean()) for k,v in errors.items()},
            "rule_minus_gmm": float(gain.mean()),
            "ci95": np.quantile(draws[:,0]/draws[:,1], [.025,.975]).tolist()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features", type=Path)
    parser.add_argument("--d3", type=Path, help="segment_D3_comparison.csv")
    parser.add_argument("--daily", type=Path, help="trial_daily.csv")
    args = parser.parse_args()
    if bool(args.d3) != bool(args.daily):
        parser.error("D3 결과와 일별 기록을 함께 지정하세요")
    data = pd.read_parquet(args.features)
    result = compare(data)
    counts = {k: v["n"] for k, v in result["gmm"]["profile"].items()}
    if result["train"] != 1597 or counts != {"S1": 464, "S2": 809, "R1": 170, "R2": 653}:
        raise SystemExit("기준 표본 또는 GMM 유형 규모 불일치. 결과 사용 중단")
    if args.d3:
        def read(path, cols):
            return pd.read_csv(path, encoding="utf-8-sig", usecols=KEY + cols,
                               dtype={"user_uuid": data.user_uuid.dtype})
        result["d3_rule_comparison"] = d3_compare(
            data, read(args.d3, ["d3_record"]), read(args.daily, ["relative_day","has_any_record"]))
        if result["d3_rule_comparison"]["valid"] != 2085:
            raise SystemExit("D3 검증 표본 불일치. 결합 조건 확인 필요")
    print(json.dumps(result, indent=2, allow_nan=False))
