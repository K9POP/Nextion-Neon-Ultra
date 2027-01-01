#!/usr/bin/env python3
"""Run the tests of fb2, many at the same time.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/run_tests.py [-j N] [PATTERN...]

One after the other they take more than an hour, 16 at a time five minutes.  Without a pattern it runs all of them, those of
the helper in ../host too.  A pattern picks tests of the panel by name: '*_M17', 'test_select.*'.

It needs the command nxwright: next to the Python that runs this, in PATH, or where --nxwright says.  A test takes up to 0.8 GB
of memory, so by default there are no more at a time than fit, and it leaves half of the processors free.  Exit code 1 if one
fails."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from fnmatch import fnmatchcase

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = [os.path.join(HERE, "..", "host", name) for name in ("test_fb2_panel.py", "test_fb2_host.py")]


def room():
    """How many tests go at the same time."""
    jobs = (os.cpu_count() or 2) // 2
    try:
        with open("/proc/meminfo", encoding="ascii") as fh:
            jobs = min(jobs, int(re.search(r"MemAvailable: +(\d+)", fh.read())[1]) >> 20)      # 1 GB each
    except OSError:
        pass
    return max(1, jobs)


def run(command):
    """Returns how many tests a command has run, 0 if one of them failed, and what it printed."""
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True)
    ran = re.search(r"^Ran (\d+) test", done.stdout, re.M)
    return 0 if done.returncode or not ran else int(ran[1]), done.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-j", "--jobs", type=int, default=room(), help="how many at the same time, now %(default)s")
    parser.add_argument("--nxwright", metavar="FILE", help="the command, if it is not found")
    parser.add_argument("patterns", nargs="*", metavar="PATTERN")
    options = parser.parse_args()
    nxwright = (options.nxwright or shutil.which("nxwright", path=os.path.dirname(sys.executable))
                or shutil.which("nxwright"))
    if not nxwright:
        sys.exit("nxwright is not next to this Python and not in PATH; say where it is with --nxwright")
    listed = subprocess.run([nxwright, "test", "--list", HERE], capture_output=True, text=True, check=True).stdout
    names = [name for name in re.findall(r"^test_\w+\.\w+\.\w+$", listed, re.M)
             if not options.patterns or any(fnmatchcase(name, pattern) for pattern in options.patterns)]
    jobs = {name: [nxwright, "test", "-k", name, HERE] for name in names}
    if not options.patterns:
        jobs.update({"the helper, " + os.path.basename(file): [sys.executable, file] for file in HELPER})
    if not jobs:
        sys.exit("no test has a name like that")

    start, total, failed = time.monotonic(), 0, []
    print(f"{len(names)} tests of the panel, {options.jobs} at a time", flush=True)
    with ThreadPoolExecutor(options.jobs) as pool:
        for done in as_completed(waiting := {pool.submit(run, command): name for name, command in jobs.items()}):
            ran, said = done.result()
            total += ran
            if not ran:
                failed.append(waiting[done])
                print(f"FAILED: {waiting[done]}\n{said[-4000:]}", flush=True)
    print(f"{total} tests passed, {len(failed)} failed, {time.monotonic() - start:.0f} s")
    for name in failed:
        print("  failed:", name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
