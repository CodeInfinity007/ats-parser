import re
import fitz
import docx2txt
from datetime import datetime

def parse_doc(path):
    if path.endswith(".pdf"):
        text = ""
        with fitz.open(path) as doc:
            for page in doc:
                text += page.get_text("text")
        return text
    elif path.endswith(".docx"):
        text = docx2txt.process(path)
        return text
    else:
        raise ValueError("Unsupported file type")


def split_resume(text):
    sections = {
        "about": "",
        "education": [],
        "experience_years": 0,
        "skills": [],
        "projects": [],
        "certifications": []
    }

    if not text or not text.strip():
        return sections

    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    text_lower = text.lower()
    lines = text.split('\n')

    patterns = {
        "education": r'^\s*(education|academics?|academic\s+background|qualifications?|educational?\s+background)\s*:?\s*$',
        "work_experience": r'^\s*(experience|employment\s+history|work\s+history|professional\s+experience|career\s+history|work\s+experience|job\s+experience|internships?)\s*:?\s*$',
        "skills": r'^\s*(skills?|technical\s+skills?|core\s+competencies|competencies|technical\s+competencies|programming\s+skills?|technologies?)\s*:?\s*$',
        "projects": r'^\s*(projects?|academic\s+projects?|personal\s+projects?|key\s+projects?|major\s+projects?|project\s+work)\s*:?\s*$',
        "certifications": r'^\s*(certifications?|certificates?|courses?|training|professional\s+development|licenses?)\s*:?\s*$'
    }

    # Find section headers by checking each line
    matches = []
    for i, line in enumerate(lines):
        line_lower = line.lower().strip()
        if not line_lower:
            continue
            
        for section_key, pattern in patterns.items():
            if re.match(pattern, line_lower):
                matches.append((i, section_key, line.strip()))
                break

    matches.sort(key=lambda x: x[0])

    # about section
    if matches:
        about_lines = lines[:matches[0][0]]
        sections["about"] = '\n'.join(about_lines).strip()
    else:
        sections["about"] = text.strip()
        return sections

    # Extract content for each section
    raw_sections = {}
    for i, (line_idx, section_key, header) in enumerate(matches):
        if i + 1 < len(matches):
            end_line_idx = matches[i + 1][0]
        else:
            end_line_idx = len(lines)
        
        section_lines = lines[line_idx + 1:end_line_idx]
        section_content = '\n'.join(section_lines).strip()
        raw_sections[section_key] = section_content

    # Education Parsing
    if "education" in raw_sections:
        edu_text = raw_sections["education"]
        if edu_text:
            edu_entries = re.split(r'\n\s*\n', edu_text)
            
            for entry in edu_entries:
                if not entry.strip():
                    continue
                    
                entry = entry.strip()
                edu_dict = {
                    "degree": "",
                    "branch": "",
                    "cgpa": None,
                    "end_year": None,
                    "college": ""
                }
                
                # degree pattern
                degree_pattern = r'(bachelor|master|b\.?\s*tech|m\.?\s*tech|b\.?\s*sc|m\.?\s*sc|b\.?\s*e\.?|m\.?\s*e\.?|b\.?\s*a\.?|m\.?\s*a\.?|phd|doctorate|diploma)[^,\n]*'
                degree_match = re.search(degree_pattern, entry, re.I)
                
                # branch/field pattern
                branch_pattern = r'(computer\s+science|information\s+technology|mechanical|electrical|electronics?|civil|production|manufacturing|software|data\s+science|artificial\s+intelligence|machine\s+learning)[^,\n]*'
                branch_match = re.search(branch_pattern, entry, re.I)
                
                # CGPA pattern
                cgpa_pattern = r'(?:cgpa|gpa|grade)?\s*:?\s*(\d+(?:\.\d+)?)\s*(?:/\s*(?:10|4))?'
                cgpa_match = re.search(cgpa_pattern, entry, re.I)
                
                # year pattern
                year_pattern = r'(?:20\d{2})\s*[-–]\s*(20\d{2})|(?:graduating|graduated)?\s*(?:in\s+)?(20\d{2})'
                year_match = re.search(year_pattern, entry, re.I)
                
                # college/university (usually the longest line or contains keywords)
                lines_in_entry = [line.strip() for line in entry.split('\n') if line.strip()]
                college_keywords = ['university', 'college', 'institute', 'school', 'academy']
                college = ""
                for line in lines_in_entry:
                    if any(keyword in line.lower() for keyword in college_keywords):
                        college = line
                        break
                if not college and lines_in_entry:
                    college = max(lines_in_entry, key=len)
                
                edu_dict["degree"] = degree_match.group(0).strip() if degree_match else ""
                edu_dict["branch"] = branch_match.group(0).strip() if branch_match else ""
                edu_dict["cgpa"] = float(cgpa_match.group(1)) if cgpa_match else None
                edu_dict["end_year"] = int(year_match.group(1) or year_match.group(2)) if year_match else None
                edu_dict["college"] = college
                
                sections["education"].append(edu_dict)

    # Skills Parsing
    if "skills" in raw_sections:
        skills_text = raw_sections["skills"]
        if skills_text:
            skills = re.split(r'[,|\n•\-\*→▪▫◦‣⁃]', skills_text)
            skills = [s.strip() for s in skills if len(s.strip()) > 1 and not s.strip().startswith(':')]
            skills = [s for s in skills if not re.match(r'^\s*(skills?|technical|technologies?)\s*:?\s*$', s, re.I)]
            sections["skills"] = skills

    # Projects Parsing
    if "projects" in raw_sections:
        proj_text = raw_sections["projects"]
        if proj_text:
            projects = re.split(r'\n\s*\n|\n\s*[•\-\*→▪▫◦‣⁃]\s*', proj_text)
            projects = [p.strip().lstrip('•-*→▪▫◦‣⁃ ') for p in projects if p.strip()]
            sections["projects"] = projects

    # Certifications Parsing
    if "certifications" in raw_sections:
        cert_text = raw_sections["certifications"]
        if cert_text:
            certs = re.split(r'\n\s*[•\-\*→▪▫◦‣⁃]\s*|\n(?=\w)', cert_text)
            certs = [c.strip().lstrip('•-*→▪▫◦‣⁃ ') for c in certs if c.strip()]
            sections["certifications"] = certs

    # Calculate Experience Years
    if "work_experience" in raw_sections:
        exp_text = raw_sections["work_experience"]
        year_ranges = re.findall(r'(20\d{2})\s*[-–]\s*(20\d{2}|present|current)', exp_text, re.I)
        total_months = 0
        current_year = datetime.now().year
        
        for start_year, end_year in year_ranges:
            start = int(start_year)
            if end_year.lower() in ['present', 'current']:
                end = current_year
            else:
                end = int(end_year)
            total_months += (end - start) * 12
        
        sections["experience_years"] = total_months / 12

    return sections

def main_res():
    resume_path = r"Sample Data\Resumes\resume - 3.pdf"
    raw_text = parse_doc(resume_path)
    sections = split_resume(raw_text)

    return sections

    # output_path = "parsed_resume.json"

    # if os.path.exists(output_path):
    #     os.remove(output_path)

    # with open(output_path, "w", encoding="utf-8") as f:
    #     json.dump(sections, f, indent=2, ensure_ascii=False)

    # print(f"JSON exported to {output_path}")




if __name__ == "__main__":
    main_res()