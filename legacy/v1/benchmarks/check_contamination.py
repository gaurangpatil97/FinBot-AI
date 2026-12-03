import json

def check_contamination():
    with open('questions/astral_100.json', 'r', encoding='utf-8') as f:
        astral = json.load(f)
    with open('questions/craftsman_100.json', 'r', encoding='utf-8') as f:
        craftsman = json.load(f)
        
    print(f"Loaded {len(astral)} from Astral, {len(craftsman)} from Craftsman.")
    
    astral_c = []
    astral_d = []
    seen = set()
    for q in astral:
        t = json.dumps(q).lower()
        # Craftsman terms
        if 'craftsman' in t or 'automation' in t or 'powertrain' in t or 'machining' in t or 'cylinder' in t:
            astral_c.append(q.get('id'))
        
        question = q.get('question', '')
        if question in seen:
            astral_d.append(q.get('id'))
        seen.add(question)
        
    craftsman_c = []
    craftsman_d = []
    seen = set()
    for q in craftsman:
        t = json.dumps(q).lower()
        if 'astral' in t or 'cpvc' in t or 'plumbing' in t or 'adhesives' in t or 'resin' in t:
            craftsman_c.append(q.get('id'))
            
        question = q.get('question', '')
        if question in seen:
            craftsman_d.append(q.get('id'))
        seen.add(question)
        
    print(f"Astral Contaminated IDs: {astral_c}")
    print(f"Astral Duplicates: {astral_d}")
    print(f"Craftsman Contaminated IDs: {craftsman_c}")
    print(f"Craftsman Duplicates: {craftsman_d}")

if __name__ == '__main__':
    check_contamination()
