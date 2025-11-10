from flask import render_template, request, jsonify
from app import app
from app.utils import parse_resume
from sentence_transformers import SentenceTransformer, util
import os
import re


SKILL_KEYWORDS = {
    'python', 'java', 'c++', 'c#', 'javascript', 'typescript', 'ruby', 'php', 'go', 'swift', 'kotlin',
    'react', 'angular', 'vue', 'vue.js', 'next.js', 'svelte',
    'node.js', 'nodejs', 'express', 'express.js',
    'flask', 'django', 'spring', 'spring boot', '.net',
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'firebase', 'dynamodb',
    'aws', 'azure', 'gcp', 'google cloud', 'heroku', 'docker', 'kubernetes', 'terraform', 'ansible',
    'git', 'github', 'gitlab', 'ci/cd', 'jenkins', 'jira',
    'agile', 'scrum', 'kanban',
    'machine learning', 'tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy', 'data analysis',
    'natural language processing', 'nlp',
    'html', 'css', 'sass', 'less', 'tailwind', 'bootstrap',
    'project management', 'team leadership', 'communication', 'problem solving', 'rest api', 'graphql'
}


# -------------------------------


# --- Helper Function for Keyword Extraction ---
def extract_skills_keywords(text, keywords):
    found_skills = set()
    text_lower = text.lower()

    for skill in keywords:
        # Use regex to find whole words to avoid matching "agile" in "fragment"
        # \b is a "word boundary"
        if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
            found_skills.add(skill)

    return found_skills


# ---------------------------------------------


# --- Load Models Once on Startup ---
print("Loading models... This may take a moment.")

# 1. We no longer need to load the custom NER model
print("Custom NER model removed. Using keyword extraction.")

# 2. Load your "ATS Scorer"
try:
    model_st = SentenceTransformer('all-MiniLM-L6-v2')
    print("Sentence Transformer model loaded successfully.")
except Exception as e:
    print(f"Error loading Sentence Transformer: {e}")
    model_st = None

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    # Check if model loaded correctly
    if model_st is None:
        return jsonify({
            'success': False,
            'error': 'Sentence Transformer model not loaded. Please check server logs.'
        }), 500

    try:
        # 1. Get user input
        if 'resume' not in request.files:
            return jsonify({'success': False, 'error': 'No resume file provided.'})

        resume_file = request.files['resume']
        jd_text = request.form['job_description']

        if resume_file.filename == '':
            return jsonify({'success': False, 'error': 'No resume file selected.'})

        # 2. Parse resume text (from app/utils.py)
        resume_text = parse_resume(resume_file)
        if not resume_text:
            return jsonify({'success': False, 'error': 'Could not read text from resume.'})

        if not jd_text:
            return jsonify({'success': False, 'error': 'Job description is empty.'})

        # 3. --- Run AI Keyword Skill Extractor ---
        resume_skills = extract_skills_keywords(resume_text, SKILL_KEYWORDS)
        jd_skills = extract_skills_keywords(jd_text, SKILL_KEYWORDS)

        # Calculate the Skill Gap
        skills_have = sorted(list(resume_skills.intersection(jd_skills)))
        skills_needed = sorted(list(jd_skills.difference(resume_skills)))

        # 4. --- Run AI ATS Scorer ---
        resume_embedding = model_st.encode(resume_text)
        jd_embedding = model_st.encode(jd_text)

        cosine_scores = util.pytorch_cos_sim(resume_embedding, jd_embedding)

        # Scale score from [-1, 1] to [0, 100]
        ats_score = int(((cosine_scores.item() + 1) / 2) * 100)

        # 5. Return results as JSON
        return jsonify({
            'success': True,
            'ats_score': ats_score,
            'skills_have': skills_have,
            'skills_needed': skills_needed
        })

    except ValueError as e:
        # Catches the "Unsupported file type" error from utils.py
        return jsonify({'success': False, 'error': str(e)})
    except Exception as e:
        # General error catch
        print(f"An error occurred during analysis: {e}")
        return jsonify({'success': False, 'error': 'An unexpected error occurred.'}), 500