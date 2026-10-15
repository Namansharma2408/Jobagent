import re

INPUT_FILE = "input.html"
OUTPUT_FILE = "linkedin_links2.txt"

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# Extract LinkedIn company URLs
pattern = r'https?://(?:www\.)?linkedin\.com/company/[^\s\)\]"<>]+'
raw_links = re.findall(pattern, content)

links = []

for url in raw_links:
    # Remove trailing paths such as /jobs/, /about/, /people/, etc.
    match = re.match(
        r'(https?://(?:www\.)?linkedin\.com/company/[^/\s\)\]"<>]+)',
        url
    )

    if match:
        links.append(match.group(1) + "/")

# Remove duplicates while preserving order
links = list(dict.fromkeys(links))

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(links))

print(f"Found {len(links)} unique companies")
print(f"Saved to {OUTPUT_FILE}")