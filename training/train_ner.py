import json
import spacy
from spacy.tokens import DocBin
from spacy.util import filter_spans
import random

JSON_FILE_PATH = 'training/Entity Recognition in Resumes.json'

print(f"Attempting to load data from {JSON_FILE_PATH} as JSONL (line-by-line)...")
data = []
try:
    with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
except FileNotFoundError:
    print(f"Error: The file '{JSON_FILE_PATH}' was not found.")
    print("Please make sure your JSON file is in the 'training/' folder.")
    exit()
except json.JSONDecodeError as e:
    print(f"Error: Could not decode the JSON from '{JSON_FILE_PATH}'.")
    print(f"It seems the file is not a valid JSONL format, or a line is corrupt.")
    print(f"Error details: {e}")
    print(f"Error was on or near line: {e.lineno}")
    exit()

# 2. Create a blank spaCy model
nlp = spacy.blank("en")

# 3. Create the DocBin object
db = DocBin()

# 4. Convert data to spaCy's format
print(f"Loading and converting {len(data)} records...")
skipped_annotations = 0
processed_records = 0

for item in data:
    text = item.get('content')
    annotations = item.get('annotation')

    if text is None or annotations is None:
        print("Skipping an item with missing 'content' or 'annotation'.")
        continue

    doc = nlp.make_doc(text)
    ents = []

    for ann in annotations:
        if 'points' not in ann or not ann['label']:
            skipped_annotations += 1
            continue

        label = ann['label'][0]
        points = ann.get('points')

        if not points or len(points) == 0:
            skipped_annotations += 1
            continue

        start = points[0].get('start')
        end = points[0].get('end')

        if start is None or end is None:
            skipped_annotations += 1
            continue

        # --- WHITESPACE FIX ---
        # Get the text span from the original text
        span_text = text[start:end]

        # Strip leading whitespace
        stripped_span_text = span_text.lstrip()
        start_offset = len(span_text) - len(stripped_span_text)
        new_start = start + start_offset

        # Strip trailing whitespace
        stripped_span_text = stripped_span_text.rstrip()
        new_end = new_start + len(stripped_span_text)

        # Skip if the span is now empty (was all whitespace)
        if new_start >= new_end:
            skipped_annotations += 1
            continue
        # --- END OF FIX ---

        # Create span using the *new* cleaned start/end
        span = doc.char_span(new_start, new_end, label=label)

        if span is None:
            # This catches any remaining misalignments
            # print(f"Skipping misaligned entity after cleaning: {text[new_start:new_end]}")
            skipped_annotations += 1
        else:
            ents.append(span)

    try:
        # Filter out any overlapping entities
        doc.ents = filter_spans(ents)
        db.add(doc)
        processed_records += 1
    except Exception as e:
        print(f"Error processing doc. Error: {e}")

# 5. Save the processed data
output_path = 'training/train.spacy'
db.to_disk(output_path)

print("\n--- Conversion Complete ---")
print(f"Successfully created {output_path}")
print(f"Processed Records: {processed_records} / {len(data)}")
print(f"Total Skipped Annotations (bad format/whitespace/misalignment): {skipped_annotations}") 