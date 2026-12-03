import json

a100 = json.load(open('benchmarks/questions/astral_100.json', encoding='utf-8'))
c100 = json.load(open('benchmarks/questions/craftsman_100.json', encoding='utf-8'))
a100_qs = [x for x in a100 if 'question' in x]
c100_qs = [x for x in c100 if 'question' in x]

craftsman_kw = ['craftsman', 'sunbeam', 'axion', 'fronberg', 'powertrain', 'machining', 'm&hcv', 'stationary engine', 'guss gmbh', 'srinivasan ravi', 'crafts25', 'aluminium die', 'dr axion', 'conventional machining']
astral_kw = ['astral', 'cpvc', 'pvc pipe', 'adhesives division', 'paints division', 'sealant', 'sanitaryware', 'faucet', 'water tank', 'bhutan', 'hiranand', 'sandeep engineer', 'al aziz', 'astralconcall', 'piping segment', 'polymer price', 'plumbing']

print("=== Craftsman keywords in ASTRAL questions (bidirectional Q+A) ===")
for q in a100_qs:
    text = (q['question'] + ' ' + q['expected_answer']).lower()
    found = [kw for kw in craftsman_kw if kw in text]
    if found:
        qid = q['id']
        question_preview = q['question'][:100]
        print("ID=" + qid + "  found=" + str(found))
        print("  Q: " + question_preview)

print()
print("=== Astral keywords in CRAFTSMAN questions (bidirectional Q+A) ===")
for q in c100_qs:
    text = (q['question'] + ' ' + q['expected_answer']).lower()
    found = [kw for kw in astral_kw if kw in text]
    if found:
        qid = q['id']
        question_preview = q['question'][:100]
        ans_preview = q['expected_answer'][:200]
        print("ID=" + qid + "  found=" + str(found))
        print("  Q: " + question_preview)
        print("  A: " + ans_preview)
        print()
