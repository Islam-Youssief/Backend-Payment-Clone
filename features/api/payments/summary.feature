
Feature: Payments summary API
  Totals of the accepted payments, overall and per provider, grouped by currency.
  Features run in file order against an empty database, so this one runs after all the payment features
  and sees their accepted payments: checkout, fawry, meeza, paymob (twice), paypal and stripe.

  Scenario: 1 - Summarize the accepted payments
    Given a request url ${BASE_URL}/api/payments/summary
        When the request sends GET
        Then the response status is OK
          And the response json at $.transactions is equal to 7
          And the response json at $.totals[0].currency is equal to "EGP"
          And the response json at $.totals[0].amount is equal to 240.5
          And the response json at $.totals[0].transactions is equal to 4
          And the response json at $.totals[1].currency is equal to "USD"
          And the response json at $.totals[1].amount is equal to 129.99
          And the response json at $.totals[1].transactions is equal to 3
          And the response json at $.providers[3].provider is equal to "paymob"
          And the response json at $.providers[3].totals[0].amount is equal to 40.0
          And the response json at $.providers[3].totals[0].transactions is equal to 2
