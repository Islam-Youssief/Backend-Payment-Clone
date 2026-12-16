
Feature: Stripe Payment API
  Paying with a card through Stripe using the unified payments endpoint.

  Scenario: 1 - Successfully pay with a card
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "stripe",
                "amount": 19.99,
                "currency": "USD",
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
          And the response json at $.provider is equal to "stripe"
          And the response json at $.reference is not null
          And the response json at $.result.message is equal to "Stripe: You have successfully paid with visa"
