from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from .config import FRONTEND_DIR, BANDIT_PATH
from .database import init_db, SessionLocal, SessionRecord, FatigueEvent, MetricRecord, RecommendationRecord, PreferenceRecord
from .detection.fatigue_detector import estimate_fatigue
from .recommendation.linucb import LinUCB
from .recommendation.recommendation_engine import RecommendationEngine

ACTIONS=["short_break","eye_relaxation","stretch","walk","hydrate","brightness","rest","continue"]
bandit=LinUCB(ACTIONS, state_path=BANDIT_PATH); recommender=RecommendationEngine(bandit)
active_session=None
calibration_state={"active":False,"ear_threshold":0.21,"baseline_ear":None,"completed_at":None}
current_state={"monitoring":False,"face_detected":False,"status":"Camera inactive","estimate":None,"features":{},"last_updated":None}
clients=set()
@asynccontextmanager
async def lifespan(app):
 init_db(); yield
app=FastAPI(title="AURA Wellness API",version="1.0.0",description="Local-first fatigue indicator and personalized wellness API.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:8000","http://127.0.0.1:8000"],allow_methods=["GET","POST","PUT","DELETE"],allow_headers=["Content-Type"])

class MetricInput(BaseModel):
 ear: float|None=None; left_ear:float|None=None; right_ear:float|None=None; mar:float|None=None
 blink_rate_per_minute:float=Field(default=0,ge=0,le=240); yawning_frequency_per_minute:float=Field(default=0,ge=0,le=30); eye_closure_duration:float=Field(default=0,ge=0,le=120)
 head_pitch:float=0; head_yaw:float=0; head_roll:float=0; ear_threshold:float=Field(default=.21,ge=.08,le=.4); face_detected:bool=True; sample_count:int=Field(default=1,ge=0); timestamp:float|None=None
class FeedbackInput(BaseModel): recommendation_id:int; feedback:str
class SettingsInput(BaseModel): settings:dict

def _utcnow(): return datetime.now(timezone.utc)
def _session_dict(s): return {"id":s.id,"started_at":s.started_at.isoformat(),"ended_at":s.ended_at.isoformat() if s.ended_at else None,"duration_seconds":s.duration_seconds,"status":s.status,"avg_fatigue":s.avg_fatigue,"fatigue_samples":s.fatigue_samples}
def _event_dict(e): return {"id":e.id,"session_id":e.session_id,"event_type":e.event_type,"occurred_at":e.occurred_at.isoformat(),"duration_seconds":e.duration_seconds,"score":e.score,"details":e.details}
def _persist_metric(db, inp:MetricInput):
 global current_state
 features=inp.model_dump(); estimate=estimate_fatigue(features, {"ear_threshold": features.get("ear_threshold", .21)})
 current_state={"monitoring":active_session is not None,"face_detected":inp.face_detected,"status":"Monitoring active" if active_session and inp.face_detected else "Face not detected" if active_session else "Camera inactive","estimate":estimate.__dict__,"features":features,"last_updated":_utcnow().isoformat()}
 if active_session:
  session=db.get(SessionRecord,active_session)
  if session:
   if estimate.score is not None:
    session.fatigue_samples+=1
    session.avg_fatigue=((session.avg_fatigue or 0)*(session.fatigue_samples-1)+estimate.score)/session.fatigue_samples
   db.add(MetricRecord(session_id=session.id,score=estimate.score,ear=inp.ear,mar=inp.mar,blink_rate=inp.blink_rate_per_minute,quality=estimate.quality,features=features))
   if estimate.score is not None and estimate.score>=65:
    recent=db.scalar(select(FatigueEvent).where(FatigueEvent.session_id==session.id,FatigueEvent.event_type=="elevated_estimate").order_by(desc(FatigueEvent.occurred_at)).limit(1))
    if not recent or (_utcnow()-recent.occurred_at).total_seconds()>300:
     db.add(FatigueEvent(session_id=session.id,event_type="elevated_estimate",score=estimate.score,details={"contributions":estimate.contributions,"quality":estimate.quality}))
   db.commit()
 return current_state

@app.get("/api/health")
def health(): return {"status":"ok","model":"transparent_heuristic_baseline","trained_model_loaded":False,"privacy":"webcam processing stays in the browser; only derived metrics are sent"}
@app.post("/api/sessions/start")
def start_session():
 global active_session,current_state
 if active_session: raise HTTPException(409,"A session is already active")
 db=SessionLocal(); row=SessionRecord(); db.add(row); db.commit(); db.refresh(row); active_session=row.id
 current_state.update({"monitoring":True,"status":"Monitoring active"}); result=_session_dict(row); db.close(); return result
@app.post("/api/sessions/end")
def end_session():
 global active_session,current_state
 if active_session is None: raise HTTPException(409,"No active session")
 db=SessionLocal(); row=db.get(SessionRecord,active_session); row.ended_at=_utcnow(); started=row.started_at if row.started_at.tzinfo else row.started_at.replace(tzinfo=timezone.utc); row.duration_seconds=max(0,(row.ended_at-started).total_seconds()); row.status="completed"; db.commit(); result=_session_dict(row); db.close(); active_session=None; current_state.update({"monitoring":False,"status":"Camera inactive"}); return result
@app.get("/api/monitoring/status")
def monitoring_status(): return current_state
@app.post("/api/calibration/start")
def calibration_start():
 calibration_state.update({"active":True,"samples":[]}); return {"status":"collecting","target_samples":40}
@app.post("/api/calibration/complete")
def calibration_complete(data:dict):
 values=data.get("ear_samples",[])
 if len(values)<10: raise HTTPException(422,"At least 10 valid EAR samples are required")
 clean=sorted(float(v) for v in values if .05<float(v)<.8)
 if len(clean)<10: raise HTTPException(422,"Not enough valid EAR samples")
 baseline=clean[int((len(clean)-1)*.65)]; calibration_state.update({"active":False,"baseline_ear":baseline,"ear_threshold":min(.27,max(.13,baseline*.72)),"completed_at":_utcnow().isoformat()})
 return {"status":"complete",**calibration_state}
@app.get("/api/calibration/status")
def calibration_status(): return {k:v for k,v in calibration_state.items() if k!="samples"}
@app.post("/api/reports/generate")
def generate_report(data:dict):
 fmt=data.get("format","json").lower(); db=SessionLocal(); rows=db.scalars(select(SessionRecord).order_by(desc(SessionRecord.started_at))).all()
 report={"generated_at":_utcnow().isoformat(),"sessions":[_session_dict(x) for x in rows],"events":[_event_dict(x) for x in db.scalars(select(FatigueEvent).order_by(desc(FatigueEvent.occurred_at))).all()],"privacy_note":"Contains derived metrics only; no video or medical conclusions."}; db.close()
 if fmt=="json":
  import json
  return Response(json.dumps(report,indent=2),media_type="application/json",headers={"Content-Disposition":"attachment; filename=aura-report.json"})
 if fmt=="csv":
  import csv,io
  out=io.StringIO(); writer=csv.DictWriter(out,fieldnames=["id","started_at","ended_at","duration_seconds","status","avg_fatigue","fatigue_samples"]);writer.writeheader();writer.writerows(report["sessions"])
  return Response(out.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=aura-report.csv"})
 raise HTTPException(422,"Supported report formats are json and csv; PDF export is not configured")
@app.post("/api/fatigue/predict")
def fatigue_predict(data:MetricInput):
 db=SessionLocal()
 try: return _persist_metric(db,data)
 finally: db.close()
@app.get("/api/fatigue/current")
def fatigue_current(): return current_state
@app.get("/api/sessions")
def sessions():
 db=SessionLocal(); rows=db.scalars(select(SessionRecord).order_by(desc(SessionRecord.started_at)).limit(100)).all(); result=[_session_dict(x) for x in rows]; db.close(); return result
@app.get("/api/sessions/{session_id}")
def session_detail(session_id:int):
 db=SessionLocal(); row=db.get(SessionRecord,session_id)
 if not row: db.close(); raise HTTPException(404,"Session not found")
 result={**_session_dict(row),"events":[_event_dict(e) for e in row.events]}; db.close(); return result
@app.get("/api/analytics/overview")
def overview():
 db=SessionLocal(); all_sessions=db.scalars(select(SessionRecord).order_by(desc(SessionRecord.started_at))).all(); events=db.scalars(select(FatigueEvent).order_by(desc(FatigueEvent.occurred_at)).limit(30)).all()
 result={"sessions_count":len(all_sessions),"total_monitoring_seconds":sum(x.duration_seconds for x in all_sessions),"average_fatigue":round(sum(x.avg_fatigue for x in all_sessions if x.avg_fatigue is not None)/max(1,sum(1 for x in all_sessions if x.avg_fatigue is not None)),1) if any(x.avg_fatigue is not None for x in all_sessions) else None,"events":[_event_dict(e) for e in events],"sessions":[_session_dict(x) for x in all_sessions[:14]]}; db.close(); return result
@app.get("/api/analytics/daily")
def daily():
 db=SessionLocal(); rows=db.scalars(select(MetricRecord).order_by(MetricRecord.timestamp)).all(); data=[{"timestamp":m.timestamp.isoformat(),"score":m.score,"ear":m.ear,"blink_rate":m.blink_rate} for m in rows]; db.close(); return data
@app.get("/api/analytics/events")
def event_list():
 db=SessionLocal(); rows=db.scalars(select(FatigueEvent).order_by(desc(FatigueEvent.occurred_at)).limit(200)).all(); result=[_event_dict(e) for e in rows]; db.close(); return result
@app.get("/api/recommendations/current")
def current_recommendation():
 features=current_state.get("features",{}); score=(current_state.get("estimate") or {}).get("score") or 0
 db=SessionLocal(); pref=db.get(PreferenceRecord,1); sensitivity=(pref.settings or {}).get("sensitivity","balanced") if pref else "balanced"
 preference_context={"gentle":.25,"balanced":.5,"attentive":.75}.get(sensitivity,.5)
 session_minutes=0
 if active_session:
  active=db.get(SessionRecord,active_session)
  if active:
   started=active.started_at if active.started_at.tzinfo else active.started_at.replace(tzinfo=timezone.utc)
   session_minutes=max(0,(_utcnow()-started).total_seconds()/60)
 context=recommender.context(score,features.get("eye_closure_duration",0),features.get("blink_rate_per_minute",15),session_minutes,0,preference_context,0,1 if current_state.get("face_detected") else 0)
 output=recommender.recommend(context); row=RecommendationRecord(session_id=active_session,action=output["action"],title=output["title"],description=output["description"],context=context); db.add(row); db.commit(); db.refresh(row); output["id"]=row.id; db.close(); return output
@app.post("/api/recommendations/feedback")
def recommendation_feedback(inp:FeedbackInput):
 if inp.feedback not in ("helpful","not_helpful","skipped","completed"): raise HTTPException(422,"Feedback must be helpful, not_helpful, skipped, or completed")
 db=SessionLocal(); row=db.get(RecommendationRecord,inp.recommendation_id)
 if not row: db.close(); raise HTTPException(404,"Recommendation not found")
 if row.feedback is not None: db.close(); raise HTTPException(409,"Feedback already recorded")
 row.feedback=inp.feedback; reward={"helpful":1,"completed":.3,"not_helpful":-1,"skipped":0}[inp.feedback]; bandit.update(row.action,row.context,reward); db.commit(); db.close(); return {"ok":True,"feedback":inp.feedback,"note":"Feedback tunes recommendations; it is not evidence that fatigue changed."}
@app.get("/api/recommendations/history")
def recommendation_history():
 db=SessionLocal(); rows=db.scalars(select(RecommendationRecord).order_by(desc(RecommendationRecord.created_at)).limit(50)).all(); result=[{"id":r.id,"action":r.action,"title":r.title,"feedback":r.feedback,"created_at":r.created_at.isoformat()} for r in rows]; db.close(); return result
@app.get("/api/settings")
def get_settings():
 db=SessionLocal(); row=db.get(PreferenceRecord,1); result=row.settings if row else {"display_name":"AURA user","theme":"light","sensitivity":"balanced","break_minutes":5,"focus_minutes":50,"notifications":True,"landmarks":True}; db.close(); return result
@app.put("/api/settings")
def put_settings(inp:SettingsInput):
 allowed={"display_name","theme","sensitivity","break_minutes","focus_minutes","notifications","landmarks","preferred_break","working_hours"}
 if set(inp.settings)-allowed: raise HTTPException(422,"Unsupported settings key")
 db=SessionLocal(); row=db.get(PreferenceRecord,1)
 if row is None: row=PreferenceRecord(id=1,settings={})
 row.settings={**(row.settings or {}),**inp.settings}; db.add(row); db.commit(); result=row.settings; db.close(); return result
@app.delete("/api/data")
def delete_data():
 global active_session,bandit,recommender
 db=SessionLocal()
 for model in (MetricRecord,FatigueEvent,RecommendationRecord,SessionRecord,PreferenceRecord): db.query(model).delete()
 db.commit(); db.close(); active_session=None
 try: Path(BANDIT_PATH).unlink(missing_ok=True)
 except OSError: pass
 bandit=LinUCB(ACTIONS,state_path=BANDIT_PATH); recommender=RecommendationEngine(bandit)
 calibration_state.update({"active":False,"ear_threshold":.21,"baseline_ear":None,"completed_at":None})
 current_state.update({"monitoring":False,"status":"Camera inactive","estimate":None,"features":{}}); return {"deleted":True}
@app.websocket("/ws/monitoring")
async def monitoring_ws(websocket:WebSocket):
 await websocket.accept(); clients.add(websocket)
 try:
  while True:
   payload=await websocket.receive_json()
   try:
    inp=MetricInput(**payload); db=SessionLocal()
    try: result=_persist_metric(db,inp)
    finally: db.close()
    await websocket.send_json(result)
   except Exception as exc: await websocket.send_json({"error":str(exc)})
 except WebSocketDisconnect: pass
 finally: clients.discard(websocket)

if FRONTEND_DIR.exists():
 app.mount("/static",StaticFiles(directory=FRONTEND_DIR),name="static")
 @app.get("/")
 def index(): return FileResponse(FRONTEND_DIR / "index.html")
 @app.get("/{page}.html")
 def pages(page:str):
  target=FRONTEND_DIR / f"{page}.html"
  if target.exists(): return FileResponse(target)
  raise HTTPException(404,"Page not found")
