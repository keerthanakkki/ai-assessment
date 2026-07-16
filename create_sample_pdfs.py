import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def create_pdf(filepath, content_list):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Heading1'],
        fontSize=16,
        leading=20,
        spaceAfter=10
    )
    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Heading2'],
        fontSize=14,
        leading=18,
        spaceAfter=8
    )
    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        spaceAfter=12
    )
    
    story = []
    for heading, body in content_list:
        parts = heading.split()[0].split('.')
        level = len(parts)
        
        style = h1_style if level == 1 else h2_style
        story.append(Paragraph(heading, style))
        story.append(Paragraph(body, body_style))
        story.append(Spacer(1, 10))
        
    doc.build(story)
    print(f"Generated PDF: {filepath}")

# Version 1 sections
v1_sections = [
    ("1 Introduction", "This is the introduction section for the CT-200 device. The CT-200 is a high-precision controller designed for industrial automation applications. It supports various sensor inputs and provides reliable output controls."),
    ("2 Safety", "Safety is of paramount importance. Read all instructions before operating the CT-200. Ensure proper electrical insulation and mechanical mounting before powering up the device."),
    ("2.1 Warnings", "WARNING: Do not exceed the maximum input voltage of 240V AC. Exceeding this limit may cause permanent damage to the device or pose a fire hazard. Always disconnect power before servicing."),
    ("2.2 Precautions", "Precaution: The device should be operated in a dry, dust-free environment. Operating temperature range is -10C to 55C. Avoid direct sunlight and high humidity."),
    ("3 Operating Instructions", "To start the CT-200, turn on the power switch. The status LED should light up green. Use the control buttons on the front panel to navigate the menu and configure parameters."),
    ("4 Error Codes", "The CT-200 displays error codes on the screen. E01 indicates sensor fault. E02 indicates over-temperature. E03 indicates communication failure. Refer to troubleshooting guide if error persists."),
    ("5 Maintenance", "Inspect the wiring connections every six months. Clean the front panel with a dry, soft cloth. Do not use chemical solvents or water for cleaning.")
]

# Version 2 sections
v2_sections = [
    ("1 Introduction", "This is the introduction section for the CT-200 device. The CT-200 is a high-precision controller designed for industrial automation applications. It supports various sensor inputs and provides reliable output controls."),
    ("2 Safety", "Safety is of paramount importance. Read all instructions before operating the CT-200. Ensure proper electrical insulation and mechanical mounting before powering up the device."),
    ("2.1 Warnings", "WARNING: Do not exceed the maximum input voltage of 220V AC. Exceeding this limit may cause permanent damage to the device or pose a fire hazard. Always disconnect power before servicing."), # Voltage changed 240V -> 220V
    ("2.2 Precautions", "Precaution: The device should be operated in a dry, dust-free environment. Operating temperature range is -10C to 55C. Avoid direct sunlight and high humidity."),
    ("2.3 Grounding Instructions", "IMPORTANT: Ground the CT-200 device securely using the designated PE terminal. Proper grounding prevents electrical noise and protects against electric shock."), # New subsection
    ("3 Operating Instructions", "To start the CT-200, turn on the power switch. The status LED should light up green. Use the control buttons on the front panel to navigate the menu and configure parameters."),
    ("4 Error Codes", "The CT-200 displays error codes on the screen. E01 indicates sensor fault. E02 indicates over-temperature. E03 indicates communication failure. Refer to troubleshooting guide if error persists."),
    ("5 Maintenance", "Inspect the wiring connections every six months. Clean the front panel with a dry, soft cloth. Do not use chemical solvents or water for cleaning. Check for firm DIN-rail mounting.") # Modified text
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
