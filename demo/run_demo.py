"""Unattended real run, not a replay. The console is a view of the actual trace."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='evidencegate-demo-') as t:
    dest=Path(t)/'result'
    print('EVIDENCEGATE / RESEARCH & STUDY',flush=True)
    print('Offline trained text classifier | No API keys | Synthetic demo inputs',flush=True)
    print('Trigger: one batch of 4 research documents. No further keyboard input.',flush=True)
    print('Running actual library.py now...\n',flush=True)
    time.sleep(2)
    p=subprocess.Popen([sys.executable,str(root/'src/library.py'),str(root/'demo/inbox'),str(dest),'--as-of','2026-11-29'],stdout=subprocess.PIPE,text=True)
    for line in p.stdout:
        e=json.loads(line);step=e.pop('step');e.pop('utc',None)
        if step=='trigger':print(f"MODEL   {e['model']} | {e['training_examples']} training examples",flush=True)
        elif step=='read':print(f"READ    {e['id']}",flush=True)
        elif step=='classify':print(f"MODEL   {e['id']} | {len(e['selected_ids'])} selected | {e['flags']} flags",flush=True)
        elif step=='file':print(f"FILE    {e['id']} -> {e['status']}",flush=True)
        elif step=='deduplicate':print(f"SKIP    {e['id']} = {e['same_as']} (same SHA-256)",flush=True)
        elif step=='finish':print('FINISH  Reading brief created. Network calls: '+str(e['network_calls']),flush=True)
        else:print(step.upper(),e,flush=True)
    code=p.wait()
    brief=json.loads((dest/'reading-brief.json').read_text())
    print('\nACTUAL OUTPUT / reading-brief.json',flush=True)
    print(json.dumps(brief['counts']),flush=True)
    print('Selected evidence from first document (unverified):',flush=True)
    for e in brief['entries'][0]['evidence']:
        print(f"{e['category'].upper():10} | lines {e['line_start']}-{e['line_end']} | {e['text']}",flush=True)
    print('\nExit:',code,'(2 = unresolved documents need review)',flush=True)
    print('Reports:',len(list(dest.glob('doc-*.json'))),'| Input files left intact | Actual trace recorded',flush=True)
    print('No external LLM used. Classifier labels and source claims may be wrong.',flush=True)
    # A short viewing pause after actual process exit, no staged actions.
    time.sleep(12)
