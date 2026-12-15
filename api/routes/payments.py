"""
This module defines the payment routes for the API. Routes are grouped under a
Flask blueprint mounted at ``/api`` and delegate the actual work to the payment
service clients in :mod:`api.payment_providers`.
"""

import flask as fl

import api.controllers.payments.paypal as paypal
import api.controllers.payments.vendor as vendor
import api.core.configurations as configurations


payments_api = fl.Blueprint('payments', __name__, url_prefix='/payments')


@payments_api.route('/paypal', methods=['POST'])
def paypal_payment():
    return paypal.PayPalController(fl.request, configurations.AppConfig()).pay()


@payments_api.route('/vendors', methods=['GET'])
def list_vendors():
    return vendor.VendorListController().list_vendors()


@payments_api.route('/<vendor_name>', methods=['POST'])
def vendor_payment(vendor_name):
    return vendor.VendorPaymentController(fl.request, configurations.AppConfig(), vendor_name).pay()
