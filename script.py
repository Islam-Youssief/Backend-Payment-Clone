import api.payment_providers.checkout as checkout
import api.payment_providers.fawry as fawry
import api.payment_providers.mezza as mezza
import api.payment_providers.paymob as paymob
import api.payment_providers.paypal as paypal
import api.payment_providers.stripe as stripe


client = paypal.PayPalClient('lcl')
response = client.pay_with_visa(data={"amount": 10.00, "currency": "EGP", "payment_method": "visa"})
print(response.json())


client = fawry.FawryClient('lcl')
response = client.pay_with_visa(data={
    "merchantRefNum": "ORDER_123456",
    "customerProfileId": "CUST_987",
    "amount": 100.50,
    "cardNumber": "4111111111111111",
    "cardExpiryYear": "25",
    "cardExpiryMonth": "12",
    "cvv": "123",
    "signature": "mock_signature_hash"
  })
print(response.json())

client = stripe.StripeClient('lcl')
response = client.create_payment_intent(data={"user_name": "Ahmed Mohammad Ali", "amount": "100", "visa_number": "4242424242424242","cvv":"123"})
print(response.json())

checkout_client = checkout.CheckoutClient('lcl')
response_client = checkout_client.pay_with_card(data={"source":{
            "type": "card",
            "number": "2242424242424242",
            "cvv": "100",
            "expiry_month": 12,
            "expiry_year": 2030
        },
        "currency": "USD",
        "amount": 1000,
        "processing_channel_id": "pc_test_123"})

print(response_client.json())

mezza_client = mezza.MezzaClient('lcl')
mezza_response = mezza_client.create_payment(data={
    "amount": 100,
    "currency": "EGP",
    "country": "EG",
    "payment_method_id": "EW",
    "payment_method_flow": "REDIRECT",
    "payer": {"name": "Manoura"},
    "order_id": "ORDER_123",
    "description": "Tshirt",
    "notification_url": "http://localhost/webhook",
    "callback_url": "http://localhost/callback",
})
print(mezza_response.json())

paymob_client = paymob.PaymobClient('lcl')
paymob_response = paymob_client.create_payment(data={
    "amount": 2000,
    "currency": "EGP",
    "payment_methods": [158],
    "special_reference": "ORDER_123",
})
print(paymob_response.json())
