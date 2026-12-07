"""Convierte JUnit XML en JSONL verificable; no interpreta skipped/xfail como PASS."""
import argparse
import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--xml', required=True)
p.add_argument('--output', required=True)
p.add_argument('--sha', default=os.getenv('GITHUB_SHA','LOCAL-SIN-COMMIT'))
p.add_argument('--run-id', default=os.getenv('GITHUB_RUN_ID','LOCAL'))
a=p.parse_args()
root=ET.parse(a.xml).getroot()
now=datetime.now(timezone.utc).isoformat()
lines=[]
for case in root.findall('.//testcase'):
    children=list(case)
    if any(e.tag == 'failure' for e in children): status='FAILED'
    elif any(e.tag == 'error' for e in children): status='ERROR'
    elif any(e.tag == 'skipped' for e in children): status='SKIPPED_OR_XFAIL'
    else: status='PASSED'
    lines.append({'run_id':a.run_id,'sha':a.sha,'timestamp_utc':now,
                  'test_name':case.get('name',''),'classname':case.get('classname',''),
                  'status':status,'time_seconds':case.get('time','')})
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in lines),encoding='utf-8')
print(json.dumps({'tests':len(lines),'statuses':{s:sum(x['status']==s for x in lines) for s in ['PASSED','FAILED','ERROR','SKIPPED_OR_XFAIL']}},ensure_ascii=False))
