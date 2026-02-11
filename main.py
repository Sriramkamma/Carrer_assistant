import requests
import os
import time
from fpdf import FPDF

BASE_URL = "http://localhost:8000/mcp"
SESSION_ID = "user_001"

def check_server_status():
    """Check if the server is running"""
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        return response.status_code == 200
    except:
        return False

def post_request(intent, payload):
    """Send POST request to the server with error handling"""
    try:
        response = requests.post(BASE_URL, json={
            "session_id": SESSION_ID,
            "intent": intent,
            "payload": payload
        }, timeout=30)
        
        if response.status_code != 200:
            print(f"❌ Server returned status code: {response.status_code}")
            return None
            
        return response.json()
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure the server is running.")
        return None
    except requests.exceptions.Timeout:
        print("❌ Request timed out. Server might be overloaded.")
        return None
    except Exception as e:
        print(f"❌ Error making request: {e}")
        print("Raw response:", response.text if 'response' in locals() else "No response")
        return None

def get_text_input(label):
    """Get text input from user - either file upload or manual paste"""
    print(f"\n📤 {label.upper()} INPUT OPTIONS:")
    print("1. Upload a text file")
    print("2. Paste text manually")
    
    choice = input(f"Choose option (1 or 2): ").strip()
    
    if choice == "1":
        path = input(f"Enter the path to your {label} file: ").strip().strip('"\'')
        if not os.path.exists(path):
            print(f"❌ File not found: {path}")
            return get_text_input(label)  # Retry
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            if content.strip():
                print(f"✅ {label.capitalize()} loaded successfully!")
                return content
            else:
                print(f"❌ File is empty. Please try again.")
                return get_text_input(label)
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return get_text_input(label)
    
    elif choice == "2":
        print(f"✍️ Paste your {label} text below. Type 'END' on a new line when finished:")
        lines = []
        while True:
            try:
                line = input()
                if line.strip().upper() == "END":
                    break
                lines.append(line)
            except KeyboardInterrupt:
                print("\n❌ Input cancelled.")
                return ""
        
        content = "\n".join(lines)
        if content.strip():
            print(f"✅ {label.capitalize()} received successfully!")
            return content
        else:
            print(f"❌ No content received. Please try again.")
            return get_text_input(label)
    
    else:
        print("❌ Invalid choice. Please enter 1 or 2.")
        return get_text_input(label)

def save_as_pdf(text, filename):
    """Save text content as PDF"""
    try:
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        
        # Split text into lines and handle long lines
        for line in text.split('\n'):
            if line.strip():
                # Handle long lines by using multi_cell
                pdf.multi_cell(0, 6, line.encode('latin-1', 'replace').decode('latin-1'))
            else:
                pdf.ln(3)  # Add space for empty lines
        
        pdf.output(filename)
        print(f"📄 Content saved as PDF: {filename}")
        return True
    except Exception as e:
        print(f"❌ Error saving PDF: {e}")
        return False

def step1_full_flow():
    """Main workflow for resume optimization and career guidance"""
    print("=" * 60)
    print("🎯 CAREER ASSISTANT - FULL WORKFLOW")
    print("=" * 60)
    
    # Check if server is running
    if not check_server_status():
        print("❌ Server is not running!")
        print("Please start the server first by running:")
        print("   python mcp_server/server.py")
        return
    
    print("✅ Server is running!")
    
    # Step 1: Get resume and job description
    print("\n📝 STEP 1: INPUT COLLECTION")
    print("-" * 40)
    
    resume_text = get_text_input("resume")
    if not resume_text:
        print("❌ Resume is required. Exiting.")
        return
    
    job_description = get_text_input("job description")
    if not job_description:
        print("❌ Job description is required. Exiting.")
        return

    # Step 2: Process resume and get optimized version
    print("\n🔄 STEP 2: PROCESSING RESUME")
    print("-" * 40)
    print("Analyzing resume and optimizing for ATS...")
    
    result = post_request("upload_resume", {
        "resume_text": resume_text,
        "job_description": job_description
    })

    if not result:
        print("❌ Failed to process resume and job description.")
        return

    if "error" in result:
        print(f"❌ Server error: {result['error']}")
        return

    # Save optimized resume
    optimized = result.get("optimized_resume", "")
    skills = result.get("skills", [])
    
    if optimized:
        # Save as text file
        with open("optimized_resume.txt", "w", encoding="utf-8") as f:
            f.write(optimized)
        print("✅ Optimized resume saved as 'optimized_resume.txt'")
        
        # Save as PDF
        save_as_pdf(optimized, "optimized_resume.pdf")
    else:
        print("⚠️ No optimized resume returned from server.")

    # Show extracted skills
    if skills:
        print(f"\n📋 EXTRACTED SKILLS ({len(skills)} found):")
        print(", ".join(skills))
    else:
        print("\n⚠️ No skills extracted from resume.")

    # Step 3: Search for matching jobs
    print("\n🔍 STEP 3: JOB MATCHING")
    print("-" * 40)
    print("Searching for jobs that match your skills...")
    
    job_result = post_request("job_search", {"skills": skills})
    
    if job_result and "job_matches" in job_result:
        matches = job_result["job_matches"]
        if matches.get("matched_jobs"):
            print("✅ Found matching jobs!")
            print(f"📊 Job Matches: {len(matches['matched_jobs'])} jobs found")
            
            # Show top 3 matches
            for i, job in enumerate(matches["matched_jobs"][:3], 1):
                print(f"  {i}. {job.get('title', 'Unknown')} - Score: {job.get('match_score', 0)}")
        else:
            print("❌ No matching jobs found.")
            
        if matches.get("trending_skills"):
            print(f"\n📈 Trending Skills: {matches['trending_skills']}")
    else:
        print("❌ Failed to get job matches.")

    # Step 4: Get career guidance
    print("\n🎓 STEP 4: CAREER GUIDANCE")
    print("-" * 40)
    print("Getting personalized career roadmap...")
    
    career_query = f"Based on this job description: {job_description[:200]}... provide career guidance"
    coach_result = post_request("career_guidance", {"query": career_query})
    
    if coach_result and "coach_reply" in coach_result:
        coach_response = coach_result["coach_reply"]
        if isinstance(coach_response, dict) and "output" in coach_response:
            guidance = coach_response["output"]
        else:
            guidance = str(coach_response)
        
        print("✅ Career guidance received!")
        print("\n🧭 CAREER ROADMAP:")
        print("-" * 40)
        print(guidance)
        
        # Save career guidance
        with open("career_guidance.txt", "w", encoding="utf-8") as f:
            f.write(guidance)
        print("\n💾 Career guidance saved as 'career_guidance.txt'")
    else:
        print("❌ Failed to get career guidance.")

    print("\n" + "=" * 60)
    print("🎉 WORKFLOW COMPLETED!")
    print("📁 Files generated:")
    print("   - optimized_resume.txt")
    print("   - optimized_resume.pdf") 
    print("   - career_guidance.txt")
    print("=" * 60)

if __name__ == "__main__":
    try:
        step1_full_flow()
    except KeyboardInterrupt:
        print("\n\n❌ Process interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("Please check your setup and try again.")