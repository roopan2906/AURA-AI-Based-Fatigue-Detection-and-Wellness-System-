from fastapi.testclient import TestClient
from app.main import app


def test_health_and_frontend():
    with TestClient(app) as client:
        assert client.get('/api/health').json()['trained_model_loaded'] is False
        assert client.get('/').status_code==200

def test_session_metrics_analytics_and_cleanup():
    with TestClient(app) as client:
        client.delete('/api/data')
        started=client.post('/api/sessions/start')
        assert started.status_code==200
        sid=started.json()['id']
        metric=client.post('/api/fatigue/predict',json={'ear':.15,'left_ear':.14,'right_ear':.16,'mar':.2,'blink_rate_per_minute':25,'sample_count':9})
        assert metric.status_code==200 and metric.json()['estimate']['score'] is not None
        assert len(client.get('/api/analytics/daily').json())>=1
        assert client.post('/api/sessions/end').json()['status']=='completed'
        assert client.get(f'/api/sessions/{sid}').status_code==200
        assert client.delete('/api/data').json()['deleted'] is True

def test_feedback_validation_recommendation_and_calibration():
    with TestClient(app) as client:
        client.delete('/api/data')
        assert client.post('/api/recommendations/feedback',json={'recommendation_id':999,'feedback':'maybe'}).status_code==422
        suggestion=client.get('/api/recommendations/current')
        assert suggestion.status_code==200
        assert suggestion.json()['action'] in {'short_break','eye_relaxation','stretch','walk','hydrate','brightness','rest','continue'}
        feedback=client.post('/api/recommendations/feedback',json={'recommendation_id':suggestion.json()['id'],'feedback':'helpful'})
        assert feedback.status_code==200
        assert 'not evidence' in feedback.json()['note']
        assert client.post('/api/recommendations/feedback',json={'recommendation_id':suggestion.json()['id'],'feedback':'helpful'}).status_code==409
        assert client.post('/api/calibration/complete',json={'ear_samples':[.2]*3}).status_code==422
        result=client.post('/api/calibration/complete',json={'ear_samples':[.3]*40})
        assert result.status_code==200
        assert .2 < result.json()['ear_threshold'] < .23
        assert client.post('/api/reports/generate',json={'format':'csv'}).headers['content-type'].startswith('text/csv')
        client.delete('/api/data')
