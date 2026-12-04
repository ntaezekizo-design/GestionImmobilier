"""Test rapide de toutes les routes graphes."""
import sys, os
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.path.insert(0, '.')
from app import app

routes = [
    "/graphes",
    "/graphes/titrement",
    "/graphes/valeur",
    "/graphes/mutations_temps",
    "/graphes/usages",
    "/graphes/reseau",
    "/graphes/prix",
    "/graphes/risques",
    "/graphes/timeline",
    "/graphes/timeline?parcelle=P001",
]

ok = True
with app.test_client() as c:
    for path in routes:
        r = c.get(path)
        status = "OK" if r.status_code == 200 else "FAIL"
        if r.status_code != 200:
            ok = False
            print(f"  [{status}] {path} -> {r.status_code}")
            # Afficher l'erreur
            body = r.data.decode("utf-8","replace")
            for line in body.split("\n"):
                if "Error" in line or "error" in line or "Exception" in line:
                    print(f"       {line.strip()[:120]}")
        else:
            print(f"  [{status}] {path} -> {r.status_code}")

print(f"\n{'[SUCCESS]' if ok else '[SOME FAILURES]'}")
