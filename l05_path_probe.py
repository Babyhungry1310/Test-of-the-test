from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

git = Path(shutil.which('git')).resolve()
root = git.parent.parent
with tempfile.TemporaryDirectory(prefix='tk0045-path-') as folder:
    bin_dir = Path(folder) / 'bin'; bin_dir.mkdir()
    for name in ('sh.exe', 'msys-2.0.dll'): shutil.copyfile(root / 'usr/bin' / name, bin_dir / name)
    env = os.environ.copy()
    env['PATH'] = os.pathsep.join(map(str, (bin_dir, Path(sys.executable).parent, git.parent, Path(os.environ['SystemRoot']) / 'System32')))
    print('python', sys.version.split()[0], 'git', subprocess.run(['git', '--version'], capture_output=True, text=True).stdout.strip())
    for label, shell in [('git_bin', root / 'bin/sh.exe'), ('git_usr', root / 'usr/bin/sh.exe'), ('copied_usr', bin_dir / 'sh.exe')]:
        if not shell.is_file(): print(label, 'not_installed'); continue
        p = subprocess.run([str(shell), '-c', 'command -v cat'], env=env, capture_output=True, text=True)
        print(label, 'cat_available', p.returncode == 0, 'stderr_present', bool(p.stderr.strip()))
    mini = Path(folder) / 'mini'; mini_bin = mini / 'usr/bin'; mini_bin.mkdir(parents=True); (mini / 'tmp').mkdir()
    for name in ('sh.exe', 'msys-2.0.dll'): shutil.copyfile(root / 'usr/bin' / name, mini_bin / name)
    env['PATH'] = os.pathsep.join(map(str, (mini_bin, Path(sys.executable).parent, git.parent, Path(os.environ['SystemRoot']) / 'System32')))
    p = subprocess.run([str(mini_bin / 'sh.exe'), '-c', 'command -v cat'], env=env, capture_output=True, text=True)
    print('mini_layout', 'cat_available', p.returncode == 0, 'stderr_present', bool(p.stderr.strip()))
    shutil.copyfile(Path(sys.executable).parent / 'Scripts/detect-secrets.exe', mini_bin / 'detect-secrets.exe')
    p = subprocess.run([str(mini_bin / 'sh.exe'), '-c', 'detect-secrets --version'], env=env, capture_output=True, text=True)
    print('mini_scanner', 'exit', p.returncode, 'version_1_5_0', p.stdout.strip() == '1.5.0', 'stderr_empty', not p.stderr)
