import json
import os
from parse_resume import parse_doc
from groq_chat import extract_jd_info

def main_jd():
    jd_path = r"Sample Data\JD\sample_jd_2.pdf"
    jd_text = parse_doc(jd_path)
    jd_keywords = extract_jd_info(jd_text)

    return jd_keywords

    # output_path = "parsed_jd_keywords.json"

    # if os.path.exists(output_path):
    #     os.remove(output_path)

    # with open(output_path, "w", encoding="utf-8") as f:
    #     json.dump(jd_keywords, f, indent=2, ensure_ascii=False)

    # print(f"JD keywords exported to {output_path}")

if __name__ == "__main__":
    main_jd()
