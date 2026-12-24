"""Train only from a user-supplied, labeled dataset; never synthesize fatigue labels."""
def train_lightgbm(csv_path, target_column, output_path, subject_column=None):
 import json
 import numpy as np
 import pandas as pd
 import joblib
 from lightgbm import LGBMClassifier
 from sklearn.impute import SimpleImputer
 from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
 from sklearn.model_selection import GroupShuffleSplit, train_test_split
 from sklearn.pipeline import Pipeline
 data=pd.read_csv(csv_path).dropna(subset=[target_column]); y=data[target_column]
 groups=data[subject_column].copy() if subject_column and subject_column in data else None
 drop_columns=[target_column]+([subject_column] if groups is not None else [])
 X=data.drop(columns=drop_columns).select_dtypes(include=["number"]).replace([np.inf,-np.inf],np.nan)
 if X.empty: raise ValueError("No numeric feature columns remain after excluding target and subject ID")
 if y.nunique()<2: raise ValueError("At least two target classes are required")
 if groups is not None:
  train,test=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(X,y,groups))
  X_train,X_test,y_train,y_test=X.iloc[train],X.iloc[test],y.iloc[train],y.iloc[test]
 else:
  X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
 model=Pipeline([("imputer",SimpleImputer(strategy="median",keep_empty_features=True)),("classifier",LGBMClassifier(n_estimators=250,learning_rate=.04,max_depth=-1,random_state=42,verbosity=-1))])
 model.fit(X_train,y_train); pred=model.predict(X_test)
 p,r,f,_=precision_recall_fscore_support(y_test,pred,average="weighted",zero_division=0)
 results={"n_train":len(X_train),"n_test":len(X_test),"accuracy":float(accuracy_score(y_test,pred)),"precision_weighted":float(p),"recall_weighted":float(r),"f1_weighted":float(f),"confusion_matrix":confusion_matrix(y_test,pred).tolist(),"features":list(X.columns),"subject_independent_split":groups is not None}
 try:
  from sklearn.metrics import roc_auc_score
  probabilities=model.predict_proba(X_test)
  if len(model.classes_)==2: results["roc_auc"] = float(roc_auc_score(y_test,probabilities[:,1]))
 except (ValueError,AttributeError): results["roc_auc"] = None
 joblib.dump(model,output_path)
 with open(str(output_path)+".metrics.json","w") as f: json.dump(results,f,indent=2)
 return results
