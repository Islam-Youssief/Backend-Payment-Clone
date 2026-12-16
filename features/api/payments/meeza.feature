
Feature: Meeza Payment API
  Paying through the Meeza wallet using the unified payments endpoint.
  Meeza redirects the customer, so no card details are sent, and it only accepts EGP.

  Scenario: 1 - Successfully create a payment without card details
    Given a request url ${BASE_URL}/api/payments
        And a request json payload
            """
            {
                "provider": "meeza",
                "amount": 100,
                "currency": "EGP",
                "customerName": "Jane Doe"
            }
            """
        When the request sends POST
        Then the response status is CREATED
          And the response json at $.provider is equal to "meeza"
          And the response json at $.reference is not null
          And the response json at $.result.status is equal to "Paid"
