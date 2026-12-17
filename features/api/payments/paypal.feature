
Feature: PayPal Payment API
  Test possible scenarios for paying with visa via PayPal endpoints,
  Some scenarios include having payments with
    - Valid credentials, invalid credentials, expired credentials, and missing credentials.
    - Missing the amount, missing the currency, and missing the payment method.
    - PayPal API errors, such as 400 Bad Request, 401 Unauthorized, and 500 Internal Server Error.
  

  Scenario: 1 - Successfully retrieve payment invoice after a successful payment
    Customers can retrieve their payment invoice after a successful payment if he has valid token, 
    valid payment information, and the payment is successful from the PayPal Server side.
    
    Given a request url ${BASE_URL}/api/payments
        And request headers
            | param         | value         |
            | Authorization | DUMMY-FOR-NOW |
        And a request json payload
            """
            {
                "provider": "paypal",
                "amount": 100,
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
          And the response json at $.provider is equal to "paypal"
          And the response json at $.reference is not null
          And the response json at $.result.message is equal to "You have successfully paid with visa"
          And the response json at $.result.status is equal to "success"
          And the response json at $.result.transactionId is equal to "1234567890"
          And the response json at $.result.amount is equal to "100.00"
          And the response json at $.result.currency is equal to "USD"
          And the response json at $.result.paymentMethod is equal to "visa"
    

    # TODO: Add the other scenarios