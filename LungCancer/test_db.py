import database
import os

def test_db():
    print("Testing Database...")
    
    # 1. Init
    database.init_db()
    
    # 2. Add Patient
    sample_data = {
        "patient_id": "P001",
        "patient_name": "John Doe",
        "age": 65,
        "gender": "Male",
        "smoking_history": "Yes",
        "diagnosis_date": "2023-10-27",
        "hospital_name": "General Hospital",
        "pathologist_name": "Dr. Smith",
        "image_path": "/path/to/image.jpg",
        "prediction_result": "Cancer Detected",
        "subtype_result": "Adenocarcinoma",
        "survival_rate": "85.5%"
    }
    
    if database.add_patient(sample_data):
        print("[OK] Patient added successfully.")
    else:
        print("[FAIL] Failed to add patient.")
        
    # 3. Fetch Patients
    patients = database.get_all_patients()
    if len(patients) > 0:
        print(f"[OK] Fetched {len(patients)} patients.")
        print(f"Last patient: {patients[0]}")
    else:
        print("[FAIL] No patients found.")
        
    # 4. Delete Patient
    if len(patients) > 0:
        last_id = patients[0][0] # ID is first column
        if database.delete_patient(last_id):
            print(f"[OK] Patient with ID {last_id} deleted.")
        else:
            print(f"[FAIL] Failed to delete patient with ID {last_id}.")
            
    print("Database test complete.")

if __name__ == "__main__":
    if os.path.exists("cancerscan.db"):
        try:
            os.remove("cancerscan.db") # Clean start
        except:
            pass
    test_db()
