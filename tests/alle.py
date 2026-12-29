#!/usr/bin/env python3
# Alle Tests, mehrere zugleich:
#     python3 tests/alle.py                 alles, ein paar Minuten
#     python3 tests/alle.py schnell         nur die ohne Browser, ein paar Sekunden (die laufen auch vor jedem Veröffentlichen)
#     python3 tests/alle.py suche konto     nur diese Dateien (tests/test_<name>.py)
# Ohne Browser: der Dienst für die Konten und Duelle (server/konten/*.test.mjs), die Regeln und das Projekt selbst (tests/*.test.mjs). Braucht Node ab 24.
# Mit Browser: tests/test_*.py, s. tests/helfer.py. Geprüft wird die App so, wie sie auf den Server kommt (server/verkleinern.mjs), samt allem, was noch nicht
# committet ist. Scheitert einer, läuft er noch einmal allein: Auf einem ausgelasteten Rechner reißt manche Frist. Geht er dann durch, steht am Ende trotzdem,
# woran er zuerst gescheitert ist: Es kann auch ein Fehler sein, der nur manchmal auftritt.
import glob, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SIDE_BY_SIDE = max(1, min(4, (os.cpu_count() or 2) // 2))


def run(*command):
    start = time.time()
    done = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return done.returncode == 0, done.stdout, time.time() - start

def tell(name, ok, seconds, more=""): print(f"{'✓' if ok else '✗'} {name} ({seconds:.0f} s){more}", flush=True)

def browser_tests(names):
    """Jeder Test einzeln: tests.test_suche.Suche.test_abbrechen …"""
    for path in sorted(glob.glob(os.path.join(ROOT, "tests/test_*.py"))):
        module = os.path.basename(path)[:-3]
        if names and module[5:] not in names: continue
        current = ""
        for line in open(path, encoding="utf-8"):
            if m := re.match(r"class (\w+)", line): current = m[1]
            if m := re.match(r"    def (test_\w+)", line): yield f"tests.{module}.{current}.{m[1]}"

def build(folder):
    """Die App, wie sie auf den Server kommt. Was sich nicht ändert, wird nur verlinkt"""
    for name in subprocess.run(["git", "ls-files", "-coz", "--exclude-standard"], cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True).stdout.split("\0"):
        if not name or name.startswith((".github/", "server/", "tests/", "tools/")) or not os.path.exists(os.path.join(ROOT, name)): continue
        target = os.path.join(folder, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        (shutil.copy if name.endswith((".js", ".css", ".html")) else os.symlink)(os.path.join(ROOT, name), target)
    subprocess.run(["node", "--expose-internals", "server/verkleinern.mjs", folder, "--rasch"], cwd=ROOT, check=True)

def main(names):
    failed, shaky, only_fast = [], [], names == ["schnell"]
    if not names or only_fast:
        files = [path for folder in ("server/konten", "tests") for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.test.mjs")))]
        ok, output, seconds = run("node", "--test", *files)
        tell("ohne Browser", ok, seconds)
        if not ok: failed.append(("ohne Browser", output))
    if not only_fast:
        tests = list(browser_tests(names))
        if names and not tests: sys.exit(f"Keine Tests zu: {' '.join(names)}")
        folder = tempfile.mkdtemp()
        build(folder)
        os.environ["APP"] = folder
        def one(test):
            ok, output, seconds = run(sys.executable, "-m", "unittest", test)
            tell(test[6:], ok, seconds)
            return test, ok, output
        with ThreadPoolExecutor(SIDE_BY_SIDE) as pool: results = list(pool.map(one, tests))
        for test, ok, first in results:
            if ok: continue
            ok, output, seconds = run(sys.executable, "-m", "unittest", test)
            tell(test[6:], ok, seconds, ", noch einmal allein")
            if ok: shaky.append((test, first))
            else: failed.append((test, output))
        shutil.rmtree(folder)
    for name, output in shaky: print(f"\n{'=' * 20} {name}, erst beim zweiten Mal gelungen. Zuerst:\n{output[-5000:]}")
    for name, output in failed: print(f"\n{'=' * 20} {name}\n{output[-5000:]}")
    print(f"\n{len(failed)} gescheitert" if failed else "\nAlles in Ordnung", end=f", {len(shaky)} erst beim zweiten Mal\n" if shaky else "\n")
    return 1 if failed else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
