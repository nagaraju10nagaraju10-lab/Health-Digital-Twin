import sys
import io
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
except AttributeError:
     pass
import numpy as np
import pandas as pd
import time
import json
import matplotlib # Use Agg backend for non-interactive saving
matplotlib.use('Agg') # Set backend BEFORE importing pyplot
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_squared_error, classification_report
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import collections # Added for defaultdict
import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import os

# ==================== FIREBASE INITIALIZATION ====================
SERVICE_ACCOUNT_KEY_PATH = r'D:\Python programs\serviceAccountKey.json.json'
db = None

try:
    if not os.path.exists(SERVICE_ACCOUNT_KEY_PATH):
        raise FileNotFoundError(f"Service account key not found at: {SERVICE_ACCOUNT_KEY_PATH}")
    if not firebase_admin._apps:
        cred = credentials.Certificate(SERVICE_ACCOUNT_KEY_PATH)
        firebase_admin.initialize_app(cred)
        print("Firebase Admin SDK initialized successfully.")
    else:
        print("Firebase Admin SDK already initialized.")
    db = firestore.client()
except Exception as e:
    print(f"Error initializing Firebase Admin SDK: {e}")
    # sys.exit("Exiting due to Firebase initialization failure.")

# ==================== SECURITY AND DATA ENCRYPTION ====================
# --- EncryptionManager Class (No changes needed here) ---
class EncryptionManager:
    """Manages encryption and decryption of sensitive healthcare data."""
    def __init__(self, password=None):
        if password is None:
            password = "default_secure_password_for_db_v2"
        salt = b'firestore_salt_456_abc'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32, salt=salt, iterations=390000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        self.cipher = Fernet(key)

    def encrypt(self, data):
        """Encrypt data (string or dict/list/number/bool) for Firebase storage."""
        if isinstance(data, (dict, list)):
            data_bytes = json.dumps(data).encode('utf-8')
        elif isinstance(data, str):
            data_bytes = data.encode('utf-8')
        elif isinstance(data, bytes):
            data_bytes = data
        else: # Handle numbers, bools etc.
            data_bytes = str(data).encode('utf-8')
        return base64.urlsafe_b64encode(self.cipher.encrypt(data_bytes)).decode('utf-8')

    def decrypt(self, encrypted_b64_string):
        """Decrypt data stored as base64 string from Firebase."""
        if not isinstance(encrypted_b64_string, str):
            return encrypted_b64_string
        try:
            encrypted_data = base64.urlsafe_b64decode(encrypted_b64_string.encode('utf-8'))
            decrypted_bytes = self.cipher.decrypt(encrypted_data)
            decrypted_string = decrypted_bytes.decode('utf-8')
            try:
                return json.loads(decrypted_string)
            except json.JSONDecodeError:
                try: return int(decrypted_string)
                except ValueError:
                    try: return float(decrypted_string)
                    except ValueError:
                        if decrypted_string.lower() == 'true': return True
                        if decrypted_string.lower() == 'false': return False
                        return decrypted_string
        except Exception as e:
            print(f"Decryption failed: {e}. Type: {type(encrypted_b64_string)}. Returning raw data snippet: {str(encrypted_b64_string)[:50]}...")
            return encrypted_b64_string

# ==================== DIGITAL TWIN ARCHITECTURE ====================
# --- DigitalTwin Class (No changes needed here) ---
class DigitalTwin:
    """Digital Twin implementation with Firestore persistence."""
    _collection_name = 'digital_twins_healthcare_v3'

    def __init__(self, patient_id, name):
        self.patient_id = patient_id
        self.name = name
        self.vital_signs = {}
        self.medication_history = []
        self.chronic_conditions = []
        self.last_update_timestamp = None
        self.ml_models = {}
        self.predictions = {}
        self.alert_thresholds = {}
        self.latest_recommendations = {}

    def update_vital_signs(self, vital_signs_data):
        """Updates vital signs and returns any triggered alerts."""
        cleaned_data = {}
        for k, v in vital_signs_data.items():
            try:
                cleaned_data[k] = float(v)
            except (ValueError, TypeError):
                cleaned_data[k] = v
        self.vital_signs.update(cleaned_data)
        self.last_update_timestamp = time.time()
        return self._check_critical_conditions()

    def add_medication(self, medication_data):
        """Adds a medication record with a timestamp."""
        if isinstance(medication_data, dict) and 'name' in medication_data:
             medication_data['timestamp'] = time.time()
             self.medication_history.append(medication_data)
        else:
             print(f"Warning: Invalid medication data format: {medication_data}")

    def get_current_medication_names(self):
        """Returns a set of unique names from the medication history."""
        return set(med['name'] for med in self.medication_history if isinstance(med, dict) and 'name' in med)

    def add_chronic_condition(self, condition):
        """Adds a chronic condition if not already present."""
        if isinstance(condition, str) and condition not in self.chronic_conditions:
            self.chronic_conditions.append(condition)

    def set_alert_threshold(self, vital_sign, min_value, max_value):
        """Sets the min/max alert thresholds for a specific vital sign."""
        try:
            self.alert_thresholds[vital_sign] = {'min': float(min_value), 'max': float(max_value)}
        except (ValueError, TypeError):
            print(f"Warning: Invalid threshold values for {vital_sign}. Must be numeric.")

    def _check_critical_conditions(self):
        """Checks current vital signs against set thresholds."""
        alerts = []
        for vital_sign, thresholds in self.alert_thresholds.items():
            if vital_sign in self.vital_signs:
                value = self.vital_signs[vital_sign]
                try:
                    numeric_value = float(value)
                    min_val = thresholds['min']
                    max_val = thresholds['max']
                    if numeric_value < min_val or numeric_value > max_val:
                        alerts.append(f"ALERT: {vital_sign} ({numeric_value:.1f}) outside range [{min_val:.1f}-{max_val:.1f}]")
                except (ValueError, TypeError):
                    pass
        return alerts

    def add_ml_model(self, model_name, model):
        """Adds a trained ML model to the twin's in-memory store."""
        self.ml_models[model_name] = model

    def predict(self, model_name, input_data):
        """Generates a prediction using a stored ML model."""
        if model_name not in self.ml_models:
            raise ValueError(f"Model '{model_name}' not found in digital twin for {self.patient_id}")
        model = self.ml_models[model_name]
        try:
            if input_data.ndim == 1: input_data = input_data.reshape(1, -1)
            prediction = model.predict(input_data)
            if isinstance(prediction, np.ndarray):
                stored_prediction = prediction.tolist() if prediction.size > 1 else prediction.item()
            else: stored_prediction = prediction
            self.predictions[model_name] = stored_prediction
            return prediction
        except Exception as e:
            print(f"Error during prediction with model '{model_name}' for {self.patient_id}: {e}")
            self.predictions[model_name] = f"Prediction Error: {e}"
            raise

    def add_recommendation(self, recommendation_type, details):
         """Adds or updates a recommendation."""
         self.latest_recommendations[recommendation_type] = details

    def to_dict(self, encryptor: EncryptionManager = None):
        """Convert twin state to dictionary, optionally encrypting sensitive fields."""
        data = {
            'patient_id': self.patient_id, 'name': self.name,
            'vital_signs': self.vital_signs, 'medication_history': self.medication_history,
            'chronic_conditions': self.chronic_conditions, 'last_update_timestamp': self.last_update_timestamp,
            'alert_thresholds': self.alert_thresholds, 'predictions': self.predictions,
            'latest_recommendations': self.latest_recommendations
        }
        if encryptor:
            try: data['vital_signs'] = encryptor.encrypt(data['vital_signs'])
            except Exception as e: print(f"Error encrypting vital_signs for {self.patient_id}: {e}")
            try: data['medication_history'] = encryptor.encrypt(data['medication_history'])
            except Exception as e: print(f"Error encrypting medication_history for {self.patient_id}: {e}")
            try: data['predictions'] = encryptor.encrypt(data['predictions'])
            except Exception as e: print(f"Error encrypting predictions for {self.patient_id}: {e}")
            try: data['latest_recommendations'] = encryptor.encrypt(data['latest_recommendations'])
            except Exception as e: print(f"Error encrypting latest_recommendations for {self.patient_id}: {e}")
        return data

    def save_to_firebase(self, db_client, encryptor: EncryptionManager):
        """Saves the current state of the digital twin to Firestore, encrypting fields."""
        if not db_client: return False
        try:
            doc_ref = db_client.collection(self._collection_name).document(self.patient_id)
            data_to_save = self.to_dict(encryptor=encryptor)
            doc_ref.set(data_to_save, merge=True)
            return True
        except Exception as e:
            print(f"Error saving digital twin {self.patient_id} to Firestore: {e}")
            return False

    @classmethod
    def load_from_firebase(cls, db_client, patient_id, encryptor: EncryptionManager):
        """Loads a digital twin state from Firestore, decrypting fields."""
        if not db_client: return None
        try:
            doc_ref = db_client.collection(cls._collection_name).document(patient_id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                twin = cls(patient_id, data.get('name', 'Unknown'))
                twin.vital_signs = encryptor.decrypt(data.get('vital_signs', {}))
                twin.medication_history = encryptor.decrypt(data.get('medication_history', []))
                twin.predictions = encryptor.decrypt(data.get('predictions', {}))
                twin.latest_recommendations = encryptor.decrypt(data.get('latest_recommendations', {}))
                twin.chronic_conditions = data.get('chronic_conditions', [])
                twin.last_update_timestamp = data.get('last_update_timestamp')
                twin.alert_thresholds = data.get('alert_thresholds', {})

                # Validation after Decryption
                if not isinstance(twin.vital_signs, dict): twin.vital_signs = {}
                if not isinstance(twin.medication_history, list): twin.medication_history = []
                twin.medication_history = [item for item in twin.medication_history if isinstance(item, dict)]
                if not isinstance(twin.predictions, dict): twin.predictions = {}
                if not isinstance(twin.latest_recommendations, dict): twin.latest_recommendations = {}
                if not isinstance(twin.chronic_conditions, list): twin.chronic_conditions = []
                if not isinstance(twin.alert_thresholds, dict): twin.alert_thresholds = {}
                return twin
            else:
                print(f"No digital twin document found for {patient_id} in collection '{cls._collection_name}'.")
                return None
        except Exception as e:
            print(f"Error loading digital twin {patient_id} from Firestore: {e}")
            return None

# ==================== ACCESS CONTROL (In-Memory Example) ====================
# --- RoleBasedAccessControl Class (No changes needed here) ---
class RoleBasedAccessControl:
    """Implements role-based access control (in-memory version)."""
    ROLES = {
        'doctor': ['read_all', 'update_medication', 'update_conditions', 'read_recommendations', 'update_vitals'],
        'nurse': ['read_vitals', 'update_vitals', 'read_recommendations'],
        'patient': ['read_own', 'read_own_recommendations'],
        'admin': ['read_all', 'update_all', 'delete_all', 'manage_users']
    }
    def __init__(self):
        self.users = {}

    def add_user(self, username, password, role):
        if role not in self.ROLES: raise ValueError(f"Unknown role: {role}")
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        self.users[username] = {'password_hash': hashed_password, 'role': role}
        print(f"User '{username}' added with role '{role}'.")

    def authenticate(self, username, password):
        if username not in self.users: return False
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        return self.users[username]['password_hash'] == hashed_password

    def check_permission(self, username, action, patient_id_accessed=None):
        """Checks if a user has permission for an action, considering patient context."""
        if username not in self.users: return False
        user_role = self.users[username]['role']
        allowed_actions = self.ROLES.get(user_role, [])
        if user_role == 'admin': return True
        if user_role == 'patient':
            is_own_data_action = action.startswith('read_own')
            if action in allowed_actions:
                 if is_own_data_action and patient_id_accessed == username: return True
                 elif not is_own_data_action: return True
            return False
        return action in allowed_actions

# ==================== ML MODEL IMPLEMENTATION ====================
# --- HealthcareMLModel Class (No changes needed here) ---
class HealthcareMLModel:
    """Implements machine learning models for healthcare predictions."""
    def __init__(self):
        self.models = {}

    def train_disease_progression_model(self, training_data, target):
        """Trains a regression model for disease progression score."""
        print("Training Disease Progression Model (Gradient Boosting Regressor)...")
        X, y = training_data, target
        if X.shape[0] != y.shape[0]: raise ValueError(f"Feature/target row mismatch")
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model_pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('regressor', GradientBoostingRegressor(n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42))
        ])
        try: model_pipeline.fit(X_train, y_train)
        except Exception as e: print(f"ERROR training Disease Progression model: {e}"); raise
        y_pred = model_pipeline.predict(X_test); mse = mean_squared_error(y_test, y_pred)
        print(f"  Disease Progression Model - Test MSE: {mse:.4f}")
        self.models['disease_progression'] = model_pipeline
        return model_pipeline, mse

    def train_intervention_model(self, training_data, target):
        """Train a classification model to suggest optimal interventions."""
        print("Training Intervention Recommendation Model (Random Forest Classifier)...")
        X, y = training_data, target
        if X.shape[0] != y.shape[0]: raise ValueError(f"Feature/target row mismatch")
        unique_labels = np.unique(y); target_names = [str(label) for label in unique_labels]
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        model_pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('classifier', RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced'))
        ])
        try: model_pipeline.fit(X_train, y_train)
        except Exception as e: print(f"ERROR training Intervention model: {e}"); raise
        y_pred = model_pipeline.predict(X_test); accuracy = accuracy_score(y_test, y_pred)
        print(f"  Intervention Model - Test Accuracy: {accuracy:.4f}")
        report = classification_report(y_test, y_pred, labels=unique_labels, target_names=target_names, zero_division=0)
        print("  Classification Report:\n", report)
        self.models['intervention'] = model_pipeline
        return model_pipeline, accuracy

    def predict_disease_progression(self, patient_data):
        """Predicts disease progression score using the trained model."""
        if 'disease_progression' not in self.models: raise ValueError("Disease progression model not trained.")
        model = self.models['disease_progression']
        if patient_data.ndim == 1: patient_data = patient_data.reshape(1, -1)
        return model.predict(patient_data)

    def recommend_intervention(self, patient_data):
        """Recommends an intervention using the trained classification model."""
        if 'intervention' not in self.models: raise ValueError("Intervention model not trained.")
        model = self.models['intervention']
        if patient_data.ndim == 1: patient_data = patient_data.reshape(1, -1)
        return model.predict(patient_data)

# ==================== SAMPLE DATA GENERATION (for ML Training) ====================
# --- generate_patient_data Function (No changes needed here) ---
def generate_patient_data(num_patients=150, timepoints=60):
    """Generate synthetic sample patient data FOR ML TRAINING ONLY."""
    print(f"Generating synthetic data: {num_patients} patients, {timepoints} timepoints each...")
    vital_sign_ranges = {
        'heart_rate':(50, 110), 'blood_pressure_systolic':(80, 160), 'blood_pressure_diastolic':(50, 100),
        'temperature':(35.8, 37.8), 'oxygen_saturation':(90, 100), 'respiratory_rate':(10, 25),
        'glucose_level':(60, 180)
    }
    chronic_conditions = ['diabetes_type_2','hypertension','copd','heart_failure','asthma','arthritis', 'ckd']
    medications_map = {
        'diabetes_type_2':['Metformin','Glipizide','Januvia','Invokana', 'Insulin Glargine'],
        'hypertension':['Lisinopril','Amlodipine','Losartan','Hydrochlorothiazide', 'Metoprolol'],
        'copd':['Albuterol Inhaler','Tiotropium','Fluticasone/Salmeterol','Budesonide/Formoterol', 'Roflumilast'],
        'heart_failure':['Carvedilol','Furosemide','Lisinopril','Spironolactone','Entresto', 'Digoxin'],
        'asthma':['Albuterol Inhaler','Fluticasone Propionate','Montelukast','Budesonide/Formoterol', 'Omalizumab'],
        'arthritis':['Ibuprofen','Naproxen','Celecoxib','Prednisone','Methotrexate', 'Adalimumab'],
        'ckd': ['Epoetin Alfa', 'Sevelamer', 'Calcitriol', 'Lisinopril']
    }
    all_patient_data, disease_progression_targets, intervention_targets = [], [], []
    interventions = ['medication_adjustment','lifestyle_change','specialist_referral', 'immediate_care','continue_monitoring']
    all_possible_meds = sorted(list(set(med for cond_meds in medications_map.values() for med in cond_meds)))
    all_possible_conditions = sorted(chronic_conditions)

    try:
         from tqdm import tqdm
         patient_range = tqdm(range(1, num_patients + 1), desc="Generating Patient Data")
    except ImportError: patient_range = range(1, num_patients + 1)

    for patient_id in patient_range:
        patient_conditions = np.random.choice(all_possible_conditions, size=np.random.randint(0, 5), replace=False).tolist()
        baseline_vitals = {}
        for vital, (min_val, max_val) in vital_sign_ranges.items():
             base = np.random.uniform(min_val, max_val)
             if 'diabetes_type_2' in patient_conditions and vital == 'glucose_level': base = np.random.uniform(110, 250)
             if 'hypertension' in patient_conditions or 'ckd' in patient_conditions:
                  if vital == 'blood_pressure_systolic': base += np.random.uniform(15, 40)
                  if vital == 'blood_pressure_diastolic': base += np.random.uniform(8, 20)
             if 'copd' in patient_conditions or 'asthma' in patient_conditions:
                  if vital == 'oxygen_saturation': base = np.random.uniform(88, 95)
                  if vital == 'respiratory_rate': base += np.random.uniform(2, 6)
             if 'heart_failure' in patient_conditions:
                  if vital == 'heart_rate': base += np.random.uniform(10, 25)
                  if vital == 'respiratory_rate': base += np.random.uniform(1, 4)
             if 'ckd' in patient_conditions:
                 if vital == 'blood_pressure_systolic': base += np.random.uniform(5, 15)
                 if vital == 'temperature': base -= np.random.uniform(0, 0.3)
             baseline_vitals[vital] = np.clip(base, vital_sign_ranges[vital][0]*0.8, vital_sign_ranges[vital][1]*1.2)

        patient_meds_at_start = []
        for condition in patient_conditions:
             if condition in medications_map:
                  num_meds = np.random.randint(1, 3); meds_for_cond = medications_map[condition]
                  if len(meds_for_cond) >= num_meds: patient_meds_at_start.extend(np.random.choice(meds_for_cond, size=num_meds, replace=False))

        for t in range(timepoints):
            current_vitals = baseline_vitals.copy(); progression_factor = 0
            for vital, base_val in baseline_vitals.items():
                 noise = np.random.normal(0, (vital_sign_ranges[vital][1] - vital_sign_ranges[vital][0]) * 0.03); trend = 0
                 if patient_id % 5 == 0 and t > timepoints // 3:
                     if 'diabetes_type_2' in patient_conditions and vital == 'glucose_level': trend = (t - timepoints // 3) * 0.6
                     if 'hypertension' in patient_conditions and vital == 'blood_pressure_systolic': trend = (t - timepoints // 3) * 0.4
                     if ('copd' in patient_conditions or 'heart_failure' in patient_conditions):
                          if vital == 'oxygen_saturation': trend = -(t - timepoints // 3) * 0.2
                          if vital == 'respiratory_rate': trend = (t - timepoints // 3) * 0.15
                     if 'ckd' in patient_conditions and vital == 'blood_pressure_systolic': trend += (t - timepoints // 3) * 0.1
                 current_vitals[vital] = np.clip(base_val + noise + trend, vital_sign_ranges[vital][0]*0.7, vital_sign_ranges[vital][1]*1.5)
                 progression_factor += abs(trend) * 0.1

            current_med_names = list(set(patient_meds_at_start))
            vital_values = [current_vitals.get(k, 0) for k in vital_sign_ranges.keys()]
            med_features = [1 if med in current_med_names else 0 for med in all_possible_meds]
            condition_features = [1 if cond in patient_conditions else 0 for cond in all_possible_conditions]
            all_features = vital_values + med_features + condition_features + [t, patient_id]

            progression_score = progression_factor; num_abnormal = 0; severity_score = 0
            for vital, (min_val, max_val) in vital_sign_ranges.items():
                 value = current_vitals[vital]
                 if value > max_val * 1.5 or value < min_val * 0.6: severity_score += 3; num_abnormal += 1
                 elif value > max_val * 1.2 or value < min_val * 0.8: severity_score += 1; num_abnormal += 1
            progression = np.clip(severity_score / 1.5 + num_abnormal / 2.0 + progression_score + np.random.uniform(-0.5, 0.5), 0, 10)

            is_critical, needs_med_adjustment, needs_specialist, needs_lifestyle = False, False, False, False
            crit_thresh, med_adj_thresh, life_thresh = 1.8, 1.4, 1.15
            for vital, (min_val, max_val) in vital_sign_ranges.items():
                  value = current_vitals[vital]
                  if value > max_val * crit_thresh or value < min_val * (2-crit_thresh): is_critical = True; break
                  elif value > max_val * med_adj_thresh or value < min_val * (2-med_adj_thresh): needs_med_adjustment = True
                  elif value > max_val * life_thresh or value < min_val * (2-life_thresh): needs_lifestyle = True
            if ('ckd' in patient_conditions and severity_score > 4) or \
               (len(patient_conditions) >= 3 and severity_score > 5): needs_specialist = True

            if is_critical: intervention = 'immediate_care'
            elif needs_specialist: intervention = 'specialist_referral'
            elif needs_med_adjustment and patient_conditions: intervention = 'medication_adjustment'
            elif needs_lifestyle: intervention = 'lifestyle_change'
            else: intervention = 'continue_monitoring'

            all_patient_data.append(all_features)
            disease_progression_targets.append(progression)
            intervention_targets.append(intervention)

    X = np.array(all_patient_data)
    y_progression = np.array(disease_progression_targets)
    y_intervention = np.array(intervention_targets)
    feature_names = list(vital_sign_ranges.keys()) + all_possible_meds + all_possible_conditions + ['timepoint', 'patient_id']

    print(f"Generated data shapes: X={X.shape}, y_progression={y_progression.shape}, y_intervention={y_intervention.shape}")
    print(f"Number of features generated: {len(feature_names)}")
    if np.isnan(X).any() or np.isinf(X).any():
        print("WARNING: NaNs or Infs detected in generated feature data!"); X = np.nan_to_num(X)
    return X, y_progression, y_intervention, feature_names, medications_map, all_possible_meds, all_possible_conditions

# ==================== MEDICATION RECOMMENDATION LOGIC ====================
# --- recommend_medications Function (No changes needed here) ---
def recommend_medications(twin: DigitalTwin, medications_map: dict):
    """Provides potential medication suggestions based on chronic conditions."""
    conditions = twin.chronic_conditions; current_med_names = twin.get_current_medication_names()
    if not conditions: return ["No chronic conditions recorded."]
    suggestions = {}
    for condition in conditions:
        if condition in medications_map:
            relevant_suggestions = [med for med in medications_map[condition] if med not in current_med_names]
            if relevant_suggestions: suggestions[condition] = relevant_suggestions
    if not suggestions: return ["Patient appears to be on standard medications for recorded conditions, or no suggestions mapped."]
    output_lines = ["Potential Medication Options (Consult Clinician):"]
    for condition, meds in suggestions.items(): output_lines.append(f"  For {condition}: {', '.join(meds)}")
    return output_lines

# ==================== DIGITAL TWIN SIMULATION (REUSABLE FUNCTION) ====================
def run_digital_twin_simulation(patient_id: str,
                                output_log_file: str,
                                db_client,
                                encryptor: EncryptionManager,
                                ml_model: HealthcareMLModel,
                                medications_map: dict,
                                all_possible_meds_sorted: list,
                                all_chronic_conditions_sorted: list,
                                feature_names: list, # Passed feature names
                                rbac: RoleBasedAccessControl):
    """
    Runs the simulation for a single patient, loading/saving state from/to Firestore,
    logging results, and generating a vital signs plot.
    """
    if not db_client:
        print(f"Firestore client not available. Cannot run simulation for {patient_id}.")
        return None

    # --- Data structure for plotting ---
    hourly_vitals_history = collections.defaultdict(list)
    # Define which vitals to plot
    vitals_to_plot = ['heart_rate', 'blood_pressure_systolic', 'oxygen_saturation', 'glucose_level', 'respiratory_rate', 'temperature']


    try:
        with open(output_log_file, 'w', encoding='utf-8') as log_f:
            start_time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            log_f.write(f"===== AI Digital Twin Simulation Log =====\nPatient ID: {patient_id}\nSim Start: {start_time_str}\n{'='*40}\n\n")
            print(f"\n--- Starting Simulation for Patient: {patient_id} ---")
            print(f"Logging output to: {output_log_file}")

            # --- Load or Create Digital Twin ---
            log_f.write(f"Attempting to load digital twin for patient {patient_id} from Firestore...\n")
            patient_twin = DigitalTwin.load_from_firebase(db_client, patient_id, encryptor)

            if patient_twin is None:
                log_f.write(f"No existing twin found. Creating new digital twin for {patient_id}...\n")
                print(f"Creating new digital twin for {patient_id}...")
                # Define different initial states for different patients
                if patient_id == "PT98765":
                     patient_twin = DigitalTwin(patient_id, "Jane Smith"); patient_twin.add_chronic_condition("hypertension"); patient_twin.add_chronic_condition("asthma")
                     patient_twin.set_alert_threshold("blood_pressure_systolic", 85, 150); patient_twin.set_alert_threshold("heart_rate", 55, 115); patient_twin.set_alert_threshold("oxygen_saturation", 91, 100)
                     initial_meds = [{"name": "Amlodipine", "dosage": "5mg", "frequency": "once daily"}, {"name": "Albuterol Inhaler", "dosage": "90mcg", "frequency": "as needed"}]
                     initial_vitals = {'heart_rate': 78, 'blood_pressure_systolic': 145, 'blood_pressure_diastolic': 92, 'temperature': 36.7, 'oxygen_saturation': 96, 'respiratory_rate': 18, 'glucose_level': 95}
                elif patient_id == "PT12345":
                     patient_twin = DigitalTwin(patient_id, "John Doe"); patient_twin.add_chronic_condition("diabetes_type_2"); patient_twin.add_chronic_condition("ckd")
                     patient_twin.set_alert_threshold("glucose_level", 70, 180); patient_twin.set_alert_threshold("blood_pressure_systolic", 90, 160); patient_twin.set_alert_threshold("heart_rate", 50, 100)
                     initial_meds = [{"name": "Metformin", "dosage": "1000mg", "frequency": "twice daily"}, {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily"}]
                     initial_vitals = {'heart_rate': 72, 'blood_pressure_systolic': 155, 'blood_pressure_diastolic': 88, 'temperature': 36.5, 'oxygen_saturation': 97, 'respiratory_rate': 16, 'glucose_level': 165}
                else:
                     patient_twin = DigitalTwin(patient_id, f"Patient {patient_id}"); patient_twin.add_chronic_condition("hypertension")
                     patient_twin.set_alert_threshold("blood_pressure_systolic", 90, 140); patient_twin.set_alert_threshold("heart_rate", 60, 100)
                     initial_meds = [{"name": "Lisinopril", "dosage": "5mg", "frequency": "once daily"}]
                     initial_vitals = {'heart_rate': 80, 'blood_pressure_systolic': 135, 'blood_pressure_diastolic': 85, 'temperature': 37.0, 'oxygen_saturation': 98, 'respiratory_rate': 14, 'glucose_level': 90}

                for med in initial_meds: patient_twin.add_medication(med)
                patient_twin.update_vital_signs(initial_vitals)
                log_f.write("Saving newly created twin state to Firestore...\n")
                if not patient_twin.save_to_firebase(db_client, encryptor):
                    log_f.write("ERROR: Failed to save initial state!\n"); print(f"ERROR saving initial state for {patient_id}!"); return None
            else:
                log_f.write(f"Successfully loaded existing twin state for {patient_id}.\n"); print(f"Successfully loaded existing twin state for {patient_id}.")
                if not patient_twin.vital_signs:
                    log_f.write("Loaded twin has no vitals, setting defaults & saving...\n"); print("Loaded twin has no vitals, setting defaults...")
                    default_vitals = {'heart_rate': 75, 'blood_pressure_systolic': 130, 'blood_pressure_diastolic': 80, 'temperature': 36.8, 'oxygen_saturation': 97, 'respiratory_rate': 16, 'glucose_level': 100}
                    patient_twin.update_vital_signs(default_vitals); patient_twin.save_to_firebase(db_client, encryptor)

            # Link ML models
            patient_twin.add_ml_model("disease_progression", ml_model.models.get('disease_progression'))
            patient_twin.add_ml_model("intervention", ml_model.models.get('intervention'))
            log_f.write("ML models linked.\n")

            # --- Initial State Log ---
            log_f.write("\n--- Initial State ---\n")
            log_f.write(f" Name: {patient_twin.name}\n")
            log_f.write(f" Conditions: {', '.join(patient_twin.chronic_conditions) or 'None'}\n")
            log_f.write(f" Med History #: {len(patient_twin.medication_history)}\n")
            log_f.write(f" Current Meds: {', '.join(patient_twin.get_current_medication_names()) or 'None'}\n")
            log_f.write(f" Thresholds: {json.dumps(patient_twin.alert_thresholds)}\n")
            log_f.write(" Vitals (Initial):\n")
            for vital, value in patient_twin.vital_signs.items():
                try: log_f.write(f"    {vital}: {float(value):.1f}\n")
                except: log_f.write(f"    {vital}: {value}\n")

            # <<< REMOVED/COMMENTED OUT SECTION THAT ADDED INITIAL VITALS TO PLOT HISTORY >>>
            # # --- Populate initial history for plotting ---
            # # if vital in vitals_to_plot: # This 'vital' comes from iterating patient_twin.vital_signs.items()
            # #      try: hourly_vitals_history[vital].append(float(value))
            # #      except (ValueError, TypeError): hourly_vitals_history[vital].append(np.nan)
            # # # Ensure all plotted vitals have an initial entry
            # # for vp in vitals_to_plot:
            # #     if vp not in hourly_vitals_history: hourly_vitals_history[vp].append(np.nan)
            # <<< END OF REMOVED SECTION >>>


            # --- Feature vector creation helper ---
            def create_feature_vector(twin, current_time_step, base_patient_id_numeric, all_meds_list, all_cond_list, vital_sign_order_list):
                 vital_values = [twin.vital_signs.get(k, 0) for k in vital_sign_order_list]
                 current_med_names = twin.get_current_medication_names()
                 med_features = [1 if med in current_med_names else 0 for med in all_meds_list]
                 cond_features = [1 if cond in twin.chronic_conditions else 0 for cond in all_cond_list]
                 feature_vec = np.array(vital_values + med_features + cond_features + [current_time_step, base_patient_id_numeric])
                 expected_length = len(vital_sign_order_list) + len(all_meds_list) + len(all_cond_list) + 2
                 if len(feature_vec) != expected_length:
                     error_msg = f"FATAL: Feature vector length mismatch! Expected {expected_length}, Got {len(feature_vec)}."
                     print(error_msg); log_f.write(error_msg + "\n"); raise ValueError(error_msg)
                 return feature_vec.reshape(1, -1)

            # Derive the vital sign order using passed feature_names
            vital_sign_order = [fn for fn in feature_names if fn not in all_possible_meds_sorted and fn not in all_chronic_conditions_sorted and fn not in ['timepoint', 'patient_id']]

            # Derive numeric ID
            try: sim_patient_id_numeric = int(''.join(filter(str.isdigit, patient_id))) or hash(patient_id) % 1000
            except: sim_patient_id_numeric = hash(patient_id) % 1000

            # --- Initial Prediction ---
            log_f.write("\n--- Initial ML Predictions ---\n")
            try:
                 input_features = create_feature_vector(patient_twin, 0, sim_patient_id_numeric, all_possible_meds_sorted, all_chronic_conditions_sorted, vital_sign_order)
                 progression_pred = patient_twin.predict("disease_progression", input_features)
                 intervention_pred = patient_twin.predict("intervention", input_features)
                 prog_score = progression_pred.item() if isinstance(progression_pred, np.ndarray) and progression_pred.size==1 else progression_pred
                 interv_rec = intervention_pred[0] if isinstance(intervention_pred, np.ndarray) else intervention_pred
                 log_f.write(f"  Progression Score: {float(prog_score):.2f}/10\n"); log_f.write(f"  Intervention: {interv_rec}\n")
                 print(f" Initial ML Predictions: Progression={float(prog_score):.2f}, Intervention='{interv_rec}'")
                 patient_twin.add_recommendation("intervention", interv_rec)
                 if not patient_twin.save_to_firebase(db_client, encryptor): log_f.write("WARNING: Failed to save state after initial prediction.\n")
            except Exception as e: log_f.write(f"ERROR initial prediction: {e}\n"); print(f"Error initial prediction {patient_id}: {e}"); return None

            # --- Simulation Loop (24 Hours) ---
            print(f"\n--- Simulating 24 Hours for {patient_id} ---")
            log_f.write("\n" + "="*15 + " Start 24-Hour Simulation " + "="*15 + "\n")
            num_hours_to_simulate = 24

            for hour in range(1, num_hours_to_simulate + 1): # Hour 1 to 24
                sim_time_str = time.strftime("%H:%M:%S")
                log_f.write(f"\n--- Hour {hour} ({sim_time_str}) ---\n")

                # Simulate Vital Sign Changes
                new_vitals = patient_twin.vital_signs.copy()
                if 'heart_rate' in new_vitals: new_vitals['heart_rate'] += np.random.uniform(-1, 3)
                if 'blood_pressure_systolic' in new_vitals: new_vitals['blood_pressure_systolic'] += np.random.uniform(-2, 4)
                if 'oxygen_saturation' in new_vitals: new_vitals['oxygen_saturation'] = max(85, new_vitals['oxygen_saturation'] - np.random.uniform(0.1, 0.8))
                if 'glucose_level' in new_vitals and 'diabetes_type_2' in patient_twin.chronic_conditions: new_vitals['glucose_level'] = max(50, new_vitals['glucose_level'] + np.random.uniform(-15, 20))
                new_vitals['heart_rate'] = np.clip(new_vitals.get('heart_rate', 70), 40, 180)
                new_vitals['blood_pressure_systolic'] = np.clip(new_vitals.get('blood_pressure_systolic', 120), 70, 250)
                new_vitals['oxygen_saturation'] = np.clip(new_vitals.get('oxygen_saturation', 98), 85, 100)
                new_vitals['glucose_level'] = np.clip(new_vitals.get('glucose_level', 100), 40, 500)
                new_vitals['respiratory_rate'] = np.clip(new_vitals.get('respiratory_rate', 16) + np.random.uniform(-1, 1.5), 8, 30)
                new_vitals['temperature'] = np.clip(new_vitals.get('temperature', 37.0) + np.random.uniform(-0.2, 0.2), 35, 41)

                # Update Twin State & Check Alerts
                alerts = patient_twin.update_vital_signs(new_vitals)

                log_f.write("  Updated Vital Signs:\n")
                vitals_log = []
                for vital, value in patient_twin.vital_signs.items():
                    try: vitals_log.append(f"{vital}: {float(value):.1f}")
                    except: vitals_log.append(f"{vital}: {value}")
                log_f.write(f"    {', '.join(vitals_log)}\n")

                if alerts: log_f.write(f"  !! Alerts Detected: {'; '.join(alerts)} !!\n"); print(f"  Hour {hour} Alerts: {alerts}")

                # --- Store vitals for plotting ---
                for vital_name in vitals_to_plot:
                    value = patient_twin.vital_signs.get(vital_name) # Get the value for *this hour*
                    try: hourly_vitals_history[vital_name].append(float(value))
                    except (ValueError, TypeError, AttributeError): hourly_vitals_history[vital_name].append(np.nan) # Use NaN if missing/invalid

                # Make New Predictions & Recommendations
                try:
                    input_features = create_feature_vector(patient_twin, hour, sim_patient_id_numeric, all_possible_meds_sorted, all_chronic_conditions_sorted, vital_sign_order)
                    progression_pred = patient_twin.predict("disease_progression", input_features)
                    intervention_pred = patient_twin.predict("intervention", input_features)
                    prog_score = progression_pred.item() if isinstance(progression_pred, np.ndarray) and progression_pred.size==1 else progression_pred
                    interv_rec = intervention_pred[0] if isinstance(intervention_pred, np.ndarray) else intervention_pred
                    patient_twin.add_recommendation("intervention", interv_rec)

                    log_f.write("  ML Predictions:\n")
                    log_f.write(f"    Progression Score: {float(prog_score):.2f}/10\n")
                    log_f.write(f"    Intervention: '{interv_rec}'\n")

                    if interv_rec == 'medication_adjustment':
                        med_recs_output = recommend_medications(patient_twin, medications_map)
                        log_f.write("  Medication Adjustment Suggested:\n"); [log_f.write(f"    {line}\n") for line in med_recs_output]
                        print(f"  Hour {hour}: Med Adjustment Suggested.")
                        current_med_recommendation_details = {"conditions": patient_twin.chronic_conditions, "options": med_recs_output}
                        patient_twin.add_recommendation("medication_options", current_med_recommendation_details)

                except Exception as e: log_f.write(f"ERROR prediction @Hr{hour}: {e}\n"); print(f"ERROR prediction @Hr{hour} {patient_id}: {e}"); break

                # Save Updated State to Firestore
                if not patient_twin.save_to_firebase(db_client, encryptor):
                     log_f.write(f"WARNING: Failed save @Hr{hour}\n"); print(f"WARNING: Failed save @Hr{hour} {patient_id}")

            # --- End Simulation Loop ---
            log_f.write("\n" + "="*15 + " End 24-Hour Simulation " + "="*15 + "\n")

            # --- Generate and Save Plot ---
            print(f"\n--- Generating Vital Signs Plot for {patient_id} ---")
            log_f.write("\n--- Generating Plot ---\n")
            try:
                num_vitals = len(vitals_to_plot)
                ncols = int(np.ceil(np.sqrt(num_vitals)))
                nrows = int(np.ceil(num_vitals / ncols))

                fig = plt.figure(figsize=(ncols * 4, nrows * 3))
                plot_hours = range(1, num_hours_to_simulate + 1) # X-axis data (1 to 24)

                for i, vital_name in enumerate(vitals_to_plot):
                    ax = fig.add_subplot(nrows, ncols, i + 1)
                    # Check if data exists AND length is now correct (24)
                    if vital_name in hourly_vitals_history and len(hourly_vitals_history[vital_name]) == num_hours_to_simulate:
                         vital_data = hourly_vitals_history[vital_name]
                         # Check if there's any valid data to plot (ignore if all NaN)
                         if not np.all(np.isnan(vital_data)):
                              ax.plot(plot_hours, vital_data, marker='.', linestyle='-', markersize=4)
                              ax.set_title(vital_name.replace('_', ' ').title())
                              ax.set_xlabel("Hour")
                              ax.set_ylabel("Value")
                              ax.grid(True, linestyle='--', alpha=0.6)
                              tick_interval = max(1, num_hours_to_simulate // 6)
                              ax.set_xticks(range(0, num_hours_to_simulate + 1, tick_interval)) # Start ticks at 0 or 1? 1 makes more sense for Hour 1-24
                              ax.set_xticks(range(tick_interval, num_hours_to_simulate + 1, tick_interval))
                         else:
                              # Handle case where data exists but is all NaN
                              ax.set_title(f"{vital_name.replace('_', ' ').title()} (All NaN)")
                              ax.text(0.5, 0.5, 'Invalid data', horizontalalignment='center', verticalalignment='center', transform=ax.transAxes)
                    else:
                         # This case should now be less likely, but handles missing keys or wrong length
                         ax.set_title(f"{vital_name.replace('_', ' ').title()} (Data Error)")
                         ax.text(0.5, 0.5, f'Data length error\n(Expected {num_hours_to_simulate}, Got {len(hourly_vitals_history.get(vital_name, []))})',
                                 horizontalalignment='center', verticalalignment='center', transform=ax.transAxes, fontsize=8)


                fig.suptitle(f"24-Hour Vital Signs Trend for Patient {patient_id}", fontsize=14)
                plt.tight_layout(rect=[0, 0.03, 1, 0.95])

                plot_filename = f"patient_{patient_id}_vitals_plot.png"
                plt.savefig(plot_filename)
                plt.close(fig) # Close the figure
                log_f.write(f"Vital signs plot saved to: {plot_filename}\n")
                print(f"Plot saved to {plot_filename}")

            except Exception as plot_err:
                log_f.write(f"ERROR generating plot: {plot_err}\n")
                print(f"ERROR generating plot for {patient_id}: {plot_err}")


            # --- Final Summary ---
            log_f.write("\n\n" + "="*40 + "\nFINAL SUMMARY\n" + "="*40 + "\n")
            print("\n--- Generating Final Summary ---")
            final_twin_state = DigitalTwin.load_from_firebase(db_client, patient_id, encryptor)

            if final_twin_state:
                log_f.write(f"Patient ID: {final_twin_state.patient_id}\nName: {final_twin_state.name}\n")
                log_f.write(f"Conditions: {', '.join(final_twin_state.chronic_conditions) or 'None'}\n")
                log_f.write(f"Med History #: {len(final_twin_state.medication_history)}\n")
                med_hist_summary = [f"{med.get('name','?')} ({med.get('dosage','?')})" for med in final_twin_state.medication_history[-5:]]
                log_f.write(f"Latest Meds: {', '.join(med_hist_summary) or 'None'}\n")

                log_f.write("\nFinal Vitals:\n")
                for vital, value in final_twin_state.vital_signs.items():
                    try: log_f.write(f"    {vital}: {float(value):.1f}\n")
                    except: log_f.write(f"    {vital}: {value}\n")

                final_alerts = final_twin_state._check_critical_conditions()
                log_f.write(f"\nActive Alerts: {'; '.join(final_alerts) if final_alerts else 'None'}\n")

                log_f.write("\nFinal Predictions:\n")
                final_progression_raw = final_twin_state.predictions.get('disease_progression', "N/A")
                final_intervention = final_twin_state.predictions.get('intervention', "N/A")
                progression_display = "N/A"
                if isinstance(final_progression_raw, (int, float)): progression_display = f"{float(final_progression_raw):.2f}/10"
                elif isinstance(final_progression_raw, list) and len(final_progression_raw) > 0:
                     try: progression_display = f"{float(final_progression_raw[0]):.2f}/10"
                     except: progression_display = str(final_progression_raw[0])
                else: progression_display = str(final_progression_raw)
                log_f.write(f"    Progression Score: {progression_display}\n")
                log_f.write(f"    Intervention: {final_intervention}\n")

                final_med_rec = final_twin_state.latest_recommendations.get("medication_options")
                if final_med_rec and isinstance(final_med_rec, dict):
                    log_f.write("    Medication Options:\n"); options = final_med_rec.get('options', [])
                    [log_f.write(f"      {opt_line}\n") for opt_line in options[:5]]
                    if len(options) > 5: log_f.write("      ...\n")
                elif final_intervention == 'medication_adjustment': log_f.write("    Med adjustment suggested, no specific options recorded.\n")

                final_timestamp_unix = final_twin_state.last_update_timestamp
                final_time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(final_timestamp_unix)) if final_timestamp_unix else "N/A"
                log_f.write(f"\nLast Update Timestamp: {final_time_str}\n")
            else:
                log_f.write("\nERROR: Could not reload final state from Firestore.\n")
                print(f"ERROR: Could not reload final state for {patient_id}.")

            end_time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            log_f.write("\n" + "="*40 + f"\nSim End: {end_time_str}\n===== End of Log =====\n")
            print(f"--- Simulation Complete for Patient: {patient_id} ---")
            return final_twin_state

    except IOError as e: print(f"FATAL ERROR: Cannot write log {output_log_file}. Error: {e}"); return None
    except Exception as e:
         print(f"FATAL ERROR during simulation for {patient_id}: {e}")
         import traceback; print(traceback.format_exc())
         try:
              with open(output_log_file, 'a', encoding='utf-8') as err_log:
                  err_log.write(f"\n\n===== SIMULATION FAILED =====\nError: {e}\n{traceback.format_exc()}")
         except: pass
         return None

# ==================== MAIN EXECUTION ====================
if __name__ == "__main__":
    if not db: print("\nFirestore unavailable. Exiting."); sys.exit(1)

    print("\n" + "="*30 + " Starting Main Execution " + "="*30)

    print("\nInitializing Encryption Manager...")
    encryptor = EncryptionManager("a_very_secure_password_!@#$%^&*()_+") # Use secure password management

    print("\nSetting up Role-Based Access Control (in-memory)...")
    rbac = RoleBasedAccessControl()
    rbac.add_user("doctor_smith", "doctorP@ssw0rd", "doctor"); rbac.add_user("nurse_jones", "nurseSecr3t", "nurse")
    rbac.add_user("PT98765", "patientPass1", "patient"); rbac.add_user("PT12345", "patientPass2", "patient")
    rbac.add_user("sys_admin", "adminSecure123", "admin")

    print("\nGenerating synthetic data for ML model training (once)...")
    try:
        X_train_data, y_progression, y_intervention, feature_names, \
        medications_map, all_possible_meds_sorted, all_chronic_conditions_sorted = \
            generate_patient_data(num_patients=200, timepoints=100)
    except Exception as e: print(f"FATAL ERROR during data generation: {e}"); sys.exit(1)

    print(f"  Total features in names list: {len(feature_names)}")
    num_vitals_calculated = len(feature_names) - len(all_possible_meds_sorted) - len(all_chronic_conditions_sorted) - 2
    print(f"  Number of vital signs: {num_vitals_calculated}")
    print(f"  Number of medication features: {len(all_possible_meds_sorted)}")
    print(f"  Number of condition features: {len(all_chronic_conditions_sorted)}")

    print("\nTraining machine learning models (once)...")
    ml_model_trainer = HealthcareMLModel()
    try:
        if X_train_data.shape[1] != len(feature_names): raise ValueError(f"Feature count mismatch! Data: {X_train_data.shape[1]}, Names: {len(feature_names)}")
        prog_model, _ = ml_model_trainer.train_disease_progression_model(X_train_data, y_progression)
        int_model, _ = ml_model_trainer.train_intervention_model(X_train_data, y_intervention)
    except Exception as e: print(f"FATAL ERROR during ML training: {e}"); import traceback; print(traceback.format_exc()); sys.exit(1)

    patient_ids_to_simulate = ["PT98765", "PT12345"]
    final_states = {}

    for p_id in patient_ids_to_simulate:
        log_filename = f"patient_{p_id}_simulation_log.txt"
        final_twin = run_digital_twin_simulation(
            patient_id=p_id, output_log_file=log_filename, db_client=db,
            encryptor=encryptor, ml_model=ml_model_trainer, medications_map=medications_map,
            all_possible_meds_sorted=all_possible_meds_sorted, all_chronic_conditions_sorted=all_chronic_conditions_sorted,
            feature_names=feature_names, rbac=rbac
        )
        if final_twin:
            final_states[p_id] = final_twin
            print(f"Simulation & Plotting for {p_id} completed. Log: {log_filename}, Plot: patient_{p_id}_vitals_plot.png")
        else:
            print(f"Simulation for {p_id} FAILED. Check log file {log_filename} and console output.")

    print("\n" + "="*30 + " Main Execution Finished " + "="*30)