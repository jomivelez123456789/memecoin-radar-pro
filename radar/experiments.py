"""Predeclared prospective paper exit comparisons, never substitutes the main book."""
from .telegram import stamp

VERSION = "exit-protection-v1"


def initialize(p):
    p["exit_trials"] = {"version": VERSION, "peak_return": None,
                       "breakeven": {}, "trailing": {}}


def observe(p, price, rules, now, base_reason):
    trial = p.get("exit_trials")
    if not trial or trial.get("version") != VERSION:
        return
    from .paper import proceeds
    net = proceeds(p, price, rules)
    if net is None:
        return
    change = (net / p["budget"] - 1) * 100
    trial["peak_return"] = max(change, trial["peak_return"]) if trial["peak_return"] is not None else change
    peak = trial["peak_return"]
    for name in ("breakeven", "trailing"):
        result = trial[name]
        if result.get("closed_at") is not None:
            continue
        extra = ("proteção do equilíbrio após +5% líquidos" if name == "breakeven" and peak >= 5 and change <= 0 else
                 "recuo de 8 pontos após +10% líquidos" if name == "trailing" and peak >= 10 and change <= peak - 8 else None)
        if base_reason or extra:
            result.update(closed_at=now, pnl=round(net-p["budget"], 2), reason=base_reason or extra,
                          exit_quote_eur=price)


def view(data, now):
    from .paper import eur
    enrolled = [p for p in data.get("paper", {}).get("trades", []) if p.get("exit_trials", {}).get("version") == VERSION]
    paired = [p for p in enrolled if p.get("closed_at") is not None and all(
        p["exit_trials"][n].get("closed_at") is not None for n in ("breakeven", "trailing"))]
    lines = ["🧪 <b>COMPARAÇÃO DE SAÍDAS — SALDO FICTÍCIO</b>", f"🕒 {stamp(now)} · {VERSION}",
             "Mesmas entradas, montantes e custos. Só entram posições criadas após ativar esta experiência; não reutilizo o passado.",
             "1️⃣ Referência: saída normal do teste.",
             "2️⃣ Equilíbrio: após observar +5% líquidos, sair se voltar a 0% ou menos.",
             "3️⃣ Proteção de ganhos: após +10% líquidos, sair se recuar 8 pontos percentuais do máximo observado.",
             "As alternativas mantêm também os limites, riscos e prazo da referência. Não alteram o saldo principal nem enviam ordens.",
             f"📚 {len(enrolled)} entradas incluídas · {len(paired)} comparações completas."]
    if paired:
        base = sum(p["pnl"] for p in paired)
        lines.append(f"Referência, apenas nas mesmas entradas completas: {eur(base)}.")
        lines.append(f"Intervalos de cotação >15min assinalados em {sum(bool(p.get('monitoring_gap')) for p in paired)} destas entradas.")
        for name, label in (("breakeven", "Equilíbrio"), ("trailing", "Proteção de ganhos")):
            total = sum(p["exit_trials"][name]["pnl"] for p in paired)
            wins = sum(p["exit_trials"][name]["pnl"] > 0 for p in paired)
            lines.append(f"• {label}: {eur(total)}; diferença {eur(total-base)}; {wins}/{len(paired)} com ganho.")
    if len(paired) < 30:
        lines.append("⏳ Menos de 30 comparações completas: ainda não há base suficiente para escolher uma saída. 30 também não prova lucro futuro.")
    lines.append("⚠️ Uso o próximo preço efetivamente observado, com custos; nunca o limite ideal. Saltos e falhas podem causar perdas. Não é uma simulação de carteiras reinvestidas: uma saída antecipada não cria entradas substitutas. Nenhuma alternativa é ativada automaticamente. /experiencias")
    return "\n".join(lines)
