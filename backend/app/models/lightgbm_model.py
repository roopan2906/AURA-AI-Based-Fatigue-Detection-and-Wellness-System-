"""Optional trained LightGBM model loader. No bundled or fabricated model is provided."""
from pathlib import Path
class FatigueModel:
 def __init__(self, model_path=None):
  self.model=None; self.feature_names=[]
  if model_path and Path(model_path).exists():
   import joblib
   self.model=joblib.load(model_path)
   names=getattr(self.model,"feature_names_in_",[])
   self.feature_names=list(names)
 def predict(self, features: dict):
  if self.model is None: return None
  import numpy as np
  vector=np.asarray([[features.get(k,0) for k in self.feature_names]],dtype=float)
  return self.model.predict_proba(vector)[0].tolist()
