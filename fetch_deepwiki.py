import requests
import re
import json
import os
import sys

# Base domain for DeepWiki
BASE_URL = "https://deepwiki.com"

# The specific list of paths to extract
# TARGET_PATHS = [
#     "/cong-minhh/moodle-mod_classengage/1-overview",
#     "/cong-minhh/moodle-mod_classengage/1.1-system-architecture",
#     "/cong-minhh/moodle-mod_classengage/1.2-database-schema",
#     "/cong-minhh/moodle-mod_classengage/1.3-user-workflows",
#     "/cong-minhh/moodle-mod_classengage/2-content-management",
#     "/cong-minhh/moodle-mod_classengage/2.1-slide-upload-and-processing",
#     "/cong-minhh/moodle-mod_classengage/2.2-ai-question-generation",
#     "/cong-minhh/moodle-mod_classengage/2.3-question-management",
#     "/cong-minhh/moodle-mod_classengage/3-live-quiz-system",
#     "/cong-minhh/moodle-mod_classengage/3.1-session-management",
#     "/cong-minhh/moodle-mod_classengage/3.2-real-time-communication",
#     "/cong-minhh/moodle-mod_classengage/3.3-student-quiz-interface",
#     "/cong-minhh/moodle-mod_classengage/3.4-instructor-control-panel",
#     "/cong-minhh/moodle-mod_classengage/4-analytics-and-reporting",
#     "/cong-minhh/moodle-mod_classengage/4.1-analytics-dashboard",
#     "/cong-minhh/moodle-mod_classengage/4.2-analytics-export",
#     "/cong-minhh/moodle-mod_classengage/4.3-gradebook-integration",
#     "/cong-minhh/moodle-mod_classengage/5-clicker-integration",
#     "/cong-minhh/moodle-mod_classengage/5.1-clicker-api-overview",
#     "/cong-minhh/moodle-mod_classengage/5.2-web-services-setup",
#     "/cong-minhh/moodle-mod_classengage/5.3-device-registration-and-response-submission",
#     "/cong-minhh/moodle-mod_classengage/6-user-interface",
#     "/cong-minhh/moodle-mod_classengage/6.1-styling-system",
#     "/cong-minhh/moodle-mod_classengage/6.2-client-side-components",
#     "/cong-minhh/moodle-mod_classengage/7-moodle-integration",
#     "/cong-minhh/moodle-mod_classengage/7.1-capabilities-and-access-control",
#     "/cong-minhh/moodle-mod_classengage/7.2-event-system",
#     "/cong-minhh/moodle-mod_classengage/7.3-caching-strategy",
#     "/cong-minhh/moodle-mod_classengage/7.4-privacy-and-gdpr-compliance",
#     "/cong-minhh/moodle-mod_classengage/8-installation-and-administration",
#     "/cong-minhh/moodle-mod_classengage/8.1-installation-and-configuration",
#     "/cong-minhh/moodle-mod_classengage/8.2-database-upgrades"
# ]

TARGET_PATHS = [
    "/cong-minhh/nlp-question-generator/1-overview",

    "/cong-minhh/nlp-question-generator/2-getting-started",
    "/cong-minhh/nlp-question-generator/2.1-installation",
    "/cong-minhh/nlp-question-generator/2.2-configuration",
    "/cong-minhh/nlp-question-generator/2.3-quick-start-guide",

    "/cong-minhh/nlp-question-generator/3-architecture",
    "/cong-minhh/nlp-question-generator/3.1-server-initialization",
    "/cong-minhh/nlp-question-generator/3.2-core-components",
    "/cong-minhh/nlp-question-generator/3.3-request-flow",

    "/cong-minhh/nlp-question-generator/4-ai-provider-system",
    "/cong-minhh/nlp-question-generator/4.1-provider-architecture",
    "/cong-minhh/nlp-question-generator/4.2-provider-manager",
    "/cong-minhh/nlp-question-generator/4.3-google-gemini-provider",
    "/cong-minhh/nlp-question-generator/4.4-openai-provider",
    "/cong-minhh/nlp-question-generator/4.5-anthropic-claude-provider",
    "/cong-minhh/nlp-question-generator/4.6-other-providers",

    "/cong-minhh/nlp-question-generator/5-question-generation",
    "/cong-minhh/nlp-question-generator/5.1-generation-service",
    "/cong-minhh/nlp-question-generator/5.2-prompt-engineering",
    "/cong-minhh/nlp-question-generator/5.3-quality-enhancement-pipeline",
    "/cong-minhh/nlp-question-generator/5.4-response-parsing-and-standardization",

    "/cong-minhh/nlp-question-generator/6-api-reference",
    "/cong-minhh/nlp-question-generator/6.1-rest-api-endpoints",
    "/cong-minhh/nlp-question-generator/6.2-authentication",
    "/cong-minhh/nlp-question-generator/6.3-file-upload-and-processing",
    "/cong-minhh/nlp-question-generator/6.4-streaming-api",

    "/cong-minhh/nlp-question-generator/7-advanced-features",
    "/cong-minhh/nlp-question-generator/7.1-caching-system",
    "/cong-minhh/nlp-question-generator/7.2-job-queue-and-async-processing",
    "/cong-minhh/nlp-question-generator/7.3-parallel-processing",
    "/cong-minhh/nlp-question-generator/7.4-smart-routing",
    "/cong-minhh/nlp-question-generator/7.5-error-handling-and-resilience",

    "/cong-minhh/nlp-question-generator/8-cli-tools",
    "/cong-minhh/nlp-question-generator/8.1-configuration-cli",
    "/cong-minhh/nlp-question-generator/8.2-setup-wizard",

    "/cong-minhh/nlp-question-generator/9-configuration-reference",
    "/cong-minhh/nlp-question-generator/9.1-environment-variables",
    "/cong-minhh/nlp-question-generator/9.2-feature-flags",

    "/cong-minhh/nlp-question-generator/10-development-guide",
    "/cong-minhh/nlp-question-generator/10.1-project-structure",
    "/cong-minhh/nlp-question-generator/10.2-adding-new-providers",
    "/cong-minhh/nlp-question-generator/10.3-testing",

    "/cong-minhh/nlp-question-generator/11-deployment",
    "/cong-minhh/nlp-question-generator/11.1-production-configuration",
    "/cong-minhh/nlp-question-generator/11.2-monitoring-and-maintenance",

    "/cong-minhh/nlp-question-generator/12-troubleshooting",
]

def unescape_content(text):
    """Decodes JSON-escaped strings."""
    try:
        # Wrap in quotes to treat as a JSON string literal for decoding
        return json.loads(f'"{text}"')
    except json.JSONDecodeError:
        return text

def strip_html(text):
    """
    Removes HTML tags but keeps the content inside.
    Preserves newlines and structure.
    """
    # Remove standard HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    return clean

def get_expected_title(path):
    """
    Generate the expected page title from the URL path.
    E.g., '/cong-minhh/moodle-mod_classengage/1.1-system-architecture' -> 'System Architecture'
    """
    # Get the last segment of the path
    segment = path.split('/')[-1]
    # Remove the leading number and dash (e.g., '1.1-' or '2-')
    title_part = re.sub(r'^[\d.]+-', '', segment)
    # Convert kebab-case to Title Case
    title = title_part.replace('-', ' ').title()
    return title

def extract_and_save(path, output_dir):
    url = f"{BASE_URL}{path}"
    filename = path.split('/')[-1] + ".md"
    output_path = os.path.join(output_dir, filename)
    expected_title = get_expected_title(path)

    print(f"Fetching: {url}...")
    print(f"  Expected title: '{expected_title}'")

    try:
        response = requests.get(url)
        if response.status_code != 200:
            print(f"Failed to fetch {url} (Status: {response.status_code})")
            return

        content = response.text

        # Regex to find the specific push structure used for page content.
        # This targets the raw Markdown/Content payload
        pattern = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)')
        matches = pattern.findall(content)

        # Collect all candidate content blocks
        candidates = []

        for match in matches:
            decoded_text = unescape_content(match)
            decoded_text = decoded_text.replace("\\n", "\n")

            # Heuristic: We only want the payload that looks like the main documentation.
            # Usually starts with a header (#) or contains table definitions.
            if decoded_text.strip().startswith("# ") or "|---" in decoded_text:
                cleaned_text = strip_html(decoded_text)
                candidates.append(cleaned_text)
        
        if not candidates:
            print(f"  Warning: No valid content payload found for {filename}")
            return

        # Strategy 1: Find a candidate that starts with the expected title
        best_match = None
        for candidate in candidates:
            first_line = candidate.strip().split('\n')[0].strip()
            # Check if the first line matches the expected title (case-insensitive)
            if first_line.lower() == f"# {expected_title.lower()}":
                best_match = candidate
                print(f"  Found exact title match: '{first_line}'")
                break
            # Also check for partial match (title contains expected words)
            elif expected_title.lower() in first_line.lower():
                best_match = candidate
                print(f"  Found partial title match: '{first_line}'")
                break
        
        # Strategy 2: If no title match, use the largest content block
        if not best_match:
            best_match = max(candidates, key=len)
            first_line = best_match.strip().split('\n')[0].strip()
            print(f"  No title match, using largest block ({len(best_match)} chars): '{first_line}'")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(best_match)
        
        print(f"  Saved: {filename}")

    except Exception as e:
        print(f"Error processing {url}: {e}")

def main():
    output_dir = "deepwiki_docs_nlp_question_generator"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"Starting extraction for {len(TARGET_PATHS)} pages...")
    print("-" * 40)

    for path in TARGET_PATHS:
        extract_and_save(path, output_dir)

    print("-" * 40)
    print(f"Done! Check the '{output_dir}' folder.")

if __name__ == "__main__":
    main()