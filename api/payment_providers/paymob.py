import api.core.configurations as configurations
import api.services.requests_service as requests_service
import api.payment_providers.paymob_validator as validators

PAYMOB_PAYMENT_URL = "accept.paymob.com/v1/intention/"


class PaymobClient:
    def __init__(
        self,
        env,
        test_request_sender=None,
        test_validator=None,
        test_headers_builder=None,
    ):
        self._env = env
        self._request_sender = test_request_sender or requests_service.get_service(
            self._env
        )
        self._validator = test_validator or validators.PaymobPaymentDataValidator()
        self._headers_builder = test_headers_builder or _PaymobAuthBuilder()

    def create_payment(self, data):
        self._validator.validate(data)

        return self._request_sender.request(
            method="POST",
            url=PAYMOB_PAYMENT_URL,
            json=data,
            headers=self._headers_builder.build_headers(),
        )


class _PaymobAuthBuilder:
    def __init__(self):
        self._config = configurations.PaymentsConfig()

    def build_headers(self):
        return {
            "Content-Type": "application/json",
            "Authorization": f"Token {self._config.paymob_secret_key}",
        }
