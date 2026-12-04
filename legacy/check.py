import streamlit as st
import pickle
import sys
import numpy as np
from pathlib import Path

import traceback

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / 'RandomForest.pkl'

try:
    with open(MODEL_PATH, 'rb') as model_file:
        model = pickle.load(model_file)
    print("Success")
except Exception as e:
    print("Failed")
    traceback.print_exc()
