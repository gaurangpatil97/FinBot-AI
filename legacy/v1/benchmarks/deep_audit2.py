import json

# Load all files
a100 = json.load(open('benchmarks/questions/astral_100.json', encoding='utf-8'))
c100 = json.load(open('benchmarks/questions/craftsman_100.json', encoding='utf-8'))

a100_qs = {x['id']: x for x in a100 if 'question' in x}
c100_qs = {x['id']: x for x in c100 if 'question' in x}

# The 3 orphan questions in astral_100 - print their content from astral perspective
print("=== 3 ORPHAN QUESTIONS IN astral_100 ===")
a100_texts = set(x['question'] for x in a100 if 'question' in x)
a_spec = json.load(open('benchmarks/questions/astral_specific_60.json', encoding='utf-8'))
agn40 = json.load(open('benchmarks/questions/agnostic_40.json', encoding='utf-8'))
a_spec_texts = set(x['question'] for x in a_spec if 'question' in x)
agn_texts = set(x['question'] for x in agn40 if 'question' in x)

orphan_texts = a100_texts - a_spec_texts - agn_texts
for x in a100 if 'question' in x and x['question'] in orphan_texts else []:
    print(f"ID={x['id']}, section={x.get('section')}")
    print(f"  Q: {x['question']}")
    print(f"  A: {x['expected_answer'][:200]}")
    print(f"  Sources: {x['expected_source']}")
    print()

print("DONE")
