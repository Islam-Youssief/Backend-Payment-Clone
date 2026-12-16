
Feature: Checkout.com Payment API
  Paying with a card through Checkout.com using the unified payments endpoint.
  The amount is sent to Checkout.com in minor units, so 10 USD becomes 1000.

  Scenario: 1 - Successfully pay with a card
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "checkout",
                "amount": 10,
                "currency": "USD",
                "card": {
                    "holder": "${VALID_CARD_HOLDER}",
                    "number": "${CHECKOUT_CARD_NUMBER}",
                    "cvv": "${CHECKOUT_CVV}",
                    "expiryMonth": 12,
                    "expiryYear": 2030
                }
            }
            """
        When the request sends POST
        Then the response status is CREATED
          And the response json at $.provider is equal to "checkout"
          And the response json at $.reference is not null
          And the response json at $.result.message is equal to "you have successfully paid with card"
