
import zipfile
import re
import os
import sys

def extract_text_from_pptx(pptx_path):
    try:
        # PPTX is a ZIP file. We can extract text from split xml files without needing python-pptx
        # which might not be installed.
        text_content = []
        
        with zipfile.ZipFile(pptx_path, 'r') as z:
            # Find slide files
            slides = [f for f in z.namelist() if f.startswith('ppt/slides/slide') and f.endswith('.xml')]
            # Sort by number to get order right (slide1, slide2... slide10)
            # define a key that extracts the number
            def get_slide_number(name):
                match = re.search(r'slide(\d+)\.xml', name)
                return int(match.group(1)) if match else 0
            
            slides.sort(key=get_slide_number)
            
            for i, slide in enumerate(slides):
                xml_content = z.read(slide).decode('utf-8')
                # Simple regex to extract text inside <a:t> tags
                # This is a heuristic but usually works well for getting raw text
                texts = re.findall(r'<a:t[^>]*>(.*?)</a:t>', xml_content)
                slide_text = " ".join(texts)
                text_content.append(f"Slide {i+1}:\n{slide_text}\n")
                
        return "\n".join(text_content)

    except Exception as e:
        return f"Error extracting text: {e}"

pptx_file = "/home/danielle/Downloads/report-capstone-2/mod_classengage - AI-Powered In-Class Engagement System for Moodle.pptx"
print(extract_text_from_pptx(pptx_file))
