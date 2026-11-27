import os, sys, tempfile, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from fake_device_ftp import FakeDevice

ROOT = os.path.join(os.path.dirname(__file__), "..")


def run(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "push.py")] + list(args),
                          capture_output=True, text=True)


def test_dry_run_lists_all_files():
    r = run("--dry-run")
    assert r.returncode == 0, r.stderr
    for name in ("Dustline.py", "dust/app.py", "dust/world.py", "dust/render.py", "dust/data.py"):
        assert name in r.stdout, r.stdout


def test_push_to_fake_device_roundtrips():
    with tempfile.TemporaryDirectory() as root:
        os.makedirs(os.path.join(root, "sd/picoware/apps"))
        dev = FakeDevice(root)
        env_home = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "push.py"),
                            "--host", "127.0.0.1", "--port", str(dev.port)],
                           capture_output=True, text=True, env=dict(os.environ, HOME=env_home))
        assert r.returncode == 0, r.stdout + r.stderr
        assert "FAIL" not in r.stdout and "DONE" in r.stdout, r.stdout
        for rel in ("Dustline.py", "dust/app.py", "dust/world.py", "dust/render.py", "dust/data.py"):
            src = open(os.path.join(ROOT, "apps", rel), "rb").read()
            dst = open(os.path.join(root, "sd/picoware/apps", rel), "rb").read()
            assert src == dst, rel
        # re-push over existing files (MKD -> 550 must be tolerated, STOR truncates)
        r2 = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "push.py"),
                             "--host", "127.0.0.1", "--port", str(dev.port)],
                            capture_output=True, text=True, env=dict(os.environ, HOME=env_home))
        assert r2.returncode == 0 and "DONE" in r2.stdout, r2.stdout + r2.stderr
        assert not any(l.upper().startswith(("MLSD", "LIST", "APPE", "REST")) for l in dev.log)
        dev.stop = True


def test_no_device_is_a_clean_error():
    r = run("--host", "127.0.0.1", "--port", "1")
    assert r.returncode == 1 and "push failed" in r.stdout


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); n += 1
    print(n, "push tests passed")
