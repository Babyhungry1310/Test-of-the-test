import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

plugins = 'ArtifactoryDetector AWSKeyDetector AzureStorageKeyDetector Base64HighEntropyString BasicAuthDetector CloudantDetector DiscordBotTokenDetector GitHubTokenDetector GitLabTokenDetector HexHighEntropyString IbmCloudIamDetector IbmCosHmacDetector IPPublicDetector JwtTokenDetector KeywordDetector MailchimpDetector NpmDetector OpenAIDetector PrivateKeyDetector PypiTokenDetector SendGridDetector SlackDetector SoftlayerDetector SquareOAuthDetector StripeDetector TelegramBotTokenDetector TwilioKeyDetector'.split()
filters = 'is_indirect_reference is_likely_id_string is_not_alphanumeric_string is_potential_uuid is_prefixed_with_dollar_sign is_sequential_string is_templated_secret'.split()
disabled = ['detect_secrets.filters.allowlist.is_line_allowlisted'] + ['detect_secrets.filters.heuristic.' + name for name in ('is_non_text_file', 'is_lock_file', 'is_swagger_file')]
expected_plugins = [{'name': n, **({'limit': 4.5} if n == 'Base64HighEntropyString' else {'limit': 3.0} if n == 'HexHighEntropyString' else {'keyword_exclude': ''} if n == 'KeywordDetector' else {})} for n in plugins]
expected_filters = [{'path': 'detect_secrets.filters.heuristic.' + n} for n in filters]
canonical = lambda xs: sorted(json.dumps(x, sort_keys=True) for x in xs)
root = Path(shutil.which('git')).resolve().parent.parent
sh = next(p for p in (root / 'bin/sh.exe', root / 'usr/bin/sh.exe') if p.is_file())
with tempfile.TemporaryDirectory(prefix='pre-push-scan-') as folder:
    name = 'a' * 40 + '.txt'
    marker = 'AKIA' + secrets.token_hex(8).upper()
    path = Path(folder) / name
    path.write_text('ordinary readable text\ncanary = "' + marker + '"\n', encoding='utf-8', newline='\n')
    flags = [x for n in disabled for x in ('--disable-filter', n)]
    p = subprocess.run([str(sh), '-c', 'exec detect-secrets -v scan --all-files --no-verify "$@"', 'scanner', *flags, name], cwd=folder, env=dict(os.environ, PYTHONUTF8='1'), capture_output=True, timeout=120)
    lines = p.stderr.decode('utf-8', 'replace').splitlines()
    progress = [x for x in lines if 'Checking file:' in x]
    exact = [x for x in progress if re.fullmatch(r'\[scan\]\s+INFO\s+Checking file: ' + re.escape(name), x)]
    correct = 0
    for item in progress:
        tail = item.split('Checking file:', 1)[1].strip()
        candidate = Path(tail)
        if not candidate.is_absolute(): candidate = Path(folder) / candidate
        if os.path.normcase(str(candidate.resolve())) == os.path.normcase(str(path.resolve())): correct += 1
    print('python', sys.version.split()[0], 'git_version', subprocess.run(['git', '--version'], capture_output=True, text=True).stdout.strip(), 'exit', p.returncode)
    print('progress', len(progress), 'exact', len(exact), 'resolved_to_fixture', correct, 'warning_error', sum(bool(re.search(r'\b(?:WARNING|ERROR|CRITICAL)\b', x)) for x in lines))
    code = 'import os,sys,json; from detect_secrets.core.scan import get_files_to_scan; n=sys.argv[1]; cwd=os.getcwd(); real=os.path.realpath(os.path.join(cwd,n)); sliced=real[len(cwd)+1:]; print(json.dumps(dict(cwd_real_equal=os.path.realpath(cwd)==cwd,cwd_real_casefold_equal=os.path.normcase(os.path.realpath(cwd))==os.path.normcase(cwd),cwd_len=len(cwd),real_parent_len=len(os.path.dirname(real)),slice_is_name=sliced==n,slice_exists=os.path.isfile(sliced),name_exists=os.path.isfile(n),listed=len(list(get_files_to_scan(n,should_scan_all_files=True))))))'
    probe = subprocess.run([str(sh), '-c', 'exec python -c "$@"', 'scanner', code, name], cwd=folder, env=dict(os.environ, PYTHONUTF8='1'), capture_output=True, timeout=120)
    print('path_metadata_exit', probe.returncode, 'path_metadata', probe.stdout.decode('utf-8', 'replace').strip())
    try:
        data = json.loads(p.stdout)
        entries = [item for values in data['results'].values() for item in values]
        canary = sum(x.get('hashed_secret') == hashlib.sha1(marker.encode()).hexdigest() and x.get('line_number') == 2 and x.get('type') == 'AWS Access Key' for x in entries)
        profile = canonical(data['plugins_used']) == canonical(expected_plugins) and canonical(data['filters_used']) == canonical(expected_filters)
        print('canary', canary, 'profile_match', profile, 'result_key_count', len(data['results']))
    except (ValueError, KeyError, TypeError):
        print('json_invalid')
    canonical_folder = os.path.realpath(folder)
    q = subprocess.run([str(sh), '-c', 'exec detect-secrets -v scan --all-files --no-verify "$@"', 'scanner', *flags, name], cwd=canonical_folder, env=dict(os.environ, PYTHONUTF8='1'), capture_output=True, timeout=120)
    qlines = q.stderr.decode('utf-8', 'replace').splitlines()
    qdata = json.loads(q.stdout)
    qentries = [item for values in qdata['results'].values() for item in values]
    qcanary = sum(x.get('hashed_secret') == hashlib.sha1(marker.encode()).hexdigest() and x.get('line_number') == 2 and x.get('type') == 'AWS Access Key' for x in qentries)
    qprofile = canonical(qdata['plugins_used']) == canonical(expected_plugins) and canonical(qdata['filters_used']) == canonical(expected_filters)
    print('canonical_cwd_exit', q.returncode, 'progress_exact', sum(bool(re.fullmatch(r'\[scan\]\s+INFO\s+Checking file: ' + re.escape(name), x)) for x in qlines), 'warning_error', sum(bool(re.search(r'\b(?:WARNING|ERROR|CRITICAL)\b', x)) for x in qlines), 'canary', qcanary, 'profile_match', qprofile)
