import pytest
from app.detection.eye_analysis import eye_aspect_ratio
from app.detection.yawn_detection import mouth_aspect_ratio
from app.detection.blink_detection import BlinkTracker
from app.detection.temporal import TemporalFeatures
from app.detection.fatigue_detector import estimate_fatigue

def test_ear_open_eye_geometry():
    assert eye_aspect_ratio([(0,0),(1,1),(2,1),(4,0),(2,-1),(1,-1)]) == pytest.approx(.5)

def test_ear_rejects_degenerate_width():
    with pytest.raises(ValueError): eye_aspect_ratio([(1,0)]*6)

def test_mar_open_mouth():
    points=[(0,0),(1,1),(2,2),(3,1),(4,0),(3,-1),(2,-2),(1,-1)]
    assert mouth_aspect_ratio(points)>0

def test_blink_tracker_does_not_count_prolonged_closure():
    t=BlinkTracker(threshold=.2)
    t.update(.1,1.0); t.update(.1,2.0); result=t.update(.3,3.0)
    assert result['blink_count_window']==0

def test_blink_tracker_counts_one_blink():
    t=BlinkTracker(threshold=.2)
    t.update(.1,1); result=t.update(.3,1.2)
    assert result['blink_count_window']==1
    assert result['blink_rate_per_minute']==pytest.approx(1)

def test_temporal_features_roll_and_ignore_out_of_order():
    t=TemporalFeatures(window_seconds=5)
    t.add(1,ear=.3); t.add(2,ear=.5)
    assert t.snapshot()['ear']==pytest.approx(.4)
    t.add(1.5,ear=.8)
    assert t.snapshot()['ear']==pytest.approx(.4)
    t.add(8,ear=.2)
    assert t.snapshot()['sample_count']==1

def test_insufficient_face_data_has_no_score():
    out=estimate_fatigue({'ear':None,'face_detected':False})
    assert out.score is None and out.level=='insufficient_data'

def test_score_bounded_and_transparent():
    out=estimate_fatigue({'ear':.1,'eye_closure_duration':2,'blink_rate_per_minute':40,'mar':1,'head_pitch':30,'sample_count':10})
    assert 0<=out.score<=100
    assert out.level in {'low','potential','elevated'}
    assert out.confidence is None
    assert set(out.contributions)=={'eye_closure','blink_pattern','yawning_indicator','head_posture'}
