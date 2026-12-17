
Feature: Fawry Payment API
  Paying with a card through Fawry using the unified payments endpoint.
  Fawry only accepts EGP.

  Scenario: 1 - Successfully pay with a card in EGP
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "fawry",
                "amount": 100.5,
                "currency": "EGP",
                "card": {
                    "holder": "${VALID_CARD_HOLDER}",
                    "number": "${VALID_CARD_NUMBER}",
                    "cvv": "123",
                    "expiryMonth": 12,
                    "expiryYear": 2030
                }
            }
            """
        When the request sends POST
        Then the response status is CREATED
          And the response json at $.provider is equal to "fawry"
          And the response json at $.reference is not null
          And the response json at $.result.orderStatus is equal to "PAID"
          And the response json at $.result.statusCode is equal to 200
