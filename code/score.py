import json
import re
from difflib import SequenceMatcher
from collections import defaultdict
import math
import csv
from datetime import datetime
from parse_resume import main_res
from parse_jd import main_jd

def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def normalize_text(text):
    if not text:
        return ""
    text = re.sub(r'[^\w\s+#.-]', ' ', str(text).lower())
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def fuzzy_match_score(term, text, threshold=0.6):
    term_normalized = normalize_text(term)
    text_normalized = normalize_text(text)
    
    if term_normalized in text_normalized:
        return 1.0
    
    # Check for partial matches and similar terms
    words_in_term = term_normalized.split()
    best_score = 0.0
    
    # For multi-word terms, check if all words are present
    if len(words_in_term) > 1:
        word_matches = sum(1 for word in words_in_term if word in text_normalized)
        if word_matches == len(words_in_term):
            return 0.9  # High score for all words present
        elif word_matches > 0:
            best_score = max(best_score, word_matches / len(words_in_term) * 0.7)
    
    # Use fuzzy matching for single words or close matches
    text_words = text_normalized.split()
    for word in text_words:
        similarity = SequenceMatcher(None, term_normalized, word).ratio()
        if similarity >= threshold:
            best_score = max(best_score, similarity)
    
    return best_score

def check_presence_advanced(term, text_blob, context_boost=False):
    """
    Advanced presence checking with fuzzy matching and context awareness.
    """
    term_lower = normalize_text(term)
    text_lower = normalize_text(text_blob)
    
    # Special handling for single-letter languages
    if term_lower == 'r':
        # Look for 'R' in programming contexts
        r_patterns = [r'\br\b(?:\s+(?:programming|language|statistical|data|analysis))?',
                     r'(?:programming|language|statistical)\s+r\b',
                     r'r\s+(?:studio|programming|statistical)']
        return any(re.search(pattern, text_lower) for pattern in r_patterns)
    
    # Use fuzzy matching
    score = fuzzy_match_score(term, text_blob)
    
    # Context boost for technical terms found near relevant keywords
    if context_boost and score > 0.5:
        tech_contexts = ['programming', 'development', 'software', 'technology', 
                        'framework', 'library', 'tool', 'platform', 'database']
        for context in tech_contexts:
            if context in text_lower:
                score = min(1.0, score + 0.1)
                break
    
    return score

def calculate_skills_score_advanced(resume_text, resume_skills, jd_skills):
    """Enhanced skills scoring with weighted categories and partial matching."""
    total_score = 0
    detailed_breakdown = {}
    
    # Combine resume text with skills for comprehensive matching
    combined_text = f"{resume_text} {' '.join(resume_skills)}"
    
    skill_categories = {
        'technical': {'weight': 30, 'skills': jd_skills.get('technical', [])},
        'domain': {'weight': 15, 'skills': jd_skills.get('domain', [])},
        'soft': {'weight': 5, 'skills': jd_skills.get('soft', [])}
    }
    
    for category, info in skill_categories.items():
        if not info['skills']:
            detailed_breakdown[category] = {'score': info['weight'], 'matches': [], 'total_possible': info['weight']}
            total_score += info['weight']
            continue
            
        matches = []
        category_score = 0
        
        for skill in info['skills']:
            match_score = check_presence_advanced(skill, combined_text, context_boost=True)
            if match_score > 0.3:  # Threshold for partial matches
                matches.append({
                    'skill': skill,
                    'match_score': round(match_score, 2),
                    'points': (match_score / len(info['skills'])) * info['weight']
                })
                category_score += (match_score / len(info['skills'])) * info['weight']
        
        detailed_breakdown[category] = {
            'score': round(category_score, 2),
            'matches': matches,
            'total_possible': info['weight']
        }
        total_score += category_score
    
    return total_score, detailed_breakdown

def calculate_experience_score_advanced(resume_exp, jd_exp):
    """Enhanced experience scoring with graduated points."""
    min_exp_required = jd_exp.get('min', 0)
    max_exp_preferred = jd_exp.get('preferred', min_exp_required + 3)
    
    if min_exp_required is None or min_exp_required == 0:
        return 25, "No minimum experience required"
    
    if resume_exp >= max_exp_preferred:
        return 25, f"Exceeds preferred experience ({resume_exp} >= {max_exp_preferred})"
    elif resume_exp >= min_exp_required:
        # Graduated scoring between minimum and preferred
        excess_ratio = (resume_exp - min_exp_required) / (max_exp_preferred - min_exp_required)
        score = 20 + (5 * excess_ratio)  # 20-25 points
        return round(score, 2), f"Meets minimum requirement ({resume_exp} >= {min_exp_required})"
    elif resume_exp >= min_exp_required * 0.7:
        # Partial credit for being close
        ratio = resume_exp / min_exp_required
        score = 15 * ratio
        return round(score, 2), f"Close to minimum requirement ({resume_exp}/{min_exp_required})"
    else:
        return 0, f"Below minimum requirement ({resume_exp} < {min_exp_required})"

def calculate_education_score_advanced(resume_edu, jd_edu):
    """Enhanced education scoring with degree hierarchy and field matching."""
    if not resume_edu:
        return 0, "No education information provided"
    
    required_degrees = jd_edu.get('degrees', {}).get('required', [])
    preferred_degrees = jd_edu.get('degrees', {}).get('preferred', [])
    required_fields = jd_edu.get('fields', [])
    
    # If no requirements, give full points
    if not required_degrees and not required_fields:
        return 15, "No specific education requirements"
    
    max_score = 0
    best_match_reason = ""
    
    for edu in resume_edu:
        degree_text = normalize_text(edu.get('degree', ''))
        field_text = normalize_text(edu.get('branch', ''))
        
        current_score = 0
        reasons = []
        
        # Check degree requirements
        if required_degrees:
            for req_degree in required_degrees:
                if normalize_text(req_degree) in degree_text:
                    current_score += 10
                    reasons.append(f"Required degree match: {req_degree}")
                    break
            else:
                # Check for degree hierarchy (Masters > Bachelors)
                degree_hierarchy = {
                    'phd': 4, 'doctorate': 4, 'doctoral': 4,
                    'master': 3, 'mtech': 3, 'msc': 3, 'me': 3, 'ma': 3,
                    'bachelor': 2, 'btech': 2, 'bsc': 2, 'be': 2, 'ba': 2,
                    'diploma': 1, 'certificate': 1
                }
                
                resume_level = 0
                req_level = 0
                
                for degree, level in degree_hierarchy.items():
                    if degree in degree_text:
                        resume_level = max(resume_level, level)
                    for req_degree in required_degrees:
                        if degree in normalize_text(req_degree):
                            req_level = max(req_level, level)
                
                if resume_level >= req_level and req_level > 0:
                    current_score += 7
                    reasons.append("Degree level meets/exceeds requirement")
        
        # Check preferred degrees for bonus points
        if preferred_degrees:
            for pref_degree in preferred_degrees:
                if normalize_text(pref_degree) in degree_text:
                    current_score += 3
                    reasons.append(f"Preferred degree match: {pref_degree}")
                    break
        
        # Check field requirements
        if required_fields:
            for req_field in required_fields:
                field_score = fuzzy_match_score(req_field, field_text)
                if field_score > 0.6:
                    field_points = 5 * field_score
                    current_score += field_points
                    reasons.append(f"Field match: {req_field} ({field_score:.2f})")
                    break
        
        if current_score > max_score:
            max_score = current_score
            best_match_reason = "; ".join(reasons) if reasons else "Basic education provided"
    
    return min(15, round(max_score, 2)), best_match_reason

def calculate_keywords_score_advanced(resume_text, jd_keywords):
    """Enhanced keywords scoring with context awareness."""
    if not jd_keywords:
        return 10, {}
    
    detailed_matches = {}
    total_score = 0
    
    keyword_categories = {
        'primary': {'weight': 6, 'keywords': jd_keywords.get('primary', [])},
        'secondary': {'weight': 4, 'keywords': jd_keywords.get('secondary', [])}
    }
    
    for category, info in keyword_categories.items():
        if not info['keywords']:
            detailed_matches[category] = {'score': info['weight'], 'matches': []}
            total_score += info['weight']
            continue
        
        matches = []
        category_score = 0
        
        for keyword in info['keywords']:
            match_score = check_presence_advanced(keyword, resume_text)
            if match_score > 0.3:
                points = (match_score / len(info['keywords'])) * info['weight']
                matches.append({
                    'keyword': keyword,
                    'match_score': round(match_score, 2),
                    'points': round(points, 2)
                })
                category_score += points
        
        detailed_matches[category] = {
            'score': round(category_score, 2),
            'matches': matches
        }
        total_score += category_score
    
    return total_score, detailed_matches

def score_resume(resume_data, jd):
    """
    Enhanced resume scoring with detailed analysis.
    """
    # Consolidate resume text
    resume_text = normalize_text(" ".join([
        resume_data.get('about', ''),
        " ".join(resume_data.get('skills', [])),
        " ".join(resume_data.get('projects', []))
    ]))
    
    # Calculate scores with detailed breakdowns
    skills_score, skills_details = calculate_skills_score_advanced(
        resume_text, resume_data.get('skills', []), jd['must_have_skills'])
    
    experience_score, exp_reason = calculate_experience_score_advanced(
        resume_data.get('experience_years', 0), jd.get('experience_years', {}))
    
    education_score, edu_reason = calculate_education_score_advanced(
        resume_data.get('education', []), jd.get('eligibility_criteria', {}))
    
    keywords_score, keywords_details = calculate_keywords_score_advanced(
        resume_text, jd.get('keywords', {}))
    
    total_score = skills_score + experience_score + education_score + keywords_score
    
    # Return simplified result for export with detailed info for console
    result = {
        "role": jd.get('role', 'N/A'),
        "candidate": resume_data.get('about', 'N/A').split('\n')[0].strip() if resume_data.get('about') else 'Unknown',
        "total_score": round(total_score, 2),
        "percentage": round((total_score/100)*100, 1),
        "skills_score": round(skills_score, 2),
        "experience_score": round(experience_score, 2),
        "education_score": round(education_score, 2),
        "keywords_score": round(keywords_score, 2),
        # Detailed info for console display
        "detailed_analysis": {
            "skills_breakdown": skills_details,
            "experience_reason": exp_reason,
            "education_reason": edu_reason,
            "keywords_breakdown": keywords_details
        }
    }
    
    return result


def export_simple_json(all_results, filename="resume_scores.json"):
    """Export essential scores to JSON."""
    export_data = []
    for result in all_results:
        export_data.append({
            'role': result['role'],
            'candidate': result['candidate'],
            'total_score': result['total_score'],
            'percentage': result['percentage'],
            'scores': {
                'skills': result['skills_score'],
                'experience': result['experience_score'],
                'education': result['education_score'],
                'keywords': result['keywords_score']
            }
        })
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2)


if __name__ == "__main__":
    resume_json = main_res()
    jd_list = main_jd()

    all_results = [score_resume(resume_json, jd) for jd in jd_list]

    
    for i, jd in enumerate(jd_list, 1):
        result = score_resume(resume_json, jd)
        all_results.append(result)
    
    export_simple_json(all_results, "resume_scores.json")
    print("   JSON exported: resume_scores.json")