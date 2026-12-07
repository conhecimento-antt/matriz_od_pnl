#!/usr/bin/env python3
"""Rodovias percorridas (OSRM/OpenStreetMap) entre municípios, para o relatório do painel PNL 2050.

    python build/roads.py [--top 500] [--osrm URL]

Pares: todas as rotas pré-calculadas + os maiores pares interestaduais de ônibus em 2050 (--top) e os maiores pares gerais
de pessoas e de cargas (--top-geral). Saída: data/routes/rodovias.json {"pares": {"ibge-ibge": [km, min, [["BR-381", km], ...]]}}
(chave = códigos IBGE em ordem crescente). Retomável: só consulta o que falta. Servidor público: ~1 consulta/s.
"""
import argparse, json, re, sys, time, urllib.request, zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402
import pnl2050 as P  # noqa: E402

OUT = B.ROOT / "data" / "routes" / "rodovias.json"
REF = re.compile(r"^[A-Z]{2,4}-\d{2,4}[A-Z]?$")


def norm_ref(ref):
    """'SP-060; BR-116' -> 'BR-116/SP-060' (federal primeiro); descarta o que não é código de rodovia."""
    rs = {re.sub(r"\s+", "-", r.strip().upper()) for r in (ref or "").split(";")}
    rs = sorted((r for r in rs if REF.match(r)), key=lambda r: (not r.startswith("BR-"), r))
    return "/".join(rs)


def consulta(base, a, b):
    url = f"{base}/route/v1/driving/{a[1]:.5f},{a[0]:.5f};{b[1]:.5f},{b[0]:.5f}?overview=false&steps=true"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "matriz-od-build"}), timeout=60) as r:
        rt = json.load(r)["routes"][0]
    acc = {}
    for leg in rt["legs"]:
        for s in leg["steps"]:
            n = norm_ref(s.get("ref"))
            if n:
                acc[n] = acc.get(n, 0) + s["distance"] / 1000
    rod = [[n, round(k, 1)] for n, k in sorted(acc.items(), key=lambda x: -x[1]) if k >= 1]
    return [round(rt["distance"] / 1000, 1), round(rt["duration"] / 60), rod]


def pares_alvo(top, top_geral):
    coords = B.load_coords()
    ids = {i: (float(r.latitude), float(r.longitude)) for i, r in coords.iterrows()}
    lst = sorted(ids)
    units = [dict(id=i, la=ids[i][0], lo=ids[i][1], uf=0) for i in lst]
    alvo = [tuple(sorted(lst[int(x)] for x in k.split("-"))) for k in B.rotas_por_ibge(units)["pares"]]
    zd, frames = P.CACHE / "pessoas_2050", []
    for nome in ("rodoviaria_coletiva", "rodoviaria_particular"):
        with zipfile.ZipFile(next(zd.glob(f"*{nome.replace('_', '-')}-2050.zip"))) as z:
            d = pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(f"{nome}_2050.csv"))))
        d.columns = ["o", "d", "v"]
        frames.append(d)
    c = pd.read_csv(P.CACHE / "cargas_2050" / "cargas_2050.csv.gz")
    c = pd.DataFrame({"o": c.origem, "d": c.destino, "v": c.drop(columns=["origem", "destino"]).sum(axis=1)})
    c = c[(c.o > 1e6) & (c.d > 1e6) & (c.o != c.d)]
    bus = frames[0]
    for df, n in ((bus[bus.o // 100000 != bus.d // 100000], top), (pd.concat(frames), top_geral), (c, top_geral)):
        g = df.assign(a=df[["o", "d"]].min(axis=1), b=df[["o", "d"]].max(axis=1)).groupby(["a", "b"]).v.sum().nlargest(n)
        alvo += [(int(a), int(b)) for a, b in g.index]
    return ids, list(dict.fromkeys(p for p in alvo if p[0] in ids and p[1] in ids))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=500)
    ap.add_argument("--top-geral", type=int, default=200)
    ap.add_argument("--osrm", default="https://router.project-osrm.org")
    ap.add_argument("--delay", type=float, default=1.1)
    a = ap.parse_args()
    ids, alvo = pares_alvo(a.top, a.top_geral)
    pares = json.loads(OUT.read_text(encoding="utf-8"))["pares"] if OUT.exists() else {}
    falta = [p for p in alvo if f"{p[0]}-{p[1]}" not in pares]
    print(f"{len(alvo)} pares; {len(falta)} a consultar", flush=True)
    erros = 0
    salvar = lambda: OUT.write_text(json.dumps({"osrm": a.osrm, "pares": pares}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    for n, (x, y) in enumerate(falta, 1):
        try:
            pares[f"{x}-{y}"] = consulta(a.osrm, ids[x], ids[y])
        except Exception as e:
            erros += 1; print("  erro", x, y, str(e)[:80], flush=True); time.sleep(5)
        if n % 100 == 0:
            salvar(); print(f"  {n}/{len(falta)}", flush=True)
        time.sleep(a.delay)
    salvar()
    print(f"OK {len(pares)} pares, {erros} erros, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
