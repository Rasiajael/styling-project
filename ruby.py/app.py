import os
import re
import json
from flask import Flask, request, jsonify, send_from_directory, abort
from datetime import datetime
from pptx import Presentation
from pptx.util import Inches, Pt

# Optional OpenAI - used only if OPENAI_API_KEY env var is set
OPENAI_KEY = os.getenv("OPENAI_API_KEY", None)
OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"  # used only if OPENAI_KEY provided

app = Flask(__name__)
OUT_DIR = "generated_files"
os.makedirs(OUT_DIR, exist_ok=True)

########## Helper: create PPTX ##########
def create_pptx_from_prompt(title, slides):
    prs = Presentation()
    # Title slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = title

    # Add content slides
    for s in slides:
        layout = prs.slide_layouts[1]  # Title and Content
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = s.get("heading", "")
        body = slide.shapes.placeholders[1].text_frame
        bullets = s.get("bullets", [])
        if bullets:
            body.text = str(bullets[0])
            for b in bullets[1:]:
                p = body.add_paragraph()
                p.text = str(b)
                p.level = 1
                for run in p.runs:
                    run.font.size = Pt(18)
        else:
            body.text = s.get("text", "")

    filename = f"ppt_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pptx"
    path = os.path.join(OUT_DIR, filename)
    prs.save(path)
    return path

########## Helper: OpenAI (optional) ##########
def openai_generate_code(prompt_text, max_tokens=1200):
    import requests
    headers = {"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"}
    system = (
        "You are an expert competitive programmer and software engineer. "
        "When asked to produce a Python solution to a problem, return only code inside a single JSON object "
        "with keys: { 'explanation': '<brief explanation>', 'code': '<python code as a string>' } "
        "Do not include extra commentary outside JSON."
    )
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt_text}
        ],
        "temperature": 0.0,
        "max_tokens": max_tokens
    }
    resp = requests.post(OPENAI_CHAT_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    j = resp.json()
    content = j["choices"][0]["message"]["content"]

    try:
        return json.loads(content)
    except:
        m = re.search(r"(\{[\s\S]*\})", content)
        if m:
            try:
                return json.loads(m.group(1))
            except:
                pass

    return {"explanation": "OpenAI returned unparsable response.", "code": "# Unable to generate code."}

########## Fallback solution ##########
def fallback_advanced_solution(problem_text):
    explanation = (
        "Generated advanced Python solution template: includes fast I/O, helpers, "
        "and structure for multiple testcases. Replace solve() with the real algorithm."
    )
    code = f'''#!/usr/bin/env python3
\"\"\"Auto-generated advanced solution template
Problem summary: {problem_text[:300].replace(chr(10),' ')}
\"\"\"
import sys
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque, Counter
import heapq
import math

input = sys.stdin.readline

def solve():
    print('Replace solve() body with algorithm.')

if __name__ == "__main__":
    solve()
'''
    return {"explanation": explanation, "code": code}

########## Endpoint: /create_ppt ##########
@app.route("/create_ppt", methods=["POST"])
def create_ppt():
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"error": "expected JSON body"}), 400

    title = data.get("title", "Presentation")
    slides = data.get("slides", [])
    path = create_pptx_from_prompt(title, slides)
    filename = os.path.basename(path)
    return jsonify({"message": "ppt created", "filename": filename, "download": f"/download/{filename}"})

########## Endpoint: /solve_code ##########
@app.route("/solve_code", methods=["POST"])
def solve_code():
    data = request.get_json(force=True, silent=True)
    if not data or "problem" not in data:
        return jsonify({"error": "missing 'problem' in JSON body"}), 400

    problem = data["problem"]
    prefer_openai = data.get("prefer_openai", True)

    if OPENAI_KEY and prefer_openai:
        try:
            out = openai_generate_code(problem)
            return jsonify({"source": "openai", "explanation": out.get("explanation",""), "code": out.get("code","")})
        except Exception as e:
            print("OpenAI error:", e)
            out = fallback_advanced_solution(problem)
            return jsonify({"source": "fallback", **out})

    else:
        out = fallback_advanced_solution(problem)
        return jsonify({"source": "fallback", **out})

########## Endpoint: /command ##########
@app.route("/command", methods=["GET", "POST"])
def command():
    text = request.values.get("text") or (request.get_json(silent=True) or {}).get("text")
    if not text:
        return jsonify({"error": "missing 'text' parameter"}), 400

    txt = text.lower().strip()

    # Create PPT
    if re.search(r"\b(create|make|generate)\b.*\b(ppt|presentation|powerpoint)\b", txt) or "presentation on" in txt:
        topic_match = re.search(r"presentation on (.+?)(?: with| about| for|$)", txt)
        topic = topic_match.group(1) if topic_match else "Topic"

        slides = [
            {"heading": "Introduction", "bullets": [f"Overview of {topic}"]},
            {"heading": "Key Concepts", "bullets": ["Definition", "Important terms"]},
            {"heading": "Approach", "bullets": ["Core idea", "Process"]},
            {"heading": "Examples", "bullets": ["Example 1", "Example 2"]},
            {"heading": "Summary", "bullets": ["Takeaways", "Next steps"]}
        ]

        path = create_pptx_from_prompt(f"Presentation: {topic.title()}", slides)
        filename = os.path.basename(path)
        return jsonify({"reply": f"Created presentation on {topic}", "actions":[{"type":"download","url":f"/download/{filename}","filename":filename}]})

    # Solve coding problem
    if re.search(r"\b(solve|solution|code for|answer|write code)\b", txt):
        m = re.search(r"problem[:\-]\s*(.+)$", text, re.IGNORECASE | re.DOTALL)
        problem_text = m.group(1).strip() if m else text

        if OPENAI_KEY:
            out = openai_generate_code(problem_text)
            return jsonify({"reply":"Generated code using OpenAI","actions":[{"type":"send_code","payload":out}]})
        else:
            out = fallback_advanced_solution(problem_text)
            return jsonify({"reply":"Generated advanced code template","actions":[{"type":"send_code","payload":out}]})

    # Open apps
    m = re.search(r"open (?:the )?([a-z0-9 ]+)", txt)
    if m:
        name = m.group(1).strip()
        mapping = {
            "whatsapp":"com.whatsapp",
            "youtube":"com.google.android.youtube",
            "chrome":"com.android.chrome",
            "maps":"com.google.android.apps.maps",
            "camera":"com.android.camera",
            "settings":"com.android.settings",
            "gmail":"com.google.android.gm"
        }
        pkg = mapping.get(name)
        if pkg:
            return jsonify({"reply": f"Opening {name}", "actions":[{"type":"open_app","package":pkg}]})
        else:
            return jsonify({"reply": f"App {name} unknown. Add mapping.", "actions":[]})

    return jsonify({"reply":"Sorry, I didn't understand.", "actions":[]})

########## Download endpoint ##########
@app.route("/download/<path:filename>", methods=["GET"])
def download_file(filename):
    safe = os.path.join(OUT_DIR, filename)
    if not os.path.isfile(safe):
        return abort(404)
    return send_from_directory(OUT_DIR, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
