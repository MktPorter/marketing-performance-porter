#!/usr/bin/env python3
"""Gera data.json do painel a partir das abas Base e Canais da planilha
"Base - Dashboard Performance" (saidas do get_values do Google Sheets).

Uso: python3 build_data.py base.json canais.json [ingressos.json] > data.json.new

ingressos.json e a saida do get_values da aba Ingressos (Porter Summit 2027).
Sem ele, o bloco "ingressos" do data.json atual e mantido como esta.
"""
import json, os, sys
from datetime import datetime, timezone, timedelta


def num(v):
    if v is None:
        return None
    s = str(v).strip()
    if s == "":
        return None
    s = s.replace(".", "").replace(",", ".") if ("," in s) else s
    try:
        f = float(s)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


def rows(path):
    vals = json.load(open(path))["values"]
    head = vals[0]
    out = []
    for r in vals[1:]:
        r = list(r) + [""] * (len(head) - len(r))
        out.append(dict(zip(head, r)))
    return out


def ingressos(path):
    if not path:
        atual = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
        if os.path.exists(atual):
            return json.load(open(atual)).get("ingressos", [])
        return []
    return [{
        "data": r["data"], "grupo": r["grupo"], "item": r["item"],
        "valor": num(r["valor"]), "atualizado_em": r.get("atualizado_em", ""),
    } for r in rows(path) if r["data"]]


def main(base_path, canais_path, ingressos_path=None):
    base = []
    for r in rows(base_path):
        base.append({
            "ano": int(r["ano"]), "mes": int(r["mes"]),
            "frente": r["frente"], "metrica": r["metrica"],
            "meta": num(r["meta"]), "real": num(r["resultado"]),
            "fonte": r.get("fonte", ""), "atualizado_em": r.get("atualizado_em", ""),
        })
    canais = []
    for r in rows(canais_path):
        canais.append({
            "ano": int(r["ano"]), "mes": int(r["mes"]), "canal": r["canal"],
            "sessoes": num(r["sessoes"]) or 0, "views": num(r["views"]) or 0,
            "atualizado_em": r.get("atualizado_em", ""),
        })
    brt = timezone(timedelta(hours=-3))
    data = {
        "gerado_em": datetime.now(brt).strftime("%Y-%m-%d %H:%M"),
        "base": base, "canais": canais,
        "ingressos": ingressos(ingressos_path),
    }
    json.dump(data, sys.stdout, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main(*sys.argv[1:4])
