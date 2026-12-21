import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ComfyUI_RS_NAI_API_Request import balance


class BalanceTests(unittest.TestCase):
    def test_independent_allowances(self):
        result = balance.parse_balance({
            "usage": {"percent": 0, "isNegative": False, "purchasedPercent": 24},
            "trainingStepsLeft": {"fixedTrainingStepsLeft": 10000, "purchasedTrainingSteps": 11},
            "paymentProcessorData": "private",
        })
        self.assertEqual(result, dict(base=0, boost=24, included=10000, purchased=11))

    def test_unknown(self):
        for value in (None, {}, {"usage": {"percent": True, "isNegative": False}}):
            with self.assertRaises(ValueError):
                balance.parse_balance(value)
        result = balance.parse_balance({"usage": {"percent": 1, "isNegative": True, "purchasedPercent": 0}})
        self.assertEqual(result, dict(base=None, boost=0, included=None, purchased=None))

    @patch.object(balance, "get_nai_token", return_value="example")
    @patch.object(balance.requests, "get")
    def test_rejected(self, get, token):
        response = get.return_value.__enter__.return_value
        response.status_code = 401
        with self.assertRaises(ValueError):
            balance.fetch_balance()
        response.json.assert_not_called()
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
