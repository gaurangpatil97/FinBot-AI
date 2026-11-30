import sys
sys.path.insert(0, 'backend')
import os
os.chdir('backend')

# Test alias resolution order - 'return on equity' triggers 'roe' key first
hardcoded_formulas = {
    'debt to equity': {},
    'cash conversion': {},
    'interest coverage': {},
    'revenue growth': {},
    'net profit margin': {},
    'roe': {},
    'return on equity': {},
    'ebitda margin': {},
    'operating profit margin': {},
}
aliases = {
    'debt to equity': ['debt to equity', 'debt-to-equity', 'dte'],
    'cash conversion': ['cash conversion', 'cash conversion ratio', 'ccr'],
    'interest coverage': ['interest coverage', 'interest coverage ratio', 'icr'],
    'revenue growth': ['revenue growth', 'revenue grew', 'growth in revenue'],
    'net profit margin': ['net profit margin', 'npm'],
    'roe': ['roe', 'return on equity'],
    'return on equity': ['return on equity', 'roe'],
    'ebitda margin': ['ebitda margin'],
    'operating profit margin': ['operating profit margin', 'opm', 'operating margin'],
}

for question in ['what is the return on equity for fy2024', 'calculate roe for fy25', 'what is operating margin']:
    lowered = question.lower()
    for key in hardcoded_formulas:
        al = aliases.get(key, [key])
        if any(a in lowered for a in al):
            print("Q: " + question[:50] + " -> key=" + key)
            break

# Test whether 'roe' alias list under 'roe' key matches 'return on equity'
# aliases['roe'] = ['roe', 'return on equity'] - YES it does
# So 'return on equity' query will match key 'roe' (before key 'return on equity')
# Both formulas are identical so no wrong answer here, just dead code
print("\nDuplicate entries check:")
print("'roe' aliases:", aliases['roe'])
print("'return on equity' aliases:", aliases['return on equity'])
