import numpy as np
import pytest
from app.recommendation.linucb import LinUCB
from app.recommendation.recommendation_engine import RecommendationEngine,ACTIONS

def test_linucb_choice_and_update(tmp_path):
    model=LinUCB(list(ACTIONS),dimension=8,state_path=str(tmp_path/'bandit.json'))
    context=[.8,.2,.3,.4,0,0,0,1]
    action,scores=model.choose(context)
    assert action in ACTIONS and len(scores)==8
    model.update(action,context,1)
    assert model.counts[action]==1
    restored=LinUCB(list(ACTIONS),dimension=8,state_path=str(tmp_path/'bandit.json'))
    assert restored.counts[action]==1
    assert np.allclose(restored.A[action],model.A[action])

def test_linucb_rejects_invalid_context():
    with pytest.raises(ValueError): LinUCB(list(ACTIONS)).choose([1,2])

def test_safe_defaults_without_feedback():
    engine=RecommendationEngine(LinUCB(list(ACTIONS)))
    assert engine.recommend([.8,0,0,0,0,0,0,1])['action']=='rest'
    assert engine.recommend([0,0,0,0,0,0,0,1])['action']=='continue'
