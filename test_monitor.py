from unittest.mock import patch
from services.monitor import run_monitoring_cycle

def test_run_monitoring_cycle():
    with (
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save,
        patch("services.monitor.recover_stuck_notifications") as mock_recover,
        patch("services.monitor.send_pending_notifications") as mock_send,
      ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]
        mock_seen.return_value = set()
        mock_binance.return_value = [
            {"adv": {"advNo": "TEST_AD_001"}}
        ]
        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]
        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_called_once_with(
            123456,
            "TEST_AD_001",
            "Тестовое уведомление",
            "BTC",
            "BUY",
        )

        mock_save.assert_called_once_with(
            "TEST_AD_001",
            "BTC",
            "BUY",
        )
        mock_binance.assert_called_once_with({
            "page": 1,
            "rows": 10,
            "payTypes": [],
            "asset": "BTC",
            "fiat": "CNY",
            "tradeType": "BUY",})
        mock_seen.assert_called_once_with("BTC", "BUY")
def test_invalid_binance_item():
    with (
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,

    ):
        # Здесь будут настройки Mock и запуск теста
        mock_sleep.side_effect = KeyboardInterrupt
        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]
        mock_binance.return_value = [
            "неправильные данные"
        ]
        mock_seen.return_value = set()
        mock_add.assert_not_called()
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()

def test_invalid_adv_type():
    with (patch("services.monitor.time.sleep") as mock_sleep,
          patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
          patch("services.monitor.get_binance_ads") as mock_binance,
          patch("services.monitor.get_seen_ads") as mock_seen,
          patch("services.monitor.add_notification") as mock_add,):
        mock_sleep.side_effect = KeyboardInterrupt
        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]
        mock_binance.return_value = [
            {"adv": "неправильные данные"}
        ]
        mock_sleep.side_effect = KeyboardInterrupt
        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]
        mock_seen.return_value = set()
        mock_binance.return_value = [
            {"adv": "неправильные данные"}
        ]
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()

def test_missing_adv_no():
    with(
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save, ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_seen.return_value = set()

        mock_binance.return_value = [
            {"adv": {}}
        ]

        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()

def test_empty_adv_no():
    with(
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save, ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_seen.return_value = set()

        mock_binance.return_value = [
            {"adv": {"advNo": ""}}
        ]

        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()
def test_whitespace_adv_no():
    with(
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save, ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_seen.return_value = set()

        mock_binance.return_value = [
            {"adv": {"advNo": "   "}}
        ]

        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()
def test_invalid_adv_no_type():
    with(
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save, ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_seen.return_value = set()

        mock_binance.return_value = [
            {"adv": {"advNo": 12345}}
        ]

        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_not_called()
        mock_binance.assert_called_once()
def test_skip_invalid_and_process_valid():
    with(
        patch("services.monitor.time.sleep") as mock_sleep,
        patch("services.monitor.get_active_subscriptions") as mock_subscriptions,
        patch("services.monitor.get_binance_ads") as mock_binance,
        patch("services.monitor.get_seen_ads") as mock_seen,
        patch("services.monitor.add_notification") as mock_add,
        patch("services.monitor.get_subscriptions_by_trade") as mock_subscribers,
        patch("services.monitor.format_trade_message") as mock_format,
        patch("services.monitor.save_seen_ad") as mock_save, ):
        mock_sleep.side_effect = KeyboardInterrupt

        mock_subscriptions.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_seen.return_value = set()

        mock_binance.return_value = [
    {"adv": {}},
    {"adv": {"advNo": "TEST_AD_002"}},
    {"adv": {"advNo": "TEST_AD_003"}}
]

        mock_subscribers.return_value = [
            (1, 123456, "BTC", "BUY", 1)
        ]

        mock_format.return_value = "Тестовое уведомление"
        mock_save.return_value = True
        try:
            run_monitoring_cycle(bot=None)
        except KeyboardInterrupt:
            pass
        mock_add.assert_any_call(
            123456,
            "TEST_AD_002",
            "Тестовое уведомление",
            "BTC",
            "BUY"
        )

        mock_add.assert_any_call(
            123456,
            "TEST_AD_003",
            "Тестовое уведомление",
            "BTC",
            "BUY"
        )

        assert mock_add.call_count == 2
        mock_save.assert_any_call(
            "TEST_AD_002",
            "BTC",
            "BUY"
        )

        mock_save.assert_any_call(
            "TEST_AD_003",
            "BTC",
            "BUY"
        )

        assert mock_save.call_count == 2






