import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def create_pdf(filepath, content_list):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    
    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Heading1'],
        fontSize=14,
        leading=18,
        spaceAfter=8
    )
    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Heading2'],
        fontSize=12,
        leading=16,
        spaceAfter=6
    )
    h3_style = ParagraphStyle(
        'Heading3_Custom',
        parent=styles['Heading3'],
        fontSize=10,
        leading=14,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        spaceAfter=10
    )
    
    story = []
    
    # Document title
    title_style = ParagraphStyle(
        'Title_Custom',
        parent=styles['Title'],
        fontSize=18,
        leading=22,
        spaceAfter=20,
        alignment=0  # Left-aligned
    )
    story.append(Paragraph("CardioTrack CT-200 Home Blood Pressure Monitor — Technical & User Manual", title_style))
    story.append(Spacer(1, 15))
    
    for heading, body in content_list:
        # Determine heading level based on numbers (e.g. "1." or "1.1" or "2.1.1.1")
        # Split by dot to count depth
        parts = heading.split()[0].rstrip('.').split('.')
        level = len(parts)
        
        if level == 1:
            style = h1_style
        elif level == 2:
            style = h2_style
        else:
            style = h3_style
            
        story.append(Paragraph(heading, style))
        if body:
            # Replace newline in body with html breaks for PDF formatting
            body_p = body.replace("\n", "<br/>")
            story.append(Paragraph(body_p, body_style))
        story.append(Spacer(1, 8))
        
    doc.build(story)
    print(f"Generated PDF: {filepath}")

# Real Version 1 manual content based on OCR and screenshots
v1_sections = [
    ("1. Device Overview", "The CardioTrack CT-200 is an oscillometric, upper-arm blood pressure monitor intended for home use by adult users. It measures systolic pressure, diastolic pressure, and pulse rate, and stores up to 200 readings across two user profiles."),
    ("1.1 Intended Use", "The CT-200 is intended to non-invasively measure blood pressure and pulse rate in adults with an arm circumference of 22–42 cm. It is not intended for use on neonates, infants, or pregnant users, and is not a diagnostic device — readings should be interpreted by a qualified clinician."),
    ("1.2 Indications and Contraindications", "The device should not be used on the arm ipsilateral to a mastectomy, on limbs with an active intravenous line, or on users with severe arrhythmia without clinician guidance, since oscillometric measurement can be unreliable in these cases."),
    ("2. Physical and Electrical Specifications", "This section outlines the physical design, accuracy ratings, power requirements, and standard cuff configurations of the CardioTrack CT-200."),
    ("2.1 General Specifications", "Measurement method: Oscillometric<br/>Pressure range: 0–299 mmHg<br/>Pulse range: 40–199 bpm<br/>Accuracy (pressure): ±3 mmHg<br/>Accuracy (pulse): ±5%<br/>Power source: 4x AA batteries or 6V DC adapter<br/>Display: Backlit LCD"),
    ("2.1.1.1 Battery Life Under Typical Use", "Under typical use (three measurements per day), four AA alkaline batteries provide approximately 250 measurement cycles before requiring replacement — revised downward from earlier estimates after extended field testing. The device displays a low-battery icon once remaining capacity falls below 10%."),
    ("2.2 Cuff Specifications", "The standard cuff supplied with the CT-200 fits arm circumferences of 22–32 cm. A separate large cuff (part number CT200-LC) is available for 32–42 cm and must be ordered separately; using the standard cuff outside its rated range will produce inaccurate readings."),
    ("3. Device Operation", "Detailed walkthrough of physical installation, user profiling, inflation sequences, and blood pressure classification guidelines."),
    ("3.1 Powering On and Profile Selection", "Press and hold the power button for one second to power on the device. Use the profile button to select User 1 or User 2 before beginning a measurement; readings are stored against whichever profile is active at the time of measurement."),
    ("3.2 Cuff Inflation Sequence", "On starting a measurement, the device inflates the cuff to an initial target of 180 mmHg. If the user's pulse is not detected by 180 mmHg, the device inflates in 30 mmHg increments up to a maximum of 299 mmHg before aborting with an error. Deflation occurs in controlled steps of approximately 3 mmHg to capture oscillometric pulse data. Increment size was reduced from the original 40 mmHg to improve pulse-detection reliability in field testing."),
    ("3.4 Auto Shutoff", "To conserve battery, the CT-200 automatically powers off after 60 seconds of inactivity on the home screen, and after 3 minutes of inactivity if a measurement screen is left open without starting a reading."),
    ("3.3 Result Display and Classification", "After a completed measurement, the device displays systolic pressure, diastolic pressure, and pulse rate simultaneously, along with a classification indicator based on joint clinical guidance. Classifications are: Normal (systolic below 120 and diastolic below 80); Elevated (systolic 120-129 and diastolic below 80); Hypertension Stage 1 (systolic 130-139 or diastolic 80-89); Hypertension Stage 2 (systolic at or above 140 or diastolic at or above 90); Hypertensive Crisis (systolic above 180 or diastolic above 120, device recommends seeking immediate medical attention)."),
    ("4. Alarms and Safety Behavior", "Describes built-in safety valves, error output indicators, and threshold configurations."),
    ("4.1 Overpressure Protection", "If cuff pressure exceeds 299 mmHg at any point, or exceeds 300 mmHg for longer than 3 seconds due to sensor fault, the device immediately triggers an emergency deflation valve, halting inflation and venting the cuff within 2 seconds, independent of the main firmware control loop."),
    ("4.2 Error Codes", "E1: Cuff not connected or leak detected &rarr; Aborts measurement, displays E1<br/>E2: Motion artifact detected during measurement &rarr; Aborts measurement, displays E2, prompts retry<br/>E3: Overpressure condition &rarr; Auto-deflates within 1.5 seconds, displays E3<br/>E4: Low battery during measurement &rarr; Aborts measurement, displays E4<br/>E5: Internal sensor fault &rarr; Device disables measurement function, displays E5 until serviced<br/>E6: Bluetooth sync failure &rarr; Displays E6 on next sync attempt; does not affect measurement"),
    ("4.3 Alarm Thresholds", "The device does not sound an audible alarm for elevated readings by default; audible alarms are limited to the E1–E6 error conditions above and are user-configurable in the settings menu, except for E3 (overpressure), which cannot be silenced for safety reasons."),
    ("5. Data Management", "Details on local storage buffers, companion application sync protocols, and data export features."),
    ("5.1 Local Storage", "The CT-200 stores up to 100 readings per user profile in non-volatile memory. When storage is full, the oldest reading for that profile is overwritten automatically; there is no user-facing warning before this occurs."),
    ("5.2 Bluetooth Sync", "The device can pair with the CardioTrack companion app via Bluetooth Low Energy. Readings sync automatically when the app is open and the device is within range; there is no manual 'sync now' trigger in firmware version 1.x."),
    ("5.3 Data Export", "Starting with firmware 1.4, the companion app supports exporting stored readings as a CSV file containing timestamp, profile, systolic, diastolic, pulse, and classification columns. Export requires the device to have completed at least one successful Bluetooth sync in the current session."),
    ("6. Maintenance and Cleaning", "Guidelines for preserving device lifecycle and ensuring accurate operations."),
    ("6.1 Cleaning Instructions", "Wipe the device body and cuff exterior with a soft, dry cloth or one lightly dampened with water. Do not submerge the device or cuff, and do not use alcohol, solvents, or abrasive cleaners on the display."),
    ("6.2 Calibration", "Anthropic recommends professional recalibration every 2 years or after any drop or significant impact. The device does not perform self-calibration; there is no field calibration procedure available to end users."),
    ("7. Troubleshooting", "Troubleshooting guide for error persistence and measurement discrepancies."),
    ("7.1 Error Codes", "If a code from Section 4.2 appears and persists after following the on-screen retry prompt twice, users should discontinue use and contact CardioTrack support rather than attempting further self-diagnosis, particularly for E5, which indicates an internal sensor fault."),
    ("7.2 Inconsistent Readings", "Inconsistent readings between measurements are most commonly caused by cuff mispositioning, talking or moving during measurement, or measuring within 30 minutes of exercise, caffeine, or smoking; the manual recommends resting quietly for 5 minutes before remeasuring."),
    ("8. Regulatory Information", "Regulatory categorizations, standards, and certificates of compliance."),
    ("8.1 Classification", "The CT-200 is classified as a Class II medical device under applicable regulations for non-invasive blood pressure monitors and has been validated against relevant clinical accuracy standards for oscillometric devices.")
]

# Real Version 2 manual content based on OCR and screenshots (with changes)
v2_sections = [
    ("1. Device Overview", "The CardioTrack CT-200 is an oscillometric, upper-arm blood pressure monitor intended for home use by adult users. It measures systolic pressure, diastolic pressure, and pulse rate, and stores up to 200 readings across two user profiles."),
    ("1.1 Intended Use", "The CT-200 is intended to non-invasively measure blood pressure and pulse rate in adults with an arm circumference of 22–42 cm. It is not intended for use on neonates, infants, or pregnant users, and is not a diagnostic device — readings should be interpreted by a qualified clinician."),
    ("1.2 Indications and Contraindications", "The device should not be used on the arm ipsilateral to a mastectomy, on limbs with an active intravenous line, or on users with severe arrhythmia without clinician guidance, since oscillometric measurement can be unreliable in these cases."),
    ("2. Physical and Electrical Specifications", "This section outlines the physical design, accuracy ratings, power requirements, and standard cuff configurations of the CardioTrack CT-200."),
    ("2.1 General Specifications", "Measurement method: Oscillometric<br/>Pressure range: 0–299 mmHg<br/>Pulse range: 40–199 bpm<br/>Accuracy (pressure): ±3 mmHg<br/>Accuracy (pulse): ±5%<br/>Power source: 4x AA batteries or 6V DC adapter<br/>Display: Backlit LCD"),
    ("2.1.1.1 Battery Life Under Typical Use", "Under typical use (three measurements per day), four AA alkaline batteries provide approximately 300 measurement cycles before requiring replacement. The device displays a low-battery icon once remaining capacity falls below 15%."), # Changed battery life to 300 cycles and capacity alert threshold to 15%
    ("2.2 Cuff Specifications", "The standard cuff supplied with the CT-200 fits arm circumferences of 22–32 cm. A separate large cuff (part number CT200-LC) is available for 32–42 cm and must be ordered separately; using the standard cuff outside its rated range will produce inaccurate readings."),
    ("3. Device Operation", "Detailed walkthrough of physical installation, user profiling, inflation sequences, and blood pressure classification guidelines."),
    ("3.1 Powering On and Profile Selection", "Press and hold the power button for one second to power on the device. Use the profile button to select User 1 or User 2 before beginning a measurement; readings are stored against whichever profile is active at the time of measurement."),
    ("3.2 Cuff Inflation Sequence", "On starting a measurement, the device inflates the cuff to an initial target of 180 mmHg. If the user's pulse is not detected by 180 mmHg, the device inflates in 40 mmHg increments up to a maximum of 299 mmHg before aborting with an error. Deflation occurs in controlled steps of approximately 3 mmHg to capture oscillometric pulse data."), # Modified increment to 40 mmHg and deleted the note about size reduction.
    ("3.4 Auto Shutoff", "To conserve battery, the CT-200 automatically powers off after 60 seconds of inactivity on the home screen, and after 3 minutes of inactivity if a measurement screen is left open without starting a reading."),
    ("3.3 Result Display and Classification", "After a completed measurement, the device displays systolic pressure, diastolic pressure, and pulse rate simultaneously, along with a classification indicator based on joint clinical guidance. Classifications are: Normal (systolic below 120 and diastolic below 80); Elevated (systolic 120-129 and diastolic below 80); Hypertension Stage 1 (systolic 130-139 or diastolic 80-89); Hypertension Stage 2 (systolic at or above 140 or diastolic at or above 90); Hypertensive Crisis (systolic above 180 or diastolic above 120, device recommends seeking immediate medical attention)."),
    ("4. Alarms and Safety Behavior", "Describes built-in safety valves, error output indicators, and threshold configurations."),
    ("4.1 Overpressure Protection", "If cuff pressure exceeds 299 mmHg at any point, or exceeds 300 mmHg for longer than 3 seconds due to sensor fault, the device immediately triggers an emergency deflation valve, halting inflation and venting the cuff within 2 seconds, independent of the main firmware control loop."),
    ("4.2 Error Codes", "E1: Cuff not connected or leak detected &rarr; Aborts measurement, displays E1<br/>E2: Motion artifact detected during measurement &rarr; Aborts measurement, displays E2, prompts retry<br/>E3: Overpressure condition &rarr; Auto-deflates within 2 seconds, displays E3<br/>E4: Low battery during measurement &rarr; Aborts measurement, displays E4<br/>E5: Internal sensor fault &rarr; Device disables measurement function, displays E5 until serviced"), # E6 Bluetooth failure deleted; E3 deflation speed updated to 2 seconds.
    ("4.3 Alarm Thresholds", "The device does not sound an audible alarm for elevated readings by default; audible alarms are limited to the E1–E5 error conditions above and are user-configurable in the settings menu, except for E3 (overpressure), which cannot be silenced for safety reasons."), # E1-E6 changed to E1-E5.
    ("5. Data Management", "Details on local storage buffers, companion application sync protocols, and data export features."),
    ("5.1 Local Storage", "The CT-200 stores up to 100 readings per user profile in non-volatile memory. When storage is full, the oldest reading for that profile is overwritten automatically; there is no user-facing warning before this occurs."),
    ("5.2 Bluetooth Sync", "The device can pair with the CardioTrack companion app via Bluetooth Low Energy. Readings sync automatically when the app is open and the device is within range; there is no manual 'sync now' trigger in firmware version 1.x."), # Section 5.3 Data Export is entirely deleted.
    ("6. Maintenance and Cleaning", "Guidelines for preserving device lifecycle and ensuring accurate operations."),
    ("6.1 Cleaning Instructions", "Wipe the device body and cuff exterior with a soft, dry cloth or one lightly dampened with water. Do not submerge the device or cuff, and do not use alcohol, solvents, or abrasive cleaners on the display."),
    ("6.2 Calibration", "Anthropic recommends professional recalibration every 2 years or after any drop or significant impact. The device does not perform self-calibration; there is no field calibration procedure available to end users."),
    ("7. Troubleshooting", "Troubleshooting guide for error persistence and measurement discrepancies."),
    ("7.1 Error Codes", "If a code from Section 4.2 appears and persists after following the on-screen retry prompt twice, users should discontinue use and contact CardioTrack support rather than attempting further self-diagnosis, particularly for E5, which indicates an internal sensor fault."),
    ("7.2 Inconsistent Readings", "Inconsistent readings between measurements are most commonly caused by cuff mispositioning, talking or moving during measurement, or measuring within 30 minutes of exercise, caffeine, or smoking; the manual recommends resting quietly for 5 minutes before remeasuring."),
    ("8. Regulatory Information", "Regulatory categorizations, standards, and certificates of compliance."),
    ("8.1 Classification", "The CT-200 is classified as a Class II medical device under applicable regulations for non-invasive blood pressure monitors and has been validated against relevant clinical accuracy standards for oscillometric devices.")
]

if __name__ == "__main__":
    if not os.path.exists("data/ct200_manual.pdf"):
        create_pdf("data/ct200_manual.pdf", v1_sections)
    else:
        print("data/ct200_manual.pdf already exists. Skipping creation.")

    if not os.path.exists("data/ct200_manual_v2.pdf"):
        create_pdf("data/ct200_manual_v2.pdf", v2_sections)
    else:
        print("data/ct200_manual_v2.pdf already exists. Skipping creation.")
