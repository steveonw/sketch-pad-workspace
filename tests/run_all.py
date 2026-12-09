"""Run every browser test: python tests/run_all.py (needs: pip install playwright && playwright install chromium)."""
import subprocess, sys, pathlib
here = pathlib.Path(__file__).resolve().parent
bad = [t.name for t in sorted(here.glob("test_*.py")) if subprocess.call([sys.executable, str(t)]) != 0]
print("\nALL TESTS PASSED" if not bad else f"\nFAILED: {', '.join(bad)}")
sys.exit(1 if bad else 0)
