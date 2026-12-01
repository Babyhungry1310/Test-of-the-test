import argparse
from collections import Counter
import json
import re
import subprocess
import sys
from pathlib import Path
from ruamel.yaml import YAML
LEDGERS = ('04_control/decisions/', '04_control/risks/', '04_control/requests/', '05_memory/discussions/'); yaml = YAML(typ='safe')
def git(*args, missing=False):
    p = subprocess.run(['git', *args], capture_output=True)
    if p.returncode:
        if missing:
            return None
        raise ValueError(p.stderr.decode('utf-8', 'replace').strip())
    return p.stdout.decode('utf-8')
def blob(ref, path):
    return git('show', f'{ref}:{path}', missing=True)
def paths(ref, *prefix):
    return [p for p in git('ls-tree', '-r', '--name-only', '-z', ref, '--', *prefix).split('\0') if p]
def metadata(text):
    if not text or not text.startswith('---'):
        return {}
    try:
        value = yaml.load(text.split('---', 2)[1])
    except Exception as exc:
        raise ValueError('invalid YAML metadata') from exc
    return value if isinstance(value, dict) else {}
def latest(text):
    m = re.search(r'^- \d{4}-\d{2}-\d{2} \| ([^\n]+)', text or '', re.M)
    return m.group(1) if m else ''
def section(text, heading):
    m = re.search(r'(?m)^#{2,3} ' + heading + r'[^\n]*\n(.*?)(?=^#{2,3} |\Z)', text or '', re.S)
    return m.group(1) if m else ''
def bullets(text):
    return [line[2:].strip() for line in text.splitlines() if line.startswith('- ')]
def state_findings(ref):
    state = blob(ref, '04_control/STATE.md') or ''; brief = blob(ref, '00_brief/BRIEF.md'); plan = blob(ref, '01_plan/PLAN.md'); go = blob(ref, '04_control/gates/PLAN_GO.md')
    all_files = paths(ref, '02_work/cycles/', '04_control/gates/', '04_control/risks/', '04_control/decisions/'); findings = []
    def add(obj, detail):
        findings.append({'code': 'C6', 'path': obj, 'detail': detail})
    cycle_ids = sorted({m.group(1) for p in all_files if (m := re.fullmatch(r'02_work/cycles/(CYC-\d{2})\.md', p)) and re.search(r'(?m)^##\s+' + m.group(1) + r'\s*$', plan or '')})
    open_cycles = [c for c in cycle_ids if f'04_control/gates/{c}_PASS.md' not in all_files]; expected_cycle = open_cycles[0] if len(open_cycles) == 1 else (cycle_ids[-1] if cycle_ids and not open_cycles else None)
    if plan is not None and not expected_cycle:
        findings.append({'code': 'C6_UNKNOWN', 'path': 'CYCLE', 'detail': 'insufficient cycle evidence', 'level': 'WARN'})
    phase = re.search(r'(?m)^PHASE:\s*(\S+)', state); cycle = re.search(r'(?m)^CYCLE:\s*(\S+)', state); allowed = {'BRAINSTORM'} if brief is None else ({'PLAN'} if go is None or plan is None else set())
    if '04_control/gates/CLOSED.md' in all_files:
        allowed = {'CLOSED'}
    elif go is not None and plan is not None and expected_cycle and not open_cycles:
        allowed = {'CLOSE'}
    elif go is not None and plan is not None and expected_cycle and len(open_cycles) == 1:
        cycle_doc = blob(ref, f'02_work/cycles/{expected_cycle}.md') or ''; tasks = dict(re.findall(r'(?m)^- (TK-\d{4})\s*\|[^\n]*outcome:\s*(\w+)', cycle_doc)); plan_section = section(plan, re.escape(expected_cycle))
        for task in re.findall(r'(?m)^- (TK-\d{4})\s*\|', plan_section):
            tasks.setdefault(task, 'UNKNOWN')
        source = blob(ref, '06_sources/SRC-0003_kaizen-chi-tiet-dot1.md') or ''
        for block in re.findall(r'```yaml\s*\n(.*?)\n```', source, re.S):
            try:
                item = yaml.load(block)
            except Exception:
                continue
            if isinstance(item, dict) and item.get('cycle') == expected_cycle and re.fullmatch(r'TK-\d{4}', str(item.get('id', ''))):
                tasks.setdefault(item['id'], 'UNKNOWN')
        latest_runs = {}
        for p in paths(ref, '02_work/runs/'):
            m = re.fullmatch(r'02_work/runs/(TK-\d{4})_R(\d+)_(DONE|BLOCKED|CANCELLED)\.md', p)
            if m and m.group(1) in tasks and int(m.group(2)) > latest_runs.get(m.group(1), (0, ''))[0]:
                latest_runs[m.group(1)] = (int(m.group(2)), m.group(3))
        tasks.update({key: value[1] for key, value in latest_runs.items()})
        if tasks and any(outcome not in ('DONE', 'CANCELLED') for outcome in tasks.values()):
            allowed = {'EXECUTE'}
        elif tasks:
            matrix = blob(ref, '04_control/MODEL_MATRIX.md') or ''
            if any(expected_cycle in line and 'REVIEWER' in line and 'assigned' in line.lower() for line in matrix.splitlines()):
                allowed = {'VERIFY'}
    if not allowed:
        findings.append({'code': 'C6_UNKNOWN', 'path': 'PHASE', 'detail': 'insufficient phase evidence', 'level': 'WARN'})
    elif not phase or phase.group(1) not in allowed:
        add('PHASE', 'phase inconsistent with gates')
    if expected_cycle and (not cycle or cycle.group(1) != expected_cycle):
        add('CYCLE', 'cycle inconsistent with gates')
    expected_risks = {}; expected_decs = {}
    for p in all_files:
        if not p.endswith('.md'):
            continue
        if re.fullmatch(r'04_control/risks/RSK-\d{4}[^/]*\.md', p):
            text = blob(ref, p); data, status = metadata(text), latest(text); m = re.match(r'(OPEN|MITIGATING)\s*\|\s*level:\s*(\S+).*?\|\s*owner:\s*(\S+)', status)
            if m:
                expected_risks[str(data.get('id'))] = (m.group(1), m.group(2), m.group(3), str(data.get('title', '')))
        if re.fullmatch(r'04_control/decisions/DEC-\d{4}[^/]*\.md', p):
            text = blob(ref, p); data = metadata(text)
            if latest(text).split(' | ')[0] == 'ACTIVE':
                expected_decs[str(data.get('id'))] = str(data.get('title', ''))
    risk_rows = {}
    for row in bullets(section(state, r'2\.')):
        m = re.fullmatch(r'(RSK-\d{4})\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*owner:\s*([^|]+)\|\s*(.*)', row)
        if m:
            if m.group(1) in risk_rows:
                add(m.group(1), 'duplicate risk projection')
            risk_rows[m.group(1)] = tuple(x.strip() for x in m.groups()[1:])
    for key in sorted(set(expected_risks) | set(risk_rows)):
        if expected_risks.get(key) != risk_rows.get(key):
            add(key, 'risk projection differs')
    expected = [(key, 'ACTIVE', expected_decs[key]) for key in sorted(expected_decs, reverse=True)[:9]]; actual = []
    for row in bullets(section(state, r'3\.')):
        m = re.fullmatch(r'(DEC-\d{4})\s*\|\s*([^|]+)\|\s*(.*)', row)
        if m:
            actual.append(tuple(x.strip() for x in m.groups()))
    if actual != expected:
        for key, count in Counter(x[0] for x in actual).items():
            if count > 1:
                add(key, 'duplicate decision projection')
        for key in sorted({x[0] for x in expected + actual}):
            if next((x for x in expected if x[0] == key), None) != next((x for x in actual if x[0] == key), None):
                add(key, 'decision projection differs')
        if sorted(actual) == sorted(expected):
            add('section 3', 'decision order differs')
    wanted = bullets(section(brief, 'Không làm')); got = bullets(section(state, r'5\.'))
    if sorted(wanted) != sorted(got):
        add('section 5', 'brief exclusions differ')
    return findings
def is_subsequence(old, new):
    it = iter(new)
    return all(any(line == item for item in it) for line in old)
def check(base, head='HEAD', branch='', open_lead=None):
    git('rev-parse', '--verify', base + '^{commit}'); git('rev-parse', '--verify', head + '^{commit}'); result = []
    def add(code, path, detail, level='FAIL'):
        result.append({'code': code, 'path': path, 'detail': detail, 'level': level})
    if open_lead is None:
        add('OPEN_LEAD', '', 'open lead count not supplied', 'WARN')
    elif open_lead > 1:
        add('OPEN_LEAD', '', 'more than one open lead PR')
    dec_pattern = r'04_control/decisions/(?:superseded/)?DEC-(\d{4})[^/]*\.md'; before = Counter(int(m.group(1)) for p in paths(base, '04_control/decisions/') if (m := re.fullmatch(dec_pattern, p)))
    after = Counter(int(m.group(1)) for p in paths(head, '04_control/decisions/') if (m := re.fullmatch(dec_pattern, p))); new = sorted(after.keys() - before.keys())
    if any(count > max(1, before[key]) for key, count in after.items()):
        add('DEC', '04_control/decisions/', 'duplicate or reused decision number')
    if new and new != list(range(max(before, default=0) + 1, max(before, default=0) + 1 + len(new))):
        add('DEC', '04_control/decisions/', 'new decision number gap')
    version_path = 'harness/VERSION'; old, new_version = blob(base, version_path), blob(head, version_path); parse = lambda text: tuple(map(int, text.strip().split('.'))) if text and re.fullmatch(r'\d+\.\d+\.\d+', text.strip()) else None
    a, b = parse(old), parse(new_version); upgrades = {(a[0] + 1, 0, 0), (a[0], a[1] + 1, 0), (a[0], a[1], a[2] + 1)} if a else set()
    if not a or not b or b < a or (branch.startswith('upgrade/') and b not in upgrades):
        add('VERSION', version_path, 'invalid, decreased or invalid upgrade version')
    for x in state_findings(head):
        add(x['code'], x['path'], x['detail'], x.get('level', 'FAIL'))
    raw = git('diff', '--name-status', '-z', '--no-renames', base, head, '--').split('\0')
    for status, path in zip(raw[0::2], raw[1::2]):
        if path.startswith(LEDGERS) and status != 'A':
            old, new_text = blob(base, path), blob(head, path)
            if new_text is None and status == 'D':
                match = re.fullmatch(r'04_control/(decisions|risks|requests)/((?:DEC|RSK|REQ)-\d{4})[^/]*\.md', path); folder = {'decisions': 'superseded', 'risks': 'closed', 'requests': 'resolved'}
                cold = f'04_control/{match[1]}/{folder[match[1]]}/' if match else ''; candidates = [p for p in paths(head, cold) if re.fullmatch(re.escape(cold + match[2]) + r'(?:[_-][^/]*)?\.md', p)] if cold else []
                new_text = blob(head, candidates[0]) if len(candidates) == 1 else None
                if new_text and not re.match(r'(?:CLOSED|RETIRED|SUPERSEDED_BY DEC-\d{4}|RESOLVED_BY DEC-\d{4})(?:\s*\||$)', latest(new_text)):
                    new_text = None
            if old is None or new_text is None or not is_subsequence(old.splitlines(), new_text.splitlines()):
                add('APPEND_ONLY', path, 'existing ledger lines removed or changed')
    return result
def strict_exit(payload):
    try:
        data = json.loads(payload)
        return 0 if isinstance(data, dict) and data.get('status') == 'PASS' and data.get('findings') == [] else 1
    except (TypeError, ValueError):
        return 1
def main(argv=None):
    parser = argparse.ArgumentParser(); parser.add_argument('--base', default='origin/main'); parser.add_argument('--open-lead', type=int); parser.add_argument('--open-prs'); parser.add_argument('--branch'); parser.add_argument('--json', action='store_true'); parser.add_argument('--strict', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.open_lead is not None and (args.open_lead < 0 or args.open_prs):
            raise ValueError('invalid open PR arguments')
        count = args.open_lead
        if args.open_prs:
            rows = json.loads(Path(args.open_prs).read_text(encoding='utf-8'))
            if not isinstance(rows, list) or any(not isinstance(x, dict) or not isinstance(x.get('headRefName'), str) for x in rows):
                raise ValueError('invalid PR list')
            count = sum(x['headRefName'].startswith('lead/') for x in rows)
        branch = args.branch if args.branch is not None else git('branch', '--show-current').strip(); issues = check(args.base, branch=branch, open_lead=count)
        if not branch:
            issues.append({'code': 'BRANCH_UNKNOWN', 'path': '', 'detail': 'detached HEAD: provide --branch', 'level': 'WARN'})
        status = 'FAIL' if any(x['level'] == 'FAIL' for x in issues) else ('WARN' if issues else 'PASS'); out = {'status': status, 'findings': issues}; payload = json.dumps(out, ensure_ascii=False); print(payload if args.json else f'{status}: {issues}')
        return strict_exit(payload) if args.strict else (1 if status == 'FAIL' else 0)
    except (OSError, ValueError, UnicodeError, TypeError) as exc:
        print(json.dumps({'status': 'ERROR', 'error': str(exc)}, ensure_ascii=False) if args.json else f'ERROR: {exc}')
        return 2
if __name__ == '__main__':
    sys.exit(main())
