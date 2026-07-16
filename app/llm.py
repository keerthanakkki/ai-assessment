import os
import re
import json
import google.generativeai as genai
from typing import List, Dict, Any

def generate_qa_tests_raw(node_texts: List[str]) -> List[Dict[str, Any]]:
    """
    Directly prompts Gemini to generate exactly 3 QA test cases based on the provided manual text.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    combined_text = "\n\n".join(node_texts)

    prompt = f"""
You are a QA engineer. Your task is to generate exactly 3 QA test cases based on the provided manual text.

Manual Content:
---
{combined_text}
---

Generate exactly 3 test cases.
Return ONLY a valid JSON array of objects. Do not wrap the JSON in markdown code blocks (e.g. ```json ... ```) or include any other text.
Each object must have exactly these keys: "title", "steps", "expected_result". All values must be strings.

Example format:
[
  {{
    "title": "Verify safety thresholds",
    "steps": "1. Review safety manuals.\\n2. Set voltage threshold.",
    "expected_result": "Device warns on overflow."
  }}
]
"""

    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )

    raw_text = response.text.strip()

    # Normalize response if markdown code block notation is present
    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```(?:json)?\n", "", raw_text)
        raw_text = re.sub(r"\n```$", "", raw_text)
        raw_text = raw_text.strip()

    data = json.loads(raw_text)

    # Validate output structure
    if not isinstance(data, list):
        raise ValueError("LLM response is not a JSON list.")

    if len(data) != 3:
        raise ValueError(f"LLM generated {len(data)} test cases instead of exactly 3.")

    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Item at index {idx} is not a JSON object.")
        for key in ("title", "steps", "expected_result"):
            if key not in item:
                raise ValueError(f"Test case at index {idx} is missing required key: '{key}'")
            if not isinstance(item[key], str):
                raise ValueError(f"Key '{key}' in test case at index {idx} must be a string.")

    return data


def generate_mock_qa_tests(node_texts: List[str]) -> List[Dict[str, Any]]:
    """
    Generates high-quality mock QA test cases to allow offline testing when no Gemini key is set.
    """
    print("Warning: GEMINI_API_KEY not found. Running in MOCK generation mode.")
    combined = " ".join(node_texts).lower()
    
    # Generate some context-aware mock test cases
    if "voltage" in combined or "safety" in combined:
        voltage_val = "220V AC" if "220v" in combined else "240V AC"
        return [
            {
                "title": "Verify Input Voltage Over-Limit Protection",
                "steps": f"1. Connect the CT-200 to a power source.\\n2. Increase the voltage level to {voltage_val} and monitor the status panel.\\n3. Increase the voltage further and observe safety shutdown.",
                "expected_result": "The device should operate normally under normal conditions and safely trigger warning or shutdown when limit is exceeded."
            },
            {
                "title": "Verify LED Indicator Status",
                "steps": "1. Power on the CT-200 unit.\\n2. Check the front panel LED color.",
                "expected_result": "The status LED must light up solid green indicating active operational state."
            },
            {
                "title": "Verify Grounding Terminal Isolation",
                "steps": "1. Connect a multimeter ground lead to the PE ground terminal.\\n2. Run isolation and resistance tests.",
                "expected_result": "Ground resistance must measure below threshold to guarantee shock protection."
            }
        ]
    else:
        return [
            {
                "title": "Verify General Initialization",
                "steps": "1. Plug in the CT-200 power wire.\\n2. Flip the physical power switch to ON.",
                "expected_result": "Screen lights up with correct interface and default parameters."
            },
            {
                "title": "Verify Button Navigation Response",
                "steps": "1. Access the main menu screen.\\n2. Press the navigation arrow buttons repeatedly.",
                "expected_result": "Menu highlight cycles correctly without lags or screen freezes."
            },
            {
                "title": "Verify Error Code Warning",
                "steps": "1. Simulate sensor fault E01 by disconnecting input probe.\\n2. Observe screen notification.",
                "expected_result": "The UI displays 'E01 Sensor Fault' and sets alarm state."
            }
        ]


def generate_test_cases_with_retry(node_texts: List[str]) -> List[Dict[str, Any]]:
    """
    Tries to generate test cases. Retries exactly once if JSON parsing or validation fails.
    If GEMINI_API_KEY is missing, falls back to Mock generation.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return generate_mock_qa_tests(node_texts)

    try:
        return generate_qa_tests_raw(node_texts)
    except Exception as e1:
        print(f"Gemini generation attempt 1 failed: {e1}. Retrying exactly once...")
        try:
            return generate_qa_tests_raw(node_texts)
        except Exception as e2:
            print(f"Gemini generation attempt 2 failed: {e2}")
            raise RuntimeError(
                f"Failed to generate valid QA test cases after 2 attempts. "
                f"First attempt error: {e1}. Second attempt error: {e2}"
            )
