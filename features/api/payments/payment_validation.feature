
Feature: Payment request validation
  The unified payments endpoint validates the request before calling any provider.
  Card details are only required for the providers that take a card.

  Scenario: 1 - Unknown provider is not found
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "venmo",
                "amount": 10,
                "currency": "USD"
            }
            """
        When the request sends POST
        Then the response status is NOT_FOUND
          And the response json at $.message is equal to "Unknown payment provider <venmo>"

  Scenario: 2 - Missing provider
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "amount": 10,
                "currency": "USD"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Input <provider> is required"
          And the response json at $.data.name is equal to "provider"

  Scenario: 3 - Missing amount
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "currency": "EGP"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Input <amount> is required"
          And the response json at $.data.name is equal to "amount"

  Scenario: 4 - Amount must be positive
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "amount": -5,
                "currency": "EGP"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Amount must be valid number"
          And the response json at $.data.name is equal to "amount"

  Scenario: 5 - Currency must be three uppercase letters
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "amount": 20,
                "currency": "egp"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Currency must be 3 uppercase letters"
          And the response json at $.data.name is equal to "currency"

  Scenario: 6 - Paymob only accepts EGP
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "amount": 20,
                "currency": "USD"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Currency must be one of ['EGP'] for this provider"
          And the response json at $.data.name is equal to "currency"

  Scenario: 7 - Fawry only accepts EGP
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "fawry",
                "amount": 20,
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
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Currency must be one of ['EGP'] for this provider"
          And the response json at $.data.name is equal to "currency"

  Scenario: 8 - Card providers require card details
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "fawry",
                "amount": 20,
                "currency": "EGP"
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Input <card> is required"
          And the response json at $.data.name is equal to "card"

  Scenario: 9 - Card number must be 16 digits
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "stripe",
                "amount": 20,
                "currency": "USD",
                "card": {
                    "holder": "${VALID_CARD_HOLDER}",
                    "number": "12345",
                    "cvv": "123",
                    "expiryMonth": 12,
                    "expiryYear": 2030
                }
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Card number must be 16 digits long"
          And the response json at $.data.name is equal to "card.number"

  Scenario: 10 - Expiry month must be between 1 and 12
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "stripe",
                "amount": 20,
                "currency": "USD",
                "card": {
                    "holder": "${VALID_CARD_HOLDER}",
                    "number": "${VALID_CARD_NUMBER}",
                    "cvv": "123",
                    "expiryMonth": 13,
                    "expiryYear": 2030
                }
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Expiry month must be between 1 and 12"
          And the response json at $.data.name is equal to "card.expiryMonth"

  Scenario: 11 - Customer name must not be blank
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "meeza",
                "amount": 20,
                "currency": "EGP",
                "customerName": ""
            }
            """
        When the request sends POST
        Then the response status is BAD_REQUEST
          And the response json at $.message is equal to "Customer name must be a non-empty string"
          And the response json at $.data.name is equal to "customerName"

  Scenario: 12 - Card details are ignored by providers that do not take a card
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "amount": 20,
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
          And the response json at $.provider is equal to "paymob"
