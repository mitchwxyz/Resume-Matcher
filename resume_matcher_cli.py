import argparse
import os
import sys
import json
from tabulate import tabulate

# Add current directory to path so internal imports work
sys.path.append(os.getcwd())

from scripts import JobDescriptionProcessor, ResumeProcessor
from scripts.similarity.get_similarity_score import get_score
from scripts.utils.ReadFiles import get_filenames_from_dir
from scripts.utils.logger import init_logging_config

def main():
    parser = argparse.ArgumentParser(description="Resume Matcher CLI - Rank resumes against job descriptions")
    parser.add_argument("--resumes", default="Data/Resumes", help="Path to resumes directory")
    parser.add_argument("--jds", default="Data/JobDescription", help="Path to job descriptions directory")
    parser.add_argument("--top", type=int, default=5, help="Show top N matches")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    init_logging_config()

    # 1. Process Resumes
    print(f"[*] Processing resumes from {args.resumes}...")
    resume_files = get_filenames_from_dir(args.resumes)
    processed_resumes = {}
    for file in resume_files:
        p = ResumeProcessor(file)
        if p.process():
            # The processor saves to Data/Processed/Resumes
            name = os.path.splitext(file)[0] + ".json"
            with open(f"Data/Processed/Resumes/{name}", 'r') as f:
                processed_resumes[file] = json.load(f)

    # 2. Process JDs
    print(f"[*] Processing job descriptions from {args.jds}...")
    jd_files = get_filenames_from_dir(args.jds)
    processed_jds = {}
    for file in jd_files:
        p = JobDescriptionProcessor(file)
        if p.process():
            name = os.path.splitext(file)[0] + ".json"
            with open(f"Data/Processed/JobDescription/{name}", 'r') as f:
                processed_jds[file] = json.load(f)

    # 3. Calculate Scores
    results = []
    print("[*] Calculating similarity scores...")
    for jd_name, jd_data in processed_jds.items():
        jd_text = " ".join(jd_data.get("extracted_keywords", []))
        for resume_name, resume_data in processed_resumes.items():
            resume_text = " ".join(resume_data.get("extracted_keywords", []))
            
            # get_score usually returns a list or direct score depending on the version
            # The scripts/similarity/get_similarity_score.py version usually returns a float
            score = get_score(resume_text, jd_text)
            
            # Handle list vs float return from different internal versions
            if isinstance(score, list) and len(score) > 0:
                score = score[0].score if hasattr(score[0], 'score') else score[0]

            results.append({
                "resume": resume_name,
                "job_description": jd_name,
                "score": round(float(score) * 100, 2)
            })

    # Sort and filter
    results.sort(key=lambda x: x["score"], reverse=True)
    top_results = results[:args.top]

    # 4. Output
    if args.json:
        print(json.dumps(top_results, indent=2))
    else:
        print("\n--- Top Resume Matches ---")
        print(tabulate(top_results, headers="keys", tablefmt="grid"))

if __name__ == "__main__":
    main()
