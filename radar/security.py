"""Bounded public risk checks. Missing fields are unknown, never a safety verdict."""
import html
from .http import ApiError
from .model import identity, number
from .telegram import stamp

EVM = {"is_honeypot": "restrição de venda/honeypot", "cannot_sell_all": "não permite vender tudo",
       "cannot_buy": "restrição de compra", "transfer_pausable": "transferências podem ser pausadas",
       "owner_change_balance": "administrador pode alterar saldos"}
SOL = {"freezable": "poder de congelar transferências", "closable": "poder de fechar o programa",
       "mintable": "poder de emitir tokens", "balance_mutable_authority": "poder de alterar saldos"}


def goplus(payload, chain, address):
    if not isinstance(payload, dict) or str(payload.get("code")) != "1":
        raise ValueError("Resposta não confirmada")
    result = payload.get("result")
    key = identity(chain, address).split(":", 1)[1]
    if not isinstance(result, dict):
        raise ValueError("Contrato não confirmado")
    # EVM keys are case-insensitive; Solana keys must retain their exact case.
    matches = [v for k, v in result.items() if isinstance(k, str) and
               (k if chain == "solana" else k.lower()) == key]
    if len(matches) != 1 or not isinstance(matches[0], dict) or not matches[0]:
        raise ValueError("Contrato sem relatório")
    token = matches[0]; flags = []; known = 0
    for field, label in (SOL if chain == "solana" else EVM).items():
        value = token.get(field)
        if chain == "solana":
            value = value.get("status") if isinstance(value, dict) else None
        if value in ("0", "1"):
            known += 1
            if value == "1":
                flags.append(label)
    if chain == "solana":
        value = token.get("non_transferable")
        if value in ("0", "1"):
            known += 1
            if value == "1": flags.append("token não transferível")
        fee = token.get("transfer_fee", {})
        fee = fee if isinstance(fee, dict) else {}
        for field in ("current_fee_rate", "scheduled_fee_rate"):
            item = fee.get(field)
            rate = number(item.get("fee_rate")) if isinstance(item, dict) else None
            if rate is not None and rate > 0:
                flags.append("taxa de transferência fora do modelo de custos")
                break
    else:
        for field in ("buy_tax", "sell_tax"):
            rate = number(token.get(field))
            if rate is not None and 0 <= rate <= 1:
                known += 1
                if rate > 0: flags.append("taxa do token fora do modelo de custos")
    if not known:
        raise ValueError("Campos de risco ausentes")
    return {"source": "GoPlus", "status": "relatório parcial recebido", "known_fields": known,
            "flags": list(dict.fromkeys(flags))}


def rugcheck(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("risks"), list):
        raise ValueError("Relatório inválido")
    if number(payload.get("score")) is None:
        raise ValueError("Pontuação ausente")
    flags = []
    warnings = 0
    for risk in payload["risks"][:50]:
        if not isinstance(risk, dict):
            raise ValueError("Risco inválido")
        if risk.get("level") == "danger":
            flags.append("RugCheck assinalou risco elevado: " + str(risk.get("name", "sem nome"))[:80])
        else:
            warnings += 1
    return {"source": "RugCheck", "status": "resumo recebido", "flags": flags,
            "warnings": warnings}


def inspect(data, http, snapshot, now, budget):
    chain, address = snapshot["chain"], snapshot["address"]
    key = identity(chain, address)
    cache = data.setdefault("security", {})
    old = cache.get(key)
    if old and 0 <= now - old["at"] < (3600 if old.get("complete") else 900):
        return old
    if not budget[0]:
        if old and old.get("flags"):
            return {**old, "deferred": True}
        return {"at": now, "flags": [], "received": False, "reports": [], "deferred": True}
    reports = []
    def request(url, source, parser):
        if not budget[0]:
            previous = next((r for r in (old or {}).get("reports", []) if r["source"] == source), {})
            deferred = {"source": source, "status": "adiado pelo limite de consultas", "flags": list(previous.get("flags", []))}
            if deferred["flags"]:
                deferred["previous_risk_at"] = previous.get("previous_risk_at", old["at"])
            reports.append(deferred)
            return
        budget[0] -= 1
        try:
            reports.append(parser(http.json(url, retry=False)))
        except (ApiError, ValueError, TypeError, KeyError):
            previous = next((r for r in (old or {}).get("reports", []) if r["source"] == source), {})
            failed = {"source": source, "status": "indisponível ou resposta não validada",
                      "flags": list(previous.get("flags", []))}
            if failed["flags"]:
                failed["previous_risk_at"] = previous.get("previous_risk_at", old["at"])
            reports.append(failed)
    url = ("https://api.gopluslabs.io/api/v1/solana/token_security?contract_addresses=" + address
           if chain == "solana" else "https://api.gopluslabs.io/api/v1/token_security/" +
           ("1" if chain == "ethereum" else "8453") + "?contract_addresses=" + address)
    request(url, "GoPlus", lambda p: goplus(p, chain, address))
    if chain == "solana":
        request("https://api.rugcheck.xyz/v1/tokens/" + address + "/report/summary", "RugCheck", rugcheck)
    item = {"at": now, "reports": reports, "flags": list(dict.fromkeys(f for r in reports for f in r["flags"])),
            "received": any("known_fields" in r or "warnings" in r for r in reports),
            "complete": all("known_fields" in r or "warnings" in r for r in reports)}
    previous_dates = [r["previous_risk_at"] for r in reports if r.get("previous_risk_at")]
    if previous_dates:
        item["previous_risk_at"] = min(previous_dates)
    cache[key] = item
    for stale in sorted(cache, key=lambda k: cache[k]["at"])[:-200]:
        del cache[stale]
    return item


def view(data, now):
    cache = data.get("security", {})
    recent = [(k, v) for k, v in cache.items() if 0 <= now - v["at"] <= 3600]
    received = sum(v.get("received", False) for _, v in recent)
    flagged = sum(bool(v["flags"]) for _, v in recent)
    lines = ["🛡️ <b>VERIFICAÇÕES PÚBLICAS DE RISCO</b>", f"🕒 {stamp(now)}",
             f"Última hora: {len(recent)} contratos consultados; {received} com dados parciais; {flagged} com riscos assinalados.",
             "GoPlus: Ethereum, Base e Solana. RugCheck: resumo Solana. Sem conta, chave ou pagamento.",
             "Só consulto candidatos que passaram os filtros de mercado; máximo 6 pedidos por execução. Cache de 1h; falhas voltam a tentar após 15min.",
             "🚫 Riscos explícitos impedem novas calls. Falta de dados fica como desconhecido e não aumenta o score."]
    for key, item in sorted(recent, key=lambda kv: kv[1]["at"], reverse=True)[:3]:
        name = data.get("snapshots", {}).get(key, {}).get("name", key)
        lines.append("\n• " + html.escape(name[:80]) + " · " + stamp(item["at"]))
        lines.extend(html.escape(r["source"] + ": " + r["status"]) for r in item["reports"])
        lines.append(html.escape(("; ".join(item["flags"])[:240] + ("…" if len("; ".join(item["flags"])) > 240 else ""))
                                if item["flags"] else "Sem alertas nos campos recebidos; restantes riscos desconhecidos."))
        if item.get("previous_risk_at"):
            lines.append("⚠️ Riscos conservados da consulta de " + stamp(item["previous_risk_at"]) + "; atualização falhou.")
    lines.append('\n<a href="https://docs.gopluslabs.io/reference/response-details">GoPlus</a> · '
                 '<a href="https://api.rugcheck.xyz/swagger/index.html">RugCheck</a>\n'
                 "Relatórios de terceiros podem falhar ou estar desatualizados. Não são auditorias, nem testes da tua ordem; não garantem venda ou lucro. /seguranca")
    return "\n".join(lines)
