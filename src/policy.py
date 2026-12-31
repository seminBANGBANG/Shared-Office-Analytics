"""하루 연락 인원을 맞춰 규칙과 모델을 비교하는 함수."""
import numpy as np


def daily_mask(frame, score):
    """날짜마다 규칙이 고른 인원만큼 점수가 높은 고객을 고른다. 동점은 고객 번호 순서로 정한다."""
    order = frame.assign(_score=np.asarray(score)).sort_values(
        ['day', '_score', 'user_uuid', 'trial_date'], ascending=[True, False, True, True]
    )
    budget = order.groupby('day')['rule'].transform('sum')
    picked = order.groupby('day').cumcount().lt(budget)
    return picked.reindex(frame.index)


def stats(frame, mask):
    """고른 고객 중 확인된 미방문과 결과를 모르는 고객을 나눠 센다."""
    chosen = frame.loc[mask, 'target']
    return {
        'selected': len(chosen),
        'hits': int(chosen.sum()),
        'unknown': int(chosen.isna().sum()),
        'hit_rate(%)': chosen.mean() * 100,
        'capture(%)': chosen.sum() / frame['target'].sum() * 100,
    }
