import zipfile
import re

# Open ODT file
with zipfile.ZipFile('Project_detail.odt', 'r') as z:
    content = z.read('content.xml').decode('utf-8')

# Remove XML tags and get text
text = re.sub(r'<[^>]+>', ' ', content)
text = re.sub(r'\s+', ' ', text)
text = text.strip()

# Write to file
with open('project_detail_extracted.txt', 'w', encoding='utf-8') as f:
    f.write(text[:50000])

print("Extracted content to project_detail_extracted.txt")
