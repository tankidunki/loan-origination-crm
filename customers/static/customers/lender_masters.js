(function () {
  const nameInput = document.getElementById('new-bank-name');
  const status = document.getElementById('bank-autosave-status');
  if (!nameInput || !status) return;

  const revealButton = document.getElementById('show-bank-master-input');
  const discardButton = document.getElementById('discard-bank-entry');
  const entry = document.getElementById('bank-master-entry');
  const bankInput = document.getElementById('id_bank_name');
  const masterList = document.getElementById('bank-master-list');
  let saveTimer;
  let savedName = '';
  let requestNumber = 0;
  let saving = false;

  function addToBankSuggestions(name) {
    const datalist = document.getElementById('bank-options');
    if (!datalist) return;
    const exists = Array.from(datalist.options).some(function (option) {
      return option.value.toLowerCase() === name.toLowerCase();
    });
    if (!exists) {
      const option = document.createElement('option');
      option.value = name;
      datalist.appendChild(option);
    }
  }

  function addToMasterList(name) {
    if (!masterList) return;
    const exists = Array.from(masterList.querySelectorAll('[data-bank-name]')).some(
      function (item) {
        return item.dataset.bankName.toLowerCase() === name.toLowerCase();
      }
    );
    if (exists) return;

    const item = document.createElement('li');
    item.dataset.bankName = name;
    const label = document.createElement('span');
    label.textContent = name;
    const badge = document.createElement('span');
    badge.className = 'badge badge-neutral';
    badge.textContent = 'Added';
    item.append(label, badge);
    masterList.appendChild(item);
  }

  async function saveName() {
    const name = nameInput.value.trim();
    if (!name || name === savedName) return;

    const requestId = ++requestNumber;
    saving = true;
    if (discardButton) discardButton.disabled = true;
    status.textContent = 'Saving...';
    status.classList.remove('form-help-error', 'form-help-success');

    try {
      const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
      if (!csrfInput) throw new Error('Unable to verify this request. Reload the page and try again.');
      const response = await fetch(nameInput.dataset.saveUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'X-CSRFToken': csrfInput.value
        },
        body: new URLSearchParams({ name: name })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'The lender could not be saved.');

      savedName = result.name;
      addToBankSuggestions(result.name);
      addToMasterList(result.name);
      if (bankInput && nameInput.dataset.selectNewBank === 'true') {
        bankInput.value = result.name;
      }
      if (requestId === requestNumber) {
        status.textContent = result.created
          ? 'Saved — available in Bank / NBFC suggestions.'
          : 'Already saved — available in Bank / NBFC suggestions.';
        status.classList.add('form-help-success');
      }
    } catch (error) {
      if (requestId === requestNumber) {
        status.textContent = 'Could not save: ' + error.message;
        status.classList.add('form-help-error');
      }
    } finally {
      saving = false;
      if (discardButton) discardButton.disabled = false;
    }
  }

  function scheduleSave() {
    window.clearTimeout(saveTimer);
    status.textContent = nameInput.value.trim() ? 'Changes will save automatically...' : '';
    status.classList.remove('form-help-error', 'form-help-success');
    saveTimer = window.setTimeout(saveName, 900);
  }

  if (revealButton && entry) {
    revealButton.addEventListener('click', function () {
      entry.hidden = false;
      nameInput.focus();
    });
  }

  if (discardButton && entry) {
    discardButton.addEventListener('click', function () {
      if (saving) return;
      window.clearTimeout(saveTimer);
      requestNumber += 1;
      nameInput.value = '';
      savedName = '';
      status.textContent = '';
      status.classList.remove('form-help-error', 'form-help-success');
      entry.hidden = true;
    });
  }

  const disbursementRows = document.getElementById('disbursement-rows');
  const totalForms = document.getElementById('id_disbursements-TOTAL_FORMS');
  if (disbursementRows && totalForms) {
    disbursementRows.addEventListener('click', function (event) {
      const removeButton = event.target.closest('.remove-disbursement');
      if (!removeButton) return;

      const row = removeButton.closest('.disbursement-row');
      if (!row || row.dataset.initialForm === 'true') return;
      row.remove();

      const remainingRows = Array.from(
        disbursementRows.querySelectorAll('.disbursement-row')
      );
      remainingRows.forEach(function (remainingRow, index) {
        remainingRow.querySelectorAll('[name], [id], label[for]').forEach(
          function (element) {
            const formPrefix = /disbursements-\d+-/g;
            if (element.name) {
              element.name = element.name.replace(formPrefix, 'disbursements-' + index + '-');
            }
            if (element.id) {
              element.id = element.id.replace(formPrefix, 'disbursements-' + index + '-');
            }
            if (element.htmlFor) {
              element.htmlFor = element.htmlFor.replace(formPrefix, 'disbursements-' + index + '-');
            }
          }
        );
      });
      totalForms.value = remainingRows.length;
    });
  }

  nameInput.addEventListener('input', scheduleSave);
})();
