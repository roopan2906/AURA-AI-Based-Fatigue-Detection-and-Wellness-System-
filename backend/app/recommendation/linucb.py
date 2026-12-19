"""Small persistent LinUCB implementation with bounded, explicit feedback rewards."""
import json, os
import numpy as np

class LinUCB:
    def __init__(self, actions, dimension=8, alpha=.7, state_path=None):
        self.actions = list(actions)
        self.dimension, self.alpha, self.state_path = dimension, alpha, state_path
        self.A = {a: np.eye(dimension) for a in self.actions}
        self.b = {a: np.zeros(dimension) for a in self.actions}
        self.counts = {a: 0 for a in self.actions}
        if state_path and os.path.exists(state_path): self.load()
    def choose(self, context):
        x = np.asarray(context, dtype=float)
        if x.shape != (self.dimension,): raise ValueError(f"Context must have {self.dimension} values")
        x = np.clip(x, -1, 1)
        scores = {}
        for action in self.actions:
            inv = np.linalg.inv(self.A[action]); theta = inv @ self.b[action]
            scores[action] = float(theta @ x + self.alpha * np.sqrt(max(0, x @ inv @ x)))
        selected = max(self.actions, key=lambda a: scores[a])
        return selected, scores
    def update(self, action, context, reward):
        if action not in self.A: raise ValueError("Unknown recommendation action")
        x = np.asarray(context, dtype=float)
        if x.shape != (self.dimension,): raise ValueError(f"Context must have {self.dimension} values")
        r = float(np.clip(reward, -1, 1)); x = np.clip(x, -1, 1)
        self.A[action] += np.outer(x, x); self.b[action] += r * x; self.counts[action] += 1
        self.save()
    def save(self):
        if not self.state_path: return
        os.makedirs(os.path.dirname(self.state_path) or '.', exist_ok=True)
        tmp = self.state_path + '.tmp'
        with open(tmp, 'w') as f: json.dump({"actions": self.actions, "dimension": self.dimension, "alpha": self.alpha,
          "A": {a: m.tolist() for a,m in self.A.items()}, "b": {a:v.tolist() for a,v in self.b.items()}, "counts":self.counts}, f)
        os.replace(tmp, self.state_path)
    def load(self):
        with open(self.state_path) as f: data=json.load(f)
        if data.get("actions") != self.actions or data.get("dimension") != self.dimension: return
        self.A={a:np.asarray(data["A"][a],dtype=float) for a in self.actions}
        self.b={a:np.asarray(data["b"][a],dtype=float) for a in self.actions}
        self.counts=data.get("counts",self.counts)
