
Feature: Payment Providers API
  List the payment providers that can be used in the unified payments endpoint.

  Scenario: 1 - List the available providers
    Given a request url ${BASE_URL}/api/payments/providers
        When the request sends GET
        Then the response status is OK
          And the response json at $.providers[0] is equal to "paypal"
          And the response json at $.providers[5] is equal to "paymob"
