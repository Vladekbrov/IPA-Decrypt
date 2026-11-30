#!/usr/bin/env python3
"""Check app-owned Chinese copy against the shared English catalog."""
import json,re,sys
from localization_strings import ROOT,literals,template,decode
entries=json.loads((ROOT/'apps/shared/Localization/en.json').read_text())
missing=[]
for platform in ['ios','macos']:
 for path in (ROOT/f'apps/{platform}/App').glob('*.swift'):
  if path.name=='Localization.swift':continue
  for _,_,raw in literals(path.read_text()):
   key=decode(template(raw)[0])
   if re.search('[\u4e00-\u9fff]',key) and key!='简体中文' and key not in entries:
    missing.append((str(path.relative_to(ROOT)),key))
if missing:
 for path,key in missing:print('MISSING',path,repr(key))
 sys.exit(1)
print(f'PASS: app-owned string coverage across both platforms; {len(entries)} English translations')
