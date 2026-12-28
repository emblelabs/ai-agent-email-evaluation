'use strict';
const $ = s => document.querySelector(s);
const node = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
const idFor = index => 'C' + String(index + 1).padStart(2, '0');
function download(name, data, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([data], {type}));
  const link = node('a');
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
function notify(message) {
  const error = $('#error');
  error.textContent = message;
  if (message) error.focus();
}
function bindTarget(group) {
  const action = group.querySelector('.action');
  const target = group.querySelector('.target');
  function sync() {
    target.disabled = action.value !== 'draft';
    target.required = !target.disabled;
    if (target.disabled) target.value = '';
  }
  action.onchange = sync;
  sync();
}
function proposal(group) {
  return {action:group.querySelector('.action').value, target:group.querySelector('.target').value.trim()};
}
