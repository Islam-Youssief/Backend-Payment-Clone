import { byId, create } from './dom.js';

const FILES_URL = '/api/files';
const MAX_FILE_BYTES = 10 * 1024 * 1024;

const form = byId('file-form');
const fileInput = byId('file');
const uploadButton = byId('upload-button');
const fileStatus = byId('file-status');
const filePreview = byId('file-preview');

function showStatus(message, kind = '') {
  fileStatus.textContent = message;
  fileStatus.className = kind;
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const body = await response.json().catch(() => ({ message: response.statusText }));
  if (!response.ok) throw new Error(body.message);
  return body;
}

function uploadFile(file) {
  const body = new FormData();
  body.append('file', file);
  return requestJson(FILES_URL, { method: 'POST', body });
}

function renderImage(file) {
  return [create('img', { src: `${FILES_URL}/${file.id}/content`, alt: `Preview of ${file.name}` })];
}

function renderPdf(file) {
  const url = `${FILES_URL}/${file.id}/content`;
  // Some mobile browsers cannot show a PDF inside a page.
  const link = create('a', { href: url, target: '_blank', textContent: 'Open in a new tab' });
  return [link, create('iframe', { src: url, title: `Preview of ${file.name}` })];
}

function renderRow(cells, cellTag) {
  const row = create('tr');
  row.append(...cells.map((cell) => create(cellTag, { textContent: cell })));
  return row;
}

async function renderSheet(file) {
  const { sheet, rows, truncated } = await requestJson(`${FILES_URL}/${file.id}/preview`);
  const caption = truncated ? `${sheet} (only the first rows and columns are shown)` : sheet;
  const [firstRow = [], ...otherRows] = rows;
  const table = create('table');
  const body = create('tbody');
  table.append(create('caption', { textContent: caption }), create('thead'), body);
  table.tHead.append(renderRow(firstRow, 'th'));
  body.append(...otherRows.map((cells) => renderRow(cells, 'td')));
  const wrapper = create('div', { className: 'table-wrapper' });
  wrapper.append(table);
  return [wrapper];
}

const RENDERERS = { image: renderImage, pdf: renderPdf, excel: renderSheet };

async function submitFile(event) {
  event.preventDefault();
  const [file] = fileInput.files;
  filePreview.replaceChildren();
  if (file.size > MAX_FILE_BYTES) {
    showStatus('The file is larger than 10 MB.', 'error');
    return;
  }
  uploadButton.disabled = true;
  showStatus('Uploading…');
  try {
    const storedFile = await uploadFile(file);
    showStatus(`Uploaded ${storedFile.name}`, 'success');
    filePreview.replaceChildren(...await RENDERERS[storedFile.kind](storedFile));
  } catch (error) {
    showStatus(`Could not upload or preview the file: ${error.message}`, 'error');
  } finally {
    uploadButton.disabled = false;
  }
}

form.addEventListener('submit', submitFile);
