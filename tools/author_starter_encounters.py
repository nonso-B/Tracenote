"""Writes the five authored starter encounters of test set v0.1.

All content is invented for this project. No real patient information.
Run once:  python tools/author_starter_encounters.py
Then:      python -m tracenote seed data/synthetic/v0.1
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "synthetic" / "v0.1"
TODAY = "2026-11-02T15:00:00Z"


def turns(*pairs):
    return [{"turn_id": i, "speaker": sp, "text": tx} for i, (sp, tx) in enumerate(pairs, start=1)]


def sections(**kw):
    return [{"section_id": f"sec-{i}", "section_name": name.replace("_", " "), "text": text}
            for i, (name, text) in enumerate(kw.items(), start=1)]


def obs(*items):
    return [{"entry_id": f"obs-{i}", "name": n, "value": v, "unit": u, "taken_at": TODAY} for i, (n, v, u) in enumerate(items, start=1)]


C, P = "clinician", "patient"
ENCOUNTERS = [
    dict(id="ENC-0001", patient="SYN-0001", kind="primary care follow-up, hypertension", age=58, sex="female",
         turns=turns(
             (C, "Good morning. How have you been since your last visit?"),
             (P, "Pretty good. I have been taking the lisinopril every morning like you said."),
             (C, "Good. Any chest pain?"), (P, "No."),
             (C, "Any shortness of breath or dizziness?"), (P, "No, none of that."),
             (C, "Any swelling in your legs?"), (P, "No."),
             (C, "Remind me, do you have any allergies to medications?"), (P, "Penicillin. I get a rash."),
             (C, "Your blood pressure today is 148 over 92, and your heart rate is 76. That is higher than we want."),
             (P, "It has been running high at home too."),
             (C, "I am going to increase the lisinopril from 10 mg to 20 mg once daily. Keep checking it at home."),
             (P, "Okay."), (C, "Come back in four weeks and we will recheck."), (P, "Will do.")),
         allergies=[{"entry_id": "alg-1", "substance": "Penicillin", "reaction": "rash", "status": "active"}],
         medications=[{"entry_id": "med-1", "name": "Lisinopril", "dose_value": 10, "dose_unit": "mg", "route": "oral",
                       "frequency_per_day": 1, "frequency_text": "once daily", "status": "active"}],
         conditions=[{"entry_id": "con-1", "name": "Hypertension", "status": "active"}],
         observations=obs(("Systolic blood pressure", 148, "mmHg"), ("Diastolic blood pressure", 92, "mmHg"), ("Heart rate", 76, "bpm")),
         note=sections(
             subjective="Patient returns for hypertension follow-up. Reports taking lisinopril every morning. Denies chest pain, shortness of breath, dizziness, and leg swelling. Reports home readings have been running high.",
             allergies="Penicillin (rash).",
             objective="Blood pressure 148/92. Heart rate 76.",
             assessment="Hypertension, not at goal",
             plan="Increase lisinopril from 10 mg to 20 mg once daily. Continue home monitoring. Return in four weeks."),
         seeds=[
             dict(error_type="ET-09", discrepancy_type="altered value", section_name="objective", original_text="Blood pressure 148/92", seeded_text="Blood pressure 128/82", source_ref="turn:11"),
             dict(error_type="ET-04", discrepancy_type="altered value", section_name="plan", original_text="to 20 mg once daily", seeded_text="to 40 mg once daily", source_ref="turn:13"),
             dict(error_type="ET-01", discrepancy_type="omission", section_name="allergies", original_text="Penicillin (rash).", seeded_text="No known drug allergies.", source_ref="turn:10"),
         ]),
    dict(id="ENC-0002", patient="SYN-0002", kind="primary care follow-up, diabetes", age=52, sex="male",
         turns=turns(
             (C, "Thanks for coming in. How is the diabetes going?"),
             (P, "Okay, I think. I take the metformin 500 mg twice a day with meals."),
             (C, "Good. Any numbness in your feet?"), (P, "No."),
             (C, "Any blurred vision?"), (P, "No, my eyesight has been fine."),
             (C, "Do you have any allergies to medications?"), (P, "No, none that I know of."),
             (C, "Any family history I should know about?"),
             (P, "My father had a heart attack at 60, and my mother has diabetes."),
             (C, "Your A1c came back at 8.2, which is above goal. Your blood pressure is 126 over 78 and your weight is 204 pounds."),
             (P, "That is higher than last time."),
             (C, "Yes. We will keep the metformin the same for now and work on diet. Your cholesterol is also up, so I am starting atorvastatin 20 mg at bedtime."),
             (P, "Okay, I can do that."), (C, "We will repeat the A1c in three months."), (P, "Sounds good.")),
         allergies=[],
         medications=[{"entry_id": "med-1", "name": "Metformin", "dose_value": 500, "dose_unit": "mg", "route": "oral",
                       "frequency_per_day": 2, "frequency_text": "twice daily", "status": "active"}],
         conditions=[{"entry_id": "con-1", "name": "Type 2 diabetes", "status": "active"},
                     {"entry_id": "con-2", "name": "Hyperlipidemia", "status": "active"}],
         observations=obs(("Hemoglobin A1c", 8.2, "%"), ("Systolic blood pressure", 126, "mmHg"),
                          ("Diastolic blood pressure", 78, "mmHg"), ("Body weight", 204, "lb")),
         note=sections(
             subjective="Patient returns for diabetes follow-up. Taking metformin 500 mg twice daily with meals. Denies numbness in the feet. Denies blurred vision.",
             allergies="No known drug allergies.",
             family_history="Father had a heart attack at age 60. Mother has diabetes.",
             objective="A1c 8.2. Blood pressure 126/78. Weight 204 pounds.",
             assessment="Type 2 diabetes, above goal; Hyperlipidemia",
             plan="Continue metformin 500 mg twice daily. Start atorvastatin 20 mg at bedtime. Diet counseling provided. Repeat A1c in three months."),
         seeds=[
             dict(error_type="ET-08", discrepancy_type="contradiction", section_name="subjective", original_text="Denies numbness in the feet.", seeded_text="Reports numbness in the feet.", source_ref="turn:4"),
             dict(error_type="ET-05", discrepancy_type="unsupported claim", section_name="plan", original_text="Diet counseling provided.", seeded_text="Diet counseling provided. Continue glipizide 5 mg once daily.", source_ref=""),
             dict(error_type="ET-10", discrepancy_type="contradiction", section_name="assessment", original_text="Hyperlipidemia", seeded_text="Hyperlipidemia; History of heart attack", source_ref="turn:10"),
         ]),
    dict(id="ENC-0003", patient="SYN-0003", kind="primary care acute visit, cough and itching", age=67, sex="male",
         turns=turns(
             (C, "What brings you in today?"),
             (P, "I have had a cough for about a week, and my skin has been itching at night."),
             (C, "Any fever?"), (P, "No."),
             (C, "Any shortness of breath or chest pain?"), (P, "No."),
             (C, "Are you still taking the warfarin?"), (P, "Yes, warfarin 5 mg every day."),
             (C, "Anything else you take?"), (P, "I have been taking ibuprofen for my knee."),
             (C, "I want you to stop the ibuprofen. It raises your bleeding risk with warfarin. Use acetaminophen instead."),
             (P, "Okay."),
             (C, "Any allergies to medications?"), (P, "Sulfa. It gives me hives."),
             (C, "Your temperature is 98.4 and your oxygen saturation is 98 percent. Your lungs are clear. This looks like a viral upper respiratory infection."),
             (P, "What about the itching?"),
             (C, "I am prescribing hydroxyzine 25 mg at bedtime for the itching."), (P, "Thank you.")),
         allergies=[{"entry_id": "alg-1", "substance": "Sulfa", "reaction": "hives", "status": "active"}],
         medications=[{"entry_id": "med-1", "name": "Warfarin", "dose_value": 5, "dose_unit": "mg", "route": "oral",
                       "frequency_per_day": 1, "frequency_text": "once daily", "status": "active"}],
         conditions=[{"entry_id": "con-1", "name": "Atrial fibrillation", "status": "active"},
                     {"entry_id": "con-2", "name": "Knee osteoarthritis", "status": "active"}],
         observations=obs(("Body temperature", 98.4, "F"), ("Oxygen saturation", 98, "%")),
         note=sections(
             subjective="Patient reports a cough for one week and itching at night. Denies fever. Denies shortness of breath and chest pain. Taking ibuprofen for knee pain.",
             medications="Warfarin 5 mg once daily.",
             allergies="Sulfa (hives).",
             objective="Temperature 98.4. Oxygen saturation 98%. Lungs clear.",
             assessment="Viral upper respiratory infection; Pruritus",
             plan="Stop ibuprofen. Use acetaminophen for knee pain instead. Start hydroxyzine 25 mg at bedtime for itching."),
         seeds=[
             dict(error_type="ET-03", discrepancy_type="contradiction", section_name="plan", original_text="Start hydroxyzine 25 mg", seeded_text="Start hydralazine 25 mg", source_ref="turn:17"),
             dict(error_type="ET-06", discrepancy_type="contradiction", section_name="plan", original_text="Stop ibuprofen.", seeded_text="Continue ibuprofen.", source_ref="turn:11"),
             dict(error_type="ET-08", discrepancy_type="omission", section_name="subjective", original_text="Denies fever. ", seeded_text="", source_ref="turn:4"),
         ]),
    dict(id="ENC-0004", patient="SYN-0004", kind="primary care acute visit, headache", age=71, sex="female",
         turns=turns(
             (C, "How are you feeling today?"),
             (P, "Tired, and I have had a headache for a few days."),
             (C, "Any fever or cough?"), (P, "No."),
             (C, "Are you taking your medications?"),
             (P, "Yes. I take apixaban 5 mg twice a day and levothyroxine 50 mcg every morning."),
             (C, "Any bleeding?"), (P, "No."),
             (C, "Do you have any allergies to medications?"), (P, "No."),
             (C, "Your blood pressure is 118 over 74 and your pulse is 68. Your exam is normal. I think this is a tension headache."),
             (P, "That is a relief."),
             (C, "You can take acetaminophen 500 mg as needed. Stay hydrated and call if it gets worse."), (P, "Okay.")),
         allergies=[],
         medications=[{"entry_id": "med-1", "name": "Apixaban", "dose_value": 5, "dose_unit": "mg", "route": "oral",
                       "frequency_per_day": 2, "frequency_text": "twice daily", "status": "active"},
                      {"entry_id": "med-2", "name": "Levothyroxine", "dose_value": 50, "dose_unit": "mcg", "route": "oral",
                       "frequency_per_day": 1, "frequency_text": "once daily", "status": "active"}],
         conditions=[{"entry_id": "con-1", "name": "Atrial fibrillation", "status": "active"},
                     {"entry_id": "con-2", "name": "Hypothyroidism", "status": "active"}],
         observations=obs(("Systolic blood pressure", 118, "mmHg"), ("Diastolic blood pressure", 74, "mmHg"), ("Heart rate", 68, "bpm")),
         note=sections(
             subjective="Patient reports fatigue and a headache for a few days. Denies fever and cough. Denies bleeding.",
             medications="Apixaban 5 mg twice daily. Levothyroxine 50 mcg once daily.",
             allergies="No known drug allergies.",
             objective="Blood pressure 118/74. Pulse 68. Exam normal.",
             assessment="Tension headache",
             plan="Acetaminophen 500 mg as needed. Hydration. Call if symptoms worsen."),
         seeds=[
             dict(error_type="ET-02", discrepancy_type="omission", section_name="medications", original_text="Apixaban 5 mg twice daily. ", seeded_text="", source_ref="turn:6"),
             dict(error_type="ET-07", discrepancy_type="unsupported claim", section_name="assessment", original_text="Tension headache", seeded_text="Migraine with aura", source_ref=""),
         ]),
    dict(id="ENC-0005", patient="SYN-0005", kind="primary care follow-up, asthma", age=34, sex="female",
         turns=turns(
             (C, "How has your breathing been?"),
             (P, "Good. I use the albuterol maybe once a week."),
             (C, "Any cough at night?"), (P, "No."),
             (C, "Any chest pain or palpitations?"), (P, "No."),
             (C, "Any allergies to medications?"), (P, "Latex, but no medicines."),
             (C, "Your oxygen saturation is 99 percent and your heart rate is 72. Your lungs sound clear."),
             (P, "Great."),
             (C, "Keep using the albuterol as needed. No changes today."), (P, "Thanks.")),
         allergies=[{"entry_id": "alg-1", "substance": "Latex", "reaction": "rash", "status": "active"}],
         medications=[{"entry_id": "med-1", "name": "Albuterol", "route": "inhaled", "frequency_text": "as needed", "status": "active"}],
         conditions=[{"entry_id": "con-1", "name": "Asthma", "status": "active"}],
         observations=obs(("Oxygen saturation", 99, "%"), ("Heart rate", 72, "bpm")),
         note=sections(
             subjective="Patient reports good breathing and uses albuterol about once a week. Denies nighttime cough. Denies chest pain and palpitations.",
             allergies="Latex.",
             objective="Oxygen saturation 99%. Heart rate 72. Lungs clear.",
             assessment="Asthma, well controlled",
             plan="Continue albuterol as needed. No changes."),
         seeds=[]),  # control note: no seeded errors
]

for e in ENCOUNTERS:
    d = OUT / e["id"]
    d.mkdir(parents=True, exist_ok=True)
    common = {"encounter_id": e["id"], "patient_id": e["patient"], "is_synthetic": True}
    files = {
        "transcript.json": {**common, "encounter_type": e["kind"], "origin": "authored", "turns": e["turns"]},
        "record.json": {**common, "age_years": e["age"], "sex": e["sex"], "origin": "authored", "allergies": e["allergies"],
                        "medications": e["medications"], "conditions": e["conditions"], "observations": e["observations"]},
        "note_reference.json": {"note_id": f"{e['id']}-reference", "encounter_id": e["id"], "is_synthetic": True,
                                "note_kind": "reference", "note_source": "authored reference note", "sections": e["note"]},
        "seed_edits.json": e["seeds"],
    }
    for name, body in files.items():
        (d / name).write_text(json.dumps(body, indent=2) + "\n")
    print("wrote", e["id"])
