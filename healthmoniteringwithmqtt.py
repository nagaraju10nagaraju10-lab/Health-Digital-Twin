import numpy as np
import pandas as pd
import json
import random
import datetime
import time
import os
import threading
import base64
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import MaxNLocator
import hashlib
import uuid
from typing import Dict, List, Any, Tuple, Optional
from queue import Queue, PriorityQueue
# Security and Encryption
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import jwt
# MQTT for Simulated Real-time Communication
import paho.mqtt.client as mqtt
# Firebase Integration
import firebase_admin
from firebase_admin import credentials, firestore
# Edge Computing and Microservices Simulation
from concurrent.futures import ThreadPoolExecutor
# Configure matplotlib for non-interactive environments
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime
import os
import numpy as np
from matplotlib.gridspec import GridSpec

plt.switch_backend('Agg')

# Create necessary directories
os.makedirs('patient_reports', exist_ok=True)
os.makedirs('patient_graphs', exist_ok=True)
os.makedirs('edge_processed_data', exist_ok=True)
os.makedirs('security_logs', exist_ok=True)

# =============================================
# Security and Authentication System
# =============================================

class SecurityManager:
    """Manages encryption, authentication, and authorization"""
    
    def __init__(self):
        # AES Encryption setup
        self.aes_key = os.urandom(32)  # 256-bit key
        self.iv = os.urandom(16)  # Initialization vector
        self.backend = default_backend()
        
        # JWT for authentication
        self.jwt_secret = os.urandom(32)
        
        # RBAC setup
        self.roles = {
            'doctor': ['read', 'write', 'update', 'emergency_access'],
            'nurse': ['read', 'update'],
            'admin': ['read', 'write', 'update', 'delete', 'manage_users'],
            'patient': ['read_own']
        }
        
        # User database (simulated)
        self.users = {
            'dr_smith': {
                'password_hash': self._hash_password('dr_smith_pass'),
                'role': 'doctor',
                'mfa_secret': self._generate_mfa_secret(),
                'user_id': 'USR001'
            },
            'nurse_jones': {
                'password_hash': self._hash_password('nurse_jones_pass'),
                'role': 'nurse',
                'mfa_secret': self._generate_mfa_secret(),
                'user_id': 'USR002'
            }
        }
        
        # Start logging
        self._log_security_event("Security system initialized")

    def _hash_password(self, password: str) -> str:
        """Create secure hash of password"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def _generate_mfa_secret(self) -> str:
        """Generate a secret key for MFA"""
        return base64.b32encode(os.urandom(20)).decode('utf-8')
    
    def _log_security_event(self, event: str) -> None:
        """Log security events with timestamp"""
        timestamp = datetime.datetime.now().isoformat()
        with open('security_logs/security_events.log', 'a', encoding='utf-8') as f:
            f.write(f"{timestamp} - {event}\n")
    
    def authenticate(self, username: str, password: str, mfa_code: str) -> Optional[str]:
        """Multi-factor authentication system
        Returns JWT token if successful, None otherwise"""
        if username not in self.users:
            self._log_security_event(f"Failed login attempt: unknown user {username}")
            return None
            
        user = self.users[username]
        password_hash = self._hash_password(password)
        
        if password_hash != user['password_hash']:
            self._log_security_event(f"Failed login attempt: incorrect password for {username}")
            return None
            
        # In a real system, verify MFA code against user['mfa_secret']
        # Here we'll simulate MFA success if the code is 6 digits
        if not (mfa_code.isdigit() and len(mfa_code) == 6):
            self._log_security_event(f"Failed login attempt: invalid MFA code for {username}")
            return None
            
        # Create JWT token
        payload = {
            'user_id': user['user_id'],
            'username': username,
            'role': user['role'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=8)
        }
        
        token = jwt.encode(payload, self.jwt_secret, algorithm='HS256')
        self._log_security_event(f"Successful login: {username}")
        return token
    
    def authorize(self, token: str, required_permission: str) -> bool:
        """Verify JWT token and check if user has required permission"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=['HS256'])
            user_role = payload['role']
            
            if required_permission in self.roles.get(user_role, []):
                return True
                
            self._log_security_event(f"Authorization failure: {payload['username']} attempted {required_permission}")
            return False
            
        except jwt.ExpiredSignatureError:
            self._log_security_event("Authorization failure: expired token")
            return False
        except jwt.InvalidTokenError:
            self._log_security_event("Authorization failure: invalid token")
            return False
    
    def encrypt_aes(self, data: str) -> bytes:
        """Encrypt data using AES-256 with proper padding"""
        # Convert to JSON and encode
        data_bytes = json.dumps(data).encode('utf-8')
        
        # Apply padding
        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        padded_data = padder.update(data_bytes) + padder.finalize()
        
        # Encrypt with AES
        cipher = Cipher(algorithms.AES(self.aes_key), modes.CBC(self.iv), backend=self.backend)
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        # Combine IV and ciphertext for storage/transmission
        return base64.b64encode(self.iv + ciphertext)
    
    def decrypt_aes(self, encrypted_data: bytes) -> Any:
        """Decrypt AES-256 encrypted data"""
        # Decode from base64
        raw_data = base64.b64decode(encrypted_data)
        
        # Extract IV and ciphertext
        iv = raw_data[:16]
        ciphertext = raw_data[16:]
        
        # Decrypt
        cipher = Cipher(algorithms.AES(self.aes_key), modes.CBC(iv), backend=self.backend)
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Remove padding
        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        unpadded_data = unpadder.update(padded_data) + unpadder.finalize()
        
        # Decode from JSON
        return json.loads(unpadded_data.decode('utf-8'))


# =============================================
# MQTT Client for Real-time Data Synchronization (Simulated)
# =============================================

class MQTTSyncManager:
    """Manages MQTT communications for real-time data sync using synthetic data"""
    
    def __init__(self, broker_host="localhost", broker_port=1883):
        # Use simulated MQTT broker settings
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.client_id = f"health_twin_{uuid.uuid4().hex[:8]}"
        self.topics = {
            'patient_data': 'health/patients/+/vitals',
            'alerts': 'health/alerts',
            'system': 'health/system'
        }
        self.message_queue = Queue()
        self.is_connected = False
        
        # Initialize MQTT client
        self.client = mqtt.Client(client_id=self.client_id)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        
        # For simulation, we're using a message queue instead of actual MQTT broker
        print(f"MQTT Client initialized (simulated mode)")
        self.is_connected = True
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback for when client connects to broker (simulation)"""
        self.is_connected = True
        print(f"MQTT client connected with result code {rc} (simulated)")
        
        # Subscribe to topics
        for topic in self.topics.values():
            self.client.subscribe(topic)
    
    def _on_message(self, client, userdata, msg):
        """Callback for when message is received (simulation)"""
        print(f"Received message on {msg.topic}: {msg.payload.decode()} (simulated)")
        self.message_queue.put((msg.topic, msg.payload))
    
    def _on_disconnect(self, client, userdata, rc):
        """Callback for when client disconnects (simulation)"""
        self.is_connected = False
        print(f"MQTT client disconnected with result code {rc} (simulated)")
    
    def publish_data(self, topic: str, payload: Dict) -> bool:
        """Publish data to a topic (simulated)"""
        if not topic.startswith('health/'):
            topic = f"health/{topic}"
            
        # In simulation mode, we're not actually connecting to a broker
        print(f"Publishing to {topic}: {json.dumps(payload)[:50]}... (simulated)")
        
        # Instead, put message directly into our queue
        encoded_payload = json.dumps(payload).encode()
        self.message_queue.put((topic, encoded_payload))
        return True
    
    def get_latest_message(self) -> Tuple[str, Dict]:
        """Get latest message from queue, or None if queue is empty"""
        if self.message_queue.empty():
            return None, None
            
        topic, payload = self.message_queue.get()
        try:
            decoded_payload = json.loads(payload.decode())
            return topic, decoded_payload
        except:
            return topic, payload

    def generate_synthetic_data(self, patient_id: str, vitals: Dict) -> Dict:
        """Generate synthetic MQTT message based on patient vitals"""
        # Add some variation to simulate real-time data
        synthetic_vitals = vitals.copy()
        synthetic_vitals['heart_rate'] += random.randint(-3, 3)
        synthetic_vitals['systolic_bp'] += random.randint(-5, 5)
        synthetic_vitals['diastolic_bp'] += random.randint(-3, 3)
        synthetic_vitals['temperature'] += round(random.uniform(-0.1, 0.1), 1)
        synthetic_vitals['oxygen_sat'] += random.randint(-1, 1)
        synthetic_vitals['glucose'] += random.randint(-5, 5)
        
        # Apply constraints
        synthetic_vitals['heart_rate'] = max(40, min(150, synthetic_vitals['heart_rate']))
        synthetic_vitals['systolic_bp'] = max(80, min(200, synthetic_vitals['systolic_bp']))
        synthetic_vitals['diastolic_bp'] = max(50, min(120, synthetic_vitals['diastolic_bp']))
        synthetic_vitals['temperature'] = max(35.0, min(40.0, synthetic_vitals['temperature']))
        synthetic_vitals['oxygen_sat'] = max(80, min(100, synthetic_vitals['oxygen_sat']))
        synthetic_vitals['glucose'] = max(50, min(350, synthetic_vitals['glucose']))
        
        # Add metadata for simulation
        message = {
            'patient_id': patient_id,
            'vitals': synthetic_vitals,
            'timestamp': datetime.datetime.now().isoformat(),
            'device_id': f"IOT-{patient_id}",
            'message_id': uuid.uuid4().hex
        }
        
        return message


# =============================================
# Edge Computing and Data Processing
# =============================================

class EdgeComputingProcessor:
    """Edge computing component for local data processing"""
    
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.critical_threshold = {
            'heart_rate': (50, 120),
            'systolic_bp': (90, 160),
            'diastolic_bp': (60, 100),
            'temperature': (35.5, 38.5),
            'oxygen_sat': (92, 100),
            'glucose': (70, 200)
        }
        self.processed_data_queue = Queue()
        self.critical_data_queue = PriorityQueue()  # Priority for critical data
    
    def process_vitals_at_edge(self, patient_data: Dict) -> Tuple[Dict, bool]:
        """Process patient vitals at the edge
        Returns: (processed_data, is_critical)"""
        patient_id = patient_data['patient_id']
        vitals = patient_data['vitals']
        timestamp = patient_data['timestamp']
        
        # Compute derived metrics at the edge
        processed_data = {
            'patient_id': patient_id,
            'timestamp': timestamp,
            'raw_vitals': vitals,
            'processed_vitals': {}
        }
        
        # Calculate mean arterial pressure
        if 'systolic_bp' in vitals and 'diastolic_bp' in vitals:
            map_value = (vitals['systolic_bp'] + 2 * vitals['diastolic_bp']) / 3
            processed_data['processed_vitals']['mean_arterial_pressure'] = round(map_value, 1)
        
        # Calculate rate-pressure product (RPP)
        if 'heart_rate' in vitals and 'systolic_bp' in vitals:
            rpp = (vitals['heart_rate'] * vitals['systolic_bp']) / 100
            processed_data['processed_vitals']['rate_pressure_product'] = round(rpp, 1)
        
        # Calculate pulse pressure
        if 'systolic_bp' in vitals and 'diastolic_bp' in vitals:
            pp = vitals['systolic_bp'] - vitals['diastolic_bp']
            processed_data['processed_vitals']['pulse_pressure'] = pp
            
        # Calculate estimated shock index
        if 'heart_rate' in vitals and 'systolic_bp' in vitals:
            shock_index = vitals['heart_rate'] / vitals['systolic_bp']
            processed_data['processed_vitals']['shock_index'] = round(shock_index, 2)
            
        # Calculate estimated body mass index if height and weight available
        if 'height' in vitals and 'weight' in vitals:
            # BMI = weight(kg) / (height(m))^2
            height_m = vitals['height'] / 100  # convert cm to m
            bmi = vitals['weight'] / (height_m * height_m)
            processed_data['processed_vitals']['bmi'] = round(bmi, 1)
        
        # Determine if any vital is outside critical threshold
        alerts = []
        is_critical = False
        
        for param, (low, high) in self.critical_threshold.items():
            if param in vitals:
                value = vitals[param]
                if value < low:
                    alerts.append({
                        'param': param,
                        'value': value,
                        'threshold': low,
                        'condition': 'below'
                    })
                    is_critical = True
                elif value > high:
                    alerts.append({
                        'param': param,
                        'value': value,
                        'threshold': high,
                        'condition': 'above'
                    })
                    is_critical = True
        
        if alerts:
            processed_data['alerts'] = alerts
        
        # Save processed data to edge storage
        self._save_processed_data(patient_id, processed_data)
        
        return processed_data, is_critical
    
    def _save_processed_data(self, patient_id: str, data: Dict) -> None:
        """Save processed data at the edge before sending to cloud"""
        filename = f"edge_processed_data/{patient_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    
    def submit_processing_task(self, patient_data: Dict) -> None:
        """Submit patient data for asynchronous processing"""
        self.executor.submit(self._async_process_data, patient_data)
    
    def _async_process_data(self, patient_data: Dict) -> None:
        """Process data asynchronously and route to appropriate queue"""
        processed_data, is_critical = self.process_vitals_at_edge(patient_data)
        
        if is_critical:
            # Critical data gets higher priority (lower number = higher priority)
            priority = 1
            self.critical_data_queue.put((priority, processed_data))
        else:
            # Non-critical data goes to regular queue
            self.processed_data_queue.put(processed_data)


# =============================================
# Patient Class with Digital Twin Implementation
# =============================================

class Patient:
    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.vitals_history = []
        self.timestamps = []
        
        # Initialize directories for patient data
        os.makedirs(f'patient_reports/{patient_id}', exist_ok=True)
        os.makedirs(f'patient_graphs/{patient_id}', exist_ok=True)
        
        # Patient specific files
        self.report_file = f'patient_reports/{patient_id}/vitals_summary.txt'
        self.daily_report_file = f'patient_reports/{patient_id}/daily_report.txt'
        
        # Initialize with random patient profile
        self.current_vitals = self._generate_initial_vitals()
        
        # Patient metadata
        self.metadata = {
            'created_at': datetime.datetime.now().isoformat(),
            'last_updated': None,
            'gender': random.choice(['male', 'female']),
            'weight': random.randint(50, 100),  # kg
            'height': random.randint(150, 190),  # cm
            'blood_type': random.choice(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']),
            'date_of_birth': f"{random.randint(1940, 2000)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        }
        
        # Add height and weight to vitals for BMI calculation
        self.current_vitals['height'] = self.metadata['height']
        self.current_vitals['weight'] = self.metadata['weight']
        
        # Security connection
        self.security_manager = SecurityManager()
        
        # Initialize Digital Twin attributes
        self.digital_twin_id = f"DT-{patient_id}"
        self.twin_revision = 1
        self.twin_status = "active"
        
        # Initialize MQTT for synchronization
        self.mqtt_sync = MQTTSyncManager()
        
        # Initialize edge computing for data processing
        self.edge_processor = EdgeComputingProcessor()
        
        # Write initial patient profile
        self._write_patient_profile()
        self._record_initial_vitals()

    def _generate_initial_vitals(self) -> Dict:
        """Generate realistic initial vital signs using native Python types"""
        return {
            'age': random.randint(25, 80),
            'heart_rate': random.randint(60, 100),
            'systolic_bp': random.randint(110, 130),
            'diastolic_bp': random.randint(70, 85),
            'temperature': round(random.uniform(36.1, 37.2), 1),
            'oxygen_sat': random.randint(95, 100),
            'glucose': random.randint(70, 140),
            'respiratory_rate': random.randint(12, 20),  # Added respiratory rate
            'last_updated': datetime.datetime.now().isoformat()  # ISO formatted string
        }

    def _write_patient_profile(self) -> None:
        """Write patient profile information to file"""
        with open(f'patient_reports/{self.patient_id}/patient_profile.txt', 'w', encoding='utf-8') as f:
            f.write(f"=== Patient {self.patient_id} Profile ===\n")
            f.write(f"Digital Twin ID: {self.digital_twin_id}\n\n")
            
            f.write("Demographics:\n")
            f.write(f"- Gender: {self.metadata['gender']}\n")
            f.write(f"- Age: {self.current_vitals['age']} years\n")
            f.write(f"- Date of Birth: {self.metadata['date_of_birth']}\n")
            f.write(f"- Height: {self.metadata['height']} cm\n")
            f.write(f"- Weight: {self.metadata['weight']} kg\n")
            f.write(f"- Blood Type: {self.metadata['blood_type']}\n\n")
            
            f.write("System Information:\n")
            f.write(f"- Digital Twin Created: {self.metadata['created_at']}\n")
            f.write(f"- Twin Status: {self.twin_status}\n")

    def _record_initial_vitals(self) -> None:
        """Record initial vitals in history"""
        self.timestamps.append(datetime.datetime.fromisoformat(self.current_vitals['last_updated']))
        self.vitals_history.append(self.current_vitals.copy())
        self.metadata['last_updated'] = self.current_vitals['last_updated']
        
        # Write the initial vitals to the report file
        with open(self.report_file, 'w', encoding='utf-8') as f:
            f.write(f"=== Patient {self.patient_id} Vitals Monitoring Log ===\n")
            f.write(f"Monitoring Start Time: {self.current_vitals['last_updated']}\n\n")
            
            f.write(self.generate_report())

    def update_vitals_hourly(self) -> None:
        """Simulate realistic hourly vital changes and record history"""
        # Update current vitals
        self.current_vitals['heart_rate'] += random.randint(-2, 3)
        self.current_vitals['systolic_bp'] += random.randint(-5, 5)
        self.current_vitals['diastolic_bp'] += random.randint(-3, 3)
        self.current_vitals['temperature'] += round(random.uniform(-0.2, 0.3), 1)
        self.current_vitals['oxygen_sat'] += random.randint(-1, 1)
        self.current_vitals['glucose'] += random.randint(-10, 15)
        self.current_vitals['respiratory_rate'] += random.randint(-1, 1)
        self.current_vitals['last_updated'] = datetime.datetime.now().isoformat()

        # Apply physiological constraints
        self._clamp_vitals()
        
        # Record in history
        self.timestamps.append(datetime.datetime.fromisoformat(self.current_vitals['last_updated']))
        self.vitals_history.append(self.current_vitals.copy())
        self.metadata['last_updated'] = self.current_vitals['last_updated']
        
        # Simulate IoT data synchronization via MQTT
        self._synchronize_digital_twin()

    def _clamp_vitals(self) -> None:
        """Ensure values stay within realistic ranges with native types"""
        self.current_vitals['heart_rate'] = int(np.clip(self.current_vitals['heart_rate'], 50, 130))
        self.current_vitals['systolic_bp'] = int(np.clip(self.current_vitals['systolic_bp'], 90, 180))
        self.current_vitals['diastolic_bp'] = int(np.clip(self.current_vitals['diastolic_bp'], 60, 120))
        self.current_vitals['temperature'] = float(np.clip(self.current_vitals['temperature'], 35.0, 39.0))
        self.current_vitals['oxygen_sat'] = int(np.clip(self.current_vitals['oxygen_sat'], 85, 100))
        self.current_vitals['glucose'] = int(np.clip(self.current_vitals['glucose'], 60, 300))
        self.current_vitals['respiratory_rate'] = int(np.clip(self.current_vitals['respiratory_rate'], 10, 25))

    def _synchronize_digital_twin(self) -> None:
        """Synchronize patient data with digital twin using MQTT"""
        # Generate synthetic IoT data
        iot_data = self.mqtt_sync.generate_synthetic_data(self.patient_id, self.current_vitals)
        
        # Process data at the edge
        self.edge_processor.submit_processing_task(iot_data)
        
        # Publish to MQTT topic
        topic = f"patients/{self.patient_id}/vitals"
        self.mqtt_sync.publish_data(topic, iot_data)
        
        # Update digital twin revision
        self.twin_revision += 1
        
        print(f"[Patient {self.patient_id}] Digital twin synchronized (v{self.twin_revision})")

    def generate_report(self) -> str:
        """Generate formatted health report with improved readability"""
        report = f"\n=== Patient {self.patient_id} Digital Twin Report ===\n"
        report += f"Timestamp: {self.current_vitals['last_updated']}\n"
        report += f"Digital Twin ID: {self.digital_twin_id}, Revision: {self.twin_revision}\n"
        report += "Current Vitals:\n"
        vital_labels = {
            'age': 'Age',
            'heart_rate': 'Heart Rate (bpm)',
            'systolic_bp': 'Blood Pressure - Systolic (mmHg)',
            'diastolic_bp': 'Blood Pressure - Diastolic (mmHg)',
            'temperature': 'Temperature (°C)',
            'oxygen_sat': 'Oxygen Saturation (%)',
            'glucose': 'Glucose Level (mg/dL)',
            'respiratory_rate': 'Respiratory Rate (breaths/min)'
        }
        
        for k, v in self.current_vitals.items():
            if k != 'last_updated' and k in vital_labels:
                report += f"- {vital_labels[k]}: {v}\n"
                
        # Add processed metrics from edge computing
        if not self.edge_processor.processed_data_queue.empty():
            # Get latest processed data but don't remove from queue
            processed_data = self.edge_processor.processed_data_queue.queue[-1]
            if 'processed_vitals' in processed_data:
                report += "\nProcessed Metrics (Edge Computing):\n"
                for k, v in processed_data['processed_vitals'].items():
                    report += f"- {k.replace('_', ' ').title()}: {v}\n"
        
        return report

    def check_emergency(self) -> List[str]:
        """Check for critical health parameters"""
        alerts = []
        vital_status = {
            'heart_rate': (50, 120),
            'systolic_bp': (90, 160),
            'diastolic_bp': (60, 100),
            'oxygen_sat': (92, 100),
            'glucose': (70, 240),
            'temperature': (35.0, 38.0),
            'respiratory_rate': (10, 24)
        }
        
        for param, (low, high) in vital_status.items():
            value = self.current_vitals[param]
            if value < low:
                alerts.append(f"Low {param.replace('_', ' ').title()} ({value})")
            elif value > high:
                alerts.append(f"High {param.replace('_', ' ').title()} ({value})")
        
        return alerts

    def generate_health_graph(self, hours_to_display=24) -> str:
        """Generate a single comprehensive health report PNG for the specified duration"""
        
        # Create a larger figure to fit all patient data
        plt.figure(figsize=(16, 20))
        
        # Define grid for layout: 6 rows, 3 columns for better organization
        gs = GridSpec(6, 3, figure=plt.gcf(), height_ratios=[0.8, 0.8, 3, 3, 3, 0.8])
        
        # Convert ISO timestamps to datetime objects and ensure data is available
        if not self.vitals_history or len(self.vitals_history) == 0:
            plt.text(0.5, 0.5, "No vital sign data available", 
                    fontsize=16, ha='center', va='center')
            
            os.makedirs(f"patient_graphs/{self.patient_id}", exist_ok=True)
            filename = f"patient_graphs/{self.patient_id}/no_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.png"
            plt.savefig(filename, dpi=150)
            plt.close()
            return filename
        
        # Convert ISO timestamps to datetime objects
        try:
            times = []
            for v in self.vitals_history:
                if 'last_updated' in v:
                    times.append(datetime.datetime.fromisoformat(v['last_updated']))
                else:
                    # Use a default timestamp if missing
                    times.append(datetime.datetime.now() - datetime.timedelta(hours=len(times)))
        except Exception as e:
            # Handle formatting errors
            print(f"Error parsing timestamps: {e}")
            plt.text(0.5, 0.5, f"Error parsing timestamp data: {e}", 
                    fontsize=12, ha='center', va='center')
            
            os.makedirs(f"patient_graphs/{self.patient_id}", exist_ok=True)
            filename = f"patient_graphs/{self.patient_id}/error_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.png"
            plt.savefig(filename, dpi=150)
            plt.close()
            return filename
        
        # Limit data to the specified hours
        if len(times) > hours_to_display:
            start_idx = len(times) - hours_to_display
            times = times[start_idx:]
            vitals_subset = self.vitals_history[start_idx:]
        else:
            vitals_subset = self.vitals_history
            
        # Ensure we have data
        if not vitals_subset:
            plt.text(0.5, 0.5, "No vital sign data available for the specified period", 
                    fontsize=16, ha='center', va='center')
            
            os.makedirs(f"patient_graphs/{self.patient_id}", exist_ok=True)
            filename = f"patient_graphs/{self.patient_id}/no_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.png"
            plt.savefig(filename, dpi=150)
            plt.close()
            return filename
        
        # Convert datetime to matplotlib format
        mtime = mdates.date2num(times)
        
        # Define normal ranges for vitals and colors
        vital_ranges = {
            'heart_rate': (50, 100),  # Normal adult resting range (bpm)
            'systolic_bp': (90, 140), # Normal range (mmHg)
            'diastolic_bp': (60, 90), # Normal range (mmHg)
            'temperature': (36.1, 37.5), # Normal range (°C)
            'oxygen_sat': (95, 100),  # Normal range (%)
            'glucose': (70, 140),     # Normal range (mg/dL)
            'respiratory_rate': (12, 20) # Normal range (breaths/min)
        }
        
        # Define marker styles and colors for consistent display
        marker_styles = {
            'heart_rate': {'color': 'red', 'marker': 'o', 'linestyle': '-', 'markersize': 5, 'label': 'Heart Rate'},
            'systolic_bp': {'color': 'darkred', 'marker': '^', 'linestyle': '-', 'markersize': 5, 'label': 'Systolic BP'},
            'diastolic_bp': {'color': 'royalblue', 'marker': 'v', 'linestyle': '-', 'markersize': 5, 'label': 'Diastolic BP'},
            'temperature': {'color': 'orange', 'marker': 's', 'linestyle': '-', 'markersize': 5, 'label': 'Temperature'},
            'oxygen_sat': {'color': 'cyan', 'marker': 'D', 'linestyle': '-', 'markersize': 5, 'label': 'Oxygen Saturation'},
            'glucose': {'color': 'purple', 'marker': 'p', 'linestyle': '-', 'markersize': 5, 'label': 'Glucose'},
            'respiratory_rate': {'color': 'green', 'marker': '*', 'linestyle': '-', 'markersize': 6, 'label': 'Respiratory Rate'}
        }
        
        # ---- HEADER AREA ----
        header_ax = plt.subplot(gs[0, :])
        header_ax.axis('off')
        current_vitals = self.current_vitals if hasattr(self, 'current_vitals') else vitals_subset[-1]
        
        # Create patient header with current vitals
        header_text = (
            f"PATIENT HEALTH DASHBOARD - ID: {self.patient_id}\n"
            f"Report Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"{hours_to_display}-Hour Monitoring Summary"
        )
        header_ax.text(0.5, 0.6, header_text, fontsize=16, fontweight='bold', ha='center')
        
        # Create vital signs summary in header
        current_vitals_text = (
            f"Current Vitals: HR: {current_vitals.get('heart_rate', 'N/A')}bpm | "
            f"BP: {current_vitals.get('systolic_bp', 'N/A')}/{current_vitals.get('diastolic_bp', 'N/A')}mmHg | "
            f"Temp: {current_vitals.get('temperature', 'N/A')}°C | "
            f"O₂: {current_vitals.get('oxygen_sat', 'N/A')}% | "
            f"Gluc: {current_vitals.get('glucose', 'N/A')}mg/dL | "
            f"RR: {current_vitals.get('respiratory_rate', 'N/A')}br/min"
        )
        header_ax.text(0.5, 0.2, current_vitals_text, fontsize=12, ha='center')
        
        # ---- CHECK DATA VALIDITY ----
        # Extract data for each vital and replace missing values with NaN
        def safe_extract(key):
            return [float(v.get(key, np.nan)) for v in vitals_subset]
        
        heart_rates = safe_extract('heart_rate')
        systolic_bps = safe_extract('systolic_bp')
        diastolic_bps = safe_extract('diastolic_bp')
        temperatures = safe_extract('temperature')
        oxygen_sats = safe_extract('oxygen_sat')
        glucose_levels = safe_extract('glucose')
        resp_rates = safe_extract('respiratory_rate')
        
        # ---- PATIENT INFO BOX ----
        info_ax = plt.subplot(gs[1, :])
        info_ax.axis('off')
        
        # Add patient metadata
        info_text = f"Patient Demographics: "
        if hasattr(self, 'metadata'):
            info_text += f"Gender: {self.metadata.get('gender', 'Unknown')} | "
            info_text += f"Age: {current_vitals.get('age', 'Unknown')} | "
            info_text += f"Weight: {self.metadata.get('weight', 'Unknown')}kg | "
            info_text += f"Height: {self.metadata.get('height', 'Unknown')}cm | "
            info_text += f"Blood Type: {self.metadata.get('blood_type', 'Unknown')}"
        else:
            info_text += "Not available"
        
        info_ax.text(0.5, 0.6, info_text, fontsize=12, ha='center')
        
        # ---- VITALITY INDEX ----
        vitality_ax = plt.subplot(gs[2, :])
        vitality_ax.set_title('Patient Overall Health Score (Vitality Index)', fontweight='bold', fontsize=14)
        
        # Calculate vitality scores
        vitality_scores = []
        for vital in vitals_subset:
            # Calculate score for each vital parameter (higher is better)
            vital_scores = []
            
            # Helper function to safely calculate scores with defaults
            def calculate_score(value, key, ideal, weight=1.0):
                if key not in vital or not isinstance(vital[key], (int, float)):
                    return 50.0 * weight  # Default to middle score if missing
                    
                try:
                    value = float(vital[key])
                    vrange = vital_ranges[key][1] - vital_ranges[key][0]
                    return max(0, 100 - (100 * abs(value - ideal) / vrange)) * weight
                except (ValueError, TypeError, ZeroDivisionError):
                    return 50.0 * weight  # Default to middle score on error
            
            # Heart rate score
            vital_scores.append(calculate_score(vital.get('heart_rate'), 'heart_rate', 75))
            
            # Systolic BP score
            vital_scores.append(calculate_score(vital.get('systolic_bp'), 'systolic_bp', 115))
            
            # Diastolic BP score
            vital_scores.append(calculate_score(vital.get('diastolic_bp'), 'diastolic_bp', 75))
            
            # Temperature score
            vital_scores.append(calculate_score(vital.get('temperature'), 'temperature', 36.8, 1.5))
            
            # Oxygen sat score (more critical, weighted double)
            o2 = vital.get('oxygen_sat')
            if o2 is not None and isinstance(o2, (int, float)):
                o2_score = (float(o2) - 90) * 10 if float(o2) >= 90 else 0
                vital_scores.append(o2_score * 2)  # Double weight
            else:
                vital_scores.append(50.0 * 2)  # Default middle score with double weight
            
            # Glucose score
            vital_scores.append(calculate_score(vital.get('glucose'), 'glucose', 100))
            
            # Respiratory rate score
            vital_scores.append(calculate_score(vital.get('respiratory_rate'), 'respiratory_rate', 16, 1.5))
            
            # Calculate overall vitality score (weighted average)
            weights = [1, 1, 1, 1.5, 2, 1, 1.5]  # Weights for each vital
            weighted_score = sum(s * w for s, w in zip(vital_scores, weights)) / sum(weights)
            vitality_scores.append(min(100, max(0, weighted_score)))
        
        # Create color-coded line with visible markers
        cmap = plt.cm.RdYlGn  # Red-Yellow-Green colormap
        line_segments = []
        
        for i in range(len(mtime)-1):
            segment, = vitality_ax.plot([mtime[i], mtime[i+1]], 
                                    [vitality_scores[i], vitality_scores[i+1]], 
                                    color=cmap(vitality_scores[i]/100), 
                                    linewidth=3,
                                    marker='o',
                                    markersize=5)
            line_segments.append(segment)
        
        # Add health status regions with clearer labels
        vitality_ax.axhspan(0, 40, color='red', alpha=0.1, label='Critical Zone')
        vitality_ax.axhspan(40, 70, color='yellow', alpha=0.1, label='Warning Zone')
        vitality_ax.axhspan(70, 100, color='green', alpha=0.1, label='Healthy Zone')
        
        # Add labels for health status regions with better visibility
        vitality_ax.text(mtime[0], 20, 'CRITICAL ZONE', fontsize=12, ha='left', fontweight='bold', color='darkred',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round,pad=0.2'))
        vitality_ax.text(mtime[0], 55, 'WARNING ZONE', fontsize=12, ha='left', fontweight='bold', color='darkorange',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round,pad=0.2'))
        vitality_ax.text(mtime[0], 85, 'HEALTHY ZONE', fontsize=12, ha='left', fontweight='bold', color='darkgreen',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round,pad=0.2'))
        
        # Set y-axis limits and format
        vitality_ax.set_ylim(0, 100)
        vitality_ax.set_ylabel('Overall Health Score (0-100)', fontsize=12, fontweight='bold')
        vitality_ax.grid(True, linestyle='--', alpha=0.7)
        
        # Format x-axis
        vitality_ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        vitality_ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
        plt.setp(vitality_ax.xaxis.get_majorticklabels(), rotation=45)
        
        # Current vitality status
        current_vitality = vitality_scores[-1] if vitality_scores else 0
        status_text = "CRITICAL" if current_vitality < 40 else "WARNING" if current_vitality < 70 else "HEALTHY"
        status_color = "red" if current_vitality < 40 else "orange" if current_vitality < 70 else "green"
        
        vitality_ax.text(0.99, 0.05, f"Current Status: {status_text} ({current_vitality:.1f}/100)", 
                transform=vitality_ax.transAxes, ha='right', fontsize=14, fontweight='bold', color=status_color,
                bbox=dict(facecolor='white', alpha=0.8, boxstyle='round,pad=0.5'))
        
        # ---- VITAL SIGNS CHARTS ----
        
        # Helper function to plot a vital with consistent formatting and proper labeling
        def plot_vital(ax, data, times, vital_key, title, y_label='', min_y=None, max_y=None):
            valid_indices = [i for i, x in enumerate(data) if not np.isnan(x)]
            
            if valid_indices:
                valid_times = [times[i] for i in valid_indices]
                valid_data = [data[i] for i in valid_indices]
                
                # Get style from marker_styles dictionary
                style = marker_styles.get(vital_key, {'color': 'blue', 'marker': 'o', 'linestyle': '-', 'markersize': 5, 'label': vital_key})
                
                # Only plot if we have data
                if valid_data:
                    ax.plot(valid_times, valid_data, 
                        color=style['color'], 
                        marker=style['marker'], 
                        linestyle=style['linestyle'], 
                        markersize=style['markersize'], 
                        label=style['label'])
                    
                    # Set normal range indicators
                    if vital_key in vital_ranges:
                        low, high = vital_ranges[vital_key]
                        
                        # Add range lines
                        ax.axhline(high, color=style['color'], linestyle='--', alpha=0.5, 
                                label=f'Upper Limit ({high})')
                        ax.axhline(low, color=style['color'], linestyle='--', alpha=0.5, 
                                label=f'Lower Limit ({low})')
                        
                        # Fill normal range
                        ax.fill_between(mtime, [low] * len(mtime), [high] * len(mtime), 
                                    color=style['color'], alpha=0.1)
                        
                        # Add range text
                        ax.text(times[0], high + (max_y - high)*0.05, f'Upper: {high}', fontsize=9, color=style['color'])
                        ax.text(times[0], low - (low - min_y)*0.1, f'Lower: {low}', fontsize=9, color=style['color'])
                    
                    # Set y-axis limits if provided
                    if min_y is not None and max_y is not None:
                        ax.set_ylim(min_y, max_y)
                        
                    # Add last value annotation
                    last_time = valid_times[-1]
                    last_value = valid_data[-1]
                    ax.annotate(f'{last_value:.1f}', 
                            xy=(last_time, last_value), 
                            xytext=(10, 0), 
                            textcoords='offset points', 
                            fontweight='bold', 
                            color=style['color'],
                            bbox=dict(boxstyle='round,pad=0.3', fc='white', alpha=0.8))
                    
                    # Add legend
                    ax.legend(loc='upper right', fontsize=9)
            else:
                # No data available
                ax.text(0.5, 0.5, "No data available", fontsize=12, 
                    transform=ax.transAxes, ha='center', va='center')
            
            ax.set_title(title, fontsize=12, fontweight='bold')
            if y_label:
                ax.set_ylabel(y_label, fontsize=10)
            ax.grid(True, linestyle='--', alpha=0.5)
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            ax.xaxis.set_major_locator(mdates.HourLocator(interval=4))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
            
            # Add timestamp explanation in small text
            ax.text(0.02, 0.02, "Time (HH:MM)", 
                transform=ax.transAxes, fontsize=8, color='gray')
        
        # Row 3 - Heart Rate, BP, Temperature
        
        # Heart Rate
        hr_ax = plt.subplot(gs[3, 0])
        plot_vital(hr_ax, heart_rates, mtime, 'heart_rate', 'Heart Rate', 'BPM', 40, 150)
        
        # Blood Pressure
        bp_ax = plt.subplot(gs[3, 1])
        bp_ax.set_title('Blood Pressure', fontsize=12, fontweight='bold')
        bp_ax.set_ylabel('mmHg', fontsize=10)
        
        # Plot systolic and diastolic BP separately with error handling
        valid_sys_indices = [i for i, x in enumerate(systolic_bps) if not np.isnan(x)]
        valid_dias_indices = [i for i, x in enumerate(diastolic_bps) if not np.isnan(x)]
        
        if valid_sys_indices and valid_dias_indices:
            sys_times = [mtime[i] for i in valid_sys_indices]
            dias_times = [mtime[i] for i in valid_dias_indices]
            valid_sys = [systolic_bps[i] for i in valid_sys_indices]
            valid_dias = [diastolic_bps[i] for i in valid_dias_indices]
            
            # Get styles
            sys_style = marker_styles['systolic_bp']
            dias_style = marker_styles['diastolic_bp']
            
            # Plot with markers
            bp_ax.plot(sys_times, valid_sys, 
                    color=sys_style['color'], 
                    marker=sys_style['marker'], 
                    linestyle=sys_style['linestyle'], 
                    markersize=sys_style['markersize'], 
                    label=sys_style['label'])
            
            bp_ax.plot(dias_times, valid_dias, 
                    color=dias_style['color'], 
                    marker=dias_style['marker'], 
                    linestyle=dias_style['linestyle'], 
                    markersize=dias_style['markersize'], 
                    label=dias_style['label'])
            
            # Set normal range indicators
            sys_low, sys_high = vital_ranges['systolic_bp']
            dias_low, dias_high = vital_ranges['diastolic_bp']
            
            bp_ax.axhline(sys_high, color=sys_style['color'], linestyle='--', alpha=0.5)
            bp_ax.axhline(sys_low, color=sys_style['color'], linestyle='--', alpha=0.5)
            bp_ax.axhline(dias_high, color=dias_style['color'], linestyle='--', alpha=0.5)
            bp_ax.axhline(dias_low, color=dias_style['color'], linestyle='--', alpha=0.5)
            
            bp_ax.fill_between(mtime, [sys_low] * len(mtime), [sys_high] * len(mtime), 
                            color=sys_style['color'], alpha=0.1)
            bp_ax.fill_between(mtime, [dias_low] * len(mtime), [dias_high] * len(mtime), 
                            color=dias_style['color'], alpha=0.1)
            
            # Add range labels
            bp_ax.text(mtime[0], sys_high + 2, f'Systolic Upper: {sys_high}', fontsize=8, color=sys_style['color'])
            bp_ax.text(mtime[0], sys_low - 5, f'Systolic Lower: {sys_low}', fontsize=8, color=sys_style['color'])
            bp_ax.text(mtime[0], dias_high + 2, f'Diastolic Upper: {dias_high}', fontsize=8, color=dias_style['color'])
            bp_ax.text(mtime[0], dias_low - 5, f'Diastolic Lower: {dias_low}', fontsize=8, color=dias_style['color'])
            
            # Annotate last values
            last_sys_time = sys_times[-1]
            last_sys_val = valid_sys[-1]
            bp_ax.annotate(f'{last_sys_val:.1f}', 
                        xy=(last_sys_time, last_sys_val), 
                        xytext=(10, 0), 
                        textcoords='offset points', 
                        fontweight='bold', 
                        color=sys_style['color'],
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', alpha=0.8))
            
            last_dias_time = dias_times[-1]
            last_dias_val = valid_dias[-1]
            bp_ax.annotate(f'{last_dias_val:.1f}', 
                        xy=(last_dias_time, last_dias_val), 
                        xytext=(10, 0), 
                        textcoords='offset points', 
                        fontweight='bold', 
                        color=dias_style['color'],
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', alpha=0.8))
            
            bp_ax.legend(loc='upper right', fontsize=9)
            bp_ax.set_ylim(40, 160)
        else:
            bp_ax.text(0.5, 0.5, "No blood pressure data available", fontsize=12, 
                    transform=bp_ax.transAxes, ha='center', va='center')
        
        bp_ax.grid(True, linestyle='--', alpha=0.5)
        bp_ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        bp_ax.xaxis.set_major_locator(mdates.HourLocator(interval=4))
        plt.setp(bp_ax.xaxis.get_majorticklabels(), rotation=45)
        
        # Temperature
        temp_ax = plt.subplot(gs[3, 2])
        plot_vital(temp_ax, temperatures, mtime, 'temperature', 'Temperature', '°C', 35, 40)
        
        # Row 4 - Oxygen, Glucose, Respiratory Rate
        
        # Oxygen Saturation
        o2_ax = plt.subplot(gs[4, 0])
        plot_vital(o2_ax, oxygen_sats, mtime, 'oxygen_sat', 'Oxygen Saturation', '%', 80, 100)
        
        # Glucose Level
        glucose_ax = plt.subplot(gs[4, 1])
        plot_vital(glucose_ax, glucose_levels, mtime, 'glucose', 'Glucose Level', 'mg/dL', 50, 200)
        
        # Respiratory Rate
        resp_ax = plt.subplot(gs[4, 2])
        plot_vital(resp_ax, resp_rates, mtime, 'respiratory_rate', 'Respiratory Rate', 'br/min', 8, 30)
        
        # ---- ALERTS & RECOMMENDATIONS AREA ----
        alerts_ax = plt.subplot(gs[5, :])
        alerts_ax.axis('off')
        
        # Check for any alerts
        if hasattr(self, 'check_emergency') and callable(self.check_emergency):
            alerts = self.check_emergency()
            if alerts:
                alert_text = "⚠️ ALERTS: " + ", ".join(alerts)
                recommendation = "RECOMMENDATION: Monitor closely and consult physician."
                alerts_ax.text(0.5, 0.6, alert_text, fontsize=14, ha='center', color='red', fontweight='bold',
                            bbox=dict(facecolor='mistyrose', alpha=0.5, boxstyle='round,pad=0.5', edgecolor='red'))
                alerts_ax.text(0.5, 0.2, recommendation, fontsize=12, ha='center', color='blue')
            else:
                alerts_ax.text(0.5, 0.5, "✓ No critical alerts detected in the last 24 hours", 
                            fontsize=12, ha='center', color='green',
                            bbox=dict(facecolor='honeydew', alpha=0.5, boxstyle='round,pad=0.5', edgecolor='green'))
        else:
            # Manual alert check if method doesn't exist
            alerts = []
            for v in vitals_subset:
                if 'heart_rate' in v and (v['heart_rate'] < 50 or v['heart_rate'] > 120):
                    alerts.append("Abnormal heart rate")
                if 'oxygen_sat' in v and v['oxygen_sat'] < 90:
                    alerts.append("Low oxygen saturation")
                if 'temperature' in v and (v['temperature'] < 35 or v['temperature'] > 38.5):
                    alerts.append("Abnormal temperature")
            
            if alerts:
                unique_alerts = list(set(alerts))
                alert_text = "⚠️ ALERTS: " + ", ".join(unique_alerts)
                recommendation = "RECOMMENDATION: Monitor closely and consult physician."
                alerts_ax.text(0.5, 0.6, alert_text, fontsize=14, ha='center', color='red', fontweight='bold',
                            bbox=dict(facecolor='mistyrose', alpha=0.5, boxstyle='round,pad=0.5', edgecolor='red'))
                alerts_ax.text(0.5, 0.2, recommendation, fontsize=12, ha='center', color='blue')
            else:
                alerts_ax.text(0.5, 0.5, "✓ No critical alerts detected in the last 24 hours", 
                            fontsize=12, ha='center', color='green',
                            bbox=dict(facecolor='honeydew', alpha=0.5, boxstyle='round,pad=0.5', edgecolor='green'))
        
        # Add timestamp and digital twin info in footer
        digital_twin_id = self.digital_twin_id if hasattr(self, 'digital_twin_id') else "Unknown"
        plt.figtext(0.02, 0.01, 
                f"Digital Twin ID: {digital_twin_id} | Report Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                fontsize=8, ha='left')
        
        # Adjust layout
        plt.tight_layout()
        plt.subplots_adjust(hspace=0.4, wspace=0.3)
        
        # Create directory if it doesn't exist
        os.makedirs(f"patient_graphs/{self.patient_id}", exist_ok=True)
        
        # Save as a PNG file with date in filename
        filename = f"patient_graphs/{self.patient_id}/health_report_{datetime.datetime.now().strftime('%Y%m%d')}.png"
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        plt.close()
        
        return filename

    def encrypt_patient_data(self) -> bytes:
        """Encrypt patient data for secure storage/transmission"""
        # Prepare a dictionary with all patient data
        data_to_encrypt = {
            'patient_id': self.patient_id,
            'digital_twin_id': self.digital_twin_id,
            'metadata': self.metadata,
            'current_vitals': self.current_vitals,
            'vitals_history': self.vitals_history[:10],  # Limit history to save space
            'twin_revision': self.twin_revision,
            'twin_status': self.twin_status,
            'encryption_timestamp': datetime.datetime.now().isoformat()
        }
        
        # Use the security manager to encrypt data
        return self.security_manager.encrypt_aes(data_to_encrypt)


# =============================================
# Hospital Dashboard and Monitoring System
# =============================================

class HospitalDashboard:
    """Simulates a central hospital dashboard for monitoring multiple patients"""
    
    def __init__(self):
        self.patients = {}  # Dictionary of patient objects
        self.alerts_log = []
        self.system_status = "operational"
        self.monitoring_active = True
        self.dashboard_start_time = datetime.datetime.now()
        self.last_activity_check = self.dashboard_start_time
        
        # Security
        self.security_manager = SecurityManager()
        
        # MQTT for data sync
        self.mqtt_sync = MQTTSyncManager()
        
        # Edge computing processor
        self.edge_processor = EdgeComputingProcessor()
        
        # Firebase integration (simulated)
        self._initialize_firebase()
        
        # Create report directory
        os.makedirs('patient_reports/aggregated', exist_ok=True)
    
    def _initialize_firebase(self):
        """Initialize Firebase connection (simulated for this example)"""
        # In a real implementation, would use:
        cred = credentials.Certificate('serviceAccountKey.json.json')
        firebase_admin.initialize_app(cred)
        self.db = firestore.client()
        print("Firebase integration initialized (simulated)")
        
    def add_patient(self, patient_id: str) -> None:
        """Add a patient to the monitoring system"""
        if patient_id not in self.patients:
            self.patients[patient_id] = Patient(patient_id)
            print(f"Added patient {patient_id} to monitoring dashboard")
            
            # Simulate sending initial data to Firebase
            self._sync_to_firebase(patient_id)
            
    def _sync_to_firebase(self, patient_id: str) -> None:
        """Sync patient data to Firebase (simulated)"""
        patient = self.patients.get(patient_id)
        if patient:
            # Simulated Firebase sync
            print(f"Syncing patient {patient_id} data to Firebase (simulated)")
            # In real implementation:
            doc_ref = self.db.collection('patients').document(patient_id)
            doc_ref.set({
                 'metadata': patient.metadata,
                 'current_vitals': patient.current_vitals,
                 'last_updated': patient.current_vitals['last_updated']
             })
            
    def update_all_patients(self) -> None:
        """Update vitals for all patients"""
        for patient_id, patient in self.patients.items():
            patient.update_vitals_hourly()
            
            # Check for emergencies
            self._check_patient_alerts(patient_id)
            
            # Update Firebase (simulated)
            self._sync_to_firebase(patient_id)
        
        self.last_activity_check = datetime.datetime.now()
        
    def _check_patient_alerts(self, patient_id: str) -> None:
        """Check for alerts from a patient"""
        patient = self.patients.get(patient_id)
        if patient:
            alerts = patient.check_emergency()
            if alerts:
                timestamp = datetime.datetime.now().isoformat()
                alert_entry = {
                    'timestamp': timestamp,
                    'patient_id': patient_id,
                    'alerts': alerts,
                    'severity': 'high' if len(alerts) > 2 else 'medium'
                }
                
                self.alerts_log.append(alert_entry)
                
                # Publish alert to MQTT
                self.mqtt_sync.publish_data('alerts', alert_entry)
                
                print(f"[ALERT] Patient {patient_id}: {', '.join(alerts)}")
    
    def get_dashboard_summary(self) -> str:
        """Generate a dashboard summary report"""
        summary = "======== Hospital Digital Twin Dashboard Summary ========\n"
        summary += f"Report Generated: {datetime.datetime.now().isoformat()}\n"
        summary += f"System Status: {self.system_status}\n"
        summary += f"Dashboard Uptime: {datetime.datetime.now() - self.dashboard_start_time}\n"
        summary += f"Patients Monitored: {len(self.patients)}\n"
        summary += f"Active Alerts: {len([a for a in self.alerts_log if datetime.datetime.now() - datetime.datetime.fromisoformat(a['timestamp']) < datetime.timedelta(hours=24)])}\n\n"
        
        # Patient summary
        summary += "--- Patient Overview ---\n"
        if self.patients:
            for idx, (patient_id, patient) in enumerate(self.patients.items(), 1):
                recent_alerts = [a for a in self.alerts_log 
                                if a['patient_id'] == patient_id and 
                                datetime.datetime.now() - datetime.datetime.fromisoformat(a['timestamp']) < datetime.timedelta(hours=24)]
                
                summary += f"{idx}. Patient {patient_id} - "
                summary += f"Last Updated: {patient.current_vitals['last_updated']}, "
                summary += f"Alert Status: {'⚠️ WARNING' if recent_alerts else 'Normal'}\n"
        else:
            summary += "No patients currently being monitored.\n"
        
        # Recent alerts
        summary += "\n--- Recent Alerts (Last 24 Hours) ---\n"
        recent_alerts = [a for a in self.alerts_log if datetime.datetime.now() - datetime.datetime.fromisoformat(a['timestamp']) < datetime.timedelta(hours=24)]
        if recent_alerts:
            for alert in recent_alerts[-10:]:  # Last 10 alerts
                summary += f"[{alert['timestamp']}] Patient {alert['patient_id']} ({alert['severity']}): {', '.join(alert['alerts'])}\n"
        else:
            summary += "No alerts in the last 24 hours.\n"
        
        return summary
        
    def generate_daily_report(self) -> str:
        """Generate comprehensive daily report on all patients"""
        report_file = f"patient_reports/aggregated/daily_report_{datetime.datetime.now().strftime('%Y%m%d')}.txt"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"=======================================\n")
            f.write(f"HOSPITAL DIGITAL TWIN - DAILY REPORT\n")
            f.write(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d')}\n")
            f.write(f"=======================================\n\n")
            
            f.write(self.get_dashboard_summary())
            f.write("\n\n")
            
            f.write("======== DETAILED PATIENT REPORTS ========\n\n")
            for patient_id, patient in self.patients.items():
                f.write(f"----------- Patient {patient_id} -----------\n")
                f.write(patient.generate_report())
                f.write("\n\nAlert History (Last 24 hours):\n")
                
                # Get patient-specific alerts
                patient_alerts = [a for a in self.alerts_log 
                                 if a['patient_id'] == patient_id and 
                                 datetime.datetime.now() - datetime.datetime.fromisoformat(a['timestamp']) < datetime.timedelta(hours=24)]
                
                if patient_alerts:
                    for alert in patient_alerts:
                        f.write(f"- {alert['timestamp']}: {', '.join(alert['alerts'])}\n")
                else:
                    f.write("No alerts in the last 24 hours.\n")
                
                f.write("\n")
                
            f.write("=======================================\n")
            f.write("End of Daily Report\n")
            f.write("=======================================\n")
            
        return report_file

# =============================================
# Main execution - Hospital Digital Twin Simulation
# =============================================

def run_hospital_simulation(num_patients=5, simulation_hours=24):
    """Run a complete simulation of the hospital digital twin system"""
    print("Starting Hospital Digital Twin Simulation...")
    print(f"Simulating {num_patients} patients for {simulation_hours} hours")
    
    # Initialize dashboard
    dashboard = HospitalDashboard()
    
    # Add patients to the system
    for i in range(1, num_patients + 1):
        patient_id = f"P{i:03d}"
        dashboard.add_patient(patient_id)
        time.sleep(0.5)  # Simulate onboarding delay
    
    # Initialize graphs for all patients
    for patient_id, patient in dashboard.patients.items():
        patient.generate_health_graph(hours_to_display=1)  # Initial graphs
    
    print("\nAll patients initialized. Beginning simulation...\n")
    
    # Run the simulation for specified hours
    for hour in range(1, simulation_hours + 1):
        print(f"\n--- Simulation Hour {hour}/{simulation_hours} ---")
        
        # Update all patients
        dashboard.update_all_patients()
        
        # Generate updated graphs every 6 hours
        if hour % 6 == 0:
            print("Generating health trend graphs...")
            for patient_id, patient in dashboard.patients.items():
                graph_file = patient.generate_health_graph(hours_to_display=hour)
                print(f"Generated graph for Patient {patient_id}: {graph_file}")
        
        # Generate daily report at 24-hour intervals
        if hour % 24 == 0:
            report_file = dashboard.generate_daily_report()
            print(f"Generated daily report: {report_file}")
        
        # Simulate real-time delay
        time.sleep(0.5)  # Speed up simulation for demonstration
    
    print("\nSimulation complete!")
    print(f"Patient data available in 'patient_reports' directory")
    print(f"Health trend graphs available in 'patient_graphs' directory")
    return dashboard

# Run the simulation if script is executed directly
if __name__ == "__main__":
    # Set random seed for reproducibility
    random.seed(42)
    np.random.seed(42)
    
    # Run simulation
    hospital = run_hospital_simulation(num_patients=3, simulation_hours=48)
    
    # Generate final report
    final_report = hospital.generate_daily_report()
    print(f"\nFinal report generated: {final_report}")