#!/usr/bin/env python3
"""Calcula os ingressos do Porter Summit 2027 para a aba "Ingressos" da planilha
"Base - Dashboard Performance".

Uso: python3 ingressos.py embaixadores.json franqueados.json flags.json log.json ingressos.json [AAAA-MM-DD]

Cada arquivo e a saida do get_values do Google Sheets:
  embaixadores / franqueados / flags: planilha "VENDA INGRESSOS 2027", A1:H1000 de cada aba
  log: aba "Blueticket_log" da planilha Base, A1:C2000 (pedidos enviados pelo webhook)
  ingressos: aba "Ingressos" da planilha Base, A1:F1000 (como esta agora)

Saida (JSON): {"range", "values", "resumo", "alertas"}. Gravar "values" em "range" com update_values.
As linhas 2 a 8 da aba (foto de 23/12) nao mudam.

Regras (Thais, 29/12/2026):
- Pedido faturado por fora aparece como cortesia na Blueticket, mas e PAGO. Nao soma de novo.
- Venda no evento = tudo o que saiu de 12 a 14/11/2026, na bilheteria ou no site.
- Mega Power = tipo com "MEGA"; o resto e Passaporte.
- Pedido do webhook: so conta situacao "A" (aprovado) com valor. O envio nao traz a data da compra: vale o dia em que chegou.
- Pedido sem valor na Blueticket e boleto emitido por fora (ja contado pela VENDA INGRESSOS) ou cortesia: nao soma, so avisa.
"""
import json, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

# Vendas pela plataforma lidas no painel da Blueticket em 29/12/2026 (319 ingressos, R$ 155.467).
# Pedidos novos chegam pelo webhook, na aba Blueticket_log. Os de numero ate ULTIMO_PEDIDO ja estao aqui dentro.
ULTIMO_PEDIDO = 288
PLATAFORMA = {
    "evento": (315, 154111), "site": (4, 1356), "Mega Power": 82, "Passaporte": 237,
    "dia": {"2026-11-12": 1, "2026-11-13": 101, "2026-11-14": 213, "2026-11-17": 1, "2026-11-18": 3},
}
PRIMEIRA_LINHA = 9
ABAS = ("Embaixadores", "Franqueados", "Flags")


def linhas(path):
    return json.load(open(path)).get("values", [])


def dinheiro(s):
    s = re.sub(r"[^\d,.-]", "", str(s or ""))
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s) if s else None


def boletos(path, aba, alertas):
    vals = linhas(path)
    cab = [str(c).strip().upper() for c in vals[0]]
    col = lambda ini: next(i for i, c in enumerate(cab) if c.startswith(ini))
    cp, cd, ct, cq, cv = col("Nº DO PEDIDO"), col("DATA"), col("TIPO"), col("NÚMERO"), col("VALOR")
    out = []
    for n, r in enumerate(vals[1:], 2):
        r = [str(c).strip() for c in r] + [""] * (len(cab) - len(r))
        if not any(r):
            continue
        quem = f"{aba}, linha {n} ({r[cp] or 'sem pedido'})"
        try:
            q = int(float(r[cq].replace(",", ".")))
        except ValueError:
            alertas.append(f"{quem}: sem quantidade, ficou fora da conta")
            continue
        try:
            dia = datetime.strptime(r[cd], "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError:
            dia = None
            alertas.append(f"{quem}: data invalida ou vazia, ficou fora da conta")
        v = dinheiro(r[cv])
        if v is None:
            v = 0.0
            alertas.append(f"{quem}: sem valor, conta o ingresso e nao a receita")
        if dia:
            out.append((dia, "Mega Power" if "MEGA" in r[ct].upper() else "Passaporte", q, v))
    return out


def webhook(path, alertas):
    """Vendas novas da plataforma. Se o pedido vier mais de uma vez, vale o ultimo envio."""
    pedidos, vistos = {}, {}
    for n, r in enumerate(linhas(path)[1:], 2):
        if len(r) < 3 or "TESTE" in r[2].upper():
            continue
        try:
            d = json.loads(r[2])
            if d.get("type") != "order":
                continue
            o = d["order"]
            pid, sit, valor = int(o["id"]), str(o["status"]), float(o["amount"])
            tipos = ["Mega Power" if "MEGA" in t["product_name"].upper() else "Passaporte" for t in d["tickets"]]
        except (ValueError, KeyError, TypeError) as e:
            alertas.append(f"Blueticket_log, linha {n}: pedido em formato diferente, ficou fora da conta ({type(e).__name__})")
            continue
        vistos.setdefault(pid, r[0][:10])
        pedidos[pid] = (sit, valor, tipos)
    vendas, zerados = [], []
    for pid, (sit, valor, tipos) in sorted(pedidos.items()):
        if pid <= ULTIMO_PEDIDO:
            if sit != "A":
                alertas.append(f"pedido {pid} da Blueticket, ja contado, mudou para a situacao {sit}: conferir se foi cancelado")
        elif sit != "A":
            continue
        elif valor > 0:
            vendas.append((vistos[pid], Counter(tipos), valor))
        else:
            zerados.append((pid, len(tipos)))
    if zerados:
        alertas.append(f"{sum(q for _, q in zerados)} ingresso(s) sem valor emitidos na Blueticket depois de 29/12 (pedidos "
                       f"{', '.join(str(p) for p, _ in zerados)}): conferir se estao na VENDA INGRESSOS 2027. Cortesia de verdade nao entra na conta")
    return vendas


def main(emb, fra, fla, log, atual, hoje=None):
    alertas = []
    agora = datetime.now(timezone(timedelta(hours=-3)))
    hoje = hoje or agora.strftime("%Y-%m-%d")
    carimbo = agora.strftime("%Y-%m-%d %H:%M")
    vendas = {a: boletos(p, a, alertas) for a, p in zip(ABAS, (emb, fra, fla))}
    qtd = {a: sum(x[2] for x in l) for a, l in vendas.items()}
    rec = {a: sum(x[3] for x in l) for a, l in vendas.items()}
    tipo = Counter({t: PLATAFORMA[t] for t in ("Passaporte", "Mega Power")})
    dia = Counter(PLATAFORMA["dia"])
    for l in vendas.values():
        for d, t, q, _ in l:
            tipo[t] += q
            dia[d] += q

    antes = [dict(zip(("data", "grupo", "item", "valor"), r)) for r in linhas(atual)[1:] if len(r) >= 4]
    fotos = [r for r in antes if r["grupo"] == "canal"]
    ultima = max(r["data"] for r in fotos)
    total_antes = sum(int(float(r["valor"])) for r in fotos if r["data"] == ultima)
    meta = [r["valor"] for r in antes if r["grupo"] == "meta" and r["data"] == ultima]

    qe, ve = PLATAFORMA["evento"]
    qs, vs = PLATAFORMA["site"]
    novas = webhook(log, alertas)
    for d, tipos, valor in novas:
        tipo.update(tipos)
        dia[d] += sum(tipos.values())
        qs += sum(tipos.values())
        vs += valor
    data = hoje
    fora = sum(qtd.values())
    total = qe + qs + fora
    BT = "Blueticket (painel em 29/12/2026 + webhook)"
    V = "VENDA INGRESSOS 2027, aba "
    ev, st = "Venda no evento (12 a 14/11)", "Site da Blueticket, em outras datas"
    num = lambda x: int(x) if float(x).is_integer() else round(x, 2)
    r = [(data, "canal", ev, qe, BT), (data, "canal", st, qs, BT)]
    ordem = ("Embaixadores", "Flags", "Franqueados")
    r += [(data, "canal", a, qtd[a], V + a.upper()) for a in ordem]
    r += [(data, "tipo", t, tipo[t], "Blueticket + VENDA INGRESSOS 2027") for t in ("Passaporte", "Mega Power")]
    r += [(data, "meta", "Participantes", num(float(meta[0])), "Meta de participantes no total; pagantes a definir")] if meta else []
    r += [(data, "composicao", "Pagos na plataforma", qe + qs, BT), (data, "composicao", "Faturados por fora", fora, "VENDA INGRESSOS 2027"),
          (data, "composicao", "Gratuitos", 0, "Blueticket: nenhuma cortesia fora dos produtos Boleto em 29/12/2026")]
    r += [(data, "receita", "Blueticket: " + ev, num(ve), BT + ", valor bruto"), (data, "receita", "Blueticket: " + st, num(vs), BT + ", valor bruto")]
    r += [(data, "receita", "Boletos: " + a, num(rec[a]), V + a.upper() + ", coluna VALOR") for a in ordem]
    r += [(d, "dia", "2027", dia[d], "Blueticket + VENDA INGRESSOS 2027") for d in sorted(dia)]

    soma = lambda g: sum(x[3] for x in r if x[1] == g)
    for g in ("canal", "tipo", "composicao", "dia"):
        assert soma(g) == total, f"a soma de {g} ({soma(g)}) nao bate com o total ({total}): nao gravar"
    if total < total_antes:
        alertas.append(f"o total caiu de {total_antes} para {total}: conferir a planilha antes de publicar")

    # Limpa sobras se a tabela nova for menor que a que estava la
    sobra = max(0, len(linhas(atual)) - (PRIMEIRA_LINHA - 1) - len(r))
    values = [["'" + a, b, ("'" + c if c == "2027" else c), d, e, "'" + carimbo] for a, b, c, d, e in r] + [[""] * 6] * sobra
    print(json.dumps({
        "range": f"Ingressos!A{PRIMEIRA_LINHA}:F{PRIMEIRA_LINHA - 1 + len(values)}", "values": values,
        "resumo": f"{total} ingressos (antes {total_antes}); {len(novas)} pedido(s) novo(s) pelo webhook; por fora {fora}; receita R$ {num(ve + vs + sum(rec.values()))}; foto de {data}",
        "alertas": alertas}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:7])
