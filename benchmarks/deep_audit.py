import json

# Load all files
a100 = json.load(open('benchmarks/questions/astral_100.json', encoding='utf-8'))
c100 = json.load(open('benchmarks/questions/craftsman_100.json', encoding='utf-8'))
a_spec = json.load(open('benchmarks/questions/astral_specific_60.json', encoding='utf-8'))
c_spec = json.load(open('benchmarks/questions/craftsman_specific_60.json', encoding='utf-8'))
agn40 = json.load(open('benchmarks/questions/agnostic_40.json', encoding='utf-8'))

a100_qs = [x for x in a100 if 'question' in x]
c100_qs = [x for x in c100 if 'question' in x]
a_spec_qs = [x for x in a_spec if 'question' in x]
c_spec_qs = [x for x in c_spec if 'question' in x]
agn40_qs = [x for x in agn40 if 'question' in x]

print(f"Counts: a100={len(a100_qs)}, c100={len(c100_qs)}, a_spec={len(a_spec_qs)}, c_spec={len(c_spec_qs)}, agn={len(agn40_qs)}")

# astral_100 = agnostic_40 + astral_specific_60?
a100_texts = set(x['question'] for x in a100_qs)
agn_texts = set(x['question'] for x in agn40_qs)
a_spec_texts = set(x['question'] for x in a_spec_qs)
c_spec_texts = set(x['question'] for x in c_spec_qs)
c100_texts = set(x['question'] for x in c100_qs)

a100_not_in_agn_or_spec = a100_texts - agn_texts - a_spec_texts
print(f"\nastral_100 questions not in agnostic_40 or astral_specific_60: {len(a100_not_in_agn_or_spec)}")
for q in a100_not_in_agn_or_spec:
    print(f"  ORPHAN: {q[:80]}")

c100_not_in_agn_or_spec = c100_texts - agn_texts - c_spec_texts
print(f"\ncraftsman_100 questions not in agnostic_40 or craftsman_specific_60: {len(c100_not_in_agn_or_spec)}")
for q in c100_not_in_agn_or_spec:
    print(f"  ORPHAN: {q[:80]}")

# Check overlap between a_spec and c_spec (should be ZERO)
spec_overlap = a_spec_texts & c_spec_texts
print(f"\nastral_specific_60 and craftsman_specific_60 shared question texts: {len(spec_overlap)}")
for q in spec_overlap:
    print(f"  OVERLAP: {q[:80]}")

# Check C4 and C8 contamination in craftsman_specific_60
print("\n=== C4 and C8 in craftsman_specific_60 ===")
for q in c_spec_qs:
    if q['id'] in ['C4', 'C8']:
        print(f"ID={q['id']}, Q={q['question'][:100]}")
        print(f"  Answer: {q['expected_answer'][:150]}")
        print(f"  Sources: {q['expected_source']}")
        print(f"  Routing: {q['expected_routing']}")

print("\n=== C4 and C8 in craftsman_100 ===")
for q in c100_qs:
    if q['id'] in ['C4', 'C8']:
        print(f"ID={q['id']}, Q={q['question'][:100]}")
        print(f"  Answer: {q['expected_answer'][:150]}")
