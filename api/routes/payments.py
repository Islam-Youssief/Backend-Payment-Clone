"""
This module defines the payment routes for the API. Routes are grouped under a
Flask blueprint mounted at ``/api`` and delegate the actual work to the payment
controllers in :mod:`api.controllers.payments`.
"""

import flask as fl

import api.controllers.payments.payment as payment
import api.core.config as configurations


payments_api = fl.Blueprint('payments', __name__, url_prefix='/payments')


@payments_api.route('', methods=['POST'])
def pay():
    return payment.PaymentController(fl.request, configurations.AppConfig()).pay()


@payments_api.route('/providers', methods=['GET'])
def list_providers():
    return payment.ProviderListController().list_providers()


@payments_api.route('/summary', methods=['GET'])
def summary():
    return payment.PaymentSummaryController(configurations.AppConfig()).summary()
