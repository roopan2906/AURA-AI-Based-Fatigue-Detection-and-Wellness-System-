from .linucb import LinUCB

ACTIONS = {
 "short_break": ("Take a short break", "Step away from the screen for a few minutes."),
 "eye_relaxation": ("Relax your eyes", "Look into the distance and blink naturally for a moment."),
 "stretch": ("Stretch your body", "Try a gentle shoulder and neck stretch."),
 "walk": ("Take a short walk", "A brief walk can offer a change of pace."),
 "hydrate": ("Have some water", "If you are thirsty, take a moment to hydrate."),
 "brightness": ("Check screen brightness", "Adjust brightness to a comfortable level for your room."),
 "rest": ("Pause and rest", "Consider pausing work and resting if you feel tired."),
 "continue": ("Continue monitoring", "No strong indicators right now; keep listening to how you feel."),
}
class RecommendationEngine:
 def __init__(self, model): self.model=model
 def context(self, fatigue=0, closure=0, blink=15, session_minutes=0, recent_break=0, preference=0, feedback=0, quality=1):
  return [min(1,max(0,fatigue/100)),min(1,max(0,closure/3)),min(1,max(0,blink/40)),min(1,max(0,session_minutes/120)),min(1,max(0,recent_break)),min(1,max(0,preference)),min(1,max(0,feedback)),min(1,max(0,quality))]
 def recommend(self, context):
  # Before feedback history exists, offer safe contextual defaults rather than random exploration.
  if sum(self.model.counts.values()) == 0:
   action = "rest" if context[0] >= .65 else "eye_relaxation" if context[1] > .3 else "short_break" if context[3] > .7 else "continue"
   return {"action":action,"title":ACTIONS[action][0],"description":ACTIONS[action][1],"reason":"A conservative default based on recent monitoring indicators.","scores":{}}
  action,scores=self.model.choose(context)
  return {"action":action,"title":ACTIONS[action][0],"description":ACTIONS[action][1],"reason":"Selected from your preferences and optional feedback history.","scores":scores}
