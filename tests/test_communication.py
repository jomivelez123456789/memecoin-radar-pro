import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from radar.app import run, communicate
from radar.http import ApiError
from radar.state import State
from test_radar import FakeMarket, NOW, sample


class CommunicationTests(unittest.TestCase):
    def run_with_failure(self, outgoing):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'state.json'
            st = State(path); st.data['health']['commands_version'] = 6
            if outgoing: st.data['outbox'] = [{'text': 'pending'}]
            st.save()
            bot = Mock()
            error = ApiError('private body must not persist', host='api.telegram.org', status=503)
            if outgoing: bot.send.side_effect = error
            def incoming(*args):
                if not outgoing: raise error
            with patch('radar.app.Telegram', return_value=bot), \
                 patch('radar.app.Market', return_value=FakeMarket()), \
                 patch('radar.app.consume', side_effect=incoming), \
                 patch('radar.app.time.time', return_value=NOW), \
                 patch('radar.fx.refresh'), patch('radar.news.refresh'), \
                 patch('radar.news.correlate', return_value=[]), \
                 patch('radar.research.refresh'), patch('radar.social.refresh'), \
                 patch('radar.security.inspect', return_value={'flags': [], 'received': False}), \
                 contextlib.redirect_stdout(io.StringIO()):
                run(path)
            restored = State(path).data
            self.assertIn(sample()['key'], restored['snapshots'])
            self.assertEqual(restored['health']['last_market_success'], NOW)
            self.assertEqual(restored['health']['telegram_status'], 'degradado')
            self.assertEqual(restored['health']['status'], 'degradado')
            self.assertNotIn('private body', str(restored))
            if outgoing:
                self.assertEqual(bot.send.call_count, 1)
                self.assertEqual(restored['outbox'][0]['text'], 'pending')

    def test_outgoing_failure_keeps_queue_and_market_runs_without_immediate_resend(self):
        self.run_with_failure(True)

    def test_incoming_failure_does_not_stop_market_scan(self):
        self.run_with_failure(False)

    def test_persistence_failure_is_not_swallowed_as_telegram_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            st = State(Path(tmp)/'state.json')
            def failure(): raise ApiError('cloud unavailable', host='api.github.com', status=500)
            with self.assertRaises(ApiError): communicate(st, failure, 'envio')
            self.assertNotIn('telegram_status', st.data['health'])
