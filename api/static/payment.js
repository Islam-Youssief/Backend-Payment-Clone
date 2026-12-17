const PROVIDERS_URL = '/api/payments/providers';
const SUMMARY_URL = '/api/payments/summary';
const PAYMENTS_URL = '/api/payments';
const DEFAULT_CURRENCY = 'USD';
const PROVIDER_LABELS = {
  paypal: 'PayPal',
  stripe: 'Stripe',
  fawry: 'Fawry',
  checkout: 'Checkout.com',
  meeza: 'Meeza',
  paymob: 'Paymob',
};

const byId = (id) => document.getElementById(id);
const create = (tag, properties) => Object.assign(document.createElement(tag), properties);

const form = byId('payment-form');
const providerOptions = byId('provider-options');
const paymentDetails = byId('payment-details');
const cardDetails = byId('card-details');
const currencyField = byId('currency-field');
const payButton = byId('pay-button');
const resultStatus = byId('result-status');
const resultBody = byId('result-body');

let providers = [];

function formatAmount(amount, currency) {
  try {
    return new Intl.NumberFormat('en', { style: 'currency', currency }).format(amount);
  } catch {
    return `${currency} ${amount.toFixed(2)}`;
  }
}

function fillTotals(list, totals) {
  const items = totals.length
    ? totals.map((total) => create('li', { textContent: formatAmount(total.amount, total.currency) }))
    : [create('li', { textContent: '–' })];
  list.replaceChildren(...items);
}

function renderSummary(summary) {
  byId('transactions-count').textContent = String(summary.transactions);
  fillTotals(byId('overall-totals'), summary.totals);
  const rows = summary.providers.map((provider) => {
    const totals = create('ul', { className: 'totals' });
    fillTotals(totals, provider.totals);
    const transactions = provider.totals.reduce((sum, total) => sum + total.transactions, 0);
    const row = create('tr');
    row.append(
      create('th', { scope: 'row', textContent: PROVIDER_LABELS[provider.provider] ?? provider.provider }),
      create('td', { textContent: String(transactions) }),
      create('td'),
    );
    row.lastChild.append(totals);
    return row;
  });
  const empty = create('tr');
  empty.append(create('td', { colSpan: 3, textContent: 'No accepted payments yet.' }));
  byId('provider-rows').replaceChildren(...(rows.length ? rows : [empty]));
}

function renderProviderOptions() {
  for (const provider of providers) {
    const label = create('label', { className: 'provider-option' });
    const radio = create('input', { type: 'radio', name: 'provider', value: provider.name });
    label.append(radio, PROVIDER_LABELS[provider.name] ?? provider.name);
    providerOptions.append(label);
  }
}

function renderCurrencyField(provider) {
  const label = create('label', { htmlFor: 'currency', textContent: 'Currency' });
  let control;
  if (provider.supportedCurrencies) {
    control = create('select');
    control.append(...provider.supportedCurrencies.map((currency) => create('option', { value: currency, textContent: currency })));
  } else {
    control = create('input', { type: 'text', value: DEFAULT_CURRENCY, maxLength: 3, pattern: '[A-Za-z]{3}', autocomplete: 'off' });
  }
  Object.assign(control, { id: 'currency', name: 'currency', required: true });
  currencyField.replaceChildren(label, control);
}

function renderForm(provider) {
  renderCurrencyField(provider);
  paymentDetails.hidden = false;
  cardDetails.hidden = !provider.requiresCard;
  cardDetails.disabled = !provider.requiresCard;
  payButton.hidden = false;
}

function buildRequest(provider) {
  const request = {
    provider: provider.name,
    amount: Number(byId('amount').value),
    currency: byId('currency').value.toUpperCase(),
  };
  const customerName = byId('customerName').value.trim();
  if (customerName) request.customerName = customerName;
  if (provider.requiresCard) {
    request.card = {
      holder: byId('card-holder').value,
      number: byId('card-number').value,
      cvv: byId('card-cvv').value,
      expiryMonth: Number(byId('card-expiry-month').value),
      expiryYear: Number(byId('card-expiry-year').value),
    };
  }
  return request;
}

function showResult(message, kind, details) {
  resultStatus.textContent = message;
  resultStatus.className = kind;
  resultBody.hidden = details === undefined;
  resultBody.textContent = details === undefined ? '' : JSON.stringify(details, null, 2);
}

async function loadSummary() {
  const response = await fetch(SUMMARY_URL);
  renderSummary(await response.json());
}

async function submitPayment(event) {
  event.preventDefault();
  const provider = providers.find((candidate) => candidate.name === form.elements.provider.value);
  payButton.disabled = true;
  showResult('Processing…', '');
  try {
    const response = await fetch(PAYMENTS_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildRequest(provider)),
    });
    const body = await response.json().catch(() => ({ message: response.statusText }));
    if (response.ok) {
      showResult(`Payment accepted. Reference ${body.reference}`, 'success', body.result);
      await loadSummary();
    } else {
      showResult(`Payment failed (${response.status}): ${body.message}`, 'error');
    }
  } catch (error) {
    showResult(`Could not reach the server: ${error.message}`, 'error');
  } finally {
    payButton.disabled = false;
  }
}

async function initialize() {
  try {
    const response = await fetch(PROVIDERS_URL);
    providers = (await response.json()).providers;
    renderProviderOptions();
    await loadSummary();
  } catch (error) {
    showResult(`Could not load the page data: ${error.message}`, 'error');
  }
}

providerOptions.addEventListener('change', (event) => {
  renderForm(providers.find((provider) => provider.name === event.target.value));
});
form.addEventListener('submit', submitPayment);
initialize();
