import os
import datetime
import random
import logging
from typing import Dict, List, Any, Optional

import matplotlib
matplotlib.use('Agg') # Use a non-interactive backend for saving files
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from matplotlib.figure import Figure

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants for vital signs thresholds
VITAL_THRESHOLDS = {
    'heart_rate': {'low': 60, 'high': 100, 'unit': 'bpm'},
    'blood_pressure_systolic': {'low': 90, 'high': 140, 'unit': 'mmHg'},
    'blood_pressure_diastolic': {'low': 60, 'high': 90, 'unit': 'mmHg'},
    'temperature': {'low': 36.1, 'high': 37.8, 'unit': '°C'},
    'oxygen_saturation': {'low': 95, 'high': 100, 'unit': '%'},
    'respiratory_rate': {'low': 12, 'high': 20, 'unit': 'breaths/min'},
    'glucose_level': {'low': 70, 'high': 140, 'unit': 'mg/dL'}
}

# Define patient conditions
PATIENT_CONDITIONS = {
    'P001': {'name': 'John Doe', 'age': 65, 'condition_desc': 'Pneumonia, Tachycardia'},
    'P002': {'name': 'Jane Smith', 'age': 58, 'condition_desc': 'Hypertension, Hyperthermia'},
    'P003': {'name': 'Robert Johnson', 'age': 72, 'condition_desc': 'Post-Surgery Recovery, Hypoxemia'}
}

# Output directories
GRAPH_DIR = "patient_graphs"
RECORDS_DIR = "patient_vital_records"
COMPARISON_DIR = "comparison_reports"
ALERT_LOGS_DIR = "patient_alert_logs" # New directory for alert logs

# Create output directories if they don't exist
os.makedirs(GRAPH_DIR, exist_ok=True)
os.makedirs(RECORDS_DIR, exist_ok=True)
os.makedirs(COMPARISON_DIR, exist_ok=True)
os.makedirs(ALERT_LOGS_DIR, exist_ok=True) # Create the new alert logs directory

#----------------- DATA MODELS -----------------#

class VitalSign:
    """Class representing vital signs of a patient at a specific timestamp."""
    def __init__(
        self,
        heart_rate: float,
        blood_pressure_systolic: float,
        blood_pressure_diastolic: float,
        temperature: float,
        oxygen_saturation: float,
        respiratory_rate: float,
        glucose_level: float
    ):
        self.heart_rate = heart_rate
        self.blood_pressure_systolic = blood_pressure_systolic
        self.blood_pressure_diastolic = blood_pressure_diastolic
        self.temperature = temperature
        self.oxygen_saturation = oxygen_saturation
        self.respiratory_rate = respiratory_rate
        self.glucose_level = glucose_level
        self.timestamp = datetime.datetime.now() # Will be overridden during generation
    
    def to_dict(self) -> Dict:
        """Converts vital sign data to a dictionary."""
        return {
            'timestamp': self.timestamp.isoformat(), # Store timestamp as ISO format string
            'heart_rate': self.heart_rate,
            'blood_pressure_systolic': self.blood_pressure_systolic,
            'blood_pressure_diastolic': self.blood_pressure_diastolic,
            'temperature': self.temperature,
            'oxygen_saturation': self.oxygen_saturation,
            'respiratory_rate': self.respiratory_rate,
            'glucose_level': self.glucose_level,
        }
    
    def to_log_string(self) -> str:
        """Converts vital sign data to a CSV-like string for logging."""
        return (f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')},"
                f"{self.heart_rate:.1f},"
                f"{self.blood_pressure_systolic:.1f},"
                f"{self.blood_pressure_diastolic:.1f},"
                f"{self.temperature:.1f},"
                f"{self.oxygen_saturation:.1f},"
                f"{self.respiratory_rate:.1f},"
                f"{self.glucose_level:.1f}")


class Patient:
    """Class representing a patient, their conditions, and their vital signs history."""
    def __init__(self, patient_id: str, name: str, age: int, condition_desc: str):
        self.patient_id = patient_id
        self.name = name
        self.age = age
        self.condition_desc = condition_desc
        self.vital_signs_history: List[VitalSign] = []
        self.alerts: List[Dict] = [] # Stores alert records: {'timestamp': datetime, 'alerts': [str_messages]}
    
    def add_vital_sign(self, vital_sign: VitalSign):
        """Adds a new vital sign reading to the patient's history and checks for alerts."""
        self.vital_signs_history.append(vital_sign)
        self._check_and_create_alerts(vital_sign) # This will populate self.alerts
    
    def _check_and_create_alerts(self, vital_sign: VitalSign):
        """Checks current vital signs against predefined thresholds and populates self.alerts."""
        current_alert_messages = []
        for vital_key, thresholds in VITAL_THRESHOLDS.items():
            value = getattr(vital_sign, vital_key, None)
            if value is not None:
                if value < thresholds['low']:
                    current_alert_messages.append(f"LOW {vital_key.replace('_', ' ').title()}: {value:.1f} {thresholds['unit']}")
                elif value > thresholds['high']:
                    current_alert_messages.append(f"HIGH {vital_key.replace('_', ' ').title()}: {value:.1f} {thresholds['unit']}")
        
        if current_alert_messages:
            alert_record = {
                'timestamp': vital_sign.timestamp, # The timestamp of the vital sign causing the alert
                'alerts': current_alert_messages  # List of string messages for this specific timestamp
            }
            self.alerts.append(alert_record)
            # logger.debug(f"Alert for {self.patient_id} at {vital_sign.timestamp}: {current_alert_messages}")

    def get_vital_signs_for_period(self, start_date: datetime.datetime, end_date: datetime.datetime) -> List[VitalSign]:
        """Retrieves vital signs within a specified date/time range."""
        return [vs for vs in self.vital_signs_history if start_date <= vs.timestamp <= end_date]

    def save_vitals_to_file(self, directory: str, date_str: str):
        """Saves the patient's vital signs history to a text file for a given date."""
        filename = os.path.join(directory, f"{self.patient_id}_vitals_{date_str}.txt")
        try:
            with open(filename, 'w') as f:
                f.write(f"Patient ID: {self.patient_id}\n")
                f.write(f"Name: {self.name}\n")
                f.write(f"Condition: {self.condition_desc}\n")
                f.write(f"Date: {date_str}\n\n")
                f.write("Timestamp,Heart Rate (bpm),Systolic BP (mmHg),Diastolic BP (mmHg),Temperature (°C),Oxygen Sat (%),Resp Rate (breaths/min),Glucose (mg/dL)\n")
                
                for vs in self.vital_signs_history: # Assumes vital_signs_history is already filtered for the day
                     if vs.timestamp.strftime('%Y%m%d') == date_str:
                        f.write(vs.to_log_string() + "\n")
            logger.info(f"Saved vital records for patient {self.patient_id} to {filename}")
        except IOError as e:
            logger.error(f"Error saving vital records for patient {self.patient_id} to {filename}: {e}")

    def save_alerts_to_file(self, directory: str, date_str: str):
        """Saves the patient's alerts to a text file for a given date."""
        filename = os.path.join(directory, f"{self.patient_id}_alerts_{date_str}.txt")
        try:
            with open(filename, 'w') as f:
                f.write(f"Patient ID: {self.patient_id}\n")
                f.write(f"Name: {self.name}\n")
                f.write(f"Condition: {self.condition_desc}\n")
                f.write(f"Date: {date_str}\n\n")
                f.write("Alerts Log:\n")
                f.write("Timestamp,Alert Message\n")
                
                alerts_found_for_date = False
                for alert_record in self.alerts:
                    # Ensure the alert's timestamp matches the date_str for the file
                    if alert_record['timestamp'].strftime('%Y%m%d') == date_str:
                        alerts_found_for_date = True
                        timestamp_str = alert_record['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                        for alert_message in alert_record['alerts']:
                            f.write(f"{timestamp_str},{alert_message}\n")
                
                if not alerts_found_for_date:
                    f.write("No alerts recorded for this date.\n")

            logger.info(f"Saved alert log for patient {self.patient_id} to {filename}")
        except IOError as e:
            logger.error(f"Error saving alert log for patient {self.patient_id} to {filename}: {e}")


#----------------- DATA GENERATOR -----------------#

class VitalSignGenerator:
    """Generates synthetic vital signs data for patients based on their conditions."""
    @staticmethod
    def generate_vital_signs_for_patient(patient_id: str, condition_desc: str) -> VitalSign:
        """Generates a single set of vital signs with condition-based adjustments and randomness."""
        # Base normal values
        heart_rate_base = 75
        bp_systolic_base = 120
        bp_diastolic_base = 80
        temp_base = 36.8
        oxygen_base = 98
        resp_rate_base = 14
        glucose_base = 100
        
        # Apply adjustments based on patient condition_desc
        if 'Tachycardia' in condition_desc:
            heart_rate_base = 110 + random.uniform(-5, 10) 
        if 'Pneumonia' in condition_desc:
            resp_rate_base = 22 + random.uniform(-2, 4)
            oxygen_base = 92 + random.uniform(-3, 2) 
            temp_base = 37.5 + random.uniform(-0.3, 0.5) 

        if 'Hypertension' in condition_desc:
            bp_systolic_base = 150 + random.uniform(-10, 15) 
            bp_diastolic_base = 95 + random.uniform(-5, 8)  
        
        if 'Hyperthermia' in condition_desc:
            temp_base = 38.2 + random.uniform(-0.3, 0.6) 
        
        if 'Hypoxemia' in condition_desc:
            oxygen_base = 90 + random.uniform(-4, 2) 

        # Add random variation to base values
        heart_rate = heart_rate_base + random.uniform(-5, 5)
        bp_systolic = bp_systolic_base + random.uniform(-7, 7)
        bp_diastolic = bp_diastolic_base + random.uniform(-4, 4)
        temperature = temp_base + random.uniform(-0.3, 0.3)
        oxygen = oxygen_base + random.uniform(-1.5, 1.5)
        respiratory_rate = resp_rate_base + random.uniform(-2, 2)
        glucose = glucose_base + random.uniform(-15, 15)
        
        # Ensure values are within plausible physiological ranges and round them
        heart_rate = round(max(40, min(200, heart_rate)), 1)
        bp_systolic = round(max(70, min(220, bp_systolic)),1)
        bp_diastolic = round(max(40, min(120, bp_diastolic)),1)
        temperature = round(max(34.0, min(42.0, temperature)),1)
        oxygen = round(max(70.0, min(100.0, oxygen)),1)
        respiratory_rate = round(max(8, min(40, respiratory_rate)),1)
        glucose = round(max(40, min(300, glucose)),1)
        
        return VitalSign(
            heart_rate=heart_rate,
            blood_pressure_systolic=bp_systolic,
            blood_pressure_diastolic=bp_diastolic,
            temperature=temperature,
            oxygen_saturation=oxygen,
            respiratory_rate=respiratory_rate,
            glucose_level=glucose
        )
    
    @staticmethod
    def generate_hourly_data_for_day(patient: Patient, target_datetime: datetime.datetime, num_hours: int = 24):
        """Generates hourly vital sign data for a patient over a specified number of hours."""
        patient.vital_signs_history = [] # Clear previous history for this simulation run
        patient.alerts = [] # Clear previous alerts for this simulation run
        for hour_offset in range(num_hours):
            current_timestamp = target_datetime + datetime.timedelta(hours=hour_offset)
            vital_sign = VitalSignGenerator.generate_vital_signs_for_patient(
                patient.patient_id, patient.condition_desc
            )
            vital_sign.timestamp = current_timestamp 
            patient.add_vital_sign(vital_sign) # This will also trigger alert checks

#----------------- VISUALIZATION & REPORTING -----------------#

class VitalSignsVisualizer:
    """Handles the creation of graphs for patient vital signs."""
    @staticmethod
    def generate_comprehensive_patient_graph(patient: Patient, start_time: datetime.datetime, duration_hours: int = 24):
        """Generates and saves a multi-panel graph showing all key vital signs for a patient over a period."""
        end_time = start_time + datetime.timedelta(hours=duration_hours)
        vitals_for_period = patient.get_vital_signs_for_period(start_time, end_time)

        if not vitals_for_period:
            logger.warning(f"No vital signs data for patient {patient.patient_id} in the period {start_time} to {end_time}.")
            return

        timestamps = [vs.timestamp for vs in vitals_for_period]
        
        vital_metrics_to_plot = {
            'heart_rate': [vs.heart_rate for vs in vitals_for_period],
            'blood_pressure_systolic': [vs.blood_pressure_systolic for vs in vitals_for_period],
            'blood_pressure_diastolic': [vs.blood_pressure_diastolic for vs in vitals_for_period],
            'temperature': [vs.temperature for vs in vitals_for_period],
            'oxygen_saturation': [vs.oxygen_saturation for vs in vitals_for_period],
            'respiratory_rate': [vs.respiratory_rate for vs in vitals_for_period],
            'glucose_level': [vs.glucose_level for vs in vitals_for_period]
        }

        num_metrics = len(vital_metrics_to_plot)
        fig, axs = plt.subplots(num_metrics, 1, figsize=(14, num_metrics * 3.5), sharex=True) 
        fig.suptitle(f"Comprehensive Vital Signs for Patient: {patient.patient_id} ({patient.name})\n"
                     f"Condition: {patient.condition_desc}\n"
                     f"Period: {start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}", 
                     fontsize=16, y=0.99) 

        for i, (metric_key, values) in enumerate(vital_metrics_to_plot.items()):
            ax = axs[i] if num_metrics > 1 else axs 
            metric_name = metric_key.replace('_', ' ').title()
            unit = VITAL_THRESHOLDS[metric_key]['unit']
            low_thresh = VITAL_THRESHOLDS[metric_key]['low']
            high_thresh = VITAL_THRESHOLDS[metric_key]['high']

            ax.plot(timestamps, values, marker='o', linestyle='-', label=metric_name, markersize=4, color=plt.cm.viridis(i / num_metrics))
            ax.axhline(y=low_thresh, color='grey', linestyle='--', alpha=0.7, label=f'Low Threshold ({low_thresh})')
            ax.axhline(y=high_thresh, color='black', linestyle='--', alpha=0.7, label=f'High Threshold ({high_thresh})')
            
            ax.set_ylabel(f"{metric_name}\n({unit})", fontsize=10)
            ax.set_title(metric_name, fontsize=12, loc='left')
            ax.legend(loc='upper right', fontsize='x-small')
            ax.grid(True, linestyle=':', alpha=0.6)

        axs[-1].set_xlabel("Time", fontsize=12)
        axs[-1].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        axs[-1].xaxis.set_major_locator(mdates.HourLocator(interval=2)) 
        plt.setp(axs[-1].get_xticklabels(), rotation=45, ha="right")
        
        plt.tight_layout(rect=[0, 0.03, 1, 0.96]) 
        
        filename = os.path.join(GRAPH_DIR, f"{patient.patient_id}_comprehensive_vitals_{start_time.strftime('%Y%m%d')}.png")
        plt.savefig(filename)
        logger.info(f"Saved comprehensive graph for patient {patient.patient_id} to {filename}")
        plt.close(fig)


def generate_and_save_comparison_table(patients_dict: Dict[str, Patient], date_str_for_filename: str, output_dir: str):
    """Generates a comparison table of average vital signs for all patients and saves it to a text file."""
    comparison_data = []
    headers = [
        "Patient ID", "Name", "Avg Heart Rate (bpm)", "Avg Sys BP (mmHg)", "Avg Dias BP (mmHg)",
        "Avg Temp (°C)", "Avg O2 Sat (%)", "Avg Resp Rate (breaths/min)", "Avg Glucose (mg/dL)"
    ]

    for patient_id, patient in patients_dict.items():
        if not patient.vital_signs_history:
            logger.warning(f"No vital history for patient {patient_id} to include in comparison.")
            averages = ["N/A"] * (len(headers) - 2) 
        else:
            num_readings = len(patient.vital_signs_history)
            avg_hr = sum(vs.heart_rate for vs in patient.vital_signs_history) / num_readings
            avg_sys_bp = sum(vs.blood_pressure_systolic for vs in patient.vital_signs_history) / num_readings
            avg_dia_bp = sum(vs.blood_pressure_diastolic for vs in patient.vital_signs_history) / num_readings
            avg_temp = sum(vs.temperature for vs in patient.vital_signs_history) / num_readings
            avg_o2 = sum(vs.oxygen_saturation for vs in patient.vital_signs_history) / num_readings
            avg_rr = sum(vs.respiratory_rate for vs in patient.vital_signs_history) / num_readings
            avg_glucose = sum(vs.glucose_level for vs in patient.vital_signs_history) / num_readings
            
            averages = [
                f"{avg_hr:.1f}", f"{avg_sys_bp:.1f}", f"{avg_dia_bp:.1f}",
                f"{avg_temp:.1f}", f"{avg_o2:.1f}", f"{avg_rr:.1f}", f"{avg_glucose:.1f}"
            ]
        
        comparison_data.append([patient_id, patient.name] + averages)

    df = pd.DataFrame(comparison_data, columns=headers)
    table_string = df.to_string(index=False)

    filename = os.path.join(output_dir, f"all_patients_vital_comparison_{date_str_for_filename}.txt")
    try:
        with open(filename, 'w') as f:
            f.write(f"Patient Vital Signs Comparison - Averages for {date_str_for_filename}\n")
            f.write("=" * (len(df.columns) * 15) + "\n") 
            f.write(table_string)
        logger.info(f"Saved patient comparison table to {filename}")
    except IOError as e:
        logger.error(f"Error saving comparison table to {filename}: {e}")


#----------------- MAIN EXECUTION -----------------#

def run_simulation_and_generate_reports():
    """Main function to run the simulation, generate vital data, graphs, and text reports including alert logs."""
    logger.info("Starting Digital Twin Healthcare Simulation for Graph and Report Generation...")

    patients_dict: Dict[str, Patient] = {}
    for pid, p_info in PATIENT_CONDITIONS.items():
        patients_dict[pid] = Patient(
            patient_id=pid,
            name=p_info['name'],
            age=p_info['age'],
            condition_desc=p_info['condition_desc']
        )
        logger.info(f"Initialized Patient: {pid} - {p_info['name']}")

    # Define the start time for the 24-hour simulation period (e.g., today at midnight)
    simulation_start_datetime = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    # String representation of the date for filenames
    date_str_for_files = simulation_start_datetime.strftime('%Y%m%d')

    for patient_id, patient_obj in patients_dict.items():
        logger.info(f"Generating 24hr data for patient {patient_id} starting from {simulation_start_datetime}...")
        # This function now also populates patient_obj.alerts
        VitalSignGenerator.generate_hourly_data_for_day(patient_obj, simulation_start_datetime, num_hours=24) 
        
        logger.info(f"Saving vital records for patient {patient_id}...")
        patient_obj.save_vitals_to_file(RECORDS_DIR, date_str_for_files)
        
        logger.info(f"Saving alert log for patient {patient_id}...") # New log step
        patient_obj.save_alerts_to_file(ALERT_LOGS_DIR, date_str_for_files) # Save alerts
        
        logger.info(f"Generating comprehensive graph for patient {patient_id}...")
        VitalSignsVisualizer.generate_comprehensive_patient_graph(patient_obj, simulation_start_datetime, duration_hours=24)

    logger.info("Generating combined patient vital signs comparison table...")
    generate_and_save_comparison_table(patients_dict, date_str_for_files, COMPARISON_DIR)

    logger.info("Simulation and report generation complete.")
    logger.info(f"Graphs saved in '{os.path.abspath(GRAPH_DIR)}' directory.")
    logger.info(f"Individual vital records saved in '{os.path.abspath(RECORDS_DIR)}' directory.")
    logger.info(f"Individual alert logs saved in '{os.path.abspath(ALERT_LOGS_DIR)}' directory.") # New log
    logger.info(f"Comparison report saved in '{os.path.abspath(COMPARISON_DIR)}' directory.")


if __name__ == '__main__':
    # Example: Set a seed for reproducibility if you want consistent synthetic data
    # random.seed(42) 
    # np.random.seed(42) 

    run_simulation_and_generate_reports()
