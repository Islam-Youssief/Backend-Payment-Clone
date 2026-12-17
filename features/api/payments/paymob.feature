
Feature: Paymob Payment API
  Paying through Paymob using the unified payments endpoint.
  Paymob hosts the card form, so no card details are sent, and it only accepts EGP.

  Scenario: 1 - Successfully create a payment intention without card details
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "paymob",
                "amount": 20,
                "currency": "EGP"
            }
            """
        When the request sends POST
        Then the response status is CREATED
          And the response json at $.provider is equal to "paymob"
          And the response json at $.reference is not null
          And the response json at $.result.status is equal to "intended"
          And the response json at $.result.client_secret is not null
