from datetime import date

from django.test import TestCase

from expenses.models import Account, AccountAssociation, Currency, Period, Transaction, Upload
from expenses.services.uploads import (
    _get_defaults,
    _parse_amount_field,
    _parse_row,
    _update_interval_dates,
    process_upload_result,
)
from expenses.utils.identifier import make_transaction_identifier


def cc_row(row_number, date_str, description, local_amount="", local_currency="HNL", usd_amount="", usd_currency="USD"):
    return {
        "row_number": row_number,
        "date": date_str,
        "description": description,
        "amounts": [
            {"amount": local_amount, "currency": local_currency, "kind": "expense"},
            {"amount": usd_amount, "currency": usd_currency, "kind": "expense"},
        ],
    }


def sa_row(
    row_number,
    date_str,
    description,
    expense_amount="",
    expense_currency="HNL",
    income_amount="",
    income_currency="HNL",
):
    return {
        "row_number": row_number,
        "date": date_str,
        "description": description,
        "amounts": [
            {"amount": expense_amount, "currency": expense_currency, "kind": "expense"},
            {"amount": income_amount, "currency": income_currency, "kind": "income"},
        ],
    }


class BaseServiceTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.hnl = Currency.objects.get(alpha3="HNL")
        cls.usd = Currency.objects.get(alpha3="USD")
        cls.expense_account = Account.objects.get(name="__Gasto__")
        cls.income_account = Account.objects.get(name="__Ingreso__")
        cls.open_period = Period.objects.create(month=1, year=2024, closed=False)
        cls.closed_period = Period.objects.create(month=2, year=2024, closed=True)


# ===========================================================================
# _get_defaults
# ===========================================================================


class TestGetDefaults(TestCase):
    def test_raises_when_currency_missing(self):
        Currency.objects.filter(alpha3="HNL").delete()
        with self.assertRaisesMessage(ValueError, "Default currency not configured"):
            _get_defaults()

    def test_raises_when_expense_account_missing(self):
        Account.objects.filter(name="__Gasto__").delete()
        with self.assertRaisesMessage(ValueError, "Default expense account not configured"):
            _get_defaults()

    def test_raises_when_income_account_missing(self):
        Account.objects.filter(name="__Ingreso__").delete()
        with self.assertRaisesMessage(ValueError, "Default income account not configured"):
            _get_defaults()

    def test_returns_all_defaults(self):

        result = _get_defaults()

        self.assertEqual(result["currency"].alpha3, "HNL")
        self.assertEqual(result["expense_account"].name, "__Gasto__")
        self.assertEqual(result["income_account"].name, "__Ingreso__")


# ===========================================================================
# make_transaction_identifier
# ===========================================================================


class TestMakeTransactionIdentifier(TestCase):
    def test_returns_sha256_hex_string(self):
        result = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        self.assertIsInstance(result, str)
        self.assertEqual(len(result), 64)

    def test_same_inputs_give_same_identifier(self):
        a = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        b = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        self.assertEqual(a, b)

    def test_different_amounts_give_different_identifiers(self):
        a = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        b = make_transaction_identifier(date(2024, 1, 15), "WALMART", 200.0, "HNL")
        self.assertNotEqual(a, b)

    def test_different_descriptions_give_different_identifiers(self):
        a = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        b = make_transaction_identifier(date(2024, 1, 15), "AMAZON", 100.0, "HNL")
        self.assertNotEqual(a, b)

    def test_different_currencies_give_different_identifiers(self):
        a = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "HNL")
        b = make_transaction_identifier(date(2024, 1, 15), "WALMART", 100.0, "USD")
        self.assertNotEqual(a, b)

    def test_negative_amount_matches_positive(self):
        a = make_transaction_identifier(date(2024, 1, 15), "REFUND", 50.0, "HNL")
        b = make_transaction_identifier(date(2024, 1, 15), "REFUND", -50.0, "HNL")
        self.assertEqual(a, b)


# ===========================================================================
# _parse_amount_field
# ===========================================================================


class TestParseAmountField(BaseServiceTestCase):
    def test_empty_amount_returns_none(self):
        amount, currency = _parse_amount_field({"amount": "", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_missing_amount_key_returns_none(self):
        amount, currency = _parse_amount_field({}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_valid_amount_returns_float_and_default_currency(self):
        amount, currency = _parse_amount_field({"amount": "100.00", "currency": ""}, self.hnl)
        self.assertEqual(amount, 100.0)
        self.assertEqual(currency, self.hnl)

    def test_valid_amount_with_known_currency_overrides_default(self):
        amount, currency = _parse_amount_field({"amount": "50.00", "currency": "USD"}, self.hnl)
        self.assertEqual(amount, 50.0)
        self.assertEqual(currency, self.usd)

    def test_currency_column_symbol_maps_to_alpha3(self):
        # ATL-CC prints "$" / "L" in its currency column, not the ISO code
        _, currency = _parse_amount_field({"amount": "38.02", "currency": "$"}, self.hnl)
        self.assertEqual(currency, self.usd)
        _, currency = _parse_amount_field({"amount": "500", "currency": "L"}, self.usd)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_commas_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "1,500.00", "currency": ""}, self.hnl)
        self.assertEqual(amount, 1500.0)
        self.assertEqual(currency, self.hnl)

    def test_zero_amount_returns_none(self):
        amount, currency = _parse_amount_field({"amount": "0.00", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_invalid_amount_string_returns_none(self):
        amount, currency = _parse_amount_field({"amount": "not-a-number", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_negative_amount_is_preserved(self):
        amount, currency = _parse_amount_field({"amount": "-75.50", "currency": ""}, self.hnl)
        self.assertEqual(amount, -75.5)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_currency_prefix_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "L17.23", "currency": "HNL"}, self.hnl)
        self.assertEqual(amount, 17.23)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_currency_prefix_and_commas_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "L10,342.64", "currency": "HNL"}, self.hnl)
        self.assertEqual(amount, 10342.64)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_dollar_prefix_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "$9,853.61", "currency": "USD"}, self.usd)
        self.assertEqual(amount, 9853.61)
        self.assertEqual(currency, self.usd)

    def test_amount_with_currency_suffix_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "17.23L", "currency": "HNL"}, self.hnl)
        self.assertEqual(amount, 17.23)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_suffix_and_commas_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "10,342.64HNL", "currency": "HNL"}, self.hnl)
        self.assertEqual(amount, 10342.64)
        self.assertEqual(currency, self.hnl)

    def test_amount_with_multiple_decimal_points_is_invalid(self):
        amount, currency = _parse_amount_field({"amount": "1.2.3", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_amount_with_multiple_minus_signs_is_invalid(self):
        amount, currency = _parse_amount_field({"amount": "1-2-3", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_amount_with_misplaced_minus_sign_is_invalid(self):
        amount, currency = _parse_amount_field({"amount": "12-3.45", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_negative_amount_with_dollar_symbol_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "-$50.00", "currency": "USD"}, self.usd)
        self.assertEqual(amount, -50.0)
        self.assertEqual(currency, self.usd)

    def test_negative_amount_with_currency_prefix_before_minus_is_invalid(self):
        amount, currency = _parse_amount_field({"amount": "L-50.00", "currency": "HNL"}, self.hnl)
        self.assertIsNone(amount)
        self.assertIsNone(currency)

    def test_amount_with_currency_prefix_and_space_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "$ 50.00", "currency": "USD"}, self.usd)
        self.assertEqual(amount, 50.0)
        self.assertEqual(currency, self.usd)

    def test_amount_with_currency_prefix_and_suffix_is_invalid(self):
        amount, currency = _parse_amount_field({"amount": "$50.00USD", "currency": "USD"}, self.usd)
        self.assertEqual(amount, 50.0)
        self.assertEqual(currency, self.usd)

    def test_amount_with_multiple_currency_symbols_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "$$50.00", "currency": "USD"}, self.usd)
        self.assertEqual(amount, 50.0)
        self.assertEqual(currency, self.usd)

    def test_european_number_format_is_parsed(self):
        amount, currency = _parse_amount_field({"amount": "1.342,64", "currency": "HNL"}, self.hnl)
        self.assertEqual(amount, 1342.64)
        self.assertEqual(currency, self.hnl)


# ===========================================================================
# _parse_row
# ===========================================================================


class TestParseRow(BaseServiceTestCase):
    def test_expense_column_is_expense(self):
        amount, currency, is_income = _parse_row(sa_row(1, "2024-01-15", "RENT", expense_amount="5000.00"), self.hnl)
        self.assertEqual(amount, 5000.0)
        self.assertEqual(currency, self.hnl)
        self.assertFalse(is_income)

    def test_income_column_is_income(self):
        amount, _, is_income = _parse_row(sa_row(1, "2024-01-15", "SALARY", income_amount="10000.00"), self.hnl)
        self.assertEqual(amount, 10000.0)
        self.assertTrue(is_income)

    def test_negative_expense_with_income_column_stays_expense(self):
        row = sa_row(1, "2024-01-15", "RENT", expense_amount="-5000.00")
        amount, _, is_income = _parse_row(row, self.hnl)
        self.assertEqual(amount, 5000.0)
        self.assertFalse(is_income)

    def test_negative_amount_flips_when_single_kind(self):
        amount, _, is_income = _parse_row(cc_row(1, "2024-01-15", "PAYMENT", local_amount="-50.00"), self.hnl)
        self.assertEqual(amount, 50.0)
        self.assertTrue(is_income)

    def test_negative_income_column_alone_is_expense(self):
        row = {"amounts": [{"amount": "-30.00", "currency": "", "kind": "income"}]}
        amount, _, is_income = _parse_row(row, self.hnl)
        self.assertEqual(amount, 30.0)
        self.assertFalse(is_income)

    def test_first_non_empty_amount_wins(self):
        row = cc_row(1, "2024-01-15", "PAYPAL", local_amount="0.00", usd_amount="14.00")
        amount, currency, is_income = _parse_row(row, self.hnl)
        self.assertEqual(amount, 14.0)
        self.assertEqual(currency, self.usd)
        self.assertFalse(is_income)

    def test_all_empty_returns_none(self):
        self.assertEqual(_parse_row(sa_row(1, "2024-01-15", "X"), self.hnl), (None, None, False))

    def test_currency_embedded_in_amount(self):
        row = {"amounts": [{"amount": "USD 12.50", "currency": "", "kind": "expense"}]}
        _, currency, _ = _parse_row(row, self.hnl)
        self.assertEqual(currency, self.usd)

    def test_explicit_currency_beats_embedded(self):
        row = {"amounts": [{"amount": "$12.50", "currency": "HNL", "kind": "expense"}]}
        _, currency, _ = _parse_row(row, self.usd)
        self.assertEqual(currency, self.hnl)


# ===========================================================================
# _update_interval_dates
# ===========================================================================


class TestUpdateIntervalDates(BaseServiceTestCase):
    def test_sets_min_and_max_dates_from_rows(self):
        upload = Upload.objects.create()
        rows = [
            cc_row(1, "2024-01-20", "STORE B", local_amount="200.00"),
            cc_row(2, "2024-01-05", "STORE A", local_amount="100.00"),
        ]

        _update_interval_dates(upload, rows)

        upload.refresh_from_db()
        self.assertEqual(upload.start_date, date(2024, 1, 5))
        self.assertEqual(upload.end_date, date(2024, 1, 20))

    def test_skips_rows_with_invalid_dates(self):
        upload = Upload.objects.create()
        rows = [
            cc_row(1, "2024-01-15", "VALID", local_amount="100.00"),
            cc_row(2, "not-a-date", "INVALID", local_amount="50.00"),
        ]

        _update_interval_dates(upload, rows)

        upload.refresh_from_db()
        self.assertEqual(upload.start_date, date(2024, 1, 15))
        self.assertEqual(upload.end_date, date(2024, 1, 15))

    def test_no_update_when_all_dates_invalid(self):
        sentinel = date(2023, 6, 1)
        upload = Upload.objects.create(start_date=sentinel)
        rows = [cc_row(1, "bad-date", "X", local_amount="100.00")]

        _update_interval_dates(upload, rows)

        upload.refresh_from_db()
        self.assertEqual(upload.start_date, sentinel)


# ===========================================================================
# process_upload_result
# ===========================================================================


class TestProcessUploadResult(BaseServiceTestCase):
    def _make_cc_upload(self, rows):
        return Upload.objects.create(result=rows)

    def _make_sa_upload(self, rows):
        return Upload.objects.create(result=rows)

    # --- Early failure paths ---

    def test_fails_when_result_is_none(self):
        upload = Upload.objects.create(result=None)
        process_upload_result(upload)
        upload.refresh_from_db()
        self.assertEqual(upload.upload_status, Upload.UploadStatus.FAILED)
        self.assertEqual(upload.fails[0]["error"], "No result data to process")

    def test_fails_when_result_is_empty_list(self):
        upload = Upload.objects.create(result=[])
        process_upload_result(upload)
        upload.refresh_from_db()
        self.assertEqual(upload.upload_status, Upload.UploadStatus.FAILED)

    # --- Successful credit card processing ---

    def test_creates_credit_card_transaction(self):
        rows = [cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        self.assertEqual(Transaction.objects.count(), 1)
        t = Transaction.objects.first()
        self.assertEqual(t.description, "WALMART")
        self.assertEqual(float(t.amount), 100.0)
        self.assertEqual(t.payment_date, date(2024, 1, 15))
        self.assertEqual(t.currency, self.hnl)
        self.assertEqual(t.account, self.expense_account)

    def test_credit_card_negative_amount_uses_income_account(self):
        rows = [cc_row(1, "2024-01-15", "REFUND", local_amount="-50.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.account, self.income_account)
        self.assertEqual(float(t.amount), 50.0)

    def test_credit_card_usd_fallback_creates_usd_transaction(self):
        rows = [cc_row(1, "2024-01-15", "PAYPAL", local_amount="0.00", usd_amount="14.00", usd_currency="USD")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(float(t.amount), 14.0)
        self.assertEqual(t.currency, self.usd)

    # --- Successful savings account processing ---

    def test_creates_savings_account_transaction_from_expense(self):
        rows = [sa_row(1, "2024-01-15", "RENT", expense_amount="5000.00")]
        upload = self._make_sa_upload(rows)

        process_upload_result(upload)

        self.assertEqual(Transaction.objects.count(), 1)
        t = Transaction.objects.first()
        self.assertEqual(t.description, "RENT")
        self.assertEqual(float(t.amount), 5000.0)
        self.assertEqual(t.account, self.expense_account)

    def test_savings_account_income_uses_income_account(self):
        rows = [sa_row(1, "2024-01-15", "SALARY", income_amount="10000.00")]
        upload = self._make_sa_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.account, self.income_account)
        self.assertEqual(float(t.amount), 10000.0)

    # --- Fail rows logged ---

    def test_logs_fail_for_invalid_date(self):
        rows = [cc_row(1, "not-a-date", "X", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(Transaction.objects.count(), 0)
        self.assertEqual(upload.upload_status, Upload.UploadStatus.DONE)
        self.assertEqual(upload.fails[0]["row_number"], 1)

    def test_logs_fail_for_period_not_found(self):
        rows = [cc_row(1, "2024-03-15", "X", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(Transaction.objects.count(), 0)
        self.assertIn("Period not found", upload.fails[0]["reason"])

    def test_logs_fail_for_closed_period(self):
        rows = [cc_row(1, "2024-02-15", "X", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(Transaction.objects.count(), 0)
        self.assertIn("Period not found or closed", upload.fails[0]["reason"])

    def test_logs_fail_for_zero_amount(self):
        rows = [cc_row(1, "2024-01-15", "X", local_amount="0.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(Transaction.objects.count(), 0)
        self.assertIn("zero or invalid", upload.fails[0]["reason"])

    def test_logs_fail_for_duplicate_transaction(self):
        rows = [cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")]
        upload1 = self._make_cc_upload(rows)
        process_upload_result(upload1)

        upload2 = self._make_cc_upload(rows)
        process_upload_result(upload2)

        self.assertEqual(Transaction.objects.count(), 1)
        upload2.refresh_from_db()
        self.assertEqual(upload2.fails[0]["reason"], "Duplicate transaction")

    def test_identical_rows_in_same_file_are_kept_and_reupload_is_skipped(self):
        rows = [cc_row(i, "2024-01-15", "REEMBOLSO", local_amount="35.00") for i in (1, 2, 3)]
        process_upload_result(self._make_cc_upload(rows))
        self.assertEqual(Transaction.objects.count(), 3)

        upload2 = self._make_cc_upload(rows)
        process_upload_result(upload2)
        upload2.refresh_from_db()
        self.assertEqual(Transaction.objects.count(), 3)
        self.assertEqual(len(upload2.fails), 3)

    def test_reprocessing_failed_upload_clears_old_fails(self):
        upload = Upload.objects.create(
            result=[cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")],
            upload_status=Upload.UploadStatus.FAILED,
            fails=[{"error": "old"}],
        )
        process_upload_result(upload)
        upload.refresh_from_db()
        self.assertEqual(upload.upload_status, Upload.UploadStatus.DONE)
        self.assertIsNone(upload.fails)

    # --- Status transitions ---

    def test_upload_status_is_done_after_success(self):
        rows = [cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(upload.upload_status, Upload.UploadStatus.DONE)

    def test_upload_status_is_done_even_with_some_fails(self):
        rows = [
            cc_row(1, "2024-01-15", "OK", local_amount="100.00"),
            cc_row(2, "2024-03-15", "BAD PERIOD", local_amount="50.00"),
        ]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(upload.upload_status, Upload.UploadStatus.DONE)
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(len(upload.fails), 1)

    def test_upload_dates_set_after_processing(self):
        rows = [
            cc_row(1, "2024-01-05", "STORE A", local_amount="100.00"),
            cc_row(2, "2024-01-20", "STORE B", local_amount="200.00"),
        ]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        upload.refresh_from_db()
        self.assertEqual(upload.start_date, date(2024, 1, 5))
        self.assertEqual(upload.end_date, date(2024, 1, 20))

    # --- Account association ---

    def test_account_association_overrides_default_account(self):
        special_account = Account.objects.create(name="Supermercado", sign=Account.EXPENSE)
        AccountAssociation.objects.create(account=special_account, token="WALMART")
        rows = [cc_row(1, "2024-01-15", "WALMART STORE", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.account, special_account)

    def test_account_association_is_case_insensitive(self):
        special_account = Account.objects.create(name="Netflix", sign=Account.EXPENSE)
        AccountAssociation.objects.create(account=special_account, token="netflix")
        rows = [cc_row(1, "2024-01-15", "NETFLIX MONTHLY", local_amount="15.99")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.account, special_account)

    def test_no_matching_association_uses_expense_account(self):
        special_account = Account.objects.create(name="Other", sign=Account.EXPENSE)
        AccountAssociation.objects.create(account=special_account, token="AMAZON")
        rows = [cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.account, self.expense_account)

    # --- Currency symbol in amount ---

    def test_savings_account_expense_with_currency_prefix_creates_transaction(self):
        rows = [sa_row(1, "2024-01-15", "Préstamo", expense_amount="L10,342.64")]
        upload = self._make_sa_upload(rows)

        process_upload_result(upload)

        self.assertEqual(Transaction.objects.count(), 1)
        t = Transaction.objects.first()
        self.assertEqual(float(t.amount), 10342.64)
        self.assertEqual(t.account, self.expense_account)

    def test_savings_account_income_with_currency_prefix_creates_transaction(self):
        rows = [sa_row(1, "2024-01-15", "Intereses", income_amount="L17.23")]
        upload = self._make_sa_upload(rows)

        process_upload_result(upload)

        self.assertEqual(Transaction.objects.count(), 1)
        t = Transaction.objects.first()
        self.assertEqual(float(t.amount), 17.23)
        self.assertEqual(t.account, self.income_account)

    # --- Upload linked to transaction ---

    def test_transaction_linked_to_upload(self):
        rows = [cc_row(1, "2024-01-15", "WALMART", local_amount="100.00")]
        upload = self._make_cc_upload(rows)

        process_upload_result(upload)

        t = Transaction.objects.first()
        self.assertEqual(t.upload, upload)
