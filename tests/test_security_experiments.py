import copy
import unittest
from radar import security, experiments, paper
from radar.http import ApiError
from radar.app import load_config, scan
from radar.state import State
from test_radar import sample, EVM, SOL, NOW, FakeMarket
import tempfile
from pathlib import Path


class SecurityTests(unittest.TestCase):
    def test_exact_contract_unknown_is_not_safe_and_known_risks(self):
        good = {"code": 1, "result": {EVM: {"is_honeypot": "0", "sell_tax": "0"}}}
        self.assertFalse(security.goplus(good, "base", EVM)["flags"])
        for value in ({}, {"is_honeypot": ""}, {"is_honeypot": "false"}):
            with self.assertRaises(ValueError):
                security.goplus({"code": 1, "result": {EVM: value}}, "base", EVM)
        with self.assertRaises(ValueError):
            security.goplus({"code": 1, "result": {"0x"+"1"*40: {"is_honeypot": "0"}}}, "base", EVM)
        bad = {"code": 1, "result": {EVM: {"is_honeypot": "1", "sell_tax": "0.01"}}}
        self.assertEqual(len(security.goplus(bad, "ethereum", EVM)["flags"]), 2)

    def test_solana_flags_and_basis_point_tax(self):
        token = {"freezable": {"status": "1"}, "mintable": {"status": "0"},
                 "transfer_fee": {"current_fee_rate": {"fee_rate": 200}}}
        r = security.goplus({"code": "1", "result": {SOL: token}}, "solana", SOL)
        self.assertEqual(len(r["flags"]), 2)
        r = security.rugcheck({"risks": [{"name": "<danger>", "level": "danger"}], "score": 100})
        self.assertTrue(r["flags"])
        with self.assertRaises(ValueError): security.rugcheck({"risks": []})

    def test_long_provider_risks_do_not_overflow_report(self):
        d = {"security": {"base:" + str(i): {"at": NOW, "received": True,
              "flags": ["x"*120]*50, "reports": [{"source": "GoPlus", "status": "partial"}]} for i in range(3)}}
        self.assertLess(len(security.view(d, NOW)), 4000)

    def test_budget_cache_failure_no_stale_clear_and_sanitized_errors(self):
        s = {**sample(), "chain": "base", "address": EVM, "key": "base:" + EVM}
        class HTTP:
            fail = False
            calls = 0
            def json(self, url, **kwargs):
                self.calls += 1
                if self.fail: raise ApiError("private error URL")
                return {"code": 1, "result": {EVM: {"is_honeypot": "1"}}}
        d = {}; h = HTTP(); b = [1]
        self.assertTrue(security.inspect(d, h, s, NOW, b)["flags"])
        self.assertEqual(b, [0])
        security.inspect(d, h, s, NOW+100, b)
        self.assertEqual(h.calls, 1)
        h.fail = True
        item = security.inspect(d, h, s, NOW+3601, [1])
        self.assertFalse(item["received"])
        self.assertTrue(item["flags"])
        self.assertEqual(item["previous_risk_at"], NOW)
        self.assertNotIn("private error", str(d))
        self.assertIn("atualização falhou", security.view(d, NOW+3601))
        self.assertTrue(security.inspect(d, h, s, NOW+8000, [0])["flags"])

    def test_partial_provider_failure_preserves_its_known_risk(self):
        class HTTP:
            fail = False
            def json(self, url, **kwargs):
                if 'rugcheck' in url:
                    if self.fail: raise ApiError('offline')
                    return {"score": 100, "risks": [{"level": "danger", "name": "Risk"}]}
                return {"code": 1, "result": {SOL: {"freezable": {"status": "0"}}}}
        d = {}; h = HTTP(); s = sample()
        self.assertTrue(security.inspect(d, h, s, NOW, [2])["flags"])
        h.fail = True
        fresh = security.inspect(d, h, s, NOW+3601, [2])
        self.assertTrue(fresh['received'])
        self.assertFalse(fresh['complete'])
        self.assertTrue(fresh['flags'])
        self.assertEqual(fresh['previous_risk_at'], NOW)
        delayed = security.inspect(d, h, s, NOW+8000, [1])
        self.assertTrue(delayed['flags'])
        self.assertEqual(delayed['previous_risk_at'], NOW)

    def test_known_contract_risk_blocks_entry_even_on_second_observation(self):
        class HTTP:
            def json(self, url, **kwargs):
                return {"code": 1, "result": {SOL: {"freezable": {"status": "1"}}}}
            def text(self, url): raise ApiError("offline")
        # Isolate only the external risk check; news/FX are not part of this test.
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            st = State(Path(tmp)/"state.json")
            with patch('radar.news.refresh'), patch('radar.news.correlate', return_value=[]), \
                 patch('radar.research.refresh'), patch('radar.social.refresh'):
                scan(st, load_config(), FakeMarket(), NOW, news_http=HTTP())
                scan(st, load_config(), FakeMarket(), NOW+300, news_http=HTTP())
            self.assertFalse(st.data["signaled"])
            self.assertFalse(st.data.get("entry_memory", {}))


class ExitExperimentTests(unittest.TestCase):
    def setup_book(self):
        s = sample(); s["price"] = 1
        d = {"snapshots": {}, "fx": {"usd_per_eur": 1, "date_at": NOW//86400*86400}}
        paper.start(d, NOW)
        def tick(price, at, call=False):
            q = {**s, "price": price, "observed_at": at}
            d["snapshots"][s["key"]] = q
            return paper.step(d, {s["key"]: q}, {s["key"]: {"risk": []}}, [s["key"]] if call else [], at)
        tick(1, NOW, True)
        return d, tick, d["paper"]["trades"][0]

    def test_breakeven_does_not_change_main_cash_or_fake_ideal_fill(self):
        d, tick, p = self.setup_book()
        tick(1.11, NOW+300)
        tick(1.02, NOW+600)
        trial = p["exit_trials"]["breakeven"]
        self.assertLess(trial["pnl"], 0)
        self.assertEqual(trial["exit_quote_eur"], 1.02)
        self.assertIsNone(p["closed_at"])
        self.assertEqual(d["paper"]["cash"], 900)
        self.assertIn("0 comparações completas", experiments.view(d, NOW+600))
        tick(.85, NOW+900)
        self.assertIn("1 comparações completas", experiments.view(d, NOW+900))

    def test_trailing_peak_after_costs_and_frozen_outcome(self):
        d, tick, p = self.setup_book()
        tick(1.18, NOW+300)
        tick(1.08, NOW+600)
        result = copy.deepcopy(p["exit_trials"]["trailing"])
        self.assertIn("recuo", result["reason"])
        tick(1.3, NOW+900)
        self.assertEqual(p["exit_trials"]["trailing"], result)
        self.assertGreater(p["pnl"], result["pnl"])

    def test_no_retroactive_trials_and_no_missing_quote_fill(self):
        d, tick, p = self.setup_book()
        tick(None, NOW+300)
        self.assertEqual(p["exit_trials"]["breakeven"], {})
        p.pop("exit_trials")
        tick(1.3, NOW+600)
        self.assertNotIn("exit_trials", p)
        self.assertIn("0 entradas incluídas", experiments.view(d, NOW+600))
